"""Tests of workbranch.record: the record of a work branch in its path's own git configuration."""

import json
import os

import helpers
from helpers import git
from workbranch import common, record


class RecordCase(helpers.RepoCase):
    """A work branch path to record in, the record configured as no caller configures it. No test of its own."""

    def setUp(self):
        """The record configured as no caller configures it, again after each test."""
        super().setUp()
        record.configure()
        self.addCleanup(record.configure)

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


class RecordTest(RecordCase):
    """branch_of, read and write on a work branch path (its one local branch, or the one recording a base among
    several), and the refusals."""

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

    def test_branch_of_a_record_that_lost_its_base(self):
        """The base gone and a second local branch: the branch holding other keys of the record is the work branch; for
        a command that deletes the path (judged), none is; two branches holding keys: none, as before."""
        path = self.work_path()
        record.write(path, base='developer', session='s-1')
        git(path, 'branch', 'feat/other')
        git(path, 'config', '--local', '--unset', 'branch.feat/invoice-total.base')
        self.assertEqual(record.branch_of(path), 'feat/invoice-total')
        self.assertEqual((record.read(path)['base'], record.read(path)['session']), (None, 's-1'))
        with self.assertRaises(record.NotAWorkBranch):
            record.judged(path)
        git(path, 'config', '--local', 'branch.feat/other.session', 's-2')
        with self.assertRaises(record.NotAWorkBranch):
            record.branch_of(path)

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


class OwnKeysTest(RecordCase):
    """The caller's own keys (configure extra) and the adoption of a legacy record (configure legacy)."""

    LEGACY = {'section': 'acme', 'keys': {'branch': 'branch', 'base': 'base', 'session': 'session', 'pushed': 'pushed',
                                          'started': 'start'}}  # fmt: skip

    def setUp(self):
        """The adoption lines kept."""
        super().setUp()
        self.lines = []

    def legacy_path(self, **values):
        """A work path whose record is only acme.<key> values (the defaults, then values: None removes one)."""
        path = self.work_path()
        fields = {'branch': 'feat/invoice-total', 'base': 'developer', 'session': 's-1', 'pushed': 'abc123'}
        fields.update(values)
        for key, value in fields.items():
            if value is not None:
                git(path, 'config', '--local', f'acme.{key}', value)
        return path

    def test_own_keys_are_written_and_read(self):
        """A key of the caller is read and written beside the fixed ones; with no configure it is refused."""
        record.configure(['fix', 'rc'])
        path = self.work_path()
        record.write(path, base='developer', fix='2026-01-02-invoice', start='abc')
        got = record.read(path)
        self.assertEqual((got['fix'], got['rc'], got['start']), ('2026-01-02-invoice', None, 'abc'))
        self.assertEqual(git(path, 'config', '--local', 'branch.feat/invoice-total.fix'), '2026-01-02-invoice')
        record.configure()
        self.assertNotIn('fix', record.read(path))
        with self.assertRaises(common.Usage):
            record.write(path, fix='x')

    def test_configure_refuses_wrong_names(self):
        """A key name git cannot hold, branch as an own key, a new key outside the record, two old keys on one."""
        for extra, legacy in ((['a.b'], None), (['branch'], None), ([], {'section': 'acme', 'keys': {'x': 'color'}}),
                              ([], {'section': 'acme', 'keys': {'x': 'base', 'y': 'base'}}),
                              ([], {'section': '', 'keys': {'x': 'base'}}),
                              ([], {'section': 'acme', 'keys': {'x': 'base'}, 'release': 'a.b'})):  # fmt: skip
            with self.assertRaises(common.Usage, msg=(extra, legacy)):
                record.configure(extra, legacy)

    def test_legacy_record_is_adopted_once(self):
        """The first read writes the old values under branch.<branch>.*, the old keys left, one line said; the next
        read says nothing."""
        record.configure(legacy=self.LEGACY, say=self.lines.append)
        path = self.legacy_path(started='def456')
        got = record.read(path)
        self.assertEqual((got['branch'], got['base'], got['session'], got['pushed'], got['start']),
                         ('feat/invoice-total', 'developer', 's-1', 'abc123', 'def456'))  # fmt: skip
        self.assertEqual(self.lines, [f'adopted: {path}: acme.* -> branch.feat/invoice-total.*'])
        self.assertEqual(git(path, 'config', '--local', 'branch.feat/invoice-total.base'), 'developer')
        self.assertEqual(git(path, 'config', '--local', 'acme.base'), 'developer')
        record.read(path)
        record.configure(legacy=self.LEGACY, say=self.lines.append)
        record.read(path)
        self.assertEqual(len(self.lines), 1)

    def test_legacy_keeps_what_the_new_section_holds(self):
        """A value the new section holds is kept and the difference said; a legacy record with no base takes the
        default base; its branch among several local branches is the one it names."""
        record.configure(legacy={**self.LEGACY, 'default_base': 'main'}, say=self.lines.append)
        path = self.legacy_path(base=None)
        git(path, 'branch', 'side')
        git(path, 'config', '--local', 'branch.feat/invoice-total.session', 's-9')
        got = record.read(path)
        self.assertEqual((got['branch'], got['base'], got['session']), ('feat/invoice-total', 'main', 's-9'))
        self.assertEqual(self.lines, [f'adopted: {path}: acme.* -> branch.feat/invoice-total.*',
                                      f'adopted: {path}: kept branch.feat/invoice-total.session=s-9, not '
                                      'acme.session=s-1'])  # fmt: skip

    def test_legacy_in_a_dry_run_writes_nothing(self):
        """write False: the adopted values are read, nothing is written, the line says it would adopt."""
        record.configure(legacy=self.LEGACY, write=False, say=self.lines.append)
        path = self.legacy_path()
        self.assertEqual(record.read(path)['base'], 'developer')
        self.assertEqual(git(path, 'config', '--local', 'branch.feat/invoice-total.base', check=False), '')
        self.assertEqual(self.lines, [f'dry-run: would adopt: {path}: acme.* -> branch.feat/invoice-total.*'])

    def test_an_adopted_record_takes_the_scanner_of_the_caller(self):
        """An old record that names no scanner: the caller's is written with it, or held in memory in a dry-run; one the
        old record or the new section holds is kept."""
        given, held = ['scan', 'a b.json'], ['other']
        path = self.legacy_path()
        name = 'branch.feat/invoice-total.scanner'
        record.configure(legacy=self.LEGACY, write=False, say=self.lines.append, scanner=given)
        self.assertEqual(record.read(path)['scanner'], given)
        self.assertEqual(git(path, 'config', '--local', name, check=False), '')
        record.configure(legacy=self.LEGACY, say=self.lines.append, scanner=given)
        self.assertEqual(record.read(path)['scanner'], given)
        self.assertEqual(json.loads(git(path, 'config', '--local', name)), given)
        git(path, 'config', '--local', '--unset-all', 'branch.feat/invoice-total.base')
        git(path, 'config', '--local', name, json.dumps(held))
        record.configure(legacy=self.LEGACY, say=self.lines.append, scanner=given)
        self.assertEqual(record.read(path)['scanner'], held)
        git(path, 'config', '--local', '--unset-all', 'branch.feat/invoice-total.base')
        git(path, 'config', '--local', '--unset-all', name)
        git(path, 'config', '--local', 'acme.scan', json.dumps(held))
        named = {**self.LEGACY, 'keys': {**self.LEGACY['keys'], 'scan': 'scanner'}}
        record.configure(legacy=named, say=self.lines.append, scanner=given)
        self.assertEqual(record.read(path)['scanner'], held)

    def test_what_the_old_hooks_push_after_the_adoption(self):
        """The old key ahead of the record's pushed, or alone, is the sha pushed last; behind it, of another branch, or
        with no legacy record configured, the record's."""
        path = self.legacy_path()
        first = git(path, 'rev-parse', 'HEAD')
        second = self.commit(path, 'rate.txt', 'rate\n')
        git(path, 'config', '--local', 'acme.pushed', first)
        record.configure(legacy=self.LEGACY, say=self.lines.append)
        self.assertEqual(record.read(path)['pushed'], first)
        git(path, 'config', '--local', 'acme.pushed', second)
        self.assertEqual(record.read(path)['pushed'], second)
        git(path, 'config', '--local', 'acme.branch', 'feat/other')
        self.assertEqual(record.read(path)['pushed'], first)
        git(path, 'config', '--local', 'acme.branch', 'feat/invoice-total')
        record.write(path, pushed=second)
        git(path, 'config', '--local', 'acme.pushed', first)
        self.assertEqual(record.read(path)['pushed'], second)
        record.write(path, pushed=first)
        git(path, 'config', '--local', 'acme.pushed', second)
        git(path, 'config', '--local', '--unset', 'branch.feat/invoice-total.pushed')
        self.assertEqual(record.read(path)['pushed'], second)
        git(path, 'config', '--local', 'acme.branch', 'feat/other')
        self.assertIsNone(record.read(path)['pushed'])
        record.write(path, pushed=first)
        record.configure()
        self.assertEqual(record.read(path)['pushed'], first)

    def test_a_release_path_of_the_old_command(self):
        """The old key of a release: a release path with the old values, nothing written or said, whatever its branches
        record; the key gone, or one no legacy record names: the work branch it records."""
        path = self.legacy_path(base='qa', started='def456')
        git(path, 'config', '--local', 'acme.flow', 'promote-qa')
        record.configure(legacy={**self.LEGACY, 'release': 'flow'}, say=self.lines.append)
        got = record.read(path)
        self.assertEqual((got['branch'], got['base'], got['flow'], got['kind'], got['start'], got['session']),
                         (None, 'qa', 'qa', 'release', 'def456', 's-1'))  # fmt: skip
        self.assertIsNone(record.branch_of(path))
        self.assertEqual(self.lines, [])
        self.assertEqual(git(path, 'config', '--local', '--get-regexp', '^(release|branch)[.]', check=False), '')
        git(path, 'config', '--local', '--unset', 'acme.flow')
        self.assertEqual(record.branch_of(path), 'feat/invoice-total')
        git(path, 'config', '--local', 'acme.flow', 'promote-qa')
        self.assertIsNone(record.branch_of(path))
        record.configure(legacy=self.LEGACY, say=self.lines.append)
        self.assertEqual(record.branch_of(path), 'feat/invoice-total')

    def test_no_legacy_configured_adopts_nothing(self):
        """With no legacy record configured, the old keys are not read: no base."""
        path = self.legacy_path()
        self.assertIsNone(record.read(path)['base'])
