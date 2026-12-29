"""Scenarios of scripts/caw-telemetry.py, the local receiver of Claude Code OpenTelemetry (product-urgent-fixes BR-14 /
AC-14): each starts the receiver on a free port of 127.0.0.1 in a throwaway root, posts invented OTLP JSON and reads
what it stored. Run: python3 -I -B scripts/tests/test-caw-telemetry.py
"""

import datetime
import gzip
import http.client
import importlib.util
import json
import os
import socket
import stat
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
# The script under test, in scripts/, one level above this suite (scripts/tests/).
SCRIPT = os.path.join(os.path.dirname(HERE), 'caw-telemetry.py')
SPEC = importlib.util.spec_from_file_location('caw_telemetry_under_test', SCRIPT)
telemetry = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(telemetry)

# Invented content that must never reach the disk.
SECRETS = (
    'SECRET-PROMPT-deploy billing-api',
    'SECRET-INPUT-cat /etc/acme.conf',
    'SECRET-PARAMS-rm -rf build',
    'SECRET-OUTPUT-file content of acme',
    'SECRET-ERROR-at /srv/acme/app.py',
    'someone@example.com',
)
SESSION = '0b6f3c1e-7a1d-4c2e-9f00-acme00000001'


def attr(key, value):
    """An OTLP JSON attribute of key with a string, bool, int or float value."""
    if isinstance(value, bool):
        return {'key': key, 'value': {'boolValue': value}}
    if isinstance(value, int):
        return {'key': key, 'value': {'intValue': str(value)}}
    if isinstance(value, float):
        return {'key': key, 'value': {'doubleValue': value}}
    return {'key': key, 'value': {'stringValue': value}}


def logs_request(event, attributes):
    """An OTLP JSON ExportLogsServiceRequest with one log record of event (claude_code.<event>) and attributes."""
    return {
        'resourceLogs': [
            {
                'resource': {'attributes': [attr('service.name', 'claude-code'), attr('user.email', SECRETS[5])]},
                'scopeLogs': [
                    {
                        'scope': {'name': 'com.anthropic.claude_code.events'},
                        'logRecords': [
                            {
                                'timeUnixNano': '1796725800000000000',
                                'body': {'stringValue': f'claude_code.{event}'},
                                'attributes': [attr('event.name', event), attr('session.id', SESSION), *attributes],
                            }
                        ],
                    }
                ],
            }
        ]
    }


TOOL_RESULT = logs_request(
    'tool_result',
    [
        attr('tool_name', 'Bash'),
        attr('success', 'true'),
        attr('duration_ms', 42),
        attr('tool_input', SECRETS[1]),
        attr('tool_parameters', SECRETS[2]),
        attr('tool_output', SECRETS[3]),
        attr('error', SECRETS[4]),
        attr('prompt', SECRETS[0]),
    ],
)

METRICS = {
    'resourceMetrics': [
        {
            'resource': {'attributes': [attr('service.name', 'claude-code')]},
            'scopeMetrics': [
                {
                    'metrics': [
                        {
                            'name': 'claude_code.token.usage',
                            'unit': 'tokens',
                            'sum': {
                                'aggregationTemporality': 2,
                                'isMonotonic': True,
                                'dataPoints': [
                                    {
                                        'timeUnixNano': '1796725800000000000',
                                        'asInt': '1200',
                                        'attributes': [
                                            attr('session.id', SESSION),
                                            attr('model', 'claude-opus-5-5'),
                                            attr('type', 'input'),
                                            attr('user.email', SECRETS[5]),
                                        ],
                                    }
                                ],
                            },
                        },
                        {
                            'name': 'claude_code.cost.usage',
                            'unit': 'USD',
                            'sum': {
                                'dataPoints': [
                                    {
                                        'timeUnixNano': '1796725800000000000',
                                        'asDouble': 0.25,
                                        'attributes': [attr('session.id', SESSION), attr('model', 'claude-opus-5-5')],
                                    }
                                ]
                            },
                        },
                    ]
                }
            ],
        }
    ]
}


def cli(root, *args):
    """Runs the script with --root root and args; returns the completed process (text)."""
    return subprocess.run(
        [sys.executable, '-I', '-B', SCRIPT, '--root', root, *args],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )


def folder(root):
    """The telemetry folder of root."""
    return os.path.join(root, 'logs', 'telemetry')


def stored(root):
    """The records stored under root, from every day file."""
    lines = []
    for name in sorted(os.listdir(folder(root))):
        if name.endswith('.jsonl'):
            with open(os.path.join(folder(root), name), encoding='utf-8') as handle:
                lines.extend(json.loads(line) for line in handle if line.strip())
    return lines


def raw(root):
    """Every byte of the day files under root, as text."""
    text = ''
    for name in sorted(os.listdir(folder(root))):
        if name.endswith('.jsonl'):
            with open(os.path.join(folder(root), name), encoding='utf-8') as handle:
                text += handle.read()
    return text


def post(port, path, body, headers=None):
    """POSTs body (bytes, or an object sent as JSON) to 127.0.0.1:port; returns the status code."""
    data = body if isinstance(body, bytes) else json.dumps(body).encode('utf-8')
    sent = {'Content-Type': 'application/json'}
    sent.update(headers or {})
    connection = http.client.HTTPConnection('127.0.0.1', port, timeout=10)
    try:
        connection.request('POST', path, body=data, headers=sent)
        response = connection.getresponse()
        response.read()
        return response.status
    finally:
        connection.close()


class Receiving(unittest.TestCase):
    """A receiver started in the background on a free port of a throwaway root."""

    max_body = None

    def setUp(self):
        """Makes the throwaway root and starts the receiver; its stop is a cleanup."""
        self.temp = tempfile.TemporaryDirectory()
        self.root = self.temp.name
        self.addCleanup(self.temp.cleanup)
        extra = ['--max-body', str(self.max_body)] if self.max_body else []
        started = cli(self.root, 'start', '--background', '--port', '0', *extra)
        self.assertEqual(started.returncode, 0, started.stdout + started.stderr)
        self.addCleanup(cli, self.root, 'stop')
        with open(os.path.join(folder(self.root), 'receiver.json'), encoding='utf-8') as handle:
            self.state = json.load(handle)
        self.port = self.state['port']


class Stores(Receiving):
    """What the receiver keeps of a log record and of the metrics."""

    def test_tool_result_kept_with_duration_and_no_content(self):
        """product-urgent-fixes BR-14 / AC-14: a tool_result is stored with its tool, success and duration; the
        prompt, the tool input, parameters and output, the error and the e-mail never reach the disk."""
        self.assertEqual(post(self.port, '/v1/logs', TOOL_RESULT), 200)
        self.assertEqual(
            stored(self.root),
            [
                {
                    'signal': 'log',
                    'event': 'claude_code.tool_result',
                    'time': '2026-12-08T10:30:00.000Z',
                    'session_id': SESSION,
                    'tool_name': 'Bash',
                    'success': True,
                    'duration_ms': 42,
                }
            ],
        )
        text = raw(self.root)
        for secret in SECRETS:
            self.assertNotIn(secret, text)

    def test_user_prompt_event_kept_without_prompt(self):
        """product-urgent-fixes BR-14 / AC-14: a user_prompt event keeps its name and session, never the prompt."""
        request = logs_request('user_prompt', [attr('prompt', SECRETS[0]), attr('prompt_length', 33)])
        self.assertEqual(post(self.port, '/v1/logs', request), 200)
        [line] = stored(self.root)
        self.assertEqual(set(line), {'signal', 'event', 'time', 'session_id'})
        self.assertEqual(line['event'], 'claude_code.user_prompt')
        self.assertNotIn(SECRETS[0], raw(self.root))

    def test_metrics_kept_as_data_points(self):
        """product-urgent-fixes BR-14 / AC-14: the token and cost metrics keep their value, model, type and
        session; the e-mail of a data point is dropped."""
        self.assertEqual(post(self.port, '/v1/metrics', METRICS), 200)
        tokens, cost = stored(self.root)
        self.assertEqual(
            tokens,
            {
                'signal': 'metric',
                'metric': 'claude_code.token.usage',
                'time': '2026-12-08T10:30:00.000Z',
                'unit': 'tokens',
                'value': 1200,
                'session_id': SESSION,
                'model': 'claude-opus-5-5',
                'type': 'input',
            },
        )
        self.assertEqual((cost['metric'], cost['value'], cost['unit']), ('claude_code.cost.usage', 0.25, 'USD'))
        self.assertNotIn(SECRETS[5], raw(self.root))

    def test_gzip_body_accepted(self):
        """product-urgent-fixes BR-14 / AC-14: a gzip body within the limit is inflated and stored."""
        body = gzip.compress(json.dumps(TOOL_RESULT).encode('utf-8'))
        self.assertEqual(post(self.port, '/v1/logs', body, {'Content-Encoding': 'gzip'}), 200)
        self.assertEqual(stored(self.root)[0]['tool_name'], 'Bash')

    def test_files_are_private(self):
        """product-urgent-fixes BR-14 / AC-14: the day file and receiver.json are mode 600, the folder 700."""
        self.assertEqual(post(self.port, '/v1/logs', TOOL_RESULT), 200)
        day = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
        for name in (f'{day}.jsonl', 'receiver.json'):
            mode = stat.S_IMODE(os.stat(os.path.join(folder(self.root), name)).st_mode)
            self.assertEqual(mode, 0o600, name)
        self.assertEqual(stat.S_IMODE(os.stat(folder(self.root)).st_mode), 0o700)


class Refuses(Receiving):
    """What the receiver refuses, storing nothing."""

    max_body = 2048

    def assert_nothing_stored(self):
        """No record was stored."""
        self.assertEqual(stored(self.root), [])

    def test_body_over_the_limit(self):
        """product-urgent-fixes BR-14 / AC-14: a body over --max-body gets 413 and nothing is stored."""
        big = logs_request('tool_result', [attr('tool_name', 'Bash'), attr('padding', 'x' * 4096)])
        self.assertEqual(post(self.port, '/v1/logs', big), 413)
        self.assert_nothing_stored()

    def test_gzip_bomb_over_the_limit(self):
        """product-urgent-fixes BR-14 / AC-14: a small gzip body that inflates beyond --max-body gets 413."""
        body = gzip.compress(b'{"resourceLogs": [], "pad": "' + b' ' * 100000 + b'"}')
        self.assertLess(len(body), 2048)
        self.assertEqual(post(self.port, '/v1/logs', body, {'Content-Encoding': 'gzip'}), 413)
        self.assert_nothing_stored()

    def test_browser_and_rebinding_requests(self):
        """product-urgent-fixes BR-14 / AC-14: an Origin header or another Host (a web page) gets 403."""
        self.assertEqual(post(self.port, '/v1/logs', TOOL_RESULT, {'Origin': 'https://example.com'}), 403)
        self.assertEqual(post(self.port, '/v1/logs', TOOL_RESULT, {'Host': f'example.com:{self.port}'}), 403)
        self.assert_nothing_stored()

    def test_other_paths_types_and_bad_json(self):
        """product-urgent-fixes BR-14 / AC-14: another path 404, protobuf 415, broken JSON 400."""
        self.assertEqual(post(self.port, '/v1/traces', TOOL_RESULT), 404)
        self.assertEqual(post(self.port, '/v1/logs', b'\x0a\x00', {'Content-Type': 'application/x-protobuf'}), 415)
        self.assertEqual(post(self.port, '/v1/logs', b'{not json'), 400)
        self.assert_nothing_stored()

    def test_second_start_refused(self):
        """product-urgent-fixes BR-14 / AC-14: a second receiver of the same root is refused, exit 1."""
        again = cli(self.root, 'start', '--background', '--port', '0')
        self.assertEqual(again.returncode, 1, again.stdout + again.stderr)
        self.assertIn('already running', again.stderr)


class Loopback(Receiving):
    """The receiver listens only on 127.0.0.1."""

    def test_state_names_loopback(self):
        """product-urgent-fixes BR-14 / AC-14: receiver.json records 127.0.0.1 and the port that answers."""
        self.assertEqual(self.state['host'], '127.0.0.1')
        self.assertTrue(telemetry.port_answers(self.port))

    def test_not_reachable_on_the_machine_address(self):
        """product-urgent-fixes BR-14 / AC-14: the port does not answer on the machine's network address, the one
        another machine would use."""
        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            probe.connect(('192.0.2.1', 9))  # a documentation address; UDP connect sends nothing
            address = probe.getsockname()[0]
        except OSError:
            address = None
        finally:
            probe.close()
        if not address or address.startswith('127.') or address == '0.0.0.0':
            self.skipTest('no network address on this machine')
        with self.assertRaises(OSError):
            socket.create_connection((address, self.port), timeout=2).close()


class BindAddress(unittest.TestCase):
    """Any bind address other than 127.0.0.1 is refused."""

    def test_other_hosts_refused(self):
        """product-urgent-fixes BR-14 / AC-14: start --host 0.0.0.0, ::, localhost or a LAN address exits 2 and
        nothing listens."""
        with tempfile.TemporaryDirectory() as root:
            for host in ('0.0.0.0', '::', 'localhost', '192.0.2.10', '127.0.0.2'):
                result = cli(root, 'start', '--host', host, '--port', '0')
                self.assertEqual(result.returncode, 2, (host, result.stdout, result.stderr))
                self.assertIn('listens only on 127.0.0.1', result.stderr)
                self.assertFalse(os.path.exists(os.path.join(folder(root), 'receiver.json')), host)

    def test_server_binds_loopback(self):
        """product-urgent-fixes BR-14 / AC-14: the server class binds 127.0.0.1 whatever port it gets."""
        with tempfile.TemporaryDirectory() as root:
            server = telemetry.Receiver(0, telemetry.Store(folder(root), 30), 1024)
            try:
                self.assertEqual(server.server_address[0], '127.0.0.1')
            finally:
                server.server_close()


class Lifecycle(unittest.TestCase):
    """status, stop and the retention."""

    def test_status_and_stop(self):
        """product-urgent-fixes BR-14 / AC-14: status exits 1 before the start, 0 while it runs; stop stops it,
        removes receiver.json, and a second stop is a no-op."""
        with tempfile.TemporaryDirectory() as root:
            self.assertEqual(cli(root, 'status').returncode, 1)
            self.assertEqual(cli(root, 'start', '--background', '--port', '0').returncode, 0)
            with open(os.path.join(folder(root), 'receiver.json'), encoding='utf-8') as handle:
                port = json.load(handle)['port']
            status = cli(root, 'status')
            self.assertEqual(status.returncode, 0, status.stdout)
            self.assertIn(f'http://127.0.0.1:{port}', status.stdout)
            stopped = cli(root, 'stop')
            self.assertEqual(stopped.returncode, 0, stopped.stdout + stopped.stderr)
            self.assertIn('stopped', stopped.stdout)
            self.assertFalse(os.path.exists(os.path.join(folder(root), 'receiver.json')))
            self.assertFalse(telemetry.port_answers(port))
            self.assertEqual(cli(root, 'status').returncode, 1)
            again = cli(root, 'stop')
            self.assertEqual((again.returncode, again.stdout.strip()), (0, 'caw-telemetry: not running'))

    def test_stale_state_is_not_a_receiver(self):
        """product-urgent-fixes BR-14 / AC-14: a receiver.json whose pid is not the receiver is never signalled."""
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(folder(root))
            with open(os.path.join(folder(root), 'receiver.json'), 'w', encoding='utf-8') as handle:
                json.dump({'pid': os.getpid(), 'host': '127.0.0.1', 'port': 1}, handle)
            self.assertEqual(cli(root, 'status').returncode, 1)
            stopped = cli(root, 'stop')
            self.assertEqual(stopped.returncode, 0)
            self.assertIn('not the receiver', stopped.stdout)

    def test_retention_at_start(self):
        """product-urgent-fixes BR-14 / AC-14: the start removes the day files older than 30 days and keeps the
        rest and any other file."""
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(folder(root))
            today = datetime.datetime.now(datetime.timezone.utc).date()
            names = {days: f'{(today - datetime.timedelta(days=days)).isoformat()}.jsonl' for days in (45, 31, 30, 2)}
            for name in [*names.values(), 'notes.txt']:
                with open(os.path.join(folder(root), name), 'w', encoding='utf-8') as handle:
                    handle.write('{}\n')
            self.assertEqual(cli(root, 'start', '--background', '--port', '0').returncode, 0)
            self.addCleanup(cli, root, 'stop')
            left = set(os.listdir(folder(root)))
            self.assertNotIn(names[45], left)
            self.assertNotIn(names[31], left)
            self.assertIn(names[30], left)
            self.assertIn(names[2], left)
            self.assertIn('notes.txt', left)
            cli(root, 'stop')

    def test_prune_boundaries(self):
        """product-urgent-fixes BR-14 / AC-14: prune keeps --keep-days days and removes the day after."""
        with tempfile.TemporaryDirectory() as root:
            today = datetime.date(2026, 12, 8)
            for name in ('2026-11-08.jsonl', '2026-11-07.jsonl', '2026-13-01.jsonl'):
                open(os.path.join(root, name), 'w').close()
            self.assertEqual(telemetry.prune(root, 30, today), ['2026-11-07.jsonl'])


class MainRoot(unittest.TestCase):
    """The root the telemetry lives under: the main root of a work clone, the one rule of scripts/lib/caw_common.py."""

    def test_find_main_root_is_the_shared_rule(self):
        """aiwp-cmds-switch BR-6: a work clone of the shape the command makes (a work name, the clone's name, a main
        root holding scripts/caw-work.sh) gives its main root; a work off the work-name pattern, another clone name or a
        main root with no command gives None, as scripts/lib/caw_common.py says."""
        with tempfile.TemporaryDirectory() as tmp:
            main = os.path.realpath(tmp)
            os.makedirs(os.path.join(main, 'scripts'))
            with open(os.path.join(main, 'scripts', 'caw-work.sh'), 'w', encoding='utf-8') as handle:
                handle.write('# the marker of a main root\n')
            clone = os.path.join(main, '.work', 'clones', '2026-12-28-sample', 'claude-cli-agents-workspace')
            odd = os.path.join(main, '.work', 'clones', 'sample', 'claude-cli-agents-workspace')
            other = os.path.join(main, '.work', 'clones', '2026-12-28-sample', 'billing-api')
            for folder in (clone, odd, other):
                os.makedirs(folder)
            self.assertEqual(telemetry.find_main_root(clone), main)
            self.assertIsNone(telemetry.find_main_root(odd))
            self.assertIsNone(telemetry.find_main_root(other))
            self.assertIsNone(telemetry.find_main_root(main))
            os.remove(os.path.join(main, 'scripts', 'caw-work.sh'))
            self.assertIsNone(telemetry.find_main_root(clone))

    def test_default_root_is_this_tree_or_its_main_root(self):
        """default_root: the repository above scripts/ of the script, or its main root when that is a work clone (its
        entry scripts/caw-work.sh, or tests/caw-work.sh on a main root from before the move)."""
        tree = os.path.dirname(os.path.dirname(os.path.abspath(telemetry.__file__)))
        self.assertEqual(telemetry.default_root(), telemetry.find_main_root(tree) or tree)
        entries = (os.path.join('scripts', 'caw-work.sh'), os.path.join('tests', 'caw-work.sh'))
        self.assertTrue(any(os.path.isfile(os.path.join(telemetry.default_root(), e)) for e in entries))


class Environment(unittest.TestCase):
    """The env command: what the product's usage-log flag sets."""

    def test_env_lines(self):
        """product-urgent-fixes BR-14 / AC-14: env prints the OTLP http/json endpoint on 127.0.0.1 with the
        prompts and the tool details off."""
        with tempfile.TemporaryDirectory() as root:
            result = cli(root, 'env', '--port', '14999')
            self.assertEqual(result.returncode, 0)
            self.assertEqual(
                result.stdout.splitlines(),
                [
                    'CLAUDE_CODE_ENABLE_TELEMETRY=1',
                    'OTEL_LOGS_EXPORTER=otlp',
                    'OTEL_METRICS_EXPORTER=otlp',
                    'OTEL_EXPORTER_OTLP_PROTOCOL=http/json',
                    'OTEL_EXPORTER_OTLP_ENDPOINT=http://127.0.0.1:14999',
                    'OTEL_LOG_USER_PROMPTS=0',
                    'OTEL_LOG_TOOL_DETAILS=0',
                ],
            )
            data = json.loads(cli(root, 'env', '--json').stdout)
            self.assertEqual(data['OTEL_EXPORTER_OTLP_ENDPOINT'], 'http://127.0.0.1:14318')

    def test_env_is_the_products(self):
        """product-first-maintenance-rule AC-4 (P8): env prints what the product's usage-log.py otel_env returns, for
        the receiver's keys only: a stub of the product changes the output."""
        with tempfile.TemporaryDirectory() as tmp:
            stub = os.path.join(tmp, 'usage-log.py')
            with open(stub, 'w', encoding='utf-8') as out:
                out.write(
                    'def otel_env(endpoint):\n'
                    f'    keys = {telemetry.ENV_KEYS!r}\n'
                    "    values = {key: 'from-the-product' for key in keys}\n"
                    "    values['OTEL_EXPORTER_OTLP_ENDPOINT'] = endpoint\n"
                    "    values['NOT_A_RECEIVER_KEY'] = 'x'\n"
                    '    return values\n'
                )
            kept = telemetry.PRODUCT_USAGE_LOG
            telemetry.PRODUCT_USAGE_LOG = stub
            try:
                lines = telemetry.env_lines(14999)
            finally:
                telemetry.PRODUCT_USAGE_LOG = kept
        self.assertEqual(list(lines), list(telemetry.ENV_KEYS))
        self.assertEqual(lines['OTEL_EXPORTER_OTLP_ENDPOINT'], 'http://127.0.0.1:14999')
        self.assertEqual(lines['OTEL_LOGS_EXPORTER'], 'from-the-product')

    def test_help_and_usage_errors(self):
        """product-urgent-fixes BR-14 / AC-14: --help exits 0 with usage and examples; a bad port exits 2."""
        with tempfile.TemporaryDirectory() as root:
            shown = cli(root, '--help')
            self.assertEqual(shown.returncode, 0)
            self.assertIn('Usage:', shown.stdout)
            self.assertIn('Examples:', shown.stdout)
            self.assertEqual(cli(root, 'start', '--port', '70000').returncode, 2)
            self.assertEqual(cli(os.path.join(root, 'missing'), 'status').returncode, 2)


if __name__ == '__main__':
    unittest.main()
