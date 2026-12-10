"""Unit tests of scripts/usage-log.py (product-urgent-fixes BR-9, BR-10, AC-9, AC-10, AC-18): in-process so the
coverage gate measures them, on a throwaway workspace root with invented transcripts; and end to end where a process of
its own is what is proven: the hook command of rules/agents/settings.json, the guards' wrappers and the timing of
scripts/run-cached.py. The names and the texts are invented (acme, billing-api).
"""

import contextlib
import datetime
import importlib.util
import io
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent
SCRIPT = SCRIPTS / 'usage-log.py'
SETTINGS = SCRIPTS.parent / 'rules' / 'agents' / 'settings.json'
SPEC = importlib.util.spec_from_file_location('usage_log_under_test', SCRIPT)
ul = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ul)

SESSION = '0f4c2a9e-1b2c-4d5e-8f90-aa11bb22cc33'
OTHER = '9a8b7c6d-0000-4111-8222-333344445555'
SECRET = 'password=hunter2billing'
FAKE_AIWP = '#!/usr/bin/env bash\n[ "$*" = "version --exact" ] && echo "0.3.0-rc.1+4.abc1234"\n'


def iso(moment):
    """The ISO time of epoch seconds, as a transcript writes it."""
    return datetime.datetime.fromtimestamp(moment, datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3] + 'Z'


class Root(unittest.TestCase):
    """A workspace root with .work/ and logs/, the usage log on unless a test turns it off."""

    def setUp(self):
        """Builds the root and turns the flag on."""
        self.folder = tempfile.TemporaryDirectory()
        self.root = os.path.join(os.path.realpath(self.folder.name), 'acme')
        os.makedirs(os.path.join(self.root, '.work'))
        os.makedirs(os.path.join(self.root, 'logs'))
        self.quiet(ul.cmd_switch, self.root, 'on')
        environment = mock.patch.dict(os.environ)
        environment.start()
        self.addCleanup(environment.stop)
        os.environ.pop('CLAUDE_CODE_SESSION_ID', None)

    def tearDown(self):
        """Removes the root."""
        self.folder.cleanup()

    def quiet(self, function, *arguments):
        """Calls function with its stdout and stderr captured; returns (result, stdout, stderr)."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            result = function(*arguments)
        return result, out.getvalue(), err.getvalue()

    def hook(self, data):
        """Runs the hook in-process on one hook JSON, as Claude Code gives it on stdin."""
        payload = io.TextIOWrapper(io.BytesIO(json.dumps(data).encode('utf-8')))
        with mock.patch.object(sys, 'stdin', payload):
            result, out, err = self.quiet(ul.cmd_hook, self.root)
        self.assertEqual((result, out, err), (0, '', ''))

    def base(self, event, **fields):
        """A hook JSON of this session at the root."""
        return {'hook_event_name': event, 'session_id': SESSION, 'cwd': self.root, **fields}

    def log_text(self):
        """Everything the log holds, as text ('' with no log)."""
        folder = os.path.join(self.root, 'logs', 'usage')
        if not os.path.isdir(folder):
            return ''
        return ''.join(Path(folder, name).read_text(encoding='ascii') for name in sorted(os.listdir(folder)))

    def events(self):
        """The events of the log, in order."""
        return [json.loads(line) for line in self.log_text().splitlines()]

    def write_transcript(self, path, records):
        """Appends the records to a transcript file, one JSON line each."""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'a', encoding='utf-8') as handle:
            for record in records:
                handle.write(json.dumps(record) + '\n')


class SwitchTests(Root):
    def test_on_off_status(self):
        """BR-9: one command turns the log on and off and shows its state, folder and days kept."""
        result, out, _err = self.quiet(ul.cmd_switch, self.root, 'status')
        self.assertEqual(result, 0)
        self.assertIn('usage log: on', out)
        self.assertIn('folder: logs/usage/ (0 daily files)', out)
        self.assertIn('kept: 30 days', out)
        self.quiet(ul.cmd_switch, self.root, 'on')
        self.assertTrue(ul.is_on(self.root))
        _r, out, _e = self.quiet(ul.cmd_switch, self.root, 'off')
        self.assertIn('usage log: off', out)
        self.assertFalse(os.path.exists(os.path.join(self.root, '.work', 'usage-log', 'on')))
        _r, out, _e = self.quiet(ul.cmd_switch, self.root, 'off')
        self.assertIn('usage log: off', out)
        ul.append(self.root, [{'event': 'other'}])
        _r, out, _e = self.quiet(ul.cmd_switch, self.root, 'status')
        self.assertRegex(out, r'1 daily files, last \d{4}-\d\d-\d\d\.jsonl')

    def test_a_flag_that_cannot_be_written(self):
        """BR-9, an error path: the flag cannot be written, exit 1 with the reason."""
        self.quiet(ul.cmd_switch, self.root, 'off')
        with mock.patch.object(ul.os, 'makedirs', side_effect=PermissionError(13, 'Permission denied')):
            result, _out, err = self.quiet(ul.cmd_switch, self.root, 'on')
        self.assertEqual(result, 1)
        self.assertIn('cannot change', err)

    def test_main_commands_and_usage_errors(self):
        """The command line: --help, the switch with --root, and the usage errors (exit 2)."""
        self.assertEqual(self.quiet(ul.main, ['--help'])[0], 0)
        self.assertEqual(self.quiet(ul.main, [])[0], 2)
        result, out, _e = self.quiet(ul.main, ['status', '--root', self.root])
        self.assertEqual(result, 0)
        self.assertIn('usage log: on', out)
        for argv in (
            ['status', '--bogus', 'x'],
            ['status', '--root'],
            ['hook'],
            ['guard', self.root],
            ['read', '--root', self.root],
            ['read', '--since', 'yesterday'],
            ['read', '--nope', '1'],
            ['frobnicate'],
        ):
            self.assertEqual(self.quiet(ul.main, argv)[0], 2, argv)


class OtelTests(Root):
    """product-urgent-fixes BR-14 / AC-14: `on --otel` points the workspace's next sessions at a local OpenTelemetry
    receiver through the env of .claude/settings.local.json; `off` takes back only what it set."""

    OTEL_KEYS = (
        'CLAUDE_CODE_ENABLE_TELEMETRY',
        'OTEL_LOGS_EXPORTER',
        'OTEL_METRICS_EXPORTER',
        'OTEL_EXPORTER_OTLP_PROTOCOL',
        'OTEL_EXPORTER_OTLP_ENDPOINT',
        'OTEL_LOG_USER_PROMPTS',
        'OTEL_LOG_TOOL_DETAILS',
    )

    def settings_path(self):
        """The workspace's .claude/settings.local.json."""
        return os.path.join(self.root, '.claude', 'settings.local.json')

    def write_settings(self, data, mode=0o640):
        """Writes the person's settings file with a mode of its own."""
        os.makedirs(os.path.dirname(self.settings_path()), exist_ok=True)
        Path(self.settings_path()).write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
        os.chmod(self.settings_path(), mode)

    def settings(self):
        """The settings file as JSON."""
        return json.loads(Path(self.settings_path()).read_text(encoding='utf-8'))

    def run_main(self, *argv):
        """Runs main with --root; returns (exit code, stdout, stderr)."""
        return self.quiet(ul.main, [*argv, '--root', self.root])

    def test_merge_with_an_existing_settings_file(self):
        """product-urgent-fixes BR-14 / AC-14: the seven lines merged into the env, the other keys, the other env keys
        and the file's mode kept, no temporary file left; status shows the endpoint and the next-session note."""
        person = {'language': 'pt-BR', 'permissions': {'allow': ['Bash(ls)']}, 'env': {'ACME_FLAG': '1'}}
        self.write_settings(person)
        result, out, err = self.run_main('on', '--otel')
        self.assertEqual((result, err), (0, ''))
        data = self.settings()
        self.assertEqual(data['language'], 'pt-BR')
        self.assertEqual(data['permissions'], person['permissions'])
        self.assertEqual(
            data['env'],
            {
                'ACME_FLAG': '1',
                'CLAUDE_CODE_ENABLE_TELEMETRY': '1',
                'OTEL_LOGS_EXPORTER': 'otlp',
                'OTEL_METRICS_EXPORTER': 'otlp',
                'OTEL_EXPORTER_OTLP_PROTOCOL': 'http/json',
                'OTEL_EXPORTER_OTLP_ENDPOINT': 'http://127.0.0.1:14318',
                'OTEL_LOG_USER_PROMPTS': '0',
                'OTEL_LOG_TOOL_DETAILS': '0',
            },
        )
        self.assertEqual(stat.S_IMODE(os.stat(self.settings_path()).st_mode), 0o640)
        self.assertEqual(sorted(os.listdir(os.path.dirname(self.settings_path()))), ['settings.local.json'])
        self.assertTrue(ul.is_on(self.root))
        self.assertIn('telemetry: http://127.0.0.1:14318', out)
        self.assertIn('the next session', out)
        _r, out, _e = self.run_main('status')
        self.assertIn('telemetry: http://127.0.0.1:14318', out)
        self.assertIn('a session already running keeps its environment', out)
        result, out, _e = self.run_main('off')
        self.assertEqual(result, 0)
        self.assertEqual(self.settings(), person)
        self.assertIn('telemetry: off', out)
        self.assertFalse(os.path.exists(os.path.join(self.root, '.work', 'usage-log', 'otel.json')))

    def test_refuses_an_endpoint_off_the_machine(self):
        """product-urgent-fixes BR-14 / AC-14: an endpoint that is not http://127.0.0.1:<port> or
        http://localhost:<port> is refused, exit 2, nothing written."""
        self.quiet(ul.cmd_switch, self.root, 'off')
        for endpoint in (
            'http://10.0.0.5:14318',
            'http://collector.example.com:4318',
            'https://127.0.0.1:14318',
            'http://127.0.0.1',
            'http://127.0.0.1:14318/v1',
            'http://127.0.0.1.example.com:14318',
            'http://user@127.0.0.1:14318',
            'http://localhost:0',
            'http://localhost:70000',
            'http://0.0.0.0:14318',
        ):
            with self.subTest(endpoint=endpoint):
                result, out, err = self.run_main('on', '--otel', endpoint)
                self.assertEqual((result, out), (2, ''))
                self.assertIn('nothing leaves the machine', err)
                self.assertFalse(os.path.exists(self.settings_path()))
                self.assertFalse(ul.is_on(self.root))
        self.assertEqual(self.quiet(ul.main, ['off', '--otel', '--root', self.root])[0], 2)

    def test_off_removes_only_its_keys(self):
        """product-urgent-fixes BR-14 / AC-14: `on` without --otel and `off` remove exactly the keys it set: a value of
        the person it replaced comes back, a key the person changed since stays, the person's keys stay."""
        person_env = {'OTEL_EXPORTER_OTLP_ENDPOINT': 'http://localhost:4317', 'OTEL_LOG_TOOL_DETAILS': '1', 'X': 'y'}
        self.write_settings({'env': dict(person_env)})
        self.assertEqual(self.run_main('on', '--otel', 'http://localhost:15000')[0], 0)
        self.assertEqual(self.settings()['env']['OTEL_EXPORTER_OTLP_ENDPOINT'], 'http://localhost:15000')
        self.assertEqual(self.settings()['env']['OTEL_LOG_TOOL_DETAILS'], '0')
        self.assertEqual(self.run_main('on', '--otel', 'http://127.0.0.1:15001')[0], 0)
        result, out, _e = self.run_main('on')
        self.assertEqual(result, 0)
        self.assertEqual(self.settings()['env'], person_env)
        self.assertIn('usage log: on', out)
        self.assertIn('telemetry: off', out)
        self.assertEqual(self.run_main('on', '--otel')[0], 0)
        data = self.settings()
        data['env']['OTEL_METRICS_EXPORTER'] = 'none'
        self.write_settings(data)
        _r, out, _e = self.run_main('status')
        self.assertIn('telemetry: changed by hand', out)
        self.assertEqual(self.run_main('off')[0], 0)
        self.assertEqual(self.settings()['env'], {**person_env, 'OTEL_METRICS_EXPORTER': 'none'})

    def test_a_workspace_with_no_settings_file(self):
        """product-urgent-fixes BR-14 / AC-14: no settings file: `on --otel` creates it with the env only; `off` takes
        the env back out; `on` and `off` with no telemetry set never create it."""
        self.run_main('off')
        self.run_main('on')
        self.assertFalse(os.path.exists(self.settings_path()))
        self.assertEqual(self.run_main('on', '--otel', 'http://localhost:14318')[0], 0)
        self.assertEqual(sorted(self.settings()['env']), sorted(self.OTEL_KEYS))
        self.assertEqual(self.run_main('off')[0], 0)
        self.assertEqual(self.settings(), {})

    def test_a_settings_file_it_cannot_use(self):
        """product-urgent-fixes BR-14 / AC-14, error paths: a file that is no JSON object, an env that is no object or
        a link is left as it is, exit 1, the flag unchanged."""
        self.run_main('off')
        os.makedirs(os.path.dirname(self.settings_path()))
        for content in ('{"language": ', '[1, 2]', '{"env": "x"}'):
            with self.subTest(content=content):
                Path(self.settings_path()).write_text(content, encoding='utf-8')
                result, _out, err = self.run_main('on', '--otel')
                self.assertEqual(result, 1)
                self.assertIn('settings.local.json', err)
                self.assertEqual(Path(self.settings_path()).read_text(encoding='utf-8'), content)
                self.assertFalse(ul.is_on(self.root))
        os.unlink(self.settings_path())
        target = os.path.join(self.root, 'elsewhere.json')
        Path(target).write_text('{}', encoding='utf-8')
        os.symlink(target, self.settings_path())
        self.assertEqual(self.run_main('on', '--otel')[0], 1)
        self.assertEqual(Path(target).read_text(encoding='utf-8'), '{}')
        _r, out, _e = self.run_main('status')
        self.assertIn('telemetry: off', out)

    def test_help_names_the_next_session(self):
        """product-urgent-fixes BR-14: --help names --otel, the loopback endpoints and the next session."""
        _r, out, _e = self.quiet(ul.main, ['--help'])
        self.assertIn('--otel', out)
        self.assertIn('http://127.0.0.1:14318', out)
        self.assertIn('a session already running keeps its environment', out)


class HookTests(Root):
    def test_off_writes_nothing(self):
        """AC-9: with the flag off, a hook writes nothing under logs/usage/."""
        self.quiet(ul.cmd_switch, self.root, 'off')
        self.hook(self.base('UserPromptSubmit', prompt='/merge'))
        self.hook(self.base('PreToolUse', tool_name='Bash', tool_use_id='toolu_1', tool_input={'command': 'ls'}))
        self.assertFalse(os.path.exists(os.path.join(self.root, 'logs', 'usage')))
        self.assertEqual(self.quiet(ul.cmd_guard, self.root, 'guard-bash', 'deny')[0], 0)
        ul.note_hook(self.root, 'guard-bash.py', [], 3, 0)
        self.assertFalse(os.path.exists(os.path.join(self.root, 'logs', 'usage')))

    @unittest.skipUnless(shutil.which('bash'), 'needs bash')
    def test_on_records_the_events_with_no_content(self):
        """AC-9, BR-10: with the flag on, each event of the hooks is one JSON line of metadata, never a prompt, a
        command, a tool's input or result, or a message."""
        Path(self.root, 'scripts').mkdir()
        Path(self.root, 'scripts', 'aiwp.sh').write_text(FAKE_AIWP, encoding='utf-8')
        agent_log = os.path.join(self.root, 'agent.jsonl')
        self.write_transcript(
            agent_log,
            [
                {
                    'type': 'assistant',
                    'effort': 'high',
                    'message': {
                        'id': 'm1',
                        'model': 'claude-sonnet-5-5',
                        'usage': {'input_tokens': 10, 'output_tokens': 4},
                    },
                },
                {
                    'type': 'assistant',
                    'message': {
                        'id': 'm1',
                        'model': 'claude-sonnet-5-5',
                        'usage': {'input_tokens': 10, 'output_tokens': 4},
                    },
                },
                {'type': 'user'},
            ],
        )
        calls = [
            self.base('SessionStart', source='startup'),
            self.base('UserPromptSubmit', prompt=f'/merge now {SECRET}'),
            self.base('UserPromptSubmit', prompt=f'deploy billing-api {SECRET}'),
            self.base('PreToolUse', tool_name='Bash', tool_use_id='toolu_1', tool_input={'command': f'echo {SECRET}'}),
            self.base('PostToolUse', tool_name='Bash', tool_use_id='toolu_1', tool_response={'stdout': SECRET}),
            self.base(
                'PreToolUse', tool_name='Skill', tool_use_id='toolu_2', tool_input={'skill': 'merge', 'args': SECRET}
            ),
            self.base(
                'PreToolUse',
                tool_name='Agent',
                tool_use_id='toolu_3',
                tool_input={
                    'subagent_type': 'reviewer',
                    'model': 'claude-opus-5-5',
                    'effort': 'medium',
                    'prompt': SECRET,
                },
            ),
            self.base(
                'PostToolUse',
                tool_name='Agent',
                tool_use_id='toolu_3',
                tool_response={
                    'agentId': 'a1b2c3',
                    'resolvedModel': 'claude-opus-5-5',
                    'totalTokens': 1234,
                    'prompt': SECRET,
                },
            ),
            self.base('PreToolUse', tool_name='Agent', tool_use_id='toolu_4', tool_input={'subagent_type': 'Plan'}),
            self.base('Notification', message='Claude needs your permission to use Bash'),
            self.base('Notification', message='Claude is waiting for your input'),
            self.base('Notification', message=f'something else {SECRET}'),
            self.base('Notification', notification_type='auth_success', message='x'),
            self.base('SubagentStop', agent_id='a1b2c3', agent_type='reviewer', agent_transcript_path=agent_log),
            self.base('PreCompact', trigger='auto'),
            self.base('SessionEnd', reason='prompt_input_exit'),
            {**self.base('Mystery'), 'cwd': '/elsewhere'},
        ]
        for data in calls:
            self.hook(data)
        text = self.log_text()
        for word in ('hunter2', 'billing-api', 'echo', 'needs your permission', 'something else', 'deploy'):
            self.assertNotIn(word, text)
        events = self.events()
        self.assertEqual(
            [e['event'] for e in events],
            [
                'session-start',
                'prompt',
                'prompt',
                'tool-start',
                'tool-end',
                'tool-start',
                'tool-start',
                'tool-end',
                'tool-start',
                'notification',
                'notification',
                'notification',
                'notification',
                'subagent-end',
                'compact',
                'session-end',
                'other',
            ],
        )
        self.assertEqual(events[0]['version'], '0.3.0-rc.1+4.abc1234')
        self.assertEqual((events[0]['session'], events[0]['cwd'], events[0]['source']), (SESSION, '.', 'startup'))
        self.assertRegex(events[0]['t'], r'^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z$')
        self.assertEqual((events[1]['command'], events[1]['chars']), ('merge', len(f'/merge now {SECRET}')))
        self.assertNotIn('command', events[2])
        self.assertEqual(events[5]['skill'], 'merge')
        self.assertEqual(
            (events[6]['agent'], events[6]['model'], events[6]['effort']), ('reviewer', 'claude-opus-5-5', 'medium')
        )
        self.assertEqual((events[7]['agent_id'], events[7]['tokens']), ('a1b2c3', 1234))
        self.assertEqual(events[8]['model'], 'default')
        self.assertEqual((events[9]['kind'], events[9]['tool']), ('permission', 'Bash'))
        self.assertEqual([e['kind'] for e in events[10:13]], ['idle', 'other', 'auth'])
        self.assertEqual(
            (events[13]['model'], events[13]['effort'], events[13]['tokens_in'], events[13]['tokens_out']),
            ('claude-sonnet-5-5', 'high', 10, 4),
        )
        self.assertEqual((events[14]['trigger'], events[15]['reason']), ('auto', 'prompt_input_exit'))
        self.assertEqual((events[16]['name'], events[16]['cwd']), ('Mystery', 'outside'))
        folder = os.path.join(self.root, 'logs', 'usage')
        self.assertEqual(stat.S_IMODE(os.stat(folder).st_mode), 0o700)
        for name in os.listdir(folder):
            self.assertEqual(stat.S_IMODE(os.stat(os.path.join(folder, name)).st_mode), 0o600)

    def test_errors_never_fail_the_hook(self):
        """BR-10, error paths: input that is no JSON, a log folder that is a link, a guard with an unknown decision:
        exit 0, nothing printed, nothing written."""
        payload = io.TextIOWrapper(io.BytesIO(b'{ broken'))
        with mock.patch.object(sys, 'stdin', payload):
            self.assertEqual(self.quiet(ul.cmd_hook, self.root), (0, '', ''))
        self.assertEqual(self.quiet(ul.cmd_guard, self.root, 'guard-bash', 'allow'), (0, '', ''))
        elsewhere = os.path.join(self.folder.name, 'elsewhere')
        os.makedirs(elsewhere)
        os.symlink(elsewhere, os.path.join(self.root, 'logs', 'usage'))
        self.hook(self.base('PreCompact', trigger='manual'))
        self.assertEqual(self.quiet(ul.cmd_guard, self.root, 'guard-bash', 'deny'), (0, '', ''))
        ul.note_hook(self.root, 'x.py', ['check'], 1, 0)
        self.assertEqual(os.listdir(elsewhere), [])

    def test_existing_file_mode_is_narrowed(self):
        """BR-10: a daily file left readable by others is made the person's only at the next write."""
        path = ul.append(self.root, [{'event': 'other'}])
        os.chmod(path, 0o644)
        ul.append(self.root, [{'event': 'other'}])
        self.assertEqual(stat.S_IMODE(os.stat(path).st_mode), 0o600)

    def test_guard_and_hook_notes(self):
        """BR-10: a guard's refusal and a hook's duration, as the wrappers and run-cached.py record them."""
        with mock.patch.dict(os.environ, {'CLAUDE_CODE_SESSION_ID': SESSION}):
            self.quiet(ul.main, ['guard', self.root, 'guard-write', 'deny'])
            ul.note_hook(self.root, '/x/scripts/guard-bash.py', ['/x'], 12.7, 0)
            ul.note_hook(self.root, '/x/scripts/ask-question-format.py', ['check'], 3, None)
        events = self.events()
        self.assertEqual(
            (events[0]['event'], events[0]['guard'], events[0]['decision']), ('refusal', 'guard-write', 'deny')
        )
        self.assertEqual(events[0]['session'], SESSION)
        self.assertEqual((events[1]['hook'], events[1]['ms'], events[1]['exit']), ('guard-bash.py', 12, 0))
        self.assertNotIn('step', events[1])
        self.assertEqual(events[2]['step'], 'check')
        self.assertNotIn('exit', events[2])

    def test_version_failures(self):
        """BR-8 in the log: a version that cannot be read is left out of session-start."""
        self.assertIsNone(ul.version(self.root))
        Path(self.root, 'scripts').mkdir()
        script = Path(self.root, 'scripts', 'aiwp.sh')
        script.write_text('echo one; echo two\n', encoding='utf-8')
        self.assertIsNone(ul.version(self.root))
        script.write_text('exit 1\n', encoding='utf-8')
        self.assertIsNone(ul.version(self.root))
        with mock.patch.object(ul.subprocess, 'run', side_effect=subprocess.TimeoutExpired('bash', 5)):
            self.assertIsNone(ul.version(self.root))

    def test_retention(self):
        """BR-10: the daily files are kept 30 days; older ones and stale turn states go at session start."""
        folder = os.path.join(self.root, 'logs', 'usage')
        os.makedirs(folder)
        now = datetime.datetime(2026, 12, 8, 12, tzinfo=datetime.timezone.utc).timestamp()
        for name in ('2026-11-08.jsonl', '2026-11-07.jsonl', '2026-02-30.jsonl', 'notes.txt'):
            Path(folder, name).write_text('', encoding='utf-8')
        states = os.path.join(self.root, '.work', 'usage-log', 'sessions')
        os.makedirs(states)
        old, fresh = Path(states, 'old.json'), Path(states, 'fresh.json')
        old.write_text('{}', encoding='utf-8')
        fresh.write_text('{}', encoding='utf-8')
        os.utime(old, (now - 3 * 86400, now - 3 * 86400))
        os.utime(fresh, (now, now))
        self.assertEqual(ul.prune(self.root, now), 2)
        self.assertEqual(sorted(os.listdir(folder)), ['2026-02-30.jsonl', '2026-11-08.jsonl', 'notes.txt'])
        self.assertEqual(os.listdir(states), ['fresh.json'])


class MessageTests(Root):
    def turn(self, moment, cwd=None, session=SESSION):
        """The records of one invented turn: a typed prompt, a tool call, a queued message answered with text, a
        queued message followed by a tool call, and the final text."""
        cwd = cwd or self.root

        def record(kind, offset, **fields):
            """One transcript record of the turn."""
            return {'type': kind, 'timestamp': iso(moment + offset), 'cwd': cwd, 'sessionId': session, **fields}

        def said(*blocks):
            """An assistant record with these content blocks."""
            return {'message': {'content': list(blocks)}}

        queued = {'type': 'queued_command', 'origin': {'kind': 'human'}, 'prompt': 'stop and tell me'}
        return [
            record('user', 0, origin={'kind': 'human'}, promptSource='typed', message={'content': 'merge billing-api'}),
            record('assistant', 1, **said({'type': 'thinking'}, {'type': 'tool_use', 'id': 't1'})),
            record('attachment', 2, attachment=queued),
            record('assistant', 3, **said({'type': 'text', 'text': 'Noted, stopping.'}, {'type': 'tool_use'})),
            record('attachment', 4, attachment={**queued, 'prompt': ['not text']}),
            record('attachment', 4.5, attachment={'type': 'queued_command', 'origin': {'kind': 'peer'}}),
            record('assistant', 5, **said({'type': 'text', 'text': '  '}, 'x', {'type': 'tool_use'})),
            record('user', 6, origin={'kind': 'human'}, message={'content': '<local-command-stdout>x'}),
            record('assistant', 7, **said({'type': 'text', 'text': 'Done.'})),
        ]

    def test_queued_messages_answered_or_not(self):
        """AC-18: a message sent while the session works is recorded at the end of the turn, metadata only, with
        whether a text answer came before the next action."""
        transcript = os.path.join(self.root, 'transcript.jsonl')
        self.write_transcript(transcript, [{'type': 'summary', 'cwd': self.root, 'sessionId': SESSION}])
        self.hook(self.base('SessionStart', source='startup', transcript_path=transcript))
        moment = time.time()
        self.write_transcript(transcript, self.turn(moment) + self.turn(moment, cwd=self.root.replace('acme', 'Acme')))
        self.hook(self.base('Stop', transcript_path=transcript))
        events = [e for e in self.events() if e['event'] in ('turn-end', 'message')]
        self.assertEqual([e['event'] for e in events], ['turn-end', 'message', 'message', 'message'])
        self.assertEqual(
            [(e['queued'], e['answered'], e['chars']) for e in events[1:]],
            [(False, True, len('merge billing-api')), (True, True, len('stop and tell me')), (True, False, 0)],
        )
        self.assertNotIn('stop and tell me', self.log_text())
        self.hook(self.base('Stop', transcript_path=transcript))
        self.assertEqual([e['event'] for e in self.events()][-1], 'turn-end')

    def test_a_turn_with_no_state_reads_the_tail(self):
        """AC-18, an error path: a Stop with no state (the flag turned on mid-session) reads the end of the transcript
        only, its first line, maybe cut, left out; a Stop with no transcript records the turn end alone."""
        transcript = os.path.join(self.root, 'transcript.jsonl')
        self.write_transcript(transcript, self.turn(time.time()))
        with mock.patch.object(ul, 'TAIL_BYTES', os.path.getsize(transcript) - 10):
            self.hook(self.base('Stop', transcript_path=transcript))
        # The read starts 10 bytes into the typed prompt: that cut line is left out, the two queued messages stay.
        self.assertEqual(
            [(e['queued'], e['answered']) for e in self.events() if e['event'] == 'message'],
            [(True, True), (True, False)],
        )
        self.hook(self.base('Stop', transcript_path=os.path.join(self.root, 'none.jsonl')))
        self.assertEqual(self.events()[-1]['event'], 'turn-end')
        self.hook({'hook_event_name': 'Stop', 'cwd': self.root, 'transcript_path': transcript})
        self.assertEqual([e['event'] for e in self.events()].count('turn-end'), 3)


class ReaderTests(Root):
    def test_window_keeps_only_this_workspace(self):
        """AC-10: two workspaces whose names differ only in case share one transcript folder; the window of one holds
        only its own records, and the numbers come from them."""
        folder = os.path.join(self.folder.name, 'transcripts')
        twin = self.root.replace('acme', 'Acme')
        now = time.time()
        self.write_transcript(
            os.path.join(folder, 'old.jsonl'), [{'type': 'user', 'timestamp': iso(now - 9000), 'cwd': self.root}]
        )
        os.utime(os.path.join(folder, 'old.jsonl'), (now - 9000, now - 9000))
        own = MessageTests.turn(self, now - 50)
        other = MessageTests.turn(self, now - 40, cwd=twin, session=OTHER)
        hook_record = {
            'type': 'attachment',
            'timestamp': iso(now - 60),
            'cwd': os.path.join(self.root, 'projects', 'billing-api'),
            'sessionId': SESSION,
            'attachment': {
                'type': 'hook_success',
                'hookName': 'SessionStart:startup',
                'hookEvent': 'SessionStart',
                'durationMs': 43,
            },
        }
        broken_hook = {**hook_record, 'attachment': {'type': 'hook_success', 'durationMs': 'slow'}}
        self.write_transcript(
            os.path.join(folder, f'{SESSION}.jsonl'), [hook_record, broken_hook] + own + ['not an object']
        )
        with open(os.path.join(folder, f'{SESSION}.jsonl'), 'a', encoding='utf-8') as handle:
            handle.write('{ cut\n')
        self.write_transcript(os.path.join(folder, f'{OTHER}.jsonl'), other)

        def agent(cwd, agent_id, message_id, tokens):
            """A subagent's assistant record."""
            usage = {'input_tokens': tokens, 'cache_read_input_tokens': 1, 'output_tokens': 2}
            return {
                'type': 'assistant',
                'isSidechain': True,
                'agentId': agent_id,
                'timestamp': iso(now - 30),
                'cwd': cwd,
                'sessionId': SESSION,
                'effort': 'medium',
                'message': {'id': message_id, 'model': 'claude-opus-5-5', 'usage': usage},
            }

        self.write_transcript(
            os.path.join(folder, SESSION, 'subagents', 'agent-a1.jsonl'),
            [
                agent(self.root, 'a1', 'r1', 100),
                agent(self.root, 'a1', 'r1', 100),
                agent(self.root, 'a1', 'r2', 5),
                agent(twin, 'b2', 'r3', 7),
            ],
        )
        start = now - 120
        ul.append(self.root, [{'event': 'tool-start', 'session': SESSION, 'tool': 'Bash', 'id': 'toolu_1'}], now - 20)
        ul.append(self.root, [{'event': 'tool-end', 'session': SESSION, 'tool': 'Bash', 'id': 'toolu_1'}], now - 18.5)
        ul.append(
            self.root,
            [{'event': 'tool-start', 'session': SESSION, 'tool': 'Agent', 'id': 'toolu_2', 'agent': 'qa'}],
            now - 17,
        )
        ul.append(
            self.root,
            [
                {
                    'event': 'tool-end',
                    'session': SESSION,
                    'tool': 'Agent',
                    'id': 'toolu_2',
                    'agent_id': 'a1',
                    'tokens': 9,
                }
            ],
            now - 16,
        )
        ul.append(self.root, [{'event': 'tool-start', 'session': SESSION, 'tool': 'Bash', 'id': 'toolu_3'}], now - 15)
        ul.append(self.root, [{'event': 'tool-start', 'session': SESSION, 'tool': 'Read'}], now - 14)
        ul.append(
            self.root, [{'event': 'refusal', 'session': SESSION, 'guard': 'guard-bash', 'decision': 'deny'}], now - 15
        )
        ul.append(self.root, [{'event': 'hook', 'session': SESSION, 'hook': 'guard-bash.py', 'ms': 40}], now - 15)
        ul.append(self.root, [{'event': 'prompt', 'session': SESSION}], start - 10)
        Path(self.root, 'logs', 'usage', 'stray.jsonl').write_text('{}\n', encoding='utf-8')
        found = ul.window(self.root, start, now, folder)
        self.assertTrue(all(ul.inside(r['cwd'], self.root) for r in found['records']))
        self.assertNotIn(OTHER, {r.get('sessionId') for r in found['records']})
        self.assertEqual(
            [(m['queued'], m['answered']) for m in found['messages']], [(False, True), (True, True), (True, False)]
        )
        self.assertEqual({m['session'] for m in found['messages']}, {SESSION})
        self.assertEqual(
            [(t['tool'], t['ms']) for t in found['tools']],
            [('Bash', 1500), ('Agent', 1000), ('Bash', None), ('Read', None)],
        )
        self.assertEqual(
            (found['tools'][1]['agent'], found['tools'][1]['agent_id'], found['tools'][1]['tokens']), ('qa', 'a1', 9)
        )
        self.assertEqual([r['guard'] for r in found['refusals']], ['guard-bash'])
        self.assertEqual(len(found['subagents']), 1)
        sub = found['subagents'][0]
        self.assertEqual(
            (sub['agent_id'], sub['model'], sub['effort'], sub['tokens_in'], sub['tokens_out']),
            ('a1', 'claude-opus-5-5', 'medium', 107, 4),
        )
        self.assertEqual(
            [(h['hook'], h['ms']) for h in found['hooks']], [('SessionStart:startup', 43), ('guard-bash.py', 40)]
        )
        self.assertNotIn('prompt', [e['event'] for e in found['events']])

    def test_read_prints_metadata_only(self):
        """The command line of the reader: one JSON object with no raw record; a log that cannot be read is exit 1."""
        folder = os.path.join(self.folder.name, 'transcripts')
        now = time.time()
        self.write_transcript(os.path.join(folder, 'x.jsonl'), MessageTests.turn(self, now - 5))
        result, out, _e = self.quiet(
            ul.main, ['read', '--root', self.root, '--since', iso(now - 60), '--transcripts', folder]
        )
        self.assertEqual(result, 0)
        data = json.loads(out)
        self.assertEqual(sorted(data), ['events', 'hooks', 'messages', 'refusals', 'subagents', 'tools'])
        self.assertNotIn('billing-api', out)
        with mock.patch.object(ul, 'window', side_effect=PermissionError(13, 'Permission denied')):
            result, _o, err = self.quiet(
                ul.main, ['read', '--root', self.root, '--since', '0', '--until', '2026-12-08']
            )
        self.assertEqual(result, 1)
        self.assertIn('cannot read', err)

    def test_default_transcripts_folder_and_times(self):
        """The folder Claude Code keeps for the root, and the times the reader takes."""
        with mock.patch.dict(os.environ, {'CLAUDE_CONFIG_DIR': '/cfg'}):
            self.assertEqual(ul.transcripts_folder('/w/acme'), '/cfg/projects/-w-acme')
        self.assertEqual(ul.parse_time('1700000000'), 1700000000.0)
        self.assertEqual(ul.parse_time(5), 5.0)
        self.assertEqual(
            ul.parse_time('2026-12-08'), datetime.datetime(2026, 12, 8, tzinfo=datetime.timezone.utc).timestamp()
        )
        self.assertIsNone(ul.parse_time(''))
        self.assertIsNone(ul.parse_time(None))
        self.assertIsNone(ul.label('two words'))
        self.assertFalse(ul.inside(None, self.root))
        self.assertEqual(ul.where(os.path.join(self.root, 'projects'), self.root), 'projects')


class EndToEndTests(Root):
    """The processes: the hook command of settings.json, the guards' wrappers, the timing of run-cached.py."""

    def setUp(self):
        """Gives the root a scripts/ folder with the real scripts the commands run, and a fake aiwp.sh."""
        super().setUp()
        os.makedirs(os.path.join(self.root, 'scripts'))
        for name in ('run-cached.py', 'usage-log.py'):
            os.symlink(SCRIPTS / name, os.path.join(self.root, 'scripts', name))
        Path(self.root, 'scripts', 'aiwp.sh').write_text(FAKE_AIWP, encoding='utf-8')
        self.env = {**os.environ, 'CLAUDE_PROJECT_DIR': self.root}
        self.env.pop('CLAUDE_CODE_SESSION_ID', None)

    def settings_command(self, event):
        """The usage log's hook command registered for an event in rules/agents/settings.json."""
        groups = json.loads(SETTINGS.read_text(encoding='utf-8'))['hooks'][event]
        found = [h['command'] for g in groups for h in g['hooks'] if 'usage-log.py' in h['command']]
        self.assertEqual(len(found), 1, event)
        return found[0]

    @unittest.skipUnless(shutil.which('bash'), 'needs bash')
    def test_settings_registers_every_event(self):
        """BR-10: one usage-log hook per event, every tool matched, the flag tested before Python starts; with the flag
        off nothing is written, with it on the event is."""
        for event in (
            'SessionStart',
            'SessionEnd',
            'UserPromptSubmit',
            'PreToolUse',
            'PostToolUse',
            'Stop',
            'SubagentStop',
            'Notification',
            'PreCompact',
        ):
            self.settings_command(event)
        groups = json.loads(SETTINGS.read_text(encoding='utf-8'))['hooks']['PreToolUse']
        self.assertIn('*', [g.get('matcher') for g in groups if 'usage-log.py' in json.dumps(g)])
        deny = json.loads(SETTINGS.read_text(encoding='utf-8'))['permissions']['deny']
        self.assertIn('Edit(/logs/usage/**)', deny)
        command = self.settings_command('PreToolUse')
        self.assertTrue(command.startswith('[ -f "$CLAUDE_PROJECT_DIR/.work/usage-log/on" ] ||'))
        payload = json.dumps(
            self.base('PreToolUse', tool_name='Bash', tool_use_id='toolu_9', tool_input={'command': SECRET})
        )
        self.quiet(ul.cmd_switch, self.root, 'off')
        off = subprocess.run(
            ['bash', '-c', command], input=payload, capture_output=True, text=True, env=self.env, check=False
        )
        self.assertEqual((off.returncode, off.stdout, off.stderr), (0, '', ''))
        self.assertFalse(os.path.exists(os.path.join(self.root, 'logs', 'usage')))
        self.quiet(ul.cmd_switch, self.root, 'on')
        on = subprocess.run(
            ['bash', '-c', command], input=payload, capture_output=True, text=True, env=self.env, check=False
        )
        self.assertEqual((on.returncode, on.stdout, on.stderr), (0, '', ''))
        self.assertEqual([(e['event'], e['id']) for e in self.events()], [('tool-start', 'toolu_9')])
        self.assertNotIn('hunter2', self.log_text())

    def test_run_cached_times_a_hook(self):
        """BR-10: run-cached.py times the hook it runs when the flag is on and stdin is a pipe; not from /dev/null."""
        tool = Path(self.root, 'tool.py')
        tool.write_text('import sys\nsys.stdin.read()\nsys.exit(3)\n', encoding='utf-8')
        runner = [sys.executable, '-I', '-B', str(SCRIPTS / 'run-cached.py'), self.root, str(tool), 'check']
        piped = subprocess.run(runner, input='{}', capture_output=True, text=True, check=False)
        self.assertEqual(piped.returncode, 3, piped.stderr)
        quiet = subprocess.run(runner, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=False)
        self.assertEqual(quiet.returncode, 3)
        events = self.events()
        self.assertEqual(
            [(e['event'], e['hook'], e['step'], e['exit']) for e in events], [('hook', 'tool.py', 'check', 3)]
        )

    def wrapper(self, name, data):
        """Runs a guard's wrapper of the real scripts/ with this root, the hook JSON on stdin."""
        return subprocess.run(
            ['bash', str(SCRIPTS / name)],
            input=json.dumps(data),
            capture_output=True,
            text=True,
            env=self.env,
            check=False,
        )

    @unittest.skipUnless(shutil.which('bash'), 'needs bash')
    def test_guards_record_their_refusals(self):
        """BR-10: a refusal of each guard is recorded with the guard and the decision, never what it refused; a
        silent guard records nothing."""
        write = self.wrapper('guard-write.sh', {'tool_name': 'Write', 'tool_input': {'file_path': '/w/.git/config'}})
        self.assertIn('"deny"', write.stdout)
        fork = self.wrapper('guard-subagent-model.sh', {'tool_input': {'subagent_type': 'fork', 'prompt': SECRET}})
        self.assertIn('"deny"', fork.stdout)
        broken = self.wrapper('guard-subagent-model.sh', {'tool_input': 'x'})
        self.assertEqual(broken.returncode, 2)
        bash = self.wrapper(
            'guard-bash.sh', {'tool_input': {'command': f'git push --no-verify {SECRET}'}, 'cwd': self.root}
        )
        self.assertIn('"deny"', bash.stdout)
        silent = self.wrapper('guard-write.sh', {'tool_name': 'Write', 'tool_input': {'file_path': '/w/notes.md'}})
        self.assertEqual(silent.stdout, '')
        refusals = [(e['guard'], e['decision']) for e in self.events() if e['event'] == 'refusal']
        self.assertEqual(
            refusals,
            [
                ('guard-write', 'deny'),
                ('guard-subagent-model', 'deny'),
                ('guard-subagent-model', 'block'),
                ('guard-bash', 'deny'),
            ],
        )
        self.assertNotIn('hunter2', self.log_text())
        self.assertNotIn('.git/config', self.log_text())


if __name__ == '__main__':
    unittest.main()
