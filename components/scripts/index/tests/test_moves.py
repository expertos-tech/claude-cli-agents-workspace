"""Tests of index/moves.py through the entry: archive and drop, their output and exit codes."""

import os
import shutil
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures'))
import support


class MovesTest(support.Case):
    """archive and drop."""

    def seed_final(self):
        """Requests in main, dropped and dev, plans in promoted and planning."""
        self.place('request:a', 'main')
        self.place('request:b', 'dropped')
        self.place('request:c', 'dev')
        self.place('plan:p', 'promoted')
        self.place('plan:q')

    def test_archive(self):
        """archive: every item of a kind with an archive rule in a final status moves to the archive status, its file
        with it; the counts line."""
        self.seed_final()
        out = self.ok_more('archive')
        self.assertEqual(out.splitlines(), [
            'moved: plan:p promoted -> archived (data/archive/plans/p.md)',
            'moved: request:a main -> archived (data/archive/requests/a.md)',
            'moved: request:b dropped -> archived (data/archive/requests/b.md)',
            'archived: request 2, plan 1'])  # fmt: skip
        self.assertEqual(self.ok_more('list', '--status', 'archived'),
                         'request:a archived\nrequest:b archived\nplan:p archived\n')  # fmt: skip
        self.assertEqual(self.ok('check', config=support.MORE), 'check: ok data\n')
        self.assertEqual(self.ok_more('archive'), 'archived: request 0, plan 0\n')

    def test_archive_one_kind_and_dry_run(self):
        """archive --plans: plans only; --dry-run: nothing written."""
        self.seed_final()
        before = self.read_index()
        out = self.ok_more('archive', '--requests', '--dry-run')
        self.assertTrue(out.endswith('would be archived: request 2\n'), out)
        self.assertEqual(self.read_index(), before)
        self.assertEqual(self.ok_more('archive', '--plans').splitlines()[-1], 'archived: plan 1')
        self.assertEqual(self.ok_more('list', '--kind', 'request', '--status', 'archived'), '')

    def test_archive_days(self):
        """archive --days: only the items whose file git added at its path more than n days before --today."""
        self.place('request:a', 'main')
        self.commit_at('chore: a in main', '2026-01-01T12:00:00Z')
        self.place('request:b', 'main')
        self.commit_at('chore: b in main', '2026-01-20T12:00:00Z')
        self.place('request:c', 'main')
        out = self.ok_more('archive', '--days', '10', '--today', '2026-01-25')
        self.assertEqual(out.splitlines(), ['moved: request:a main -> archived (data/archive/requests/a.md)',
                                            'archived: request 1, plan 0'])  # fmt: skip
        self.assertEqual(self.ok_more('archive', '--days', '2', '--today', '2026-01-25').splitlines()[-1],
                         'archived: request 1, plan 0')  # fmt: skip

    def commit_at(self, message, when):
        """Commits everything with the author and committer dates given."""
        os.environ['GIT_COMMITTER_DATE'] = os.environ['GIT_AUTHOR_DATE'] = when
        try:
            self.commit(message)
        finally:
            del os.environ['GIT_COMMITTER_DATE'], os.environ['GIT_AUTHOR_DATE']

    def test_archive_errors(self):
        """A kind with no archive rule, days not a number, --today alone, a date that is none, --days outside git:
        exit 2."""
        self.fails(2, 'unknown option of archive: --tasks', 'archive', '--tasks')
        self.fails(2, 'a whole number of days', 'archive', '--days', 'ten')
        self.fails(2, 'archive --today goes with --days', 'archive', '--today', '2026-01-25')
        self.fails(2, 'not a date yyyy-mm-dd', 'archive', '--days', '1', '--today', '25/01/2026')
        outside = os.path.join(self.base, 'loose', 'data')
        shutil.copytree(self.data, outside)
        # The throwaway folders may sit inside a git work tree (the folder the runner is given): git stops above loose/.
        ceilings = os.environ['GIT_CEILING_DIRECTORIES']
        os.environ['GIT_CEILING_DIRECTORIES'] = os.path.dirname(outside)
        try:
            self.fails(2, 'the data root is in no git repository', 'archive', '--days', '1', root=outside)
        finally:
            os.environ['GIT_CEILING_DIRECTORIES'] = ceilings

    def test_archive_kind_without_rule(self):
        """archive of a kind the configuration gives no archive rule: exit 2."""
        done = self.run_index('archive', '--requests')
        self.assertEqual((done.returncode, done.stdout), (2, ''))
        self.assertIn('the configuration has no archive for request', done.stderr)

    def test_drop(self):
        """drop: moves to the drop status, the reason and who kept in the history entry when given."""
        self.place('request:a', ready='true')
        self.place('plan:p')
        self.assertEqual(self.ok_more('drop', 'request:a', '--reason', 'replaced by b', '--by', 'owner'),
                         'moved: request:a to-do -> dropped (data/requests/dropped/a.md)\n')  # fmt: skip
        self.assertEqual(self.item('request:a')['history'],
                         [{'from': 'to-do', 'to': 'dropped', 'by': 'owner', 'reason': 'replaced by b'}])  # fmt: skip
        self.ok_more('drop', 'plan:p')
        self.assertEqual(self.item('plan:p')['history'], [{'from': 'planning', 'to': 'dropped'}])
        self.fails(1, 'request:a is in dropped already', 'drop', 'request:a')
        self.fails(2, 'no request:none in the index', 'drop', 'request:none')
        self.fails(2, 'drop --reason needs a value', 'drop', 'request:a', '--reason')
        done = self.run_index('drop', 'request:a')
        self.assertEqual(done.returncode, 2)
        self.assertIn('the configuration has no drop for request', done.stderr)

    def test_drop_dry_run(self):
        """drop --dry-run writes nothing."""
        self.place('request:a')
        before = self.read_index()
        self.assertEqual(self.ok_more('--dry-run', 'drop', 'request:a'),
                         'would be moved: request:a to-do -> dropped (data/requests/dropped/a.md)\n')  # fmt: skip
        self.assertEqual(self.read_index(), before)

    def test_drop_by_moves_the_references(self):
        """drop --by d: b's after [a required] becomes [d required], c's notWith [a] becomes [d], one line each; an
        item naming both a and d keeps one entry for d, the stronger; the substitute only loses its own reference to
        a; an item of another kind keeps the kind in its key."""
        self.place('request:a', ready='true')
        self.place('request:d', ready='true', after='{"a": "suggested", "x": "required"}')
        self.place('request:b', ready='true', after='{"a": "required", "x": "suggested"}')
        self.place('request:c', ready='true', notWith='{"a": "suggested"}')
        self.place('request:e', ready='true', after='{"request:a": "required", "d": "suggested"}')
        self.place('plan:p', after='{"request:a": "suggested"}')
        out = self.ok_more('drop', 'request:a', '--by', 'd')
        self.assertEqual(out.splitlines(), [
            'moved: request:a to-do -> dropped (data/requests/dropped/a.md)',
            'moved: plan:p after request:a -> request:d',
            'moved: request:b after a -> d',
            'moved: request:c notWith a -> d',
            'moved: request:d after a -> none (the substitute itself)',
            'moved: request:e after request:a -> d'])  # fmt: skip
        self.assertEqual(self.item('request:b')['after'], {'d': 'required', 'x': 'suggested'})
        self.assertEqual(self.item('request:c')['notWith'], {'d': 'suggested'})
        self.assertEqual(self.item('request:d')['after'], {'x': 'required'})
        self.assertEqual(self.item('request:e')['after'], {'d': 'required'})
        self.assertEqual(self.item('plan:p')['after'], {'request:d': 'suggested'})
        self.assertEqual(self.item('request:a')['history'], [{'from': 'to-do', 'to': 'dropped', 'by': 'd'}])

    def test_drop_without_by_keeps_the_references(self):
        """drop with no --by: the references stay as they were, as before."""
        self.place('request:a', ready='true')
        self.place('request:b', ready='true', after='{"a": "required"}')
        self.place('request:c', ready='true', notWith='{"a": "required"}')
        self.assertEqual(self.ok_more('drop', 'request:a', '--reason', 'gone'),
                         'moved: request:a to-do -> dropped (data/requests/dropped/a.md)\n')  # fmt: skip
        self.assertEqual(self.item('request:b')['after'], {'a': 'required'})
        self.assertEqual(self.item('request:c')['notWith'], {'a': 'required'})

    def test_drop_by_dry_run_and_errors(self):
        """drop --by --dry-run says what would move and writes nothing; --by the item itself or no item: exit 2,
        nothing moved."""
        self.place('request:a', ready='true')
        self.place('request:b', ready='true', after='{"a": "required"}')
        before = self.read_index()
        self.assertEqual(self.ok_more('--dry-run', 'drop', 'request:a', '--by', 'd').splitlines(), [
            'would be moved: request:a to-do -> dropped (data/requests/dropped/a.md)',
            'would be moved: request:b after a -> d'])  # fmt: skip
        self.assertEqual(self.read_index(), before)
        self.fails(2, 'request:a cannot be its own substitute', 'drop', 'request:a', '--by', 'a')
        self.fails(2, 'not an item: request:not an item', 'drop', 'request:a', '--by', 'not an item')
        self.assertEqual(self.read_index(), before)


if __name__ == '__main__':
    unittest.main()
