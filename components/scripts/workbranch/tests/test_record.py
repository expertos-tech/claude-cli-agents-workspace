"""Tests of workbranch.record: the record of a work branch in its path's own git configuration."""

import os

import helpers
from helpers import git
from workbranch import common, record


class RecordTest(helpers.RepoCase):
    """branch_of, read and write on a work branch path (its one local branch, or the one recording a base among
    several), and the refusals."""

    def work_path(self):
        """A path holding only the work branch feat/invoice-total, cloned from a fresh source."""
        source, _ = self.repo()
        path = os.path.join(self.base, 'work')
        git(self.base, 'clone', '-q', source, path)
        git(path, 'switch', '-q', '-c', 'feat/invoice-total')
        for name in git(path, 'for-each-ref', '--format=%(refname:short)', 'refs/heads').splitlines():
            if name != 'feat/invoice-total':
                git(path, 'branch', '-q', '-D', name)
        return path

    def test_branch_of_one_local_branch(self):
        """The one local branch is the work branch."""
        self.assertEqual(record.branch_of(self.work_path()), 'feat/invoice-total')

    def test_branch_of_refuses_two_branches_with_no_record(self):
        """Two local branches, neither recording a base: no work branch path."""
        path = self.work_path()
        git(path, 'branch', 'feat/other')
        with self.assertRaises(record.NotAWorkBranch) as caught:
            record.branch_of(path)
        self.assertIn('no local branch records a base', str(caught.exception))

    def test_branch_of_the_recorded_branch_among_others(self):
        """Side branches made in the path (merged into the work) are allowed: the work branch is the one recording a
        base, whichever is checked out."""
        path = self.work_path()
        record.write(path, base='developer')
        git(path, 'switch', '-q', '-c', 'side')
        git(path, 'branch', 'feat/other.v2')
        self.assertEqual(record.branch_of(path), 'feat/invoice-total')
        self.assertEqual(record.read(path)['base'], 'developer')

    def test_branch_of_refuses_two_recorded_branches(self):
        """Two local branches recording a base: no work branch path, both named."""
        path = self.work_path()
        record.write(path, base='developer')
        git(path, 'switch', '-q', '-c', 'feat/other')
        git(path, 'config', '--local', 'branch.feat/other.base', 'developer')
        with self.assertRaises(record.NotAWorkBranch) as caught:
            record.branch_of(path)
        self.assertIn('feat/invoice-total, feat/other', str(caught.exception))

    def test_branch_of_ignores_the_record_of_a_branch_gone(self):
        """A record left by a deleted branch counts for nothing: the one local branch is the work branch."""
        path = self.work_path()
        git(path, 'config', '--local', 'branch.feat/gone.base', 'developer')
        self.assertEqual(record.branch_of(path), 'feat/invoice-total')

    def test_branch_of_refuses_a_folder_with_no_repository(self):
        """A plain folder is no work branch path."""
        with self.assertRaises(record.NotAWorkBranch):
            record.branch_of(self.base)

    def test_write_then_read(self):
        """Every key written is read back, the JSON ones decoded, in branch.<name>.* of the path's own config."""
        path = self.work_path()
        record.write(
            path,
            base='developer',
            pushed='abc123',
            session='s-1',
            leave=['env-files', 'secrets'],
            scanner=['scan'],
            source='/srv/acme/billing-api',
        )
        got = record.read(path)
        self.assertEqual(got['branch'], 'feat/invoice-total')
        self.assertEqual(got['base'], 'developer')
        self.assertEqual(got['pushed'], 'abc123')
        self.assertEqual(got['session'], 's-1')
        self.assertEqual(got['leave'], ['env-files', 'secrets'])
        self.assertEqual(got['scanner'], ['scan'])
        self.assertIsNone(got['kind'])
        self.assertEqual(got['source'], '/srv/acme/billing-api')
        self.assertEqual(
            git(path, 'config', '--local', '--get', 'branch.feat/invoice-total.source'), '/srv/acme/billing-api'
        )
        self.assertEqual(git(path, 'config', '--local', '--get', 'branch.feat/invoice-total.base'), 'developer')

    def test_write_none_removes_the_key(self):
        """A value None removes the key."""
        path = self.work_path()
        record.write(path, session='s-1')
        record.write(path, session=None)
        self.assertIsNone(record.read(path)['session'])

    def test_write_refuses_an_unknown_key(self):
        """Only the keys of the record are written."""
        with self.assertRaises(common.Usage):
            record.write(self.work_path(), color='blue')
