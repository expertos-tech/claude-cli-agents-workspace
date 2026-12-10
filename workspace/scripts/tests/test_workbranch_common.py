"""Unit tests of scripts/workbranch/common.py and record.py, in-process so the coverage gate measures them.

git and the git flow are stood in for (subprocess.run patched, or workbranch_fake.FakeGit), so they run where git is
not installed; one round trip of the record runs on a throwaway repository when git is on the machine. The suite of
tests/workbranch/ stays out of this discover: that folder has no __init__.py. Names are invented (billing-api).
"""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import workbranch_fake as fake
from workbranch import common, record

TESTS = Path(__file__).resolve().parent


class TestDiscover(unittest.TestCase):
    """The suites of tests/workbranch/ (real git, a copy of the package) never run in this discover."""

    def test_the_folder_of_the_suite_is_no_package(self):
        """No __init__.py, so discover -s tests does not recurse into it and finds none of its tests."""
        self.assertFalse((TESTS / 'workbranch' / '__init__.py').exists())
        found = unittest.TestLoader().discover(str(TESTS), pattern='test_life.py', top_level_dir=str(TESTS))
        self.assertEqual(found.countTestCases(), 0)


class TestGit(unittest.TestCase):
    """common.git, out, rev and is_ancestor over a stand-in subprocess.run."""

    def run_with(self, result):
        """Patches subprocess.run of common to return result (or raise it); returns the mock."""
        patcher = mock.patch.object(common.subprocess, 'run')
        run = patcher.start()
        self.addCleanup(patcher.stop)
        if isinstance(result, BaseException):
            run.side_effect = result
        else:
            run.return_value = result
        return run

    def test_git_runs_with_the_path_and_no_prompt(self):
        """The argv is git -C <path> <args>; the environment never waits on a terminal; extra env is added."""
        run = self.run_with(fake.completed(0, 'ok\n'))
        done = common.git('/tmp/billing-api', 'status', env={'GIT_INDEX_FILE': 'x'}, stdin='in')
        self.assertEqual(done.stdout, 'ok\n')
        argv = run.call_args.args[0]
        self.assertEqual(argv[:3], ['git', '-C', '/tmp/billing-api'])
        env = run.call_args.kwargs['env']
        self.assertEqual(env['GIT_TERMINAL_PROMPT'], '0')
        self.assertEqual(env['GIT_INDEX_FILE'], 'x')
        self.assertEqual(run.call_args.kwargs['input'], 'in')

    def test_a_failure_is_refused_with_gits_message(self):
        """check: stderr first, then stdout, then the exit code."""
        self.run_with(fake.completed(1, '', 'fatal: bad\n'))
        with self.assertRaisesRegex(common.Refused, 'git log: fatal: bad'):
            common.git('/x', 'log')
        self.run_with(fake.completed(1, 'said on stdout', ''))
        with self.assertRaisesRegex(common.Refused, 'said on stdout'):
            common.git('/x', 'log')
        self.run_with(fake.completed(5, '', ''))
        with self.assertRaisesRegex(common.Refused, 'exit 5'):
            common.git('/x', 'log')

    def test_no_check_returns_the_failure(self):
        """check=False: the CompletedProcess of a failure is returned."""
        self.run_with(fake.completed(1, '', 'no'))
        self.assertEqual(common.git('/x', 'log', check=False).returncode, 1)

    def test_a_hung_call_is_refused(self):
        """A timeout is a refusal naming the seconds."""
        self.run_with(subprocess.TimeoutExpired('git', 3))
        with self.assertRaisesRegex(common.Refused, 'did not end in 3s'):
            common.git('/x', 'fetch', timeout=3)

    def test_out_rev_and_is_ancestor(self):
        """out strips; rev is None for a failure or an empty answer; is_ancestor is the exit code."""
        self.run_with(fake.completed(0, f'  {fake.SHA_A}\n'))
        self.assertEqual(common.out('/x', 'rev-parse', 'HEAD'), fake.SHA_A)
        self.assertEqual(common.rev('/x', 'HEAD'), fake.SHA_A)
        self.assertTrue(common.is_ancestor('/x', fake.SHA_A, fake.SHA_B))
        self.run_with(fake.completed(0, ''))
        self.assertIsNone(common.rev('/x', 'HEAD'))
        self.run_with(fake.completed(128, '', 'bad'))
        self.assertIsNone(common.rev('/x', 'HEAD'))
        self.assertFalse(common.is_ancestor('/x', fake.SHA_A, fake.SHA_B))


class TestPlaces(unittest.TestCase):
    """common.physical and common.inside on real folders."""

    def setUp(self):
        """A temporary folder with a child and a link to it."""
        self.base = os.path.realpath(tempfile.mkdtemp(prefix='workbranch-common-'))
        self.addCleanup(shutil.rmtree, self.base, True)
        os.makedirs(os.path.join(self.base, 'billing-api', 'src'))
        os.symlink(os.path.join(self.base, 'billing-api'), os.path.join(self.base, 'link'))

    def test_physical(self):
        """A link resolves; a file or a missing path is None."""
        self.assertEqual(common.physical(os.path.join(self.base, 'link')), os.path.join(self.base, 'billing-api'))
        self.assertIsNone(common.physical(os.path.join(self.base, 'missing')))

    def test_inside_never_by_prefix_only(self):
        """The folder itself and a child are inside; a sibling sharing the prefix is not."""
        top = os.path.join(self.base, 'billing-api')
        self.assertTrue(common.inside(top, top))
        self.assertTrue(common.inside(os.path.join(top, 'src'), top))
        self.assertTrue(common.inside(os.path.join(self.base, 'link', 'src'), top))
        self.assertFalse(common.inside(top + '-v2', top))


class TestFlow(unittest.TestCase):
    """common.flow: the git flow's exit, stdout and reason."""

    def patch_run(self, result):
        """Patches subprocess.run of common to return or raise result."""
        patcher = mock.patch.object(common.subprocess, 'run')
        run = patcher.start()
        self.addCleanup(patcher.stop)
        if isinstance(result, BaseException):
            run.side_effect = result
        else:
            run.return_value = result
        return run

    def test_the_prefixes_of_the_reason_go(self):
        """refused: and error: are taken off the reason."""
        self.patch_run(fake.completed(1, '', 'refused: a force push\n'))
        self.assertEqual(common.flow('/f.py', 'check-push'), (1, '', 'a force push'))
        self.patch_run(fake.completed(2, '', 'error: usage'))
        self.assertEqual(common.flow('/f.py', 'type'), (2, '', 'usage'))

    def test_an_answer_and_an_empty_reason(self):
        """stdout stripped; no stderr gives the exit code as the reason."""
        run = self.patch_run(fake.completed(0, 'work\n', ''))
        self.assertEqual(common.flow('/f.py', 'type', 'feat/x'), (0, 'work', 'git-flow.py exit 0'))
        self.assertEqual(run.call_args.args[0][1:5], ['-I', '-B', '/f.py', 'type'])

    def test_a_flow_that_cannot_run(self):
        """An OSError or a timeout is exit 1 with the reason."""
        self.patch_run(OSError('no python'))
        code, out, why = common.flow('/f.py', 'type')
        self.assertEqual((code, out), (common.EXIT_REFUSED, ''))
        self.assertIn('could not run', why)
        self.patch_run(subprocess.TimeoutExpired('python3', 1))
        self.assertEqual(common.flow('/f.py', 'type')[0], 1)


class TestRecord(unittest.TestCase):
    """record.branch_of, read and write over FakeGit."""

    def setUp(self):
        """A fake git."""
        self.git = fake.FakeGit().install(self)

    def test_the_branch_that_records_a_base(self):
        """Among several local branches, the one with a base is the work branch."""
        self.git.record('/w', 'feat/total', others=['side'], base='developer')
        self.assertEqual(record.branch_of('/w'), 'feat/total')

    def test_one_local_branch_with_no_record(self):
        """No base recorded and one local branch: that branch."""
        self.git.record('/w', 'feat/total')
        self.assertEqual(record.branch_of('/w'), 'feat/total')

    def test_no_work_branch_path(self):
        """No repository, two recorded branches, or several branches with none recorded."""
        self.git.on('for-each-ref', code=128, path='/none')
        with self.assertRaisesRegex(record.NotAWorkBranch, 'not a repository'):
            record.branch_of('/none')
        self.git.record('/two', 'feat/a', others=['feat/b'], base='developer')
        self.git.config['/two']['branch.feat/b.base'] = 'developer'
        with self.assertRaisesRegex(record.NotAWorkBranch, 'two local branches'):
            record.branch_of('/two')
        self.git.record('/many', 'feat/a', others=['feat/b'])
        with self.assertRaisesRegex(record.NotAWorkBranch, 'found: feat/a, feat/b'):
            record.branch_of('/many')
        self.git.branches['/empty'] = []
        with self.assertRaisesRegex(record.NotAWorkBranch, 'found: none'):
            record.branch_of('/empty')
        self.assertTrue(issubclass(record.NotAWorkBranch, common.Refused))

    def test_read_decodes_the_json_keys(self):
        """leave and scanner are JSON; an unreadable one is None; a missing key is None."""
        self.git.record('/w', 'feat/total', base='developer', leave='["env-files"]', scanner='not json')
        rec = record.read('/w')
        self.assertEqual(rec['branch'], 'feat/total')
        self.assertEqual(rec['base'], 'developer')
        self.assertEqual(rec['leave'], ['env-files'])
        self.assertIsNone(rec['scanner'])
        self.assertIsNone(rec['session'])

    def test_write_sets_removes_and_refuses_an_unknown_key(self):
        """A value is written (JSON for the JSON keys), None removes the key, another key is a usage error."""
        self.git.record('/w', 'feat/total', base='developer', pushed=fake.SHA_A)
        record.write('/w', scanner=['scan', '--x'], pushed=None, session='s-1')
        store = self.git.config['/w']
        self.assertEqual(store['branch.feat/total.scanner'], '["scan", "--x"]')
        self.assertNotIn('branch.feat/total.pushed', store)
        self.assertEqual(store['branch.feat/total.session'], 's-1')
        with self.assertRaises(common.Usage):
            record.write('/w', owner='me')


@unittest.skipUnless(shutil.which('git'), 'git is not installed')
class TestRecordOnGit(unittest.TestCase):
    """The record on a throwaway repository: what write puts, read gets back."""

    def test_round_trip(self):
        """write then read, in the path's own configuration."""
        base = tempfile.mkdtemp(prefix='workbranch-record-')
        self.addCleanup(shutil.rmtree, base, True)
        env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1')
        subprocess.run(['git', 'init', '-q', '-b', 'feat/total', base], check=True, env=env)
        subprocess.run(['git', '-C', base, '-c', 'user.name=T', '-c', 'user.email=t@example.com', 'commit', '-q',
                        '--allow-empty', '-m', 'one'], check=True, env=env)  # fmt: skip
        record.write(base, base='developer', leave=['secrets'])
        rec = record.read(base)
        self.assertEqual((rec['branch'], rec['base'], rec['leave']), ('feat/total', 'developer', ['secrets']))


if __name__ == '__main__':
    unittest.main()
