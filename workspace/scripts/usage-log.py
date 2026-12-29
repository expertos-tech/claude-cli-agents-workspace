"""The detailed usage log of the workspace (product-urgent-fixes BR-9, BR-10): what the sessions did, recorded by the
hooks with no model involved, metadata only, turned on and off by a flag.

The flag is the file .work/usage-log/on of the workspace root: `on` writes it, `off` removes it, `status` shows the
state, the folder of the log and the days it keeps. With it off, the hooks of rules/agents/settings.json return before
starting Python (their command tests the flag first), nothing is written under logs/usage/ and no subagent ever runs
for the log. With it on, each event is one JSON line appended to logs/usage/<yyyy-mm-dd>.jsonl (the UTC day; the
folder 700, the file 600, a link refused), and the files older than 30 days are removed at each session start.

What a line holds: "t" (UTC time, milliseconds), "event", "session" (its id), "cwd" (relative to the root, "outside"
for a folder out of it), and the fields of the event, each a short label (letters, digits and ._:@/+-[] only; anything
else is dropped), never the text of a prompt, the input or output of a tool, a command, a file content or a path:
  session-start  source, version (bash scripts/aiwp.sh version --exact, one line; none when it fails)
  session-end    reason
  prompt         chars (the length of the message), command (the /name it starts with: a skill or a command)
  tool-start     tool, id (tool_use_id); Skill: skill; Agent: agent (the type), model ("default" when not given),
                 effort
  tool-end       tool, id; Agent: agent_id, model (the one it resolved to), tokens (when the result gives them)
  turn-end       (Stop), then one "message" per message of the person in that turn, read from the transcript
  message        at (its time), queued (sent while the session worked), answered, chars
  subagent-end   agent_id, agent (its type), tokens and model when its transcript is given
  notification   kind (permission, idle, auth, elicitation or other: from notification_type, else from fixed words of
                 the message, never the message itself), tool (the tool a permission is asked for)
  compact        trigger
  hook           (written by scripts/run-cached.py) hook (the script), step (its first word), ms, exit
  refusal        (written by the guards' wrappers) guard, decision (deny, ask, block)
  flow-probe     (written by scripts/flow-probe.py) skill, name (the session name), operations: each one's operation,
                 item, sha, result and checks (ok, fail or skip), never the detail of a failure
  phase          (written by scripts/operation-report.py) operation, name (the phase a skill starts)
The operation entries of scripts/operation-report.py live in logs/usage/operations.jsonl, one per operation (its
numbers and the diagnosis line); prune leaves that file to operation-report.py, which keeps it 30 days.
A tool's duration is tool-end against tool-start of the same id (a start with no end: refused or interrupted); the
hooks run by scripts/run-cached.py time themselves; the durations Claude Code writes into the transcript (the hooks of
SessionStart) are read from there. The state of the "message" events, the point of the transcript the last turn
ended at, lives in .work/usage-log/sessions/<session>.json.

Telemetry (product-urgent-fixes BR-14): `on --otel [<endpoint>]` also points the next sessions of the workspace at a
local OpenTelemetry receiver (the maintenance's scripts/caw-telemetry.py; default http://127.0.0.1:14318; only
http://127.0.0.1:<port> or http://localhost:<port>, anything else refused, exit 2: nothing leaves the machine). It
writes into "env" of .claude/settings.local.json (the person's file, which setup-claude.sh never touches), merged with
what is there, atomically, the file's other keys and mode kept:
  CLAUDE_CODE_ENABLE_TELEMETRY=1  OTEL_LOGS_EXPORTER=otlp  OTEL_METRICS_EXPORTER=otlp
  OTEL_EXPORTER_OTLP_PROTOCOL=http/json  OTEL_EXPORTER_OTLP_ENDPOINT=<endpoint>
  OTEL_LOG_USER_PROMPTS=0  OTEL_LOG_TOOL_DETAILS=0   (the prompts and the content of tool calls stay off)
and records in .work/usage-log/otel.json which keys it set, their values and the values they replaced. `off`, and
`on` without --otel, take back exactly those keys: a value of the person they replaced comes back, a key changed by
hand since stays as it is. `status` shows the endpoint or "telemetry: off". Note that
a session already running keeps its environment: a change of telemetry applies to the next session.
The telemetry is an optional source; the default sources of the log stay the hooks and the transcripts, with no
service running.

Reading (read, or window() for the operation report): the events of a time window from the daily files, and the
records of the transcripts of that window kept only when their "cwd" is the root or a folder under it, compared
exactly, never case-folded (AC-10): two workspaces whose names differ only in case, sharing one transcript folder,
never mix. From them: the tool calls with their durations, the messages of the person and whether each got an answer
(a queued message: a text of the assistant before its next tool call; a typed one: any text before the next typed
one), the subagents with model, effort and tokens, and the hooks with their durations.

Usage: python3 -I -B scripts/usage-log.py on [--otel [<endpoint>]] [--root <dir>]
       python3 -I -B scripts/usage-log.py off|status [--root <dir>]
       python3 -I -B scripts/usage-log.py read --since <time> [--until <time>] [--root <dir>] [--transcripts <dir>]
       python3 -I -B scripts/usage-log.py hook <root>                  (the hooks: the hook JSON on stdin)
       python3 -I -B scripts/usage-log.py guard <root> <guard> <deny|ask|block>   (the guards' wrappers)
<time>: ISO 8601 (2026-12-08T10:00:00Z, a date alone is its midnight UTC) or epoch seconds; --until defaults to now.
--root: the workspace root, default the parent of this script's folder. --transcripts: the folder of the transcripts,
default the one Claude Code keeps for the root (CLAUDE_CONFIG_DIR, else ~/.claude, then projects/<root with every
character but letters and digits made ->).
read prints one JSON object: events, tools, refusals, messages, subagents, hooks; metadata only.
Exit: 0 done (hook and guard always 0, nothing printed: the log never fails a session); 1 a log that cannot be read,
a flag that cannot be written, or a settings file that cannot be read or written (left as it is); 2 a usage error (an
endpoint off the machine included).
Examples: python3 -I -B scripts/usage-log.py on
          python3 -I -B scripts/usage-log.py on --otel http://127.0.0.1:14318
          python3 -I -B scripts/usage-log.py status
"""

import datetime
import json
import os
import re
import stat
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FLAG = os.path.join('.work', 'usage-log', 'on')
STATE = os.path.join('.work', 'usage-log', 'sessions')
LOG_DIR = os.path.join('logs', 'usage')
SETTINGS = os.path.join('.claude', 'settings.local.json')
OTEL_RECORD = os.path.join('.work', 'usage-log', 'otel.json')
OTEL_DEFAULT = 'http://127.0.0.1:14318'
OTEL_ENDPOINT = re.compile(r'http://(?:127\.0\.0\.1|localhost):([1-9][0-9]{0,4})')
NEXT_SESSION = 'a session already running keeps its environment: a change of telemetry applies to the next session'
KEEP_DAYS = 30
STATE_DAYS = 2
EXIT_OK, EXIT_FAIL, EXIT_USAGE = 0, 1, 2
LABEL = re.compile(r'[A-Za-z0-9][A-Za-z0-9._:@/+\[\]-]{0,79}')
STEP = re.compile(r'[a-z][a-z-]{0,30}')
COMMAND = re.compile(r'/([A-Za-z0-9][A-Za-z0-9_:.-]{0,79})(?:\s|$)')
DAY_FILE = re.compile(r'^(\d{4})-(\d\d)-(\d\d)\.jsonl$')
PERMISSION_TOOL = re.compile(r'permission to use ([A-Za-z0-9_]+)')
NOTIFICATION_KINDS = {
    'permission_prompt': 'permission',
    'idle_prompt': 'idle',
    'auth_success': 'auth',
    'elicitation_dialog': 'elicitation',
}
DECISIONS = ('deny', 'ask', 'block')
# How far back a Stop with no state reads its transcript, and how much a turn reads at most.
TAIL_BYTES = 1 << 20
TURN_BYTES = 32 << 20
VERSION_SECONDS = 5
# A prompt the person typed that is no message to answer: the echo of a local command.
NOT_A_MESSAGE = ('<local-command', '<bash-', '<command-name>/effort', '<command-name>/model')


def label(value):
    """Returns value when it is a short label (a name, an id, a model), else None: no free text reaches the log."""
    if isinstance(value, str) and LABEL.fullmatch(value):
        return value
    return None


def is_on(root):
    """True when the flag of the usage log exists at root."""
    return os.path.isfile(os.path.join(root, FLAG))


def stamp(moment):
    """Returns the UTC ISO time, milliseconds, of epoch seconds."""
    when = datetime.datetime.fromtimestamp(moment, datetime.timezone.utc)
    return when.strftime('%Y-%m-%dT%H:%M:%S.') + f'{when.microsecond // 1000:03d}Z'


def parse_time(value):
    """Returns epoch seconds from an ISO time (naive is UTC; a date alone is its midnight) or epoch digits, or None."""
    if isinstance(value, (int, float)):
        return float(value)
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if re.fullmatch(r'\d+(\.\d+)?', text):
        return float(text)
    try:
        moment = datetime.datetime.fromisoformat(text.replace('Z', '+00:00'))
    except ValueError:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=datetime.timezone.utc)
    return moment.timestamp()


def inside(path, root):
    """True when path is root or a folder under it, compared exactly (never case-folded), as given or resolved."""
    if not isinstance(path, str) or not path:
        return False
    for base in {root.rstrip(os.sep) or os.sep, os.path.realpath(root).rstrip(os.sep) or os.sep}:
        if path == base or path.startswith(base + os.sep):
            return True
    return False


def where(cwd, root):
    """Returns cwd relative to root ('.' for the root itself), or 'outside'; never an absolute path."""
    if not inside(cwd, root):
        return 'outside'
    for base in (root, os.path.realpath(root)):
        if cwd == base or cwd.startswith(base.rstrip(os.sep) + os.sep):
            return os.path.relpath(cwd, base)
    return 'outside'  # pragma: no cover - inside() said one of the two holds it


def session_of(data):
    """Returns the session id of the hook JSON, else of CLAUDE_CODE_SESSION_ID, when it is a label."""
    found = label(data.get('session_id')) if isinstance(data, dict) else None
    return found or label(os.environ.get('CLAUDE_CODE_SESSION_ID'))


def append(root, events, now=None):
    """Appends one JSON line per event to logs/usage/<UTC day>.jsonl of root in one write (the file 600, opened with
    no link followed, the folder 700 and no link); each event gets "t" when it has none. Returns the file."""
    moment = now if now is not None else datetime.datetime.now(datetime.timezone.utc).timestamp()
    folder = os.path.join(root, LOG_DIR)
    if os.path.islink(folder) or os.path.islink(os.path.dirname(folder)):
        raise OSError('the folder of the usage log is a link')
    os.makedirs(folder, mode=0o700, exist_ok=True)
    day = datetime.datetime.fromtimestamp(moment, datetime.timezone.utc).strftime('%Y-%m-%d')
    path = os.path.join(folder, day + '.jsonl')
    lines = []
    for event in events:
        record = {'t': stamp(moment), **{k: v for k, v in event.items() if v is not None}}
        lines.append(json.dumps(record, ensure_ascii=True, separators=(',', ':')) + '\n')
    descriptor = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, 'O_NOFOLLOW', 0), 0o600)
    try:
        if os.fstat(descriptor).st_mode & 0o077:
            os.fchmod(descriptor, 0o600)
        os.write(descriptor, ''.join(lines).encode('ascii'))
    finally:
        os.close(descriptor)
    return path


def prune(root, now=None):
    """Removes the daily files older than KEEP_DAYS and the turn states older than STATE_DAYS; returns how many."""
    moment = now if now is not None else datetime.datetime.now(datetime.timezone.utc).timestamp()
    today = datetime.datetime.fromtimestamp(moment, datetime.timezone.utc).date()
    removed = 0
    folder = os.path.join(root, LOG_DIR)
    for name in os.listdir(folder) if os.path.isdir(folder) else []:
        found = DAY_FILE.match(name)
        if not found:
            continue
        try:
            day = datetime.date(*(int(part) for part in found.groups()))
        except ValueError:
            continue
        if (today - day).days > KEEP_DAYS:
            os.unlink(os.path.join(folder, name))
            removed += 1
    states = os.path.join(root, STATE)
    for name in os.listdir(states) if os.path.isdir(states) else []:
        path = os.path.join(states, name)
        if os.path.isfile(path) and moment - os.path.getmtime(path) > STATE_DAYS * 86400:
            os.unlink(path)
            removed += 1
    return removed


def version(root):
    """Returns the exact version of the installation, the one line of bash scripts/aiwp.sh version --exact run at
    root (product-urgent-fixes BR-8), or None when it fails."""
    script = os.path.join(root, 'scripts', 'aiwp.sh')
    if not os.path.isfile(script):
        return None
    try:
        result = subprocess.run(
            ['bash', script, 'version', '--exact'],
            cwd=root,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=VERSION_SECONDS,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    lines = result.stdout.splitlines()
    return label(lines[0].strip()) if result.returncode == 0 and len(lines) == 1 else None


def notification_kind(data):
    """Returns the fixed kind of a notification and the tool a permission is asked for; never its message."""
    kind = NOTIFICATION_KINDS.get(data.get('notification_type'))
    message = data.get('message') if isinstance(data.get('message'), str) else ''
    if kind is None:
        lowered = message.lower()
        if 'permission' in lowered:
            kind = 'permission'
        elif 'waiting for your input' in lowered or 'idle' in lowered:
            kind = 'idle'
        else:
            kind = 'other'
    tool = PERMISSION_TOOL.search(message)
    return kind, (label(tool.group(1)) if tool and kind == 'permission' else None)


def tool_fields(data, post):
    """Returns the fields of a tool-start (post False) or tool-end event: the tool and its id, and the metadata of a
    Skill or an Agent call; no other part of the input or the result."""
    tool_input = data.get('tool_input') if isinstance(data.get('tool_input'), dict) else {}
    tool = label(data.get('tool_name'))
    fields = {'tool': tool, 'id': label(data.get('tool_use_id'))}
    if tool == 'Skill' and not post:
        fields['skill'] = label(tool_input.get('skill'))
    if tool in ('Agent', 'Task') and not post:
        fields['agent'] = label(tool_input.get('subagent_type'))
        fields['model'] = label(tool_input.get('model')) or 'default'
        fields['effort'] = label(tool_input.get('effort'))
    if tool in ('Agent', 'Task') and post:
        response = data.get('tool_response') if isinstance(data.get('tool_response'), dict) else {}
        fields['agent_id'] = label(response.get('agentId'))
        fields['model'] = label(response.get('resolvedModel'))
        tokens = response.get('totalTokens')
        fields['tokens'] = tokens if isinstance(tokens, int) and not isinstance(tokens, bool) else None
    return fields


def read_lines(path, start=0, limit=None, skip_first=False):
    """Returns (records, end): the JSON objects of the complete lines of a file from byte start (skip_first: from the
    line after it, the first one maybe cut), and the byte after the last complete line read. A line that is no JSON
    object is skipped."""
    records = []
    with open(path, 'rb') as handle:
        handle.seek(start)
        data = handle.read(limit) if limit else handle.read()
    cut = data.rfind(b'\n') + 1
    begin = data.find(b'\n') + 1 if skip_first else 0
    for line in data[begin:cut].splitlines():
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if isinstance(record, dict):
            records.append(record)
    return records, start + cut


def text_of(content):
    """Returns the text of a message content: the string, or the text blocks of a list."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return '\n'.join(
            str(block.get('text') or '') for block in content if isinstance(block, dict) and block.get('type') == 'text'
        )
    return ''


def person_message(record):
    """Returns (queued, chars) when a transcript record is a message of the person, else None: a prompt the person
    typed (origin human; queued when it waited for the turn to end), or one sent while the session worked and given
    to it mid-turn (an attachment queued_command of origin human)."""
    origin = record.get('origin') if isinstance(record.get('origin'), dict) else {}
    if record.get('type') == 'attachment':
        attachment = record.get('attachment') if isinstance(record.get('attachment'), dict) else {}
        source = attachment.get('origin') if isinstance(attachment.get('origin'), dict) else {}
        if attachment.get('type') == 'queued_command' and source.get('kind') == 'human':
            prompt = attachment.get('prompt')
            return True, len(prompt) if isinstance(prompt, str) else len(text_of(prompt))
        return None
    if record.get('type') != 'user' or origin.get('kind') != 'human':
        return None
    text = text_of((record.get('message') or {}).get('content'))
    if not text.strip() or text.lstrip().startswith(NOT_A_MESSAGE):
        return None
    return record.get('promptSource') == 'queued', len(text)


def messages(records):
    """Returns each message of the person in the records of the main chain, in order, with whether it got an answer:
    a queued one when a text of the assistant comes before its next tool call; a typed one when any text of the
    assistant comes before the next typed message. Each item: at (epoch), session, queued, answered, chars."""
    found, open_queued, open_typed = [], [], []
    for record in records:
        if record.get('isSidechain'):
            continue
        message = person_message(record)
        if message is not None:
            queued, chars = message
            item = {
                'at': parse_time(record.get('timestamp')),
                'session': label(record.get('sessionId')),
                'queued': queued,
                'answered': False,
                'chars': chars,
            }
            found.append(item)
            if queued:
                open_queued.append(item)
            else:
                open_typed.clear()
                open_typed.append(item)
            continue
        if record.get('type') != 'assistant':
            continue
        for block in (record.get('message') or {}).get('content') or []:
            if not isinstance(block, dict):
                continue
            if block.get('type') == 'text' and str(block.get('text') or '').strip():
                for item in open_queued + open_typed:
                    item['answered'] = True
                open_queued.clear()
                open_typed.clear()
            elif block.get('type') == 'tool_use':
                open_queued.clear()
    return found


def subagent_tokens(records):
    """Returns (model, effort, tokens in, tokens out) of a subagent's records: each API response counted once."""
    seen, model, effort, tokens_in, tokens_out = set(), None, None, 0, 0
    for record in records:
        if record.get('type') != 'assistant':
            continue
        message = record.get('message') or {}
        key = message.get('id') or record.get('uuid')
        model = label(message.get('model')) or model
        effort = label(record.get('effort')) or effort
        if key in seen:
            continue
        seen.add(key)
        usage = message.get('usage') if isinstance(message.get('usage'), dict) else {}
        tokens_in += sum(
            usage.get(k) or 0 for k in ('input_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens')
        )
        tokens_out += usage.get('output_tokens') or 0
    return model, effort, tokens_in, tokens_out


def turn_state(root, session):
    """Returns the path of the turn state of a session, or None for no valid session id."""
    return os.path.join(root, STATE, session + '.json') if session else None


def write_offset(root, session, offset):
    """Records where the transcript of a session was read up to."""
    path = turn_state(root, session)
    if not path:
        return
    os.makedirs(os.path.dirname(path), mode=0o700, exist_ok=True)
    temporary = path + '.tmp'
    with open(temporary, 'w', encoding='utf-8') as handle:
        json.dump({'offset': offset}, handle)
    os.replace(temporary, path)


def read_offset(root, session):
    """Returns the recorded offset of a session's transcript, or None."""
    path = turn_state(root, session)
    try:
        with open(path, encoding='utf-8') as handle:
            offset = json.load(handle).get('offset')
    except (OSError, TypeError, ValueError, AttributeError):
        return None
    return offset if isinstance(offset, int) and not isinstance(offset, bool) and offset >= 0 else None


def transcript_of(data):
    """Returns the transcript path of the hook JSON when it is a regular file, else None."""
    path = data.get('transcript_path')
    return path if isinstance(path, str) and os.path.isfile(path) and not os.path.islink(path) else None


def mark_start(root, data, session):
    """At session start: records the end of the transcript as the point the next turn reads from."""
    path = transcript_of(data)
    write_offset(root, session, os.path.getsize(path) if path else 0)


def turn_messages(root, data, session):
    """At the end of a turn: the "message" events of the transcript since the last turn, the records of this
    workspace and session only; records where it read up to."""
    path = transcript_of(data)
    if not path:
        return []
    size = os.path.getsize(path)
    offset = read_offset(root, session)
    skip_first = False
    if offset is None or offset > size:
        offset, skip_first = max(0, size - TAIL_BYTES), size > TAIL_BYTES
    records, end = read_lines(path, offset, TURN_BYTES, skip_first)
    write_offset(root, session, end)
    own = [r for r in records if inside(r.get('cwd'), root) and (not session or r.get('sessionId') == session)]
    events = []
    for item in messages(own):
        events.append(
            {
                'event': 'message',
                'at': stamp(item['at']) if item['at'] is not None else None,
                'queued': item['queued'],
                'answered': item['answered'],
                'chars': item['chars'],
            }
        )
    return events


def subagent_end(data):
    """The fields of a SubagentStop: its id and type, and its model and tokens when its transcript is given."""
    fields = {'agent_id': label(data.get('agent_id')), 'agent': label(data.get('agent_type'))}
    path = data.get('agent_transcript_path')
    if isinstance(path, str) and os.path.isfile(path) and not os.path.islink(path):
        records, _end = read_lines(path, 0, TURN_BYTES)
        model, effort, tokens_in, tokens_out = subagent_tokens(records)
        fields.update({'model': model, 'effort': effort, 'tokens_in': tokens_in, 'tokens_out': tokens_out})
    return fields


def events_of(root, data):
    """Returns the events one hook call records: one, and at the end of a turn the messages of that turn."""
    name = data.get('hook_event_name')
    session = session_of(data)
    base = {'session': session, 'cwd': where(data.get('cwd') or os.getcwd(), root)}
    if name == 'SessionStart':
        mark_start(root, data, session)
        prune(root)
        return [{'event': 'session-start', **base, 'source': label(data.get('source')), 'version': version(root)}]
    if name == 'SessionEnd':
        return [{'event': 'session-end', **base, 'reason': label(data.get('reason'))}]
    if name == 'UserPromptSubmit':
        prompt = data.get('prompt') if isinstance(data.get('prompt'), str) else ''
        command = COMMAND.match(prompt.lstrip())
        return [{'event': 'prompt', **base, 'chars': len(prompt), 'command': command.group(1) if command else None}]
    if name in ('PreToolUse', 'PostToolUse'):
        post = name == 'PostToolUse'
        return [{'event': 'tool-end' if post else 'tool-start', **base, **tool_fields(data, post)}]
    if name == 'Stop':
        return [{'event': 'turn-end', **base}] + [{**base, **item} for item in turn_messages(root, data, session)]
    if name == 'SubagentStop':
        return [{'event': 'subagent-end', **base, **subagent_end(data)}]
    if name == 'Notification':
        kind, tool = notification_kind(data)
        return [{'event': 'notification', **base, 'kind': kind, 'tool': tool}]
    if name == 'PreCompact':
        return [{'event': 'compact', **base, 'trigger': label(data.get('trigger'))}]
    return [{'event': 'other', **base, 'name': label(name)}]


def cmd_hook(root):
    """The hook: with the flag on, records the events of the hook JSON on stdin; never prints, never fails."""
    try:
        if not is_on(root):
            return EXIT_OK
        data = json.loads(sys.stdin.buffer.read().decode('utf-8'))
        if isinstance(data, dict):
            append(root, events_of(root, data))
    except Exception:  # noqa: BLE001, S110 - the log never fails a session: any error of it is dropped
        pass
    return EXIT_OK


def cmd_guard(root, guard, decision):
    """A guard's refusal or question: the guard and the decision only, never what it judged; never fails."""
    try:
        if is_on(root) and decision in DECISIONS:
            event = {'event': 'refusal', 'session': session_of({}), 'cwd': where(os.getcwd(), root)}
            append(root, [{**event, 'guard': label(guard), 'decision': decision}])
    except Exception:  # noqa: BLE001, S110 - the log never fails a guard
        pass
    return EXIT_OK


def note_hook(root, script, arguments, milliseconds, code):
    """Called by scripts/run-cached.py after a hook it ran, with the flag on: the script, its first word, its
    duration and its exit code. Never raises."""
    try:
        if not is_on(root):
            return
        step = arguments[0] if arguments and isinstance(arguments[0], str) and STEP.fullmatch(arguments[0]) else None
        event = {
            'event': 'hook',
            'session': session_of({}),
            'cwd': where(os.getcwd(), root),
            'hook': label(os.path.basename(script)),
            'step': step,
            'ms': int(milliseconds),
            'exit': code if isinstance(code, int) else None,
        }
        append(root, [event])
    except Exception:  # noqa: BLE001, S110 - the log never fails a hook
        pass


class SettingsError(Exception):
    """A settings file or a telemetry record that cannot be read or written; its text names the problem."""


def loopback_endpoint(value):
    """Returns value when it is http://127.0.0.1:<port> or http://localhost:<port> (port 1-65535), else None: the
    telemetry never leaves the machine (BR-14)."""
    found = OTEL_ENDPOINT.fullmatch(value) if isinstance(value, str) else None
    return value if found and int(found.group(1)) <= 65535 else None


def otel_env(endpoint):
    """The environment a session needs to send its telemetry to the receiver at endpoint, prompts and tool details
    off; the maintenance's scripts/caw-telemetry.py env prints this one (an installation has no caw-telemetry.py)."""
    return {
        'CLAUDE_CODE_ENABLE_TELEMETRY': '1',
        'OTEL_LOGS_EXPORTER': 'otlp',
        'OTEL_METRICS_EXPORTER': 'otlp',
        'OTEL_EXPORTER_OTLP_PROTOCOL': 'http/json',
        'OTEL_EXPORTER_OTLP_ENDPOINT': endpoint,
        'OTEL_LOG_USER_PROMPTS': '0',
        'OTEL_LOG_TOOL_DETAILS': '0',
    }


def read_json_file(path, name):
    """Returns (the JSON object of a regular file, its mode), or ({}, None) when it does not exist; raises
    SettingsError for a link, a file that does not parse or is no JSON object."""
    if not os.path.lexists(path):
        return {}, None
    try:
        info = os.lstat(path)
        if not stat.S_ISREG(info.st_mode):
            raise SettingsError(f'{name} is not a regular file; it was left as it is')
        with open(path, encoding='utf-8') as handle:
            data = json.load(handle)
    except (OSError, ValueError) as problem:
        raise SettingsError(f'{name} cannot be read ({type(problem).__name__}); it was left as it is') from None
    if not isinstance(data, dict):
        raise SettingsError(f'{name} is not a JSON object; it was left as it is')
    return data, stat.S_IMODE(info.st_mode)


def write_json_file(path, data, mode, name):
    """Writes data to path atomically (a temporary file in the same folder, then renamed), 2-space indent, with mode
    (None: a new file, 666 under the umask); raises SettingsError."""
    temporary = f'{path}.tmp.{os.getpid()}'
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o666 if mode is None else mode)
        with os.fdopen(descriptor, 'w', encoding='utf-8') as handle:
            json.dump(data, handle, indent=2)
            handle.write('\n')
            handle.flush()
            os.fsync(handle.fileno())
        if mode is not None:
            os.chmod(temporary, mode)
        os.replace(temporary, path)
    except OSError as problem:
        if os.path.lexists(temporary):
            os.unlink(temporary)
        raise SettingsError(f'cannot write {name} ({problem.strerror or type(problem).__name__})') from None


def read_settings(root):
    """Returns (the settings object of root, its mode, its env as a new dict); raises SettingsError, an env that is no
    JSON object included."""
    data, mode = read_json_file(os.path.join(root, SETTINGS), SETTINGS)
    env = data.get('env', {})
    if not isinstance(env, dict):
        raise SettingsError(f'"env" of {SETTINGS} is not a JSON object; it was left as it is')
    return data, mode, dict(env)


def read_record(root):
    """Returns the telemetry record of root ({'endpoint', 'set', 'before', 'created'}), or None when there is none or
    it is not a valid one."""
    try:
        record, _mode = read_json_file(os.path.join(root, OTEL_RECORD), OTEL_RECORD)
    except SettingsError:
        return None
    pairs = (record.get('set'), record.get('before'))
    if not all(isinstance(m, dict) and all(isinstance(v, str) for v in m.values()) for m in pairs):
        return None
    return record if isinstance(record.get('endpoint'), str) and record['set'] else None


def without_otel(env, record):
    """Returns env with the keys of record taken back: each key still holding the value it set gets the value it
    replaced, or is removed; a key changed by hand since stays as it is."""
    env = dict(env)
    for key, value in record['set'].items():
        if env.get(key) != value:
            continue
        if key in record['before']:
            env[key] = record['before'][key]
        else:
            env.pop(key)
    return env


def set_otel(root, endpoint):
    """Points the next sessions of root at the receiver at endpoint (None: takes back what an earlier call set, and
    nothing else). The record is written before the settings and put back when they cannot be written; raises
    SettingsError."""
    record = read_record(root)
    if endpoint is None and record is None:
        return
    data, mode, env = read_settings(root)
    created = record['created'] if record else 'env' not in data
    if record:
        env = without_otel(env, record)
    record_path = os.path.join(root, OTEL_RECORD)
    if endpoint is None:
        if env or not created:
            data['env'] = env
        else:
            data.pop('env', None)
        write_json_file(os.path.join(root, SETTINGS), data, mode, SETTINGS)
        try:
            os.unlink(record_path)
        except OSError:
            pass  # values compared at the next take-back: a stale record changes nothing
        return
    wanted = otel_env(endpoint)
    fresh = {'endpoint': endpoint, 'set': wanted, 'before': {k: env[k] for k in wanted if k in env}, 'created': created}
    write_json_file(record_path, fresh, 0o600, OTEL_RECORD)
    data['env'] = {**env, **wanted}
    try:
        write_json_file(os.path.join(root, SETTINGS), data, mode, SETTINGS)
    except SettingsError:
        if record:
            write_json_file(record_path, record, 0o600, OTEL_RECORD)
        else:
            os.unlink(record_path)
        raise


def telemetry_state(root):
    """The telemetry line of status: the endpoint, off, or a record whose keys were changed by hand."""
    record = read_record(root)
    if record is None:
        return 'off'
    try:
        _data, _mode, env = read_settings(root)
    except SettingsError as problem:
        return f'unknown ({problem})'
    if all(env.get(key) == value for key, value in record['set'].items()):
        return record['endpoint']
    return f'changed by hand in {SETTINGS} (set for {record["endpoint"]}; off takes back what still holds its values)'


def cmd_switch(root, state, otel=None):
    """on, off or status of the flag, and of the telemetry of the next sessions (otel: the endpoint of `on --otel`;
    `on` without it and `off` take back what an earlier --otel set); prints the state, the folder of the log, the
    days it keeps and the telemetry."""
    flag = os.path.join(root, FLAG)
    try:
        if otel is not None:
            set_otel(root, otel)
        if state == 'on' and not os.path.isfile(flag):
            os.makedirs(os.path.dirname(flag), exist_ok=True)
            with open(flag, 'w', encoding='utf-8') as handle:
                handle.write('on\n')
        elif state == 'off' and os.path.lexists(flag):
            os.unlink(flag)
    except SettingsError as problem:
        print(f'error: telemetry not changed: {problem}', file=sys.stderr)
        return EXIT_FAIL
    except OSError as problem:
        print(f'error: cannot change {FLAG}: {problem.strerror or type(problem).__name__}', file=sys.stderr)
        return EXIT_FAIL
    code = EXIT_OK
    if otel is None and state in ('on', 'off'):
        try:
            set_otel(root, None)
        except SettingsError as problem:
            print(f'error: telemetry not taken back: {problem}', file=sys.stderr)
            code = EXIT_FAIL
    folder = os.path.join(root, LOG_DIR)
    files = sorted(n for n in os.listdir(folder) if DAY_FILE.match(n)) if os.path.isdir(folder) else []
    print(f'usage log: {"on" if is_on(root) else "off"}')
    print(f'flag: {FLAG}')
    print(f'folder: {LOG_DIR}/ ({len(files)} daily files{", last " + files[-1] if files else ""})')
    print(f'kept: {KEEP_DAYS} days')
    print(f'telemetry: {telemetry_state(root)}')
    print(f'note: {NEXT_SESSION}')
    return code


def transcripts_folder(root):
    """Returns the folder where Claude Code keeps the transcripts of the sessions opened at root."""
    base = os.environ.get('CLAUDE_CONFIG_DIR') or os.path.join(os.path.expanduser('~'), '.claude')
    return os.path.join(base, 'projects', re.sub(r'[^A-Za-z0-9]', '-', os.path.realpath(root)))


def log_events(root, since, until):
    """Returns the events of the log in (since, until], each with "at" (epoch), in time order."""
    folder = os.path.join(root, LOG_DIR)
    first = datetime.datetime.fromtimestamp(since, datetime.timezone.utc).date() - datetime.timedelta(days=1)
    last = datetime.datetime.fromtimestamp(until, datetime.timezone.utc).date() + datetime.timedelta(days=1)
    found = []
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        day = DAY_FILE.match(name)
        if not day or not first.isoformat() <= name[:10] <= last.isoformat():
            continue
        records, _end = read_lines(os.path.join(folder, name))
        for record in records:
            moment = parse_time(record.get('t'))
            if moment is not None and since < moment <= until:
                found.append({**record, 'at': moment})
    return sorted(found, key=lambda event: event['at'])


def transcript_records(root, since, until, folder):
    """Returns the transcript records of (since, until] whose cwd is root or under it (exact comparison, AC-10), from
    the sessions of folder and their subagents, in time order; files untouched since the window opened are skipped."""
    paths = []
    for current, _folders, files in os.walk(folder) if os.path.isdir(folder) else []:
        paths += [os.path.join(current, name) for name in files if name.endswith('.jsonl')]
    found = []
    for path in sorted(paths):
        try:
            if os.path.getmtime(path) <= since:
                continue
            records, _end = read_lines(path)
        except OSError:
            continue
        for record in records:
            moment = parse_time(record.get('timestamp'))
            if moment is not None and since < moment <= until and inside(record.get('cwd'), root):
                found.append({**record, '_at': moment})
    return sorted(found, key=lambda record: record['_at'])


def tools(events):
    """Returns each tool call of the events: tool-start paired with the tool-end of the same id, with its duration
    in ms (None: no end, a call refused or interrupted), and the Skill and Agent fields of its start."""
    ends = {(e.get('session'), e.get('id')): e for e in events if e.get('event') == 'tool-end' and e.get('id')}
    found = []
    for start in (e for e in events if e.get('event') == 'tool-start'):
        end = ends.get((start.get('session'), start.get('id'))) if start.get('id') else None
        item = {k: v for k, v in start.items() if k not in ('t', 'event')}
        item['ms'] = int((end['at'] - start['at']) * 1000) if end else None
        if end:
            item.update({k: end[k] for k in ('agent_id', 'tokens') if k in end})
        found.append(item)
    return found


def subagents(records):
    """Returns each subagent of the transcript records (the sidechain records with an agentId): session, model,
    effort, tokens in and out, first and last time."""
    groups = {}
    for record in records:
        agent = record.get('agentId') if record.get('isSidechain') else None
        if label(agent):
            groups.setdefault(agent, []).append(record)
    found = []
    for agent, items in groups.items():
        model, effort, tokens_in, tokens_out = subagent_tokens(items)
        found.append(
            {
                'agent_id': agent,
                'session': label(items[0].get('sessionId')),
                'model': model,
                'effort': effort,
                'tokens_in': tokens_in,
                'tokens_out': tokens_out,
                'start': items[0]['_at'],
                'end': items[-1]['_at'],
            }
        )
    return found


def hooks(events, records):
    """Returns each hook run with its duration: the hook events of the log (run-cached.py) and the hook attachments
    of the transcript that carry durationMs (Claude Code writes them for SessionStart)."""
    found = [
        {'at': e['at'], 'session': e.get('session'), 'hook': e.get('hook'), 'step': e.get('step'), 'ms': e.get('ms')}
        for e in events
        if e.get('event') == 'hook'
    ]
    for record in records:
        attachment = record.get('attachment') if record.get('type') == 'attachment' else None
        if isinstance(attachment, dict) and str(attachment.get('type') or '').startswith('hook_'):
            milliseconds = attachment.get('durationMs')
            if isinstance(milliseconds, int):
                found.append(
                    {
                        'at': record['_at'],
                        'session': label(record.get('sessionId')),
                        'hook': label(attachment.get('hookName')),
                        'step': label(attachment.get('hookEvent')),
                        'ms': milliseconds,
                    }
                )
    return sorted(found, key=lambda item: item['at'])


def window(root, since, until, transcripts=None):
    """The reader of the operation report (step6): the usage log events and the transcript records of one workspace in
    (since, until], epoch seconds. Returns {'events', 'records', 'tools', 'refusals', 'messages', 'subagents',
    'hooks'}: 'records' are the raw transcript records (content included, for in-process use only; each with '_at'),
    filtered by cwd (AC-10); the rest is metadata."""
    events = log_events(root, since, until)
    records = transcript_records(root, since, until, transcripts or transcripts_folder(root))
    return {
        'events': events,
        'records': records,
        'tools': tools(events),
        'refusals': [e for e in events if e.get('event') == 'refusal'],
        'messages': messages(records),
        'subagents': subagents(records),
        'hooks': hooks(events, records),
    }


def cmd_read(root, since, until, transcripts):
    """Prints the window as one JSON object, metadata only (the raw transcript records left out)."""
    try:
        found = window(root, since, until, transcripts)
    except OSError as problem:
        print(f'error: cannot read the usage log: {problem.strerror or type(problem).__name__}', file=sys.stderr)
        return EXIT_FAIL
    found.pop('records')
    print(json.dumps(found, ensure_ascii=True, sort_keys=True))
    return EXIT_OK


def usage_error(message):
    """Prints a usage error and returns its exit code."""
    print(f'error: {message} (--help)', file=sys.stderr)
    return EXIT_USAGE


def option_values(arguments, names):
    """Returns {name: value} of the --name value options, or a string naming the problem."""
    found, rest = {}, list(arguments)
    while rest:
        word = rest.pop(0)
        if word not in names or not rest:
            return f'unknown or incomplete option: {word}'
        found[word] = rest.pop(0)
    return found


def switch_options(command, arguments):
    """Returns {name: value} of the options of on, off and status (--root <dir>; for on, --otel [<endpoint>], the
    endpoint checked), or a string naming the problem."""
    found, rest = {}, list(arguments)
    while rest:
        word = rest.pop(0)
        if word == '--root' and rest and '--root' not in found:
            found['--root'] = rest.pop(0)
        elif word == '--otel' and command == 'on' and '--otel' not in found:
            given = rest.pop(0) if rest and not rest[0].startswith('--') else OTEL_DEFAULT
            if loopback_endpoint(given) is None:
                return (
                    f'--otel takes only http://127.0.0.1:<port> or http://localhost:<port>, not {given!r}: '
                    'nothing leaves the machine'
                )
            found['--otel'] = given
        else:
            return f'unknown or incomplete option: {word}'
    return found


def main(argv=None):
    """Entry point; returns the exit code."""
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] in ('--help', '-h'):
        print(__doc__, file=sys.stdout if argv else sys.stderr)
        return EXIT_OK if argv else EXIT_USAGE
    command, rest = argv[0], argv[1:]
    if command == 'hook':
        return cmd_hook(rest[0]) if len(rest) == 1 else usage_error('hook needs the workspace root')
    if command == 'guard':
        return cmd_guard(*rest) if len(rest) == 3 else usage_error('guard needs the root, the guard and the decision')
    if command in ('on', 'off', 'status'):
        options = switch_options(command, rest)
        if isinstance(options, str):
            return usage_error(options)
        return cmd_switch(options.get('--root', ROOT), command, options.get('--otel'))
    if command == 'read':
        options = option_values(rest, ('--root', '--since', '--until', '--transcripts'))
        if isinstance(options, str):
            return usage_error(options)
        since = parse_time(options.get('--since'))
        until = parse_time(options.get('--until', str(datetime.datetime.now(datetime.timezone.utc).timestamp())))
        if since is None or until is None:
            return usage_error('read needs --since, and --until when given, as an ISO time or epoch seconds')
        return cmd_read(options.get('--root', ROOT), since, until, options.get('--transcripts'))
    return usage_error(f'unknown command: {command}')


if __name__ == '__main__':
    sys.exit(main())
