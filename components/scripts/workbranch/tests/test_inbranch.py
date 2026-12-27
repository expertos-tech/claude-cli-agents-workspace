"""Tests of workbranch/inbranch.py: a move of the index as a commit of a work branch, and a merge of the base finished
on the files of moved items. Throwaway repositories with no remote, on branches of their own (trunk, feat/x).
Invented data only (billing-api)."""

import json
import os

import helpers
from helpers import git
from workbranch import common, inbranch, requests

STATUSES = requests.Statuses.of({'requests': 'requests', 'to_do': 'to-do', 'doing': 'doing', 'delivered': 'dev'})


class InBranchCase(helpers.RepoCase):
    """A repository on trunk holding the data root data/ with sample in to-do, then the branch feat/x."""

    def setUp(self):
        """Builds the repository."""
        super().setUp()
        self.path = os.path.join(self.base, 'billing-api')
        git(self.base, 'init', '-q', '-b', 'trunk', self.path)
        self.data = os.path.join(self.path, 'data')
        file = os.path.join(self.data, 'requests', 'to-do', 'sample.md')
        os.makedirs(os.path.dirname(file))
        with open(file, 'w', encoding='utf-8') as handle:
            handle.write('# sample of billing-api\n')
        self.index('add', 'request', 'sample', 'ready=true')
        git(self.path, 'add', '-A')
        git(self.path, 'commit', '-q', '-m', 'chore: the requests')
        git(self.path, 'switch', '-q', '-c', 'feat/x')

    def index(self, *args):
        """Runs the index program on the data root; asserts exit 0."""
        done = helpers.index(self.data, *args)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

    def start(self, checks=None):
        """inbranch.commit of the start of sample on feat/x."""
        operation = requests.move_operation(helpers.INDEX_PY, self.data, 'request:sample', 'doing', helpers.INDEX_ARGS)
        title = 'chore(requests): start sample'
        return inbranch.commit(self.path, 'data', 'feat/x', title, operation, helpers.INDEX_PY, body='- in progress',
                               checks=checks, index_args=helpers.INDEX_ARGS)  # fmt: skip


class CommitTest(InBranchCase):
    """commit: the move alone, checked by shape before HEAD moves; refused with every reason, nothing written."""

    def test_the_move_is_one_commit(self):
        """One commit on HEAD holding the rename and the index; the shape line returned."""
        before = git(self.path, 'rev-parse', 'HEAD')
        done = self.start()
        self.assertEqual(git(self.path, 'rev-parse', 'HEAD^'), before)
        self.assertEqual(done['sha'], git(self.path, 'rev-parse', 'HEAD'))
        self.assertIn('shape: ok', done['said'])
        self.assertEqual(git(self.path, 'log', '-1', '--format=%B'), 'chore(requests): start sample\n\n- in progress')
        self.assertEqual(git(self.path, 'status', '--porcelain'), '')
        self.assertTrue(os.path.isfile(os.path.join(self.data, 'requests', 'doing', 'sample.md')))

    def test_the_files_of_the_move_not_committed_and_the_checks_refuse(self):
        """An index.json not committed and a check that fails: each named, nothing committed or written; a file not
        committed elsewhere stays as it is, out of the commit."""
        index = os.path.join(self.data, 'requests', 'index.json')
        with open(index, encoding='utf-8') as handle:
            kept = handle.read()
        with open(index, 'a', encoding='utf-8') as handle:
            handle.write('\n')
        before = git(self.path, 'rev-parse', 'HEAD')
        with self.assertRaises(common.Refused) as caught:
            self.start()
        self.assertIn('data/requests/index.json has changes not committed', str(caught.exception))
        with open(index, 'w', encoding='utf-8') as handle:
            handle.write(kept)
        with self.assertRaises(common.Refused) as caught:
            self.start(checks=lambda copy: ['not today'])
        self.assertIn('not today', str(caught.exception))
        self.assertEqual(git(self.path, 'rev-parse', 'HEAD'), before)
        self.assertEqual(git(self.path, 'status', '--porcelain'), '')
        with open(os.path.join(self.path, 'notes.txt'), 'w', encoding='utf-8') as handle:
            handle.write('x\n')
        git(self.path, 'add', 'notes.txt')
        self.start()
        self.assertEqual(git(self.path, 'status', '--porcelain'), 'A  notes.txt')
        self.assertNotIn('notes.txt', git(self.path, 'show', '--name-only', '--format=', 'HEAD'))

    def test_a_place_names_the_clone(self):
        """place given (the path as shown, the command to run again): an index.json with changes not committed refuses
        in one line naming the clone, its status line and the command; nothing committed."""
        index = os.path.join(self.data, 'requests', 'index.json')
        with open(index, 'a', encoding='utf-8') as handle:
            handle.write('\n')
        before = git(self.path, 'rev-parse', 'HEAD')
        operation = requests.move_operation(helpers.INDEX_PY, self.data, 'request:sample', 'doing', helpers.INDEX_ARGS)
        with self.assertRaises(common.Refused) as caught:
            inbranch.commit(self.path, 'data', 'feat/x', 'chore(requests): start sample', operation, helpers.INDEX_PY,
                            index_args=helpers.INDEX_ARGS, place=('../works/x/billing-api', 'drop'))  # fmt: skip
        self.assertIn(
            'the clone ../works/x/billing-api has changes not committed in what the commit would hold ( M '
            'data/requests/index.json): commit or restore them, then drop again',
            str(caught.exception),
        )
        self.assertNotIn('another session', str(caught.exception))
        self.assertEqual(git(self.path, 'rev-parse', 'HEAD'), before)
        self.assertEqual(git(self.path, 'status', '--porcelain'), 'M data/requests/index.json')

    def test_a_move_its_shape_refuses_is_put_back(self):
        """An operation that writes more than its shape names: the probe refused, HEAD unmoved, the files back."""

        def operation(move):
            """The start, and a stray file in the data root."""
            requests.move_operation(helpers.INDEX_PY, self.data, 'request:sample', 'doing', helpers.INDEX_ARGS)(move)
            with open(os.path.join(self.data, 'stray.txt'), 'w', encoding='utf-8') as handle:
                handle.write('x\n')

        before = git(self.path, 'rev-parse', 'HEAD')
        with self.assertRaises(common.Refused) as caught:
            inbranch.commit(self.path, 'data', 'feat/x', 'chore(requests): start sample', operation, helpers.INDEX_PY,
                            index_args=helpers.INDEX_ARGS)  # fmt: skip
        self.assertIn('not only that move', str(caught.exception))
        self.assertEqual(git(self.path, 'rev-parse', 'HEAD'), before)
        self.assertEqual(git(self.path, 'status', '--porcelain'), '')

    def test_another_branch_checked_out_refuses(self):
        """HEAD on another branch: refused naming it."""
        git(self.path, 'switch', '-q', 'trunk')
        with self.assertRaises(common.Refused) as caught:
            self.start()
        self.assertIn('is on trunk, not feat/x', str(caught.exception))


class ResolveTest(InBranchCase):
    """resolve_items: the file of an item moved two ways goes where the merged index names it; a content conflict
    stays."""

    def merged_index(self, status):
        """Writes the index as the driver would have merged it, sample in status, and stages it."""
        file = os.path.join(self.data, 'requests', 'index.json')
        found = json.loads(git(self.path, 'show', 'trunk:data/requests/index.json'))
        item = next(i for i in found['items'] if i['name'] == 'sample')
        item.update(status=status, path=f'data/requests/{status}/sample.md')
        with open(file, 'w', encoding='utf-8') as handle:
            json.dump(found, handle, indent=2)
            handle.write('\n')
        git(self.path, 'add', 'data/requests/index.json')

    def test_a_request_moved_two_ways(self):
        """doing here, dev on trunk: the merge stops; resolved, the file is in dev alone and the merge committed."""
        self.start()
        git(self.path, 'switch', '-q', 'trunk')
        self.index('move', 'request:sample', 'dev')
        git(self.path, 'add', '-A')
        git(self.path, 'commit', '-q', '-m', 'chore(requests): merged sample elsewhere')
        git(self.path, 'switch', '-q', 'feat/x')
        self.assertNotEqual(common.git(self.path, 'merge', '-q', '-m', 'Merge trunk', 'trunk', check=False).returncode,
                            0)  # fmt: skip
        self.merged_index('dev')
        done, why = inbranch.resolve_items(self.path, 'data', helpers.INDEX_PY, 'Merge trunk into feat/x',
                                           helpers.INDEX_ARGS)  # fmt: skip
        self.assertTrue(done, why)
        self.assertEqual(
            git(self.path, 'ls-files', 'data/requests').split(),
            ['data/requests/dev/sample.md', 'data/requests/index.json'],
        )
        self.assertEqual(len(git(self.path, 'log', '-1', '--format=%P').split()), 2)
        self.assertEqual(git(self.path, 'status', '--porcelain'), '')

    def test_a_content_conflict_stays(self):
        """The same file changed on both sides: nothing resolved, the merge left as it is."""
        file = os.path.join(self.data, 'requests', 'to-do', 'sample.md')
        for branch, text in (('feat/x', 'ours\n'), ('trunk', 'theirs\n')):
            git(self.path, 'switch', '-q', branch)
            with open(file, 'w', encoding='utf-8') as handle:
                handle.write(text)
            git(self.path, 'commit', '-q', '-am', f'docs: {branch}')
        git(self.path, 'switch', '-q', 'feat/x')
        common.git(self.path, 'merge', '-q', '-m', 'Merge trunk', 'trunk', check=False)
        done, why = inbranch.resolve_items(self.path, 'data', helpers.INDEX_PY, 'Merge trunk', helpers.INDEX_ARGS)
        self.assertFalse(done)
        self.assertIn('a content conflict', why)
        self.assertNotEqual(git(self.path, 'ls-files', '-u'), '')
