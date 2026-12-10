"""Unit tests of scripts/workbranch/transition.py, in-process so the coverage gate measures them.

git and index.py are stood in for (workbranch_fake.FakeGit; index_run and subprocess.run patched); the files of the
data root are real, under a temporary folder. commit is driven through its steps with its helpers patched one by one,
each refusal checked to roll back; the helpers themselves, rollback above all (only its own paths, never another
file), are tested on their own. Names are invented (billing-api).
"""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

import workbranch_fake as fake
from workbranch import common, transition

BASE = fake.SHA_A
MADE = fake.SHA_B
OTHER = fake.SHA_C


class Repo(unittest.TestCase):
    """A temporary repository folder with a data root custom/ holding requests/index.json, and a fake git."""

    def setUp(self):
        """The folder, its data root and the fake."""
        self.top = os.path.realpath(tempfile.mkdtemp(prefix='workbranch-transition-'))
        self.addCleanup(shutil.rmtree, self.top, True)
        self.data = os.path.join(self.top, 'custom')
        fake.write(os.path.join(self.data, 'requests', 'index.json'), '{}\n')
        fake.write(os.path.join(self.data, 'requests', 'to-do', 'total.md'), '# total\n')
        self.git = fake.FakeGit().install(self)
        self.said = []

    def say(self, line):
        """Collects a line the code says."""
        self.said.append(line)


class TestHelpers(Repo):
    """The small helpers: Move, locate, the trees, the status, index_files."""

    def test_move_message(self):
        """The title, the body, the marker last."""
        move = transition.Move('chore(requests): start total', '- in progress')
        self.assertEqual(move.message(False), 'chore(requests): start total\n\n- in progress')
        self.assertTrue(transition.Move('t').message(True).endswith('\n\n' + transition.MARKER))

    def test_index_run(self):
        """python -I -B index.py --root <data> <args>."""
        with mock.patch.object(transition.subprocess, 'run', return_value=fake.completed(0, 'ok')) as run:
            self.assertEqual(transition.index_run('/i.py', self.data, 'show', 'x').stdout, 'ok')
        self.assertEqual(run.call_args.args[0][1:], ['-I', '-B', '/i.py', '--root', self.data, 'show', 'x'])

    def test_locate(self):
        """The top and the data root relative to it; usage errors for the rest."""
        self.git.on('rev-parse', '--show-toplevel', out=self.top + '\n')
        self.assertEqual(transition.locate(self.top, 'custom'), (self.top, 'custom'))
        self.assertEqual(transition.locate(self.top, self.top), (self.top, '.'))
        with self.assertRaisesRegex(common.Usage, 'not a folder'):
            transition.locate(os.path.join(self.top, 'gone'), 'custom')
        with self.assertRaisesRegex(common.Usage, 'no folder of'):
            transition.locate(self.top, 'missing')
        with self.assertRaisesRegex(common.Usage, 'no folder of'):
            transition.locate(self.top, '/')
        self.git.on('rev-parse', '--show-toplevel', code=128)
        with self.assertRaisesRegex(common.Usage, 'not the top'):
            transition.locate(self.top, 'custom')

    def test_prefix_tree_under_and_index_files(self):
        """The data root '.' and a folder."""
        self.assertEqual((transition.prefix_of('.'), transition.prefix_of('custom')), ('', 'custom/'))
        self.assertEqual(transition.tree_of(BASE, '.'), f'{BASE}^{{tree}}')
        self.assertEqual(transition.tree_of(BASE, 'custom'), f'{BASE}:custom')
        self.assertTrue(transition.under('anything', '.'))
        self.assertFalse(transition.under('src/a.py', 'custom'))
        status = {'custom/requests/index.json': ' M', 'custom/requests/to-do/index.json': '??',
                  'custom/requests/to-do/total.md': ' M', 'src/index.json': ' M'}  # fmt: skip
        self.assertEqual(transition.index_files(status, 'custom'), ['custom/requests/index.json'])

    def test_status_map_and_data_folders(self):
        """The -z status by path; the folders but .git."""
        self.git.on('status', out=' M custom/requests/index.json\0?? custom/new.md\0\0')
        self.assertEqual(transition.status_map(self.top), {'custom/requests/index.json': ' M', 'custom/new.md': '??'})
        os.makedirs(os.path.join(self.data, '.git', 'objects'))
        folders = transition.data_folders(self.data)
        self.assertIn(os.path.join(self.data, 'requests', 'to-do'), folders)
        self.assertNotIn(os.path.join(self.data, '.git'), folders)

    def test_remote_copy(self):
        """No base, no tree there, a copy, and a failed extraction that removes its folder."""
        tmp, copy = transition.remote_copy(self.top, None, 'custom', 'custom')
        self.assertIsNone(copy)
        shutil.rmtree(tmp)
        self.git.on('cat-file', '-t', out='blob')
        tmp, copy = transition.remote_copy(self.top, BASE, 'custom', 'custom')
        self.assertIsNone(copy)
        shutil.rmtree(tmp)
        self.git.on('cat-file', '-t', out='tree')
        self.git.on('read-tree', answer=lambda p, a, s, e: (fake.write(e['GIT_INDEX_FILE'], 'i'), (0, '', ''))[1])
        tmp, copy = transition.remote_copy(self.top, BASE, 'custom', 'custom')
        self.addCleanup(shutil.rmtree, tmp, True)
        self.assertEqual(copy, os.path.join(tmp, 'custom'))
        self.assertTrue(os.path.isdir(copy))
        self.assertFalse(os.path.exists(os.path.join(tmp, '.index')))
        self.git.on('checkout-index', code=1, err='bad')
        made = []
        real = tempfile.mkdtemp

        def mkdtemp(**kwargs):
            """Keeps the folder made."""
            made.append(real(**kwargs))
            return made[-1]

        with mock.patch.object(transition.tempfile, 'mkdtemp', side_effect=mkdtemp):
            with self.assertRaises(common.Refused):
                transition.remote_copy(self.top, BASE, 'custom', 'custom')
        self.assertFalse(os.path.exists(made[0]))

    def test_has_index(self):
        """A collection folder holding index.json at base."""
        self.git.on('ls-tree', code=128)
        self.assertFalse(transition.has_index(self.top, BASE, 'custom'))
        self.git.on('ls-tree', out='plans\nrequests\n')
        self.git.on('cat-file', '-e', code=1)
        self.git.on('cat-file', '-e', f'{BASE}:custom/requests/index.json', code=0)
        self.assertTrue(transition.has_index(self.top, BASE, 'custom'))
        self.git.on('cat-file', '-e', code=1)
        self.assertFalse(transition.has_index(self.top, BASE, '.'))

    def test_head_moved(self):
        """None when HEAD is the branch at want; the reason otherwise."""
        self.git.on('rev-parse', out=BASE)
        self.git.on('symbolic-ref', out='refs/heads/developer')
        self.assertIsNone(transition.head_moved(self.top, 'developer', BASE))
        self.assertIn('HEAD aaaaaaaaaaaa on developer, not bbbbbbbbbbbb', transition.head_moved(self.top, 'developer',
                                                                                              MADE))  # fmt: skip
        self.git.on('symbolic-ref', code=1)
        self.git.on('rev-parse', code=1)
        self.assertIn('HEAD none on a detached HEAD', transition.head_moved(self.top, 'developer', BASE))

    def test_refusal(self):
        """The title, then each line of each problem indented."""
        self.assertEqual(str(transition.refusal('t', ['a\nb', '', 'c'])), 't:\n  a\n  b\n  c')

    def test_fetch(self):
        """A failed fetch is refused, saying nothing was committed."""
        transition.fetch(self.top, 'origin')
        self.git.on('fetch', code=1, err='no network')
        with self.assertRaisesRegex(common.Refused, 'could not fetch origin.*nothing was committed'):
            transition.fetch(self.top, 'origin')

    def test_hook(self):
        """None does nothing; an error of the seam is ignored."""
        transition._hook(None, 'AFTER_CHECKS')
        seen = []
        transition._hook(seen.append, 'AT_PUSH')
        transition._hook(mock.Mock(side_effect=RuntimeError('x')), 'AT_PUSH')
        self.assertEqual(seen, ['AT_PUSH'])

    def test_push(self):
        """By its sha, never forced: pushed, refused with git's message, or the call refused."""
        self.assertEqual(transition._push(self.top, 'origin', MADE, 'developer'), (True, ''))
        self.assertEqual(self.git.called('push')[-1], ('push', '-q', 'origin', f'{MADE}:refs/heads/developer'))
        self.git.on('push', code=1, err='rejected\n')
        self.assertEqual(transition._push(self.top, 'origin', MADE, 'developer'), (False, 'rejected'))
        self.git.on('push', code=1)
        self.assertEqual(transition._push(self.top, 'origin', MADE, 'developer'), (False, 'exit 1'))
        with mock.patch.object(common, 'git', side_effect=common.Refused('timeout')):
            self.assertEqual(transition._push(self.top, 'origin', MADE, 'developer'), (False, 'timeout'))

    def test_commit_only_its_paths(self):
        """git commit --only of the paths on disk or in HEAD; None when nothing is left or git refuses."""
        self.git.on('cat-file', '-e', code=1)
        self.git.on('rev-parse', out=MADE)
        paths = ['custom/requests/index.json', 'custom/requests/doing/gone.md']
        self.assertEqual(transition._commit(self.top, paths, 'msg'), MADE)
        self.assertEqual(self.git.called('commit')[-1], ('commit', '-q', '-m', 'msg', '--only', '--',
                                                         'custom/requests/index.json'))  # fmt: skip
        self.assertIsNone(transition._commit(self.top, ['custom/requests/doing/gone.md'], 'msg'))
        self.git.on('add', code=1)
        self.assertIsNone(transition._commit(self.top, paths, 'msg'))
        self.git.on('add', code=0)
        self.git.on('commit', code=1)
        self.assertIsNone(transition._commit(self.top, paths, 'msg'))


class TestOwnPaths(Repo):
    """own_paths, _own and written: the files the operation wrote."""

    def show(self, answers):
        """Patches index_run: show answers per data root (a dict of root to stdout, or an exception)."""

        def run(index_py, root, *args):
            """index.py show stand-in."""
            found = answers.get(root, '')
            if isinstance(found, BaseException):
                raise found
            return fake.completed(0, found)

        patcher = mock.patch.object(transition, 'index_run', side_effect=run)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_own_paths(self):
        """The file in the copy and in the repository, and the index.json of its collection."""
        copy = os.path.join(self.top, 'copy')
        os.makedirs(copy)
        item = {'item': {'path': 'custom/requests/to-do/total.md'}}
        moved = {'item': {'path': 'custom/requests/doing/total.md'}}
        self.show({copy: json.dumps(item), self.data: json.dumps(moved)})
        self.assertEqual(transition.own_paths(self.top, 'custom', ['request:total'], '/i.py', copy),
                         ['custom/requests/doing/total.md', 'custom/requests/index.json',
                          'custom/requests/to-do/total.md'])  # fmt: skip
        self.show({self.data: json.dumps({'item': {'path': 'short/x'}}), copy: 'not json'})
        self.assertEqual(transition.own_paths(self.top, 'custom', ['request:total'], '/i.py', copy), [])
        self.show({self.top: json.dumps({'item': {'path': 'x/requests/a.md'}})})
        self.assertEqual(transition.own_paths(self.top, '.', ['request:a'], '/i.py', None),
                         ['requests/a.md', 'requests/index.json'])  # fmt: skip
        self.show({self.data: subprocess.TimeoutExpired('i', 1)})
        self.assertEqual(transition.own_paths(self.top, 'custom', ['request:a'], '/i.py', '/missing'), [])

    def test_own_reads_a_copy_and_removes_it(self):
        """No items: none; a copy that cannot be made: the repository only."""
        self.assertEqual(transition._own(self.top, 'custom', BASE, 'custom', [], '/i.py'), [])
        with mock.patch.object(transition, 'remote_copy', side_effect=common.Refused('x')), \
                mock.patch.object(transition, 'own_paths', return_value=['p']) as own:  # fmt: skip
            self.assertEqual(transition._own(self.top, 'custom', BASE, 'custom', ['request:a'], '/i.py'), ['p'])
        self.assertIsNone(own.call_args.args[4])
        tmp = tempfile.mkdtemp()
        with mock.patch.object(transition, 'remote_copy', return_value=(tmp, None)), \
                mock.patch.object(transition, 'own_paths', return_value=[]):  # fmt: skip
            transition._own(self.top, 'custom', BASE, 'custom', ['request:a'], '/i.py')
        self.assertFalse(os.path.exists(tmp))

    def test_written(self):
        """The own paths and every path under the data root whose status changed."""
        before = mock.Mock(status={'custom/requests/index.json': ' M', 'src/a.py': ' M'})
        self.git.on('status', out='?? custom/requests/doing/total.md\0 M src/a.py\0 M src/b.py\0')
        with mock.patch.object(transition, '_own', return_value=['custom/requests/to-do/total.md']):
            found = transition.written(self.top, 'custom', before, ['request:total'], '/i.py', BASE, 'custom')
        self.assertEqual(found, ['custom/requests/doing/total.md', 'custom/requests/index.json',
                                 'custom/requests/to-do/total.md'])  # fmt: skip


class TestRollback(Repo):
    """Before, restore and rollback: only the operation's own paths go back; nothing else is touched."""

    def test_before_and_put_back(self):
        """The person's bytes and mode back; an absent file removed; a path not saved left."""
        index = os.path.join(self.data, 'requests', 'index.json')
        fake.write(index, 'person\n')
        os.chmod(index, 0o600)
        os.makedirs(os.path.join(self.data, 'requests', 'folder'))
        self.git.on('status', out=' M custom/requests/index.json\0 D custom/requests/gone.md\0?? src/x.py\0'
                    '?? custom/requests/folder\0')  # fmt: skip
        before = transition.Before(self.top, 'custom')
        self.assertEqual(before.saved['custom/requests/index.json'][0], b'person\n')
        self.assertIsNone(before.saved['custom/requests/gone.md'])
        self.assertNotIn('src/x.py', before.saved)
        self.assertNotIn('custom/requests/folder', before.saved)
        fake.write(index, 'operation\n')
        fake.write(os.path.join(self.data, 'requests', 'gone.md'), 'again')
        self.assertTrue(before.put_back(self.top, 'custom/requests/index.json'))
        self.assertTrue(before.put_back(self.top, 'custom/requests/gone.md'))
        self.assertTrue(before.put_back(self.top, 'custom/requests/gone.md'))
        self.assertFalse(before.put_back(self.top, 'src/x.py'))
        with open(index, encoding='utf-8') as handle:
            self.assertEqual(handle.read(), 'person\n')
        self.assertEqual(os.stat(index).st_mode & 0o777, 0o600)
        self.assertFalse(os.path.exists(os.path.join(self.data, 'requests', 'gone.md')))

    def test_restore(self):
        """As the commit holds it, or removed from the index and the disk."""
        self.git.on('cat-file', '-e', code=0)
        transition.restore(self.top, BASE, 'custom/requests/index.json')
        self.assertEqual(self.git.called('checkout')[-1], ('checkout', '-q', BASE, '--', 'custom/requests/index.json'))
        new = fake.write(os.path.join(self.data, 'requests', 'doing', 'total.md'), 'x')
        transition.restore(self.top, None, 'custom/requests/doing/total.md')
        self.assertFalse(os.path.exists(new))
        self.assertTrue(self.git.called('rm', '-q', '--cached'))
        transition.restore(self.top, None, 'custom/requests/doing/total.md')

    def test_rollback_of_a_commit_it_made(self):
        """HEAD at made: back to its parent (compare and swap); its paths and the commit's back; a new folder goes;
        a file of the person outside the own paths is never touched."""
        person = fake.write(os.path.join(self.data, 'notes.md'), 'mine\n')
        self.git.on('status', out=' M custom/requests/index.json\0?? custom/notes.md\0')
        before = transition.Before(self.top, 'custom')
        fake.write(os.path.join(self.data, 'requests', 'index.json'), 'moved\n')
        fake.write(os.path.join(self.data, 'requests', 'doing', 'total.md'), '# total\n')
        self.git.on('rev-parse', '-q', '--verify', 'HEAD^{commit}', out=MADE)
        self.git.on('rev-parse', '-q', '--verify', f'{MADE}^^{{commit}}', out=BASE)
        self.git.on('diff', out='custom/requests/doing/total.md\0custom/requests/to-do/total.md\0')
        own = ['custom/requests/index.json', 'custom/requests/doing/total.md']
        self.git.on('cat-file', '-e', code=1)
        self.git.on('cat-file', '-e', f'{BASE}:custom/requests/to-do/total.md', code=0)
        self.assertTrue(transition.rollback(self.top, 'custom', 'developer', BASE, before, MADE, own, self.say))
        self.assertEqual(self.git.called('update-ref')[0][-3:], ('HEAD', BASE, MADE))
        touched = {args[-1] for args in self.git.called('checkout') + self.git.called('rm') + self.git.called('reset')}
        self.assertEqual(touched, {'custom/requests/to-do/total.md', 'custom/requests/doing/total.md',
                                   'custom/requests/index.json'})  # fmt: skip
        with open(os.path.join(self.data, 'requests', 'index.json'), encoding='utf-8') as handle:
            self.assertEqual(handle.read(), '{}\n')
        self.assertFalse(os.path.exists(os.path.join(self.data, 'requests', 'doing')))
        with open(person, encoding='utf-8') as handle:
            self.assertEqual(handle.read(), 'mine\n')
        self.assertEqual(self.said, [])

    def test_rollback_with_nothing_committed(self):
        """HEAD still base: it stays; the own paths put back as base holds them."""
        self.git.on('status', out='')
        before = transition.Before(self.top, 'custom')
        self.git.on('rev-parse', out=BASE)
        self.git.on('cat-file', '-e', code=0)
        self.assertTrue(transition.rollback(self.top, 'custom', 'developer', BASE, before, None,
                                            ['custom/requests/index.json'], self.say))  # fmt: skip
        self.assertEqual(self.git.called('update-ref')[0][-2:], (BASE, BASE))
        self.assertEqual(self.git.called('checkout')[-1][-1], 'custom/requests/index.json')

    def test_rollback_when_another_operation_moved_the_branch(self):
        """HEAD elsewhere: it stays; only the own paths go back; what else changed is named, never touched."""
        self.git.on('status', out='')
        before = transition.Before(self.top, '.')
        self.git.on('rev-parse', out=OTHER)
        self.git.on('cat-file', '-e', code=1)
        self.git.on('status', out='?? custom/requests/index.json\0?? custom/other.md\0')
        self.assertFalse(transition.rollback(self.top, '.', 'developer', BASE, before, MADE,
                                             ['custom/requests/index.json'], self.say))  # fmt: skip
        self.assertEqual(self.git.called('update-ref'), [])
        self.assertIn('was moved by another operation', self.said[0])
        self.assertIn('under the repository', self.said[0])
        self.assertEqual(self.said[-1], '  custom/other.md')
        self.said.clear()
        self.git.on('status', out='')
        self.assertFalse(transition.rollback(self.top, 'custom', 'developer', BASE, before, MADE, [], self.say))
        self.assertEqual(len(self.said), 1)

    def test_rollback_of_a_failed_swap(self):
        """update-ref refused (HEAD moved between): not moved; the own paths as HEAD holds them."""
        self.git.on('status', out='')
        before = transition.Before(self.top, 'custom')
        self.git.on('rev-parse', out=BASE)
        self.git.on('update-ref', code=1)
        self.assertFalse(transition.rollback(self.top, 'custom', 'developer', BASE, before, None, [], self.say))
        self.git.on('rev-parse', code=1)
        self.assertFalse(transition.rollback(self.top, 'custom', 'developer', BASE, before, MADE, [], self.say))

    def test_rollback_resets_a_path_of_the_person(self):
        """A path the person had changed: unstaged when a commit was made, the person's bytes back."""
        index = os.path.join(self.data, 'requests', 'index.json')
        fake.write(index, 'person\n')
        self.git.on('status', out=' M custom/requests/index.json\0')
        before = transition.Before(self.top, 'custom')
        fake.write(index, 'operation\n')
        self.git.on('rev-parse', '-q', '--verify', 'HEAD^{commit}', out=MADE)
        self.git.on('rev-parse', '-q', '--verify', f'{MADE}^^{{commit}}', out=BASE)
        transition.rollback(self.top, 'custom', 'developer', BASE, before, MADE, ['custom/requests/index.json'],
                            self.say)  # fmt: skip
        self.assertEqual(self.git.called('reset')[-1], ('reset', '-q', BASE, '--', 'custom/requests/index.json'))
        with open(index, encoding='utf-8') as handle:
            self.assertEqual(handle.read(), 'person\n')


class TestRepoProblems(Repo):
    """repo_problems: on the branch, clean, equal to the remote, an index there."""

    def setUp(self):
        """On developer, clean, equal, with an index."""
        super().setUp()
        self.git.on('symbolic-ref', out='developer')
        self.git.on('rev-parse', out=BASE)
        self.git.on('rev-list', out='0')
        patcher = mock.patch.object(transition, 'has_index', return_value=True)
        self.has_index = patcher.start()
        self.addCleanup(patcher.stop)

    def test_none(self):
        """Nothing wrong."""
        self.assertEqual(transition.repo_problems(self.top, 'custom', 'developer', 'origin', BASE), [])

    def test_every_problem(self):
        """Another branch, files not committed, ahead and behind, no index."""
        self.git.on('symbolic-ref', code=1)
        self.git.on('status', out=' M a\n?? b\n')
        self.git.on('rev-list', out='2')
        self.has_index.return_value = False
        problems = transition.repo_problems(self.top, 'custom', 'developer', 'origin', BASE)
        self.assertEqual(len(problems), 5)
        self.assertIn('a detached HEAD', problems[0])
        self.assertIn('2 file(s) not committed', problems[1])
        self.assertIn('2 commit(s) not on origin/developer', problems[2])
        self.assertIn('behind', problems[3])
        self.assertIn('no index at custom/', problems[4])
        problems = transition.repo_problems(self.top, '.', 'developer', 'origin', BASE, on='head')
        self.assertIn('developer has no index at the repository root', problems[-1])

    def test_own_clean_no_base_no_branch(self):
        """clean own: the index.json files only; no base; no local branch."""
        self.git.on('status', out=' M custom/requests/index.json\0 M src/a.py\0')
        problems = transition.repo_problems(self.top, 'custom', 'developer', 'origin', None, clean='own')
        self.assertIn("custom/requests/index.json has changes not committed (another session's?)", problems[0])
        self.assertEqual(problems[1], 'origin has no developer')
        self.git.on('status', out='')
        self.assertEqual(transition.repo_problems(self.top, 'custom', 'developer', 'origin', None, 'own', 'head'),
                         ['the repository has no commit on developer'])  # fmt: skip
        self.git.on('rev-parse', code=1)
        self.assertEqual(transition.repo_problems(self.top, 'custom', 'developer', 'origin', BASE),
                         ['the repository has no developer branch'])  # fmt: skip


class TestShape(Repo):
    """_shape and shape_problems: one commit on base, and index.py shape."""

    def test_shape(self):
        """Passed with its line; a commit not on base; index.py refusing (its lines, or its exit)."""
        self.git.on('rev-list', out=f'{MADE} {BASE}')
        with mock.patch.object(transition, 'index_run', return_value=fake.completed(0, 'shape: ok\n')) as run:
            self.assertEqual(transition._shape(self.top, 'custom', BASE, MADE, ['request:a'], '/i.py'),
                             ([], 'shape: ok'))  # fmt: skip
        self.assertEqual(run.call_args.args, ('/i.py', self.data, 'shape', MADE, 'request:a'))
        self.git.on('rev-list', out=f'{MADE} {OTHER}')
        with mock.patch.object(transition, 'index_run', return_value=fake.completed(1, 'a\n', 'b\n')):
            self.assertEqual(transition.shape_problems(self.top, '.', BASE, MADE, [], '/i.py'),
                             ['the commit is not one commit on the remote branch', 'a', 'b'])  # fmt: skip
        with mock.patch.object(transition, 'index_run', return_value=fake.completed(3)):
            self.assertEqual(transition.shape_problems(self.top, '.', BASE, MADE, [], '/i.py')[-1],
                             'index.py shape: exit 3')  # fmt: skip


class TestCommit(Repo):
    """commit, through its steps, with its helpers patched: each refusal rolls back and pushes nothing."""

    def setUp(self):
        """Every check passing: located, fetched, base at BASE, no problem, HEAD where expected, committed at MADE on
        BASE, the shape passed, pushed."""
        super().setUp()
        self.patches = {}
        for name, value in {
            'locate': (self.top, 'custom'),
            'fetch': None,
            'remote_copy': None,
            'repo_problems': [],
            'head_moved': None,
            'written': ['custom/requests/index.json'],
            'rollback': True,
            '_commit': MADE,
            '_shape': ([], 'shape: ok'),
            '_push': (True, ''),
        }.items():
            patcher = mock.patch.object(transition, name, return_value=value)
            self.patches[name] = patcher.start()
            self.addCleanup(patcher.stop)
        self.patches['remote_copy'].side_effect = lambda *a: (tempfile.mkdtemp(), os.path.join(self.top, 'copy'))
        self.git.on('rev-parse', out=BASE)
        self.git.on('rev-list', out=f'{MADE} {BASE}')
        self.git.on('merge', code=0)

    def operation(self, move):
        """The move of request:total to doing."""
        move.items = ['request:total']
        move.shape = ['request:total', '--to', 'doing']

    def commit(self, operation=None, **options):
        """transition.commit with the test's defaults."""
        return transition.commit(self.top, 'custom', 'developer', 'origin', 'chore(requests): start total',
                                 operation or self.operation, '/i.py', say=self.say, **options)  # fmt: skip

    def test_committed_and_pushed(self):
        """The result; the checks given the copy; the hook at each moment; the shape line said."""
        moments = []
        checks = mock.Mock(return_value=[])
        result = self.commit(checks=checks, hook=moments.append, shape_line=True, agent_marker=True)
        self.assertEqual(result, {'sha': MADE, 'title': 'chore(requests): start total', 'items': ['request:total'],
                                  'redone': False})  # fmt: skip
        self.assertEqual(moments, list(transition.MOMENTS))
        checks.assert_called_once_with(os.path.join(self.top, 'copy'))
        self.assertIn('shape: ok', self.said)
        self.assertTrue(self.patches['_commit'].call_args.args[2].endswith(transition.MARKER))
        self.patches['rollback'].assert_not_called()

    def test_on_head(self):
        """No fetch, no push: the tip of the branch."""
        result = self.commit(on='head')
        self.assertEqual(result['pushed'], False)
        self.patches['fetch'].assert_not_called()
        self.patches['_push'].assert_not_called()

    def test_usage(self):
        """clean and on are closed lists."""
        with self.assertRaises(common.Usage):
            self.commit(clean='all')
        with self.assertRaises(common.Usage):
            self.commit(on='tip')

    def test_refused_before_the_operation(self):
        """The checks of the repository and of the caller, or HEAD moved after them: nothing written."""
        self.patches['repo_problems'].return_value = ['the repository is on qa, not developer']
        operation = mock.Mock()
        with self.assertRaisesRegex(common.Refused, 'nothing was committed or pushed:\n  the repository is on qa'):
            self.commit(operation, checks=lambda copy: ['not eligible'])
        self.patches['repo_problems'].return_value = []
        self.patches['remote_copy'].side_effect = lambda *a: (tempfile.mkdtemp(), None)
        self.patches['head_moved'].return_value = 'developer moved'
        with self.assertRaisesRegex(common.Refused, 'developer moved'):
            self.commit(operation, checks=mock.Mock(side_effect=AssertionError('no copy: never called')))
        operation.assert_not_called()
        self.patches['rollback'].assert_not_called()

    def test_the_operation_refused_or_nothing_to_move(self):
        """A refusal rolls back its own paths; nothing to move returns None, nothing committed."""

        def refused(move):
            """index.py refuses."""
            move.items = ['request:total']
            raise common.Refused('not eligible')

        with self.assertRaisesRegex(common.Refused, 'refused by the operation: rolled back.*\n  not eligible'):
            self.commit(refused)
        self.assertEqual(self.patches['rollback'].call_args.args[5:7], (None, ['custom/requests/index.json']))

        def nothing(move):
            """Already there."""
            move.nothing = True

        self.assertIsNone(self.commit(nothing))
        self.patches['_commit'].assert_not_called()

    def test_no_shape_or_a_dirty_own_path(self):
        """An operation naming no shape, or an own path the person had changed (not edited): rolled back."""
        with self.assertRaisesRegex(common.Refused, 'named no shape'):
            self.commit(lambda move: None)
        with mock.patch.object(transition, 'Before') as before:
            before.return_value.status = {'custom/requests/index.json': ' M'}
            with self.assertRaisesRegex(common.Refused, 'had changes not committed.*\n  custom/requests/index.json'):
                self.commit()
            self.assertEqual(self.commit(edited=['custom/requests/index.json'])['sha'], MADE)
        self.assertEqual(self.patches['rollback'].call_count, 2)
        self.patches['_commit'].assert_called_once()

    def test_head_moved_after_the_operation(self):
        """Rolled back, nothing committed."""
        self.patches['head_moved'].side_effect = [None, 'developer moved']
        with self.assertRaisesRegex(common.Refused, 'rolled back; nothing was committed or pushed:\n  developer moved'):
            self.commit()
        self.patches['_commit'].assert_not_called()

    def test_the_commit_fails(self):
        """git refused the commit: rolled back, with HEAD moved or not."""
        self.patches['_commit'].return_value = None
        with self.assertRaisesRegex(common.Refused, 'the commit of chore.* failed: rolled back'):
            self.commit()
        self.patches['head_moved'].side_effect = [None, None, 'developer moved']
        with self.assertRaisesRegex(common.Refused, 'the commit failed; rolled back.*\n  developer moved'):
            self.commit()

    def test_the_commit_is_not_on_base(self):
        """Its parent is not base: undone, nothing pushed."""
        self.git.on('rev-list', out=f'{MADE} {OTHER}')
        self.git.on('rev-parse', '-q', '--verify', f'{MADE}^^{{commit}}', out=OTHER)
        with self.assertRaisesRegex(common.Refused, '(?s)its commit was undone.*made on cccccccccccc'):
            self.commit()
        self.git.on('rev-parse', '-q', '--verify', f'{MADE}^^{{commit}}', code=1)
        with self.assertRaisesRegex(common.Refused, 'made on no parent'):
            self.commit()
        self.assertEqual(self.patches['rollback'].call_args.args[5], MADE)
        self.patches['_push'].assert_not_called()

    def test_the_shape_refused(self):
        """index.py shape refused: rolled back, files left by something else named."""
        self.patches['_shape'].return_value = (['an extra file'], '')
        with self.assertRaisesRegex(common.Refused, 'is not only chore.*\n  an extra file'):
            self.commit()
        self.assertEqual(self.said, [])
        with mock.patch.object(transition, 'status_map', side_effect=[{}, {'x': '??'}]):
            with self.assertRaises(common.Refused):
                self.commit()
        self.assertIn('something else wrote them', self.said[-1])

    def test_head_moved_before_the_push(self):
        """Undone, nothing pushed."""
        self.patches['head_moved'].side_effect = [None, None, 'developer moved']
        with self.assertRaisesRegex(common.Refused, 'its commit was undone; nothing was pushed'):
            self.commit()
        self.patches['_push'].assert_not_called()

    def test_pushed_while_the_branch_moved(self):
        """Pushed, then HEAD found moved: an attention line."""
        self.patches['head_moved'].side_effect = [None, None, None, 'moved']
        self.assertEqual(self.commit()['sha'], MADE)
        self.assertIn('moved during the push', self.said[-1])

    def test_a_refused_push(self):
        """The remote did not move: refused with git's reason, rolled back."""
        self.patches['_push'].return_value = (False, 'rejected')
        with self.assertRaisesRegex(common.Refused, r'was refused \(rejected\): rolled back'):
            self.commit()
        self.patches['rollback'].return_value = False
        with self.assertRaisesRegex(common.Refused, 'moved meanwhile'):
            self.commit()

    def test_a_push_then_no_fetch(self):
        """The fetch after a failed push fails."""
        self.patches['_push'].return_value = (False, 'rejected')
        self.patches['fetch'].side_effect = [None, common.Refused('offline')]
        with self.assertRaisesRegex(common.Refused, 'cannot be fetched: rolled back'):
            self.commit()

    def test_the_remote_moved_during_the_push(self):
        """Fast-forwarded and made again once; a second move, a remote that no longer holds it, or no fast-forward:
        refused."""
        self.patches['_push'].side_effect = [(False, 'stale'), (True, '')]
        self.git.on('rev-parse', answer=[(0, BASE, ''), (0, OTHER, ''), (0, OTHER, '')])
        self.git.on('rev-list', out=f'{MADE} {OTHER}')
        self.git.on('rev-list', '--parents', '-n', '1', MADE, answer=[(0, f'{MADE} {BASE}', ''),
                                                                      (0, f'{MADE} {OTHER}', '')])  # fmt: skip
        result = self.commit()
        self.assertTrue(result['redone'])
        self.assertIn('fast-forwarded to it', self.said[0])
        self.patches['_push'].side_effect = None
        self.patches['_push'].return_value = (False, 'stale')
        self.git.on('rev-parse', answer=[(0, BASE, ''), (0, OTHER, ''), (0, OTHER, ''), (0, fake.SHA_D, '')])
        self.git.on('rev-list', '--parents', '-n', '1', MADE, answer=[(0, f'{MADE} {BASE}', ''),
                                                                      (0, f'{MADE} {OTHER}', '')])  # fmt: skip
        with self.assertRaisesRegex(common.Refused, 'moved again during the push'):
            self.commit()
        self.git.on('rev-parse', answer=[(0, BASE, ''), (0, OTHER, '')])
        self.git.on('rev-list', '--parents', '-n', '1', MADE, out=f'{MADE} {BASE}')
        self.git.on('merge-base', code=1)
        with self.assertRaisesRegex(common.Refused, 'no longer holds developer'):
            self.commit()
        self.git.on('rev-parse', answer=[(0, BASE, ''), (1, '', '')])
        with self.assertRaisesRegex(common.Refused, 'no longer holds developer'):
            self.commit()
        self.git.on('rev-parse', answer=[(0, BASE, ''), (0, OTHER, '')])
        self.git.on('merge-base', code=0)
        self.git.on('merge', code=1)
        with self.assertRaisesRegex(common.Refused, 'could not be fast-forwarded'):
            self.commit()


if __name__ == '__main__':
    unittest.main()
