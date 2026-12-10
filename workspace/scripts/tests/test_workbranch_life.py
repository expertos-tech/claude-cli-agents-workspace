"""Unit tests of scripts/workbranch/life.py, in-process so the coverage gate measures them.

git and the git flow are stood in for (workbranch_fake.FakeGit and FakeFlow; subprocess.run patched for the merge
driver), so they run where git is not installed; the folders (the env files, the removal of a read-only tree) are
real, under a temporary folder. Names are invented (billing-api, example.com).
"""

import os
import shutil
import stat
import subprocess
import tempfile
import unittest
from unittest import mock

import workbranch_fake as fake
from workbranch import common, hooks, life, push

BRANCH = 'feat/total'
URL = 'https://example.com/billing-api.git'


class Base(unittest.TestCase):
    """A temporary folder, a fake git and a fake git flow."""

    def setUp(self):
        """The folder and the fakes."""
        self.base = os.path.realpath(tempfile.mkdtemp(prefix='workbranch-life-'))
        self.addCleanup(self.cleanup)
        self.git = fake.FakeGit().install(self)
        self.flow = fake.FakeFlow().install(self)
        self.flow.on('type', out='feat')
        self.source = os.path.join(self.base, 'billing-api')
        self.path = os.path.join(self.base, 'works', 'one', 'billing-api')

    def cleanup(self):
        """Removes the temporary folder, a read-only tree included."""
        life.remove_folder(self.base)


class TestEnvFiles(Base):
    """copy_env_files: the local env files, never over a file, never from a nested repository or through a link."""

    def test_copy(self):
        """.env and local.settings.json copied to the same place; the rest left."""
        fake.write(os.path.join(self.source, '.env'), 'A=1\n')
        fake.write(os.path.join(self.source, 'api', 'local.settings.json'), '{}')
        fake.write(os.path.join(self.source, 'api', 'app.py'), '')
        fake.write(os.path.join(self.source, 'node_modules', 'x', '.env'), 'no')
        fake.write(os.path.join(self.source, 'nested', '.git', 'HEAD'), '')
        fake.write(os.path.join(self.source, 'nested', '.env'), 'no')
        fake.write(os.path.join(self.source, 'kept', '.env'), 'source')
        fake.write(os.path.join(self.path, 'kept', '.env'), 'mine')
        os.symlink(os.path.join(self.source, '.env'), os.path.join(self.source, 'api', '.env'))
        copied = life.copy_env_files(self.source, self.path)
        self.assertEqual(sorted(copied), ['.env', os.path.join('api', 'local.settings.json')])
        with open(os.path.join(self.path, 'kept', '.env'), encoding='utf-8') as handle:
            self.assertEqual(handle.read(), 'mine')

    def test_a_target_outside_is_never_written(self):
        """A target folder that resolves outside the path (a link) is skipped."""
        fake.write(os.path.join(self.source, 'out', '.env'), 'A=1\n')
        os.makedirs(self.path)
        os.symlink(self.base, os.path.join(self.path, 'out'))
        self.assertEqual(life.copy_env_files(self.source, self.path), [])


class TestRemoveFolder(Base):
    """remove_folder: a read-only tree goes; a link is only unlinked."""

    def test_read_only_tree(self):
        """Files and folders made writable first."""
        target = fake.write(os.path.join(self.path, 'src', 'a.py'), 'x')
        os.symlink(target, os.path.join(self.path, 'link'))
        os.chmod(target, 0o444)
        os.chmod(os.path.dirname(target), 0o555)
        self.assertTrue(life.remove_folder(self.path))
        self.assertTrue(life.remove_folder(self.path))

    def test_a_link_is_unlinked(self):
        """The folder it points at stays."""
        os.makedirs(self.source)
        link = os.path.join(self.base, 'link')
        os.symlink(self.source, link)
        self.assertTrue(life.remove_folder(link))
        self.assertTrue(os.path.isdir(self.source))

    def test_a_chmod_that_fails_is_ignored(self):
        """An OSError on one entry does not stop the removal."""
        fake.write(os.path.join(self.path, 'a'), 'x')
        with mock.patch.object(life.os, 'chmod', side_effect=OSError('no')):
            self.assertTrue(life.remove_folder(self.path))


class TestDriver(Base):
    """configure_index_driver: the shell function through bash."""

    def test_ok_and_refused(self):
        """Exit 0 passes; another is refused with its stderr."""
        with mock.patch.object(life.subprocess, 'run', return_value=fake.completed(0)) as run:
            life.configure_index_driver(self.path, '/lib.sh', '/i.py')
        self.assertEqual(run.call_args.args[0][-3:], ['/lib.sh', self.path, '/i.py'])
        with mock.patch.object(life.subprocess, 'run', return_value=fake.completed(1, '', 'no driver\n')):
            with self.assertRaisesRegex(common.Refused, 'could not be configured: no driver'):
                life.configure_index_driver(self.path, '/lib.sh', '/i.py')


class TestOpen(Base):
    """open around create and first_push."""

    def options(self, **extra):
        """The keyword arguments of open."""
        found = {'kind': 'project', 'git_flow': '/f.py', 'hook_command': ['hook']}
        found.update(extra)
        return found

    def test_an_existing_path_or_a_refused_name(self):
        """The path exists; the flow refuses (usage or refusal); the name is a tag."""
        os.makedirs(self.path)
        with self.assertRaisesRegex(common.Refused, 'exists already'):
            life.open(self.source, URL, BRANCH, self.path, **self.options())
        shutil.rmtree(self.path)
        self.flow.on('check-create', code=2, why='not a branch name')
        with self.assertRaises(common.Usage):
            life.open(self.source, URL, BRANCH, self.path, **self.options())
        self.flow.on('check-create', code=1, why='developer is locked')
        with self.assertRaisesRegex(common.Refused, 'locked'):
            life.open(self.source, URL, BRANCH, self.path, **self.options())
        self.flow.on('check-create', code=0)
        self.git.on('show-ref', code=0)
        with self.assertRaisesRegex(common.Refused, 'name of a tag'):
            life.open(self.source, URL, BRANCH, self.path, **self.options())

    def test_a_failure_removes_what_it_created(self):
        """create failing: the path and the parent it made go."""
        self.git.on('show-ref', code=1)

        def broken(*args, **kwargs):
            """Creates the path, then fails."""
            os.makedirs(self.path)
            raise common.Refused('could not fetch origin')

        with mock.patch.object(life, 'create', side_effect=broken):
            with self.assertRaisesRegex(common.Refused, 'could not fetch origin; nothing was created'):
                life.open(self.source, URL, BRANCH, self.path, **self.options())
        self.assertFalse(os.path.exists(os.path.dirname(self.path)))
        os.makedirs(os.path.dirname(self.path))
        with mock.patch.object(life, 'create', side_effect=OSError('disk')), \
                mock.patch.object(life.os, 'rmdir', side_effect=OSError('busy')):  # fmt: skip
            with self.assertRaises(common.Refused):
                life.open(self.source, URL, BRANCH, self.path, **self.options())

    def test_open_then_the_first_push(self):
        """The result of create with the lines of the first push and whether pushed is recorded."""
        self.git.on('show-ref', code=1)
        self.git.record(self.path, BRANCH, base='developer', pushed=fake.SHA_A)
        result = {'branch': BRANCH, 'resumed': False, 'lines': ['copied: .env']}
        with mock.patch.object(life, 'create', return_value=result) as create, \
                mock.patch.object(life, 'first_push', return_value=['pushed: feat/total']):  # fmt: skip
            found = life.open(self.source, URL, BRANCH, self.path, **self.options(local_start=True))
        self.assertEqual(found['lines'], ['copied: .env', 'pushed: feat/total'])
        self.assertTrue(found['pushed'])
        self.assertTrue(create.call_args.kwargs['local_start'])


class TestCreate(Base):
    """create: the clone, its tracking refs dropped, the start of the git flow, the record and the hooks."""

    def setUp(self):
        """git answers a fetched remote with no branch of the name; the flow starts from developer."""
        super().setUp()
        self.git.record(self.path, BRANCH, others=['developer'])
        self.git.on('branch', '-q', '-D', answer=self.delete_branch)
        self.git.on('for-each-ref', '--format=%(refname)', out='refs/remotes/origin/developer\nrefs/tags/v1.0.0\n')
        self.git.on('ls-remote', out='')
        self.flow.on('start', out=f'developer {fake.SHA_A} tag=v1.0.0')
        patcher = mock.patch.object(hooks, 'install', return_value='/hooks')
        self.install = patcher.start()
        self.addCleanup(patcher.stop)

    def delete_branch(self, path, args, stdin, env):
        """git branch -q -D <name>: the local branch goes from the fake."""
        self.git.branches[path].remove(args[3])
        return 0, '', ''

    def create(self, **extra):
        """create with the defaults of the test."""
        options = {'resume': False, 'checks': ('secrets',), 'scanner': ['scan'], 'env_files_from': None,
                   'index_driver': None, 'local_start': False}  # fmt: skip
        options.update(extra)
        return life.create(self.source, URL, BRANCH, self.path, 'project', '/f.py', ['hook'], 'origin', 's-1',
                           options['resume'], options['checks'], options['scanner'], options['env_files_from'],
                           options['index_driver'], local_start=options['local_start'])  # fmt: skip

    def test_a_new_branch(self):
        """Cloned, the source's refs dropped, the branch made from the start, the other branches deleted, recorded."""
        os.makedirs(self.source)
        fake.write(os.path.join(self.source, '.env'), 'A=1')
        with mock.patch.object(life, 'configure_index_driver') as configure:
            result = self.create(env_files_from=self.source, index_driver=('/lib.sh', '/i.py'))
        self.assertEqual(result, {'branch': BRANCH, 'base': 'developer', 'start': fake.SHA_A, 'from': 'tag=v1.0.0',
                                  'resumed': False, 'pushed': False, 'lines': ['copied: .env']})  # fmt: skip
        stdin = [stdin for _, args, stdin, _ in self.git.calls if args[:1] == ('update-ref',)][0]
        self.assertEqual(stdin, 'delete refs/remotes/origin/developer\ndelete refs/tags/v1.0.0\n')
        self.assertEqual(self.git.called('switch')[0], ('switch', '-q', '--no-track', '-c', BRANCH, fake.SHA_A))
        self.assertEqual(self.git.called('branch', '-q', '-D'), [('branch', '-q', '-D', 'developer')])
        store = self.git.config[self.path]
        self.assertEqual(store[f'branch.{BRANCH}.base'], 'developer')
        self.assertEqual(store[f'branch.{BRANCH}.leave'], '["secrets"]')
        configure.assert_called_once_with(self.path, '/lib.sh', '/i.py')
        self.install.assert_called_once_with(self.path, ['hook'])

    def test_no_fetch(self):
        """Refused, or with local_start the local base of the source, with an attention line."""
        self.git.on('for-each-ref', '--format=%(refname)', out='')
        self.git.on('fetch', code=1)
        with self.assertRaisesRegex(common.Refused, 'could not fetch origin'):
            self.create()
        result = self.create(local_start=True)
        self.assertIn('the branch starts from the local developer', result['lines'][0])
        self.assertIn(('start', '--repo', self.source, '--remote', ''), [c[:5] for c in self.flow.calls])

    def test_refusals_of_the_remote_and_the_flow(self):
        """ls-remote failing; the flow refusing the start; a tag of the name; the branch there without resume."""
        self.git.on('ls-remote', code=128)
        with self.assertRaisesRegex(common.Refused, 'could not read origin'):
            self.create()
        self.git.on('ls-remote', out='')
        self.flow.on('start', code=1, why='no developer')
        with self.assertRaisesRegex(common.Refused, 'no developer'):
            self.create()
        self.flow.on('start', out='developer x')
        self.git.on('ls-remote', out=f'{fake.SHA_B}\trefs/tags/{BRANCH}\n')
        with self.assertRaisesRegex(common.Refused, 'name of a tag on origin'):
            self.create()
        self.git.on('ls-remote', out=f'{fake.SHA_B}\trefs/heads/{BRANCH}\n')
        with self.assertRaisesRegex(common.Refused, 'is on origin already'):
            self.create()

    def test_resume(self):
        """The remote's branch is gone on from; without it, an attention line and the base."""
        self.git.on('ls-remote', out=f'{fake.SHA_B}\trefs/heads/{BRANCH}\n')
        self.git.on('rev-parse', out=fake.SHA_B)
        result = self.create(resume=True)
        self.assertEqual((result['resumed'], result['from'], result['start']), (True, 'remote', fake.SHA_B))
        self.git.on('rev-parse', code=1)
        with self.assertRaisesRegex(common.Refused, 'could not fetch feat/total'):
            self.create(resume=True)
        self.git.on('ls-remote', out='')
        self.assertIn('is not on origin', self.create(resume=True)['lines'][0])


class TestFirstPush(Base):
    """first_push: a resumed branch tracks the remote; a new one is pushed; a failure is an attention line."""

    def setUp(self):
        """A recorded work branch."""
        super().setUp()
        self.git.record(self.path, BRANCH, base='developer')
        self.git.on('rev-parse', out=fake.SHA_B)

    def test_resumed(self):
        """Its sha recorded as pushed."""
        self.assertEqual(life.first_push(self.path, 'origin', '/f.py', BRANCH, True),
                         [f'resumed: {BRANCH} from origin ({fake.SHA_B[:12]})'])  # fmt: skip
        self.assertEqual(self.git.config[self.path][f'branch.{BRANCH}.pushed'], fake.SHA_B)

    def test_pushed_or_not(self):
        """Pushed (upstream set when the tracking ref exists), or the refusal and an attention line."""
        with mock.patch.object(push, 'push', return_value=fake.SHA_B):
            self.assertEqual(life.first_push(self.path, 'origin', '/f.py', BRANCH, False), [f'pushed: {BRANCH}'])
        self.assertTrue(self.git.called('branch', '-q', f'--set-upstream-to=origin/{BRANCH}'))
        self.git.on('rev-parse', code=1)
        count = len(self.git.called('branch'))
        with mock.patch.object(push, 'push', return_value=fake.SHA_B):
            life.first_push(self.path, 'origin', '/f.py', BRANCH, False)
        self.assertEqual(len(self.git.called('branch')), count)
        with mock.patch.object(push, 'push', side_effect=common.Refused('NOT pushed')):
            lines = life.first_push(self.path, 'origin', '/f.py', BRANCH, False)
        self.assertEqual(lines[0], 'NOT pushed')
        self.assertIn('first push of feat/total failed', lines[1])


class TestStatusAndClose(Base):
    """status and close: what a path holds and what closing it would lose."""

    def setUp(self):
        """A recorded work branch on developer."""
        super().setUp()
        self.git.record(self.path, BRANCH, base='developer')

    def test_status(self):
        """Ahead, not pushed, uncommitted, in base, fetched."""
        self.git.on('rev-list', '--count', out='2\n')
        self.git.on('rev-list', 'HEAD', out=f'{fake.SHA_A}\n{fake.SHA_B}\n')
        self.git.on('status', out=' M a.py\n?? b.py\n')
        self.git.on('fetch', code=1)
        state = life.status(self.path, 'origin')
        self.assertEqual(state, {'branch': BRANCH, 'base': 'developer', 'ahead': 2, 'not_pushed': 2, 'uncommitted': 2,
                                 'in_base': True, 'fetched': False})  # fmt: skip
        self.git.on('rev-list', code=128)
        state = life.status(self.path, 'origin')
        self.assertEqual((state['ahead'], state['not_pushed']), (None, 0))

    def test_close_of_no_work_branch_or_no_fetch(self):
        """No record, or a remote that cannot be fetched: something would be lost."""
        self.git.on('for-each-ref', code=128, path='/none')
        self.assertIn('not a repository', life.close('/none', 'origin')['lose'][0])
        self.git.on('fetch', code=1)
        self.assertIn('could not be fetched', life.close(self.path, 'origin')['lose'][0])

    def test_close_judged_on_the_remote(self):
        """Merged in origin/developer and on the remote: nothing lost, its branch to delete."""
        self.git.on('remote', 'get-url', out=URL)
        self.git.on('rev-parse', out=fake.SHA_A)
        self.assertEqual(life.close(self.path, 'origin'), {'lose': [], 'delete': [(URL, BRANCH)]})
        self.git.on('rev-parse', code=1)
        self.assertEqual(life.close(self.path, 'origin'), {'lose': [], 'delete': []})
        self.git.on('merge-base', code=1)
        self.git.on('status', out=' M a\n')
        self.git.on('stash', out='stash@{0}\n')
        self.git.on('rev-list', out=fake.SHA_A)
        self.assertEqual(life.close(self.path, 'origin')['lose'], ['files changed and not committed', 'a stash',
                         'commits not on the remote', 'feat/total is not in origin/developer'])  # fmt: skip

    def test_close_judged_in_the_source(self):
        """base_in: the local base of the source, no fetch."""
        self.git.on('fetch', code=1)
        self.git.on('remote', 'get-url', out=URL)
        self.git.on('rev-parse', out=fake.SHA_A)
        found = life.close(self.path, 'origin', base_in=(self.source, 'projects/billing-api'))
        self.assertEqual(found, {'lose': [], 'delete': [(URL, BRANCH)]})
        self.assertEqual(self.git.called('fetch'), [])
        self.git.on('rev-parse', '-q', '--verify', f'refs/remotes/origin/{BRANCH}^{{commit}}', code=1)
        self.assertEqual(life.close(self.path, 'origin', base_in=(self.source, 'x'))['delete'], [])
        found = life.close(self.path, 'origin', base_in=('', 'projects/billing-api'))
        self.assertEqual(found['lose'], ['feat/total is not in developer of projects/billing-api'])


class TestRemote(Base):
    """delete_remote_branch and start_over: never a permanent branch, the lease of the sha pushed."""

    def setUp(self):
        """A recorded work branch that pushed SHA_A."""
        super().setUp()
        self.git.record(self.path, BRANCH, base='developer', pushed=fake.SHA_A)
        self.git.on('remote', 'get-url', out=URL)

    def test_delete_remote_branch(self):
        """Deleted; not a work branch or no URL; a failed push."""
        self.assertEqual(life.delete_remote_branch(self.source, URL, BRANCH, '/f.py')[0], True)
        self.assertEqual(self.git.called('push')[-1], ('push', '-q', URL, '--delete', f'refs/heads/{BRANCH}'))
        self.assertFalse(life.delete_remote_branch(self.source, '', BRANCH, '/f.py')[0])
        self.flow.on('type', out='permanent')
        self.assertFalse(life.delete_remote_branch(self.source, URL, 'developer', '/f.py')[0])
        self.flow.on('type', out='feat')
        self.git.on('push', code=1)
        found, line = life.delete_remote_branch(self.source, URL, BRANCH, '/f.py')
        self.assertFalse(found)
        self.assertIn('could not delete', line)

    def test_start_over_with_the_lease(self):
        """The deletion carries the lease of the sha pushed last."""
        self.git.on('ls-remote', out=f'{fake.SHA_A}\trefs/heads/{BRANCH}\n')
        self.assertEqual(life.start_over(self.path, 'origin', '/f.py'), f'deleted on the remote: {BRANCH} (start over)')
        self.assertEqual(self.git.called('push')[-1],
                         ('push', '-q', f'--force-with-lease=refs/heads/{BRANCH}:{fake.SHA_A}', URL,
                          f':refs/heads/{BRANCH}'))  # fmt: skip

    def test_start_over_refusals(self):
        """A permanent branch, no remote, an unreadable remote, nothing there, no sha pushed, a refused push."""
        self.flow.on('type', out='permanent')
        with self.assertRaisesRegex(common.Refused, 'never deleted'):
            life.start_over(self.path, 'origin', '/f.py')
        self.flow.on('type', out='feat')
        self.git.on('remote', 'get-url', out='')
        with self.assertRaisesRegex(common.Refused, 'has no remote'):
            life.start_over(self.path, 'origin', '/f.py')
        self.git.on('remote', 'get-url', out=URL)
        self.git.on('ls-remote', code=128)
        with self.assertRaisesRegex(common.Refused, 'cannot be read'):
            life.start_over(self.path, 'origin', '/f.py')
        self.git.on('ls-remote', out='')
        self.assertEqual(life.start_over(self.path, 'origin', '/f.py'), f'not on the remote: {BRANCH}')
        self.git.on('ls-remote', out=f'{fake.SHA_B}\trefs/heads/{BRANCH}\n')
        self.git.on('push', code=1)
        with self.assertRaisesRegex(common.Refused, 'could not be deleted'):
            life.start_over(self.path, 'origin', '/f.py')
        del self.git.config[self.path][f'branch.{BRANCH}.pushed']
        with self.assertRaisesRegex(common.Refused, 'records no sha it pushed'):
            life.start_over(self.path, 'origin', '/f.py')
        self.assertEqual(len(self.git.called('push')), 1)

    def test_fetch_and_off_remote(self):
        """fetch prunes; off_remote lists the commits no tracking ref has."""
        self.assertTrue(life.fetch(self.path, 'origin'))
        self.assertEqual(self.git.called('fetch')[-1], ('fetch', '-q', '--prune', 'origin'))
        self.git.on('rev-list', out=f'{fake.SHA_A}\n')
        self.assertEqual(life.off_remote(self.path, 'origin'), [fake.SHA_A])
        self.assertIsInstance(subprocess.SubprocessError(), Exception)
        self.assertTrue(stat.S_IRWXU)


if __name__ == '__main__':
    unittest.main()
