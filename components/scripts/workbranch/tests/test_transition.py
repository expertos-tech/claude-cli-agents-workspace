"""Tests of workbranch.transition: the commit of a move of the index and its push, in both layouts: the data root a
folder of the repository (FolderLayoutTest) and the data root the repository itself (RootLayoutTest). The cases: a
start, the remote or the branch moved meanwhile, and the rollbacks. The index program is the stand-in of
standins/index_store.py. Invented data only (billing-api)."""

import json
import os
import stat
import subprocess
import sys

import helpers
from helpers import git
from workbranch import common, transition


class TransitionCases:
    """The scenarios, run by each layout; DATA is the data root relative to the repository."""

    DATA = None

    def setUp(self):
        """A repository on developer with a bare origin, whose data root holds the requests sample and other in
        to-do, committed and pushed."""
        super().setUp()
        self.src, self.origin = self.repo()
        self.data = self.src if self.DATA == '.' else os.path.join(self.src, self.DATA)
        self.prefix = '' if self.DATA == '.' else self.DATA + '/'
        for name in ('sample', 'other'):
            path = os.path.join(self.data, 'requests', 'to-do', f'{name}.md')
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='utf-8') as handle:
                handle.write(f'# {name} of billing-api\n')
            self.ix('add', 'request', name, f'summary=The {name} request', 'ready=true')
        git(self.src, 'add', '-A')
        git(self.src, 'commit', '-q', '-m', 'requests')
        git(self.src, 'push', '-q', 'origin', 'developer')
        self.said = []

    def ix(self, *args, root=None):
        """Runs the index program on the data root (or root); returns its CompletedProcess."""
        return subprocess.run(
            [sys.executable, '-I', '-B', helpers.INDEX_PY, '--root', root or self.data, *helpers.INDEX_ARGS, *args],
            capture_output=True,
            text=True,
            check=False,
        )

    def status_of(self, root, name):
        """The status of request:name in the index of a data root."""
        done = self.ix('show', f'request:{name}', '--json', root=root)
        return json.loads(done.stdout)['item']['status']

    def remote_status(self, name):
        """The status of request:name in the index of origin's developer."""
        text = git(self.origin, 'show', f'developer:{self.prefix}requests/index.json')
        return next(i['status'] for i in json.loads(text)['items'] if i['name'] == name)

    def remote(self):
        """The sha of developer on origin."""
        return git(self.origin, 'rev-parse', 'developer')

    def start(self, name='sample'):
        """The operation of start: request:name moved to doing by the index program."""

        def operation(move):
            """Moves the request to doing and names the shape of its commit."""
            move.items = [f'request:{name}']
            done = self.ix('move', f'request:{name}', 'doing')
            if done.returncode != 0:
                raise common.Refused(done.stderr.strip())
            move.shape = [f'request:{name}', '--to', 'doing']

        return operation

    def in_to_do(self, name='sample'):
        """The checks of start: request:name in to-do in the remote's index."""

        def checks(copy):
            """The problems read on the copy of the remote's data root."""
            status = self.status_of(copy, name)
            return [] if status == 'to-do' else [f'request:{name} is in {status} on the remote']

        return checks

    def run_start(self, name='sample', **kwargs):
        """transition.commit of the start of request:name, the attention lines into self.said."""
        kwargs.setdefault('checks', self.in_to_do(name))
        kwargs.setdefault('index_args', helpers.INDEX_ARGS)
        return transition.commit(
            self.src,
            self.DATA,
            'developer',
            'origin',
            f'chore(requests): start {name}',
            self.start(name),
            helpers.INDEX_PY,
            say=self.said.append,
            **kwargs,
        )

    def hook_file(self, name, text):
        """Writes an executable git hook of the repository."""
        path = os.path.join(self.src, '.git', 'hooks', name)
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(text)
        os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR)

    def other_merge(self):
        """A merge commit on developer of the repository, not on origin, as another operation makes; nothing moves."""
        side = git(self.src, 'commit-tree', 'HEAD^{tree}', '-p', 'HEAD', '-m', 'feature of another session')
        return git(self.src, 'commit-tree', 'HEAD^{tree}', '-p', 'HEAD', '-p', side, '-m', 'Merge feature')

    def assert_unchanged(self, remote, head):
        """origin's developer and the repository's HEAD where they were, the request in to-do, the repository clean."""
        self.assertEqual(self.remote(), remote)
        self.assertEqual(git(self.src, 'rev-parse', 'HEAD'), head)
        self.assertEqual(self.remote_status('sample'), 'to-do')
        self.assertTrue(os.path.isfile(os.path.join(self.data, 'requests', 'to-do', 'sample.md')))
        self.assertFalse(os.path.exists(os.path.join(self.data, 'requests', 'doing')))

    def test_start_commits_the_move_and_pushes(self):
        """One commit on origin's developer: the rename and the index, the body and the marker; then a second start
        is refused by its checks."""
        before = self.remote()
        got = self.run_start(body='- in progress on the branch feat/invoice-total', agent_marker=True)
        self.assertEqual(got['sha'], self.remote())
        self.assertEqual(got['title'], 'chore(requests): start sample')
        self.assertFalse(got['redone'])
        self.assertEqual(git(self.origin, 'rev-parse', 'developer^'), before)
        changes = git(self.origin, 'diff', '--name-status', '-M100%', 'developer^', 'developer').splitlines()
        self.assertEqual(
            sorted(changes),
            [
                f'M\t{self.prefix}requests/index.json',
                f'R100\t{self.prefix}requests/to-do/sample.md\t{self.prefix}requests/doing/sample.md',
            ],
        )
        message = git(self.origin, 'log', '-1', '--format=%B', 'developer')
        self.assertTrue(message.startswith('chore(requests): start sample\n\n- in progress on the branch'))
        self.assertTrue(message.endswith('\n\n' + transition.MARKER))
        self.assertEqual(self.remote_status('sample'), 'doing')
        self.assertEqual(self.remote_status('other'), 'to-do')
        self.assertEqual(git(self.src, 'rev-parse', 'developer'), self.remote())
        self.assertEqual(git(self.src, 'status', '--porcelain'), '')
        with self.assertRaises(common.Refused) as caught:
            self.run_start()
        self.assertIn('request:sample is in doing on the remote', str(caught.exception))
        self.assertIn('nothing was committed or pushed', str(caught.exception))

    def test_no_marker_without_an_agent(self):
        """agent_marker false: the message is the title alone."""
        self.run_start()
        self.assertEqual(git(self.origin, 'log', '-1', '--format=%B', 'developer'), 'chore(requests): start sample')

    def test_nothing_to_move(self):
        """An operation that finds nothing to move: None, nothing committed or pushed."""
        before, head = self.remote(), git(self.src, 'rev-parse', 'HEAD')

        def nothing(move):
            """Finds nothing to move."""
            move.nothing = True

        got = transition.commit(
            self.src, self.DATA, 'developer', 'origin', 'chore(archive): archive', nothing, helpers.INDEX_PY
        )
        self.assertIsNone(got)
        self.assert_unchanged(before, head)

    def test_a_check_problem_refuses(self):
        """A problem of the caller's checks: refused with it, nothing changed."""
        before, head = self.remote(), git(self.src, 'rev-parse', 'HEAD')
        with self.assertRaises(common.Refused) as caught:
            self.run_start(checks=lambda copy: ['not eligible: request:sample'])
        self.assertIn('not eligible: request:sample', str(caught.exception))
        self.assert_unchanged(before, head)

    def test_the_repository_refused(self):
        """A file not committed (kept), a local commit, another branch: refused, nothing changed."""
        before, head = self.remote(), git(self.src, 'rev-parse', 'HEAD')
        loose = os.path.join(self.src, 'loose.txt')
        with open(loose, 'w', encoding='utf-8') as handle:
            handle.write('x\n')
        with self.assertRaises(common.Refused) as caught:
            self.run_start()
        self.assertIn('1 file(s) not committed in the repository', str(caught.exception))
        self.assertTrue(os.path.isfile(loose))
        self.assert_unchanged(before, head)
        os.remove(loose)
        head = self.commit(self.src, 'local.txt', 'x\n', 'chore: local')
        with self.assertRaises(common.Refused) as caught:
            self.run_start()
        self.assertIn('developer has 1 commit(s) not on origin/developer', str(caught.exception))
        self.assert_unchanged(before, head)
        git(self.src, 'switch', '-q', '-c', 'feat/elsewhere')
        with self.assertRaises(common.Refused) as caught:
            self.run_start()
        self.assertIn('the repository is on feat/elsewhere, not developer', str(caught.exception))

    def test_the_operation_refused(self):
        """The index script refuses the move: rolled back, nothing committed or pushed."""
        before, head = self.remote(), git(self.src, 'rev-parse', 'HEAD')
        with self.assertRaises(common.Refused) as caught:
            self.run_start('missing', checks=None)
        self.assertIn('was refused by the operation: rolled back', str(caught.exception))
        self.assert_unchanged(before, head)
        self.assertEqual(git(self.src, 'status', '--porcelain'), '')

    def test_a_commit_besides_the_move_is_rolled_back(self):
        """A pre-commit hook that slips another file in: refused by shape, rolled back, nothing pushed."""
        before, head = self.remote(), git(self.src, 'rev-parse', 'HEAD')
        self.hook_file('pre-commit', '#!/usr/bin/env bash\nprintf "extra\\n" >extra.txt\ngit add extra.txt\n')
        with self.assertRaises(common.Refused) as caught:
            self.run_start()
        message = str(caught.exception)
        self.assertIn('the commit is not only chore(requests): start sample: rolled back, nothing was pushed', message)
        self.assertIn('FAIL shape: extra.txt: changed by the commit, and not a file of this operation', message)
        self.assert_unchanged(before, head)
        self.assertEqual(git(self.src, 'status', '--porcelain'), '')
        self.assertFalse(os.path.exists(os.path.join(self.src, 'extra.txt')))

    def test_a_hook_that_changes_the_moved_file_is_rolled_back(self):
        """A pre-commit hook that changes and stages the file of the move: no longer a pure rename, refused by shape,
        and rolled back in the index too (the hook's bytes staged there are the operation's path): clean."""
        before, head = self.remote(), git(self.src, 'rev-parse', 'HEAD')
        moved = os.path.relpath(os.path.join(self.data, 'requests', 'doing', 'sample.md'), self.src)
        self.hook_file('pre-commit', f'#!/usr/bin/env bash\nprintf "changed\\n" >>{moved}\ngit add {moved}\n')
        with self.assertRaises(common.Refused) as caught:
            self.run_start()
        self.assertIn('is not a pure rename: its content changed', str(caught.exception))
        self.assert_unchanged(before, head)
        self.assertEqual(git(self.src, 'status', '--porcelain'), '')

    def pre_push_moving(self, always):
        """A pre-push hook that pushes another commit to origin's developer first: once, or every time."""
        other = os.path.join(self.base, 'other')
        git(self.base, 'clone', '-q', self.origin, other)
        git(other, 'switch', '-q', 'developer')
        flag = os.path.join(self.base, 'moved.flag')
        once = '' if always else f'[ -e "{flag}" ] && exit 0\n'
        self.hook_file(
            'pre-push',
            '#!/usr/bin/env bash\nunset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE\n'
            f'{once}touch "{flag}"\n'
            f'git -C "{other}" fetch -q origin\n'
            f'git -C "{other}" reset -q --hard origin/developer\n'
            f'git -C "{other}" commit -q --allow-empty -m "moved elsewhere"\n'
            f'git -C "{other}" push -q origin HEAD:refs/heads/developer\n',
        )

    def test_the_remote_moved_once_made_again(self):
        """origin's developer moved during the push: fast-forwarded, made again once, pushed on top."""
        self.pre_push_moving(always=False)
        got = self.run_start()
        self.assertTrue(got['redone'])
        self.assertIn(
            'origin/developer moved during the push: developer fast-forwarded to it; checking and committing again, '
            'once',
            self.said,
        )
        self.assertEqual(self.remote(), got['sha'])
        self.assertEqual(git(self.origin, 'log', '-1', '--format=%s', 'developer^'), 'moved elsewhere')
        self.assertEqual(self.remote_status('sample'), 'doing')
        self.assertEqual(git(self.src, 'rev-parse', 'developer'), self.remote())

    def test_the_remote_moved_twice_refused(self):
        """Moved again on the second push: refused, rolled back, nothing of the start anywhere."""
        self.pre_push_moving(always=True)
        with self.assertRaises(common.Refused) as caught:
            self.run_start()
        self.assertIn(
            'origin/developer moved again during the push: rolled back; nothing was pushed', str(caught.exception)
        )
        moved = self.remote()
        self.assertEqual(git(self.origin, 'log', '-1', '--format=%s', 'developer'), 'moved elsewhere')
        self.assertEqual(self.remote_status('sample'), 'to-do')
        self.assertEqual(git(self.src, 'rev-list', f'{moved}..HEAD'), '')
        self.assertTrue(os.path.isfile(os.path.join(self.data, 'requests', 'to-do', 'sample.md')))
        self.assertEqual(git(self.src, 'status', '--porcelain'), '')

    def test_moved_before_the_commit(self):
        """HEAD moved by another operation after the checks, or after the move was written: refused, the other
        commit kept, only the operation's files undone, a file it did not write named and kept."""
        before, dev = self.remote(), git(self.src, 'rev-parse', 'HEAD')
        x = self.other_merge()
        with self.assertRaises(common.Refused) as caught:
            self.run_start(hook=lambda m: m == 'AFTER_CHECKS' and git(self.src, 'merge', '-q', '--ff-only', x))
        self.assertIn('another operation is moving the repository', str(caught.exception))
        self.assertEqual(git(self.src, 'rev-parse', 'developer'), x)
        git(self.src, 'reset', '-q', '--hard', dev)
        notes = os.path.join(self.data, 'requests', 'to-do', 'notes-of-another.md')

        def moving(moment):
            """After the operation: developer fast-forwarded and a file of another written."""
            if moment == 'AFTER_OPERATION':
                git(self.src, 'merge', '-q', '--ff-only', x)
                with open(notes, 'w', encoding='utf-8') as handle:
                    handle.write('notes\n')

        with self.assertRaises(common.Refused) as caught:
            self.run_start(hook=moving)
        self.assertIn('rolled back; nothing was committed or pushed', str(caught.exception))
        self.assertEqual(self.remote(), before)
        self.assertEqual(git(self.src, 'rev-parse', 'developer'), x)
        self.assertTrue(any('only the files of this operation' in line for line in self.said))
        self.assertIn(f'  {self.prefix}requests/to-do/notes-of-another.md', self.said)
        self.assertTrue(os.path.isfile(os.path.join(self.data, 'requests', 'to-do', 'sample.md')))
        self.assertFalse(os.path.exists(os.path.join(self.data, 'requests', 'doing')))
        self.assertEqual(self.status_of(self.data, 'sample'), 'to-do')
        self.assertEqual(
            git(self.src, 'status', '--porcelain', '-uall'), f'?? {self.prefix}requests/to-do/notes-of-another.md'
        )

    def test_moved_at_the_commit_undoes_only_its_commit(self):
        """HEAD moved right before the commit: the commit made on the other is undone, the other kept."""
        before = self.remote()
        x = self.other_merge()
        with self.assertRaises(common.Refused) as caught:
            self.run_start(hook=lambda m: m == 'BEFORE_COMMIT' and git(self.src, 'merge', '-q', '--ff-only', x))
        message = str(caught.exception)
        self.assertIn('its commit was undone; nothing was pushed', message)
        self.assertIn(f'the commit was made on {x[:12]}, not on origin/developer', message)
        self.assertEqual(self.remote(), before)
        self.assertEqual(git(self.src, 'rev-parse', 'developer'), x)
        self.assertEqual(git(self.src, 'status', '--porcelain'), '')

    def test_the_push_sends_only_its_commit(self):
        """A commit landing on developer during the push: only the operation's commit is pushed, the other stays."""
        before = self.remote()

        def landing(moment):
            """At the push: another commit on top of developer."""
            if moment == 'AT_PUSH':
                top = git(self.src, 'commit-tree', 'HEAD^{tree}', '-p', 'HEAD', '-m', 'landed during the push')
                git(self.src, 'update-ref', 'refs/heads/developer', top)

        got = self.run_start(hook=landing)
        self.assertEqual(self.remote(), got['sha'])
        self.assertEqual(git(self.origin, 'rev-parse', 'developer^'), before)
        self.assertEqual(git(self.src, 'log', '-1', '--format=%s', 'developer'), 'landed during the push')
        self.assertTrue(any('moved during the push (another operation)' in line for line in self.said))

    def person_edits(self):
        """The person's uncommitted work, unrelated to the move: a rule file of the data root (committed and pushed
        first) and README.md edited, a new draft under the data root and a loose file outside it (beside it in the
        root layout) never added. Returns {path: bytes} of the four."""
        self.commit(self.src, f'{self.prefix}my-rules/billing.md', '# billing rules\n', 'chore: rules')
        git(self.src, 'push', '-q', 'origin', 'developer')
        edits = {
            f'{self.prefix}my-rules/billing.md': b'# billing rules\nedited by the person\n',
            'README.md': b'# billing-api\nedited by the person\n',
            f'{self.prefix}my-rules/draft.md': b'# a draft\n',
            'loose.txt': b'loose\n',
        }
        for path, text in edits.items():
            with open(os.path.join(self.src, path), 'wb') as handle:
                handle.write(text)
        return edits

    def assert_kept(self, edits):
        """Each of the person's files byte for byte as it was, still uncommitted: the edited ones modified and not
        staged, the new ones untracked."""
        status = transition.status_map(self.src)
        for path, text in edits.items():
            with open(os.path.join(self.src, path), 'rb') as handle:
                self.assertEqual(handle.read(), text, path)
            self.assertEqual(status.get(path), '??' if path.endswith(('draft.md', 'loose.txt')) else ' M', path)
        self.assertEqual(git(self.src, 'cat-file', '-p', f'HEAD:{self.prefix}my-rules/billing.md'), '# billing rules')

    def test_own_keeps_the_person_files_on_the_happy_path(self):
        """clean='own': the move is committed and pushed alone; the person's files stay as they were, uncommitted."""
        edits = self.person_edits()
        before = self.remote()
        got = self.run_start(clean='own')
        self.assertEqual(self.remote(), got['sha'])
        self.assertEqual(git(self.origin, 'rev-parse', 'developer^'), before)
        changes = git(self.origin, 'diff', '--name-status', '-M100%', 'developer^', 'developer').splitlines()
        self.assertEqual(
            sorted(changes),
            [
                f'M\t{self.prefix}requests/index.json',
                f'R100\t{self.prefix}requests/to-do/sample.md\t{self.prefix}requests/doing/sample.md',
            ],
        )
        self.assert_kept(edits)

    def test_own_names_the_files_left_uncommitted(self):
        """clean='own': each file the person left uncommitted is named once the commit is made, one line each, sorted,
        after the shape line; clean='repo' never names them (it refuses them, test_repo_refuses_the_person_files)."""
        edits = self.person_edits()
        got = self.run_start(clean='own', shape_line=True)
        self.assertEqual(
            self.said,
            [f'shape: ok {got["sha"][:12]} (request:sample)', *[f'left uncommitted: {p}' for p in sorted(edits)]],
        )
        self.assert_kept(edits)
        self.said.clear()
        told = []
        for path in edits:
            os.remove(os.path.join(self.src, path))
        git(self.src, 'checkout', '-q', '--', '.')
        self.run_start('other', clean='own', tell=told.append)
        self.assertEqual((self.said, told), ([], []))

    def test_own_keeps_the_person_files_on_a_refusal(self):
        """clean='own': a check refusal, the shape rollback and the moved-twice rollback leave the person's files."""
        edits = self.person_edits()
        before, head = self.remote(), git(self.src, 'rev-parse', 'HEAD')
        with self.assertRaises(common.Refused):
            self.run_start(clean='own', checks=lambda copy: ['not eligible: request:sample'])
        self.assert_unchanged(before, head)
        self.assert_kept(edits)
        self.hook_file('pre-commit', '#!/usr/bin/env bash\nprintf "extra\\n" >extra.txt\ngit add extra.txt\n')
        with self.assertRaises(common.Refused) as caught:
            self.run_start(clean='own')
        self.assertIn('FAIL shape: extra.txt', str(caught.exception))
        self.assert_unchanged(before, head)
        self.assert_kept(edits)
        self.assertFalse(os.path.exists(os.path.join(self.src, 'extra.txt')))
        os.remove(os.path.join(self.src, '.git', 'hooks', 'pre-commit'))
        self.pre_push_moving(always=True)
        with self.assertRaises(common.Refused) as caught:
            self.run_start(clean='own')
        self.assertIn('moved again during the push: rolled back', str(caught.exception))
        self.assertEqual(git(self.src, 'rev-list', f'{self.remote()}..HEAD'), '')
        self.assertEqual(self.remote_status('sample'), 'to-do')
        self.assertTrue(os.path.isfile(os.path.join(self.data, 'requests', 'to-do', 'sample.md')))
        self.assert_kept(edits)

    def test_own_refuses_a_dirty_index_and_keeps_it(self):
        """clean='own': an index.json edited by hand is refused before the operation, the edit kept."""
        before, head = self.remote(), git(self.src, 'rev-parse', 'HEAD')
        index = os.path.join(self.data, 'requests', 'index.json')
        with open(index, 'ab') as handle:
            handle.write(b'\n')
        with open(index, 'rb') as handle:
            edited = handle.read()
        with self.assertRaises(common.Refused) as caught:
            self.run_start(clean='own')
        self.assertIn(f'{self.prefix}requests/index.json has changes not committed', str(caught.exception))
        self.assert_unchanged(before, head)
        with open(index, 'rb') as handle:
            self.assertEqual(handle.read(), edited)

    def test_own_refuses_a_dirty_item_and_keeps_it(self):
        """clean='own': the request's own file edited by hand: refused after the operation, its move undone and the
        person's version back where it was, nothing committed."""
        before, head = self.remote(), git(self.src, 'rev-parse', 'HEAD')
        path = os.path.join(self.data, 'requests', 'to-do', 'sample.md')
        with open(path, 'ab') as handle:
            handle.write(b'edited by the person\n')
        with open(path, 'rb') as handle:
            edited = handle.read()
        with self.assertRaises(common.Refused) as caught:
            self.run_start(clean='own')
        self.assertIn('files of this move had changes not committed', str(caught.exception))
        self.assertIn(f'{self.prefix}requests/to-do/sample.md', str(caught.exception))
        self.assert_unchanged(before, head)
        with open(path, 'rb') as handle:
            self.assertEqual(handle.read(), edited)
        self.assertEqual(self.status_of(self.data, 'sample'), 'to-do')
        self.assertEqual(transition.status_map(self.src), {f'{self.prefix}requests/to-do/sample.md': ' M'})

    def test_repo_refuses_the_person_files(self):
        """clean='repo' (the default): the person's uncommitted files refuse it, and stay as they were."""
        edits = self.person_edits()
        before, head = self.remote(), git(self.src, 'rev-parse', 'HEAD')
        with self.assertRaises(common.Refused) as caught:
            self.run_start()
        self.assertIn('4 file(s) not committed in the repository', str(caught.exception))
        self.assert_unchanged(before, head)
        self.assert_kept(edits)
        with self.assertRaises(common.Usage):
            self.run_start(clean='none')

    def test_a_wrong_place_is_usage(self):
        """A data root outside the repository, or a repository that is no top: usage."""
        with self.assertRaises(common.Usage):
            transition.commit(self.src, self.base, 'developer', 'origin', 't', self.start(), helpers.INDEX_PY)
        os.makedirs(os.path.join(self.src, 'sub'), exist_ok=True)
        with self.assertRaises(common.Usage):
            transition.commit(
                os.path.join(self.src, 'sub'), '.', 'developer', 'origin', 't', self.start(), helpers.INDEX_PY
            )

    def test_on_head_commits_on_the_tip_and_never_pushes(self):
        """on='head': a local commit nobody pushed stays under the move, made on the tip of developer with no fetch;
        nothing reaches origin, and the caller gets pushed False."""
        before = self.remote()
        local = self.commit(self.src, 'notes/local.txt', 'local work\n', 'docs: local notes')
        got = self.run_start(on='head')
        self.assertFalse(got['pushed'])
        self.assertEqual(git(self.src, 'rev-parse', 'developer'), got['sha'])
        self.assertEqual(git(self.src, 'rev-parse', f'{got["sha"]}^'), local)
        self.assertEqual(self.remote(), before)
        self.assertEqual(self.remote_status('sample'), 'to-do')
        self.assertEqual(self.status_of(self.data, 'sample'), 'doing')
        with self.assertRaises(common.Usage):
            self.run_start(on='elsewhere')

    def test_edited_paths_belong_to_the_move(self):
        """edited: the request's own file changed before the move is committed with it (its shape --edited); without
        edited the same change is refused and kept."""
        path = os.path.join(self.data, 'requests', 'to-do', 'sample.md')
        with open(path, 'a', encoding='utf-8') as handle:
            handle.write('\n## Execution\n\n- merged\n')
        before, head = self.remote(), git(self.src, 'rev-parse', 'HEAD')

        def edited_start(move):
            """The start of request:sample, its shape allowing the content to change."""
            self.start()(move)
            move.shape.append('--edited')

        def run(**kwargs):
            """transition.commit of the edited start, clean='own'."""
            return transition.commit(self.src, self.DATA, 'developer', 'origin', 'chore(requests): start sample',
                                     edited_start, helpers.INDEX_PY, say=self.said.append, clean='own',
                                     **kwargs)  # fmt: skip

        with self.assertRaises(common.Refused) as caught:
            run()
        self.assertIn('files of this move had changes not committed', str(caught.exception))
        self.assertEqual((self.remote(), git(self.src, 'rev-parse', 'HEAD')), (before, head))
        got = run(edited=[f'{self.prefix}requests/to-do/sample.md'], scanner=[self.scanner()])
        self.assertEqual(self.remote(), got['sha'])
        text = git(self.origin, 'show', f'developer:{self.prefix}requests/doing/sample.md')
        self.assertTrue(text.endswith('- merged'), text)

    def test_an_edited_path_makes_the_shape_edited(self):
        """A commit that carries a path the caller edited is judged with --edited, even when the operation's shape
        lacks it: the start with its file edited passes; the shape of the operation itself is not changed."""
        path = os.path.join(self.data, 'requests', 'to-do', 'sample.md')
        with open(path, 'a', encoding='utf-8') as handle:
            handle.write('\n## Execution\n\n- merged\n')
        got = self.run_start(clean='own', edited=[f'{self.prefix}requests/to-do/sample.md'],
                             scanner=[self.scanner()], shape_line=True)  # fmt: skip
        self.assertEqual(self.remote(), got['sha'])
        self.assertIn(f'shape: ok {got["sha"][:12]} (request:sample)', self.said)
        self.assertEqual(transition.edited_shape(['request:x', '--add'], ['a'], {'a'}), ['request:x', '--add'])
        self.assertEqual(transition.edited_shape(['request:x'], ['a'], {'b'}), ['request:x'])
        self.assertEqual(transition.edited_shape(['request:x'], ['a'], {'a'}), ['request:x', '--edited'])

    def scanner(self, body=None):
        """A scanner script in the base folder (its contract: the path and a range): by default exit 1 with a line
        when the commits of the range add a line holding AKIA, else 0; returns its path."""
        path = os.path.join(self.base, 'scan.sh')
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write('#!/usr/bin/env bash\n' + (body or 'if git -C "$1" log -p $2 | grep -q "^+.*AKIA"; then '
                                                    'echo "scan: a key"; exit 1; fi; exit 0') + '\n')  # fmt: skip
        os.chmod(path, 0o755)
        return path

    def edited_run(self, text, **kwargs):
        """transition.commit of the start of request:sample, its file edited by the caller with text appended."""
        path = os.path.join(self.data, 'requests', 'to-do', 'sample.md')
        with open(path, 'a', encoding='utf-8') as handle:
            handle.write(text)

        def edited_start(move):
            """The start of request:sample, its shape allowing the content to change."""
            self.start()(move)
            move.shape.append('--edited')

        return transition.commit(self.src, self.DATA, 'developer', 'origin', 'chore(requests): start sample',
                                 edited_start, helpers.INDEX_PY, say=self.said.append,
                                 edited=[f'{self.prefix}requests/to-do/sample.md'], **kwargs)  # fmt: skip

    def assert_edit_kept(self, before, head, text):
        """Nothing committed or pushed, the request in to-do and its file as the caller left it."""
        self.assertEqual((self.remote(), git(self.src, 'rev-parse', 'HEAD')), (before, head))
        self.assertFalse(os.path.exists(os.path.join(self.data, 'requests', 'doing')))
        with open(os.path.join(self.data, 'requests', 'to-do', 'sample.md'), encoding='utf-8') as handle:
            self.assertTrue(handle.read().endswith(text))

    def test_an_edited_file_holding_a_secret_is_refused(self):
        """The edited file, scanned at the path the move gives it, holds a secret: refused naming it, the scanner's
        lines said, nothing committed, the edit kept."""
        before, head = self.remote(), git(self.src, 'rev-parse', 'HEAD')
        with self.assertRaises(common.Refused) as caught:
            self.edited_run('key AKIA0000\n', scanner=[self.scanner()])
        self.assertIn(f'{self.prefix}requests/doing/sample.md holds a secret (the scan above); nothing changed',
                      str(caught.exception))  # fmt: skip
        self.assertIn('scan: a key', self.said)
        self.assert_edit_kept(before, head, 'key AKIA0000\n')

    def test_an_edited_file_with_no_scan_is_refused(self):
        """No scanner, or one that cannot run: refused, the scan named as not run, nothing committed."""
        before, head = self.remote(), git(self.src, 'rev-parse', 'HEAD')
        for scanner, why in ((None, 'no scanner command was given'), ([self.scanner('exit 3')], 'exit 3'),
                             ([os.path.join(self.base, 'none.sh')], 'No such file')):  # fmt: skip
            with self.assertRaises(common.Refused) as caught:
                self.edited_run('', scanner=scanner)
            said = str(caught.exception)
            self.assertIn(f'the secret scan of {self.prefix}requests/doing/sample.md did not run (', said)
            self.assertIn(why, said)
            self.assert_edit_kept(before, head, '# sample of billing-api\n')

    def test_an_edited_file_changed_after_the_scan_is_refused(self):
        """The file changed between the scan and the commit: the commit undone, nothing pushed."""
        before, head = self.remote(), git(self.src, 'rev-parse', 'HEAD')
        doing = os.path.join(self.data, 'requests', 'doing', 'sample.md')

        def hook(moment):
            """Writes a secret into the moved file after the scan."""
            if moment == 'BEFORE_COMMIT':
                with open(doing, 'a', encoding='utf-8') as handle:
                    handle.write('key AKIA0000\n')

        with self.assertRaises(common.Refused) as caught:
            self.edited_run('- edited\n', scanner=[self.scanner()], hook=hook)
        self.assertIn(f'{self.prefix}requests/doing/sample.md changed between the secret scan and the commit',
                      str(caught.exception))  # fmt: skip
        self.assert_edit_kept(before, head, '- edited\n')

    def test_an_edited_file_git_ignores_is_refused(self):
        """An edited path git ignores: refused before anything is written."""
        ignored = f'{self.prefix}requests/to-do/notes.md'
        with open(os.path.join(self.src, '.git', 'info', 'exclude'), 'a', encoding='utf-8') as handle:
            handle.write(f'/{ignored}\n')
        before, head = self.remote(), git(self.src, 'rev-parse', 'HEAD')
        with self.assertRaises(common.Refused) as caught:
            transition.commit(self.src, self.DATA, 'developer', 'origin', 'chore(requests): start sample',
                              self.start(), helpers.INDEX_PY, say=self.said.append, edited=[ignored],
                              scanner=[self.scanner()])  # fmt: skip
        self.assertIn(f'{ignored} is ignored by git: a transition commit never carries it', str(caught.exception))
        self.assertEqual((self.remote(), git(self.src, 'rev-parse', 'HEAD')), (before, head))

    @staticmethod
    def judge(parent, sha, title):
        """The pending judge of the tests: a start's title names its move to doing; any other title, None."""
        if title.startswith('chore(requests): start '):
            return [f'request:{title.rsplit(" ", 1)[1]}', '--to', 'doing']
        return None

    def stopped_start(self, name='sample'):
        """A start committed on developer and never pushed, as a run stopped before its push leaves it; its sha."""
        return self.run_start(name, on='head')['sha']

    def test_a_stopped_start_is_pushed_first(self):
        """A start left unpushed: the next transition pushes it by a fast-forward, says it, then makes its own."""
        before = self.remote()
        left = self.stopped_start()
        self.assertEqual(self.remote(), before)
        got = self.run_start('other', pending=self.judge, checks=None, scanner=[self.scanner()])
        self.assertEqual(self.said, [f'pushed: chore(requests): start sample {left[:12]}'])
        self.assertEqual(self.remote(), got['sha'])
        self.assertEqual(git(self.origin, 'rev-parse', 'developer^'), left)
        self.assertEqual(git(self.origin, 'rev-parse', 'developer^^'), before)
        self.assertEqual((self.remote_status('sample'), self.remote_status('other')), ('doing', 'doing'))

    def test_another_commit_ahead_is_refused_and_named(self):
        """A commit of another kind ahead, alone or after a stopped start: refused naming it, nothing pushed."""
        before = self.remote()
        self.stopped_start()
        head = self.commit(self.src, 'local.txt', 'x\n', 'chore: local')
        with self.assertRaises(common.Refused) as caught:
            self.run_start('other', pending=self.judge, checks=None)
        said = str(caught.exception)
        self.assertIn('developer has 2 commit(s) not on origin/developer', said)
        self.assertIn(f'{head[:12]} chore: local: not a transition commit', said)
        self.assertNotIn('start sample', said)
        self.assertEqual((self.remote(), git(self.src, 'rev-parse', 'HEAD'), self.said), (before, head, []))

    def test_a_merge_ahead_is_refused_and_named(self):
        """A merge commit ahead of the remote: refused naming it, nothing pushed."""
        before = self.remote()
        merge = self.other_merge()
        git(self.src, 'merge', '-q', '--ff-only', merge)
        with self.assertRaises(common.Refused) as caught:
            self.run_start('other', pending=self.judge)
        self.assertIn(f'{merge[:12]} Merge feature: not a transition commit', str(caught.exception))
        self.assertEqual(self.remote(), before)

    def test_a_start_title_on_another_change_is_refused(self):
        """A commit titled as a start that is not that move alone: refused by the shape, named, nothing pushed."""
        before = self.remote()
        head = self.commit(self.src, f'{self.prefix}requests/to-do/sample.md', '# changed\n',
                           'chore(requests): start sample')  # fmt: skip
        with self.assertRaises(common.Refused) as caught:
            self.run_start('other', pending=self.judge, checks=None)
        self.assertIn(f'{head[:12]} chore(requests): start sample: not that transition commit alone:',
                      str(caught.exception))  # fmt: skip
        self.assertEqual(self.remote(), before)

    @staticmethod
    def judge_edited(parent, sha, title):
        """The pending judge of a start over: its title names the item, its content edited (--edited)."""
        if title.startswith('chore(requests): start over '):
            return [f'request:{title.rsplit(" ", 1)[1]}', '--edited']
        return None

    def hand_start_over(self, text):
        """A commit titled as a start over of request:sample, its file written by hand with text, never pushed; its
        sha."""
        return self.commit(self.src, f'{self.prefix}requests/to-do/sample.md', f'# sample of billing-api\n{text}',
                           'chore(requests): start over sample')  # fmt: skip

    def test_a_pending_edited_commit_holding_a_secret_is_refused(self):
        """A commit left unpushed whose shape carries a file edited by hand (--edited) holds a secret: its shape
        passes, but its scan refuses it, naming it with what the scanner printed; nothing pushed."""
        before = self.remote()
        left = self.hand_start_over('key AKIA0000\n')
        with self.assertRaises(common.Refused) as caught:
            self.run_start('other', pending=self.judge_edited, checks=None, scanner=[self.scanner()])
        said = str(caught.exception)
        self.assertIn(f'{left[:12]} chore(requests): start over sample: a secret in the commits that would leave', said)
        self.assertIn('scan: a key', said)
        self.assertEqual((self.remote(), git(self.src, 'rev-parse', 'HEAD'), self.said), (before, left, []))

    def test_a_pending_edited_commit_with_no_scan_is_refused(self):
        """The same commit with no secret: with a scanner that cannot run, refused naming it, nothing pushed; with no
        scanner, refused as any commit left with none; with the scanner, pushed first as any transition commit left."""
        before = self.remote()
        left = self.hand_start_over('- edited by hand\n')
        with self.assertRaises(common.Refused) as caught:
            self.run_start('other', pending=self.judge_edited, checks=None,
                           scanner=[self.scanner('echo broken; exit 3')])  # fmt: skip
        said = str(caught.exception)
        self.assertIn(f'{left[:12]} chore(requests): start over sample: the secret scan did not run (exit 3)', said)
        self.assertIn('broken', said)
        self.assertEqual((self.remote(), self.said), (before, []))
        self.assert_no_scanner_refused(left, 'chore(requests): start over sample', self.judge_edited)
        self.assert_pushed_first(left, 'chore(requests): start over sample', self.judge_edited)

    def assert_no_scanner_refused(self, left, title, judge):
        """With no scanner, the commit left (titled title, judged by judge) is not pushed: the transition is refused as
        before commits left were pushed first, with a line saying one is pushed first only with a scanner and a line
        naming it; nothing pushed or committed."""
        before, head = self.remote(), git(self.src, 'rev-parse', 'HEAD')
        with self.assertRaises(common.Refused) as caught:
            self.run_start('other', pending=judge, checks=None)
        said = str(caught.exception)
        self.assertIn('developer has 1 commit(s) not on origin/developer', said)
        self.assertIn('a transition commit left unpushed is pushed first only with a scanner (its secret scan), and '
                      'none is given: nothing was pushed', said)  # fmt: skip
        self.assertIn(f'{left[:12]} {title}: not scanned, not pushed', said)
        self.assertEqual((self.remote(), git(self.src, 'rev-parse', 'HEAD'), self.said), (before, head, []))

    def assert_pending_refused(self, left, title, judge):
        """With the scanner, the commit left (titled title, judged by judge), whose shape passes, is refused by its
        scan, named with what the scanner printed; nothing pushed or committed."""
        before = self.remote()
        with self.assertRaises(common.Refused) as caught:
            self.run_start('other', pending=judge, checks=None, scanner=[self.scanner()])
        said = str(caught.exception)
        self.assertIn(f'{left[:12]} {title}: a secret in the commits that would leave', said)
        self.assertIn('scan: a key', said)
        self.assertNotIn('not a transition commit', said)
        self.assertEqual((self.remote(), git(self.src, 'rev-parse', 'HEAD'), self.said), (before, left, []))

    def assert_pushed_first(self, left, title, judge):
        """With the scanner, the commit left (titled title, judged by judge) passes its scan and is pushed first,
        then the start of other is made on it."""
        got = self.run_start('other', pending=judge, checks=None, scanner=[self.scanner()])
        self.assertEqual(self.said, [f'pushed: {title} {left[:12]}'])
        self.assertEqual((git(self.origin, 'rev-parse', 'developer^'), self.remote()), (left, got['sha']))

    def test_every_pending_commit_is_scanned_whatever_its_shape(self):
        """pending_scan_problems: each commit ahead is scanned on its own, whatever its shape, one problem per commit
        the scan refuses or cannot run on; no_scanner_problems names each commit."""
        base = self.remote()
        clean = self.stopped_start()
        held = self.hand_start('other', accepted='order; key AKIA0000')
        ahead = [([base], clean, 'chore(requests): start sample'), ([clean], held, 'chore(requests): start other')]
        commits = [transition.Held(tuple(parents), sha, title, True) for parents, sha, title in ahead]
        found = transition.pending_scan_problems(self.src, commits, [self.scanner()])
        self.assertEqual(len(found), 1, found)
        self.assertIn(f'{held[:12]} chore(requests): start other: a secret in the commits that would leave', found[0])
        self.assertEqual(transition.pending_scan_problems(self.src, commits[:1], [self.scanner()]), [])
        found = transition.pending_scan_problems(self.src, commits, None)
        self.assertEqual([line.split(': ', 2)[:2] for line in found],
                         [[f'{clean[:12]} chore(requests)', 'start sample'],
                          [f'{held[:12]} chore(requests)', 'start other']])  # fmt: skip
        self.assertEqual(transition.no_scanner_problems(ahead)[1:],
                         [f'{clean[:12]} chore(requests): start sample: not scanned, not pushed',
                          f'{held[:12]} chore(requests): start other: not scanned, not pushed'])  # fmt: skip

    def hand_start(self, name='sample', **extra):
        """The start of request:name by the index, the fields extra written by hand into the history entry of its
        move, committed and never pushed; its sha."""
        done = self.ix('move', f'request:{name}', 'doing')
        self.assertEqual(done.returncode, 0, done.stderr)
        file = os.path.join(self.data, 'requests', 'index.json')
        with open(file, encoding='utf-8') as handle:
            data = json.load(handle)
        item = next(i for i in data['items'] if i['name'] == name)
        if item.get('history'):
            item['history'][-1].update(extra)
        else:
            item['history'] = [{'from': 'to-do', 'to': 'doing', **extra}]
        with open(file, 'w', encoding='utf-8') as handle:
            json.dump(data, handle, indent=2)
            handle.write('\n')
        git(self.src, 'add', '-A')
        git(self.src, 'commit', '-q', '-m', f'chore(requests): start {name}')
        return git(self.src, 'rev-parse', 'HEAD')

    def test_a_pending_pure_start_is_scanned(self):
        """A pure start left unpushed whose history entry holds a key in accepted: its shape passes, its scan refuses
        it, nothing pushed; clean, with no scanner, refused; with the scanner, pushed first."""
        before = self.remote()
        left = self.hand_start(accepted='order; key AKIA0000')
        self.assert_pending_refused(left, 'chore(requests): start sample', self.judge)
        git(self.src, 'reset', '-q', '--hard', before)
        left = self.hand_start(accepted='order')
        self.assert_no_scanner_refused(left, 'chore(requests): start sample', self.judge)
        self.assert_pushed_first(left, 'chore(requests): start sample', self.judge)

    def hand_moved_start(self, folder):
        """The start of request:sample by the index, its file then moved by hand into the folder named folder in
        doing, the path of its index entry with it, committed and never pushed; its sha."""
        done = self.ix('move', 'request:sample', 'doing')
        self.assertEqual(done.returncode, 0, done.stderr)
        file = os.path.join(self.data, 'requests', 'index.json')
        with open(file, encoding='utf-8') as handle:
            data = json.load(handle)
        item = next(i for i in data['items'] if i['name'] == 'sample')
        item['path'] = f'{item["path"].split("/")[0]}/requests/doing/{folder}/sample.md'
        with open(file, 'w', encoding='utf-8') as handle:
            json.dump(data, handle, indent=2)
            handle.write('\n')
        doing = os.path.join(self.data, 'requests', 'doing')
        os.makedirs(os.path.join(doing, folder))
        os.rename(os.path.join(doing, 'sample.md'), os.path.join(doing, folder, 'sample.md'))
        git(self.src, 'add', '-A')
        git(self.src, 'commit', '-q', '-m', 'chore(requests): start sample')
        return git(self.src, 'rev-parse', 'HEAD')

    def test_a_pending_move_to_a_path_holding_a_key_is_scanned(self):
        """A start left unpushed whose file moved to a path holding a key (its shape does not pin the path of a moved
        item): refused by its scan, nothing pushed; moved to a clean path, pushed first."""
        before = self.remote()
        left = self.hand_moved_start('AKIA0000')
        self.assert_pending_refused(left, 'chore(requests): start sample', self.judge)
        git(self.src, 'reset', '-q', '--hard', before)
        left = self.hand_moved_start('later')
        self.assert_pushed_first(left, 'chore(requests): start sample', self.judge)

    @staticmethod
    def judge_add(parent, sha, title):
        """The pending judge of an add: its title names a new item (--add); any other title, None."""
        if title.startswith('chore(requests): add '):
            return [f'request:{title.rsplit(" ", 1)[1]}', '--add']
        return None

    def hand_add(self, text):
        """The add of request:third, its file holding text, committed and never pushed; its sha."""
        path = os.path.join(self.data, 'requests', 'to-do', 'third.md')
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(f'# third of billing-api\n{text}')
        done = self.ix('add', 'request', 'third', 'ready=true')
        self.assertEqual(done.returncode, 0, done.stderr)
        git(self.src, 'add', '-A')
        git(self.src, 'commit', '-q', '-m', 'chore(requests): add third')
        return git(self.src, 'rev-parse', 'HEAD')

    def test_a_pending_add_is_scanned(self):
        """An add left unpushed whose file holds a key: refused by its scan, nothing pushed; clean, with no scanner,
        refused; with the scanner, pushed first."""
        before = self.remote()
        left = self.hand_add('key AKIA0000\n')
        self.assert_pending_refused(left, 'chore(requests): add third', self.judge_add)
        git(self.src, 'reset', '-q', '--hard', before)
        left = self.hand_add('- an invoice total\n')
        self.assert_no_scanner_refused(left, 'chore(requests): add third', self.judge_add)
        self.assert_pushed_first(left, 'chore(requests): add third', self.judge_add)

    def test_nothing_ahead_is_unchanged(self):
        """With the judge given, no scanner and nothing ahead: the transition as before, no pushed line."""
        got = self.run_start(pending=self.judge)
        self.assertEqual((self.remote(), self.said), (got['sha'], []))

    def test_shape_line_says_what_index_shape_printed(self):
        """shape_line: the line of the index program's shape is said once the commit passed it; by default it is not."""
        got = self.run_start(shape_line=True)
        self.assertEqual(self.said, [f'shape: ok {got["sha"][:12]} (request:sample)'])
        self.said.clear()
        self.run_start('other')
        self.assertEqual(self.said, [])


class FolderLayoutTest(TransitionCases, helpers.RepoCase):
    """The data root a folder of the repository it is committed in."""

    DATA = 'data'


class RootLayoutTest(TransitionCases, helpers.RepoCase):
    """The data root the repository itself."""

    DATA = '.'


class ViewCopyTest(helpers.RepoCase):
    """view_copy: a copy of the data root at a commit that keeps the root's tracking refs (the in-progress view), out
    of any git folder, its HEAD detached, the data root alone checked out. A bare origin and a clone of it, on trunk
    and the work branches feat/x and feat/y."""

    def setUp(self):
        """origin with trunk (README.md and data/requests/index.json), feat/x and feat/y; root, a clone of it."""
        super().setUp()
        origin = os.path.join(self.base, 'billing-api.git')
        source = os.path.join(self.base, 'source')
        git(self.base, 'init', '-q', '--bare', '-b', 'trunk', origin)
        git(self.base, 'init', '-q', '-b', 'trunk', source)
        self.commit(source, 'README.md', '# billing-api\n')
        self.commit(source, 'data/requests/index.json', '{"items": []}\n')
        git(source, 'remote', 'add', 'origin', origin)
        git(source, 'push', '-q', 'origin', 'trunk')
        for branch in ('feat/x', 'feat/y'):
            git(source, 'switch', '-q', '-c', branch, 'trunk')
            self.commit(source, f'data/requests/{branch.replace("/", "-")}.md', f'# {branch}\n')
            git(source, 'push', '-q', 'origin', branch)
        self.root = os.path.join(self.base, 'billing-api')
        git(self.base, 'clone', '-q', origin, self.root)
        self.tip = git(self.root, 'rev-parse', 'refs/remotes/origin/trunk')

    def copy(self, tip='', rel='data', leave=()):
        """view_copy of root at tip (default: origin/trunk) for the remote origin; its folder removed after."""
        tmp, copy = transition.view_copy(self.root, self.tip if tip == '' else tip, rel, 'origin', leave)
        self.addCleanup(subprocess.run, ['rm', '-rf', tmp], check=False)
        return tmp, copy

    def tracking(self, path):
        """{ref: sha} of the tracking refs of origin in the repository at path, origin/HEAD left out."""
        said = git(path, 'for-each-ref', '--format=%(refname) %(objectname)', 'refs/remotes/origin/')
        found = dict(line.split(' ', 1) for line in said.splitlines())
        found.pop('refs/remotes/origin/HEAD', None)
        return found

    def test_the_copy_keeps_the_tracking_refs(self):
        """The copy holds root's tracking refs as root holds them, HEAD detached at the tip, its top named as root's,
        in no git folder, the data root alone checked out, the objects shared."""
        tmp, copy = self.copy()
        self.assertEqual(copy, os.path.join(tmp, 'billing-api', 'data'))
        self.assertEqual(self.tracking(copy), self.tracking(self.root))
        self.assertEqual(sorted(self.tracking(copy)), ['refs/remotes/origin/feat/x', 'refs/remotes/origin/feat/y',
                                                       'refs/remotes/origin/trunk'])  # fmt: skip
        self.assertEqual(git(copy, 'rev-parse', 'HEAD'), self.tip)
        self.assertEqual(git(copy, 'symbolic-ref', '-q', 'HEAD', check=False), '')
        self.assertEqual(git(copy, 'rev-parse', '--show-toplevel'), os.path.join(tmp, 'billing-api'))
        self.assertFalse(tmp.startswith(os.path.join(self.root, '.git')))
        self.assertTrue(os.path.isfile(os.path.join(copy, 'requests', 'index.json')))
        self.assertFalse(os.path.exists(os.path.join(tmp, 'billing-api', 'README.md')))
        alternates = git(copy, 'rev-parse', '--path-format=absolute', '--git-path', 'objects/info/alternates')
        with open(alternates, encoding='utf-8') as handle:
            self.assertEqual(handle.read().strip(), os.path.join(self.root, '.git', 'objects'))

    def test_the_branches_left_out(self):
        """leave: the tracking refs of those branches are not in the copy, the others are."""
        _, copy = self.copy(leave=('feat/x',))
        self.assertEqual(sorted(self.tracking(copy)), ['refs/remotes/origin/feat/y', 'refs/remotes/origin/trunk'])

    def test_a_tip_of_a_work_branch(self):
        """At the tip of feat/x: its files checked out, every tracking ref kept."""
        _, copy = self.copy(git(self.root, 'rev-parse', 'refs/remotes/origin/feat/x'))
        self.assertTrue(os.path.isfile(os.path.join(copy, 'requests', 'feat-x.md')))
        self.assertEqual(len(self.tracking(copy)), 3)

    def test_the_data_root_the_repository_itself(self):
        """rel '.': the copy's top is the data root, every file of the tip checked out."""
        tmp, copy = self.copy(rel='.')
        self.assertEqual(copy, os.path.join(tmp, 'billing-api'))
        self.assertTrue(os.path.isfile(os.path.join(copy, 'README.md')))

    def test_no_tip_or_no_data_root(self):
        """No tip, or a tip with no data root there: no copy, the folder given to remove."""
        for tip, rel in ((None, 'data'), (self.tip, 'missing')):
            with self.subTest(tip=tip, rel=rel):
                tmp, copy = self.copy(tip, rel)
                self.assertIsNone(copy)
                self.assertTrue(os.path.isdir(tmp))

    def test_a_repository_with_no_tracking_refs(self):
        """A repository that knows no branch of the remote: the copy is made, with no tracking ref."""
        git(self.root, 'remote', 'remove', 'origin')
        _, copy = self.copy()
        self.assertEqual(self.tracking(copy), {})
        self.assertEqual(git(copy, 'rev-parse', 'HEAD'), self.tip)
