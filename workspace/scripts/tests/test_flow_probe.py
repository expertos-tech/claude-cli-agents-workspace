"""Unit tests of scripts/flow-probe.py (product-urgent-fixes BR-13 / AC-13), in-process, on a temporary data root
custom/ that is a git repository of its own with a bare origin. The plans and requests are invented (billing-api,
invoice-export)."""

import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location('flow_probe', SCRIPTS / 'flow-probe.py')
fp = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fp)

PLAN = '# Invoice export\n\nA plan.\n'
ENV = {
    'GIT_AUTHOR_NAME': 'Test',
    'GIT_AUTHOR_EMAIL': 'test@example.com',
    'GIT_COMMITTER_NAME': 'Test',
    'GIT_COMMITTER_EMAIL': 'test@example.com',
    'GIT_CONFIG_GLOBAL': os.devnull,
    'GIT_CONFIG_NOSYSTEM': '1',
}


@unittest.skipUnless(shutil.which('git'), 'needs git')
class Base(unittest.TestCase):
    """custom/ cloned from a bare origin, on the branch docs/invoice-export."""

    def setUp(self):
        """Creates the bare origin and the clone custom/ with a first commit on the branch."""
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.env = dict(os.environ, **ENV)
        base = Path(self.tmp.name)
        self.origin = base / 'origin.git'
        self.root = base / 'custom'
        self.git(base, 'init', '-q', '--bare', str(self.origin))
        self.git(base, 'clone', '-q', str(self.origin), str(self.root))
        self.git(self.root, 'checkout', '-q', '-b', 'docs/invoice-export')
        (self.root / 'README.md').write_text('custom\n', encoding='utf-8')
        self.commit('chore: start', 'README.md')

    def git(self, repo, *args):
        """Runs git -C <repo>; returns its stdout, failing the test on a non-zero exit."""
        proc = subprocess.run(['git', '-C', str(repo), *args], capture_output=True, text=True, env=self.env,
                              check=False)  # fmt: skip
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return proc.stdout.strip()

    def commit(self, message, *paths, push=True):
        """Commits those paths; pushes the branch; returns the sha."""
        self.git(self.root, 'add', '-A', '--', *paths)
        self.git(self.root, 'commit', '-q', '-m', message)
        if push:
            self.git(self.root, 'push', '-q', 'origin', 'HEAD')
        return self.git(self.root, 'rev-parse', 'HEAD')

    def index(self, *args):
        """Runs index.py on custom/."""
        proc = subprocess.run([sys.executable, '-I', '-B', str(SCRIPTS / 'index.py'), '--root', str(self.root),
                               *args], capture_output=True, text=True, check=False)  # fmt: skip
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)

    def add_plan(self, name='invoice-export', push=True, extra=()):
        """Writes a plan, adds it to the index, commits it (with extra paths) and returns the sha."""
        folder = self.root / 'plans' / 'planning'
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f'{name}.md').write_text(PLAN, encoding='utf-8')
        self.index('add', 'plan', name, 'summary=Invoice export')
        return self.commit(f'docs(plans): {name}', f'plans/planning/{name}.md', 'plans/index.json', *extra,
                           push=push)  # fmt: skip

    def probe(self, *argv):
        """Runs main in-process with the git environment; returns (exit code, stdout, stderr)."""
        out, err = io.StringIO(), io.StringIO()
        saved = dict(os.environ)
        os.environ.update(ENV)
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = fp.main(['--root', str(self.root), '--skill', '/draft-prompt', *argv])
        finally:
            os.environ.clear()
            os.environ.update(saved)
        return code, out.getvalue(), err.getvalue()

    def record(self, *argv):
        """The JSON log line of a run (--json), asserting exit 0."""
        code, out, err = self.probe('--json', *argv)
        self.assertEqual(code, 0, err)
        return json.loads(out)


class PlanAdded(Base):
    """product-urgent-fixes BR-13 / AC-13: a plan added in a clone of custom/."""

    def test_plan_added_board_ok(self):
        """product-urgent-fixes BR-13 / AC-13: the board shows each check of the plan, OK."""
        sha = self.add_plan()
        code, out, _err = self.probe('--op', 'plan-add', 'plan:invoice-export', '--sha', sha, '--branch',
                                     'docs/invoice-export')  # fmt: skip
        self.assertEqual(code, 0)
        self.assertIn('━━━ FLOW PROBE: /draft-prompt', out)
        self.assertIn('plan-add plan:invoice-export:  index-check ok · status ok · file ok · history ok · remote ok'
                      ' · only ok · format skip', out)  # fmt: skip
        self.assertIn('Result:  OK   log: not written', out)

    def test_log_line_appended(self):
        """product-urgent-fixes BR-13: --log appends the JSON line, earlier lines kept."""
        sha = self.add_plan()
        log = Path(self.tmp.name) / 'logs' / 'flow-probe.jsonl'
        log.parent.mkdir()
        log.write_text('{"earlier": true}\n', encoding='utf-8')
        args = ('--session', 'rq-a-b', '--log', str(log), '--op', 'plan-add', 'plan:invoice-export', '--sha', sha,
                '--branch', 'docs/invoice-export')  # fmt: skip
        code, out, _err = self.probe(*args)
        self.assertEqual(code, 0)
        self.assertIn(f'log: {log}', out)
        lines = log.read_text(encoding='utf-8').splitlines()
        self.assertEqual(len(lines), 2)
        line = json.loads(lines[1])
        self.assertEqual((line['skill'], line['session']), ('/draft-prompt', 'rq-a-b'))
        self.assertEqual(line['operations'][0]['result'], 'ok')
        self.assertEqual(line['operations'][0]['sha'], sha)


class Failures(Base):
    """product-urgent-fixes BR-13 / AC-13: a failing check ends normally, with what was expected and seen."""

    def test_wrong_status_fails_exit_zero(self):
        """product-urgent-fixes AC-13: a plan expected promoted shows the failure, exit 0."""
        sha = self.add_plan()
        code, out, _err = self.probe('--op', 'plan-promote', 'plan:invoice-export', '--sha', sha, '--branch',
                                     'docs/invoice-export')  # fmt: skip
        self.assertEqual(code, 0)
        self.assertIn('status fail', out)
        self.assertIn('expected status promoted, seen planning', out)
        self.assertIn('Result:  FAIL (plan:invoice-export status: expected status promoted, seen planning', out)

    def test_commit_not_pushed_fails_remote(self):
        """product-urgent-fixes BR-13: a commit the remote does not hold fails remote."""
        sha = self.add_plan(push=False)
        result = self.record('--op', 'plan-add', 'plan:invoice-export', '--sha', sha, '--branch',
                             'docs/invoice-export')['operations'][0]  # fmt: skip
        self.assertEqual(result['checks']['remote'], 'fail')
        self.assertIn(f'expected {sha} in origin/docs/invoice-export', result['detail'])

    def test_stray_file_fails_only(self):
        """product-urgent-fixes BR-13: a file of no probed item in the commit fails only."""
        (self.root / 'notes.md').write_text('x\n', encoding='utf-8')
        sha = self.add_plan(extra=('notes.md',))
        result = self.record('--op', 'plan-add', 'plan:invoice-export', '--sha', sha, '--branch',
                             'docs/invoice-export')['operations'][0]  # fmt: skip
        self.assertEqual(result['checks']['only'], 'fail')
        self.assertIn('seen notes.md', result['detail'])
        self.assertEqual(result['result'], 'fail')

    def test_old_history_fails(self):
        """product-urgent-fixes BR-13: a history before --since fails history."""
        sha = self.add_plan()
        result = self.record('--since', '2999-01-01T00:00:00Z', '--op', 'plan-add', 'plan:invoice-export', '--sha',
                             sha, '--branch', 'docs/invoice-export')['operations'][0]  # fmt: skip
        self.assertEqual(result['checks']['history'], 'fail')

    def test_unknown_item_fails_not_raises(self):
        """product-urgent-fixes BR-13: an item the index does not have fails status, file and history, exit 0."""
        self.add_plan()
        checks = self.record('--op', 'plan-add', 'plan:billing-api')['operations'][0]['checks']
        self.assertEqual([checks[c] for c in ('status', 'file', 'history')], ['fail'] * 3)

    def test_unwritable_log_still_ends(self):
        """product-urgent-fixes BR-13: a log that cannot be written is named, exit 0."""
        self.add_plan()
        blocker = Path(self.tmp.name) / 'file'
        blocker.write_text('x', encoding='utf-8')
        code, out, err = self.probe('--log', str(blocker / 'log.jsonl'), '--op', 'plan-add', 'plan:invoice-export')
        self.assertEqual(code, 0)
        self.assertIn('not written (', out)
        self.assertIn('was not appended', err)


class UsageLog(Base):
    """product-urgent-fixes BR-13 / AC-13: with the usage log of the workspace holding --root on, the probe writes its
    one flow-probe event there; off, nothing; a log that cannot be written never stops it nor warns."""

    SESSION = '0f4c2a9e-1b2c-4d5e-8f90-aa11bb22cc33'

    def setUp(self):
        """Makes the temporary folder above custom/ a workspace: the marker scripts/usage-log.py and .work/."""
        super().setUp()
        self.workspace = Path(self.tmp.name)
        (self.workspace / 'scripts').mkdir()
        (self.workspace / 'scripts' / 'usage-log.py').write_text('', encoding='utf-8')
        (self.workspace / '.work').mkdir()
        os.environ['CLAUDE_CODE_SESSION_ID'] = self.SESSION
        self.addCleanup(os.environ.pop, 'CLAUDE_CODE_SESSION_ID', None)

    def flag(self):
        """Turns the workspace's usage log on."""
        (self.workspace / '.work' / 'usage-log').mkdir(parents=True)
        (self.workspace / '.work' / 'usage-log' / 'on').write_text('on\n', encoding='utf-8')

    def events(self):
        """The events of the workspace's usage log."""
        folder = self.workspace / 'logs' / 'usage'
        lines = [line for f in sorted(folder.glob('*.jsonl')) for line in f.read_text(encoding='ascii').splitlines()]
        return [json.loads(line) for line in lines]

    def test_flag_on_writes_one_event(self):
        """product-urgent-fixes BR-13 / AC-13: flag on, one flow-probe event: the operation, the item, each check's
        result, metadata only (no detail text, no path)."""
        self.flag()
        sha = self.add_plan()
        code, out, err = self.probe('--session', 'rq-a-b', '--op', 'plan-add', 'plan:invoice-export', '--sha', sha,
                                    '--branch', 'docs/invoice-export', '--op', 'plan-promote',
                                    'plan:invoice-export')  # fmt: skip
        self.assertEqual((code, err), (0, ''))
        self.assertIn('━━━ FLOW PROBE: /draft-prompt', out)
        events = self.events()
        self.assertEqual(len(events), 1)
        event = events[0]
        self.assertEqual(event['event'], 'flow-probe')
        self.assertEqual((event['skill'], event['name'], event['session']), ('draft-prompt', 'rq-a-b', self.SESSION))
        first, second = event['operations']
        self.assertEqual((first['operation'], first['item'], first['sha'], first['result']),
                         ('plan-add', 'plan:invoice-export', sha, 'ok'))  # fmt: skip
        self.assertEqual(first['checks']['format'], 'skip')
        self.assertEqual(first['checks']['remote'], 'ok')
        self.assertEqual((second['result'], second['checks']['status']), ('fail', 'fail'))
        text = json.dumps(event)
        self.assertNotIn('expected', text)
        self.assertNotIn(self.tmp.name, text)

    def test_flag_off_writes_nothing(self):
        """product-urgent-fixes BR-13 / AC-13: flag off, no usage log written."""
        self.add_plan()
        code, _out, _err = self.probe('--op', 'plan-add', 'plan:invoice-export')
        self.assertEqual(code, 0)
        self.assertFalse((self.workspace / 'logs').exists())

    def test_a_usage_log_that_cannot_be_written(self):
        """product-urgent-fixes BR-13 / AC-13: a usage log that cannot be written: the board still shown, exit 0,
        nothing on stderr (never a warning)."""
        self.flag()
        self.add_plan()
        (self.workspace / 'logs').write_text('a file where the folder goes\n', encoding='utf-8')
        code, out, err = self.probe('--op', 'plan-add', 'plan:invoice-export')
        self.assertEqual((code, err), (0, ''))
        self.assertIn('Result:  OK   log: not written', out)


class Skips(Base):
    """product-urgent-fixes BR-13: each check's skip."""

    def test_no_sha_skips_remote_and_only(self):
        """product-urgent-fixes BR-13: no --sha: remote and only skip; format skips outside request-add, convert."""
        self.add_plan()
        checks = self.record('--op', 'plan-add', 'plan:invoice-export')['operations'][0]['checks']
        self.assertEqual(checks['remote'], 'skip: no commit given')
        self.assertEqual(checks['only'], 'skip: no commit given')
        self.assertEqual(checks['format'], 'skip: not request-add or convert')

    def test_ref_skips_index_check(self):
        """product-urgent-fixes BR-13: at a published ref, index-check skips and the rest reads the ref."""
        sha = self.add_plan()
        result = self.record('--op', 'plan-add', 'plan:invoice-export', '--ref', 'docs/invoice-export', '--sha',
                             sha)['operations'][0]  # fmt: skip
        self.assertEqual(result['checks']['index-check'], 'skip: a published ref')
        self.assertEqual(result['result'], 'ok', result['detail'])

    def test_promotion_at_ref_skips_only(self):
        """product-urgent-fixes BR-13: a promotion read at its published ref skips only (a version commit)."""
        sha = self.add_plan()
        result = self.record('--op', 'promote-qa', 'plan:invoice-export', '--status', 'planning', '--ref',
                             'docs/invoice-export', '--sha', sha)['operations'][0]  # fmt: skip
        self.assertEqual(result['checks']['only'], 'skip: a version commit, checked by the flow')
        self.assertEqual(result['checks']['remote'], 'ok')

    def test_convert_skips_history(self):
        """product-urgent-fixes BR-13: convert skips history."""
        self.add_plan()
        checks = self.record('--op', 'convert', 'plan:invoice-export', '--status', 'planning')['operations'][0]
        self.assertEqual(checks['checks']['history'], 'skip: no status change')

    def test_bugfix_skips(self):
        """product-urgent-fixes BR-13: bugfix skips status, file, history and only; tags read on origin."""
        sha = self.add_plan()
        self.git(self.root, 'tag', '-a', 'v1.0.1', '-m', 'v1.0.1')
        self.git(self.root, 'push', '-q', 'origin', 'v1.0.1')
        result = self.record('--op', 'bugfix', 'work:invoice-fix', '--sha', sha, '--branch', 'docs/invoice-export',
                             '--tag', 'v1.0.1')['operations'][0]  # fmt: skip
        checks = result['checks']
        self.assertEqual([checks[c] for c in ('status', 'file', 'history')], ['skip: /bugfix moves no request'] * 3)
        self.assertEqual(checks['only'], 'skip: a version commit, checked by the flow')
        self.assertEqual(checks['remote'], 'ok')

    def test_missing_tag_fails_remote(self):
        """product-urgent-fixes BR-13: a tag origin does not hold fails remote."""
        sha = self.add_plan()
        result = self.record('--op', 'promote-qa', 'plan:invoice-export', '--status', 'planning', '--sha', sha,
                             '--branch', 'docs/invoice-export', '--tag', 'v9.9.9-rc.1')['operations'][0]  # fmt: skip
        self.assertIn('expected one tag v9.9.9-rc.1 on origin, seen 0', result['detail'])


class Usage(Base):
    """product-urgent-fixes BR-13: usage errors exit 2."""

    def test_usage_errors(self):
        """product-urgent-fixes BR-13: no --op, an unknown operation, a bad item, a work item outside bugfix."""
        cases = (
            [],
            ['--op', 'teleport', 'plan:x'],
            ['--op', 'plan-add', 'x'],
            ['--op', 'plan-add', 'work:x'],
            ['--op', 'plan-add', 'plan:x', '--bogus'],
            ['--since', 'yesterday', '--op', 'plan-add', 'plan:x'],
        )
        for argv in cases:
            with self.subTest(argv=argv):
                code, out, err = self.probe(*argv)
                self.assertEqual(code, 2)
                self.assertEqual(out, '')
                self.assertIn('error:', err)

    def test_help(self):
        """product-urgent-fixes BR-13: --help prints the usage, exit 0."""
        code, out, _err = self.probe('--help')
        self.assertEqual(code, 0)
        self.assertIn('Exit codes', out)


# ----- the same logic with no git: a fake runner in place of the module's run() -----

PLAN_PATH = 'plans/planning/invoice-export.md'


class FakeRun:
    """Answers the commands the probe runs (git, index.py, request-format.py) from a table, recording each argv.

    Each answer is (exit code, stdout, stderr), or a callable taking the argv and returning one."""

    def __init__(self, top, prefix='', **answers):
        """top and prefix: what git rev-parse --show-toplevel --show-prefix prints; answers override the defaults."""
        now = fp.stamp(fp.utc_now())
        entry = {
            'kind': 'plan',
            'name': 'invoice-export',
            'status': 'planning',
            'path': f'custom/{PLAN_PATH}',
            'history': [{'to': 'planning', 'at': now}],
        }
        self.answers = {
            'rev-parse': (0, f'{top}\n{prefix}\n', ''),
            'fetch': (0, '', ''),
            'index check': (0, 'OK\n', ''),
            'index show': (0, json.dumps({'item': entry}), ''),
            'ls-files': (0, f'{prefix}{PLAN_PATH}\n{prefix}plans/planning/other.md\n', ''),
            'ls-tree': (0, f'{prefix}{PLAN_PATH}\n', ''),
            'merge-base': (0, '', ''),
            'ls-remote': (0, '1a2b\trefs/tags/v1.2.0-rc.1\n', ''),
            'show index': lambda argv: (
                (128, '', '') if 'archive/' in argv[-1] else (0, json.dumps({'items': [entry]}), '')
            ),
            'show commit': (0, f'A\t{prefix}{PLAN_PATH}\nM\t{prefix}plans/index.json\n', ''),
            'format': (0, '', ''),
        }
        self.answers.update(answers)
        self.calls = []

    def key(self, argv):
        """The table key of a command."""
        if argv[0] == 'git':
            verb = argv[3]
            if verb == 'show':
                return 'show commit' if '--name-status' in argv else 'show index'
            return verb
        script = Path(argv[3]).name
        if script == 'index.py':
            return 'index check' if 'check' in argv else 'index show'
        return 'format'

    def __call__(self, argv, cwd=None):
        """The answer of a command."""
        self.calls.append(list(argv))
        answer = self.answers[self.key(argv)]
        return answer(argv) if callable(answer) else answer


class NoGit(unittest.TestCase):
    """product-urgent-fixes BR-13 / AC-13: the probe's logic on a fake runner, measured where git is not installed."""

    def setUp(self):
        """A temporary folder holding the data root custom/ (never a repository: the runner is fake)."""
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.root = self.base / 'custom'
        self.root.mkdir()
        self.fake = FakeRun(self.root)

    def probe(self, *argv, skill=('--skill', '/draft-prompt')):
        """Runs main in-process on the fake runner; returns (exit code, stdout, stderr)."""
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(fp, 'run', self.fake), contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(err):  # fmt: skip
            code = fp.main(['--root', str(self.root), *skill, *argv])
        return code, out.getvalue(), err.getvalue()

    def result(self, *argv):
        """The one operation of the JSON log line of a run, asserting exit 0."""
        code, out, err = self.probe('--json', *argv)
        self.assertEqual(code, 0, err)
        return json.loads(out)['operations'][0]

    def plan_add(self, *extra):
        """The result of plan-add plan:invoice-export with a sha and a branch, extra options after them."""
        return self.result('--op', 'plan-add', 'plan:invoice-export', '--sha', '1a2b3c4', '--branch', 'docs/x', *extra)

    def test_all_ok_board_and_log(self):
        """product-urgent-fixes BR-13 / AC-13: every check ok, the board, the log line appended, the index options."""
        log = self.base / 'logs' / 'probe.jsonl'
        args = ('--group-alias', 'a=b', '--self-repo', 'acme', '--log', str(log), '--op', 'plan-add',
                'plan:invoice-export', '--sha', '1a2b3c4', '--branch', 'docs/x')  # fmt: skip
        code, out, _err = self.probe(*args)
        self.assertEqual(code, 0)
        self.assertIn('━━━ FLOW PROBE: /draft-prompt', out)
        self.assertIn('index-check ok · status ok · file ok · history ok · remote ok · only ok · format skip', out)
        self.assertIn(f'Result:  OK   log: {log}', out)
        self.assertEqual(json.loads(log.read_text(encoding='utf-8'))['operations'][0]['result'], 'ok')
        index_call = next(c for c in self.fake.calls if c[0] != 'git')
        self.assertIn('--group-alias', index_call)
        self.assertIn('--self-repo', index_call)
        fetches = [c for c in self.fake.calls if c[0] == 'git' and c[3] == 'fetch']
        self.assertEqual(len(fetches), 1)

    def test_format_and_no_focus(self):
        """product-urgent-fixes BR-13: request-add runs request-format.py, --no-focus passed; a failure fails it."""
        entry = {'kind': 'request', 'name': 'billing-api', 'status': 'to-do', 'path': 'custom/requests/to-do/'
                 'billing-api.md', 'history': [{'to': 'to-do', 'at': fp.stamp(fp.utc_now())}]}  # fmt: skip
        self.fake = FakeRun(self.root, **{'index show': (0, json.dumps({'item': entry}), ''),
                                          'ls-files': (0, 'requests/to-do/billing-api.md\n', '')})  # fmt: skip
        checks = self.result('--no-focus', '--op', 'request-add', 'request:billing-api')['checks']
        self.assertEqual(checks['format'], 'ok')
        self.assertIn('--no-focus', self.fake.calls[-1])
        self.fake.answers['format'] = (1, 'missing section Objective\n', '')
        got = self.result('--op', 'request-add', 'request:billing-api')
        self.assertIn('format: expected request-format.py to pass, seen: missing section Objective', got['detail'])

    def test_each_check_fails(self):
        """product-urgent-fixes BR-13 / AC-13: each check's fail path names what was expected and what was seen."""
        cases = (
            ('index check', (1, '', 'broken index\n'), 'expected index check OK, seen: broken index'),
            ('index show', (1, 'not json', ''), 'expected an entry of plan:invoice-export, seen: not json (exit 1)'),
            ('ls-files', (128, '', 'fatal: bad\n'), 'expected the files of plans, archive/plans, seen: fatal: bad'),
            ('ls-files', (0, 'plans/doing/invoice-export.md\n', ''), 'seen plans/doing/invoice-export.md'),
            ('ls-files', (0, '', ''), f'expected the one file {PLAN_PATH}, seen none'),
            ('fetch', (1, '', 'no remote\n'), 'expected git fetch -q origin to pass'),
            ('merge-base', (1, '', ''), 'expected 1a2b3c4 in origin/docs/x, seen not'),
            ('merge-base', (128, '', 'fatal: bad object\n'), 'seen fatal: bad object'),
            ('show commit', (128, '', ''), 'expected the commit 1a2b3c4, seen: (nothing)'),
            ('show commit', (0, f'A\t{PLAN_PATH}\nA\tnotes.md\n', ''), 'seen notes.md'),
            ('rev-parse', (128, '', 'fatal: not a git repository\n'), 'expected a git repository at'),
        )
        for key, answer, expected in cases:
            with self.subTest(key=key, expected=expected):
                self.fake = FakeRun(self.root, **{key: answer})
                got = self.plan_add()
                self.assertEqual(got['result'], 'fail')
                self.assertIn(expected, got['detail'])

    def test_status_history_and_request(self):
        """product-urgent-fixes BR-13: a wrong status, plan-promote's request, a history elsewhere or too old."""
        entry = {'status': 'promoted', 'request': 'other', 'path': 'custom/plans/promoted/invoice-export.md',
                 'history': [{'to': 'promoted', 'at': '2001-01-01T00:00:00Z'}]}  # fmt: skip
        self.fake = FakeRun(self.root, **{'index show': (0, json.dumps({'item': entry}), ''),
                                          'ls-files': (0, 'plans/promoted/invoice-export.md\n', '')})  # fmt: skip
        got = self.result('--op', 'plan-promote', 'plan:invoice-export', '--request', 'billing-api')
        self.assertIn('expected request billing-api, seen other', got['detail'])
        self.assertIn('expected the last history at or after', got['detail'])
        self.assertEqual(got['checks']['file'], 'ok')
        self.assertEqual(self.result('--op', 'start', 'plan:invoice-export')['checks']['status'], 'fail')
        entry['history'] = ['not a dict']
        self.fake.answers['index show'] = (0, json.dumps({'item': entry}), '')
        got = self.result('--op', 'plan-promote', 'plan:invoice-export')
        self.assertIn('expected the last history to promoted, seen to None', got['detail'])
        self.assertEqual(got['checks']['status'], 'ok')

    def test_remote_needs_branch_and_tags(self):
        """product-urgent-fixes BR-13: a sha with no branch fails remote; each tag must be listed once on origin."""
        got = self.result('--op', 'plan-add', 'plan:invoice-export', '--sha', '1a2b3c4')
        self.assertIn('remote: expected --branch with --sha, seen none', got['detail'])
        self.assertEqual(self.plan_add('--tag', 'v1.2.0-rc.1')['checks']['remote'], 'ok')
        self.fake.answers['ls-remote'] = (0, '', '')
        self.assertIn('expected one tag v1.2.0 on origin, seen 0', self.plan_add('--tag', 'v1.2.0')['detail'])

    def test_remote_at_another_repository(self):
        """product-urgent-fixes BR-13: --remote-at runs the remote and only checks in that repository."""
        self.plan_add('--remote-at', str(self.base / 'billing-api'))
        merge = next(c for c in self.fake.calls if c[0] == 'git' and c[3] == 'merge-base')
        self.assertEqual(merge[2], str(self.base / 'billing-api'))

    def test_a_fault_of_the_probe_is_a_fail(self):
        """product-urgent-fixes BR-13: an exception inside a check fails it with its type, the probe still ends."""

        def broken(argv):
            """A command that raises, as a fault of the probe would."""
            raise RuntimeError('boom')

        self.fake = FakeRun(self.root, **{'index check': broken})
        got = self.plan_add()
        self.assertEqual(got['checks']['index-check'], 'fail')
        self.assertIn('expected the check to run, seen RuntimeError: boom', got['detail'])

    def test_at_a_published_ref(self):
        """product-urgent-fixes BR-13: --ref reads the published index and tree; one entry exactly; JSON that parses."""
        got = self.result('--op', 'plan-add', 'plan:invoice-export', '--ref', 'developer', '--sha', '1a2b3c4')
        self.assertEqual(got['checks']['index-check'], 'skip: a published ref')
        self.assertEqual([got['checks'][c] for c in ('status', 'file', 'history', 'remote', 'only')], ['ok'] * 5)
        self.assertTrue(any(c[0] == 'git' and c[3] == 'ls-tree' for c in self.fake.calls))
        self.fake.answers['show index'] = lambda argv: (128, '', '') if 'archive/' in argv[-1] else (0, '{', '')
        self.assertIn(
            'expected a JSON index at origin/developer:plans/index.json',
            self.result('--op', 'plan-add', 'plan:invoice-export', '--ref', 'developer')['detail'],
        )
        self.fake.answers['show index'] = (0, json.dumps({'items': []}), '')
        self.assertIn(
            'expected one entry of plan:invoice-export at origin/developer, seen 0',
            self.result('--op', 'plan-add', 'plan:invoice-export', '--ref', 'developer')['detail'],
        )
        got = self.result('--op', 'promote-qa', 'plan:invoice-export', '--status', 'planning', '--ref', 'qa',
                          '--sha', '1a2b3c4')  # fmt: skip
        self.assertEqual(got['checks']['only'], 'skip: a version commit, checked by the flow')

    def test_skips(self):
        """product-urgent-fixes BR-13: no sha skips remote and only; convert skips history; bugfix skips the item."""
        checks = self.result('--op', 'plan-add', 'plan:invoice-export')['checks']
        self.assertEqual((checks['remote'], checks['only']), ('skip: no commit given', 'skip: no commit given'))
        entry = {'status': 'doing', 'path': 'custom/requests/doing/billing-api.md'}
        self.fake = FakeRun(self.root, **{'index show': (0, json.dumps({'item': entry}), ''),
                                          'ls-files': (0, 'requests/doing/billing-api.md\n', '')})  # fmt: skip
        self.assertEqual(self.result('--op', 'convert', 'request:billing-api')['checks']['history'],
                         'skip: no status change')  # fmt: skip
        checks = self.result('--op', 'bugfix', 'work:fix-x', '--sha', '1a2b3c4', '--branch', 'qa')['checks']
        self.assertEqual([checks[c] for c in ('status', 'file', 'history')], ['skip: /bugfix moves no request'] * 3)
        self.assertEqual(checks['only'], 'skip: a version commit, checked by the flow')

    def test_an_unwritable_log(self):
        """product-urgent-fixes BR-13: a log that cannot be appended is named on stderr and in the board, exit 0."""
        (self.base / 'file').write_text('x\n', encoding='utf-8')
        code, out, err = self.probe('--log', str(self.base / 'file' / 'probe.jsonl'), '--op', 'plan-add',
                                    'plan:invoice-export')  # fmt: skip
        self.assertEqual(code, 0)
        self.assertIn('the log line was not appended', err)
        self.assertIn('log: not written (', out)

    def test_usage_log_event(self):
        """product-urgent-fixes BR-13: with the usage log of the workspace on, one flow-probe event, metadata only;
        off, nothing; a log that cannot be written is dropped silently."""
        (self.base / 'scripts').mkdir()
        (self.base / 'scripts' / 'usage-log.py').write_text('# marker\n', encoding='utf-8')
        logs = self.base / 'logs' / 'usage'
        self.assertEqual(self.probe('--op', 'plan-add', 'plan:invoice-export')[0], 0)
        self.assertFalse(logs.exists())
        flag = self.base / '.work' / 'usage-log' / 'on'
        flag.parent.mkdir(parents=True)
        flag.write_text('on\n', encoding='utf-8')
        code, _out, err = self.probe('--session', 'rq-a-b', '--op', 'plan-add', 'plan:invoice-export')
        self.assertEqual((code, err), (0, ''))
        (day,) = logs.iterdir()
        event = json.loads(day.read_text(encoding='utf-8').splitlines()[-1])
        self.assertEqual((event['event'], event['skill'], event['name']), ('flow-probe', 'draft-prompt', 'rq-a-b'))
        self.assertEqual(event['operations'][0]['checks']['remote'], 'skip')
        self.assertNotIn('detail', event['operations'][0])
        shutil.rmtree(self.base / 'logs')
        (self.base / 'logs').write_text('a file in the way\n', encoding='utf-8')
        code, _out, err = self.probe('--op', 'plan-add', 'plan:invoice-export')
        self.assertEqual((code, err), (0, ''))

    def test_usage_errors(self):
        """product-urgent-fixes BR-13: each usage error exits 2 with nothing on stdout."""
        cases = (
            (['--op', 'plan-add', 'plan:x'], ()),
            (['--bogus'], ('--skill', '/x')),
            (['--op'], ('--skill', '/x')),
            (['--op', 'plan-add', 'plan:x', '--root', ''], ('--skill', '/x', '--root', '')),
        )
        for argv, skill in cases:
            with self.subTest(argv=argv):
                code, out, err = self.probe(*argv, skill=skill)
                self.assertEqual((code, out), (2, ''))
                self.assertIn('error:', err)
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = fp.main(['--skill', '/x', '--op', 'plan-add', 'plan:x'])
        self.assertEqual(code, 2)
        self.assertIn('no --root', err.getvalue())
        with contextlib.redirect_stdout(out):
            self.assertEqual(fp.main(['-h']), 0)


class Helpers(unittest.TestCase):
    """product-urgent-fixes BR-13: the pure helpers of the probe."""

    def test_commit_paths_and_allowed(self):
        """Both paths of a rename; the index files, the archive README of a drop, the items' files, nothing else."""
        self.assertEqual(fp.commit_paths('R100\ta.md\tb.md\nbad line\n'), [('R', 'a.md'), ('R', 'b.md')])
        drop = [{'operation': 'drop', 'kind': 'request', 'name': 'billing-api'}]
        work = [{'operation': 'bugfix', 'kind': 'work', 'name': 'fix-x'}]
        self.assertTrue(fp.allowed(('M', 'custom/archive/index.json'), 'custom/', drop))
        self.assertFalse(fp.allowed(('M', 'other/requests/index.json'), 'custom/', drop))
        self.assertTrue(fp.allowed(('A', 'archive/README.md'), '', drop))
        self.assertFalse(fp.allowed(('M', 'archive/README.md'), '', drop))
        self.assertFalse(fp.allowed(('A', 'archive/README.md'), '', work))
        self.assertTrue(fp.allowed(('R', 'archive/dropped/billing-api.md'), '', drop))
        self.assertTrue(fp.allowed(('R', 'requests/to-do/billing-api.md'), '', drop))
        self.assertFalse(fp.allowed(('A', 'requests/to-do/other.md'), '', drop))
        self.assertFalse(fp.allowed(('A', 'notes/billing-api.md'), '', drop))
        self.assertFalse(fp.allowed(('A', 'requests/fix-x.md'), '', work))

    def test_folders_stamps_and_lines(self):
        """The folder of each status, a stamp that does not parse, the first line of an empty text."""
        self.assertEqual(fp.folder_of('plan', 'archived'), 'archive/plans')
        self.assertEqual(fp.folder_of('request', 'dropped'), 'archive/dropped')
        self.assertEqual(fp.folder_of('request', 'qa'), 'requests/qa')
        self.assertEqual(fp.kind_folders('request', 'dropped')[-1], 'archive/dropped')
        self.assertIsNone(fp.parse_stamp('yesterday'))
        self.assertEqual(fp.first_line('\n  \n'), '(nothing)')
        self.assertIsNone(fp.workspace_of('/'))

    def test_run_returns_the_exit(self):
        """run() returns the exit code, stdout and stderr of a command, never raising for a non-zero exit."""
        code, out, _err = fp.run([sys.executable, '-c', 'import sys; print("hi"); sys.exit(3)'])
        self.assertEqual((code, out), (3, 'hi\n'))


if __name__ == '__main__':
    unittest.main()
