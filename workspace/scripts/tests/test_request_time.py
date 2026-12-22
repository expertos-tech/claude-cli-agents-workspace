"""Unit tests of scripts/performance/request-time.py (where the time of a request session goes, from transcripts).

Every transcript here is invented: small synthetic sessions written to a temporary folder.
"""

import contextlib
import datetime
import importlib.util
import io
import json
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

MODULE_PATH = Path(__file__).resolve().parent.parent / 'performance' / 'request-time.py'
SPEC = importlib.util.spec_from_file_location('request_time', MODULE_PATH)
request_time = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(request_time)

# Texts no report may ever hold: a prompt, a reply, an output, a command's arguments, a subagent's description.
PRIVATE = ('secret-prompt', 'secret-reply', 'secret-output', 'secret-argument', 'secret-description')
GATE = 'bash scripts/heavy-run.sh -- bash scripts/aiwp-gate.sh --note secret-argument'
SUITE = 'bash scripts/aiwp-cmds.sh run 2026-11-10-x/billing-api -- pytest tests/test_invoice.py -k secret-argument'


def at(seconds, day=10):
    """Returns the ISO timestamp of 2026-11-<day> 10:00:00 UTC plus some seconds."""
    start = datetime.datetime(2026, 11, day, 10, tzinfo=datetime.timezone.utc)
    return (start + datetime.timedelta(seconds=seconds)).isoformat().replace('+00:00', 'Z')


def typed(seconds, command, args='', day=10, **more):
    """Returns the user record of a typed slash command."""
    text = f'<command-name>{command}</command-name>\n<command-args>{args}</command-args>'
    return {'type': 'user', 'timestamp': at(seconds, day), 'message': {'content': text}, **more}


def said(seconds, text='secret-prompt', day=10, **more):
    """Returns a user record that is a message, not a tool result."""
    return {'type': 'user', 'timestamp': at(seconds, day), 'message': {'content': text}, **more}


def assistant(seconds, tools=(), model='claude-opus-5-5', effort='high', day=10, **more):
    """Returns an assistant record that starts the tool calls given as (id, name, input)."""
    content = [{'type': 'text', 'text': 'secret-reply'}, 'loose text']
    content += [{'type': 'tool_use', 'id': key, 'name': name, 'input': tool_input} for key, name, tool_input in tools]
    message = {'model': model, 'content': content}
    return {'type': 'assistant', 'timestamp': at(seconds, day), 'effort': effort, 'message': message, **more}


def result(seconds, keys, day=10, **more):
    """Returns the user record that ends the tool calls of the ids given."""
    content = ['loose text'] + [{'type': 'tool_result', 'tool_use_id': key, 'content': 'secret-output'} for key in keys]
    return {'type': 'user', 'timestamp': at(seconds, day), 'message': {'content': content}, **more}


def bash(key, command):
    """Returns a Bash tool call for assistant()."""
    return (key, 'Bash', {'command': command})


def main_session():
    """A request session: a subagent in the background, proofs repeated, a full suite in each phase, a question,
    a prompt, a wait loop and a stall. The seconds of each bucket are in SessionTests."""
    return [
        'not json',
        '[]',
        {'type': 'system', 'timestamp': at(0)},
        typed(0, '/request', 'custom/requests/invoice-export.md secret-prompt'),
        assistant(10, [bash('b1', 'bash scripts/aiwp-cmds.sh open 2026-11-10-invoice-export billing-api')]),
        result(14, ['b1']),
        assistant(20, [('a1', 'Agent', {'prompt': 'secret-prompt', 'subagent_type': 'developer'})]),
        result(21, ['a1']),
        assistant(30),
        {'type': 'user', 'timestamp': at(630), 'message': {'content': [{'type': 'text', 'text': 'secret-prompt'}]}},
        assistant(640, [bash('b2', SUITE)]),
        result(700, ['b2']),
        assistant(710, [bash('b3', SUITE)]),
        result(740, ['b3', 'unknown-call']),
        assistant(750, [('e1', 'Edit', {'file_path': '/ws/secret-argument.py'})]),
        result(751, ['e1']),
        assistant(760, [bash('b4', 'bash scripts/aiwp-gate.sh')]),
        result(880, ['b4']),
        assistant(890, [('q1', 'AskUserQuestion', {})]),
        result(990, ['q1']),
        assistant(1000),
        typed(1100, '/merge'),
        assistant(1110, [bash('b5', GATE)]),
        result(1112, ['b5'], toolUseResult={'backgroundTaskId': 'bg1'}),
        assistant(1120),
        {'type': 'queue-operation', 'timestamp': at(1320), 'content': '<task-id>bg1</task-id> secret-output'},
        {'type': 'attachment', 'timestamp': at(1320), 'attachment': {'prompt': '<task-id>bg1</task-id>'}},
        said(1320, '<task-notification><task-id>bg1</task-id></task-notification>'),
        assistant(1330, [bash('b6', 'git push origin feat/invoice-export')]),
        result(1390, ['b6'], permissionDecision={'source': 'user_temporary'}),
        assistant(1400, [('r1', 'Read', {'file_path': '/ws/secret-argument.md'})]),
        result(1402, ['r1']),
        assistant(1410, [bash('b7', 'cat notes/secret-argument.txt')]),
        result(1413, ['b7'], toolUseResult='text'),
        assistant(1420, [bash('b8', 'until ! pgrep -f aiwp-gate.sh; do sleep 5; done')]),
        result(1440, ['b8']),
        assistant(1450, model='<synthetic>'),
        assistant(3000, [bash('b9', 'sleep 1')]),
        assistant(3010),
    ]


def developer_subagent():
    """The subagent of main_session(): a suite twice with one edit in between, two suites in a loop, its report."""
    loop = 'for t in tests/test-a.sh tests/test-b.sh; do bash "$t"; done'
    return [
        said(25),
        assistant(35, [bash('s1', 'python3 -m unittest tests/test_invoice.py')]),
        result(95, ['s1']),
        assistant(100, [bash('s2', 'sed -i s/a/b/ src/secret-argument.py')]),
        result(102, ['s2']),
        assistant(110, [bash('s3', 'python3 -m unittest tests/test_invoice.py')]),
        result(170, ['s3']),
        assistant(180, [bash('s4', loop)]),
        result(220, ['s4']),
        assistant(230, [('h1', 'SubagentHandback', {'message': 'secret-reply'})]),
        result(231, ['h1']),
        said(500),
        assistant(505),
    ]


def write_session(folder, name, records):
    """Writes a transcript file, one record per line."""
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, name + '.jsonl'), 'w', encoding='utf-8') as handle:
        for record in records:
            handle.write((record if isinstance(record, str) else json.dumps(record)) + '\n')


def write_main_session(folder, name='aaaa1111-0000-4000-8000-000000000001'):
    """Writes main_session() with its subagents: one with a meta file, one without, one with nothing to read."""
    subagents = os.path.join(folder, name, 'subagents')
    write_session(folder, name, main_session())
    write_session(subagents, 'agent-abc123', developer_subagent())
    meta = {'agentType': 'developer', 'model': 'opus', 'effort': 'high', 'description': 'secret-description'}
    Path(subagents, 'agent-abc123.meta.json').write_text(json.dumps(meta), encoding='utf-8')
    write_session(subagents, 'agent-def456', [said(40), assistant(50, model='claude-haiku-5-5', effort='low')])
    write_session(subagents, 'agent-empty', ['not json'])
    Path(subagents, 'agent-empty.meta.json').write_text('not json', encoding='utf-8')
    Path(subagents, 'agent-def456.meta.json').write_text('[]', encoding='utf-8')
    return name


def run(*argv):
    """Runs the script in this process; returns (exit code, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = request_time.main(list(argv))
        except SystemExit as stop:
            code = stop.code
    return code, out.getvalue(), err.getvalue()


class ClassifyTests(unittest.TestCase):
    def names(self, command):
        """Returns (class, names of the proofs, kinds of the proofs, wait) of a command."""
        name, suites, wait = request_time.classify(command)
        return name, [key for key, _ in suites], [kind for _, kind in suites], wait

    def test_this_repository_and_an_installed_workspace(self):
        cases = {
            # this repository
            'bash tests/check.sh --base origin/developer --i18n-pending': ('check.sh', 'full'),
            'bash tests/caw-work.sh run 2026-11-10-x -- bash tests/check.sh --all': ('check.sh', 'full'),
            'bash tests/test-install.sh': ('test-install.sh', 'full'),
            'cd /repo && timeout 600 bash tests/test-caw-work.sh 2>&1 | tail -3': ('test-caw-work.sh', 'suite'),
            'python3 tests/test-caw-session-name.py': ('test-caw-session-name.py', 'suite'),
            './tests/test-caw-guard.sh': ('test-caw-guard.sh', 'suite'),
            'bash tmp/test-install/20261110-101010/workspace/scripts/setup-claude.sh': ('test-install-e2e', 'full'),
            'bash tests/review-fixtures/run.sh': ('review-fixtures', 'e2e'),
            'python3 /tmp/x/e2e-driver.py --fast': ('proof-script', 'e2e'),
            'claude -p "/request x"': ('claude-headless', 'e2e'),
            # an installed workspace
            'bash scripts/aiwp-gate.sh': ('aiwp-gate.sh', 'full'),
            'bash scripts/aiwp-cmds.sh gate 2026-11-10-x/billing-api --test "npm test"': ('aiwp-cmds.sh', 'full'),
            'bash scripts/check-workspace.sh': ('check-workspace.sh', 'full'),
            'bash scripts/validate.sh --only shell': ('validate.sh', 'lint'),
            'bash "$ROOT/scripts/aiwp-cmds.sh" run 2026-11-10-x/billing-api -- pytest -q': ('pytest', 'suite'),
            'bash scripts/heavy-run.sh -- npm run test:unit': ('npm-test', 'suite'),
            'pytest tests/test_invoice.py::TestTotals -q': ('test_invoice.py', 'suite'),
            'python3 -I -B -m unittest discover -s tests -p "test_performance.py"': ('test_performance.py', 'suite'),
            'python3 -m pytest tests/test_a.py tests/test_b.py': ('pytest', 'suite'),
            'CI=1 npm test': ('npm-test', 'suite'),
            'npm run lint': ('npm-lint', 'lint'),
            'go test ./...': ('go-test', 'suite'),
            'go vet ./...': ('go-vet', 'lint'),
            'mvn -q -B test': ('mvn-test', 'suite'),
            './gradlew check': ('gradle-test', 'suite'),
            'cargo test': ('cargo-test', 'suite'),
            'dotnet test': ('dotnet-test', 'suite'),
            'make test': ('make-test', 'suite'),
            'npx vitest run': ('vitest', 'suite'),
            'docker run --rm -v "$PWD:/mnt" koalaman/shellcheck-alpine:stable a.sh': ('shellcheck', 'lint'),
            'docker compose -f docker/compose.yaml run --rm -T python-coverage': ('pytest', 'suite'),
            'docker run --rm acme-tools-ruff@sha256:abc check .': ('ruff', 'lint'),
            'shellcheck scripts/a.sh': ('shellcheck', 'lint'),
            'bash -n scripts/a.sh': ('syntax-check', 'lint'),
            'python3 -m py_compile a.py': ('syntax-check', 'lint'),
        }
        for command, (key, kind) in cases.items():
            self.assertEqual(self.names(command), ('proof', [key], [kind], False), command)

    def test_git_read_and_other(self):
        cases = {
            'git status --short': 'git',
            'cd /repo && git log --oneline | head -3': 'git',
            'gh pr list': 'git',
            'bash tests/caw-work.sh open feat/review-fixtures': 'git',
            'bash scripts/aiwp-cmds.sh open 2026-11-10-x billing-api': 'git',
            'bash scripts/aiwp-cmds.sh gate --merge 2026-11-10-x/billing-api abc1234': 'git',
            'python3 -I scripts/git-flow.py type feat/x': 'git',
            'cat a.txt | grep -n x; ls -la': 'read',
            'python3 -c "print(1)"': 'read',
            'FOO=1 time ls': 'read',
            '': 'read',
            'bash tests/check.sh --help': 'read',
            'pytest --version': 'read',
            'grep -n heavy scripts/heavy-run.sh scripts/sonar.sh': 'read',
            'bash scripts/aiwp-cmds.sh up 2026-11-10-x/billing-api': 'other',
            'bash scripts/heavy-run.sh --status': 'other',
            'bash scripts/setup-claude.sh': 'other',
            'python3 -m http.server': 'other',
            'python3 -I -B': 'other',
            'bash': 'other',
            'docker ps -a --filter name=python-coverage': 'other',
            'docker run --rm alpine true': 'other',
            'npm install': 'other',
            'mkdir -p tmp/x && cp a b': 'other',
            'for t in a.sh b.sh; do bash "$t"; done': 'other',
            'git status; mkdir x': 'git',
        }
        for command, name in cases.items():
            self.assertEqual(self.names(command), (name, [], [], False), command)

    def test_several_proofs_loops_and_waits(self):
        both = 'bash scripts/validate.sh --only python && pytest -q; bash scripts/validate.sh'
        self.assertEqual(self.names(both), ('proof', ['validate.sh', 'pytest'], ['lint', 'suite'], False))
        loop = 'for t in tests/test-a.sh notes.txt tests/check.sh; do bash "${t}"; done'
        self.assertEqual(self.names(loop), ('proof', ['test-a.sh', 'check.sh'], ['suite', 'full'], False))
        wait = 'until ! pgrep -f "tests/check.sh" >/dev/null; do sleep 10; done; tail -2 out.log'
        self.assertEqual(self.names(wait), ('proof', ['(wait)'], ['wait'], True))
        waited = 'while pgrep -f test-a.sh; do sleep 5; done; bash tests/test-b.sh'
        self.assertEqual(self.names(waited), ('proof', ['test-b.sh'], ['suite'], True))
        self.assertEqual(self.names('sleep 5; cat out.log'), ('other', [], [], False))
        heredoc = "cat > a.md <<'EOF'\nrun bash tests/check.sh to prove it\nEOF\nls"
        self.assertEqual(self.names(heredoc), ('read', [], [], False))
        self.assertEqual(request_time.kind_of({'suites': [('validate.sh', 'lint'), ('check.sh', 'full')]}), 'full')
        self.assertEqual(request_time.kind_of({'suites': [('validate.sh', 'lint'), ('pytest', 'suite')]}), 'lint')

    def test_every_proof_is_named_by_a_script_or_a_tool(self):
        """The name of a proof is all that leaves of a command: a base name or a name of the table."""
        commands = [
            'bash /srv/acme/tests/test-billing.sh --customer secret-argument',
            'pytest /srv/acme/tests/test_invoice.py -k secret-argument',
            'bash /srv/acme/e2e-driver-secret-argument.sh',
            'docker run --rm -e TOKEN=secret-argument acme/secret-argument-ruff check',
        ]
        names = [request_time.classify(command)[1][0][0] for command in commands]
        self.assertEqual(names, ['test-billing.sh', 'test_invoice.py', 'proof-script', 'ruff'])

    def test_split_commands_and_words(self):
        split = request_time.split_commands
        self.assertEqual(split('a; b | c && d\n(e)'), ['a', 'b', 'c', 'd', 'e'])
        self.assertEqual(split('echo \'a; b\' "c; d"'), ['echo \'a; b\' "c; d"'])
        self.assertEqual(split('x=$(git rev-parse HEAD) y'), ['x=', 'git rev-parse HEAD', 'y'])
        self.assertEqual(split('echo "$(pwd) and `date`"'), ['echo "', 'pwd', 'and', 'date', '"'])
        self.assertEqual(split('echo $((1 + 2))'), ['echo $', '1 + 2'])
        self.assertEqual(split('ls \\\n  -la \\; x'), ['ls    -la \\; x'])
        self.assertEqual(split("echo 'it\\'; ls"), ["echo 'it\\'", 'ls'])
        self.assertEqual(split('echo x\\'), ['echo x\\'])
        words = request_time.words
        self.assertEqual(words('FOO=1 BAR=2 timeout -k 5 600s bash "a.sh" X=1'), ['bash', 'a.sh', 'X=1'])
        self.assertEqual(words('then sudo env ls'), ['ls'])
        self.assertEqual(words('timeout'), [])


class HelperTests(unittest.TestCase):
    def test_intervals(self):
        self.assertEqual(request_time.overlap(0, 100, [(10, 20), (15, 30), (90, 200), (300, 400)]), 30)
        self.assertEqual(request_time.overlap(0, 100, []), 0)
        self.assertEqual(request_time.union_seconds([(0, 10), (5, 20), (30, 40)]), 30)
        self.assertEqual(request_time.union_seconds([]), 0)

    def test_texts(self):
        self.assertEqual(
            [request_time.clock(s) for s in (0, 59.4, 60, 3599, 3600, 7325)],
            ['0s', '59s', '1m00s', '59m59s', '1h00m', '2h02m'],
        )
        self.assertEqual(request_time.percent(1, 4), '25%')
        self.assertEqual(request_time.percent(1, 0), '-')
        self.assertEqual(request_time.when(request_time.stamp('2026-11-10T10:00:59.123Z')), '2026-11-10T10:00')

    def test_phases(self):
        slash = [(10, '/caw-request', 'a.md'), (20, '/caw-commit', ''), (30, '/caw-merge', ''), (40, '/clear', '')]
        self.assertEqual(
            [request_time.phase_at(slash, t) for t in (5, 10, 25, 30, 45)],
            ['other', 'request', 'request', 'merge', 'other'],
        )

    def test_add_up(self):
        total = request_time.add_up({}, {'a': 1, 'b': {'c': 2.5}, 'd': [1], 'e': 'x', 'f': None})
        request_time.add_up(total, {'a': 2, 'b': {'c': 1, 'g': 1}, 'd': [2], 'e': 'y', 'f': 'z'})
        self.assertEqual(total, {'a': 3, 'b': {'c': 3.5, 'g': 1}, 'd': [1, 2], 'e': 'x', 'f': None})

    def test_help_names_the_options_the_examples_and_the_exit_codes(self):
        code, out, _ = run('--help')
        self.assertEqual(code, 0)
        for text in (
            '--root',
            '--transcripts',
            '--last',
            '--since',
            '--from',
            '--to',
            '--all',
            '--session',
            '--json',
            'examples:',
            'exit codes:',
            'Only aggregates leave the script',
        ):
            self.assertIn(text, out)


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.folder = os.path.join(self.tmp.name, 'transcripts')
        self.name = write_main_session(self.folder)
        path = os.path.join(self.folder, self.name + '.jsonl')
        self.main = request_time.Thread(path)
        self.subs = request_time.load_subagents(path)
        self.row = request_time.measure_session(self.main, self.subs, self.name, '.')

    def tearDown(self):
        self.tmp.cleanup()

    def test_the_buckets_of_the_main_thread_add_up_to_its_span(self):
        row = self.row
        self.assertEqual(row['span_s'], 3010)
        self.assertEqual(
            row['main'],
            {
                'model': 147,  # every gap that ends in an assistant record, but the synthetic one and the stall
                'git': 4,  # b1
                'wait-agents': 407,  # the Agent call 1 + the subagent working 206 + the background gate 200
                'human': 2154,  # 394 with the subagent idle + the question 100 + /merge 100 + synthetic 10 + stall 1550
                'proof': 232,  # b2 60 + b3 30 + b4 120 + b5 2 (it went to the background) + the wait loop 20
                'tools': 1,  # the Edit
                'permission': 60,  # the push the person approved
                'read': 5,  # the Read 2 + cat 3
            },
        )
        self.assertEqual(sum(row['main'].values()), row['span_s'])
        self.assertEqual(row['active_s'], 3010 - 2154 - 60)
        self.assertEqual((row['model'], row['effort'], row['merges']), ('claude-opus-5-5', 'high', 1))
        self.assertEqual((row['request'], row['folder'], row['start']), ('invoice-export', '.', '2026-11-10T10:00'))

    def test_proofs_full_suites_by_phase_and_repeats(self):
        proofs = self.row['proofs']
        self.assertEqual((proofs['runs'], proofs['seconds'], proofs['wall_s']), (7, 580, 580))
        self.assertEqual(proofs['kinds']['full'], {'runs': 2, 'seconds': 330})
        self.assertEqual(proofs['kinds']['suite'], {'runs': 5, 'seconds': 250})
        self.assertEqual(proofs['full_outside_merge'], {'runs': 1, 'seconds': 120})
        # The gate of the merge ran in the background: it lasts until the notification of its task.
        self.assertEqual(proofs['full_in_merge'], {'runs': 1, 'seconds': 210})
        self.assertEqual(proofs['wait_loops'], {'runs': 1, 'seconds': 20})
        self.assertEqual(proofs['unresolved'], 0)
        self.assertEqual(
            proofs['repeats'],
            {
                'first': {'runs': 5, 'seconds': 280},  # the first run of each suite in each thread
                'no_change': {'runs': 2, 'seconds': 240},  # b3 after b2, and the gate again after an Edit before both
                'few_changes': {'runs': 1, 'seconds': 60},  # the subagent's suite again after its sed -i
                'many_changes': {'runs': 0, 'seconds': 0},
            },
        )
        self.assertEqual(proofs['full_repeats']['no_change'], {'runs': 1, 'seconds': 210})
        self.assertEqual(sorted(proofs['suites']), ['aiwp-gate.sh', 'test-a.sh', 'test-b.sh', 'test_invoice.py'])
        self.assertEqual(
            proofs['suites']['test_invoice.py'],
            {'kind': 'suite', 'main': 2, 'sub': 2, 'no_change': 1, 'runs': 4, 'seconds': 210},
        )
        self.assertEqual(proofs['suites']['test-a.sh']['seconds'], 20)  # one call, two suites: the time is shared

    def test_bash_calls_by_class_and_prompts(self):
        bash = self.row['bash']
        self.assertEqual(bash['git']['main'], {'runs': 2, 'seconds': 4})  # the push counts, its wait does not
        self.assertEqual(bash['proof']['main'], {'runs': 5, 'seconds': 440})
        self.assertEqual(bash['read']['main'], {'runs': 1, 'seconds': 3})
        self.assertEqual(bash['proof']['sub'], {'runs': 3, 'seconds': 160})
        self.assertEqual(bash['read']['sub'], {'runs': 1, 'seconds': 2})  # sed is a reading command, -i or not
        self.assertEqual(bash['other'], {'main': {'runs': 0, 'seconds': 0}, 'sub': {'runs': 0, 'seconds': 0}})
        self.assertEqual(self.row['prompted'], {'runs': 1, 'seconds': 60})

    def test_the_subagent_folder(self):
        self.assertEqual(len(self.subs), 2)  # the file with nothing to read is no thread
        developer, other = self.row['subagents']
        buckets = developer.pop('buckets')
        self.assertEqual(
            developer,
            {
                'type': 'developer',
                'model': 'opus',
                'effort': 'high',
                'phase': 'request',
                'start': '2026-11-10T10:00',
                'duration_s': 480,
                'active_s': 211,  # what it waited for after its report blocks nobody
                'model_s': 48,
                'proof_runs': 3,
                'proof_s': 160,
                'full_runs': 0,
            },
        )
        self.assertEqual(buckets, {'model': 48, 'proof': 160, 'read': 2, 'tools': 1, 'wait-proof': 0, 'idle': 269})
        # No meta file to read: the type is unknown, the model and the effort are the ones of its records.
        self.assertEqual((other['type'], other['model'], other['effort']), ('?', 'claude-haiku-5-5', 'low'))
        self.assertEqual((other['duration_s'], other['active_s'], other['proof_runs']), (10, 10, 0))

    def test_a_subagent_waiting_for_its_background_proof_is_working(self):
        records = [
            said(0),
            assistant(10, [bash('p1', 'bash tests/test-slow.sh')]),
            result(11, ['p1'], toolUseResult={'backgroundTaskId': 'slow'}),
            assistant(15),
            said(100, '<task-id>slow</task-id>'),
            assistant(110),
            said(200),
            assistant(205, [('q', 'ExitPlanMode', {})]),
            result(215, ['q']),
        ]
        write_session(self.folder, 'sub', records)
        thread = request_time.Thread(os.path.join(self.folder, 'sub.jsonl'), main=False)
        seconds, waits = thread.buckets(thread.background_proofs())
        self.assertEqual(dict(seconds), {'model': 29, 'proof': 1, 'wait-proof': 85, 'idle': 100})
        self.assertEqual(waits, [(thread.start + 110, thread.start + 200), (thread.start + 205, thread.start + 215)])
        self.assertEqual(
            request_time.working(thread, waits),
            [(thread.start, thread.start + 110), (thread.start + 200, thread.start + 205)],
        )

    def test_the_request_is_named_by_its_file_or_its_work_folder(self):
        def named(records, label='.'):
            write_session(self.folder, 'named', records)
            thread = request_time.Thread(os.path.join(self.folder, 'named.jsonl'))
            return request_time.request_of(thread, thread.bash_calls(), label)

        work = [assistant(5, [bash('w', 'ls tmp/work/2026-11-10-tax-report/billing-api')]), result(6, ['w'])]
        self.assertEqual(named([typed(0, '/caw-request', 'tax-report, stage 2')] + work), 'tax-report')
        self.assertEqual(named([typed(0, '/request', 'secret-prompt')] + work), 'tax-report')
        self.assertEqual(named([typed(0, '/merge', 'x.md')] + work), 'tax-report')
        self.assertEqual(named([typed(0, '/request')], 'tmp/work/2026-11-11-ledger/billing-api'), 'ledger')
        self.assertEqual(named([typed(0, '/request')], '.work/clones/2026-12-07-ledger/billing-api'), 'ledger')
        moved = [assistant(5, [bash('w', 'ls .work/clones/2026-12-07-tax-report/billing-api')]), result(6, ['w'])]
        self.assertEqual(named([typed(0, '/request', 'secret-prompt')] + moved), 'tax-report')
        self.assertEqual(named([typed(0, '/request')]), '?')

    def test_the_report_holds_only_aggregates(self):
        out = os.path.join(self.tmp.name, 'out.json')
        code, text, err = run('--transcripts', self.folder, '--json', out)
        self.assertEqual((code, err), (0, ''))
        data = Path(out).read_text(encoding='utf-8')
        for report in (text, data):
            for private in PRIVATE + (self.tmp.name, '/ws/', 'billing-api'):
                self.assertNotIn(private, report)
        parsed = json.loads(data)
        self.assertEqual(parsed['format'], request_time.FORMAT)
        self.assertEqual(parsed['sessions'], [json.loads(json.dumps(self.row))])
        self.assertEqual(parsed['total']['proofs'], parsed['sessions'][0]['proofs'])
        self.assertEqual((parsed['total']['session'], parsed['total']['request']), ('TOTAL', '1 sessions'))
        line = next(line for line in text.splitlines() if line.startswith('aaaa1111'))
        self.assertEqual(
            line.split(),
            'aaaa1111 invoice-export 11-10 10:00 50m10s 13m16s | 2m27s 3m52s 4s 5s 1s 6m47s | 7 9m40s 73% 1/1 2 4m00s '
            '| 2 3m41s 3 2m40s'.split(),
        )
        self.assertIn('  developer            opus     high       1    3m31s', text)
        self.assertRegex(text, r'full suites outside the merge phase: +1 +2m00s \| in the merge phase: +1 +3m30s')
        self.assertRegex(text, r'no edit \(pure repeat\) +2 +4m00s')
        self.assertRegex(text, r'test_invoice.py +suite +4 +3m30s +52s +2 +2 +1\n')
        self.assertNotIn('== each subagent ==', text)


class SelectionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.join(os.path.realpath(self.tmp.name), 'acme workspace')
        self.config = os.path.join(self.tmp.name, 'config')
        clone = os.path.join(self.root, 'tmp', 'work', '2026-11-11-tax-report', 'billing-api')
        os.makedirs(clone)
        base = os.path.join(self.config, 'projects', re.sub(r'[^A-Za-z0-9]', '-', self.root))
        self.folder = base
        write_main_session(base)
        # A session in a work clone: short, with a background proof no notification ends.
        write_session(
            base + '-tmp-work-2026-11-11-tax-report-billing-api',
            'bbbb2222-0000-4000-8000-000000000002',
            [
                'not json',
                {'type': 'system', 'timestamp': at(0, 11)},
                typed(0, '/caw-request', day=11, cwd=clone),
                assistant(5, [bash('c1', 'bash tests/check.sh --all')], day=11),
                result(6, ['c1'], day=11, toolUseResult={'backgroundTaskId': 'never'}),
                assistant(10, [bash('c2', 'npm test')], day=11),
                result(20, ['c2'], day=11),
                assistant(30, day=11),
            ],
        )
        # Folders that are no work clone: a test installation inside one, and one whose records say no folder.
        inside = base + '-tmp-work-2026-11-11-tax-report-billing-api-tmp-test-install-1-workspace'
        write_session(inside, 'eeee5555', [typed(0, '/request', day=11, cwd=os.path.join(clone, 'tmp', 'x'))])
        write_session(base + '-tmp-work-unknown', 'ffff6666', [typed(0, '/request', day=11), assistant(9, day=11)])
        # At the root: a session that only merged, one that ran no command, one with nothing to read.
        write_session(base, 'cccc3333', [typed(0, '/merge', day=12), assistant(400, day=12), assistant(410, day=12)])
        write_session(base, 'dddd4444', [said(0, day=13), assistant(7, day=13)])
        write_session(base, 'eeee0000', ['not json'])
        self.env = mock.patch.dict(os.environ, {'CLAUDE_CONFIG_DIR': self.config})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def sessions(self, *argv):
        """Returns the exit code and the sessions of the first table of a run at the root."""
        code, out, err = run('--root', self.root, *argv)
        self.assertNotIn(self.tmp.name, out + err)
        return code, [line.split()[0] for line in out.split('\n  model..agents')[0].splitlines()[2:-1]]

    def test_the_folders_of_the_root_and_of_its_work_clones(self):
        folders = request_time.transcript_folders(self.root)
        self.assertEqual([label for label, _ in folders], ['.', 'tmp/work/2026-11-11-tax-report/billing-api'])
        self.assertEqual(request_time.started_in(self.folder), None)
        self.assertEqual(request_time.transcript_folders(os.path.join(self.tmp.name, 'nowhere')), [])

    def test_which_sessions_a_run_reads(self):
        self.assertEqual(self.sessions(), (0, ['aaaa1111']))  # request sessions with 5 active minutes or more
        self.assertEqual(self.sessions('--min-active', '0'), (0, ['aaaa1111', 'bbbb2222']))
        self.assertEqual(self.sessions('--min-active', '0', '--last', '1'), (0, ['bbbb2222']))
        self.assertEqual(self.sessions('--all'), (0, ['aaaa1111', 'cccc3333']))
        self.assertEqual(self.sessions('--since', '2026-11-11', '--min-active', '0'), (0, ['bbbb2222']))
        self.assertEqual(self.sessions('--since', '2026-11-10T10:00', '--until', '2026-11-11'), (0, ['aaaa1111']))
        self.assertEqual(self.sessions('--session', 'dddd'), (0, ['dddd4444']))  # whatever it ran, however short
        self.assertEqual(self.sessions('--since', '2030-01-01'), (1, []))

    def test_a_clone_session_and_the_total(self):
        out = os.path.join(self.tmp.name, 'out.json')
        code, text, _ = run('--root', self.root, '--min-active', '0', '--json', out)
        data = json.loads(Path(out).read_text(encoding='utf-8'))
        clone = data['sessions'][1]
        self.assertEqual(code, 0)
        self.assertEqual(clone['folder'], 'tmp/work/2026-11-11-tax-report/billing-api')
        self.assertEqual(clone['request'], 'tax-report')
        self.assertEqual(clone['proofs']['unresolved'], 1)
        self.assertEqual(clone['proofs']['full_outside_merge'], {'runs': 1, 'seconds': 1})
        self.assertEqual(sorted(clone['proofs']['suites']), ['check.sh', 'npm-test'])
        total = data['total']
        self.assertEqual(total['span_s'], 3010 + 30)
        self.assertEqual(total['proofs']['runs'], 7 + 2)
        self.assertEqual(len(total['subagents']), 2)
        self.assertEqual(total['request'], '2 sessions')
        self.assertIn('background proofs with no notification found (time not counted): 1', text)

    def test_one_session_lists_each_subagent(self):
        code, text, _ = run('--root', self.root, '--session', 'aaaa1111')
        self.assertEqual(code, 0)
        self.assertRegex(
            text,
            r'== each subagent ==\n  11-10 10:00 request developer +opus +high +8m00s active +3m31s '
            r'proofs +3 \(2m40s, full 0\)\n',
        )

    def test_refusals(self):
        code, out, err = run('--root', os.path.join(self.tmp.name, 'nowhere'))
        self.assertEqual((code, out), (2, ''))
        self.assertIn('no transcript folder', err)
        self.assertNotIn(self.tmp.name, err)
        code, _, err = run('--transcripts', os.path.join(self.tmp.name, 'nowhere'))
        self.assertEqual(code, 2)
        code, _, err = run('--root', self.root, '--session', 'zzzz')
        self.assertEqual(code, 1)
        self.assertIn('no session matches', err)
        for argv in (['--since', 'yesterday'], ['--until', '2026-13'], ['--last', '0'], ['--last', '2', '--all']):
            code, _, err = run(*argv)
            self.assertEqual(code, 2, argv)
        self.assertEqual(request_time.parse_args([]).root, request_time.ROOT)


def two_requests():
    """A session holding two requests: the first with a proof and a subagent, a wait for the person, the second with a
    proof, a subagent and a gate that runs past the end of the window of WindowTests, then a merge."""
    return [
        typed(0, '/request', 'custom/requests/first-request.md'),
        assistant(10, [bash('p1', SUITE)]),
        result(70, ['p1']),
        assistant(80, [('a1', 'Agent', {'prompt': 'secret-prompt'})]),
        result(81, ['a1']),
        assistant(90),
        typed(1000, '/request', 'custom/requests/second-request.md'),
        assistant(1010, [bash('p2', SUITE)]),
        result(1040, ['p2']),
        assistant(1050, [bash('p3', 'bash scripts/aiwp-gate.sh')]),
        result(1200, ['p3']),
        assistant(1210),
        typed(1300, '/merge'),
        assistant(1310),
    ]


class WindowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.folder = os.path.join(self.tmp.name, 'transcripts')
        self.name = 'abcd1234-0000-4000-8000-000000000003'
        write_session(self.folder, self.name, two_requests())
        subagents = os.path.join(self.folder, self.name, 'subagents')
        write_session(subagents, 'agent-first', [said(82), assistant(85, [bash('f1', SUITE)]), result(145, ['f1'])])
        write_session(subagents, 'agent-second', [said(1015), assistant(1020), assistant(1030)])

    def tearDown(self):
        self.tmp.cleanup()

    def measure(self, *argv):
        """Runs the script on the session; returns its exit code, its text and its one session of the JSON."""
        out = os.path.join(self.tmp.name, 'out.json')
        code, text, err = run('--transcripts', self.folder, '--session', 'abcd', '--json', out, *argv)
        self.assertEqual((code, err), (0, ''))
        data = json.loads(Path(out).read_text(encoding='utf-8'))
        self.assertEqual(len(data['sessions']), 1)
        return text, data['sessions'][0]

    def test_only_the_activity_inside_the_window_is_counted(self):
        text, row = self.measure('--from', at(1000), '--to', '2026-11-10T10:18:20')
        self.assertEqual(row['request'], 'second-request')
        self.assertEqual(
            (row['start'], row['end'], row['span_s'], row['active_s']), (at(1000)[:16], at(1050)[:16], 50, 50)
        )
        self.assertEqual(row['main'], {'model': 20, 'proof': 30})
        # The gate starts inside and ends after the window: cut at its end, 1100 - 1050.
        self.assertEqual((row['proofs']['runs'], row['proofs']['seconds']), (2, 30 + 50))
        self.assertEqual(row['proofs']['repeats']['first'], {'runs': 2, 'seconds': 30 + 50})
        self.assertEqual([sub['start'] for sub in row['subagents']], [at(1015)[:16]])
        self.assertEqual(row['merges'], 0)
        self.assertEqual(row['window'], {'from': at(1000), 'to': at(1100)})
        self.assertIn(f'  window: from {at(1000)} (included) to {at(1100)} (excluded);', text)
        # The end is excluded: a record and a Bash call exactly at --to are left out, one at --from is kept.
        _, row = self.measure('--from', at(1000), '--to', at(1050))
        self.assertEqual((row['span_s'], row['proofs']['runs'], row['main']), (40, 1, {'model': 10, 'proof': 30}))

    def test_an_open_end_and_no_window(self):
        _, row = self.measure('--from', '2026-11-10T10:16')
        self.assertEqual((row['request'], row['span_s'], row['merges']), ('second-request', 310, 1))
        self.assertEqual(row['proofs']['runs'], 2)
        self.assertEqual(row['window'], {'from': '2026-11-10T10:16:00Z', 'to': None})
        _, row = self.measure('--to', '2026-11-10T10:15')
        self.assertEqual(
            (row['request'], row['span_s'], row['proofs']['runs'], len(row['subagents'])), ('first-request', 90, 2, 1)
        )
        text, row = self.measure()
        self.assertEqual(
            (row['request'], row['span_s'], row['proofs']['runs'], row['merges']), ('first-request', 1310, 4, 1)
        )
        self.assertEqual(row['window'], None)
        self.assertNotIn('window:', text)

    def test_a_window_with_no_record_and_the_refusals(self):
        code, _, err = run('--transcripts', self.folder, '--session', 'abcd', '--from', at(91), '--to', at(999))
        self.assertEqual(code, 1)
        self.assertIn('no session matches', err)
        for argv in (
            ['--from', at(0)],
            ['--session', 'abcd', '--from', 'yesterday'],
            ['--session', 'abcd', '--to', '2026-11-10T10:16:00+01:00'],
            ['--session', 'abcd', '--to', '2026-02-30'],
            ['--session', 'abcd', '--from', at(10), '--to', at(10)],
            ['--session', 'abcd', '--from', at(20), '--to', at(10)],
        ):
            code, _, err = run('--transcripts', self.folder, *argv)
            self.assertEqual(code, 2, argv)
            self.assertIn('--', err)


if __name__ == '__main__':
    unittest.main()
