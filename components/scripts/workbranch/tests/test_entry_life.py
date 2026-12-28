"""Tests of the command line, workbranch/workbranch.py, run by its path as a caller runs it, on throwaway repositories
with a bare origin and a profile written for each test (entry_support.py). The life of a work: --help, the usage
errors and the profile; open, status, the hooks, push, close and their dry runs; held; the checks of leave on a
range; and status: the owner of each path, a request file missing, --json, stop-check. Invented data only
(billing-api)."""

import json
import os
import subprocess
import sys

import helpers
from entry_support import BRANCH, ENTRY, EntryCase
from helpers import git


class UsageTest(EntryCase):
    """--help, the usage errors and the profile."""

    def test_help_and_usage_errors(self):
        """--help exits 0 with the exit codes; no command, no profile, an unknown command or option, run with no --,
        and a profile with an unknown field exit 2."""
        code, out, _ = self.wb('--help')
        self.assertEqual(code, 0)
        self.assertIn('Exit codes:', out)
        self.assertIn('--dry-run', out)
        profile = ['--profile', self.profile]
        for argv in ([], profile, ['status'], [*profile, 'fly'], [*profile, '--loud', 'status'],
                     [*profile, 'run', 'w', 'ls']):  # fmt: skip
            done = subprocess.run([sys.executable, '-I', '-B', ENTRY, *argv], capture_output=True, text=True,
                                  check=False)  # fmt: skip
            self.assertEqual(done.returncode, 2, (argv, done.stderr))
            self.assertTrue(done.stderr.startswith('error: '), done.stderr)
        code, _, err = self.wb('status', profile=self.write_profile('bad.json', colour='blue'))
        self.assertEqual((code, err.strip()), (2, 'error: not a field of a profile: colour'))

    def test_the_caller_field_is_never_read(self):
        """A profile with "caller" (any JSON value) is read and works as without it: open, the hook's push, status,
        push and close; a typo of it, "callr", is refused as any unknown field."""
        shared = self.write_profile('shared.json', caller={'scripts': 'scripts', 'commands': {}})
        out = self.ok('open', BRANCH, profile=shared)
        path = self.path_of()
        self.assertIn(f'opened: {BRANCH} at {path}', out)
        sha = self.commit(path, 'invoice.txt', 'total\n')
        self.assertEqual(self.on_remote(), sha)
        self.assertIn('ahead 1, not pushed 0', self.ok('status', 'invoice-total', profile=shared))
        self.assertIn(f'pushed: {BRANCH} {sha[:12]}', self.ok('push', 'invoice-total', profile=shared))
        git(self.origin, 'update-ref', 'refs/heads/developer', sha)
        self.assertIn('closed: invoice-total', self.ok('close', 'invoice-total', profile=shared))
        for value in (7, 'text', ['a'], False):
            self.ok('status', profile=self.write_profile('any.json', caller=value))
        code, _, err = self.wb('status', profile=self.write_profile('typo.json', callr={'scripts': 'scripts'}))
        self.assertEqual((code, err.strip()), (2, 'error: not a field of a profile: callr'))

    def test_the_branch_types_of_the_profile(self):
        """A type the flow accepts but the profile's list does not is refused, nothing created; with no list, the
        flow's answer alone."""
        narrow = self.write_profile('narrow.json', branch_types=['feat', 'fix'])
        code, _, err = self.wb('open', 'docs/invoice-guide', profile=narrow)
        self.assertEqual(code, 1)
        self.assertIn('not one of the types accepted here: feat, fix', err)
        self.assertFalse(os.path.exists(self.works))
        self.ok('open', 'docs/invoice-guide')
        self.assertTrue(os.path.isdir(self.path_of('invoice-guide')))

    def class_flow(self, name, **changes):
        """A profile whose git flow is the tests' own, but for its type, which prints "ordinary" for every work
        branch; returns its path."""
        flow = os.path.join(self.base, 'class_flow.py')
        with open(flow, 'w', encoding='utf-8') as handle:
            handle.write(
                'import subprocess, sys\n'
                f'done = subprocess.run([sys.executable, "-I", "-B", {helpers.GIT_FLOW!r}, *sys.argv[1:]],\n'
                '                      capture_output=True, text=True)\n'
                'work = sys.argv[1] == "type" and done.returncode == 0 and done.stdout.strip() != "permanent"\n'
                'sys.stdout.write("ordinary\\n" if work else done.stdout)\n'
                'sys.stderr.write(done.stderr)\n'
                'sys.exit(done.returncode)\n'
            )
        programs = {'git_flow': flow, 'guard_bash': helpers.GUARD_BASH, 'run_record': helpers.RUN_RECORD,
                    'index_py': helpers.INDEX_PY, 'index_driver_lib': helpers.INDEX_DRIVER_LIB}  # fmt: skip
        return self.write_profile(name, programs=programs, **changes)

    def test_the_branch_types_with_a_flow_that_prints_a_class(self):
        """The list is compared with the word before the "/", never with the class the flow prints: feat opens, docs
        is refused with nothing made; with no list, the flow's answer alone."""
        narrow = self.class_flow('narrow.json', branch_types=['feat'])
        code, out, err = self.wb('open', 'docs/invoice-total', profile=narrow)
        self.assertEqual((code, out), (1, ''))
        self.assertIn('docs/invoice-total is of the type docs, not one of the types accepted here: feat', err)
        self.assertFalse(os.path.exists(self.works))
        self.assertEqual(self.on_remote('docs/invoice-total'), '')
        self.assertIn(f'opened: {BRANCH} at {self.path_of()}', self.ok('open', BRANCH, profile=narrow))
        free = self.class_flow('free.json')
        self.ok('open', 'docs/invoice-guide', profile=free)
        code, _, err = self.wb('open', 'qa', profile=free)
        self.assertEqual(code, 1, err)

    def test_start_with_a_flow_that_prints_a_class(self):
        """open --request follows the same rule: docs refused, nothing created or moved; feat starts the request in
        its branch."""
        narrow = self.class_flow('narrow.json', branch_types=['feat'])
        before = git(self.origin, 'rev-parse', 'developer')
        code, out, err = self.wb('open', 'docs/sample', '--request', 'sample', profile=narrow)
        self.assertEqual((code, out), (1, ''))
        self.assertIn('docs/sample is of the type docs, not one of the types accepted here: feat', err)
        self.assertEqual(git(self.origin, 'rev-parse', 'developer'), before)
        self.assertEqual(self.on_remote('docs/sample'), '')
        self.ok('open', 'feat/sample', '--request', 'sample', profile=narrow)
        self.assertEqual(git(self.origin, 'log', '-1', '--format=%s', 'feat/sample'), 'chore(requests): start sample')
        self.assertEqual(git(self.origin, 'rev-parse', 'developer'), before)


class LifeTest(EntryCase):
    """open, status, the hooks, push, close and their dry runs."""

    def test_open_commit_push_and_close(self):
        """open clones, records and pushes; a commit is pushed by the hook the entry installed; status shows it; once
        merged, close removes the work and deletes the branch on the remote."""
        out = self.ok('open', BRANCH)
        path = self.path_of()
        self.assertIn(f'opened: {BRANCH} at {path}', out)
        self.assertEqual(git(path, 'config', '--local', f'branch.{BRANCH}.source'), self.root)
        sha = self.commit(path, 'invoice.txt', 'total\n')
        self.assertEqual(self.on_remote(), sha)
        out = self.ok('status', 'invoice-total')
        self.assertIn('base developer, ahead 1, not pushed 0, uncommitted 0, in origin/developer: no', out)
        self.assertIn('request=none', out)
        self.assertIn(f'pushed: {BRANCH} {sha[:12]}', self.ok('push', 'invoice-total'))
        git(self.origin, 'update-ref', 'refs/heads/developer', sha)
        out = self.ok('close', 'invoice-total')
        self.assertIn('closed: invoice-total', out)
        self.assertIn(f'deleted on the remote: {BRANCH} (it is merged)', out)
        self.assertFalse(os.path.exists(os.path.join(self.works, 'invoice-total')))
        self.assertEqual(self.on_remote(), '')

    def merged_and_fetched(self):
        """A work of BRANCH with one commit, merged into developer on the origin and fetched in the root, whose
        tracking ref of BRANCH holds it; returns its sha."""
        self.ok('open', BRANCH)
        sha = self.commit(self.path_of(), 'invoice.txt', 'total\n')
        git(self.origin, 'update-ref', 'refs/heads/developer', sha)
        git(self.root, 'fetch', '-q', 'origin')
        self.assertEqual(self.tracked(), sha)
        return sha

    def tracked(self, branch=BRANCH):
        """The sha the root's tracking ref of the branch holds, or ''."""
        return git(self.root, 'rev-parse', '-q', '--verify', f'refs/remotes/origin/{branch}', check=False)

    def refuse_pushes(self):
        """A hook of the origin that refuses every push; returns its path."""
        hook = os.path.join(self.origin, 'hooks', 'pre-receive')
        os.makedirs(os.path.dirname(hook), exist_ok=True)
        with open(hook, 'w', encoding='utf-8') as handle:
            handle.write('#!/bin/sh\necho "acme: the branch is protected" >&2\nexit 1\n')
        os.chmod(hook, 0o755)
        return hook

    def test_close_deletes_the_tracking_ref_of_the_source(self):
        """The merged branch fetched in the root: after close neither the remote nor the root has it, and the root
        keeps its other tracking refs."""
        sha = self.merged_and_fetched()
        out = self.ok('close', 'invoice-total')
        self.assertIn(f'deleted on the remote: {BRANCH} (it is merged)', out)
        self.assertEqual(self.on_remote(), '')
        self.assertEqual(self.tracked(), '')
        self.assertEqual(self.tracked('developer'), sha)

    def test_close_with_the_tracking_ref_already_absent(self):
        """The root never fetched the branch: close exits 0 with no attention line."""
        self.ok('open', BRANCH)
        sha = self.commit(self.path_of(), 'invoice.txt', 'total\n')
        git(self.origin, 'update-ref', 'refs/heads/developer', sha)
        self.assertEqual(self.tracked(), '')
        code, _, err = self.wb('close', 'invoice-total')
        self.assertEqual((code, err), (0, ''))
        self.assertEqual(self.on_remote(), '')

    def test_close_refused_by_the_remote_keeps_the_tracking_ref(self):
        """The remote refuses the deletion: exit 1, the branch and the root's tracking ref stay; once it takes it,
        close run again (the work folder gone) deletes both."""
        sha = self.merged_and_fetched()
        hook = self.refuse_pushes()
        code, out, err = self.wb('close', 'invoice-total')
        self.assertEqual(code, 1, out + err)
        self.assertIn(f'attention: {BRANCH} could not be deleted on the remote: it stays', out)
        self.assertEqual((self.on_remote(), self.tracked()), (sha, sha))
        os.remove(hook)
        self.ok('close', 'invoice-total')
        self.assertEqual((self.on_remote(), self.tracked()), ('', ''))

    def test_dry_run_of_close_keeps_the_branch_and_the_tracking_ref(self):
        """--dry-run close of a merged work deletes nothing: the path, the branch and the tracking ref stay."""
        sha = self.merged_and_fetched()
        git(self.path_of(), 'fetch', '-q', 'origin')  # a dry run judges the branch as of the path's last fetch
        out = self.ok('close', 'invoice-total', dry_run=True)
        self.assertIn(f'dry-run: would delete {BRANCH} on the remote (it is merged)', out)
        self.assertTrue(os.path.isdir(self.path_of()))
        self.assertEqual((self.on_remote(), self.tracked()), (sha, sha))

    def test_a_repository_with_no_remote_is_its_own_remote(self):
        """The root has no remote origin: open says so and clones it with the root itself as origin; a commit is
        pushed to the root; close refuses until the root merges the branch locally, then deletes it in the root."""
        git(self.root, 'remote', 'remove', 'origin')
        out = self.ok('open', BRANCH)
        self.assertIn(f'attention: {self.root} has no remote; the branch is pushed to {self.root} itself, not off '
                      'the machine', out)  # fmt: skip
        path = self.path_of()
        self.assertIn(f'opened: {BRANCH} at {path}', out)
        self.assertEqual(git(path, 'remote', 'get-url', 'origin'), self.root)
        sha = self.commit(path, 'invoice.txt', 'total\n')
        self.assertEqual(git(self.root, 'rev-parse', BRANCH), sha)
        code, _, err = self.wb('close', 'invoice-total')
        self.assertEqual(code, 1)
        self.assertIn(f'{BRANCH} is not in origin/developer', err)
        git(self.root, 'merge', '-q', '--ff-only', BRANCH)
        out = self.ok('close', 'invoice-total')
        self.assertIn(f'deleted on the remote: {BRANCH} (it is merged)', out)
        self.assertEqual(git(self.root, 'rev-parse', '-q', '--verify', f'refs/heads/{BRANCH}', check=False), '')
        self.assertEqual(git(self.root, 'rev-parse', 'developer'), sha)
        self.assertEqual(self.on_remote(), '')

    def test_start_over_on_a_repository_with_no_remote(self):
        """With the root as its own remote, a start over deletes the branch in the root under the lease on the sha
        the path pushed last."""
        git(self.root, 'remote', 'remove', 'origin')
        self.ok('open', BRANCH)
        sha = self.commit(self.path_of(), 'invoice.txt', 'total\n')
        out = self.ok('start-over', 'invoice-total')
        self.assertIn(f'deleted on the remote: {BRANCH} (lease {sha[:12]})', out)
        self.assertEqual(git(self.root, 'rev-parse', '-q', '--verify', f'refs/heads/{BRANCH}', check=False), '')
        self.assertFalse(os.path.exists(os.path.join(self.works, 'invoice-total')))

    def test_close_refuses_what_would_be_lost(self):
        """A file not committed: close exits 1 naming it, the work stays."""
        self.ok('open', BRANCH)
        with open(os.path.join(self.path_of(), 'draft.txt'), 'w', encoding='utf-8') as handle:
            handle.write('draft\n')
        code, _, err = self.wb('close', 'invoice-total')
        self.assertEqual(code, 1)
        self.assertIn('would lose (nothing was closed)', err)
        self.assertIn('files changed and not committed', err)
        self.assertTrue(os.path.isdir(self.path_of()))

    def test_close_refuses_a_file_beside_the_path(self):
        """With work_files, a note.txt beside the path: close exits 1 naming it, nothing removed; a .request and an
        attempts.json beside it: close goes on. With no work_files, the note goes with the folder as before; discard
        removes it, printing it."""
        files = self.write_profile('files.json', work_files=['attempts.json', 'gate-*.md'])
        out = self.ok('open', BRANCH)
        sha = self.commit(self.path_of(), 'invoice.txt', 'total\n')
        git(self.origin, 'update-ref', 'refs/heads/developer', sha)
        folder = os.path.join(self.works, 'invoice-total')
        for name in ('note.txt', 'attempts.json', '.request'):
            with open(os.path.join(folder, name), 'w', encoding='utf-8') as handle:
                handle.write('x\n')
        for dry_run in (False, True):
            code, out, err = self.wb('close', 'invoice-total', profile=files, dry_run=dry_run)
            self.assertEqual(code, 1, out + err)
            self.assertIn('refused: closing invoice-total would lose (nothing was closed):\n'
                          '  - note.txt: not a work branch path', err)  # fmt: skip
            self.assertNotIn('attempts.json', err)
            self.assertNotIn('.request', err)
            self.assertTrue(os.path.isfile(os.path.join(folder, 'note.txt')))
            self.assertEqual(self.on_remote(), sha)
        os.remove(os.path.join(folder, 'note.txt'))
        out = self.ok('close', 'invoice-total', profile=files)
        self.assertIn('closed: invoice-total', out)
        self.assertFalse(os.path.exists(folder))
        # No work_files: as before, whatever sits beside the path goes with the folder.
        self.ok('open', 'feat/invoice-note')
        with open(os.path.join(self.works, 'invoice-note', 'note.txt'), 'w', encoding='utf-8') as handle:
            handle.write('x\n')
        self.assertIn('closed: invoice-note', self.ok('close', 'invoice-note'))
        self.assertFalse(os.path.exists(os.path.join(self.works, 'invoice-note')))
        # discard: removed whatever it holds, the note printed as lost.
        self.ok('open', 'feat/invoice-draft')
        with open(os.path.join(self.works, 'invoice-draft', 'note.txt'), 'w', encoding='utf-8') as handle:
            handle.write('x\n')
        self.assertIn('dry-run: would lose: note.txt: not a work branch path',
                      self.ok('discard', 'invoice-draft', profile=files, dry_run=True))  # fmt: skip
        self.assertIn('lost: note.txt: not a work branch path', self.ok('discard', 'invoice-draft', profile=files))
        self.assertFalse(os.path.exists(os.path.join(self.works, 'invoice-draft')))
        code, _, err = self.wb('status', profile=self.write_profile('bad.json', work_files='*.md'))
        self.assertEqual(
            (code, err.strip()), (2, 'error: the profile work_files is a list of globs (non-empty strings)')
        )

    def test_dry_run_changes_nothing(self):
        """--dry-run of open, start and close prints what it would do and creates, commits and pushes nothing."""
        before = git(self.origin, 'rev-parse', 'developer')
        out = self.ok('open', BRANCH, dry_run=True)
        self.assertIn(f'dry-run: would open {BRANCH} at {self.path_of()}', out)
        self.assertFalse(os.path.exists(self.works))
        self.assertIn(
            'dry-run: would commit chore(requests): start sample',
            self.ok('open', 'feat/sample', '--request', 'sample', dry_run=True),
        )
        self.assertEqual(git(self.origin, 'rev-parse', 'developer'), before)
        self.ok('open', BRANCH)
        out = self.ok('close', 'invoice-total', dry_run=True)
        self.assertIn('dry-run: would remove', out)
        self.assertTrue(os.path.isdir(self.path_of()))

    def test_push_with_the_scanner_unavailable(self):
        """No scanner at the path of the profile: the hook's push and push are refused, the commit stays in the
        path, the remote does not get it."""
        missing = self.write_profile('missing.json', scanner=[os.path.join(self.base, 'no-scanner.sh')])
        self.ok('open', BRANCH, profile=missing)
        path = self.path_of()
        pushed = self.on_remote()
        sha = self.commit(path, 'invoice.txt', 'total\n')
        self.assertEqual(self.on_remote(), pushed)
        code, _, err = self.wb('push', 'invoice-total', profile=missing)
        self.assertEqual(code, 1)
        self.assertIn('the secret scan did not run', err)
        self.assertIn(f'NOT pushed: {BRANCH} stays only in this path', err)
        self.assertEqual(git(path, 'rev-parse', 'HEAD'), sha)
        self.assertEqual(self.on_remote(), pushed)

    def test_a_commit_is_scanned_once(self):
        """The push of the hook after a commit, and push: one scan each, by the pre-push hook open wrote."""
        log = os.path.join(self.base, 'scans.log')
        self.ok('open', BRANCH)
        self.script('scan.sh', f'echo scan >>"{log}"; exit 0')
        path = self.path_of()

        def scans():
            """How many scans ran."""
            if not os.path.exists(log):
                return 0
            with open(log, encoding='utf-8') as handle:
                return len(handle.read().splitlines())

        before = scans()
        sha = self.commit(path, 'invoice.txt', 'total\n')
        self.assertEqual((self.on_remote(), scans() - before), (sha, 1))
        git(path, '-c', f'core.hooksPath={os.devnull}', 'commit', '-q', '--allow-empty', '-m', 'chore: later')
        before = scans()
        self.ok('push', 'invoice-total')
        self.assertEqual((self.on_remote(), scans() - before), (git(path, 'rev-parse', 'HEAD'), 1))

    def push_from_elsewhere(self, branch=BRANCH, origin=None):
        """A commit pushed to the branch from another clone of the origin (no hooks); returns its sha."""
        other = os.path.join(self.base, 'elsewhere')
        bare = origin or self.origin
        git(self.base, 'clone', '-q', '-b', branch, bare, other)
        sha = self.commit(other, 'elsewhere.txt', 'from elsewhere\n')
        git(other, 'push', '-q', bare, branch)
        return sha

    def test_start_over_deletes_the_branch_under_its_lease(self):
        """The remote at the sha the path pushed: start-over deletes the branch there and removes the work, printing
        the next open."""
        self.ok('open', BRANCH)
        path = self.path_of()
        sha = self.commit(path, 'invoice.txt', 'total\n')
        self.assertEqual(self.on_remote(), sha)
        out = self.ok('start-over', 'invoice-total', dry_run=True)
        self.assertIn(f'dry-run: would delete {BRANCH} on the remote (lease {sha[:12]})', out)
        self.assertEqual(self.on_remote(), sha)
        out = self.ok('start-over', 'invoice-total')
        self.assertIn(f'deleted on the remote: {BRANCH} (lease {sha[:12]})', out)
        self.assertIn('started over: invoice-total', out)
        self.assertIn(f'next: open {BRANCH}\n', out)
        self.assertEqual(self.on_remote(), '')
        self.assertFalse(os.path.exists(os.path.join(self.works, 'invoice-total')))

    def test_start_over_keeps_a_commit_pushed_from_elsewhere(self):
        """Another clone pushed to the branch: start-over exits 1, why, the remote branch and the work kept."""
        self.ok('open', BRANCH)
        path = self.path_of()
        self.commit(path, 'invoice.txt', 'total\n')
        sha = self.push_from_elsewhere()
        code, _, err = self.wb('start-over', 'invoice-total')
        self.assertEqual(code, 1, err)
        self.assertIn('a commit was pushed there from elsewhere', err)
        self.assertIn('nothing was deleted', err)
        self.assertEqual(self.on_remote(), sha)
        self.assertTrue(os.path.isdir(path))

    def test_start_over_with_no_recorded_push(self):
        """No pushed sha recorded while the remote holds the branch: exit 1 with the command for a person."""
        self.ok('open', BRANCH)
        path = self.path_of()
        git(path, 'config', '--local', '--unset-all', f'branch.{BRANCH}.pushed')
        code, _, err = self.wb('start-over', 'invoice-total')
        self.assertEqual(code, 1, err)
        self.assertIn(f'push origin --delete refs/heads/{BRANCH}', err)
        self.assertNotEqual(self.on_remote(), '')
        self.assertTrue(os.path.isdir(path))

    def test_close_keeps_a_merged_branch_that_moved_on_the_remote(self):
        """Merged, then a commit pushed to its branch from elsewhere: the work closed, the branch stays, exit 1."""
        self.ok('open', BRANCH)
        path = self.path_of()
        sha = self.commit(path, 'invoice.txt', 'total\n')
        git(self.origin, 'update-ref', 'refs/heads/developer', sha)
        moved = self.push_from_elsewhere()
        git(self.root, 'fetch', '-q', 'origin')
        code, out, err = self.wb('close', 'invoice-total')
        self.assertEqual(code, 1, out + err)
        self.assertIn('closed: invoice-total', out)
        self.assertIn(f'attention: {BRANCH} moved on the remote since it was judged merged: it stays', out + err)
        self.assertEqual(self.on_remote(), moved)
        self.assertEqual(self.tracked(), moved)
        self.assertFalse(os.path.exists(os.path.join(self.works, 'invoice-total')))

    def test_language_is_carried(self):
        """The language of the profile's settings file goes into the path's, which git ignores there."""
        settings = os.path.join(self.root, '.claude', 'settings.local.json')
        os.makedirs(os.path.dirname(settings))
        with open(settings, 'w', encoding='utf-8') as handle:
            json.dump({'language': 'pt-BR'}, handle)
        language = {'from': '.claude/settings.local.json', 'to': '.claude/settings.local.json'}
        profile = self.write_profile('language.json', language=language)
        out = self.ok('open', BRANCH, profile=profile)
        self.assertIn('language: pt-BR', out)
        with open(os.path.join(self.path_of(), '.claude', 'settings.local.json'), encoding='utf-8') as handle:
            self.assertEqual(json.load(handle), {'language': 'pt-BR'})
        self.assertIn('language: nothing to carry', self.ok('language', 'invoice-total', profile=profile))


class HeldTest(EntryCase):
    """held: a work branch the base took by a squash, its remote branch deleted, closes once the squash commit is
    recorded held, while the branch stays where held found it and the base holds that commit."""

    def squashed(self):
        """A work of BRANCH with one commit, taken into developer on the origin by a squash (one new commit with its
        tree on developer), its remote branch deleted; returns (the branch's tip, the squash commit)."""
        self.ok('open', BRANCH)
        tip = self.commit(self.path_of(), 'invoice.txt', 'total\n')
        squash = git(self.origin, 'commit-tree', f'{tip}^{{tree}}', '-p', 'developer', '-m', 'feat: invoice total')
        git(self.origin, 'update-ref', 'refs/heads/developer', squash)
        git(self.origin, 'update-ref', '-d', f'refs/heads/{BRANCH}')
        git(self.path_of(), 'fetch', '-q', '--prune', 'origin')
        return tip, squash

    def refused(self, *reasons, dry_run=False):
        """close (or its dry run) exits 1 listing each reason, and the work stays."""
        code, out, err = self.wb('close', 'invoice-total', dry_run=dry_run)
        self.assertEqual(code, 1, out + err)
        self.assertIn('refused: closing invoice-total would lose (nothing was closed):', err)
        for reason in reasons:
            self.assertIn(f'  - {reason}', err)
        self.assertTrue(os.path.isdir(self.path_of()))

    def test_a_squashed_branch_closes_once_held(self):
        """Before held: close refuses (not in the base, commits not on the remote). held records the squash commit
        and the tip; status shows it; close removes the work, with nothing to delete on the remote."""
        tip, squash = self.squashed()
        self.refused(f'{BRANCH} is not in origin/developer', 'commits not on the remote')
        out = self.ok('held', 'invoice-total', squash)
        self.assertIn(f'held: {self.path_of()} {squash[:12]}', out)
        path = self.path_of()
        self.assertEqual(git(path, 'config', '--local', f'branch.{BRANCH}.held'), squash)
        self.assertEqual(git(path, 'config', '--local', f'branch.{BRANCH}.held-tip'), tip)
        self.assertIn(f'  held: {squash[:12]}', self.ok('status', 'invoice-total'))
        out = self.ok('close', 'invoice-total')
        self.assertIn('closed: invoice-total', out)
        self.assertNotIn('deleted on the remote', out)
        self.assertFalse(os.path.exists(os.path.join(self.works, 'invoice-total')))

    def test_held_with_a_commit_the_base_does_not_hold(self):
        """held with the branch's own tip, which developer does not hold: close still refuses."""
        tip, _ = self.squashed()
        self.ok('held', 'invoice-total', tip)
        self.refused(f'{BRANCH} is not in origin/developer', 'commits not on the remote')

    def test_a_commit_after_held_is_not_held(self):
        """A commit made in the path after held, not pushed: held is ignored and close refuses."""
        _, squash = self.squashed()
        self.ok('held', 'invoice-total', squash)
        git(self.path_of(), '-c', f'core.hooksPath={os.devnull}', 'commit', '-q', '--allow-empty', '-m', 'chore: later')
        self.refused(f'{BRANCH} is not in origin/developer', 'commits not on the remote')

    def test_dry_run_of_close_is_the_close(self):
        """--dry-run close: before held the same losses and exit 1; after it exit 0 and its lines, nothing removed;
        --dry-run held writes nothing."""
        _, squash = self.squashed()
        self.refused(f'{BRANCH} is not in origin/developer', 'commits not on the remote', dry_run=True)
        out = self.ok('held', 'invoice-total', squash, dry_run=True)
        self.assertIn(f'dry-run: would record held: {self.path_of()} {squash[:12]}', out)
        self.assertEqual(git(self.path_of(), 'config', '--local', f'branch.{BRANCH}.held', check=False), '')
        self.refused(f'{BRANCH} is not in origin/developer', dry_run=True)
        self.ok('held', 'invoice-total', squash)
        out = self.ok('close', 'invoice-total', dry_run=True)
        self.assertIn(f'dry-run: would remove {os.path.join(self.works, "invoice-total")}', out)
        self.assertTrue(os.path.isdir(self.path_of()))

    def test_held_of_no_commit_is_a_usage_error(self):
        """A sha that names no commit of the repository: exit 2, nothing recorded."""
        self.ok('open', BRANCH)
        code, _, err = self.wb('held', 'invoice-total', '0' * 40)
        self.assertEqual(code, 2, err)
        self.assertIn('not a commit of the repository', err)
        self.assertEqual(git(self.path_of(), 'config', '--local', f'branch.{BRANCH}.held', check=False), '')


class LeaveRangeTest(EntryCase):
    """leave: the checks of what may not leave on a range a caller gives, in a work's path or a repository's."""

    def test_a_work_range_with_an_env_file(self):
        """A commit carrying config/.env in the work's path: exit 1 naming it (--dry-run too); the range before it:
        clean, exit 0."""
        self.ok('open', BRANCH)
        path = self.path_of()
        self.commit(path, 'config/.env', 'KEY=example\n')
        for dry_run in (True, False):
            code, out, err = self.wb('leave', 'invoice-total', 'HEAD', '--not', 'HEAD~1', dry_run=dry_run)
            self.assertEqual((code, out), (1, ''), err)
            self.assertIn('refused: these commits carry a local env file: config/.env', err)
        out = self.ok('leave', 'invoice-total', 'HEAD~1', '--not', 'HEAD~1')
        self.assertEqual(out, 'clean: the commits of HEAD~1 not in HEAD~1 (env-files, secrets)\n')

    def test_a_repository_path_with_the_profile_scanner(self):
        """The root, no work branch path, by its absolute path: the profile's scanner judges the range (exit 1 when it
        finds a secret), nothing written in its configuration."""
        start = git(self.root, 'rev-parse', 'HEAD')
        self.commit(self.root, 'invoice.txt', 'total\n')
        config = git(self.root, 'config', '--local', '--list')
        out = self.ok('leave', self.root, 'HEAD', '--not', start)
        self.assertEqual(out, f'clean: the commits of HEAD not in {start} (env-files, secrets)\n')
        self.script('scan.sh', 'echo "found: invoice.txt"; exit 1')
        code, _, err = self.wb('leave', self.root, 'HEAD', '--not', start)
        self.assertEqual(code, 1)
        self.assertIn('a secret in the commits that would leave', err)
        self.assertIn('found: invoice.txt', err)
        self.assertEqual(git(self.root, 'config', '--local', '--list'), config)

    def test_a_ref_that_does_not_exist_is_never_clean(self):
        """A ref that names no commit, a path that is no repository: exit 1, nothing judged as clean, the scanner
        never run; no --not or a relative path: exit 2."""
        self.script('scan.sh', 'echo scanned >>"$(dirname "$0")/scanned.log"; exit 0')
        self.commit(self.root, 'invoice.txt', 'total\n')
        code, out, err = self.wb('leave', self.root, 'HEAD', '--not', 'developer', 'nowhere')
        self.assertEqual((code, out), (1, ''))
        self.assertEqual(err.strip(), 'refused: nowhere names no commit: the range cannot be read')
        code, out, err = self.wb('leave', os.path.join(self.base, 'nowhere'), 'HEAD', '--not', 'developer')
        self.assertEqual((code, out), (1, ''))
        self.assertIn('not a repository', err)
        self.assertFalse(os.path.exists(os.path.join(self.base, 'scanned.log')))
        for argv in (['leave', self.root, 'HEAD'], ['leave', './billing-api', 'HEAD', '--not', 'developer']):
            code, _, err = self.wb(*argv)
            self.assertEqual(code, 2, (argv, err))


class StatusOwnerTest(EntryCase):
    """status: the owner of each path, a request file missing, what is no work branch path, --json; stop-check."""

    def stop(self, given, session=None):
        """Runs stop-check with the JSON given on stdin; returns (exit code, stdout, stderr)."""
        argv = [sys.executable, '-I', '-B', ENTRY, '--profile', self.profile]
        argv += ['--session', session] if session else []
        done = subprocess.run([*argv, 'stop-check'], input=json.dumps(given), capture_output=True, text=True,
                              check=False)  # fmt: skip
        return done.returncode, done.stdout, done.stderr

    def unpushed(self, path, name='invoice.txt'):
        """A commit in the path that its hooks do not push; returns its sha."""
        git(path, 'config', '--local', 'core.hooksPath', '/dev/null')
        return self.commit(path, name, 'total\n')

    def test_status_goes_on_over_what_is_no_work_branch_path(self):
        """A plain folder of the works and a repository of a work that is no work branch path are said, the real
        work listed with its owner, exit 0; a work that is not there: "no work <work>", exit 0."""
        self.ok('open', BRANCH, session='s-1')
        os.makedirs(os.path.join(self.works, 'notes'))
        git(self.works, 'init', '-q', os.path.join(self.works, 'invoice-total', 'junk'))
        out = self.ok('status')
        self.assertIn('notes  not a work branch path', out)
        self.assertIn('invoice-total/junk  not a work branch path', out)
        self.assertIn(f'invoice-total: {BRANCH} at {self.path_of()}', out)
        self.assertIn('  owner=s-1', out)
        self.assertIn('request=none', out)
        self.assertEqual(self.ok('status', 'gone'), 'no work gone\n')
        self.assertEqual(self.ok('status', 'notes'), 'notes  not a work branch path\n')
        code, _, _ = self.wb('status', '../x')
        self.assertEqual(code, 2)

    def test_owner_none_and_a_request_missing(self):
        """A path opened with no session: owner=none; a recorded request whose file is not in the data root:
        " (missing)"."""
        self.started('sample')
        self.ok('open', 'feat/sample', '--request', 'sample')
        out = self.ok('status', 'sample')
        self.assertIn('  owner=none', out)
        self.assertIn('request=data/requests/doing/sample.md\n', out)
        with open(os.path.join(self.works, 'sample', '.request'), 'w', encoding='utf-8') as handle:
            handle.write('data/requests/doing/gone.md\n')
        self.assertIn('request=data/requests/doing/gone.md (missing)', self.ok('status', 'sample'))

    def test_status_json(self):
        """--json: one object per path with its fields; a plain folder goes to stderr; no point runs."""
        self.ok('open', BRANCH, session='s-1')
        os.makedirs(os.path.join(self.works, 'notes'))
        sha = self.unpushed(self.path_of())
        git(self.path_of(), 'checkout', '-q', '--detach', sha)
        code, out, err = self.wb('status', '--json')
        self.assertEqual(code, 0, err)
        self.assertIn('notes  not a work branch path', err)
        listed = json.loads(out)
        self.assertEqual(listed, [{'work': 'invoice-total', 'path': self.path_of(), 'branch': BRANCH,
                                   'base': 'developer', 'ahead': 1, 'not_pushed': 1, 'uncommitted': 0,
                                   'in_base': False, 'session': 's-1', 'request': None, 'detached': True}])  # fmt: skip

    def test_stop_check(self):
        """The session's own path with a commit not pushed blocks; stop_hook_active true prints nothing; another
        session's path is not said; a path with no owner is a system message; a detached HEAD counts."""
        self.ok('open', BRANCH, session='s-1')
        self.unpushed(self.path_of())
        code, out, err = self.stop({'session_id': 's-1', 'stop_hook_active': False})
        self.assertEqual(code, 0, err)
        answer = json.loads(out)
        self.assertEqual(answer['decision'], 'block')
        self.assertIn(f'{self.path_of()} ({BRANCH}): 1 commit not on origin; push them: push invoice-total',
                      answer['reason'])  # fmt: skip
        self.assertNotIn('systemMessage', answer)
        self.assertEqual(self.stop({'session_id': 's-1', 'stop_hook_active': True})[:2], (0, ''))
        self.assertEqual(self.stop({'session_id': 's-2'})[:2], (0, ''))
        self.ok('open', 'feat/free')
        free = self.path_of('free')
        sha = self.unpushed(free, 'free.txt')
        git(free, 'checkout', '-q', '--detach', sha)
        self.unpushed(free, 'more.txt')
        code, out, _ = self.stop({'session_id': 's-2'})
        self.assertEqual(code, 0)
        answer = json.loads(out)
        self.assertNotIn('decision', answer)
        self.assertIn(f'{free} (a detached HEAD): 2 commits not on origin', answer['systemMessage'])
        self.assertEqual(self.stop({'session_id': 's-1'})[0], 0)
        self.assertEqual(sorted(json.loads(self.stop({'session_id': 's-1'})[1])), ['decision', 'reason',
                                                                                   'systemMessage'])  # fmt: skip

    def test_stop_check_always_exits_0(self):
        """Not JSON on stdin, a profile that cannot be read, an unknown option: exit 0, nothing on stdout."""
        done = subprocess.run([sys.executable, '-I', '-B', ENTRY, '--profile', self.profile, 'stop-check'],
                              input='not json', capture_output=True, text=True, check=False)  # fmt: skip
        self.assertEqual((done.returncode, done.stdout), (0, ''))
        for argv in (['--profile', os.path.join(self.base, 'none.json'), 'stop-check'], ['stop-check'],
                     ['--profile', self.profile, 'stop-check', '--loud']):  # fmt: skip
            done = subprocess.run([sys.executable, '-I', '-B', ENTRY, *argv], input='{}', capture_output=True,
                                  text=True, check=False)  # fmt: skip
            self.assertEqual((done.returncode, done.stdout), (0, ''), argv)
