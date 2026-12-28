"""Tests of scripts/session-clones.py: the clones a session has ready to merge, on throwaway repositories."""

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

MODULE_PATH = Path(__file__).resolve().parent.parent / 'session-clones.py'
SPEC = importlib.util.spec_from_file_location('session_clones', MODULE_PATH)
clones = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(clones)

GIT_ENV = {
    'GIT_CONFIG_GLOBAL': os.devnull,
    'GIT_CONFIG_NOSYSTEM': '1',
    'GIT_AUTHOR_NAME': 't',
    'GIT_AUTHOR_EMAIL': 't@example.com',
    'GIT_COMMITTER_NAME': 't',
    'GIT_COMMITTER_EMAIL': 't@example.com',
}


class SessionClonesTests(unittest.TestCase):
    """The listing: owned by the session and a commit ahead of origin/<base>, or skipped."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.realpath(self.tmp.name)
        self.env = mock.patch.dict(os.environ, GIT_ENV)
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def git(self, path, *args):
        """Runs git in a folder and returns its stdout stripped; with no git on this machine (the product's
        container), the test that needs it is skipped: the gate's suite proves the listing with git."""
        if not shutil.which('git'):
            self.skipTest('needs git')
        done = subprocess.run(['git', '-C', path, *args], capture_output=True, text=True, check=True)
        return done.stdout.strip()

    def clone(self, work, name, session=None, base='developer', ahead=1, namespace='aiwp', ref=True):
        """Makes <root>/.work/clones/<work>/<name>: a repository whose origin/<base> is its first commit, with
        `ahead` commits after it, owned by `session` in the given namespace. Returns its HEAD sha."""
        path = os.path.join(self.root, '.work', 'clones', work, name)
        os.makedirs(path)
        self.git(path, 'init', '-q', '-b', 'feat/x')
        self.git(path, 'commit', '-q', '--allow-empty', '-m', 'base')
        if ref:
            self.git(path, 'update-ref', f'refs/remotes/origin/{base or "developer"}', 'HEAD')
        for n in range(ahead):
            self.git(path, 'commit', '-q', '--allow-empty', '-m', f'change {n}')
        if session:
            self.git(path, 'config', f'{namespace}.session', session)
        if base:
            self.git(path, 'config', f'{namespace}.base', base)
        return self.git(path, 'rev-parse', 'HEAD')

    def run_script(self, *args):
        """Runs the script as the hook does; returns (exit code, stdout, stderr)."""
        done = subprocess.run(
            [sys.executable, '-I', '-B', str(MODULE_PATH), *args], capture_output=True, text=True, check=False
        )
        return done.returncode, done.stdout, done.stderr

    def test_lists_only_the_sessions_clones_with_a_commit_ahead(self):
        one = self.clone('2026-12-13-billing-one', 'app', session='s-1')
        two = self.clone('2026-12-13-billing-two', 'billing--api', session='s-1', ahead=3)
        self.clone('2026-12-13-billing-two', 'web', session='s-2')
        self.clone('2026-12-13-billing-three', 'app', session='s-1', ahead=0)
        self.clone('2026-12-13-billing-four', 'app')
        self.clone('2026-12-13-billing-five', 'app', session='s-1', base='')
        self.clone('2026-12-13-billing-six', 'app', session='s-1', ref=False)
        code, out, err = self.run_script('--root', self.root, '--session', 's-1', '--namespace', 'aiwp')
        self.assertEqual((code, err), (0, ''))
        self.assertEqual(out, f'2026-12-13-billing-one/app\t{one}\n2026-12-13-billing-two/billing--api\t{two}\n')

    def test_the_namespace_is_an_input(self):
        """The maintenance's clones record caw.session and caw.base: listed with --namespace caw only."""
        head = self.clone('2026-12-13-billing-one', 'acme', session='s-1', namespace='caw')
        self.assertEqual(clones.ready_clones(self.root, 's-1', 'aiwp'), [])
        self.assertEqual(clones.ready_clones(self.root, 's-1', 'caw'), [('2026-12-13-billing-one/acme', head)])

    def test_ready_head_reads_branch_record(self):
        """The record of the unified command: branch.<branch>.session and .base of the one branch that records a base,
        whatever the namespace; it wins over a legacy record left beside it, and a record of another session, with no
        base, or ahead of nothing is not ready."""
        work = '2026-12-28-sample-change'
        head = self.clone(work, 'app', base=None)
        path = os.path.join(self.root, '.work', 'clones', work, 'app')
        self.git(path, 'config', 'branch.feat/x.session', 's-1')
        self.assertIsNone(clones.ready_head(path, 's-1', 'aiwp'))
        self.git(path, 'config', 'branch.feat/x.base', 'developer')
        self.git(path, 'config', 'aiwp.session', 's-2')
        self.assertEqual(clones.ready_head(path, 's-1', 'aiwp'), head)
        self.assertEqual(clones.ready_head(path, 's-1', 'caw'), head)
        self.assertIsNone(clones.ready_head(path, 's-2', 'aiwp'))
        dotted = self.clone(work, 'web', base=None)
        other = os.path.join(self.root, '.work', 'clones', work, 'web')
        self.git(other, 'branch', '-m', 'feat/x.y')
        self.git(other, 'config', 'branch.feat/x.y.session', 's-1')
        self.git(other, 'config', 'branch.feat/x.y.base', 'developer')
        self.assertEqual(
            clones.ready_clones(self.root, 's-1', 'aiwp'), [(f'{work}/app', head), (f'{work}/web', dotted)]
        )
        self.git(other, 'config', 'branch.feat/x.y.base', 'qa')
        self.assertIsNone(clones.ready_head(other, 's-1', 'aiwp'))

    def test_ready_head_legacy_record(self):
        """A clone an older core opened (<namespace>.session and .base, no branch record) stays listed (BR-3), and so
        does one where two branches record a base, by its legacy record; with neither, it is not ready."""
        work = '2026-12-28-sample-change'
        head = self.clone(work, 'app', session='s-1')
        path = os.path.join(self.root, '.work', 'clones', work, 'app')
        self.assertEqual(clones.ready_head(path, 's-1', 'aiwp'), head)
        self.assertIsNone(clones.ready_head(path, 's-1', 'caw'))
        self.git(path, 'config', 'branch.feat/x.base', 'qa')
        self.git(path, 'config', 'branch.other.base', 'qa')
        self.assertEqual(clones.ready_head(path, 's-1', 'aiwp'), head)
        self.git(path, 'config', '--unset', 'aiwp.session')
        self.assertIsNone(clones.ready_head(path, 's-1', 'aiwp'))

    def test_json_and_an_empty_root(self):
        head = self.clone('2026-12-13-billing-one', 'app', session='s-1')
        code, out, _ = self.run_script('--root', self.root, '--session', 's-1', '--namespace', 'aiwp', '--json')
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out), {'clones': [{'clone': '2026-12-13-billing-one/app', 'head': head}]})
        empty = os.path.join(self.root, 'empty')
        os.makedirs(empty)
        self.assertEqual(self.run_script('--root', empty, '--session', 's-1', '--namespace', 'aiwp'), (0, '', ''))
        code, out, _ = self.run_script('--root', empty, '--session', 's-1', '--namespace', 'aiwp', '--json')
        self.assertEqual((code, json.loads(out)), (0, {'clones': []}))

    def test_what_is_no_clone_is_skipped(self):
        """A file, a link, a folder with no .git and a clone git cannot read are skipped, silently."""
        head = self.clone('2026-12-13-billing-one', 'app', session='s-1')
        clones_dir = os.path.join(self.root, '.work', 'clones')
        os.makedirs(os.path.join(clones_dir, '2026-12-13-billing-one', 'plain'))
        Path(clones_dir, '2026-12-13-billing-one', 'gate-app.md').write_text('audit\n', encoding='utf-8')
        Path(clones_dir, 'loose.txt').write_text('x\n', encoding='utf-8')
        os.symlink(os.path.join(clones_dir, '2026-12-13-billing-one'), os.path.join(clones_dir, '2026-12-13-link'))
        os.symlink(
            os.path.join(clones_dir, '2026-12-13-billing-one', 'app'),
            os.path.join(clones_dir, '2026-12-13-billing-one', 'linked'),
        )
        os.makedirs(os.path.join(clones_dir, '2026-12-13-broken', 'app', '.git'))
        self.assertEqual(clones.ready_clones(self.root, 's-1', 'aiwp'), [('2026-12-13-billing-one/app', head)])

    def test_a_git_that_fails_or_hangs_skips_the_clone(self):
        self.clone('2026-12-13-billing-one', 'app', session='s-1')
        with mock.patch.object(clones.subprocess, 'run', side_effect=subprocess.TimeoutExpired('git', 2)):
            self.assertEqual(clones.ready_clones(self.root, 's-1', 'aiwp'), [])
        with mock.patch.object(clones.subprocess, 'run', side_effect=OSError('no git')):
            self.assertEqual(clones.ready_clones(self.root, 's-1', 'aiwp'), [])

    def test_usage_errors_exit_2(self):
        for args in (
            (),
            ('--root', self.root, '--session', 's-1'),
            ('--root', self.root, '--namespace', 'aiwp'),
            ('--session', 's-1', '--namespace', 'aiwp'),
            ('--root', self.root, '--session', '../s-1', '--namespace', 'aiwp'),
            ('--root', self.root, '--session', 's-1', '--namespace', 'a.b'),
            ('--root', os.path.join(self.root, 'missing'), '--session', 's-1', '--namespace', 'aiwp'),
            ('--root', self.root, '--session', 's-1', '--namespace', 'aiwp', '--bogus'),
        ):
            code, out, err = self.run_script(*args)
            self.assertEqual((code, out), (2, ''), args)
            self.assertTrue(err.startswith('error: '), args)

    def test_help(self):
        code, out, _ = self.run_script('--help')
        self.assertEqual(code, 0)
        self.assertIn('Usage: python3 -I -B scripts/session-clones.py --root <dir>', out)
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed), self.assertRaises(SystemExit) as raised:
            clones.main(['-h'])
        self.assertEqual(raised.exception.code, 0)
        self.assertIn('--namespace <name>', printed.getvalue())


HEAD_ONE = '1' * 40
HEAD_TWO = '2' * 64
READY = {'session': 's-1', 'base': 'developer', 'head': HEAD_ONE, 'ahead': '1'}


class FakeGit:
    """Answers the git calls of the script as git would, from {clone path: {key: value}} with the keys session, base,
    head and ahead (a missing key: git fails), the record under the namespace (default aiwp), or under
    branch.<branch> with the key branch, with no git binary: the product's container has none."""

    def __init__(self, clones_by_path):
        """Keeps the answers and the calls made."""
        self.clones = clones_by_path
        self.calls = []

    def __call__(self, command, **kwargs):
        """Returns the CompletedProcess git would give for a command of the script's git()."""
        self.calls.append((command, kwargs))
        path, args = command[2], command[5:]
        answers = self.clones.get(path, {})
        if args[:3] == ['config', '--local', '--get-regexp']:
            # The record: under branch.<branch>. with the key branch, else under the namespace (legacy).
            section = f'branch.{answers["branch"]}' if 'branch' in answers else answers.get('namespace', 'aiwp')
            lines = [f'{section}.{key} {answers[key]}' for key in ('session', 'base') if answers.get(key) is not None]
            listed = 'branch' in answers or f'|{section}\\.' in args[3]
            value = '\n'.join(lines) if lines and listed else None
        elif args[0] == 'rev-parse':
            value = answers.get('head')
        elif args[0] == 'rev-list':
            value = answers.get('ahead')
        else:
            value = None
        if value is None:
            return subprocess.CompletedProcess(command, 1, stdout='', stderr='fatal\n')
        return subprocess.CompletedProcess(command, 0, stdout=f'{value}\n', stderr='')


class ListingWithoutGitTests(unittest.TestCase):
    """Every path of the listing with git's answers faked, so they run where no git exists."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.realpath(self.tmp.name)
        self.clones_dir = os.path.join(self.root, '.work', 'clones')

    def tearDown(self):
        self.tmp.cleanup()

    def folder(self, work, name, git_folder=True):
        """Makes <root>/.work/clones/<work>/<name>, with an empty .git folder when asked; returns its path."""
        path = os.path.join(self.clones_dir, work, name)
        os.makedirs(os.path.join(path, '.git') if git_folder else path)
        return path

    def listing(self, answers, *args):
        """Runs main in-process with git faked; returns (exit code, stdout, stderr, the fake)."""
        fake = FakeGit(answers)
        out, err = io.StringIO(), io.StringIO()
        with (
            mock.patch.object(clones.subprocess, 'run', side_effect=fake),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
        ):
            code = clones.main(['--root', self.root, '--session', 's-1', '--namespace', 'aiwp', *args])
        return code, out.getvalue(), err.getvalue(), fake

    def test_each_reason_a_clone_is_or_is_not_ready(self):
        ready = dict(READY, ahead='2')
        answers = {
            self.folder('2026-12-13-billing-one', 'app'): ready,
            self.folder('2026-12-13-billing-one', 'billing--api'): dict(ready, head=HEAD_TWO, ahead='1'),
            self.folder('2026-12-13-billing-two', 'app'): dict(ready, session='s-2'),
            self.folder('2026-12-13-billing-two', 'web'): dict(ready, session=None),
            self.folder('2026-12-13-billing-three', 'app'): dict(ready, base=None),
            self.folder('2026-12-13-billing-three', 'web'): dict(ready, head=None),
            self.folder('2026-12-13-billing-four', 'app'): dict(ready, head='not-a-sha'),
            self.folder('2026-12-13-billing-four', 'web'): dict(ready, ahead='0'),
            self.folder('2026-12-13-billing-five', 'app'): dict(ready, ahead=None),
            self.folder('2026-12-13-billing-five', 'web'): dict(ready, ahead='many'),
            self.folder('2026-12-13-billing-six', 'app'): dict(ready, namespace='caw'),
        }
        code, out, err, fake = self.listing(answers)
        self.assertEqual((code, err), (0, ''))
        self.assertEqual(
            out,
            f'2026-12-13-billing-one/app\t{HEAD_ONE}\n2026-12-13-billing-one/billing--api\t{HEAD_TWO}\n',
        )
        command, kwargs = fake.calls[0]
        self.assertEqual(command[:5], ['git', '-C', command[2], '-c', 'core.fsmonitor=false'])
        self.assertEqual((kwargs['timeout'], kwargs['env']['GIT_OPTIONAL_LOCKS']), (2, '0'))
        ranges = [call[0][7] for call in fake.calls if call[0][5] == 'rev-list']
        self.assertIn(f'refs/remotes/origin/developer..{HEAD_ONE}', ranges)

    def test_the_namespace_is_an_input(self):
        answers = {self.folder('2026-12-13-billing-one', 'acme'): dict(READY, namespace='caw')}
        with mock.patch.object(clones.subprocess, 'run', side_effect=FakeGit(answers)):
            self.assertEqual(clones.ready_clones(self.root, 's-1', 'aiwp'), [])
            found = clones.ready_clones(self.root, 's-1', 'caw')
        self.assertEqual(found, [('2026-12-13-billing-one/acme', HEAD_ONE)])

    def test_json_and_a_root_with_no_clones(self):
        answers = {self.folder('2026-12-13-billing-one', 'app'): READY}
        code, out, _, _ = self.listing(answers, '--json')
        expected = {'clones': [{'clone': '2026-12-13-billing-one/app', 'head': HEAD_ONE}]}
        self.assertEqual((code, json.loads(out)), (0, expected))
        shutil.rmtree(os.path.join(self.root, '.work'))
        self.assertEqual(self.listing({})[:3], (0, '', ''))
        code, out, _, _ = self.listing({}, '--json')
        self.assertEqual((code, json.loads(out)), (0, {'clones': []}))

    def test_what_is_no_clone_is_skipped_with_no_git_call(self):
        """A file, a link (to a work or to a clone), a folder with no .git and a work that cannot be listed are never
        asked to git."""
        clone = self.folder('2026-12-13-billing-one', 'app')
        self.folder('2026-12-13-billing-one', 'plain', git_folder=False)
        Path(self.clones_dir, '2026-12-13-billing-one', '.gate-app').write_text('sha\n', encoding='utf-8')
        Path(self.clones_dir, 'loose.txt').write_text('x\n', encoding='utf-8')
        work = os.path.join(self.clones_dir, '2026-12-13-billing-one')
        os.symlink(work, os.path.join(self.clones_dir, '2026-12-13-link'))
        os.symlink(clone, os.path.join(self.clones_dir, '2026-12-13-billing-one', 'linked'))
        self.folder('2026-12-13-unreadable', 'app')
        real_listdir = os.listdir

        def listdir(path):
            """os.listdir, failing for the unreadable work."""
            if path.endswith('2026-12-13-unreadable'):
                raise PermissionError(path)
            return real_listdir(path)

        answers = {clone: READY}
        with mock.patch.object(clones.os, 'listdir', side_effect=listdir):
            code, out, _, fake = self.listing(answers)
        self.assertEqual((code, out), (0, f'2026-12-13-billing-one/app\t{HEAD_ONE}\n'))
        self.assertEqual({call[0][2] for call in fake.calls}, {clone})

    def test_a_git_that_fails_hangs_or_is_missing_gives_none(self):
        clone = self.folder('2026-12-13-billing-one', 'app')
        for error in (subprocess.TimeoutExpired('git', 2), FileNotFoundError('git'), OSError('no git')):
            with mock.patch.object(clones.subprocess, 'run', side_effect=error):
                self.assertIsNone(clones.git(clone, 'rev-parse', 'HEAD'))
                self.assertEqual(clones.ready_clones(self.root, 's-1', 'aiwp'), [])
        failed = subprocess.CompletedProcess([], 128, stdout='x')
        with mock.patch.object(clones.subprocess, 'run', return_value=failed):
            self.assertIsNone(clones.git(clone, 'rev-parse', 'HEAD'))
        passed = subprocess.CompletedProcess([], 0, stdout=' ok \n')
        with (
            mock.patch.dict(os.environ, {'GIT_DIR': '/elsewhere', 'GIT_WORK_TREE': '/elsewhere'}),
            mock.patch.object(clones.subprocess, 'run', return_value=passed) as run,
        ):
            self.assertEqual(clones.git(clone, 'status'), 'ok')
        self.assertNotIn('GIT_DIR', run.call_args.kwargs['env'])
        self.assertNotIn('GIT_WORK_TREE', run.call_args.kwargs['env'])

    def test_usage_errors_exit_2_in_process(self):
        for args in (
            [],
            ['--root', self.root, '--session', 's-1'],
            ['--root', self.root, '--session', '../s-1', '--namespace', 'aiwp'],
            ['--root', self.root, '--session', 's-1', '--namespace', 'a.b'],
            ['--root', os.path.join(self.root, 'missing'), '--session', 's-1', '--namespace', 'aiwp'],
            ['--root', self.root, '--session', 's-1', '--namespace', 'aiwp', '--bogus'],
        ):
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                self.assertEqual(clones.main(args), 2, args)
            self.assertEqual(out.getvalue(), '', args)
            self.assertTrue(err.getvalue().startswith('error: '), args)

    def test_help_in_process(self):
        for flag in ('--help', '-h'):
            out = io.StringIO()
            with contextlib.redirect_stdout(out), self.assertRaises(SystemExit) as raised:
                clones.main([flag])
            self.assertEqual(raised.exception.code, 0)
            self.assertIn('Usage: python3 -I -B scripts/session-clones.py --root <dir>', out.getvalue())
        printed = io.StringIO()
        clones.Parser().print_help(printed)
        self.assertIn('--namespace <name>', printed.getvalue())
        with mock.patch.object(clones.sys, 'argv', ['session-clones.py']), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(clones.main(), 2)


if __name__ == '__main__':
    unittest.main()
