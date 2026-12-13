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


if __name__ == '__main__':
    unittest.main()
