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


if __name__ == '__main__':
    unittest.main()
