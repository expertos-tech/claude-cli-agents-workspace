"""Unit tests of scripts/workbranch/leave.py, push.py, hooks.py and link.py, in-process so the coverage gate measures
them.

git and the git flow are stood in for (workbranch_fake.FakeGit and FakeFlow, subprocess.run patched for the secret
scan), so they run where git is not installed. The refusals are the point: a force push, another branch in a session,
a permanent branch, a local env file, a scanner that did not run. Names are invented (billing-api).
"""

import os
import shutil
import stat
import subprocess
import tempfile
import unittest
from unittest import mock

import workbranch_fake as fake
from workbranch import common, hooks, leave, link, push

PATH = '/work/2026-12-10-total/billing-api'
BRANCH = 'feat/total'


class Base(unittest.TestCase):
    """A fake git with a recorded work branch at PATH, and a fake git flow that types feat/ as a work branch."""

    def setUp(self):
        """The fakes, installed for the test."""
        self.git = fake.FakeGit().install(self)
        self.flow = fake.FakeFlow().install(self)
        self.flow.on('type', out='feat')
        self.git.record(PATH, BRANCH, base='developer')

    def scanner(self, result):
        """Patches the subprocess.run of leave (the secret scan) with result, returned or raised."""
        patcher = mock.patch.object(leave.subprocess, 'run')
        run = patcher.start()
        self.addCleanup(patcher.stop)
        if isinstance(result, BaseException):
            run.side_effect = result
        else:
            run.return_value = result
        return run


class TestLeave(Base):
    """What may not leave: the env files and the secret scan, on the commits the remote lacks."""

    def remote(self, *shas, code=0):
        """The remote holds these shas (ls-remote), each known locally."""
        lines = ''.join(f'{sha}\trefs/heads/x{i}\n' for i, sha in enumerate(shas))
        self.git.on('ls-remote', out=lines, code=code)
        self.git.on('rev-parse', out=fake.SHA_C)

    def test_nothing_to_judge(self):
        """No check, or a deletion (zero sha): nothing to say."""
        self.assertEqual(leave.check(PATH, 'origin', fake.SHA_A, []), [])
        self.assertEqual(leave.check(PATH, 'origin', fake.ZERO), [])

    def test_an_unknown_check_is_a_usage_error(self):
        """Only env-files and secrets."""
        with self.assertRaisesRegex(common.Usage, 'not a check'):
            leave.check(PATH, 'origin', fake.SHA_A, ['lint'])

    def test_an_unreadable_remote_lets_nothing_leave(self):
        """ls-remote failing is a problem."""
        self.remote(code=128)
        self.assertEqual(leave.check(PATH, 'origin', fake.SHA_A), ['the remote cannot be read to know what is '
                                                                    'already there'])  # fmt: skip

    def test_remote_known_keeps_the_local_commits_once(self):
        """A sha the path lacks, an empty line and a repeat are left out."""
        self.git.on('ls-remote', out=f'{fake.SHA_A}\trefs/heads/a\n{fake.SHA_A}\trefs/heads/b\n\n{fake.SHA_B}\tx\n')
        self.git.on('rev-parse', out=fake.SHA_A)
        self.git.on('rev-parse', '-q', '--verify', f'{fake.SHA_B}^{{commit}}', code=1)
        self.assertEqual(leave.remote_known(PATH, 'origin'), [fake.SHA_A])

    def test_commits_that_cannot_be_read(self):
        """rev-list failing is a problem."""
        self.remote(fake.SHA_C)
        self.git.on('rev-list', code=128)
        self.assertEqual(leave.check(PATH, 'origin', fake.SHA_A), [f'the commits of {fake.SHA_A[:12]} cannot be read'])

    def test_nothing_new_leaves_freely(self):
        """No commit the remote lacks: no scan at all."""
        self.remote()
        self.git.on('rev-list', out='0\n')
        run = self.scanner(fake.completed(1))
        self.assertEqual(leave.check(PATH, 'origin', fake.SHA_A, scanner=['scan']), [])
        run.assert_not_called()

    def test_an_env_file_is_refused(self):
        """A .env or local.settings.json at any depth; a look-alike is not."""
        self.remote(fake.SHA_C)
        self.git.on('rev-list', out='2\n')
        self.git.on('-c', out='src/app.py\n.env\napi/local.settings.json\n.env.example\n')
        problems = leave.check(PATH, 'origin', fake.SHA_A, ['env-files'])
        self.assertEqual(len(problems), 1)
        self.assertIn('.env, api/local.settings.json', problems[0])
        args = self.git.called('-c')[0]
        self.assertIn('--not', args)
        self.assertIn(fake.SHA_C, args)

    def test_the_secret_scan_outcomes(self):
        """0 clean, 1 a secret, anything else or no scanner or an error: the scan did not run."""
        self.remote()
        self.git.on('rev-list', out='1\n')
        self.git.on('-c', out='src/app.py\n')
        run = self.scanner(fake.completed(0))
        self.assertEqual(leave.check(PATH, 'origin', fake.SHA_A, scanner=['scan']), [])
        self.assertEqual(run.call_args.args[0], ['scan', PATH, fake.SHA_A])
        self.scanner(fake.completed(1, 'Finding: key', ''))
        self.assertIn('a secret in the commits', leave.check(PATH, 'origin', fake.SHA_A, scanner=['scan'])[0])
        self.assertEqual(len(leave.check(PATH, 'origin', fake.SHA_A, ['secrets'], ['scan'])), 1)
        self.assertEqual(self.git.called('-c')[-1][0], '-c')
        self.scanner(fake.completed(3, '', ''))
        self.assertEqual(leave.check(PATH, 'origin', fake.SHA_A, scanner=['scan']),
                         ['the secret scan did not run (exit 3)'])  # fmt: skip
        self.scanner(OSError('missing'))
        self.assertIn('did not run (missing)', leave.check(PATH, 'origin', fake.SHA_A, scanner=['scan'])[0])
        self.assertEqual(leave.check(PATH, 'origin', fake.SHA_A, scanner=None),
                         ['the secret scan did not run: no scanner command was given'])  # fmt: skip


class TestPush(Base):
    """push.push: only the recorded work branch, never forced, what leaves judged first."""

    def setUp(self):
        """HEAD on the branch at SHA_B; leave.check passes unless a test says otherwise."""
        super().setUp()
        self.git.on('symbolic-ref', out=f'{BRANCH}\n')
        self.git.on('rev-parse', out=fake.SHA_B)
        patcher = mock.patch.object(leave, 'check', return_value=[])
        self.check = patcher.start()
        self.addCleanup(patcher.stop)

    def test_a_new_branch_is_pushed_and_recorded(self):
        """The remote has none: a plain push of HEAD to the same name, pushed= recorded."""
        self.git.on('ls-remote', out='')
        self.assertEqual(push.push(PATH, 'origin', '/f.py'), fake.SHA_B)
        self.assertEqual(self.git.called('push')[0], ('push', '-q', 'origin', f'HEAD:refs/heads/{BRANCH}'))
        self.assertEqual(self.git.config[PATH][f'branch.{BRANCH}.pushed'], fake.SHA_B)
        self.assertEqual(self.check.call_args.args[3], list(leave.CHECKS))

    def test_a_permanent_or_untyped_branch_never_leaves(self):
        """The git flow types it permanent, or gives it no type."""
        self.flow.on('type', out='permanent')
        with self.assertRaisesRegex(common.Refused, 'not a work branch of the flow'):
            push.push(PATH, 'origin', '/f.py')
        self.flow.on('type', code=1)
        with self.assertRaisesRegex(common.Refused, 'not a work branch of the flow'):
            push.push(PATH, 'origin', '/f.py')
        self.assertEqual(self.git.called('push'), [])

    def test_head_elsewhere_or_no_commit(self):
        """HEAD on another branch, or the branch with no commit."""
        self.git.on('symbolic-ref', out='other\n')
        with self.assertRaisesRegex(common.Refused, 'HEAD is not on feat/total'):
            push.push(PATH, 'origin', '/f.py')
        self.git.on('symbolic-ref', out=f'{BRANCH}\n')
        self.git.on('rev-parse', code=128)
        with self.assertRaisesRegex(common.Refused, 'has no commit'):
            push.push(PATH, 'origin', '/f.py')

    def test_an_unreadable_remote(self):
        """ls-remote failing: nothing pushed."""
        self.git.on('ls-remote', code=128)
        with self.assertRaisesRegex(common.Refused, 'cannot be read'):
            push.push(PATH, 'origin', '/f.py')

    def test_the_remote_ahead_is_fetched_first(self):
        """The remote holds a commit this path lacks."""
        self.git.on('ls-remote', out=f'{fake.SHA_A}\trefs/heads/{BRANCH}\n')
        self.git.on('rev-parse', '-q', '--verify', f'{fake.SHA_A}^{{commit}}', code=1)
        with self.assertRaisesRegex(common.Refused, 'lacks .*fetch'):
            push.push(PATH, 'origin', '/f.py')

    def test_a_force_push_is_refused_with_the_commands_of_a_person(self):
        """The remote's commit is known but not under HEAD: a rewrite, refused, never pushed."""
        self.git.on('ls-remote', out=f'other\trefs/heads/feat/other\n{fake.SHA_A}\trefs/heads/{BRANCH}\n')
        self.git.on('merge-base', code=1)
        with self.assertRaises(common.Refused) as caught:
            push.push(PATH, 'origin', '/f.py')
        text = str(caught.exception)
        self.assertIn('that is a force push', text)
        self.assertIn(f'--force-with-lease=refs/heads/{BRANCH}:{fake.SHA_A}', text)
        self.assertIn('outside Claude Code', text)
        self.assertEqual(self.git.called('push'), [])

    def test_a_fast_forward_is_pushed(self):
        """The remote's commit is under HEAD: pushed."""
        self.git.on('ls-remote', out=f'{fake.SHA_A}\trefs/heads/{BRANCH}\n')
        self.assertEqual(push.push(PATH, 'origin', '/f.py'), fake.SHA_B)

    def test_what_leaves_is_refused(self):
        """leave.check's problems stop the push; the record's checks and scanner are given."""
        self.git.config[PATH][f'branch.{BRANCH}.leave'] = '["secrets"]'
        self.git.on('ls-remote', out='')
        self.check.return_value = ['these commits carry a local env file: .env']
        with self.assertRaisesRegex(common.Refused, 'env file.*\nNOT pushed'):
            push.push(PATH, 'origin', '/f.py')
        self.assertEqual(self.check.call_args.args[3], ['secrets'])

    def test_git_refuses_the_push(self):
        """The push itself fails: its message and what to do."""
        self.git.on('ls-remote', out='')
        self.git.on('push', code=1, err='remote: hook declined')
        with self.assertRaisesRegex(common.Refused, 'hook declined\nNOT pushed'):
            push.push(PATH, 'origin', '/f.py')
        self.assertNotIn(f'branch.{BRANCH}.pushed', self.git.config[PATH])

    def test_remote_sha_reads_only_the_branch(self):
        """Another ref of the answer is not the branch."""
        self.git.on('ls-remote', out=f'{fake.SHA_A}\trefs/heads/feat/totals\n')
        self.assertIsNone(push.remote_sha(PATH, 'origin', BRANCH))


class TestHooks(Base):
    """The hooks: install, pre-commit, post-* and pre-push."""

    def test_install_writes_the_hooks_and_the_hooks_path(self):
        """Each hook execs the command; core.hooksPath set once in the path's own config file."""
        gitdir = tempfile.mkdtemp(prefix='workbranch-hooks-')
        self.addCleanup(shutil.rmtree, gitdir, True)
        self.git.on('rev-parse', '--absolute-git-dir', out=gitdir + '\n')
        folder = hooks.install(PATH, ['python3', '/s/work branch.py', 'hook'])
        self.assertEqual(folder, os.path.join(gitdir, 'hooks'))
        for name in hooks.HOOKS:
            target = os.path.join(folder, name)
            with open(target, encoding='utf-8') as handle:
                text = handle.read()
            self.assertIn(f"exec python3 '/s/work branch.py' hook {name} ", text)
            self.assertTrue(os.stat(target).st_mode & stat.S_IXUSR)
        replace = self.git.called('config', '--file')
        self.assertEqual(replace[-1][-2:], ('core.hooksPath', folder))
        self.git.on('config', '--file', out=folder + '\n')
        count = len(self.git.called('config', '--file'))
        hooks.install(PATH, ['hook'])
        self.assertEqual(len(self.git.called('config', '--file')), count + 1)

    def test_install_refuses_an_empty_command(self):
        """No command, or an empty word."""
        with self.assertRaises(common.Usage):
            hooks.install(PATH, [])
        with self.assertRaises(common.Usage):
            hooks.install(PATH, ['python3', ''])

    def test_rebasing(self):
        """The head-name of a rebase in progress (relative or absolute git path), or None."""
        top = tempfile.mkdtemp(prefix='workbranch-rebase-')
        self.addCleanup(shutil.rmtree, top, True)
        fake.write(os.path.join(top, '.git', 'rebase-merge', 'head-name'), f'refs/heads/{BRANCH}\n')
        self.git.on('rev-parse', '--git-path', 'rebase-merge/head-name', out='.git/rebase-merge/head-name\n')
        self.git.on('rev-parse', '--git-path', 'rebase-apply/head-name', out='/nowhere/head-name\n')
        self.assertEqual(hooks.rebasing(top), f'refs/heads/{BRANCH}')
        self.git.on('rev-parse', '--git-path', 'rebase-merge/head-name', out='/nowhere/x\n')
        self.assertIsNone(hooks.rebasing(top))

    def test_pre_commit_without_locks_allows(self):
        """No locks: no question asked."""
        hooks.pre_commit(PATH, '/f.py', False)
        self.assertEqual(self.git.calls, [])

    def test_pre_commit_with_locks(self):
        """Only the own branch, with a base, and the git flow's check-commit."""
        self.git.on('symbolic-ref', out=f'refs/heads/{BRANCH}\n')
        hooks.pre_commit(PATH, '/f.py', True)
        self.assertEqual(self.flow.calls[-1], ('check-commit', '--repo', PATH, BRANCH, 'developer'))
        self.flow.on('check-commit', code=1, why='developer is locked')
        with self.assertRaisesRegex(common.Refused, 'developer is locked'):
            hooks.pre_commit(PATH, '/f.py', True)

    def test_pre_commit_refuses_another_branch_in_a_session(self):
        """Another branch, or a detached HEAD with no rebase."""
        self.git.on('symbolic-ref', out='refs/heads/developer\n')
        with self.assertRaisesRegex(common.Refused, 'never on developer'):
            hooks.pre_commit(PATH, '/f.py', True)
        self.git.on('symbolic-ref', code=1)
        with mock.patch.object(hooks, 'rebasing', return_value=None):
            with self.assertRaisesRegex(common.Refused, 'never on a detached HEAD'):
                hooks.pre_commit(PATH, '/f.py', True)
        with mock.patch.object(hooks, 'rebasing', return_value=f'refs/heads/{BRANCH}'):
            hooks.pre_commit(PATH, '/f.py', True)
        with mock.patch.object(hooks, 'rebasing', return_value='odd'):
            with self.assertRaisesRegex(common.Refused, 'never on odd'):
                hooks.pre_commit(PATH, '/f.py', True)

    def test_pre_commit_with_no_base(self):
        """A branch with no recorded base is no work branch made by open."""
        self.git.record('/plain', 'feat/x')
        with self.assertRaisesRegex(common.Refused, 'records no base'):
            hooks.pre_commit('/plain', '/f.py', True)

    def test_post_pushes_or_skips(self):
        """An amend's post-rewrite and a detached HEAD skip; a commit inside a rebase skips; else it pushes."""
        self.assertIsNone(hooks.post(PATH, 'origin', '/f.py', 'amend'))
        self.git.on('symbolic-ref', code=1)
        self.assertIsNone(hooks.post(PATH, 'origin', '/f.py'))
        self.git.on('symbolic-ref', out=f'refs/heads/{BRANCH}\n')
        with mock.patch.object(hooks, 'rebasing', return_value='refs/heads/x'):
            self.assertIsNone(hooks.post(PATH, 'origin', '/f.py'))
            with mock.patch.object(push, 'push', return_value=fake.SHA_B):
                self.assertEqual(hooks.post(PATH, 'origin', '/f.py', 'rebase'), f'pushed {BRANCH} {fake.SHA_B[:12]}')
        with mock.patch.object(hooks, 'rebasing', return_value=None):
            with mock.patch.object(push, 'push', side_effect=common.Refused('NOT pushed')):
                self.assertEqual(hooks.post(PATH, 'origin', '/f.py'), 'NOT pushed')

    def test_pre_push_refuses_a_malformed_line(self):
        """A ref line of git is four words."""
        with self.assertRaisesRegex(common.Refused, 'is not'):
            hooks.pre_push(PATH, 'origin', ['refs/heads/x abc'], '/f.py', True)

    def test_pre_push_asks_the_flow_then_judges_what_leaves(self):
        """Each ref to check-push (--locks in a session), then leave.check with the record's checks."""
        line = f'refs/heads/{BRANCH} {fake.SHA_B} refs/heads/{BRANCH} {fake.ZERO}'
        with mock.patch.object(leave, 'check', return_value=[]) as check:
            hooks.pre_push(PATH, 'origin', [line, ''], '/f.py', True)
        self.assertEqual(self.flow.calls[-1][:4], ('check-push', '--repo', PATH, '--locks'))
        self.assertEqual(check.call_args.args[:4], (PATH, 'origin', fake.SHA_B, list(leave.CHECKS)))
        with mock.patch.object(leave, 'check', return_value=['a secret', 'an env file']):
            with self.assertRaisesRegex(common.Refused, 'a secret\nan env file'):
                hooks.pre_push(PATH, 'origin', [line], '/f.py', False)

    def test_pre_push_refuses_a_force_or_another_branch(self):
        """The flow's refusal stops the push before what leaves is judged."""
        self.flow.on('check-push', code=1, why='a force push is never allowed')
        line = f'refs/heads/{BRANCH} {fake.SHA_B} refs/heads/developer {fake.SHA_A}'
        with mock.patch.object(leave, 'check') as check:
            with self.assertRaisesRegex(common.Refused, 'a force push'):
                hooks.pre_push(PATH, 'origin', [line], '/f.py', True)
        check.assert_not_called()

    def test_pre_push_of_no_work_branch(self):
        """With locks, refused; without, every check of what leaves still runs."""
        self.git.on('for-each-ref', code=128, path='/plain')
        line = f'refs/heads/x {fake.SHA_B} refs/heads/x {fake.ZERO}'
        with self.assertRaises(common.Refused):
            hooks.pre_push('/plain', 'origin', [line], '/f.py', True)
        with mock.patch.object(leave, 'check', return_value=[]) as check:
            hooks.pre_push('/plain', 'origin', [line], '/f.py', False)
        self.assertEqual(self.flow.calls[-1][3], '-')
        self.assertEqual(check.call_args.args[3:], (list(leave.CHECKS), None))


class TestLink(unittest.TestCase):
    """link: the request a work folder records."""

    def setUp(self):
        """A folder of works with two works."""
        self.works = os.path.realpath(tempfile.mkdtemp(prefix='workbranch-link-'))
        self.addCleanup(shutil.rmtree, self.works, True)
        self.one = os.path.join(self.works, '2026-12-10-one')
        self.two = os.path.join(self.works, '2026-12-10-two')
        os.makedirs(self.one)
        os.makedirs(self.two)
        fake.write(os.path.join(self.works, 'a-file'), 'x')

    def test_record_and_recorded(self):
        """The first line; an empty file or none is no record; with a prefix, only <prefix>/<a file name>."""
        self.assertIsNone(link.recorded(self.one))
        fake.write(os.path.join(self.one, '.request'), '\n')
        self.assertIsNone(link.recorded(self.one))
        path = link.record(self.one, 'custom/requests/doing/total.md')
        self.assertEqual(path, os.path.join(self.one, '.request'))
        self.assertEqual(link.recorded(self.one), 'custom/requests/doing/total.md')
        self.assertEqual(link.recorded(self.one, 'custom/requests/doing/'), 'custom/requests/doing/total.md')
        self.assertIsNone(link.recorded(self.one, 'custom/requests/to-do'))
        link.record(self.one, 'custom/requests/doing/sub/total.md')
        self.assertIsNone(link.recorded(self.one, 'custom/requests/doing'))

    def test_recording_and_check(self):
        """One request, one work: another work recording it, or this work recording another one, refused."""
        self.assertEqual(link.recording(os.path.join(self.works, 'none'), 'x'), [])
        link.record(self.two, 'custom/requests/doing/total.md')
        self.assertEqual(link.recording(self.works, 'custom/requests/doing/total.md'), ['2026-12-10-two'])
        with self.assertRaisesRegex(common.Refused, 'in progress in'):
            link.check(self.one, 'custom/requests/doing/total.md', self.works)
        link.check(self.two, 'custom/requests/doing/total.md', self.works)
        with self.assertRaisesRegex(common.Refused, 'records another request'):
            link.check(self.two, 'custom/requests/doing/other.md', self.works, 'custom/requests/doing')

    def test_stale(self):
        """The doing files no work records; a dot file or a folder is none; no folder, none."""
        doing = os.path.join(self.works, 'doing')
        self.assertEqual(link.stale(self.works, doing, 'custom/requests/doing'), [])
        fake.write(os.path.join(doing, 'total.md'))
        fake.write(os.path.join(doing, 'other.md'))
        fake.write(os.path.join(doing, '.keep'))
        os.makedirs(os.path.join(doing, 'sub'))
        link.record(self.one, 'custom/requests/doing/total.md')
        self.assertEqual(link.stale(self.works, doing, 'custom/requests/doing/'), ['custom/requests/doing/other.md'])


class TestScanTimeout(Base):
    """The secret scan that hangs did not run."""

    def test_timeout(self):
        """A timeout is the scan not run."""
        self.scanner(subprocess.TimeoutExpired('scan', 1))
        self.assertIn('did not run', leave.scan(PATH, [fake.SHA_A], ['scan']))


if __name__ == '__main__':
    unittest.main()
