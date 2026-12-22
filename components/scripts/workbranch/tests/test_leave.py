"""Tests of workbranch.leave: what may not leave in a push, read against what the remote has (git ls-remote), on a
plain clone of a throwaway repository. Invented data only (billing-api)."""

import os

from helpers import git
from test_life import WorkCase
from workbranch import common, leave


class LeaveTest(WorkCase):
    """check: the env files, the secret scan, what the remote has already, the refusals."""

    def setUp(self):
        """A plain clone of a fresh source's origin, on feat/invoice-total, with no hook."""
        super().setUp()
        self.source, self.origin = self.repo()
        self.path = os.path.join(self.base, 'work')
        git(self.base, 'clone', '-q', self.origin, self.path)
        git(self.path, 'switch', '-q', '-c', 'feat/invoice-total')

    def check(self, sha=None, checks=leave.CHECKS, scan=0):
        """leave.check of sha (HEAD) to origin with the fake scanner exiting scan."""
        return leave.check(self.path, 'origin', sha or git(self.path, 'rev-parse', 'HEAD'), checks, self.scanner(scan))

    def test_nothing_new_leaves_with_no_scan(self):
        """A sha the remote holds: no problem, the scanner never runs."""
        self.assertEqual(self.check(scan=1), [])
        self.assertEqual(self.scans(), [])

    def test_a_clean_commit_is_scanned_on_its_range(self):
        """The scanner gets the path and "<sha> --not <the remote's shas>"."""
        sha = self.commit(self.path, 'invoice.txt', 'total\n')
        self.assertEqual(self.check(), [])
        self.assertEqual(len(self.scans()), 1)
        self.assertTrue(self.scans()[0].startswith(f'scanned {sha} --not '), self.scans())

    def test_the_env_files_are_refused(self):
        """config/.env added, local.settings.json, a rename to .env; a deletion leaves."""
        self.commit(self.path, 'config/.env', 'KEY=example\n')
        problems = self.check(checks=('env-files',))
        self.assertEqual(len(problems), 1)
        self.assertIn('config/.env', problems[0])
        git(self.path, 'reset', '-q', '--hard', 'origin/developer')
        self.commit(self.path, 'app/example.txt', 'KEY=example\n')
        git(self.path, 'mv', 'app/example.txt', 'app/local.settings.json')
        git(self.path, 'commit', '-q', '-m', 'chore: rename')
        self.assertIn('app/local.settings.json', self.check(checks=('env-files',))[0])

    def test_an_env_file_brought_by_a_merge_is_refused(self):
        """A merge commit whose side carries .env: merges count."""
        base = git(self.path, 'rev-parse', 'HEAD')
        side = self.commit(self.path, '.env', 'KEY=example\n')
        git(self.path, 'reset', '-q', '--hard', base)
        self.commit(self.path, 'invoice.txt', 'total\n')
        git(self.path, 'merge', '-q', '--no-ff', '-m', 'merge side', side)
        self.assertIn('.env', self.check(checks=('env-files',))[0])

    def test_the_secret_scan_results(self):
        """Exit 1: a secret; any other exit: the scan did not run; no scanner: did not run."""
        self.commit(self.path, 'invoice.txt', 'total\n')
        self.assertIn('a secret', self.check(scan=1)[0])
        self.assertIn('did not run (exit 3)', self.check(scan=3)[0])
        head = git(self.path, 'rev-parse', 'HEAD')
        self.assertIn('no scanner', leave.check(self.path, 'origin', head, ('secrets',), None)[0])
        self.assertEqual(leave.check(self.path, 'origin', head, ('env-files',), None), [])

    def test_a_file_scan_that_did_not_run_keeps_every_line(self):
        """scan_files, a scanner that exits 3 with two lines: the first is said, the last is in the problem."""
        script = os.path.join(self.base, 'broken.sh')
        with open(script, 'w', encoding='utf-8') as handle:
            handle.write('#!/usr/bin/env bash\necho "no image"\necho "stopped"\nexit 3\n')
        os.chmod(script, 0o755)
        with open(os.path.join(self.path, 'note.md'), 'w', encoding='utf-8') as handle:
            handle.write('# note\n')
        said, head = [], git(self.path, 'rev-parse', 'HEAD')
        blobs, problems = leave.scan_files(self.path, head, ['note.md'], [script], said.append)
        self.assertEqual((blobs, said), ({}, ['no image']))
        self.assertEqual(problems, ['the secret scan of note.md did not run (exit 3: stopped)'])

    def test_the_remote_is_read_not_the_tracking_refs(self):
        """A tracking ref claiming the commit is on the remote does not hide it."""
        sha = self.commit(self.path, 'invoice.txt', 'total\n')
        git(self.path, 'update-ref', 'refs/remotes/origin/feat/invoice-total', sha)
        self.check()
        self.assertEqual(len(self.scans()), 1)

    def test_an_unreadable_remote_and_an_unknown_check(self):
        """The remote cannot be read: a problem; a check of another name: a usage error."""
        self.commit(self.path, 'invoice.txt', 'total\n')
        git(self.path, 'remote', 'set-url', 'origin', os.path.join(self.base, 'nowhere.git'))
        self.assertIn('cannot be read', self.check()[0])
        with self.assertRaises(common.Usage):
            self.check(checks=('terms',))

    def test_a_deletion_sends_nothing(self):
        """The zero sha of a deletion leaves nothing to check."""
        self.assertEqual(self.check(sha='0' * 40, scan=1), [])


class RangeTest(LeaveTest):
    """check_range: the commits of a sha not in the refs given, with no remote read."""

    def range(self, refs=('origin/developer',), sha='HEAD', checks=leave.CHECKS, scan=0):
        """leave.check_range of sha --not refs with the fake scanner exiting scan."""
        return leave.check_range(self.path, sha, list(refs), checks, self.scanner(scan))

    def test_a_clean_range_is_scanned_on_its_resolved_shas(self):
        """The scanner gets the path and "<sha> --not <the refs' shas>", the remote never read."""
        sha = self.commit(self.path, 'invoice.txt', 'total\n')
        base = git(self.path, 'rev-parse', 'origin/developer')
        git(self.path, 'remote', 'set-url', 'origin', os.path.join(self.base, 'nowhere.git'))
        self.assertEqual(self.range(), [])
        self.assertEqual(self.scans(), [f'scanned {sha} --not {base}'])

    def test_a_range_with_an_env_file_is_found(self):
        """An env file in the range: named; the commits of the refs are not judged."""
        self.commit(self.path, 'config/.env', 'KEY=example\n')
        problems = self.range(checks=('env-files',))
        self.assertEqual(len(problems), 1)
        self.assertIn('config/.env', problems[0])
        self.assertEqual(self.range(refs=('HEAD',), checks=('env-files',)), [])

    def test_a_ref_that_names_no_commit_is_never_clean(self):
        """A ref or a sha that names no commit: a problem naming it, the scanner never run."""
        self.commit(self.path, 'invoice.txt', 'total\n')
        problems = self.range(refs=('origin/developer', 'nowhere'))
        self.assertEqual(problems, ['nowhere names no commit: the range cannot be read'])
        self.assertIn('names no commit', self.range(sha='0' * 40)[0])
        self.assertEqual(self.scans(), [])

    def test_a_scan_that_did_not_run_and_the_usage_errors(self):
        """A scanner exiting 3: did not run; no ref, or an unknown check: a usage error."""
        self.commit(self.path, 'invoice.txt', 'total\n')
        self.assertIn('did not run (exit 3)', self.range(scan=3)[0])
        with self.assertRaises(common.Usage):
            self.range(refs=())
        with self.assertRaises(common.Usage):
            self.range(checks=('terms',))
