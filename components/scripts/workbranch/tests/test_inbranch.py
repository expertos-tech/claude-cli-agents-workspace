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
    """resolve_items: a merge stopped only on the files of items of a collection whose index.json the driver merges
    (DRIVER, declared in .gitattributes) is completed by the index paths: an item at different paths on the two sides
    kept where the merged index names it, its other copies gone, the merge committed; the same path on both sides (a
    content conflict), a path of a collection no driver merges, or an index.json left unmerged stops it."""

    DRIVER = 'json-index'

    def setUp(self):
        """The repository of InBranchCase, with .gitattributes declaring DRIVER for the indexes, committed on feat/x;
        stopped: the first line of the reason a merge stays stopped."""
        super().setUp()
        self.declare()
        self.stopped = (f'the merge in {self.path} stays stopped: paths left unmerged that are no file of an item of a '
                        'merged index:')  # fmt: skip

    def declare(self):
        """Commits on the branch checked out the .gitattributes that declares DRIVER for data/*/index.json."""
        with open(os.path.join(self.path, '.gitattributes'), 'w', encoding='utf-8') as handle:
            handle.write(f'data/*/index.json merge={self.DRIVER}\n')
        git(self.path, 'add', '.gitattributes')
        git(self.path, 'commit', '-q', '-m', 'chore: the driver of the indexes')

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

    def moved_two_ways(self):
        """sample started on feat/x (doing) and moved to dev on trunk; the merge of trunk stopped."""
        self.start()
        git(self.path, 'switch', '-q', 'trunk')
        self.index('move', 'request:sample', 'dev')
        git(self.path, 'add', '-A')
        git(self.path, 'commit', '-q', '-m', 'chore(requests): merged sample elsewhere')
        git(self.path, 'switch', '-q', 'feat/x')
        self.assertNotEqual(common.git(self.path, 'merge', '-q', '-m', 'Merge trunk', 'trunk', check=False).returncode,
                            0)  # fmt: skip

    def resolve(self, message='Merge trunk into feat/x'):
        """resolve_items on the data root data, with DRIVER."""
        return inbranch.resolve_items(self.path, 'data', helpers.INDEX_PY, message, helpers.INDEX_ARGS,
                                      merged_by=self.DRIVER)  # fmt: skip

    def edit(self, branch, text, file='to-do'):
        """Writes text into sample's file in the folder file and commits it on branch."""
        git(self.path, 'switch', '-q', branch)
        with open(os.path.join(self.data, 'requests', file, 'sample.md'), 'w', encoding='utf-8') as handle:
            handle.write(text)
        git(self.path, 'commit', '-q', '-am', f'docs: {branch}')

    def test_a_request_moved_two_ways(self):
        """doing here, dev on trunk, dev in the merged index: the file kept from trunk, in dev alone, the merge
        committed with the message given; the item kept returned, THEIRS."""
        self.moved_two_ways()
        self.merged_index('dev')
        done, why, kept = self.resolve()
        self.assertTrue(done, why)
        self.assertEqual(kept, [('request:sample', inbranch.THEIRS, 'data/requests/dev/sample.md')])
        self.assertEqual(
            git(self.path, 'ls-files', 'data/requests').split(),
            ['data/requests/dev/sample.md', 'data/requests/index.json'],
        )
        self.assertEqual(len(git(self.path, 'log', '-1', '--format=%P').split()), 2)
        self.assertEqual(git(self.path, 'log', '-1', '--format=%s'), 'Merge trunk into feat/x')
        self.assertEqual(git(self.path, 'status', '--porcelain'), '')

    def test_kept_as_this_branch_has_it(self):
        """The merged index naming the branch's path (doing): the file kept from the branch, dev gone; OURS."""
        self.moved_two_ways()
        self.merged_index('doing')
        done, why, kept = self.resolve()
        self.assertTrue(done, why)
        self.assertEqual(kept, [('request:sample', inbranch.OURS, 'data/requests/doing/sample.md')])
        self.assertEqual(
            git(self.path, 'ls-files', 'data/requests').split(),
            ['data/requests/doing/sample.md', 'data/requests/index.json'],
        )

    def test_moved_on_one_side_edited_on_the_other_keeps_theirs(self):
        """sample edited here in to-do and moved to doing with another text on trunk: the merged index (trunk's, the
        branch never changed it) names doing, so the file is trunk's, the edit of the branch not kept, to-do gone."""
        self.edit('feat/x', '# sample of billing-api\n\nThe text of the branch.\n')
        git(self.path, 'switch', '-q', 'trunk')
        self.index('move', 'request:sample', 'doing', '--start-anyway')
        with open(os.path.join(self.data, 'requests', 'doing', 'sample.md'), 'w', encoding='utf-8') as handle:
            handle.write('# sample of billing-api\n\nThe text of trunk.\n')
        git(self.path, 'add', '-A')
        git(self.path, 'commit', '-q', '-m', 'chore(requests): start sample on trunk')
        git(self.path, 'switch', '-q', 'feat/x')
        self.assertNotEqual(common.git(self.path, 'merge', '-q', '-m', 'Merge trunk', 'trunk', check=False).returncode,
                            0)  # fmt: skip
        done, why, kept = self.resolve()
        self.assertTrue(done, why)
        self.assertEqual(kept, [('request:sample', inbranch.THEIRS, 'data/requests/doing/sample.md')])
        self.assertEqual(git(self.path, 'show', 'HEAD:data/requests/doing/sample.md'),
                         '# sample of billing-api\n\nThe text of trunk.')  # fmt: skip
        self.assertNotIn('data/requests/to-do/sample.md', git(self.path, 'ls-files', 'data/requests'))
        self.assertEqual(git(self.path, 'status', '--porcelain'), '')

    def test_same_path_both_sides_is_a_content_conflict(self):
        """The same file changed on both sides, the index the same: nothing resolved, the merge left as it is, its
        path named."""
        self.edit('feat/x', 'ours\n')
        self.edit('trunk', 'theirs\n')
        git(self.path, 'switch', '-q', 'feat/x')
        common.git(self.path, 'merge', '-q', '-m', 'Merge trunk', 'trunk', check=False)
        done, why, kept = self.resolve('Merge trunk')
        self.assertEqual((done, kept), (False, []))
        self.assertEqual(why, f'{self.stopped}\n  data/requests/to-do/sample.md (a content conflict of the file, not a '
                              'move: resolve it by hand)')  # fmt: skip
        self.assertNotEqual(git(self.path, 'ls-files', '-u'), '')
        self.assertTrue(os.path.exists(os.path.join(self.path, '.git', 'MERGE_HEAD')))

    def test_a_collection_no_driver_merges_stays(self):
        """With no driver given (or one .gitattributes does not declare), a file of an item is no file the command
        completes: "(not the file of an item of an index)", the merge as it is."""
        self.moved_two_ways()
        self.merged_index('dev')
        for merged_by in (None, 'another-driver'):
            with self.subTest(merged_by=merged_by):
                done, why, kept = inbranch.resolve_items(self.path, 'data', helpers.INDEX_PY, 'Merge trunk',
                                                         helpers.INDEX_ARGS, merged_by=merged_by)  # fmt: skip
                self.assertEqual((done, kept), (False, []))
                self.assertTrue(why.startswith(f'{self.stopped}\n  '), why)
                self.assertIn('\n  data/requests/doing/sample.md (not the file of an item of an index)', why)
                self.assertNotEqual(git(self.path, 'ls-files', '-u'), '')

    def test_unmerged_index_json_stops(self):
        """An index.json still unmerged (no driver merged it) is no file of an item: named, the merge as it is."""
        self.moved_two_ways()
        done, why, kept = self.resolve()
        self.assertEqual((done, kept), (False, []))
        self.assertIn('\n  data/requests/index.json (not the file of an item of an index)', why)
        self.assertIn('data/requests/index.json', git(self.path, 'ls-files', '-u'))

    def test_nothing_in_conflict(self):
        """No merge stopped: nothing to complete, said."""
        self.assertEqual(self.resolve(), (False, f'the merge in {self.path} has no conflict left to resolve', []))

    def test_resolved_lines_name_each_item(self):
        """One line per item kept, by its side, the commit merged in named as given."""
        kept = [('request:sample', inbranch.THEIRS, 'data/requests/dev/sample.md'),
                ('request:other', inbranch.OURS, 'data/requests/doing/other.md'),
                ('plan:idea', inbranch.MERGE, 'data/plans/planning/idea.md')]  # fmt: skip
        self.assertEqual(inbranch.resolved_lines(kept, 'developer'), [
            'resolved: request:sample kept as developer has it: data/requests/dev/sample.md',
            'resolved: request:other kept as this branch has it: data/requests/doing/other.md',
            'resolved: plan:idea kept as the merge left it: data/plans/planning/idea.md',
        ])  # fmt: skip
