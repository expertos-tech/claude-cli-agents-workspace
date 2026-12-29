#!/usr/bin/env python3
"""The local receiver of Claude Code OpenTelemetry of the maintenance (product-urgent-fixes BR-14).

Usage: python3 -I -B scripts/caw-telemetry.py [--root <dir>] start [--background] [--port <n>] [--max-body <bytes>]
                                                              [--keep-days <n>] [--host 127.0.0.1]
       python3 -I -B scripts/caw-telemetry.py [--root <dir>] stop
       python3 -I -B scripts/caw-telemetry.py [--root <dir>] status
       python3 -I -B scripts/caw-telemetry.py [--root <dir>] env [--port <n>] [--json]
       python3 -I -B scripts/caw-telemetry.py --help

A receiver of OTLP over HTTP with JSON (OTEL_EXPORTER_OTLP_PROTOCOL=http/json) for the sessions of an installed
workspace on this machine: POST /v1/logs (the events, claude_code.tool_result among them) and POST /v1/metrics. It
listens only on 127.0.0.1: any other bind address is refused, so no other machine can reach it. It keeps metadata
only, by an allow-list of attribute keys (never a deny-list): the event or metric name, the time, session.id,
tool_name, success, duration_ms, model, the token counts (input_tokens, output_tokens, cache_read_tokens,
cache_creation_tokens), cost_usd and the token type of a metric (type); a value that does not look like its kind (an
id, a name, a number) is dropped too. Every other attribute is never written: the prompt, the tool input, parameters
and output, file content, a command, an error text, the account and e-mail. The data never leave the machine: the
receiver sends nothing anywhere.

Where it writes: <root>/logs/telemetry/ (git-ignored by the root .gitignore), folder mode 700:
  <yyyy-mm-dd>.jsonl   one JSON line per record, by the UTC date it was received, file mode 600:
                       {"signal": "log", "event": ..., "time": ..., "session_id": ..., "tool_name": ...,
                        "success": ..., "duration_ms": ...} or {"signal": "metric", "metric": ..., "time": ...,
                        "value": ... | "count" and "sum", "unit": ..., "model": ..., "type": ...}
  receiver.json        the running receiver: its pid, address and port, mode 600; removed when it stops
  receiver.log         what a background receiver prints (its start line and errors, never a request body)
The days older than --keep-days (30) are removed at the start and at the first record of each new day.

<root> is --root, else the repository root above scripts/; in a work clone (<main root>/.work/clones/<work>/<repo>, as
scripts/lib/caw_common.py tells it) the main root, so the telemetry outlives the clone.

start       Listens on 127.0.0.1:<port> (default 14318; 0 takes a free port, written to receiver.json) in the
            foreground until SIGINT or SIGTERM, or with --background as a detached process (start prints its pid
            and port and returns). --max-body <bytes> (default 1048576) answers 413 to a larger body, and to a gzip
            body that inflates beyond it; a body with no Content-Length gets 411. It also answers 403 to a request
            with an Origin header or a Host other than 127.0.0.1 or localhost on its port (a browser page), 404 to
            another path, 415 to a body that is not JSON (protobuf), 400 to JSON that does not parse.
            --host takes only 127.0.0.1 and exists to refuse any other value (exit 2).
stop        Stops the receiver of receiver.json (SIGTERM, only when that pid runs this script) and removes the file.
status      Prints the running receiver (pid, endpoint, folder); exit 1 when none runs.
env         Prints the environment an installed workspace's session needs to send to this receiver, one KEY=VALUE
            per line (--json: one JSON object), for the port of --port, else of the running receiver, else the
            default. The product's usage-log flag sets these; the prompts and tool details stay off:
              CLAUDE_CODE_ENABLE_TELEMETRY=1
              OTEL_LOGS_EXPORTER=otlp
              OTEL_METRICS_EXPORTER=otlp
              OTEL_EXPORTER_OTLP_PROTOCOL=http/json
              OTEL_EXPORTER_OTLP_ENDPOINT=http://127.0.0.1:<port>
              OTEL_LOG_USER_PROMPTS=0
              OTEL_LOG_TOOL_DETAILS=0

Exit codes: 0 ok; 1 a failed check (already running, cannot listen, stop refused, status: not running); 2 usage
error (a bind address other than 127.0.0.1, a bad number, a --root that is no folder).
Examples: python3 -I -B scripts/caw-telemetry.py start --background
          python3 -I -B scripts/caw-telemetry.py status
          python3 -I -B scripts/caw-telemetry.py env
          python3 -I -B scripts/caw-telemetry.py stop
"""

import argparse
import datetime
import http.server
import importlib.util
import json
import math
import os
import re
import signal
import socket
import subprocess
import sys
import threading
import time
import zlib

HOST = '127.0.0.1'
# The product's usage log, whose otel_env holds the environment a session sends its telemetry with.
PRODUCT_USAGE_LOG = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'workspace', 'scripts', 'usage-log.py'
)
# The shared helpers of the maintenance: the main root of a work clone (scripts/lib/caw_common.py --help).
CAW_COMMON = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib', 'caw_common.py')
DEFAULT_PORT = 14318
DEFAULT_MAX_BODY = 1048576
MAX_MAX_BODY = 67108864
KEEP_DAYS = 30
STATE = 'receiver.json'
LOG = 'receiver.log'
PATHS = {'/v1/logs': 'logs', '/v1/metrics': 'metrics'}
DAY_FILE = re.compile(r'^(\d{4}-\d{2}-\d{2})\.jsonl$')

ID = re.compile(r'^[A-Za-z0-9._:-]{1,128}$')
NAME = re.compile(r'^[A-Za-z0-9_.:@/\[\]-]{1,128}$')
WORD = re.compile(r'^[A-Za-z_]{1,32}$')
EVENT = re.compile(r'^[A-Za-z0-9_.]{1,64}$')
UNIT = re.compile(r'^[A-Za-z0-9_./{}%-]{1,32}$')
ISO = re.compile(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,9})?(Z|[+-]\d{2}:\d{2})$')

# The allow-list: the attribute key Claude Code sends -> (the key written, its kind). Nothing else is ever written.
KEEP = {
    'session.id': ('session_id', 'id'),
    'tool_name': ('tool_name', 'name'),
    'success': ('success', 'bool'),
    'duration_ms': ('duration_ms', 'number'),
    'model': ('model', 'name'),
    'input_tokens': ('input_tokens', 'int'),
    'output_tokens': ('output_tokens', 'int'),
    'cache_read_tokens': ('cache_read_tokens', 'int'),
    'cache_creation_tokens': ('cache_creation_tokens', 'int'),
    'cost_usd': ('cost_usd', 'number'),
    'type': ('type', 'word'),
}

ENV_KEYS = (
    'CLAUDE_CODE_ENABLE_TELEMETRY',
    'OTEL_LOGS_EXPORTER',
    'OTEL_METRICS_EXPORTER',
    'OTEL_EXPORTER_OTLP_PROTOCOL',
    'OTEL_EXPORTER_OTLP_ENDPOINT',
    'OTEL_LOG_USER_PROMPTS',
    'OTEL_LOG_TOOL_DETAILS',
)


# ---- paths and state ----


def find_main_root(root):
    """The main root of a work clone <main root>/.work/clones/<work>/claude-cli-agents-workspace (the one rule of the
    maintenance, scripts/lib/caw_common.py main_root_of_clone, of this script's tree), or None when root is no such
    clone."""
    spec = importlib.util.spec_from_file_location('caw_common', CAW_COMMON)
    common = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(common)
    return common.main_root_of_clone(os.path.realpath(root))


def default_root():
    """The repository root above scripts/, or the main root when this script runs in a work clone."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return find_main_root(root) or root


def folder_of(root):
    """The folder of the telemetry under root: <root>/logs/telemetry."""
    return os.path.join(root, 'logs', 'telemetry')


def ensure_folder(folder):
    """Creates the telemetry folder (and logs/ above it) when missing; the telemetry folder gets mode 700."""
    os.makedirs(folder, mode=0o700, exist_ok=True)
    os.chmod(folder, 0o700)


def read_state(folder):
    """The receiver.json of folder as a dict, or None when it is missing or does not parse."""
    try:
        with open(os.path.join(folder, STATE), encoding='utf-8') as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or not isinstance(data.get('pid'), int) or not isinstance(data.get('port'), int):
        return None
    return data


def write_state(folder, data):
    """Writes receiver.json atomically with mode 600."""
    path = os.path.join(folder, STATE)
    temp = path + f'.{os.getpid()}.tmp'
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8') as handle:
        json.dump(data, handle)
    os.chmod(temp, 0o600)
    os.replace(temp, path)


def remove_state(folder, pid):
    """Removes receiver.json when it names pid (or any pid when pid is None)."""
    state = read_state(folder)
    if state is None and not os.path.exists(os.path.join(folder, STATE)):
        return
    if pid is None or state is None or state.get('pid') == pid:
        try:
            os.remove(os.path.join(folder, STATE))
        except FileNotFoundError:
            pass


def process_of(pid):
    """(alive, command) of pid from ps: alive is False for a missing or zombie process; portable to macOS."""
    try:
        out = subprocess.run(
            ['ps', '-p', str(pid), '-o', 'stat=', '-o', 'command='],
            capture_output=True,
            text=True,
            check=False,
        ).stdout.strip()
    except OSError:
        return False, ''
    if not out:
        return False, ''
    stat, _, command = out.partition(' ')
    return not stat.startswith('Z'), command.strip()


def receiver_command(command):
    """True when a ps command line runs this script's start (a word whose file name is this script's, and start)."""
    words = command.split()
    mine = os.path.basename(__file__)
    return 'start' in words and any(os.path.basename(word) == mine for word in words)


def is_receiver(pid):
    """True when pid is alive and runs this script's start."""
    alive, command = process_of(pid)
    return alive and receiver_command(command)


def port_answers(port):
    """True when something accepts a TCP connection on 127.0.0.1:port."""
    try:
        with socket.create_connection((HOST, port), timeout=1):
            return True
    except OSError:
        return False


def running(folder):
    """The state of the running receiver of folder, or None when none runs (a stale receiver.json counts as none)."""
    state = read_state(folder)
    if state is None or not is_receiver(state['pid']):
        return None
    return state


# ---- retention ----


def prune(folder, keep_days, today=None):
    """Removes the <yyyy-mm-dd>.jsonl files of folder older than keep_days days; returns the names removed."""
    today = today or datetime.datetime.now(datetime.timezone.utc).date()
    removed = []
    try:
        names = sorted(os.listdir(folder))
    except FileNotFoundError:
        return removed
    for name in names:
        match = DAY_FILE.match(name)
        if not match:
            continue
        try:
            day = datetime.date.fromisoformat(match.group(1))
        except ValueError:
            continue
        if (today - day).days > keep_days:
            os.remove(os.path.join(folder, name))
            removed.append(name)
    return removed


# ---- the allow-list ----


def any_value(value):
    """The scalar of an OTLP JSON AnyValue (stringValue, boolValue, intValue, doubleValue); None for anything else."""
    if not isinstance(value, dict):
        return None
    for key in ('stringValue', 'boolValue', 'intValue', 'doubleValue'):
        if key in value:
            return value[key]
    return None


def attributes(items):
    """The OTLP JSON attribute list items as a dict key -> scalar; malformed entries are skipped."""
    found = {}
    if not isinstance(items, list):
        return found
    for item in items:
        if isinstance(item, dict) and isinstance(item.get('key'), str):
            found[item['key']] = any_value(item.get('value'))
    return found


def as_number(value):
    """value as a finite int or float (a numeric string included), or None."""
    if isinstance(value, bool):
        return None
    if isinstance(value, str):
        if not re.match(r'^-?\d+(\.\d+)?([eE][-+]?\d+)?$', value.strip()):
            return None
        value = float(value) if re.search(r'[.eE]', value) else int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float) and math.isfinite(value):
        return int(value) if value.is_integer() and abs(value) < 2**53 else value
    return None


def convert(kind, value):
    """value converted to kind (id, name, word, bool, int, number), or None when it does not look like one."""
    if kind in ('id', 'name', 'word'):
        pattern = {'id': ID, 'name': NAME, 'word': WORD}[kind]
        return value if isinstance(value, str) and pattern.match(value) else None
    if kind == 'bool':
        if isinstance(value, bool):
            return value
        if isinstance(value, str) and value.lower() in ('true', 'false'):
            return value.lower() == 'true'
        return None
    number = as_number(value)
    if kind == 'int':
        return number if isinstance(number, int) and number >= 0 else None
    return number


def kept(found):
    """The allow-listed attributes of found, renamed and converted; every other key is dropped."""
    out = {}
    for key, (name, kind) in KEEP.items():
        if key in found:
            value = convert(kind, found[key])
            if value is not None:
                out[name] = value
    return out


def iso_time(nanos):
    """An OTLP time in nanoseconds (int or numeric string) as ISO 8601 UTC, or None when it is missing or zero."""
    number = as_number(nanos)
    if not isinstance(number, int) or number <= 0:
        return None
    try:
        moment = datetime.datetime.fromtimestamp(number / 1e9, datetime.timezone.utc)
    except (OverflowError, OSError, ValueError):
        return None
    return moment.strftime('%Y-%m-%dT%H:%M:%S.') + f'{moment.microsecond // 1000:03d}Z'


def now_iso():
    """The current time as ISO 8601 UTC with milliseconds."""
    return iso_time(time.time_ns())


def record_time(item, found):
    """The time of a log record or data point: timeUnixNano, observedTimeUnixNano, event.timestamp, or now."""
    for key in ('timeUnixNano', 'observedTimeUnixNano'):
        found_time = iso_time(item.get(key))
        if found_time:
            return found_time
    stamp = found.get('event.timestamp')
    if isinstance(stamp, str) and ISO.match(stamp):
        return stamp
    return now_iso()


def event_name(record, found):
    """The event of a log record: its body when it is a claude_code.* name, else its event.name, else unknown."""
    body = any_value(record.get('body'))
    if isinstance(body, str) and body.startswith('claude_code.') and EVENT.match(body):
        return body
    name = found.get('event.name')
    if isinstance(name, str) and EVENT.match(name):
        return name
    return 'unknown'


def resources(doc, key):
    """The resource entries of an OTLP JSON export request under key (resourceLogs, resourceMetrics)."""
    entries = doc.get(key) if isinstance(doc, dict) else None
    return [e for e in entries if isinstance(e, dict)] if isinstance(entries, list) else []


def scopes(resource, key):
    """The scope entries of a resource under key (scopeLogs, scopeMetrics)."""
    entries = resource.get(key)
    return [e for e in entries if isinstance(e, dict)] if isinstance(entries, list) else []


def parse_logs(doc):
    """The records to write from an OTLP JSON ExportLogsServiceRequest: one per log record, metadata only."""
    out = []
    for resource in resources(doc, 'resourceLogs'):
        base = attributes((resource.get('resource') or {}).get('attributes'))
        for scope in scopes(resource, 'scopeLogs'):
            items = scope.get('logRecords')
            for record in items if isinstance(items, list) else []:
                if not isinstance(record, dict):
                    continue
                found = dict(base)
                found.update(attributes(record.get('attributes')))
                line = {'signal': 'log', 'event': event_name(record, found), 'time': record_time(record, found)}
                line.update(kept(found))
                out.append(line)
    return out


def point_values(kind, point):
    """The value fields of a data point: value for sum and gauge, count and sum for the histograms and summary."""
    if kind in ('sum', 'gauge'):
        value = as_number(point.get('asInt', point.get('asDouble')))
        return {} if value is None else {'value': value}
    values = {}
    count = as_number(point.get('count'))
    total = as_number(point.get('sum'))
    if count is not None:
        values['count'] = count
    if total is not None:
        values['sum'] = total
    return values


def parse_metrics(doc):
    """The records to write from an OTLP JSON ExportMetricsServiceRequest: one per data point, metadata only."""
    out = []
    for resource in resources(doc, 'resourceMetrics'):
        base = attributes((resource.get('resource') or {}).get('attributes'))
        for scope in scopes(resource, 'scopeMetrics'):
            metrics = scope.get('metrics')
            for metric in metrics if isinstance(metrics, list) else []:
                if not isinstance(metric, dict):
                    continue
                name = metric.get('name')
                name = name if isinstance(name, str) and EVENT.match(name) else 'unknown'
                unit = metric.get('unit')
                for kind in ('sum', 'gauge', 'histogram', 'exponentialHistogram', 'summary'):
                    data = metric.get(kind)
                    if not isinstance(data, dict):
                        continue
                    points = data.get('dataPoints')
                    for point in points if isinstance(points, list) else []:
                        if not isinstance(point, dict):
                            continue
                        found = dict(base)
                        found.update(attributes(point.get('attributes')))
                        line = {'signal': 'metric', 'metric': name, 'time': record_time(point, found)}
                        if isinstance(unit, str) and UNIT.match(unit):
                            line['unit'] = unit
                        line.update(point_values(kind, point))
                        line.update(kept(found))
                        out.append(line)
    return out


# ---- the store ----


class Store:
    """Appends records to <folder>/<yyyy-mm-dd>.jsonl (UTC date of receipt), mode 600, pruning at each new day."""

    def __init__(self, folder, keep_days):
        """Keeps the folder and the retention; nothing is written yet."""
        self.folder = folder
        self.keep_days = keep_days
        self.day = None
        self.lock = threading.Lock()

    def write(self, records):
        """Appends one JSON line per record to the file of today; returns the number written."""
        if not records:
            return 0
        lines = ''.join(json.dumps(r, sort_keys=True, separators=(',', ':')) + '\n' for r in records)
        with self.lock:
            today = datetime.datetime.now(datetime.timezone.utc).date()
            if today != self.day:
                ensure_folder(self.folder)
                prune(self.folder, self.keep_days, today)
                self.day = today
            path = os.path.join(self.folder, f'{today.isoformat()}.jsonl')
            fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
            try:
                os.fchmod(fd, 0o600)
                os.write(fd, lines.encode('utf-8'))
            finally:
                os.close(fd)
        return len(records)


# ---- the server ----


class Receiver(http.server.ThreadingHTTPServer):
    """The OTLP/HTTP JSON receiver, bound to 127.0.0.1 only."""

    daemon_threads = True

    def __init__(self, port, store, max_body):
        """Binds 127.0.0.1:port (0: a free port); refuses to serve when the bound address is not 127.0.0.1."""
        self.store = store
        self.max_body = max_body
        super().__init__((HOST, port), Handler)
        if self.server_address[0] != HOST:
            self.server_close()
            raise OSError(f'bound to {self.server_address[0]}, not {HOST}')


class Handler(http.server.BaseHTTPRequestHandler):
    """Answers POST /v1/logs and /v1/metrics; never logs a request body."""

    timeout = 10
    server_version = 'caw-telemetry'
    sys_version = ''

    def log_message(self, format, *args):  # noqa: A002 - the signature of BaseHTTPRequestHandler
        """Prints nothing per request: the requests are telemetry, never written to the receiver's log."""

    def answer(self, code, payload=None):
        """Sends code with a JSON body (the OTLP success response is {}) and closes the connection."""
        body = json.dumps(payload if payload is not None else {}).encode('utf-8')
        self.close_connection = True
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Connection', 'close')
        self.end_headers()
        self.wfile.write(body)

    def allowed_origin(self):
        """True for a request with no Origin header and a Host of 127.0.0.1 or localhost on this port."""
        if self.headers.get('Origin') is not None:
            return False
        port = self.server.server_address[1]
        host = (self.headers.get('Host') or '').strip().lower()
        return host in (f'{HOST}:{port}', f'localhost:{port}')

    def read_body(self):
        """The request body, inflated when gzip, or (code, message) when it is refused."""
        length = self.headers.get('Content-Length')
        if length is None:
            return 411, 'Content-Length required'
        if not length.strip().isdigit():
            return 400, 'bad Content-Length'
        size = int(length)
        if size > self.server.max_body:
            return 413, f'body over {self.server.max_body} bytes'
        data = self.rfile.read(size)
        encoding = (self.headers.get('Content-Encoding') or 'identity').strip().lower()
        if encoding == 'gzip':
            inflater = zlib.decompressobj(16 + zlib.MAX_WBITS)
            try:
                data = inflater.decompress(data, self.server.max_body + 1)
            except zlib.error:
                return 400, 'bad gzip body'
            if len(data) > self.server.max_body or inflater.unconsumed_tail:
                return 413, f'body over {self.server.max_body} bytes'
        elif encoding != 'identity':
            return 415, 'unsupported Content-Encoding'
        return data

    def do_POST(self):  # noqa: N802 - the name BaseHTTPRequestHandler calls
        """Stores the metadata of an OTLP JSON export request of logs or metrics."""
        if not self.allowed_origin():
            return self.answer(403, {'message': 'only local exporters'})
        signal_name = PATHS.get(self.path.split('?', 1)[0])
        if signal_name is None:
            return self.answer(404, {'message': 'only /v1/logs and /v1/metrics'})
        content_type = (self.headers.get('Content-Type') or '').split(';', 1)[0].strip().lower()
        if content_type != 'application/json':
            return self.answer(415, {'message': 'only application/json (OTEL_EXPORTER_OTLP_PROTOCOL=http/json)'})
        body = self.read_body()
        if isinstance(body, tuple):
            return self.answer(body[0], {'message': body[1]})
        try:
            doc = json.loads(body.decode('utf-8'))
        except (UnicodeDecodeError, ValueError):
            return self.answer(400, {'message': 'body is not JSON'})
        records = parse_logs(doc) if signal_name == 'logs' else parse_metrics(doc)
        try:
            self.server.store.write(records)
        except OSError:
            return self.answer(500, {'message': 'cannot write the telemetry'})
        return self.answer(200, {})


# ---- commands ----


def say(message, stream=None):
    """Prints a line of this script to stdout (or stream)."""
    print(message, file=stream or sys.stdout, flush=True)


def check_host(host):
    """Returns 2 with the reason when host is not 127.0.0.1, else 0."""
    if host != HOST:
        say(f'caw-telemetry: refused bind address {host!r}: the receiver listens only on {HOST}', sys.stderr)
        return 2
    return 0


def serve(root, args):
    """Runs the receiver in the foreground until SIGINT or SIGTERM; returns the exit code."""
    folder = folder_of(root)
    ensure_folder(folder)
    prune(folder, args.keep_days)
    try:
        server = Receiver(args.port, Store(folder, args.keep_days), args.max_body)
    except OSError as error:
        say(f'caw-telemetry: cannot listen on {HOST}:{args.port}: {error}', sys.stderr)
        return 1
    port = server.server_address[1]
    stop = threading.Event()

    def on_signal(signum, frame):
        """Asks the main loop to stop."""
        stop.set()

    signal.signal(signal.SIGTERM, on_signal)
    signal.signal(signal.SIGINT, on_signal)
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    write_state(folder, {'pid': os.getpid(), 'host': HOST, 'port': port, 'started': now_iso()})
    say(f'caw-telemetry: listening on http://{HOST}:{port} (pid {os.getpid()}), writing {folder}')
    try:
        while not stop.wait(0.5):
            pass
    finally:
        server.shutdown()
        server.server_close()
        remove_state(folder, os.getpid())
        say('caw-telemetry: stopped')
    return 0


def start_background(root, args):
    """Starts the receiver as a detached process and waits for its receiver.json; returns the exit code."""
    folder = folder_of(root)
    ensure_folder(folder)
    log_fd = os.open(os.path.join(folder, LOG), os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    command = [
        sys.executable,
        '-I',
        '-B',
        os.path.abspath(__file__),
        '--root',
        root,
        'start',
        '--port',
        str(args.port),
        '--max-body',
        str(args.max_body),
        '--keep-days',
        str(args.keep_days),
    ]
    try:
        child = subprocess.Popen(
            command,
            stdin=subprocess.DEVNULL,
            stdout=log_fd,
            stderr=log_fd,
            start_new_session=True,
            close_fds=True,
        )
    finally:
        os.close(log_fd)
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        state = read_state(folder)
        if state and state['pid'] == child.pid:
            say(f'caw-telemetry: started in the background: pid {child.pid}, http://{HOST}:{state["port"]}')
            return 0
        if child.poll() is not None:
            say(f'caw-telemetry: the receiver did not start; see {os.path.join(folder, LOG)}', sys.stderr)
            return 1
        time.sleep(0.05)
    child.terminate()
    say(f'caw-telemetry: the receiver did not start in 10 s; see {os.path.join(folder, LOG)}', sys.stderr)
    return 1


def cmd_start(root, args):
    """start: refuses another bind address or a second receiver, then serves in the foreground or background."""
    code = check_host(args.host)
    if code:
        return code
    folder = folder_of(root)
    state = running(folder)
    if state:
        say(f'caw-telemetry: already running: pid {state["pid"]}, http://{HOST}:{state["port"]}', sys.stderr)
        return 1
    if args.background:
        return start_background(root, args)
    return serve(root, args)


def cmd_stop(root, args):
    """stop: SIGTERM to the receiver of receiver.json when that pid runs this script; removes the file."""
    folder = folder_of(root)
    state = read_state(folder)
    if state is None:
        remove_state(folder, None)
        say('caw-telemetry: not running')
        return 0
    pid = state['pid']
    alive, command = process_of(pid)
    if not alive:
        remove_state(folder, pid)
        say('caw-telemetry: not running (stale receiver.json removed)')
        return 0
    if not receiver_command(command):
        remove_state(folder, pid)
        say(f'caw-telemetry: pid {pid} is not the receiver; nothing stopped, stale receiver.json removed')
        return 0
    try:
        os.kill(pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    except PermissionError:
        say(f'caw-telemetry: cannot stop pid {pid}: not permitted', sys.stderr)
        return 1
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        if not process_of(pid)[0]:
            remove_state(folder, pid)
            say(f'caw-telemetry: stopped pid {pid}')
            return 0
        time.sleep(0.05)
    say(f'caw-telemetry: pid {pid} did not stop in 10 s', sys.stderr)
    return 1


def cmd_status(root, args):
    """status: the running receiver, exit 0; none, exit 1."""
    folder = folder_of(root)
    state = running(folder)
    if state is None or not port_answers(state['port']):
        say('caw-telemetry: not running')
        return 1
    say(f'caw-telemetry: running: pid {state["pid"]}, http://{HOST}:{state["port"]}, writing {folder}')
    return 0


def env_lines(port):
    """The environment an installed workspace's session needs to send to the receiver on port, as a dict: the
    product's own, usage-log.py otel_env, the one place it is written."""
    spec = importlib.util.spec_from_file_location('caw_usage_log', PRODUCT_USAGE_LOG)
    usage_log = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(usage_log)
    values = usage_log.otel_env(f'http://{HOST}:{port}')
    return {key: values[key] for key in ENV_KEYS}


def cmd_env(root, args):
    """env: prints the environment lines (or --json) for --port, the running receiver's port or the default."""
    port = args.port
    if port is None:
        state = running(folder_of(root))
        port = state['port'] if state else DEFAULT_PORT
    values = env_lines(port)
    if args.json:
        say(json.dumps(values, indent=2))
    else:
        for key, value in values.items():
            say(f'{key}={value}')
    return 0


def port_number(text):
    """argparse type: a TCP port 0-65535 (0: a free port)."""
    if not text.isdigit() or int(text) > 65535:
        raise argparse.ArgumentTypeError(f'not a port: {text!r}')
    return int(text)


def bounded(low, high):
    """argparse type factory: an integer between low and high."""

    def parse(text):
        """Parses text as an integer between low and high."""
        if not text.isdigit() or not low <= int(text) <= high:
            raise argparse.ArgumentTypeError(f'not an integer from {low} to {high}: {text!r}')
        return int(text)

    return parse


def parser():
    """The argument parser of this script."""
    top = argparse.ArgumentParser(
        prog='scripts/caw-telemetry.py',
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        usage=argparse.SUPPRESS,
    )
    top.add_argument('--root', help='the repository root (default: above scripts/, the main root in a work clone)')
    commands = top.add_subparsers(dest='command', required=True)
    start = commands.add_parser('start', help='listen on 127.0.0.1')
    start.add_argument('--background', action='store_true')
    start.add_argument('--host', default=HOST)
    start.add_argument('--port', type=port_number, default=DEFAULT_PORT)
    start.add_argument('--max-body', type=bounded(1, MAX_MAX_BODY), default=DEFAULT_MAX_BODY)
    start.add_argument('--keep-days', type=bounded(1, 3650), default=KEEP_DAYS)
    commands.add_parser('stop', help='stop the receiver')
    commands.add_parser('status', help='print the running receiver')
    env = commands.add_parser('env', help='print the environment of a sending session')
    env.add_argument('--port', type=port_number)
    env.add_argument('--json', action='store_true')
    return top


def main(argv=None):
    """Runs the command of argv; returns the exit code."""
    args = parser().parse_args(argv)
    root = args.root or default_root()
    if not os.path.isdir(root):
        say(f'caw-telemetry: --root is not a folder: {root}', sys.stderr)
        return 2
    root = os.path.abspath(root)
    handlers = {'start': cmd_start, 'stop': cmd_stop, 'status': cmd_status, 'env': cmd_env}
    return handlers[args.command](root, args)


if __name__ == '__main__':
    sys.exit(main())
