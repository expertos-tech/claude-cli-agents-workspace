"""Tests of the command line, workbranch/workbranch.py, run by its path as a caller runs it, on throwaway repositories
with a bare origin and a profile written for each test. Invented data only (billing-api)."""

import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import time

import helpers
from helpers import git

ENTRY = os.path.join(helpers.LIB, 'workbranch', 'workbranch.py')
BRANCH = 'feat/invoice-total'
STATUSES = {'requests': 'requests', 'to_do': 'to-do', 'doing': 'doing', 'delivered': 'dev', 'released': ['qa', 'main'],
            'dropped': 'dropped'}  # fmt: skip


def stays_line(repo, remote='origin', branch='developer', left=None):
    """The attention line of a checkout of a data root of its own that stays as it was after a transition pushed from
    a temporary clone: commits the remote lacks, or (left: the files) changes not committed."""
    if left is None:
        return (f'attention: the checkout of {repo} holds commits its remote lacks: it stays as it was, HEAD and files '
                f'(git -C {repo} log {remote}/{branch}..HEAD)')  # fmt: skip
    return (f'attention: the checkout of {repo} could not fast-forward to the pushed commit (changes not committed in '
            f'{left}): it stays as it was, HEAD and files; git -C {repo} merge --ff-only {remote}/{branch} once it has '
            'nothing uncommitted')  # fmt: skip


def assert_left_alone(case, repo, origin, left, before, title, err):
    """A commit of the checkout's branch its remote lacks (left) and a transition after it: the transition alone on
    origin's developer, on before; left never pushed, not even there; the checkout as it was, HEAD at left, with the
    attention line naming the commits."""
    case.assertEqual(git(origin, 'log', '-1', '--format=%s', 'developer'), title)
    case.assertEqual(git(origin, 'rev-parse', 'developer^'), before)
    case.assertEqual(git(origin, 'cat-file', '-t', left, check=False), '')
    case.assertEqual(git(repo, 'rev-parse', 'HEAD'), left)
    case.assertIn(stays_line(repo), err)
    case.assertNotIn('pushed: ', err)


class EntryCase(helpers.RepoCase):
    """A root repository billing-api on developer with a bare origin, its data root data/ holding the requests sample
    and other (other after sample) in to-do, and a profile <base>/profile.json cloning the root into <base>/works."""

    def setUp(self):
        """Builds the root, its data root and the profile."""
        super().setUp()
        self.root, self.origin = self.repo()
        self.data = os.path.join(self.root, 'data')
        self.add_requests(self.data)
        with open(os.path.join(self.root, '.gitignore'), 'w', encoding='utf-8') as handle:
            handle.write('run-record/\n.claude/settings.local.json\n')
        git(self.root, 'add', '-A')
        git(self.root, 'commit', '-q', '-m', 'chore: the requests')
        git(self.root, 'push', '-q', 'origin', 'developer')
        self.works = os.path.join(self.base, 'works')
        self.scan = self.script('scan.sh', 'exit 0')
        self.profile = self.write_profile()

    def add_requests(self, data):
        """Writes the requests sample and other (after sample) in to-do of a data root."""
        for name, fields in (('sample', []), ('other', ['after={"sample": "required"}'])):
            path = os.path.join(data, 'requests', 'to-do', f'{name}.md')
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='utf-8') as handle:
                handle.write(f'# {name} of billing-api\n')
            done = helpers.index(data, 'add', 'request', name, 'ready=true', *fields)
            self.assertEqual(done.returncode, 0, done.stderr)

    def script(self, name, body):
        """An executable bash script in the base folder; returns its path."""
        path = os.path.join(self.base, name)
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(f'#!/usr/bin/env bash\n{body}\n')
        os.chmod(path, 0o755)
        return path

    def write_profile(self, name='profile.json', **changes):
        """Writes a profile in the base folder (the fields given replace or, None, remove the defaults); returns its
        path."""
        data = {
            'root': 'billing-api',
            'works': '../works',
            'repository': 'root',
            'remote': 'origin',
            'kind': 'project',
            'programs': {
                'git_flow': helpers.GIT_FLOW,
                'guard_bash': helpers.GUARD_BASH,
                'run_record': helpers.RUN_RECORD,
                'index_py': helpers.INDEX_PY,
                'index_driver_lib': helpers.INDEX_DRIVER_LIB,
            },  # fmt: skip
            'scanner': [self.scan],
            'data_root': {'in': 'work', 'path': 'data', 'branch': 'developer'},
            'requests': STATUSES,
            'index_config': helpers.INDEX_CONFIG,
            'home': '../home',
        }
        for key, value in changes.items():
            if value is None:
                data.pop(key, None)
            else:
                data[key] = value
        path = os.path.join(self.base, name)
        with open(path, 'w', encoding='utf-8') as handle:
            json.dump(data, handle)
        return path

    def wb(self, *args, profile=None, session=None, dry_run=False, env=None):
        """Runs the entry with the profile (env: the environment, or the caller's); returns (exit code, stdout,
        stderr)."""
        argv = [sys.executable, '-I', '-B', ENTRY, '--profile', profile or self.profile]
        argv += ['--session', session] if session else []
        argv += ['--dry-run'] if dry_run else []
        done = subprocess.run([*argv, *args], capture_output=True, text=True, stdin=subprocess.DEVNULL, check=False,
                              env=env)  # fmt: skip
        return done.returncode, done.stdout, done.stderr

    def ok(self, *args, **kwargs):
        """Runs the entry and asserts exit 0; returns its stdout."""
        code, out, err = self.wb(*args, **kwargs)
        self.assertEqual(code, 0, f'{args}: {out}{err}')
        return out

    def started(self, name, *flags, profile=None, **kwargs):
        """request:name started: with a data root kept in the work repository, moved to doing on the root's developer
        and pushed, as a start made before the moves went into the work branches (a test's own setup; --branch
        ignored); with a data root of its own, the start command. Returns the start's stdout, or ''."""
        file = profile or self.profile
        with open(file, encoding='utf-8') as handle:
            given = json.load(handle)
        data = given.get('data_root') or {}
        if data.get('in') != 'work':
            return self.ok('start', name, *flags, profile=profile, **kwargs)
        root = os.path.join(os.path.dirname(file), given['root'], data.get('path', '.'))
        extra = ['--start-anyway'] if '--start-anyway' in flags else []
        done = helpers.index(root, 'move', f'request:{name.removeprefix("request:")}', 'doing', *extra)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        top = os.path.join(os.path.dirname(file), given['root'])
        git(top, 'add', '-A', '--', data.get('path', '.'))
        git(top, 'commit', '-q', '-m', f'chore(requests): start {name}')
        git(top, 'push', '-q', 'origin', 'developer')
        return ''

    def path_of(self, work='invoice-total'):
        """The work branch path of a work."""
        return os.path.join(self.works, work, 'billing-api')

    def on_remote(self, branch=BRANCH):
        """The sha the bare origin holds for the branch, or ''."""
        return git(self.origin, 'rev-parse', '-q', '--verify', f'refs/heads/{branch}', check=False)

    def status_on_origin(self, name):
        """The status of request:name in the index of origin's developer."""
        text = git(self.origin, 'show', 'developer:data/requests/index.json')
        return next(item['status'] for item in json.loads(text)['items'] if item['name'] == name)


class OwnRoot:
    """A mixin of EntryCase: the data root in a repository of its own, acme-data on developer with a bare origin, its
    requests in its folder data/ (sample, and other after it); self.root, self.origin and self.data name that one (the
    work repository stays billing-api, self.work_root), and every profile written takes it unless it gives its own.
    Its transitions are made in a temporary clone of that origin and pushed from it, the checkout following."""

    def setUp(self):
        """Builds the data repository and points the profile at it."""
        super().setUp()
        self.work_root, self.work_origin = self.root, self.origin
        own, own_origin = self.repo('acme-data', permanents=('developer',))
        self.data = os.path.join(own, 'data')
        self.add_requests(self.data)
        git(own, 'add', '-A')
        git(own, 'commit', '-q', '-m', 'chore: the requests')
        git(own, 'push', '-q', 'origin', 'developer')
        self.root, self.origin = own, own_origin
        self.profile = self.write_profile()

    def write_profile(self, name='profile.json', **changes):
        """EntryCase.write_profile, its data root the repository of its own unless changes give one."""
        changes.setdefault('data_root', {'in': 'own', 'repository': '../acme-data', 'path': 'data',
                                         'branch': 'developer', 'remote': 'origin'})  # fmt: skip
        return super().write_profile(name, **changes)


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


class ReopenTest(EntryCase):
    """open on a work branch path that exists: reopened on its own branch, refused on another."""

    def refs_of_origin(self):
        """Every ref of the bare origin and its sha."""
        return git(self.origin, 'for-each-ref', '--format=%(refname) %(objectname)')

    def test_open_again_restores_the_hooks_and_pushes_nothing(self):
        """The hooks deleted and core.hooksPath unset: open again installs them, records the new session, prints the
        path relative to the root, exit 0, and the origin is as it was."""
        self.ok('open', BRANCH, session='s-1')
        path = self.path_of()
        hooks_dir = os.path.join(path, '.git', 'hooks')
        for name in ('pre-commit', 'post-commit', 'pre-push'):
            os.remove(os.path.join(hooks_dir, name))
        git(path, 'config', '--local', '--unset-all', 'core.hooksPath')
        before = self.refs_of_origin()
        out = self.ok('open', BRANCH, session='s-2')
        self.assertIn('path: ../works/invoice-total/billing-api (already open)', out)
        self.assertNotIn('opened:', out)
        self.assertNotIn('pushed:', out)
        self.assertEqual(self.refs_of_origin(), before)
        for name in ('pre-commit', 'post-commit', 'pre-push'):
            self.assertTrue(os.access(os.path.join(hooks_dir, name), os.X_OK), name)
        self.assertEqual(git(path, 'config', '--local', 'core.hooksPath'), hooks_dir)
        self.assertEqual(git(path, 'config', '--local', f'branch.{BRANCH}.session'), 's-2')
        self.assertNotEqual(
            git(path, 'config', '--local', f'merge.{helpers.INDEX_DRIVER_NAME}.driver', check=False), ''
        )
        sha = self.commit(path, 'invoice.txt', 'total\n')
        self.assertEqual(self.on_remote(), sha)

    def test_the_same_branch_with_no_work_reuses_its_path(self):
        """Opened under --work billing, the same branch with no --work finds that path: no second work."""
        self.ok('open', BRANCH, '--work', 'billing')
        out = self.ok('open', BRANCH)
        self.assertIn('path: ../works/billing/billing-api (already open)', out)
        self.assertEqual(sorted(os.listdir(self.works)), ['billing'])

    def test_another_branch_in_that_path_is_refused(self):
        """A path open on feat/invoice-total: docs/invoice-total in the same work is refused, nothing changed."""
        self.ok('open', BRANCH)
        before = self.refs_of_origin()
        code, _, err = self.wb('open', 'docs/invoice-total', '--work', 'invoice-total')
        self.assertEqual(code, 1)
        self.assertEqual(err.strip(), f'refused: {self.path_of()} is open already on {BRANCH}, not '
                                      f'docs/invoice-total: use another <work>')  # fmt: skip
        self.assertEqual(self.refs_of_origin(), before)
        self.assertEqual(git(self.path_of(), 'branch', '--show-current'), BRANCH)

    def test_a_folder_that_is_no_work_branch_path_is_refused(self):
        """A folder at the path with no repository: refused as before."""
        os.makedirs(self.path_of())
        code, _, err = self.wb('open', BRANCH)
        self.assertEqual(code, 1)
        self.assertIn('exists already: a work branch is opened in a new path', err)

    def test_several_works_on_the_branch_is_a_usage_error(self):
        """The branch open in two works and no --work: exit 2 naming both."""
        self.ok('open', BRANCH, '--work', 'billing')
        self.ok('open', BRANCH, '--work', 'invoices', '--resume')
        code, _, err = self.wb('open', BRANCH)
        self.assertEqual(code, 2)
        self.assertIn('is open in several works (billing, invoices)', err)

    def test_the_request_and_the_language_are_recorded_again(self):
        """open --request on the path that exists links the request again; the language is carried again."""
        settings = os.path.join(self.root, '.claude', 'settings.local.json')
        os.makedirs(os.path.dirname(settings))
        with open(settings, 'w', encoding='utf-8') as handle:
            json.dump({'language': 'pt-BR'}, handle)
        language = {'from': '.claude/settings.local.json', 'to': '.claude/settings.local.json'}
        profile = self.write_profile('language.json', language=language)
        self.started('sample', profile=profile)
        self.ok('open', 'feat/sample', '--request', 'sample', profile=profile)
        record_file = os.path.join(self.works, 'sample', '.request')
        os.remove(record_file)
        os.remove(os.path.join(self.path_of('sample'), '.claude', 'settings.local.json'))
        out = self.ok('open', 'feat/sample', '--request', 'sample', profile=profile)
        self.assertIn('request: data/requests/doing/sample.md', out)
        self.assertIn('language: pt-BR', out)
        with open(record_file, encoding='utf-8') as handle:
            self.assertEqual(handle.read(), 'data/requests/doing/sample.md\n')

    def test_a_legacy_path_is_adopted_then_reopened(self):
        """A path recorded only under acme.*: open adopts it into branch.<name>.*, then reopens it, and a commit made
        there is scanned by the profile's scanner and pushed by the hook."""
        legacy = {'section': 'acme', 'keys': {'branch': 'branch', 'base': 'base', 'session': 'session'}}
        profile = self.write_profile('legacy.json', legacy_record=legacy)
        self.ok('open', BRANCH)
        path = self.path_of()
        for key in ('base', 'session', 'leave', 'scanner', 'kind', 'source'):
            git(path, 'config', '--local', '--unset-all', f'branch.{BRANCH}.{key}', check=False)
        git(path, 'config', '--local', 'acme.base', 'developer')
        git(path, 'config', '--local', 'acme.branch', BRANCH)
        code, out, err = self.wb('open', BRANCH, profile=profile, session='s-3')
        self.assertEqual(code, 0, err)
        self.assertIn(f'adopted: {path}: acme.* -> branch.{BRANCH}.*', err)
        self.assertIn('(already open)', out)
        self.assertEqual(git(path, 'config', '--local', f'branch.{BRANCH}.base'), 'developer')
        self.assertEqual(git(path, 'config', '--local', f'branch.{BRANCH}.session'), 's-3')
        sha = self.commit(path, 'invoice.txt', 'total\n')
        self.assertEqual(self.on_remote(), sha)

    def test_a_reopen_records_the_scanner_of_the_profile_again(self):
        """The hooks and the scanner follow the profile the path is reopened with; one that names none removes none."""
        self.ok('open', BRANCH)
        path, name = self.path_of(), f'branch.{BRANCH}.scanner'
        other = self.script('scan-other.sh', 'exit 0')
        self.ok('open', BRANCH, profile=self.write_profile('other.json', scanner=[other]))
        self.assertEqual(json.loads(git(path, 'config', '--local', name)), [other])
        self.ok('open', BRANCH, profile=self.write_profile('none.json', scanner=None))
        self.assertEqual(json.loads(git(path, 'config', '--local', name)), [other])

    def test_dry_run_of_a_reopen_changes_nothing(self):
        """--dry-run on the path that exists says it would reopen and installs nothing."""
        self.ok('open', BRANCH)
        hook = os.path.join(self.path_of(), '.git', 'hooks', 'pre-commit')
        os.remove(hook)
        out = self.ok('open', BRANCH, dry_run=True)
        self.assertIn(f'dry-run: would reopen {self.path_of()}', out)
        self.assertFalse(os.path.exists(hook))


class WayDownTest(EntryCase):
    """open --by flow: the path of a way down, a branch only the git flow creates (the stand-in's fix-<upper>-<sha12>/
    <slug>, into the branch below), its record, the merge it carries, status, --resume and the refusals."""

    def setUp(self):
        """A fix on qa and a change on developer that conflict on README.md, both on origin; self.fix: the fix's sha,
        self.down: the way down of it into developer."""
        super().setUp()
        if helpers.REAL:
            self.skipTest('the flow of the product reads a table of <type>/<slug> branches: it has no way down')
        git(self.root, 'switch', '-q', 'qa')
        self.fix = self.commit(self.root, 'README.md', '# billing-api, fixed on qa\n', 'fix: rate on qa')
        git(self.root, 'push', '-q', 'origin', 'qa')
        git(self.root, 'switch', '-q', 'developer')
        self.commit(self.root, 'README.md', '# billing-api, changed on developer\n', 'feat: readme')
        git(self.root, 'push', '-q', 'origin', 'developer')
        self.down = f'fix-qa-{self.fix[:12]}/rate'
        self.path = os.path.join(self.works, 'fix-rate-to-developer', 'billing-api')

    def test_open_without_by_flow_is_refused(self):
        """The way down with no --by flow: open asks check-create --by open, which refuses it; nothing created."""
        code, out, err = self.wb('open', self.down)
        self.assertEqual(code, 1, out + err)
        self.assertIn('only the flow creates it', err)
        self.assertFalse(os.path.exists(self.works))
        self.assertEqual(self.on_remote(self.down), '')

    def test_the_work_name_pattern_takes_the_way_down(self):
        """With the profile's work_name: a fix work that fits the pattern, and its <fix>-to-<lower> that fits too,
        opens; a pattern that takes the fix and not <fix>-to-<lower>, or a fix of another shape: exit 2 naming the
        pattern, nothing created."""
        narrow = self.write_profile('narrow.json', work_name={'pattern': '^fix-[a-z]+$', 'default': 'slug'})
        code, _, err = self.wb('open', self.down, '--by', 'flow', '--fix', 'fix-rate', profile=narrow)
        self.assertEqual((code, err.strip()), (2, 'error: <work> must match ^fix-[a-z]+$: fix-rate-to-developer'))
        code, _, err = self.wb('open', self.down, '--by', 'flow', '--fix', 'rate', profile=narrow)
        self.assertEqual((code, err.strip()), (2, 'error: <work> must match ^fix-[a-z]+$: rate'))
        self.assertFalse(os.path.exists(self.works))
        self.assertEqual(self.on_remote(self.down), '')
        wide = self.write_profile('wide.json', work_name={'pattern': '^fix-[a-z]+(-to-[a-z]+)?$'})
        out = self.ok('open', self.down, '--by', 'flow', '--fix', 'fix-rate', profile=wide)
        self.assertIn(f'opened: {self.down} at {self.path}', out)
        self.assertIn('fix-rate-to-developer: ', self.ok('status', 'fix-rate-to-developer', profile=wide))

    def test_open_carries_the_fix_and_leaves_the_merge(self):
        """--by flow --fix --carry: the path <fix>-to-<lower>, from developer, pushed, its record fix= and session;
        the merge of the fix started and not committed, its conflict printed; status names the unfinished merge."""
        out = self.ok('open', self.down, '--by', 'flow', '--fix', 'fix-rate', '--carry', self.fix, session='s-1')
        self.assertIn(f'opened: {self.down} at {self.path}', out)
        self.assertIn('base: developer (', out)
        self.assertIn('fix: fix-rate', out)
        self.assertIn(f'pushed: {self.down}', out)
        self.assertIn(f'carry: {self.fix[:12]} merged, not committed', out)
        self.assertIn('conflict: README.md\n', out)
        self.assertEqual(git(self.path, 'config', '--local', f'branch.{self.down}.fix'), 'fix-rate')
        self.assertEqual(git(self.path, 'config', '--local', f'branch.{self.down}.session'), 's-1')
        self.assertEqual(git(self.path, 'config', '--local', f'branch.{self.down}.base'), 'developer')
        self.assertEqual(self.on_remote(self.down), git(self.origin, 'rev-parse', 'developer'))
        self.assertEqual(git(self.path, 'rev-parse', 'MERGE_HEAD'), self.fix)
        keys = self.write_profile('keys.json', record_keys=['fix'])
        self.assertEqual(self.ok('record', 'fix-rate-to-developer', 'fix', profile=keys), 'fix=fix-rate\n')
        out = self.ok('status', 'fix-rate-to-developer')
        self.assertIn(f'  a merge not committed: {self.fix[:12]} (finish it: commit, or git merge --abort)', out)
        listed = json.loads(self.ok('status', '--json'))
        self.assertEqual(listed[0]['merging'], self.fix)
        with open(os.path.join(self.path, 'README.md'), 'w', encoding='utf-8') as handle:
            handle.write('# billing-api, fixed on qa and changed on developer\n')
        git(self.path, 'add', 'README.md')
        git(self.path, 'commit', '-q', '--no-edit')
        self.assertEqual(self.on_remote(self.down), git(self.path, 'rev-parse', 'HEAD'))
        self.assertNotIn('a merge not committed', self.ok('status', 'fix-rate-to-developer'))
        self.assertNotIn('merging', json.loads(self.ok('status', '--json'))[0])

    def test_a_clean_carry_prints_no_conflict(self):
        """A fix that merges cleanly: the merge is left uncommitted, no conflict line."""
        git(self.root, 'switch', '-q', '-c', 'side', f'{self.fix}^')
        clean = self.commit(self.root, 'rate.txt', 'rate\n', 'fix: rate file')
        git(self.root, 'switch', '-q', 'developer')
        down = f'fix-qa-{clean[:12]}/rate-file'
        out = self.ok('open', down, '--by', 'flow', '--fix', 'fix-file', '--carry', clean)
        self.assertIn(f'carry: {clean[:12]} merged, not committed', out)
        self.assertNotIn('conflict:', out)
        path = os.path.join(self.works, 'fix-file-to-developer', 'billing-api')
        self.assertEqual(git(path, 'rev-parse', 'MERGE_HEAD'), clean)

    def test_resume_from_the_remote_branch(self):
        """The way down already on the remote: refused with no --resume; --resume goes on from the remote's branch."""
        held = git(self.origin, 'rev-parse', 'developer')
        git(self.root, 'push', '-q', 'origin', f'{held}:refs/heads/{self.down}')
        code, out, err = self.wb('open', self.down, '--by', 'flow', '--fix', 'fix-rate')
        self.assertEqual(code, 1, out + err)
        self.assertIn('is on origin already', err)
        self.assertFalse(os.path.exists(self.path))
        out = self.ok('open', self.down, '--by', 'flow', '--fix', 'fix-rate', '--resume')
        self.assertIn(f'resumed: {self.down} from origin ({held[:12]})', out)
        self.assertEqual(git(self.path, 'config', '--local', f'branch.{self.down}.pushed'), held)
        self.assertEqual(git(self.path, 'config', '--local', f'branch.{self.down}.fix'), 'fix-rate')

    def test_reopen_records_again_and_starts_no_merge(self):
        """The same way down again: reopened, fix recorded, --carry not started (an attention line), nothing pushed."""
        self.ok('open', self.down, '--by', 'flow', '--fix', 'fix-rate')
        code, out, err = self.wb('open', self.down, '--by', 'flow', '--fix', 'fix-rate', '--carry', self.fix)
        self.assertEqual(code, 0, out + err)
        self.assertIn('path: ../works/fix-rate-to-developer/billing-api (already open)', out)
        self.assertIn(f'attention: --carry {self.fix[:12]} is not started', err)
        self.assertEqual(git(self.path, 'rev-parse', '-q', '--verify', 'MERGE_HEAD', check=False), '')
        self.assertEqual(git(self.path, 'config', '--local', f'branch.{self.down}.fix'), 'fix-rate')

    def test_refusals_and_usage(self):
        """Another type with --by flow, --fix or --carry with no --by flow, another --by, no --fix, --work, --repos or
        --request with --by flow: exit 2; a --carry that names no commit: exit 1; nothing created."""
        for args, code, said in (
            ((BRANCH, '--by', 'flow', '--fix', 'fix-rate'), 2, 'only the way down of a fix opens with --by flow'),
            ((self.down, '--fix', 'fix-rate'), 2, '--fix and --carry open the way down of a fix'),
            ((self.down, '--carry', self.fix), 2, '--fix and --carry open the way down of a fix'),
            ((self.down, '--by', 'open', '--fix', 'fix-rate'), 2, 'open --by takes flow'),
            ((self.down, '--by', 'flow'), 2, 'open --by flow needs --fix'),
            ((self.down, '--by', 'flow', '--fix', 'a b'), 2, 'not a work name'),
            ((self.down, '--by', 'flow', '--fix', 'fix-rate', '--work', 'w'), 2, 'takes no --work'),
            ((self.down, '--by', 'flow', '--fix', 'fix-rate', '--request', 'sample'), 2, 'takes no --request'),
            ((self.down, '--by', 'flow', '--fix', 'fix-rate', '--carry', 'nothing'), 1, 'is no commit of'),
        ):
            with self.subTest(args=args):
                got, out, err = self.wb('open', *args)
                self.assertEqual(got, code, out + err)
                self.assertIn(said, err)
                self.assertFalse(os.path.exists(self.works))
        refused = self.write_profile('refused.json', merge_refused={'down': 'fix'})
        code, _, err = self.wb('open', self.down, '--by', 'flow', '--fix', 'fix-rate', profile=refused)
        self.assertEqual(code, 2, err)
        self.assertIn("it is a fix of a permanent branch (the flow's type down)", err)

    def test_dry_run(self):
        """--dry-run: what it would open, record and merge; nothing created or pushed."""
        out = self.ok('open', self.down, '--by', 'flow', '--fix', 'fix-rate', '--carry', self.fix, dry_run=True)
        self.assertIn(f'dry-run: would open {self.down} at {self.path}', out)
        self.assertIn('the way down of fix-rate into developer', out)
        self.assertIn('dry-run: would record fix=fix-rate', out)
        self.assertIn(f'dry-run: would start the merge of {self.fix[:12]}', out)
        self.assertFalse(os.path.exists(self.works))
        self.assertEqual(self.on_remote(self.down), '')


class RecordCommandTest(EntryCase):
    """record: the keys of the record and the profile's record_keys; a legacy record adopted by status, push and
    close."""

    LEGACY = {'section': 'acme', 'keys': {'branch': 'branch', 'base': 'base', 'session': 'session',
                                          'pushed': 'pushed'}}  # fmt: skip

    def test_record_prints_and_sets(self):
        """open records start; record sets a key of the record and one of record_keys, prints them, removes one with
        key=; an unknown key is a usage error and nothing is written."""
        profile = self.write_profile('keys.json', record_keys=['fix', 'rc'])
        self.ok('open', BRANCH, profile=profile)
        path = self.path_of()
        start = git(self.origin, 'rev-parse', 'developer')
        self.assertEqual(git(path, 'config', '--local', f'branch.{BRANCH}.start'), start)
        self.assertIn('recorded: start=abc123', self.ok('record', 'invoice-total', 'start=abc123', profile=profile))
        self.assertEqual(git(path, 'config', '--local', f'branch.{BRANCH}.start'), 'abc123')
        self.ok('record', 'invoice-total', 'fix=2026-01-02-invoice', profile=profile)
        out = self.ok('record', 'invoice-total', 'fix', 'rc', 'start', profile=profile)
        self.assertEqual(out.splitlines(), ['fix=2026-01-02-invoice', 'rc=', 'start=abc123'])
        out = self.ok('record', 'invoice-total', profile=profile)
        self.assertIn(f'branch={BRANCH}', out)
        self.assertIn('base=developer', out)
        self.assertIn('fix=2026-01-02-invoice', out)
        self.assertIn('removed: fix', self.ok('record', 'invoice-total', 'fix=', profile=profile))
        self.assertEqual(git(path, 'config', '--local', f'branch.{BRANCH}.fix', check=False), '')
        code, _, err = self.wb('record', 'invoice-total', 'rc=1', 'unknown=1', profile=profile)
        self.assertEqual(code, 2, err)
        self.assertIn('not a key of the record: unknown', err)
        self.assertEqual(git(path, 'config', '--local', f'branch.{BRANCH}.rc', check=False), '')
        code, _, err = self.wb('record', 'invoice-total', 'fix=1')
        self.assertEqual(code, 2, err)

    def test_a_legacy_path_is_resumed_by_status_push_and_close(self):
        """A path whose record is only acme.* (an old command's, which names no scanner) is adopted by the first command
        that reads it: status shows its base, push and close work on its session and pushed sha, and what it pushes is
        scanned by the profile's scanner."""
        profile = self.write_profile('legacy.json', legacy_record=self.LEGACY)
        self.ok('open', BRANCH, session='s-1')
        path = self.path_of()
        for key in ('base', 'session', 'pushed', 'leave', 'scanner', 'kind', 'source', 'start'):
            value = git(path, 'config', '--local', f'branch.{BRANCH}.{key}', check=False)
            git(path, 'config', '--local', '--unset-all', f'branch.{BRANCH}.{key}', check=False)
            if key in ('base', 'session', 'pushed'):
                git(path, 'config', '--local', f'acme.{key}', value)
        git(path, 'config', '--local', 'acme.branch', BRANCH)
        pushed = git(path, 'config', '--local', 'acme.pushed')
        code, out, err = self.wb('status', 'invoice-total', profile=profile)
        self.assertEqual(code, 0, err)
        self.assertIn('base developer, ahead 0', out)
        self.assertEqual(err.splitlines(), [f'adopted: {path}: acme.* -> branch.{BRANCH}.*'])
        self.assertEqual(git(path, 'config', '--local', f'branch.{BRANCH}.session'), 's-1')
        self.assertEqual(git(path, 'config', '--local', f'branch.{BRANCH}.pushed'), pushed)
        self.assertEqual(git(path, 'config', '--local', 'acme.base'), 'developer')
        self.assertEqual(json.loads(git(path, 'config', '--local', f'branch.{BRANCH}.scanner')), [self.scan])
        self.script('scan.sh', 'exit 1')
        self.commit(path, 'rate.txt', 'rate\n')
        code, _, err = self.wb('push', 'invoice-total', profile=profile)
        self.assertEqual((code, self.on_remote()), (1, pushed), err)
        self.assertIn('a secret', err)
        self.script('scan.sh', 'exit 0')
        sha = self.commit(path, 'invoice.txt', 'total\n')
        self.assertEqual(self.on_remote(), sha)
        self.assertIn(f'pushed: {BRANCH} {sha[:12]}', self.ok('push', 'invoice-total', profile=profile))
        git(self.origin, 'update-ref', 'refs/heads/developer', sha)
        self.assertIn('closed: invoice-total', self.ok('close', 'invoice-total', profile=profile))

    def test_a_legacy_path_is_adopted_by_push_and_close_too(self):
        """With no status first, push adopts it and leaves; a dry-run close before writes nothing."""
        profile = self.write_profile('legacy.json', legacy_record={**self.LEGACY, 'default_base': 'developer'})
        self.ok('open', BRANCH)
        path = self.path_of()
        for key in ('base', 'session', 'pushed', 'scanner'):
            value = git(path, 'config', '--local', f'branch.{BRANCH}.{key}', check=False)
            git(path, 'config', '--local', '--unset-all', f'branch.{BRANCH}.{key}', check=False)
            if key in ('session', 'pushed') and value:
                git(path, 'config', '--local', f'acme.{key}', value)
        code, out, err = self.wb('close', 'invoice-total', profile=profile, dry_run=True)
        self.assertEqual(code, 0, out + err)
        self.assertIn('dry-run: would remove', out)
        self.assertIn(f'dry-run: would adopt: {path}: acme.* -> branch.{BRANCH}.*', err)
        self.assertEqual(git(path, 'config', '--local', f'branch.{BRANCH}.base', check=False), '')
        code, out, err = self.wb('push', 'invoice-total', profile=profile)
        self.assertEqual(code, 0, err)
        self.assertIn(f'adopted: {path}: acme.* -> branch.{BRANCH}.*', err)
        self.assertEqual(git(path, 'config', '--local', f'branch.{BRANCH}.base'), 'developer')


class RunTest(EntryCase):
    """run: the judge of place decides, the execution record keeps what ran."""

    def test_run_deny_and_ask(self):
        """A line that stays runs, its exit code passed through, recorded; a path outside is denied; a remote is
        refused with the recorded command; another session's work is denied."""
        self.ok('open', BRANCH, session='s-1')
        code, out, _ = self.wb('run', 'invoice-total', '--level', '1', '--', 'python3', '-c',
                               'print("billing-api ok"); raise SystemExit(3)', session='s-1')  # fmt: skip
        self.assertEqual((code, out), (3, 'billing-api ok\n'))
        steps = helpers.steps(self.root)
        self.assertEqual([(s['exit_code'], s['level']) for s in steps], [(3, 1)])
        code, _, err = self.wb('run', 'invoice-total', '--', 'touch', self.root + '/x', session='s-1')
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith('denied: '), err)
        self.assertIn(f'This session works on {BRANCH}', err)
        self.assertFalse(os.path.exists(os.path.join(self.root, 'x')))
        code, _, err = self.wb('run', 'invoice-total', '--', 'git', 'push', session='s-1')
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith('refused: '), err)
        self.assertIn(f'{helpers.RUN_RECORD} run --root {self.root}', err)
        code, _, err = self.wb('run', 'invoice-total', '--', 'ls', session='s-2')
        self.assertEqual(code, 1)
        self.assertIn('the work branch of another session', err)
        self.assertEqual(self.wb('run', 'invoice-total', '--', 'ls', session='s-1', dry_run=True)[0], 0)


class RunLevelTest(EntryCase):
    """run --level: what the execution record is given."""

    def setUp(self):
        """A work, and a profile whose execution record only writes the arguments it gets, one JSON list a line."""
        super().setUp()
        self.ok('open', BRANCH)
        self.log = os.path.join(self.base, 'recorder.log')
        recorder = os.path.join(self.base, 'recorder.py')
        with open(recorder, 'w', encoding='utf-8') as handle:
            handle.write(f'import json\nimport sys\n\nwith open({self.log!r}, "a", encoding="utf-8") as log:\n'
                         f'    log.write(json.dumps(sys.argv[1:]) + "\\n")\n')  # fmt: skip
        programs = {'git_flow': helpers.GIT_FLOW, 'guard_bash': helpers.GUARD_BASH, 'run_record': recorder,
                    'index_py': helpers.INDEX_PY, 'index_driver_lib': helpers.INDEX_DRIVER_LIB}  # fmt: skip
        self.recording = self.write_profile('recording.json', programs=programs)

    def given(self):
        """The arguments of each call of the execution record's run."""
        if not os.path.exists(self.log):
            return []
        with open(self.log, encoding='utf-8') as handle:
            return [argv for argv in map(json.loads, handle) if argv[0] == 'run']

    def test_a_number_or_production_is_given_as_it_is(self):
        """--level production and --level 2 reach the execution record as given."""
        for level in ('production', '2'):
            self.ok('run', 'invoice-total', '--level', level, '--', 'ls', profile=self.recording)
            self.assertEqual(self.given()[-1], ['run', '--root', self.root, '--clone', self.path_of(), '--script', 'ls',
                                                '--level', level, '--', 'ls'])  # fmt: skip

    def test_any_other_level_is_a_usage_error(self):
        """prod, 0, a negative number and a fraction: exit 2, nothing run."""
        for level in ('prod', '0', '-1', '1.5'):
            code, out, err = self.wb('run', 'invoice-total', '--level', level, '--', 'ls', profile=self.recording)
            self.assertEqual((code, out), (2, ''), (level, err))
            self.assertTrue(err.startswith('error: argument --level: '), err)
        self.assertEqual(self.given(), [])


class RequestsTest(EntryCase):
    """open --request, merged, discard, drop and index, on a data root inside the work repository."""

    def test_start_open_and_merged(self):
        """open --request starts the request in the work branch and links the work; merged records the move to dev
        in the work branch, pushed by its hook."""
        self.assertIn('chore(requests): start sample', self.ok('open', 'feat/sample', '--request', 'sample',
                                                                session='s-1'))  # fmt: skip
        self.assertEqual(self.status_on_origin('sample'), 'to-do')
        message = git(self.origin, 'log', '-1', '--format=%B', 'feat/sample')
        self.assertTrue(message.endswith('[#automatic-agent-commit]'), message)
        self.assertIn('request=data/requests/doing/sample.md', self.ok('status', 'sample'))
        code, _, err = self.wb('open', 'feat/sample-again', '--request', 'sample')
        self.assertEqual(code, 1)
        self.assertIn('is in progress in', err)
        out = self.ok('merged', 'sample')
        self.assertIn('merged: request:sample recorded in feat/sample', out)
        path = self.path_of('sample')
        self.assertEqual(git(path, 'log', '-1', '--format=%s'), 'chore(requests): merged sample into developer')
        self.assertEqual(self.on_remote('feat/sample'), git(path, 'rev-parse', 'HEAD'))
        self.assertIn('recorded merged already', self.ok('merged', 'sample'))

    def test_a_path_in_the_folder_of_another_status(self):
        """open --request with the path of the to-do folder of a request in doing: exit 1 naming where it is, nothing
        created; the path of its doing folder opens the work linked to it."""
        self.started('request:sample')
        to_do = os.path.join(self.data, 'requests', 'to-do', 'sample.md')
        want = ('refused: request:sample is doing (data/requests/doing/sample.md), not in data/requests/to-do/; '
                'nothing was created')  # fmt: skip
        for argv in (('open', 'feat/sample', '--request', to_do),):
            code, _, err = self.wb(*argv)
            self.assertEqual((code, err.strip()), (1, want), argv)
        self.assertFalse(os.path.exists(os.path.join(self.works, 'sample')))
        doing = os.path.join(self.data, 'requests', 'doing', 'sample.md')
        self.ok('open', 'feat/sample', '--request', os.path.relpath(doing))
        self.assertIn('request=data/requests/doing/sample.md', self.ok('status', 'sample'))
        self.assertIn('recorded in feat/sample', self.ok('merged', 'sample', '--request', 'request:sample.md'))

    def test_discard_puts_the_request_back(self):
        """discard removes the work whatever it holds and puts its request back to to-do in its branch, pushed; the
        branch stays."""
        self.ok('open', 'feat/sample', '--request', 'sample')
        self.commit(self.path_of('sample'), 'invoice.txt', 'total\n')
        out = self.ok('discard', 'sample')
        self.assertIn('chore(requests): put back sample', out)
        self.assertIn('request: data/requests/to-do/sample.md (to-do again, in feat/sample', out)
        text = git(self.origin, 'show', 'feat/sample:data/requests/index.json')
        self.assertEqual(next(i['status'] for i in json.loads(text)['items'] if i['name'] == 'sample'), 'to-do')
        self.assertFalse(os.path.exists(os.path.join(self.works, 'sample')))
        self.assertNotEqual(self.on_remote('feat/sample'), '')

    def test_close_says_a_request_still_in_progress(self):
        """A work whose request is still in doing closes with an attention line after "closed:"; once its request
        left doing, none."""
        self.started('sample')
        self.ok('open', 'feat/sample', '--request', 'sample')
        sha = self.commit(self.path_of('sample'), 'invoice.txt', 'total\n')
        git(self.origin, 'update-ref', 'refs/heads/developer', sha)
        code, out, err = self.wb('close', 'sample')
        self.assertEqual(code, 0, out + err)
        self.assertIn('closed: sample', out)
        self.assertIn('attention: request:sample is still in progress (doing)', err)
        git(self.root, 'pull', '-q', '--ff-only', 'origin', 'developer')
        self.started('other', '--start-anyway')
        self.ok('open', 'feat/other', '--request', 'other')
        self.ok('merged', 'other')
        path = self.path_of('other')
        git(self.origin, 'update-ref', 'refs/heads/developer', git(path, 'rev-parse', 'HEAD'))
        git(self.root, 'pull', '-q', '--ff-only', 'origin', 'developer')
        self.assertEqual(self.status_on_origin('other'), 'dev')
        code, out, err = self.wb('close', 'other')
        self.assertEqual(code, 0, out + err)
        self.assertIn('closed: other', out)
        self.assertNotIn('still in progress', err)

    def test_a_merged_branch_stays_on_the_remote_while_the_folder_does(self):
        """The folder goes first, then the remote branch: a folder that cannot be removed leaves the branch there."""
        self.ok('open', 'feat/sample')
        sha = self.commit(self.path_of('sample'), 'invoice.txt', 'total\n')
        git(self.origin, 'update-ref', 'refs/heads/developer', sha)
        code = ('import runpy, sys\nsys.path.insert(0, sys.argv.pop(1))\nfrom workbranch import life\n'
                'life.remove_folder = lambda folder: False\nsys.argv = sys.argv[1:]\n'
                'runpy.run_path(sys.argv[0], run_name="__main__")\n')  # fmt: skip
        folder = os.path.dirname(os.path.dirname(ENTRY))
        words = [sys.executable, '-I', '-B', '-c', code, folder, ENTRY, '--profile', self.profile, 'close', 'sample']
        done = subprocess.run(words, capture_output=True, text=True, stdin=subprocess.DEVNULL, check=False)
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn('could not be removed in full: run close again', done.stderr)
        self.assertNotEqual(self.on_remote('feat/sample'), '')

    def test_start_over_keeps_the_request_in_doing(self):
        """start-over deletes the branch, removes the work, leaves the request in doing and prints the next open."""
        self.started('sample')
        self.ok('open', 'feat/sample', '--request', 'sample')
        self.commit(self.path_of('sample'), 'invoice.txt', 'total\n')
        out = self.ok('start-over', 'sample')
        self.assertNotIn('put back', out)
        self.assertIn('started over: sample; request:sample stays in progress', out)
        self.assertIn('next: open feat/sample --request sample', out)
        self.assertEqual(self.status_on_origin('sample'), 'doing')
        self.assertEqual(self.on_remote('feat/sample'), '')
        self.assertFalse(os.path.exists(os.path.join(self.works, 'sample')))
        self.ok('open', 'feat/sample', '--request', 'sample')

    def test_drop_and_index(self):
        """drop moves a request in to-do to dropped with its reason, in a work branch of its own; one in doing is
        refused; index passes through."""
        self.started('sample')
        code, _, err = self.wb('drop', 'sample', '--reason', 'replaced')
        self.assertEqual(code, 1)
        self.assertIn('only a request in to-do drops', err)
        self.ok('drop', 'other', '--reason', 'replaced by  sample', '--substitute', 'sample')
        self.assertEqual(self.status_on_origin('other'), 'to-do')
        body = git(self.origin, 'log', '-1', '--format=%B', 'docs/drop-other')
        self.assertIn('- reason: replaced by sample\n- substitute: sample', body)
        out = self.ok('index', '--work', 'drop-other', 'show', 'request:other', '--json')
        self.assertEqual(json.loads(out)['item']['status'], 'dropped')
        code, _, _ = self.wb('index', 'show', 'request:none', '--json')
        self.assertEqual(code, 2)

    def test_drop_needs_a_drop_rule_in_the_index_configuration(self):
        """An index configuration with no drop rule for requests: the drop is refused by the index program's drop,
        exit 1, naming the missing rule, nothing committed or pushed, the request still in to-do."""
        with open(helpers.INDEX_CONFIG, encoding='utf-8') as handle:
            config = json.load(handle)
        del config['kinds']['request']['drop']
        file = os.path.join(self.base, 'no-drop.json')
        with open(file, 'w', encoding='utf-8') as handle:
            json.dump(config, handle)
        profile = self.write_profile('no-drop-profile.json', index_config=file)
        before = git(self.origin, 'rev-parse', 'developer')
        code, out, err = self.wb('drop', 'other', '--reason', 'replaced', profile=profile)
        self.assertEqual(code, 1, out + err)
        self.assertIn('index drop request:other refused: the configuration has no drop for request', err)
        self.assertEqual(git(self.origin, 'rev-parse', 'developer'), before)
        self.assertEqual(self.status_on_origin('other'), 'to-do')


class StartTest(OwnRoot, EntryCase):
    """start, on a data root of its own with a bare origin: the commit made in a temporary clone of that origin and
    pushed from it, the checkout following; held by its order, its branch, the forms of a request, and a start a
    stopped run left unpushed in the checkout, never sent by the next transition."""

    def test_start_held_by_its_order(self):
        """other waits for sample: refused naming the decision; --start-anyway starts it, the reason in the body."""
        code, _, err = self.wb('start', 'other')
        self.assertEqual(code, 1)
        self.assertIn("request:other starts only with the person's decision: after request:sample (in to-do)", err)
        self.assertEqual(self.status_on_origin('other'), 'to-do')
        self.started('other', '--start-anyway')
        self.assertEqual(self.status_on_origin('other'), 'doing')
        self.assertIn("started by the person's decision", git(self.origin, 'log', '-1', '--format=%B', 'developer'))

    def test_start_names_its_branch(self):
        """start --branch: the body line, then the next open with the program's name (or the profile's command)."""
        out = self.ok('start', 'sample', '--branch', 'feat/sample')
        self.assertEqual(out.splitlines()[-1], 'request: data/requests/doing/sample.md (in progress); next: '
                                               'workbranch.py open feat/sample --request sample')  # fmt: skip
        self.assertEqual(
            git(self.origin, 'log', '-1', '--format=%b', 'developer').strip(), '- in progress on the branch feat/sample'
        )
        named = self.write_profile('named.json', command='bash tools/work.sh')
        out = self.ok('start', 'other', '--branch', 'fix/other', '--start-anyway', profile=named)
        self.assertTrue(out.endswith('; next: bash tools/work.sh open fix/other --request other\n'), out)
        body = git(self.origin, 'log', '-1', '--format=%b', 'developer')
        self.assertTrue(
            body.startswith("- in progress on the branch fix/other\n- started by the person's decision"), body
        )

    def test_start_with_no_branch(self):
        """With no --branch: no body, and the next open leaves the branch to be written."""
        lines = self.ok('start', 'sample').splitlines()
        self.assertTrue(lines[-1].endswith(' open <type>/<slug> --request sample'), lines)
        self.assertEqual(git(self.origin, 'log', '-1', '--format=%b', 'developer').strip(), '')

    def test_start_refuses_a_branch_the_profile_does_not_take(self):
        """A type outside the profile's branch_types, or a branch the flow refuses: exit 1, nothing moved; the dry
        run checks it too and names the next open."""
        before = git(self.origin, 'rev-parse', 'developer')
        narrow = self.write_profile('narrow.json', branch_types=['feat', 'fix'])
        for argv in (('--branch', 'docs/sample'), ('--branch', 'developer')):
            code, out, err = self.wb('start', 'sample', *argv, profile=narrow)
            self.assertEqual(code, 1, out + err)
            self.assertEqual(out, '')
        self.assertIn(
            'not one of the types accepted here: feat, fix',
            self.wb('start', 'sample', '--branch', 'docs/sample', profile=narrow)[2],
        )
        self.assertEqual(self.wb('start', 'sample', '--branch', 'docs/sample', profile=narrow, dry_run=True)[0], 1)
        self.assertEqual(git(self.origin, 'rev-parse', 'developer'), before)
        self.assertEqual(self.status_on_origin('sample'), 'to-do')
        out = self.ok('start', 'sample', '--branch', 'feat/sample', profile=narrow, dry_run=True)
        self.assertEqual(out.splitlines()[-1], 'dry-run: next: workbranch.py open feat/sample --request sample')

    def test_the_forms_of_a_request_give_the_same_commit(self):
        """start with <name>, <name>.md, request:<name> and the file's path (absolute, relative) makes the same commit
        (title, body, change); request:<name>.md.txt, another kind and a path out of to-do and doing exit 2."""
        before = git(self.origin, 'rev-parse', 'developer')
        file = os.path.join(self.data, 'requests', 'to-do', 'sample.md')
        made = []
        for form in ('sample', 'sample.md', 'request:sample', 'request:sample.md', file, os.path.relpath(file)):
            self.assertIn('chore(requests): start sample', self.ok('start', form), form)
            made.append((git(self.origin, 'log', '-1', '--format=%B', 'developer'),
                         git(self.origin, 'diff', before, 'developer')))  # fmt: skip
            git(self.origin, 'update-ref', 'refs/heads/developer', before)
            git(self.root, 'reset', '-q', '--hard', before)
        self.assertEqual(len(set(made)), 1, made)
        self.assertIn('data/requests/doing/sample.md', made[0][1])
        other = os.path.join(self.data, 'requests', 'dev', 'sample.md')
        for form in ('request:sample.md.txt', 'sample.md.txt', 'plan:sample', 'sample!', other, 'requests/x.md'):
            code, _, err = self.wb('start', form)
            self.assertEqual(code, 2, (form, err))
            self.assertTrue(err.startswith('error: '), err)
        self.assertEqual(git(self.origin, 'rev-parse', 'developer'), before)

    def stopped_start(self, name='sample'):
        """The start of a request committed on the root's developer and never pushed (its push failed); its sha."""
        done = helpers.index(self.data, 'move', f'request:{name}', 'doing')
        self.assertEqual(done.returncode, 0, done.stderr)
        git(self.root, 'add', '-A', 'data')
        git(self.root, 'commit', '-q', '-m', f'chore(requests): start {name}')
        return git(self.root, 'rev-parse', 'HEAD')

    def test_a_start_left_unpushed_is_never_pushed(self):
        """A start a stopped run left on the checkout's branch: the next transition never pushes it; the drop is made
        on origin's developer alone and pushed, the checkout stays on its own commit, one attention line."""
        before = git(self.origin, 'rev-parse', 'developer')
        left = self.stopped_start()
        code, out, err = self.wb('drop', 'other', '--reason', 'replaced')
        self.assertEqual(code, 0, out + err)
        self.assertNotIn('pushed: chore(requests): start sample', out)
        assert_left_alone(self, self.root, self.origin, left, before, 'chore(requests): drop other', err)
        self.assertEqual((self.status_on_origin('sample'), self.status_on_origin('other')), ('to-do', 'dropped'))

    def test_a_start_left_unpushed_with_no_scanner(self):
        """The same with no scanner in the profile: the commit left is never read, the drop goes alone."""
        self.profile = self.write_profile(scanner=None)
        before = git(self.origin, 'rev-parse', 'developer')
        left = self.stopped_start()
        code, out, err = self.wb('drop', 'other', '--reason', 'replaced')
        self.assertEqual(code, 0, out + err)
        self.assertNotIn('only with a scanner', err)
        assert_left_alone(self, self.root, self.origin, left, before, 'chore(requests): drop other', err)

    def stopped_start_anyway(self, accepted):
        """The start of other by the person's decision, accepted written by hand as the accepted of the history entry
        of its move, committed and never pushed; its sha."""
        done = helpers.index(self.data, 'move', 'request:other', 'doing', '--start-anyway')
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn('accepted: ', done.stdout)
        file = os.path.join(self.data, 'requests', 'index.json')
        with open(file, encoding='utf-8') as handle:
            data = json.load(handle)
        item = next(item for item in data['items'] if item['name'] == 'other')
        if item.get('history'):
            item['history'][-1]['accepted'] = accepted
        else:
            item['history'] = [{'from': 'to-do', 'to': 'doing', 'accepted': accepted}]
        with open(file, 'w', encoding='utf-8') as handle:
            json.dump(data, handle, indent=2)
            handle.write('\n')
        git(self.root, 'add', '-A', 'data')
        git(self.root, 'commit', '-q', '-m', 'chore(requests): start other')
        return git(self.root, 'rev-parse', 'HEAD')

    def test_a_start_anyway_left_unpushed_never_leaves(self):
        """A start left unpushed whose history entry holds a key in accepted: never pushed, so its key never leaves;
        the start of sample made on origin's developer alone, scanned and pushed."""
        self.profile = self.write_profile(
            scanner=[self.script('scan.sh', 'if git -C "$1" log -p $2 | grep -q "^+.*AKIA"; then '
                                            'echo "scan: a key"; exit 1; fi; exit 0')])  # fmt: skip
        before = git(self.origin, 'rev-parse', 'developer')
        left = self.stopped_start_anyway('order; key AKIA0000')
        code, out, err = self.wb('start', 'sample')
        self.assertEqual(code, 0, out + err)
        assert_left_alone(self, self.root, self.origin, left, before, 'chore(requests): start sample', err)
        self.assertEqual((self.status_on_origin('sample'), self.status_on_origin('other')), ('doing', 'to-do'))
        self.assertNotIn('AKIA', git(self.origin, 'log', '-p', 'developer'))


class TestPointsTest(OwnRoot, EntryCase):
    """The profile's test_points: a shell command line run at each moment of a transition commit, from the repository
    it is made in (a data root of its own: the temporary clone of its remote), its output and exit code ignored."""

    MOMENTS = ('after_checks', 'after_operation', 'before_commit', 'before_push', 'at_push')

    def mover(self, once):
        """A shell command line that pushes another commit to origin's developer from a clone of its own: every time,
        or only the first time (once)."""
        other = os.path.join(self.base, 'other')
        git(self.base, 'clone', '-q', self.origin, other)
        flag = os.path.join(self.base, 'moved.flag')
        script = self.script('move.sh', (f'[ -e "{flag}" ] && exit 0\n' if once else '') + (
            f'touch "{flag}"\n'
            f'git -C "{other}" fetch -q origin\n'
            f'git -C "{other}" reset -q --hard origin/developer\n'
            f'git -C "{other}" commit -q --allow-empty -m "moved elsewhere"\n'
            f'git -C "{other}" push -q origin HEAD:refs/heads/developer'))  # fmt: skip
        return f'"{script}"'

    def test_each_moment_runs_once_in_order_from_the_repository(self):
        """Every moment set: each line runs once, in the order of the transition, from the temporary clone of the
        remote of the repository holding the data root; their output and a failing exit change nothing: the start is
        pushed as without them."""
        log = os.path.join(self.base, 'moments.log')
        lines = {m: f'printf "%s %s\\n" {m} "$(pwd -P)" >>"{log}"; echo noise; echo noise >&2; exit 7'
                 for m in self.MOMENTS}  # fmt: skip
        profile = self.write_profile('points.json', test_points=lines)
        code, out, err = self.wb('start', 'sample', profile=profile)
        self.assertEqual(code, 0, out + err)
        self.assertNotIn('noise', out + err)
        clone = re.escape(os.path.join(os.path.realpath(self.root), '.git', 'workbranch-moves.'))
        with open(log, encoding='utf-8') as handle:
            found = handle.read().splitlines()
        self.assertEqual([line.split(' ')[0] for line in found], list(self.MOMENTS))
        for line in found:
            self.assertRegex(line, rf' {clone}[^/]+/acme-data$')
        self.assertEqual(self.status_on_origin('sample'), 'doing')
        self.assertEqual(git(self.root, 'rev-parse', 'developer'), git(self.origin, 'rev-parse', 'developer'))

    def test_before_push_moving_the_remote_every_time_is_refused(self):
        """before_push moves origin's developer: the push is refused, the commit undone, made again once on the moved
        remote; moved again there: refused, rolled back, nothing of the start anywhere, as when the remote moves for
        real."""
        profile = self.write_profile('points.json', test_points={'before_push': self.mover(once=False)})
        code, out, err = self.wb('start', 'sample', profile=profile)
        self.assertEqual(code, 1, out + err)
        self.assertIn('origin/developer moved during the push: developer fast-forwarded to it', err)
        self.assertIn('origin/developer moved again during the push: rolled back; nothing was pushed', err)
        self.assertEqual(git(self.origin, 'log', '-1', '--format=%s', 'developer'), 'moved elsewhere')
        self.assertEqual(self.status_on_origin('sample'), 'to-do')
        self.assertNotIn('chore(requests): start sample', git(self.root, 'log', '--format=%s', 'developer'))
        self.assertTrue(os.path.isfile(os.path.join(self.data, 'requests', 'to-do', 'sample.md')))
        self.assertEqual(git(self.root, 'status', '--porcelain'), '')

    def test_before_push_moving_the_remote_once_is_made_again(self):
        """before_push moves origin's developer once: the first push refused and its commit undone, then made again
        on the moved remote and pushed."""
        profile = self.write_profile('points.json', test_points={'before_push': self.mover(once=True)})
        code, out, err = self.wb('start', 'sample', profile=profile)
        self.assertEqual(code, 0, out + err)
        self.assertIn('origin/developer moved during the push: developer fast-forwarded to it', err)
        self.assertEqual(git(self.origin, 'log', '-2', '--format=%s', 'developer').splitlines(),
                         ['chore(requests): start sample', 'moved elsewhere'])  # fmt: skip
        self.assertEqual(self.status_on_origin('sample'), 'doing')

    def test_a_profile_with_no_test_points_and_the_usage_errors(self):
        """No test_points: the start as before, nothing more printed; an unknown moment, a value that is not a
        non-empty string, or not an object: exit 2."""
        code, out, err = self.wb('start', 'sample')
        self.assertEqual(code, 0, out + err)
        self.assertEqual(err, '')
        for value in ({'at_merge': 'true'}, {'before_push': ['true']}, {'before_push': ' '}, ['before_push']):
            code, _, err = self.wb('status', profile=self.write_profile('bad.json', test_points=value))
            self.assertEqual(code, 2, (value, err))
            self.assertIn('the profile test_points is an object of: after_checks, after_operation, before_commit, '
                          'before_push, at_push', err)  # fmt: skip


class RepairTest(OwnRoot, EntryCase):
    """repair: a request delivered with a step not done back to doing; every step done, another status, no reason,
    refused; a repair left unpushed never pushed by the next transition."""

    STEPS = '[{"id": "step1", "status": "done"}, {"id": "step2", "status": "to-do"}]'

    def setUp(self):
        """sample delivered (dev) with step2 not done, on origin's developer."""
        super().setUp()
        self.deliver('sample', self.STEPS)

    def deliver(self, name, steps):
        """Moves request:name to dev with the steps given, committed and pushed to origin's developer."""
        for args in (('set', f'request:{name}', f'steps={steps}'), ('move', f'request:{name}', 'dev')):
            done = helpers.index(self.data, *args)
            self.assertEqual(done.returncode, 0, done.stderr)
        git(self.root, 'add', '-A', 'data')
        git(self.root, 'commit', '-q', '-m', f'chore: deliver {name}')
        git(self.root, 'push', '-q', 'origin', 'developer')

    def test_a_delivered_request_with_a_step_not_done(self):
        """One commit, pushed, its title and reason; the request in doing; the next step named."""
        before = git(self.origin, 'rev-parse', 'developer')
        out = self.ok('repair', 'sample', '--reason', 'step2  was never done', session='s-1')
        self.assertIn('chore(requests): repair sample: ', out)
        self.assertIn('repaired: request:sample dev -> doing', out)
        self.assertIn('next step of request:sample: step2 (to-do)', out)
        self.assertIn('request: data/requests/doing/sample.md (in progress again); next: workbranch.py open '
                      '<type>/<slug> --request sample, a new work branch', out)  # fmt: skip
        self.assertEqual(git(self.origin, 'rev-parse', 'developer^'), before)
        self.assertEqual(git(self.origin, 'rev-parse', 'developer'), git(self.root, 'rev-parse', 'HEAD'))
        self.assertEqual(git(self.origin, 'log', '-1', '--format=%B', 'developer').strip(),
                         'chore(requests): repair sample\n\n- reason: step2 was never done\n\n'
                         '[#automatic-agent-commit]')  # fmt: skip
        self.assertEqual(self.status_on_origin('sample'), 'doing')
        if helpers.REAL:
            text = git(self.origin, 'show', 'developer:data/requests/index.json')
            item = next(i for i in json.loads(text)['items'] if i['name'] == 'sample')
            want = {'from': 'dev', 'to': 'doing', 'reason': 'step2 was never done', 'repair': True}
            self.assertEqual(item['history'][-1], want)

    def test_the_next_step_in_the_profile_word(self):
        """With the profile's steps, the line of the next step uses its word."""
        words = {'statuses': ['to-do', 'doing', 'done'], 'unit': 'stage', 'merge': '/merge'}
        out = self.ok(
            'repair', 'sample', '--reason', 'step2 left', profile=self.write_profile('words.json', steps=words)
        )
        self.assertIn('next stage of request:sample: step2 (to-do)', out)

    def test_refusals(self):
        """Every step done, another status, an unknown request: exit 1; no reason or a blank one: exit 2; nothing
        committed or pushed."""
        self.deliver('other', '[{"id": "step1", "status": "done"}]')
        before = git(self.origin, 'rev-parse', 'developer')
        for args, code, said in (
            (('other', '--reason', 'r'), 1, 'every step of request:other is done on origin/developer'),
            (('sample',), 2, 'repair needs --reason <text>'),
            (('sample', '--reason', '  '), 2, 'repair needs --reason <text>'),
            (('none', '--reason', 'r'), 1, 'request:none cannot be repaired'),
        ):
            with self.subTest(args=args):
                got, out, err = self.wb('repair', *args)
                self.assertEqual(got, code, out + err)
                self.assertIn(said, err)
        self.ok('repair', 'sample', '--reason', 'step2 left')
        before = git(self.origin, 'rev-parse', 'developer')
        code, out, err = self.wb('repair', 'sample', '--reason', 'again')
        self.assertEqual(code, 1, out + err)
        self.assertIn('request:sample is in doing on origin/developer, not dev: only a request in dev with a step not '
                      'done is repaired', err)  # fmt: skip
        self.assertEqual(git(self.origin, 'rev-parse', 'developer'), before)
        self.assertEqual(git(self.root, 'rev-parse', 'HEAD'), before)
        self.assertEqual(git(self.root, 'status', '--porcelain'), '')

    def test_dry_run(self):
        """--dry-run: the checks and what it would commit, nothing committed."""
        before = git(self.origin, 'rev-parse', 'developer')
        out = self.ok('repair', 'sample', '--reason', 'r', dry_run=True)
        self.assertIn('dry-run: would commit chore(requests): repair sample on origin/developer', out)
        self.assertEqual((git(self.origin, 'rev-parse', 'developer'), git(self.root, 'rev-parse', 'HEAD')),
                         (before, before))  # fmt: skip

    def test_a_repair_left_unpushed_is_never_pushed(self):
        """A repair a stopped run left on the checkout's branch: the next transition never pushes it, the drop alone
        on origin's developer, the checkout as it was."""
        before = git(self.origin, 'rev-parse', 'developer')
        done = helpers.index(self.data, 'move', 'request:sample', 'doing', '--repair', '--reason', 'step2 left')
        self.assertEqual(done.returncode, 0, done.stderr)
        git(self.root, 'add', '-A', 'data')
        git(self.root, 'commit', '-q', '-m', 'chore(requests): repair sample', '-m', '- reason: step2 left')
        left = git(self.root, 'rev-parse', 'HEAD')
        code, out, err = self.wb('drop', 'other', '--reason', 'replaced')
        self.assertEqual(code, 0, out + err)
        assert_left_alone(self, self.root, self.origin, left, before, 'chore(requests): drop other', err)
        self.assertEqual((self.status_on_origin('sample'), self.status_on_origin('other')), ('dev', 'dropped'))


class DropTest(OwnRoot, EntryCase):
    """drop: the reason and the substitute optional, --by, a plan, a request a work records, a drop left unpushed
    (never pushed by the next transition)."""

    def body_on_origin(self):
        """The title and body of the last commit of origin's developer."""
        return git(self.origin, 'log', '-1', '--format=%B', 'developer').strip()

    def history_of(self, spec):
        """The last history entry of spec in origin's developer (the real index keeps it; the stand-in keeps none)."""
        kind, _, name = spec.partition(':')
        text = git(self.origin, 'show', f'developer:data/{kind}s/index.json')
        item = next(i for i in json.loads(text)['items'] if (i['kind'], i['name']) == (kind, name))
        return (item.get('history') or [{}])[-1]

    def test_no_reason(self):
        """No --reason: one transition commit with no reason line, exit 0; a blank reason is none."""
        before = git(self.origin, 'rev-parse', 'developer')
        self.assertIn('chore(requests): drop other: ', self.ok('drop', 'other'))
        self.assertEqual(self.body_on_origin(), 'chore(requests): drop other')
        self.assertEqual(git(self.origin, 'rev-parse', 'developer^'), before)
        self.assertEqual(self.status_on_origin('other'), 'dropped')
        if helpers.REAL:
            self.assertEqual(self.history_of('request:other'), {'from': 'to-do', 'to': 'dropped'})
        self.ok('drop', 'request:sample', '--reason', '   ')
        self.assertEqual(self.body_on_origin(), 'chore(requests): drop sample')

    def test_reason_and_substitute_or_by(self):
        """--reason with --substitute: both lines, as before; --by is the same option; both given: a usage error."""
        code, _, err = self.wb('drop', 'other', '--substitute', 'sample', '--by', 'sample')
        self.assertEqual(code, 2, err)
        self.ok('drop', 'other', '--reason', 'replaced', '--by', 'sample')
        self.assertEqual(self.body_on_origin(),
                         'chore(requests): drop other\n\n- reason: replaced\n- substitute: sample')  # fmt: skip
        if helpers.REAL:
            self.assertEqual(self.history_of('request:other'),
                             {'from': 'to-do', 'to': 'dropped', 'reason': 'replaced', 'by': 'sample'})  # fmt: skip
        self.ok('drop', 'sample', '--substitute', 'other')
        self.assertEqual(
            self.body_on_origin(),
            'chore(requests): drop sample\n\n- substitute: other\n'
            '- moved: request:other after sample -> none (the substitute itself)',
        )

    def add_more(self, *requests):
        """Adds requests in to-do ((name, field=value...) each), committed and pushed."""
        for name, *fields in requests:
            path = os.path.join(self.data, 'requests', 'to-do', f'{name}.md')
            with open(path, 'w', encoding='utf-8') as handle:
                handle.write(f'# {name} of billing-api\n')
            done = helpers.index(self.data, 'add', 'request', name, 'ready=true', *fields)
            self.assertEqual(done.returncode, 0, done.stderr)
        git(self.root, 'add', '-A')
        git(self.root, 'commit', '-q', '-m', 'chore: more requests')
        git(self.root, 'push', '-q', 'origin', 'developer')

    def item_on_origin(self, name):
        """request:name in the index of origin's developer."""
        text = git(self.origin, 'show', 'developer:data/requests/index.json')
        return next(item for item in json.loads(text)['items'] if item['name'] == name)

    def test_by_moves_the_references(self):
        """drop a --by d: b's after [a required] becomes [d required], c's notWith [a] becomes [d], e naming both a
        and d keeps one entry for d, the stronger; one commit, shape ok, pushed, its body one line per item moved."""
        self.add_more(('a',), ('d',), ('b', 'after={"a": "required"}'), ('c', 'notWith={"a": "required"}'),
                      ('e', 'after={"a": "required", "d": "suggested"}'))  # fmt: skip
        before = git(self.origin, 'rev-parse', 'developer')
        moves = ['moved: request:b after a -> d', 'moved: request:c notWith a -> d', 'moved: request:e after a -> d']
        out = self.ok('drop', 'a', '--by', 'd', dry_run=True).splitlines()
        self.assertTrue(out[1].startswith('would be moved: request:a to-do -> dropped ('), out)
        self.assertEqual(out[2:], [f'would be {line}' for line in moves])
        self.assertEqual((git(self.origin, 'rev-parse', 'developer'), git(self.root, 'status', '--porcelain')),
                         (before, ''))  # fmt: skip
        out = self.ok('drop', 'a', '--by', 'd')
        self.assertIn('chore(requests): drop a: ', out)
        self.assertTrue(out.splitlines()[-4].startswith('moved: request:a to-do -> dropped ('), out)
        self.assertEqual(out.splitlines()[-3:], moves)
        self.assertEqual(git(self.origin, 'rev-parse', 'developer^'), before)
        self.assertEqual(git(self.root, 'rev-parse', 'developer'), git(self.origin, 'rev-parse', 'developer'))
        self.assertEqual(
            self.body_on_origin(),
            'chore(requests): drop a\n\n- substitute: d\n'
            '- moved: request:b after a -> d\n- moved: request:c notWith a -> d\n'
            '- moved: request:e after a -> d',
        )
        self.assertEqual(self.status_on_origin('a'), 'dropped')
        self.assertEqual(self.item_on_origin('b')['after'], {'d': 'required'})
        self.assertEqual(self.item_on_origin('c')['notWith'], {'d': 'required'})
        self.assertEqual(self.item_on_origin('e')['after'], {'d': 'required'})

    def test_no_by_keeps_the_references(self):
        """drop a with no --by: b and c unchanged."""
        self.add_more(('a',), ('b', 'after={"a": "required"}'), ('c', 'notWith={"a": "required"}'))
        self.ok('drop', 'a', '--reason', 'gone')
        self.assertEqual(self.body_on_origin(), 'chore(requests): drop a\n\n- reason: gone')
        self.assertEqual(self.item_on_origin('b')['after'], {'a': 'required'})
        self.assertEqual(self.item_on_origin('c')['notWith'], {'a': 'required'})

    def test_a_drop_by_left_unpushed(self):
        """A drop --by a stopped run committed and never pushed, its references moved: the next transition never
        pushes it, the start alone on origin's developer."""
        self.add_more(('a',), ('b', 'after={"a": "required"}'))
        before = git(self.origin, 'rev-parse', 'developer')
        done = helpers.index(self.data, 'drop', 'request:a', '--by', 'd')
        self.assertEqual(done.returncode, 0, done.stderr)
        git(self.root, 'add', '-A', 'data')
        git(self.root, 'commit', '-q', '-m', 'chore(requests): drop a', '-m',
            '- substitute: d\n- moved: request:b after a -> d')  # fmt: skip
        left = git(self.root, 'rev-parse', 'HEAD')
        code, out, err = self.wb('start', 'sample')
        self.assertEqual(code, 0, out + err)
        assert_left_alone(self, self.root, self.origin, left, before, 'chore(requests): start sample', err)
        self.assertEqual(self.status_on_origin('a'), 'to-do')

    def test_a_plan(self):
        """A plan in planning drops, "chore(plans): drop <name>"; dropped again it is refused; with no planning status
        in the profile, a plan is a usage error, and so is another kind."""
        code, _, err = self.wb('drop', 'plan:idea')
        self.assertEqual(code, 2, err)
        self.assertIn('plans are not dropped', err)
        self.assertEqual(self.wb('drop', 'step:idea')[0], 2)
        self.profile = self.write_profile(requests={**STATUSES, 'planning': 'planning', 'promoted': 'promoted'})
        path = os.path.join(self.data, 'plans', 'planning', 'idea.md')
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write('# idea of billing-api\n')
        self.assertEqual(helpers.index(self.data, 'add', 'plan', 'idea').returncode, 0)
        git(self.root, 'add', '-A')
        git(self.root, 'commit', '-q', '-m', 'chore: a plan')
        git(self.root, 'push', '-q', 'origin', 'developer')
        self.ok('drop', 'plan:idea', '--reason', 'out of scope')
        self.assertEqual(self.body_on_origin(), 'chore(plans): drop idea\n\n- reason: out of scope')
        code, _, err = self.wb('drop', 'plan:idea')
        self.assertEqual(code, 1, err)

    def test_a_request_a_work_records(self):
        """A request a work records is refused naming the work, nothing committed."""
        self.started('sample')
        self.ok('open', 'feat/sample', '--request', 'sample')
        before = git(self.origin, 'rev-parse', 'developer')
        code, _, err = self.wb('drop', 'sample')
        self.assertEqual(code, 1, err)
        self.assertIn('request:sample is recorded by the work sample', err)
        self.assertEqual(git(self.origin, 'rev-parse', 'developer'), before)

    def test_a_drop_with_no_reason_left_unpushed(self):
        """A drop with no reason a stopped run committed and never pushed: the next transition never pushes it."""
        before = git(self.origin, 'rev-parse', 'developer')
        done = helpers.index(self.data, 'drop', 'request:other')
        self.assertEqual(done.returncode, 0, done.stderr)
        git(self.root, 'add', '-A', 'data')
        git(self.root, 'commit', '-q', '-m', 'chore(requests): drop other')
        left = git(self.root, 'rev-parse', 'HEAD')
        code, out, err = self.wb('start', 'sample')
        self.assertEqual(code, 0, out + err)
        assert_left_alone(self, self.root, self.origin, left, before, 'chore(requests): start sample', err)
        self.assertEqual(self.status_on_origin('other'), 'to-do')


class ArchiveTest(OwnRoot, EntryCase):
    """archive: one transition commit moving the requests and plans in a final status to the archive."""

    def setUp(self):
        """The profile names the statuses of a plan too; the data root holds, besides sample and other in to-do, the
        requests a and b in main and the plan p in promoted, committed and pushed (with finals=True)."""
        super().setUp()
        self.profile = self.write_profile(requests={**STATUSES, 'planning': 'planning', 'promoted': 'promoted'})

    def finals(self):
        """Adds a and b in main and p in promoted, committed and pushed."""
        for kind, name, first, final in (('request', 'a', 'requests/to-do', 'main'),
                                         ('request', 'b', 'requests/to-do', 'main'),
                                         ('plan', 'p', 'plans/planning', 'promoted')):  # fmt: skip
            path = os.path.join(self.data, first, f'{name}.md')
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='utf-8') as handle:
                handle.write(f'# {name} of billing-api\n')
            for args in (('add', kind, name), ('move', f'{kind}:{name}', final)):
                done = helpers.index(self.data, *args)
                self.assertEqual(done.returncode, 0, done.stderr)
        git(self.root, 'add', '-A')
        git(self.root, 'commit', '-q', '-m', 'chore: the finals')
        git(self.root, 'push', '-q', 'origin', 'developer')

    def archived_on_origin(self):
        """The kind:name of each item in the archive's index of origin's developer, sorted."""
        text = git(self.origin, 'show', 'developer:data/archive/index.json', check=False)
        return sorted(f'{i["kind"]}:{i["name"]}' for i in json.loads(text)['items']) if text else []

    def test_two_requests_and_a_plan(self):
        """Two requests in main and a promoted plan: one commit moving the three, with the README, pushed; the body
        lists each one."""
        self.finals()
        before = git(self.origin, 'rev-parse', 'developer')
        out = self.ok('archive', session='s-1')
        self.assertIn('chore(archive): archive 2 requests and 1 plans: ', out)
        self.assertIn('\nmoved: request:a main -> archived (', out)
        self.assertRegex(out, r'\narchived: .*request 2')
        self.assertEqual(git(self.origin, 'rev-parse', 'developer^'), before)
        self.assertEqual(self.archived_on_origin(), ['plan:p', 'request:a', 'request:b'])
        body = git(self.origin, 'log', '-1', '--format=%b', 'developer')
        self.assertEqual(
            body.splitlines()[:4],
            [
                '- plan:p promoted -> archived',
                '- request:a main -> archived',
                '- request:b main -> archived',
                '- archive/README.md written',
            ],
        )
        self.assertTrue(body.endswith('[#automatic-agent-commit]'), body)
        self.assertIn('# archive', git(self.origin, 'show', 'developer:data/archive/README.md'))
        self.assertEqual(git(self.root, 'status', '--porcelain'), '')
        self.assertIn('nothing to archive', self.ok('archive'))

    def test_nothing_to_archive(self):
        """Nothing in a final status: "nothing to archive", exit 0, no commit."""
        before = git(self.origin, 'rev-parse', 'developer')
        code, out, err = self.wb('archive')
        self.assertEqual((code, out.strip()), (0, 'nothing to archive'), err)
        self.assertEqual(git(self.origin, 'rev-parse', 'developer'), before)
        self.assertEqual(git(self.root, 'rev-parse', 'HEAD'), before)

    def test_a_file_not_committed_stays(self):
        """A file not committed in the data root's repository, outside the move: the archive is pushed from the
        temporary clone; the checkout stays as it was, one line naming the file."""
        self.finals()
        before = git(self.origin, 'rev-parse', 'developer')
        with open(os.path.join(self.root, 'notes.txt'), 'w', encoding='utf-8') as handle:
            handle.write('x\n')
        code, out, err = self.wb('archive')
        self.assertEqual(code, 0, out + err)
        self.assertIn(stays_line(self.root, left='notes.txt'), err)
        self.assertEqual(git(self.origin, 'rev-parse', 'developer^'), before)
        self.assertEqual(git(self.root, 'rev-parse', 'HEAD'), before)
        self.assertEqual(git(self.root, 'status', '--porcelain'), '?? notes.txt')
        self.assertTrue(os.path.isfile(os.path.join(self.data, 'requests', 'main', 'a.md')))

    def stopped_archive(self, readme):
        """The archive of the finals, its README written by hand with readme, committed as a stopped run leaves it and
        never pushed; its sha."""
        done = helpers.index(self.data, 'archive')
        self.assertEqual(done.returncode, 0, done.stderr)
        with open(os.path.join(self.data, 'archive', 'README.md'), 'w', encoding='utf-8') as handle:
            handle.write(readme)
        git(self.root, 'add', '-A', 'data')
        git(self.root, 'commit', '-q', '-m', 'chore(archive): archive 2 requests and 1 plans', '-m',
            '- plan:p promoted -> archived\n- request:a main -> archived\n- request:b main -> archived\n'
            '- archive/README.md written')  # fmt: skip
        return git(self.root, 'rev-parse', 'HEAD')

    def test_an_archive_left_unpushed_never_leaves(self):
        """An archive a stopped run committed and never pushed, its README holding a key: the next transition never
        pushes it, so the key never leaves; the drop alone on origin's developer, the checkout as it was."""
        self.finals()
        self.profile = self.write_profile(
            scanner=[self.script('scan.sh', 'if git -C "$1" log -p $2 | grep -q "^+.*AKIA"; then '
                                            'echo "scan: a key"; exit 1; fi; exit 0')],
            requests={**STATUSES, 'planning': 'planning', 'promoted': 'promoted'})  # fmt: skip
        before = git(self.origin, 'rev-parse', 'developer')
        left = self.stopped_archive('# archive\n\nkey AKIA0000\n')
        code, out, err = self.wb('drop', 'other', '--reason', 'replaced')
        self.assertEqual(code, 0, out + err)
        assert_left_alone(self, self.root, self.origin, left, before, 'chore(requests): drop other', err)
        self.assertEqual(self.archived_on_origin(), [])
        self.assertNotIn('AKIA', git(self.origin, 'log', '-p', 'developer'))

    def test_one_kind_days_dry_run_and_usage(self):
        """--dry-run says what it would commit and changes nothing; --days 1 finds nothing newer; --plans moves the
        plan alone; --plans with --requests is a usage error."""
        self.finals()
        before = git(self.origin, 'rev-parse', 'developer')
        out = self.ok('archive', dry_run=True)
        self.assertIn('dry-run: would commit chore(archive): archive 2 requests and 1 plans on origin/developer', out)
        self.assertIn('  request:a main -> archived', out)
        self.assertIn('\nwould be moved: request:a main -> archived (', out)
        self.assertRegex(out, r'\nwould be archived: .*request 2')
        self.assertEqual(git(self.root, 'status', '--porcelain'), '')
        self.assertEqual(self.ok('archive', '--days', '1').strip(), 'nothing to archive')
        self.assertEqual(git(self.origin, 'rev-parse', 'developer'), before)
        self.assertIn('chore(archive): archive 0 requests and 1 plans', self.ok('archive', '--plans'))
        self.assertEqual(self.archived_on_origin(), ['plan:p'])
        self.assertEqual(self.wb('archive', '--plans', '--requests')[0], 2)


class ReleaseTest(EntryCase):
    """release: the requests a publication reached moved to a released status, by a transition commit (a data root of
    its own), staged in a release path (a data root inside the work repository), or a commit checked (--check)."""

    def setUp(self):
        """Two commits of billing-api, first held by origin's developer and second not; sample and other delivered
        (dev), sample recording first and other second, in the root's data root and in the data repository acme-data
        (its own bare origin)."""
        super().setUp()
        self.first = git(self.root, 'rev-parse', 'HEAD')
        self.second = self.commit(self.root, 'invoice.txt', 'total\n')
        git(self.root, 'reset', '-q', '--hard', self.first)
        self.deliver(self.data)
        git(self.root, 'add', '-A')
        git(self.root, 'commit', '-q', '-m', 'chore: delivered')
        git(self.root, 'push', '-q', 'origin', 'developer')
        self.own, self.own_origin = self.repo('acme-data', permanents=('developer',))
        self.add_requests(self.own)
        self.deliver(self.own)
        git(self.own, 'add', '-A')
        git(self.own, 'commit', '-q', '-m', 'chore: the requests')
        git(self.own, 'push', '-q', 'origin', 'developer')
        self.own_profile = self.write_profile('own.json', data_root={'in': 'own', 'repository': '../acme-data',
                                                                     'path': '.', 'branch': 'developer',
                                                                     'remote': 'origin'})  # fmt: skip

    def deliver(self, data):
        """sample and other moved to dev, recording first and second of billing-api."""
        for name, sha in (('sample', self.first), ('other', self.second)):
            for args in (('move', f'request:{name}', 'dev'),
                         ('set', f'request:{name}', f'repos=[{{"name":"billing-api","sha":"{sha}"}}]')):  # fmt: skip
                done = helpers.index(data, *args)
                self.assertEqual(done.returncode, 0, done.stderr)

    def status_in(self, repo, rev, name, index='requests/index.json'):
        """The status of request:name in an index at rev of repo."""
        text = git(repo, 'show', f'{rev}:{index}')
        return next(item['status'] for item in json.loads(text)['items'] if item['name'] == name)

    def test_one_reached_one_stays_by_a_transition_commit(self):
        """A data root of its own: sample reached moves to qa in one commit, pushed, its body naming the move; other
        stays, with why; again: nothing reached, exit 3, nothing committed."""
        at = f'{self.root}={self.first}'
        out = self.ok('release', 'qa', '--at', at, profile=self.own_profile, session='s-1')
        self.assertIn('chore(requests): promote 1 requests to qa: ', out)
        self.assertIn(f'request:other stays: billing-api at {self.first[:12]} does not hold its commit '
                      f'{self.second[:12]}', out)  # fmt: skip
        self.assertIn('promoted: request:sample dev -> qa', out)
        self.assertEqual(git(self.own_origin, 'log', '-1', '--format=%s', 'developer'),
                         'chore(requests): promote 1 requests to qa')  # fmt: skip
        body = git(self.own_origin, 'log', '-1', '--format=%b', 'developer')
        self.assertTrue(body.startswith('- request:sample dev -> qa'), body)
        self.assertEqual((self.status_in(self.own_origin, 'developer', 'sample'),
                          self.status_in(self.own_origin, 'developer', 'other')), ('qa', 'dev'))  # fmt: skip
        sha = git(self.own_origin, 'rev-parse', 'developer')
        code, out, err = self.wb('release', 'qa', '--at', at, profile=self.own_profile)
        self.assertEqual(code, 3, out + err)
        self.assertIn('nothing reached', out)
        self.assertIn('request:other stays: ', out)
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer'), sha)
        self.assertIn('shape: ok', self.ok('release', 'qa', '--at', at, '--check', sha, profile=self.own_profile))

    def checkout_commit(self, name, text, message='docs(requests): the execution block'):
        """A commit of the checkout of acme-data, not pushed, writing text into the file name (relative to it);
        returns its sha."""
        return self.commit(self.own, name, text, message=message)

    def taken_line(self, before, head):
        """The line of a release that took the commits of the checkout before..head."""
        return (f'with the commits of the checkout of acme-data/ on the files it moves: 1 (git -C {self.own} log '
                f'{before}..{head})')  # fmt: skip

    def test_release_takes_the_checkout_commits_on_the_moved_files(self):
        """A commit of the checkout, not pushed, on the file of a request the release moves: taken into the move,
        pushed with it, the checkout fast-forwarded."""
        before = git(self.own_origin, 'rev-parse', 'developer')
        head = self.checkout_commit('requests/dev/sample.md', '# sample of billing-api\n\n## Execution\n')
        out = self.ok('release', 'qa', '--at', f'{self.root}={self.first}', profile=self.own_profile)
        self.assertIn(self.taken_line(before, head), out)
        self.assertIn('promoted: request:sample dev -> qa', out)
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer^'), head)
        self.assertIn('## Execution', git(self.own_origin, 'show', 'developer:requests/qa/sample.md'))
        self.assertEqual(git(self.own, 'rev-parse', 'HEAD'), git(self.own_origin, 'rev-parse', 'developer'))

    def test_release_leaves_a_commit_on_another_path(self):
        """A commit of the checkout on another file: not taken, never pushed; the move alone, the checkout as it was,
        one attention line."""
        before = git(self.own_origin, 'rev-parse', 'developer')
        head = self.checkout_commit('notes.txt', 'a note\n', message='docs: a note')
        code, out, err = self.wb('release', 'qa', '--at', f'{self.root}={self.first}', profile=self.own_profile)
        self.assertEqual(code, 0, out + err)
        self.assertNotIn('with the commits of the checkout', out)
        assert_left_alone(self, self.own, self.own_origin, head, before, 'chore(requests): promote 1 requests to qa',
                          err)  # fmt: skip

    def test_release_main_takes_qa_files_too(self):
        """release main: a commit of the checkout on the file of a request in qa is taken too."""
        at = f'{self.root}={self.first}'
        self.ok('release', 'qa', '--at', at, profile=self.own_profile)
        before = git(self.own_origin, 'rev-parse', 'developer')
        self.assertEqual(git(self.own, 'rev-parse', 'HEAD'), before)
        head = self.checkout_commit('requests/qa/sample.md', '# sample of billing-api\n\n## Execution\n')
        out = self.ok('release', 'main', '--at', at, profile=self.own_profile)
        self.assertIn(self.taken_line(before, head), out)
        self.assertEqual(self.status_in(self.own_origin, 'developer', 'sample'), 'main')
        self.assertIn('## Execution', git(self.own_origin, 'show', 'developer:requests/main/sample.md'))

    def test_release_refuses_when_the_taken_commits_do_not_merge(self):
        """The checkout's commit and the remote's change the same file differently: refused, nothing moved or
        pushed, the checkout as it was."""
        self.checkout_commit('requests/dev/sample.md', '# sample of billing-api\n\nThe checkout.\n')
        clone = os.path.join(self.base, 'elsewhere')
        git(self.base, 'clone', '-q', '-b', 'developer', self.own_origin, clone)
        remote = self.commit(clone, 'requests/dev/sample.md', '# sample of billing-api\n\nThe remote.\n',
                             message='docs(requests): elsewhere')  # fmt: skip
        git(clone, 'push', '-q', 'origin', 'developer')
        head = git(self.own, 'rev-parse', 'HEAD')
        code, out, err = self.wb('release', 'qa', '--at', f'{self.root}={self.first}', profile=self.own_profile)
        self.assertEqual(code, 1, out + err)
        self.assertIn('the commits of the checkout of acme-data/ on the files this move takes do not merge with '
                      'developer: nothing moved', err)  # fmt: skip
        self.assertEqual((git(self.own_origin, 'rev-parse', 'developer'), git(self.own, 'rev-parse', 'HEAD')),
                         (remote, head))  # fmt: skip
        self.assertEqual(git(self.own, 'status', '--porcelain'), '')

    def noted(self, name):
        """Adds a field to the entry of request:name in the index of acme-data on disk, not committed (another
        session's change); returns the bytes of that index after it."""
        path = os.path.join(self.own, 'requests', 'index.json')
        with open(path, encoding='utf-8') as handle:
            index = json.load(handle)
        next(item for item in index['items'] if item['name'] == name)['note'] = 'another session'
        with open(path, 'w', encoding='utf-8') as handle:
            json.dump(index, handle, indent=2)
        with open(path, 'rb') as handle:
            return handle.read()

    def test_moves_alone_with_another_entry_not_committed(self):
        """Another session's change, not committed, to the entry of other: the commit holds the move of sample alone,
        built from the remote's index, pushed from the temporary clone; the checkout stays as it was, HEAD and files,
        the change still on disk, one attention line naming the index."""
        disk = self.noted('other')
        head = git(self.own, 'rev-parse', 'HEAD')
        code, out, err = self.wb('release', 'qa', '--at', f'{self.root}={self.first}', profile=self.own_profile)
        self.assertEqual(code, 0, out + err)
        self.assertIn('promoted: request:sample dev -> qa', out)
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer^'), head)
        committed = json.loads(git(self.own_origin, 'show', 'developer:requests/index.json'))['items']
        self.assertEqual([item.get('note') for item in committed], [None, None])
        self.assertEqual(git(self.own_origin, 'diff', '--name-only', '--no-renames', 'developer^', 'developer').split(),
                         ['requests/dev/sample.md', 'requests/index.json', 'requests/qa/sample.md'])  # fmt: skip
        self.assertIn(stays_line(self.own, left='requests/index.json'), err)
        self.assertEqual(git(self.own, 'rev-parse', 'HEAD'), head)
        with open(os.path.join(self.own, 'requests', 'index.json'), 'rb') as handle:
            self.assertEqual(handle.read(), disk)
        self.assertEqual(git(self.own, 'status', '--porcelain'), 'M requests/index.json')
        self.assertTrue(os.path.isfile(os.path.join(self.own, 'requests', 'dev', 'sample.md')))

    def test_another_session_changed_an_entry_it_moves(self):
        """Another session's change, not committed, to the entry of sample, which the release moves: it never stops
        the release; the move pushed without that change, the checkout as it was, the change on disk as it was. With
        no remote: the commit made from what HEAD holds, the change kept on disk on top of it, one line saying so."""
        tip = git(self.own_origin, 'rev-parse', 'developer')
        disk = self.noted('sample')
        code, out, err = self.wb('release', 'qa', '--at', f'{self.root}={self.first}', profile=self.own_profile)
        self.assertEqual(code, 0, out + err)
        self.assertIn('promoted: request:sample dev -> qa', out)
        pushed = {i['name']: i for i in json.loads(git(self.own_origin, 'show', 'developer:requests/index.json'))[
            'items']}  # fmt: skip
        self.assertEqual((pushed['sample']['status'], pushed['sample'].get('note')), ('qa', None))
        self.assertEqual(git(self.own, 'rev-parse', 'HEAD'), tip)
        self.assertIn(stays_line(self.own, left='requests/index.json'), err)
        with open(os.path.join(self.own, 'requests', 'index.json'), 'rb') as handle:
            self.assertEqual(handle.read(), disk)
        local = self.write_profile('local.json', data_root={'in': 'own', 'repository': '../acme-data', 'path': '.',
                                                            'branch': 'developer', 'remote': None})  # fmt: skip
        git(self.own, 'checkout', '-q', '--', 'requests/index.json')
        git(self.own, 'merge', '-q', '--ff-only', 'origin/developer')
        self.noted('other')
        at = f'{self.root}={self.second}'
        out = self.ok('release', 'qa', '--at', at, profile=local)
        self.assertIn("requests/index.json kept its change not committed (another session's?), on top of the moves",
                      out)  # fmt: skip
        committed = {i['name']: i for i in json.loads(git(self.own, 'show', 'HEAD:requests/index.json'))['items']}
        self.assertEqual((committed['other']['status'], committed['other'].get('note')), ('qa', None))
        with open(os.path.join(self.own, 'requests', 'index.json'), encoding='utf-8') as handle:
            on_disk = {i['name']: i for i in json.load(handle)['items']}
        self.assertEqual((on_disk['other']['status'], on_disk['other'].get('note')), ('qa', 'another session'))
        self.assertEqual(git(self.own, 'status', '--porcelain'), 'M requests/index.json')

    def test_a_release_left_unpushed_is_never_pushed(self):
        """A release commit a stopped run made and never pushed: the next transition never pushes it. The commit left
        bears a date of its own, so the release made again of the same move within the same second is no commit of the
        same sha."""
        before = git(self.own_origin, 'rev-parse', 'developer')
        done = helpers.index(self.own, 'move', 'request:sample', 'qa')
        self.assertEqual(done.returncode, 0, done.stderr)
        git(self.own, 'add', '-A')
        git(
            self.own,
            'commit',
            '-q',
            '--date=2001-01-01T00:00:00+0000',
            '-m',
            'chore(requests): promote 1 requests to qa',
            '-m',
            '- request:sample dev -> qa',
        )
        left = git(self.own, 'rev-parse', 'HEAD')
        code, out, err = self.wb('release', 'qa', '--at', f'{self.root}={self.first}', profile=self.own_profile)
        self.assertEqual(code, 0, out + err)
        assert_left_alone(self, self.own, self.own_origin, left, before, 'chore(requests): promote 1 requests to qa',
                          err)  # fmt: skip

    def test_staged_in_a_release_path_and_checked(self):
        """A data root inside the work repository: the moves written and staged in the release path, nothing else;
        a version commit of them with a file outside the data root passes --check; one with an extra file in the data
        root is refused."""
        path = os.path.join(self.base, 'release', 'billing-api')
        git(self.base, 'clone', '-q', '-b', 'developer', self.origin, path)
        at = f'{self.root}={self.first}'
        code, out, err = self.wb('release', 'qa', '--at', at)
        self.assertEqual(code, 2, out + err)
        self.assertIn('--stage <path>', err)
        out = self.ok('release', 'qa', '--at', at, '--stage', path)
        self.assertIn('staged: request:sample dev -> qa', out)
        self.assertIn('request:other stays: ', out)
        self.assertEqual(
            git(path, 'diff', '--cached', '--name-only', '--no-renames').splitlines(),
            ['data/requests/dev/sample.md', 'data/requests/index.json', 'data/requests/qa/sample.md'],
        )
        self.assertEqual(git(path, 'status', '--porcelain', '--untracked-files=all', '--no-renames').splitlines(),
                         ['D  data/requests/dev/sample.md', 'M  data/requests/index.json',
                          'A  data/requests/qa/sample.md'])  # fmt: skip
        with open(os.path.join(path, 'CHANGELOG.md'), 'w', encoding='utf-8') as handle:
            handle.write('# 1.0.0\n')
        git(path, 'add', 'CHANGELOG.md')
        git(path, 'commit', '-q', '-m', 'chore(release): 1.0.0')
        out = self.ok('release', 'qa', '--at', at, '--stage', path, '--check', 'HEAD')
        self.assertIn('shape: ok', out)
        git(path, 'reset', '-q', '--soft', 'HEAD^')
        with open(os.path.join(path, 'data', 'notes.txt'), 'w', encoding='utf-8') as handle:
            handle.write('x\n')
        git(path, 'add', '-A')
        git(path, 'commit', '-q', '-m', 'chore(release): 1.0.0')
        code, out, err = self.wb('release', 'qa', '--at', at, '--stage', path, '--check', 'HEAD')
        self.assertEqual(code, 1, out + err)
        self.assertIn('data/notes.txt: changed by the commit, and not a file of this operation', err)

    def test_nothing_reached_and_usage(self):
        """No request reached in a release path: exit 3, nothing staged; a status that is no released one, --stage
        with a data root of its own: exit 2."""
        path = os.path.join(self.base, 'release', 'billing-api')
        git(self.base, 'clone', '-q', '-b', 'developer', self.origin, path)
        code, out, err = self.wb('release', 'qa', '--at', f'{self.root}={self.first}^', '--stage', path)
        self.assertEqual(code, 3, out + err)
        self.assertEqual(git(path, 'status', '--porcelain'), '')
        self.assertEqual(self.wb('release', 'dev', '--at', f'{self.root}={self.first}', '--stage', path)[0], 2)
        self.assertEqual(self.wb('release', 'qa', '--at', f'{self.root}={self.first}', '--stage', path,
                                 profile=self.own_profile)[0], 2)  # fmt: skip

    def test_staged_in_a_release_path_opened_by_open(self):
        """A release path open --release opened: the moves staged there, the version commit made on its detached
        HEAD by its hooks, checked, and nothing pushed."""
        tip = git(self.origin, 'rev-parse', 'developer')
        self.ok('open', '--release', 'qa', '--at', tip)
        path = os.path.join(self.works, 'release-qa', 'billing-api')
        refs = git(self.origin, 'for-each-ref')
        out = self.ok('release', 'qa', '--at', f'{self.root}={self.first}', '--stage', path)
        self.assertIn('staged: request:sample dev -> qa', out)
        git(path, 'commit', '-q', '-m', 'chore(release): 1.0.0')
        self.assertEqual(git(path, 'rev-parse', 'HEAD^'), tip)
        self.assertIn('shape: ok', self.ok('release', 'qa', '--at', f'{self.root}={self.first}', '--stage', path,
                                           '--check', 'HEAD'))  # fmt: skip
        self.assertEqual(git(self.origin, 'for-each-ref'), refs)


class ReleasePathTest(EntryCase):
    """open --release: a release path, HEAD detached at a commit the remote holds, no branch; a commit there pushes
    nothing and a push from it is refused; its status line; close once the version commit is in <remote>/<base>; the
    refusals, and what does not apply to it (the lease delete, the push, merged, start over, the stop check)."""

    def setUp(self):
        """A profile whose record_keys name tags and candidate; self.tip: origin's developer; self.path: the path of
        the work release-qa."""
        super().setUp()
        self.keys = self.write_profile('release.json', record_keys=['tags', 'candidate'])
        self.flow_key = self.write_profile('flow-key.json', record_keys=['tags', 'flow'])
        self.tip = git(self.origin, 'rev-parse', 'developer')
        self.path = os.path.join(self.works, 'release-qa', 'billing-api')

    def open_release(self, *more, **kwargs):
        """Opens the release path of qa at self.tip with the tags and candidate number; returns its stdout."""
        return self.ok('open', '--release', 'qa', '--at', self.tip, '--set', 'tags=v1.0.0-rc.1', '--set',
                       'candidate=1', *more, profile=self.keys, **kwargs)  # fmt: skip

    def test_a_release_path_of_the_old_command(self):
        """A checkout whose record is only acme.* and holds the old key of a release: a commit there pushes nothing, a
        push from it and merged are refused, status shows its base, close waits for its commit to be in it and keeps
        what is not committed."""
        legacy = {'section': 'acme', 'keys': {'branch': 'branch', 'base': 'base'}, 'release': 'flow'}
        profile = self.write_profile('legacy.json', legacy_record=legacy)
        self.ok('open', BRANCH, profile=profile)
        path = self.path_of()
        git(path, 'config', '--local', '--remove-section', f'branch.{BRANCH}')
        git(path, 'switch', '-q', '--detach')
        for key, value in (('branch', 'promote-qa'), ('base', 'qa'), ('flow', 'promote-qa')):
            git(path, 'config', '--local', f'acme.{key}', value)
        refs = git(self.origin, 'for-each-ref')
        self.commit(path, 'VERSION', '1.0.0-rc.1\n')
        done = subprocess.run(['git', '-C', path, 'push', 'origin', f'HEAD:refs/heads/{BRANCH}'], capture_output=True,
                              text=True, check=False)  # fmt: skip
        self.assertNotEqual(done.returncode, 0, done.stderr)
        self.assertIn('a release path pushes nothing: its publication does', done.stderr)
        for words in (('push', 'invoice-total'), ('merged', 'invoice-total'), ('close', 'invoice-total')):
            code, out, err = self.wb(*words, profile=profile)
            self.assertEqual(code, 1, out + err)
        self.assertIn('flow=qa', self.ok('status', 'invoice-total', profile=profile))
        self.assertEqual(git(self.origin, 'for-each-ref'), refs)
        git(self.origin, 'fetch', '-q', path, 'HEAD:refs/heads/qa')
        with open(os.path.join(path, 'VERSION'), 'a', encoding='utf-8') as handle:
            handle.write('draft\n')
        code, out, err = self.wb('close', 'invoice-total', profile=profile)
        self.assertEqual(code, 1, out + err)
        self.assertIn('files changed and not committed', err)
        self.assertTrue(os.path.isdir(path))

    def config(self, key):
        """A key of the release section of the path's own configuration."""
        return git(self.path, 'config', '--local', f'release.{key}')

    def test_open_a_commit_there_and_a_push_refused(self):
        """Opened: HEAD detached at the tip, no local branch, the record; a commit on the detached HEAD passes its
        hooks and pushes nothing; a push from it, and the push command, are refused; the remote never moved."""
        refs = git(self.origin, 'for-each-ref')
        out = self.open_release(session='s-1')
        self.assertIn(f'opened: a release path for qa at {self.path}', out)
        self.assertIn(f'head: {self.tip} (detached, no branch;', out)
        self.assertIn('recorded: tags=v1.0.0-rc.1', out)
        self.assertEqual(git(self.path, 'symbolic-ref', '-q', 'HEAD', check=False), '')
        self.assertEqual(git(self.path, 'rev-parse', 'HEAD'), self.tip)
        self.assertEqual(git(self.path, 'for-each-ref', 'refs/heads'), '')
        for key, value in (('base', 'qa'), ('flow', 'qa'), ('kind', 'release'), ('tags', 'v1.0.0-rc.1'),
                           ('candidate', '1'), ('session', 's-1'), ('start', self.tip)):  # fmt: skip
            self.assertEqual(self.config(key), value, key)
        version = self.commit(self.path, 'VERSION', '1.0.0-rc.1\n', 'chore(release): v1.0.0-rc.1')
        self.assertEqual(git(self.path, 'rev-parse', 'HEAD^'), self.tip)
        self.assertEqual(git(self.origin, 'for-each-ref'), refs)
        done = subprocess.run(['git', '-C', self.path, 'push', 'origin', 'HEAD:refs/heads/qa'], capture_output=True,
                              text=True, check=False)  # fmt: skip
        self.assertNotEqual(done.returncode, 0, done.stderr)
        self.assertIn('a release path pushes nothing: its publication does', done.stderr)
        code, out, err = self.wb('push', 'release-qa')
        self.assertEqual(code, 1, out + err)
        self.assertIn('a release path pushes nothing: its publication does', err)
        self.assertEqual(git(self.origin, 'for-each-ref'), refs)
        out = self.ok('record', 'release-qa', profile=self.keys)
        self.assertIn('branch=\n', out)
        self.assertIn('flow=qa\n', out)
        self.assertIn('candidate=1\n', out)
        self.assertEqual(self.ok('record', 'release-qa', 'flow', profile=self.keys), 'flow=qa\n')
        stop = subprocess.run([sys.executable, '-I', '-B', ENTRY, '--profile', self.keys, 'stop-check'],
                              input='{"session_id": "s-1"}', capture_output=True, text=True, check=False)  # fmt: skip
        self.assertEqual((stop.returncode, stop.stdout), (0, ''), stop.stderr)
        for given in (('--request', 'sample'), ()):
            code, out, err = self.wb('merged', 'release-qa', *given)
            self.assertEqual(code, 1, out + err)
            self.assertIn('is a release path (a checkout where a version commit is made): merged records', err)
        code, out, err = self.wb('start-over', 'release-qa')
        self.assertEqual(code, 1, out + err)
        self.assertIn('is a release path: it has no branch to delete; discard it', err)
        self.assertEqual(git(self.path, 'rev-parse', 'HEAD'), version)

    def test_a_commit_on_a_branch_there_is_refused(self):
        """A branch made in the release path: its pre-commit refuses a commit on it (a session's lock)."""
        self.open_release()
        git(self.path, 'switch', '-q', '-c', 'side')
        with open(os.path.join(self.path, 'VERSION'), 'w', encoding='utf-8') as handle:
            handle.write('1\n')
        git(self.path, 'add', 'VERSION')
        done = subprocess.run(['git', '-C', self.path, 'commit', '-q', '-m', 'chore: side'], capture_output=True,
                              text=True, check=False)  # fmt: skip
        self.assertNotEqual(done.returncode, 0)
        self.assertIn('a commit in this release path goes on its detached HEAD', done.stderr)

    def test_status_line(self):
        """status: one line for the path, its tags, HEAD, files not committed and whether HEAD is in origin/qa; the
        JSON names it a release path."""
        self.open_release()
        version = self.commit(self.path, 'VERSION', '1.0.0-rc.1\n', 'chore(release): v1.0.0-rc.1')
        out = self.ok('status', 'release-qa', profile=self.keys)
        self.assertIn(f'{self.path}  flow=qa tag=v1.0.0-rc.1 head={version} uncommitted=0 in-qa=no\n', out)
        with open(os.path.join(self.path, 'notes.txt'), 'w', encoding='utf-8') as handle:
            handle.write('x\n')
        out = self.ok('status', profile=self.keys)
        self.assertIn(f'{self.path}  flow=qa tag=v1.0.0-rc.1 head={version} uncommitted=1 in-qa=no\n', out)
        listed = json.loads(self.ok('status', '--json', profile=self.keys))
        self.assertEqual(len(listed), 1)
        got = listed[0]
        self.assertEqual((got['branch'], got['base'], got['release'], got['flow'], got['head'], got['tags'],
                          got['in_base'], got['detached']),
                         (None, 'qa', True, 'qa', version, 'v1.0.0-rc.1', False, True))  # fmt: skip

    def test_close_after_the_version_commit_reached_the_base(self):
        """close before the publication: refused, the one check named; after it (origin's qa holds the version
        commit): closed, nothing deleted on the remote."""
        self.open_release()
        version = self.commit(self.path, 'VERSION', '1.0.0\n', 'chore(release): v1.0.0')
        code, out, err = self.wb('close', 'release-qa', profile=self.keys)
        self.assertEqual(code, 1, out + err)
        self.assertIn('  - billing-api: its version commit is not in origin/qa', err)
        self.assertTrue(os.path.isdir(self.path))
        git(self.origin, 'fetch', '-q', self.path, f'{version}:refs/heads/qa')
        with open(os.path.join(self.path, 'VERSION'), 'a', encoding='utf-8') as handle:
            handle.write('draft\n')
        for before, said in ((('status', '--short'), 'files changed and not committed'), (('stash', '-q'), 'a stash')):
            git(self.path, *before)
            code, out, err = self.wb('close', 'release-qa', profile=self.keys)
            self.assertEqual(code, 1, out + err)
            self.assertIn(f'  - {said}', err)
            self.assertNotIn('its version commit', err)
            self.assertTrue(os.path.isdir(self.path))
        git(self.path, 'stash', 'drop', '-q')
        refs = git(self.origin, 'for-each-ref')
        self.assertIn(f'{self.path}  flow=qa tag=v1.0.0-rc.1 head={version} uncommitted=0 in-qa=yes',
                      self.ok('status', 'release-qa', profile=self.keys))  # fmt: skip
        out = self.ok('close', 'release-qa', profile=self.keys)
        self.assertIn('closed: release-qa', out)
        self.assertNotIn('deleted on the remote', out)
        self.assertFalse(os.path.exists(os.path.join(self.works, 'release-qa')))
        self.assertEqual(git(self.origin, 'for-each-ref'), refs)

    def test_discard(self):
        """discard: the release path removed whatever it holds, its version commit said lost; nothing on the
        remote."""
        self.open_release()
        self.commit(self.path, 'VERSION', '1.0.0\n', 'chore(release): v1.0.0')
        out = self.ok('discard', 'release-qa', profile=self.keys)
        self.assertIn('lost: billing-api: its version commit is not in origin/qa', out)
        self.assertIn('discarded: release-qa\n', out)
        self.assertNotIn('stays on the remote', out)
        self.assertFalse(os.path.exists(os.path.join(self.works, 'release-qa')))

    def test_refusals_and_usage(self):
        """The work open already: exit 1; the usage errors: exit 2; a sha that is no commit, or a commit no branch of
        the remote holds: exit 1; nothing created but the first path."""
        local = self.commit(self.root, 'draft.txt', 'draft\n')
        for args, code, said in (
            (('--release', 'qa'), 2, 'open --release needs --at <sha>'),
            ((BRANCH, '--release', 'qa', '--at', self.tip), 2, 'open --release takes no branch'),
            (('--release', 'feat/x', '--at', self.tip), 2, 'takes a permanent branch of the git flow'),
            (('--release', 'qa', '--at', self.tip, '--set', 'colour=blue'), 2, 'record_keys (tags, candidate)'),
            (('--release', 'qa', '--at', self.tip, '--set', 'tags'), 2, '--set tags needs a value'),
            (('--release', 'qa', '--at', self.tip, '--set', 'kind=x'), 2, 'record_keys (tags, candidate)'),
            (('--release', 'qa', '--at', self.tip, '--request', 'sample'), 2, 'takes no --request'),
            (('--release', 'qa', '--at', self.tip, '--resume'), 2, 'takes no --resume'),
            ((BRANCH, '--at', self.tip), 2, '--at opens a release path'),
            ((BRANCH, '--set', 'tags=v1'), 2, '--set opens a release path'),
            ((), 2, 'open needs a branch'),
            (('--release', 'qa', '--at', 'nothing'), 1, '--at nothing is no commit of'),
            (('--release', 'qa', '--at', local), 1, 'is on no branch of origin'),
        ):
            with self.subTest(args=args):
                got, out, err = self.wb('open', *args, profile=self.keys)
                self.assertEqual(got, code, out + err)
                self.assertIn(said, err)
                self.assertFalse(os.path.exists(os.path.join(self.works, 'release-qa')))
        code, out, err = self.wb('open', '--release', 'qa', '--at', self.tip, '--set', 'flow=main',
                                 profile=self.flow_key)  # fmt: skip
        self.assertEqual(code, 2, out + err)
        self.assertIn('--set flow: open --release records it itself', err)
        self.open_release()
        code, out, err = self.wb('open', '--release', 'qa', '--at', self.tip, profile=self.keys)
        self.assertEqual(code, 1, out + err)
        self.assertEqual(err.strip(), 'refused: release-qa is open already: publish it or discard it')
        out = self.ok('open', '--release', 'qa', '--at', self.tip, '--work', 'release-qa-2', profile=self.keys)
        self.assertIn('opened: a release path for qa at', out)

    def test_dry_run(self):
        """--dry-run: what it would open and record; nothing created."""
        out = self.open_release(dry_run=True)
        self.assertIn(f'dry-run: would open a release path at {self.path}', out)
        self.assertIn('dry-run: would record flow=qa kind=release tags=v1.0.0-rc.1 candidate=1', out)
        self.assertFalse(os.path.exists(self.works))


class OwnDataRootTest(EntryCase):
    """A data root in a repository of its own with no remote: its transition commits sit on its branch, unpushed."""

    def test_start_and_merged_in_the_own_repository(self):
        """start and merged commit in the data repository; the work branch holds no move."""
        own = os.path.join(self.base, 'acme-data')
        git(self.base, 'init', '-q', '-b', 'main', own)
        self.add_requests(own)
        git(own, 'add', '-A')
        git(own, 'commit', '-q', '-m', 'chore: the requests')
        profile = self.write_profile('own.json', data_root={'in': 'own', 'repository': '../acme-data', 'path': '.',
                                                            'branch': 'main', 'remote': None})  # fmt: skip
        out = self.ok('start', 'sample', profile=profile)
        self.assertIn('committed, not pushed (no remote)', out)
        self.ok('open', 'feat/sample', '--request', 'sample', profile=profile)
        self.assertIn('request=acme-data/requests/doing/sample.md', self.ok('status', 'sample', profile=profile))
        self.ok('merged', 'sample', profile=profile)
        self.assertEqual(git(own, 'log', '-1', '--format=%s'), 'chore(requests): merged sample into developer')
        index = json.loads(git(own, 'show', 'main:requests/index.json'))
        item = next(i for i in index['items'] if i['name'] == 'sample')
        self.assertEqual((item['status'], item['repos'][0]['name']), ('dev', 'billing-api'))

    def test_start_over_writes_the_line_in_the_request(self):
        """A data root of its own: start-over writes "Discarded on <date>: started over." after the last Stopped
        section, in one transition commit; the request stays in doing."""
        own = os.path.join(self.base, 'acme-data')
        git(self.base, 'init', '-q', '-b', 'main', own)
        self.add_requests(own)
        file = os.path.join(own, 'requests', 'to-do', 'sample.md')
        with open(file, 'a', encoding='utf-8') as handle:
            handle.write(
                '\n## Stopped — 1 — 2026-01-02\n\nAt the tax.\n\n## Stopped — 2 — 2026-01-03\n\nAt the total.\n'
                '\n## Execution\n\nNone.\n'
            )
        git(own, 'add', '-A')
        git(own, 'commit', '-q', '-m', 'chore: the requests')
        profile = self.write_profile('own.json', data_root={'in': 'own', 'repository': '../acme-data', 'path': '.',
                                                            'branch': 'main', 'remote': None})  # fmt: skip
        self.started('sample', profile=profile)
        self.ok('open', 'feat/sample', '--request', 'sample', profile=profile)
        remote = self.on_remote('feat/sample')
        for changed in ('requests/index.json', 'requests/doing/sample.md'):
            with open(os.path.join(own, changed), 'a', encoding='utf-8') as handle:
                handle.write('\n')
            for dry_run in (True, False):
                code, out, err = self.wb('start-over', 'sample', profile=profile, dry_run=dry_run)
                self.assertEqual(code, 1, out + err)
                self.assertIn(f'{changed} has changes not committed', err)
                self.assertIn('nothing was deleted on any remote; the work stays', err)
                self.assertEqual(self.on_remote('feat/sample'), remote)
                self.assertTrue(os.path.isdir(self.path_of('sample')))
            git(own, 'checkout', '-q', '--', changed)
        out = self.ok('start-over', 'sample', profile=profile)
        self.assertIn('chore(requests): start over sample', out)
        self.assertIn('next: open feat/sample --request sample', out)
        self.assertEqual(git(own, 'log', '-1', '--format=%s'), 'chore(requests): start over sample')
        today = datetime.date.today().isoformat()
        with open(os.path.join(own, 'requests', 'doing', 'sample.md'), encoding='utf-8') as handle:
            text = handle.read()
        self.assertIn(f'At the total.\n\nDiscarded on {today}: started over.\n\n## Execution', text)
        self.assertEqual(text.count('Discarded on'), 1)
        marked = git(own, 'rev-parse', 'HEAD')
        self.ok('open', 'feat/sample', '--request', 'sample', profile=profile)
        self.assertNotIn('would commit', self.ok('start-over', 'sample', profile=profile, dry_run=True))
        self.assertNotIn('chore(requests)', self.ok('start-over', 'sample', profile=profile))
        self.assertEqual(git(own, 'rev-parse', 'HEAD'), marked, 'a section already marked: no second line')
        index = json.loads(git(own, 'show', 'main:requests/index.json'))
        self.assertEqual(next(i for i in index['items'] if i['name'] == 'sample')['status'], 'doing')
        self.assertEqual(self.on_remote('feat/sample'), '')


class HandRequestTest(EntryCase):
    """A data root in a repository of its own with a bare remote: a request written by hand and not
    committed is scanned, committed alone ("add"), then moved; so is the edit of one the branch has, by a start, while
    a merged takes it in its move."""

    def setUp(self):
        """The data repository acme-data on developer with its bare origin, the requests committed and pushed; a
        profile own.json naming it; a scanner that finds lines holding AKIA."""
        super().setUp()
        self.own, self.own_origin = self.repo('acme-data', permanents=('developer',))
        self.add_requests(self.own)
        git(self.own, 'add', '-A')
        git(self.own, 'commit', '-q', '-m', 'chore: the requests')
        git(self.own, 'push', '-q', 'origin', 'developer')
        self.scan = self.script('scan.sh', 'if git -C "$1" log -p $2 | grep -q "^+.*AKIA"; then echo "scan: a key"; '
                                           'exit 1; fi; exit 0')  # fmt: skip
        self.own_profile = self.write_profile('own.json', data_root={'in': 'own', 'repository': '../acme-data',
                                                                     'path': '.', 'branch': 'developer',
                                                                     'remote': 'origin'})  # fmt: skip

    def write_by_hand(self, name, text):
        """A request in to-do written by hand: its index entry and its file, not committed."""
        done = helpers.index(self.own, 'add', 'request', name, 'ready=true')
        self.assertEqual(done.returncode, 0, done.stderr)
        with open(os.path.join(self.own, 'requests', 'to-do', f'{name}.md'), 'w', encoding='utf-8') as handle:
            handle.write(text)

    def subjects(self, count):
        """The subjects of the last commits of origin's developer, newest first."""
        return git(self.own_origin, 'log', f'-{count}', '--format=%s', 'developer').splitlines()

    def test_a_request_written_by_hand_is_added_then_started(self):
        """Two commits, pushed: "add" of its two paths alone, then the start; the repository left clean."""
        self.write_by_hand('invoice-total', '# invoice total of billing-api\n')
        out = self.ok('start', 'invoice-total', profile=self.own_profile)
        self.assertIn('chore(requests): add invoice-total', out)
        self.assertIn('chore(requests): start invoice-total', out)
        self.assertEqual(self.subjects(2), ['chore(requests): start invoice-total',
                                            'chore(requests): add invoice-total'])  # fmt: skip
        added = git(self.own_origin, 'show', '--name-only', '--format=', 'developer^')
        self.assertEqual(added.splitlines(), ['requests/index.json', 'requests/to-do/invoice-total.md'])
        self.assertEqual(git(self.own, 'status', '--porcelain'), '')
        self.assertEqual(git(self.own, 'rev-parse', 'HEAD'), git(self.own_origin, 'rev-parse', 'developer'))

    def test_a_request_holding_a_secret_is_refused(self):
        """A secret in the file written by hand: refused naming it, nothing committed, the file kept."""
        self.write_by_hand('invoice-total', '# invoice total\n\nkey AKIA0000\n')
        head = git(self.own, 'rev-parse', 'HEAD')
        code, _, err = self.wb('start', 'invoice-total', profile=self.own_profile)
        self.assertEqual(code, 1, err)
        self.assertIn('requests/to-do/invoice-total.md holds a secret (the scan above); nothing changed', err)
        self.assertIn('scan: a key', err)
        self.assertEqual((git(self.own, 'rev-parse', 'HEAD'), git(self.own_origin, 'rev-parse', 'developer')),
                         (head, head))  # fmt: skip
        with open(os.path.join(self.own, 'requests', 'to-do', 'invoice-total.md'), encoding='utf-8') as handle:
            self.assertIn('AKIA0000', handle.read())

    def test_a_scanner_that_cannot_run_refuses(self):
        """No scanner at the profile's path: refused, the scan named as not run, nothing committed."""
        profile = self.write_profile('missing.json', scanner=[os.path.join(self.base, 'no-scanner.sh')],
                                     data_root={'in': 'own', 'repository': '../acme-data', 'path': '.',
                                                'branch': 'developer', 'remote': 'origin'})  # fmt: skip
        self.write_by_hand('invoice-total', '# invoice total\n')
        head = git(self.own, 'rev-parse', 'HEAD')
        code, _, err = self.wb('start', 'invoice-total', profile=profile)
        self.assertEqual(code, 1, err)
        self.assertIn('the secret scan of requests/index.json did not run (', err)
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer'), head)

    def test_a_request_file_git_ignores_is_refused(self):
        """The request's file ignored by git: refused, nothing committed."""
        with open(os.path.join(self.own, '.git', 'info', 'exclude'), 'a', encoding='utf-8') as handle:
            handle.write('/requests/to-do/invoice-total.md\n')
        self.write_by_hand('invoice-total', '# invoice total\n')
        head = git(self.own, 'rev-parse', 'HEAD')
        code, _, err = self.wb('start', 'invoice-total', profile=self.own_profile)
        self.assertEqual(code, 1, err)
        self.assertIn('requests/to-do/invoice-total.md is ignored by git', err)
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer'), head)

    def test_a_request_whose_file_is_out_of_git_is_refused(self):
        """The branch has the entry and not the file: merged and start refuse it, naming the file, nothing written."""
        self.started('sample', profile=self.own_profile)
        self.ok('open', 'feat/sample', '--request', 'sample', profile=self.own_profile)
        git(self.own, 'rm', '-q', '--cached', 'requests/doing/sample.md', 'requests/to-do/other.md')
        git(self.own, 'commit', '-q', '-m', 'chore: the files out of git')
        git(self.own, 'push', '-q', 'origin', 'developer')
        before = (git(self.own, 'rev-parse', 'HEAD'), git(self.own, 'status', '--porcelain', '-uall'))
        for words, file in ((('merged', 'sample'), 'requests/doing/sample.md'),
                            (('start', 'other', '--start-anyway'), 'requests/to-do/other.md')):  # fmt: skip
            code, out, err = self.wb(*words, profile=self.own_profile)
            self.assertEqual(code, 1, out + err)
            self.assertIn(f'{file} is not committed: commit it by path first; nothing was changed', err)
            self.assertEqual((git(self.own, 'rev-parse', 'HEAD'), git(self.own, 'status', '--porcelain', '-uall')),
                             before)  # fmt: skip

    def test_merged_of_a_request_the_index_does_not_have(self):
        """Whether it has steps left cannot be told: refused before anything is written."""
        self.ok('open', 'feat/sample', profile=self.own_profile)
        code, out, err = self.wb('merged', 'sample', '--request', 'none', profile=self.own_profile)
        self.assertEqual((code, out), (1, ''), err)
        self.assertIn('the index could not say whether request:none has steps left: ', err)

    def test_what_git_said_of_a_refused_commit_is_kept(self):
        """A hook of the data repository refuses the commit: its words in the refusal, the move put back."""
        hook = os.path.join(self.own, '.git', 'hooks', 'pre-commit')
        os.makedirs(os.path.dirname(hook), exist_ok=True)
        with open(hook, 'w', encoding='utf-8') as handle:
            handle.write('#!/bin/sh\necho "not on a holiday" >&2\nexit 1\n')
        os.chmod(hook, 0o755)
        code, out, err = self.wb('start', 'sample', profile=self.own_profile)
        self.assertEqual(code, 1, out + err)
        self.assertIn('the commit of chore(requests): start sample failed: rolled back; nothing was pushed:\n'
                      '  not on a holiday', err)  # fmt: skip
        self.assertEqual(git(self.own, 'status', '--porcelain'), '')

    def test_merged_carries_a_request_edited_by_hand(self):
        """The request file edited by hand while in doing: one commit, the merge recorded with the edit, said in its
        body; no "add"."""
        self.started('sample', profile=self.own_profile)
        self.ok('open', 'feat/sample', '--request', 'sample', profile=self.own_profile)
        with open(os.path.join(self.own, 'requests', 'doing', 'sample.md'), 'a', encoding='utf-8') as handle:
            handle.write('\n## Execution\n\n- merged\n')
        self.ok('merged', 'sample', profile=self.own_profile)
        self.assertEqual(self.subjects(2), ['chore(requests): merged sample into developer',
                                            'chore(requests): start sample'])  # fmt: skip
        self.assertIn('- the request file edited by hand, scanned for secrets first',
                      git(self.own_origin, 'log', '-1', '--format=%b', 'developer'))  # fmt: skip
        self.assertIn('- merged', git(self.own_origin, 'show', 'developer:requests/dev/sample.md'))

    def edit_waiting(self, text):
        """The work sample opened with no request, and the file of sample, in to-do, edited by hand (text added),
        not committed; returns the sha of origin's developer."""
        self.ok('open', 'feat/sample', profile=self.own_profile)
        with open(os.path.join(self.own, 'requests', 'to-do', 'sample.md'), 'a', encoding='utf-8') as handle:
            handle.write(text)
        return git(self.own_origin, 'rev-parse', 'developer')

    def test_merged_commits_a_request_edited_in_to_do_first(self):
        """merged of a request in to-do whose file was edited by hand: that file alone in its own "add" commit first,
        its body naming the work and the path, then the merge with the edit, both pushed together."""
        before = self.edit_waiting('\n## Execution\n\n- merged\n')
        out = self.ok('merged', 'sample', '--request', 'sample', profile=self.own_profile)
        self.assertIn('chore(requests): add sample', out)
        self.assertEqual(self.subjects(2), ['chore(requests): merged sample into developer',
                                            'chore(requests): add sample'])  # fmt: skip
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer~2'), before)
        self.assertEqual(git(self.own_origin, 'show', '--name-only', '--format=', 'developer^').splitlines(),
                         ['requests/to-do/sample.md'])  # fmt: skip
        self.assertIn('- written by merged for ../works/sample/billing-api',
                      git(self.own_origin, 'log', '-1', '--format=%b', 'developer^'))  # fmt: skip
        body = git(self.own_origin, 'log', '-1', '--format=%b', 'developer')
        self.assertIn('- work: ../works/sample', body)
        self.assertNotIn('edited by hand', body)
        self.assertIn('- merged', git(self.own_origin, 'show', 'developer:requests/dev/sample.md'))
        self.assertEqual(git(self.own, 'status', '--porcelain'), '')

    def test_merged_of_a_request_edited_in_to_do_with_a_secret(self):
        """The edit holds a secret: refused, nothing committed or pushed, the edit kept."""
        before = self.edit_waiting('\nkey AKIA0000\n')
        head = git(self.own, 'rev-parse', 'HEAD')
        code, out, err = self.wb('merged', 'sample', '--request', 'sample', profile=self.own_profile)
        self.assertEqual(code, 1, out + err)
        self.assertIn('requests/to-do/sample.md holds a secret (the scan above)', err)
        self.assertEqual((git(self.own, 'rev-parse', 'HEAD'), git(self.own_origin, 'rev-parse', 'developer')),
                         (head, before))  # fmt: skip
        self.assertEqual(git(self.own, 'status', '--porcelain'), 'M requests/to-do/sample.md')

    def test_merged_of_a_request_edited_in_to_do_whose_move_is_refused(self):
        """A commit-msg hook refusing the merge's commit: neither commit made nor pushed, the checkout as it was."""
        before = self.edit_waiting('\n## Execution\n\n- merged\n')
        hook = os.path.join(self.own, '.git', 'hooks', 'commit-msg')
        with open(hook, 'w', encoding='utf-8') as handle:
            handle.write('#!/bin/sh\nif grep -q "merged sample" "$1"; then echo "no merge today" >&2; exit 1; fi\n')
        os.chmod(hook, 0o755)
        head = git(self.own, 'rev-parse', 'HEAD')
        code, out, err = self.wb('merged', 'sample', '--request', 'sample', profile=self.own_profile)
        self.assertEqual(code, 1, out + err)
        self.assertIn('no merge today', err)
        self.assertEqual((git(self.own, 'rev-parse', 'HEAD'), git(self.own_origin, 'rev-parse', 'developer')),
                         (head, before))  # fmt: skip
        self.assertEqual(git(self.own, 'status', '--porcelain'), 'M requests/to-do/sample.md')

    def test_a_data_root_in_the_work_repository_is_unchanged(self):
        """A request written by hand in a data root inside the work repository: refused as before, nothing
        committed."""
        done = helpers.index(self.data, 'add', 'request', 'invoice-total', 'ready=true')
        self.assertEqual(done.returncode, 0, done.stderr)
        with open(os.path.join(self.data, 'requests', 'to-do', 'invoice-total.md'), 'w', encoding='utf-8') as handle:
            handle.write('# invoice total\n')
        head = git(self.root, 'rev-parse', 'HEAD')
        code, _, err = self.wb('open', 'feat/invoice-total', '--request', 'invoice-total')
        self.assertEqual(code, 1, err)
        self.assertNotIn('add invoice-total', err)
        self.assertIn('is not committed', err)
        self.assertEqual(git(self.origin, 'rev-parse', 'developer'), head)
        self.assertEqual(self.on_remote('feat/invoice-total'), '')


class MergedTest(EntryCase):
    """merged with a data root inside the work repository: --request, --sha, the refusals (a branch type the profile's
    merge_refused names, a step not done, a work with no path) and the index program of the path's own copy."""

    def merged(self, *args, profile=None):
        """Runs merged and asserts exit 1 with nothing committed in the work's path; returns stderr."""
        path = self.path_of(args[0])
        head = git(path, 'rev-parse', 'HEAD')
        code, out, err = self.wb('merged', *args, profile=profile)
        self.assertEqual(code, 1, out + err)
        self.assertIn('nothing was changed', err)
        self.assertEqual(git(path, 'rev-parse', 'HEAD'), head)
        return err

    def item_in(self, path, name):
        """The index entry of request:name in the work's path, as its HEAD holds it."""
        text = git(path, 'show', 'HEAD:data/requests/index.json')
        return next(item for item in json.loads(text)['items'] if item['name'] == name)

    def test_request_and_sha_given(self):
        """A work linking no request records --request (in to-do) at --sha, not at HEAD."""
        self.ok('open', 'feat/sample')
        path = self.path_of('sample')
        judged = self.commit(path, 'invoice.txt', 'total\n')
        self.commit(path, 'tax.txt', 'tax\n')
        code, _, err = self.wb('merged', 'sample')
        self.assertEqual((code, err.strip()), (2, 'error: the work sample records no request: give it with --request '
                                                  '<name>'))  # fmt: skip
        self.assertIn('merged: request:other recorded in feat/sample', self.ok('merged', 'sample', '--request', 'other',
                                                                              '--sha', judged))  # fmt: skip
        item = self.item_in(path, 'other')
        self.assertEqual((item['status'], item['repos']), ('dev', [{'name': 'billing-api', 'sha': judged}]))
        body = git(path, 'log', '-1', '--format=%b')
        self.assertIn(f'- billing-api at {judged[:12]}, the commit the merge judges', body)
        self.assertNotIn('with this one on top', body)

    def test_a_branch_type_the_profile_refuses(self):
        """merge_refused names a fix of a permanent branch, a way down and a release path: each refused; with no
        merge_refused the same branch is recorded as before; a wrong field is a usage error."""
        profile = self.write_profile('refuse.json', merge_refused={'fix': 'fix', 'docs': 'down', 'chore': 'release'})
        for branch, said in (('fix/tax', 'fix/tax is a fix of a permanent branch (the flow\'s type fix)'),
                             ('docs/tax', 'docs/tax is a way down (the flow\'s type docs)'),
                             ('chore/tax', 'chore/tax is a release path (a checkout where a version commit is made) '
                                           "(the flow's type chore)")):  # fmt: skip
            with self.subTest(branch=branch):
                work = branch.replace('/', '-')
                self.ok('open', branch, '--work', work)
                self.assertIn(said, self.merged(work, '--request', 'sample', profile=profile))
                self.assertIn(said, self.merged(work, profile=profile))
        self.ok('merged', 'fix-tax', '--request', 'sample')
        bad = self.write_profile('bad.json', merge_refused={'fix': 'hotfix'})
        self.assertEqual(self.wb('merged', 'fix-tax', profile=bad)[0], 2)

    def test_a_step_not_done_and_a_work_with_no_path(self):
        """A request with a step not done: refused naming the next step; a work folder with no path: refused."""
        done = helpers.index(
            self.data,
            'set',
            'request:sample',
            'steps=[{"id": "step1", "status": "done"}, {"id": "step2", "status": "to-do"}]',
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        git(self.root, 'commit', '-q', '-am', 'chore: the steps of sample')
        git(self.root, 'push', '-q', 'origin', 'developer')
        self.started('sample')
        self.ok('open', 'feat/sample', '--request', 'sample')
        self.assertIn('request:sample has a step not done: its next step is step2 (to-do)', self.merged('sample'))
        self.assertEqual(self.item_in(self.path_of('sample'), 'sample')['status'], 'doing')
        os.makedirs(os.path.join(self.works, 'empty'))
        code, out, err = self.wb('merged', 'empty', '--request', 'sample')
        self.assertEqual(code, 1, out + err)
        self.assertIn('holds 0 work branch paths', err)

    def test_a_request_of_one_step_is_merged(self):
        """A request of one step, its step to do (step start refuses it): merged records it, as before the steps."""
        done = helpers.index(self.data, 'set', 'request:sample', 'steps=[{"id": "step1", "status": "to-do"}]')
        self.assertEqual(done.returncode, 0, done.stderr)
        git(self.root, 'commit', '-q', '-am', 'chore: the step of sample')
        git(self.root, 'push', '-q', 'origin', 'developer')
        self.started('sample')
        self.ok('open', 'feat/sample', '--request', 'sample')
        self.assertIn('merged: request:sample recorded in feat/sample', self.ok('merged', 'sample'))
        self.assertEqual(self.item_in(self.path_of('sample'), 'sample')['status'], 'dev')

    def test_the_index_program_of_the_path(self):
        """index_py in the root: merged runs the path's own copy, not the root's."""
        os.makedirs(os.path.join(self.root, 'bin'))
        wrapper = os.path.join(self.root, 'bin', 'index.py')
        with open(wrapper, 'w', encoding='utf-8') as handle:
            handle.write(
                f'import os, sys\nos.execv(sys.executable, [sys.executable, "-I", "-B", {helpers.INDEX_PY!r}, '
                '*sys.argv[1:]])\n'
            )
        git(self.root, 'add', 'bin/index.py')
        git(self.root, 'commit', '-q', '-m', 'chore: the index program')
        git(self.root, 'push', '-q', 'origin', 'developer')
        programs = {'git_flow': helpers.GIT_FLOW, 'guard_bash': helpers.GUARD_BASH, 'run_record': helpers.RUN_RECORD,
                    'index_py': 'bin/index.py', 'index_driver_lib': helpers.INDEX_DRIVER_LIB}  # fmt: skip
        profile = self.write_profile('copy.json', programs=programs)
        self.started('sample', profile=profile)
        self.ok('open', 'feat/sample', '--request', 'sample', profile=profile)
        with open(wrapper, 'w', encoding='utf-8') as handle:
            handle.write('import sys\nsys.exit(9)\n')
        self.ok('merged', 'sample', profile=profile)
        self.assertEqual(self.item_in(self.path_of('sample'), 'sample')['status'], 'dev')


class MergedOwnTest(EntryCase):
    """merged with a data root in a repository of its own with a bare remote: --sha must be in the base, the judged
    sha recorded with its body line, and a merge left unpushed never pushed by the next transition."""

    def setUp(self):
        """The data repository acme-data on developer with its bare origin; sample started; the work sample open."""
        super().setUp()
        self.own, self.own_origin = self.repo('acme-data', permanents=('developer',))
        self.add_requests(self.own)
        git(self.own, 'add', '-A')
        git(self.own, 'commit', '-q', '-m', 'chore: the requests')
        git(self.own, 'push', '-q', 'origin', 'developer')
        self.own_profile = self.write_profile('own.json', data_root={'in': 'own', 'repository': '../acme-data',
                                                                     'path': '.', 'branch': 'developer',
                                                                     'remote': 'origin'})  # fmt: skip
        self.started('sample', profile=self.own_profile)
        self.ok('open', 'feat/sample', '--request', 'sample', profile=self.own_profile)
        self.path = self.path_of('sample')

    def test_a_sha_the_base_does_not_hold_and_the_judged_sha(self):
        """--sha not in the base: refused, nothing committed; once in origin/developer, recorded with its body line
        though HEAD moved on."""
        judged = self.commit(self.path, 'invoice.txt', 'total\n')
        before = git(self.own_origin, 'rev-parse', 'developer')
        code, out, err = self.wb('merged', 'sample', '--sha', judged, profile=self.own_profile)
        self.assertEqual(code, 1, out + err)
        self.assertIn(f'developer does not hold {judged[:12]} yet: ', err)
        self.assertIn('nothing was changed', err)
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer'), before)
        git(self.origin, 'update-ref', 'refs/heads/developer', judged)
        git(self.path, 'fetch', '-q', 'origin')
        head = self.commit(self.path, 'tax.txt', 'tax\n')
        self.ok('merged', 'sample', '--sha', judged, profile=self.own_profile)
        index = json.loads(git(self.own_origin, 'show', 'developer:requests/index.json'))
        item = next(i for i in index['items'] if i['name'] == 'sample')
        self.assertEqual((item['status'], item['repos']), ('dev', [{'name': 'billing-api', 'sha': judged}]))
        self.assertNotEqual(head, judged)
        self.assertIn(
            f'- billing-api at {judged[:12]}, the commit the merge judges',
            git(self.own_origin, 'log', '-1', '--format=%b', 'developer'),
        )

    def test_a_file_not_committed_in_the_own_repository_stays(self):
        """A data root in a repository of its own: a file of another kind not committed there does not refuse the
        merge, nor enter it; it stays, uncommitted, and so does the checkout, one attention line naming it; the shape
        line is printed. Once the checkout holds what was pushed, an index.json not committed there never stops a
        start either: pushed without it, the checkout as it was."""
        notes = os.path.join(self.own, 'notes.txt')
        with open(notes, 'w', encoding='utf-8') as handle:
            handle.write('x\n')
        judged = git(self.path, 'rev-parse', 'HEAD')
        head = git(self.own, 'rev-parse', 'HEAD')
        code, out, err = self.wb('merged', 'sample', profile=self.own_profile)
        self.assertEqual(code, 0, out + err)
        sha = git(self.own_origin, 'rev-parse', 'developer')
        self.assertIn(f'shape: ok {sha[:12]} (request:sample)', out)
        self.assertIn(f'request: acme-data/requests/dev/sample.md (dev; billing-api at {judged[:12]})', out)
        self.assertIn(stays_line(self.own, left='notes.txt'), err)
        self.assertEqual(git(self.own_origin, 'log', '-1', '--format=%s', 'developer'),
                         'chore(requests): merged sample into developer')  # fmt: skip
        self.assertEqual((git(self.own, 'rev-parse', 'HEAD'), git(self.own, 'status', '--porcelain')),
                         (head, '?? notes.txt'))  # fmt: skip
        self.assertNotIn('notes.txt', git(self.own_origin, 'ls-tree', '-r', '--name-only', 'developer'))
        os.remove(notes)
        git(self.own, 'merge', '-q', '--ff-only', 'origin/developer')
        with open(os.path.join(self.own, 'requests', 'index.json'), 'a', encoding='utf-8') as handle:
            handle.write('\n')
        code, out, err = self.wb('start', 'other', '--start-anyway', profile=self.own_profile)
        self.assertEqual(code, 0, out + err)
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer^'), sha)
        self.assertEqual(git(self.own_origin, 'show', '--name-only', '--format=', 'developer').count('index.json'), 1)
        self.assertIn(stays_line(self.own, left='requests/index.json'), err)
        self.assertEqual((git(self.own, 'rev-parse', 'HEAD'), git(self.own, 'status', '--porcelain')),
                         (sha, 'M requests/index.json'))  # fmt: skip

    def merged_elsewhere(self, *lines):
        """Another work's merged commit of sample on origin's developer of the data repository, made in a clone of its
        own: sample in dev with payments recorded, its body the lines given after the judged line; returns its sha."""
        clone = os.path.join(self.base, 'elsewhere')
        git(self.base, 'clone', '-q', '-b', 'developer', self.own_origin, clone)
        repos = 'repos=[{"name":"payments","sha":"0123456789ab0123456789ab"}]'
        for args in (('move', 'request:sample', 'dev'), ('set', 'request:sample', repos)):
            done = helpers.index(clone, *args)
            self.assertEqual(done.returncode, 0, done.stderr)
        git(clone, 'add', '-A')
        body = '\n'.join(['- payments at 0123456789ab, the commit the merge judges', *lines])
        git(clone, 'commit', '-q', '-m', 'chore(requests): merged sample into developer', '-m', body)
        git(clone, 'push', '-q', 'origin', 'developer')
        return git(clone, 'rev-parse', 'HEAD')

    def repos_on_origin(self):
        """The names of the repos request:sample records in origin's developer of the data repository."""
        index = json.loads(git(self.own_origin, 'show', 'developer:requests/index.json'))
        return [r['name'] for r in next(i for i in index['items'] if i['name'] == 'sample')['repos']]

    def test_delivered_by_the_other_work_commits_nothing(self):
        """Another work's merged commit delivered sample: merged says so, exit 0, nothing committed or pushed."""
        sha = self.merged_elsewhere('- work: ../works/elsewhere')
        code, out, err = self.wb('merged', 'sample', profile=self.own_profile)
        self.assertEqual(code, 0, out + err)
        self.assertIn('request:sample was delivered by the other work (dev on developer of acme-data/): nothing '
                      'committed; its file and entry stay as developer has them', out)  # fmt: skip
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer'), sha)
        self.assertEqual(self.repos_on_origin(), ['payments'])

    def test_a_second_clone_of_the_same_work_adds_its_repo(self):
        """This work's merged commit for another repository: merged adds this one, its body naming the work."""
        sha = self.merged_elsewhere('- work: ../works/sample')
        self.ok('merged', 'sample', profile=self.own_profile)
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer^'), sha)
        self.assertEqual(self.repos_on_origin(), ['billing-api', 'payments'])
        self.assertIn('- work: ../works/sample', git(self.own_origin, 'log', '-1', '--format=%b', 'developer'))

    def test_old_merged_commit_with_no_work_line_counts_as_this_work(self):
        """A merged commit written before the "- work:" line: this work's, so merged adds its repository."""
        sha = self.merged_elsewhere()
        self.ok('merged', 'sample', profile=self.own_profile)
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer^'), sha)
        self.assertEqual(self.repos_on_origin(), ['billing-api', 'payments'])

    def test_a_merge_left_unpushed_is_never_pushed(self):
        """A merged commit with its body line, committed and never pushed: the next transition never pushes it."""
        before = git(self.own_origin, 'rev-parse', 'developer')
        sha = git(self.path, 'rev-parse', 'HEAD')
        for args in (('move', 'request:sample', 'dev'),
                     ('set', 'request:sample', f'repos=[{{"name":"billing-api","sha":"{sha}"}}]')):  # fmt: skip
            done = helpers.index(self.own, *args)
            self.assertEqual(done.returncode, 0, done.stderr)
        git(self.own, 'add', '-A')
        git(
            self.own,
            'commit',
            '-q',
            '-m',
            'chore(requests): merged sample into developer',
            '-m',
            f'- billing-api at {sha[:12]}, the commit the merge judges',
        )
        left = git(self.own, 'rev-parse', 'HEAD')
        code, out, err = self.wb('start', 'other', '--start-anyway', profile=self.own_profile)
        self.assertEqual(code, 0, out + err)
        assert_left_alone(self, self.own, self.own_origin, left, before, 'chore(requests): start other', err)


class BasesTest(EntryCase):
    """The name of a work branch path with the profile's bases: the repository's path under the first base folder
    holding it, each "/" written "--"."""

    def given(self, name='given.json', bases=('../projects', '.')):
        """A profile cloning the repository given (--repo), with the bases given, no data root and no requests."""
        return self.write_profile(name, repository='given', bases=list(bases), data_root=None, requests=None)

    def test_two_repositories_of_one_folder_name(self):
        """acme/billing-api and globex/billing-api of projects/ get the paths acme--billing-api and
        globex--billing-api (each in its own work here)."""
        profile = self.given()
        for owner in ('acme', 'globex'):
            self.repo(f'projects/{owner}/billing-api')
            out = self.ok('open', f'feat/{owner}-total', '--repo', f'../projects/{owner}/billing-api',
                          profile=profile)  # fmt: skip
            path = os.path.join(self.works, f'{owner}-total', f'{owner}--billing-api')
            self.assertIn(f'opened: feat/{owner}-total at {path}', out)
            self.assertTrue(os.path.isdir(os.path.join(path, '.git')))

    def test_the_root_is_named_by_its_folder(self):
        """The root, by the profile repository "root" or by --repo naming it, is named by the root's folder name,
        though the base folder "." holds it."""
        out = self.ok('open', BRANCH, profile=self.write_profile('root.json', bases=['.']))
        self.assertIn(f'at {self.path_of()}', out)
        out = self.ok('open', 'feat/root-given', '--repo', '.', profile=self.given())
        self.assertIn(f'at {os.path.join(self.works, "root-given", "billing-api")}', out)

    def test_a_repository_under_no_base_folder(self):
        """A repository outside every base folder: exit 1 with the bases, nothing created."""
        self.repo('elsewhere/billing-api')
        code, _, err = self.wb('open', BRANCH, '--repo', '../elsewhere/billing-api',
                               profile=self.given(bases=['../projects']))  # fmt: skip
        self.assertEqual(code, 1)
        self.assertEqual(err.strip(), f'refused: {os.path.join(self.base, "elsewhere", "billing-api")} is under no '
                                      'base folder of the profile (../projects)')  # fmt: skip
        self.assertFalse(os.path.exists(self.works))

    def test_a_path_recording_another_source(self):
        """A path of the work that records another repository than the one its name gives: exit 1, nothing
        changed."""
        profile = self.given()
        first, _ = self.repo('projects/acme--billing-api')
        self.repo('projects/acme/billing-api')
        self.ok('open', 'feat/acme-total', '--repo', '../projects/acme--billing-api', profile=profile)
        path = os.path.join(self.works, 'acme-total', 'acme--billing-api')
        head = git(path, 'rev-parse', 'HEAD')
        code, _, err = self.wb('open', 'feat/acme-other', '--work', 'acme-total', '--repo',
                               '../projects/acme/billing-api', profile=profile)  # fmt: skip
        self.assertEqual(code, 1)
        self.assertEqual(err.strip(), f'refused: acme--billing-api is the path of {first}, not of '
                                      f'{os.path.join(self.base, "projects", "acme", "billing-api")}')  # fmt: skip
        self.assertEqual(os.listdir(os.path.join(self.works, 'acme-total')), ['acme--billing-api'])
        self.assertEqual(git(path, 'rev-parse', 'HEAD'), head)
        self.assertEqual(git(path, 'branch', '--show-current'), 'feat/acme-total')

    def older_path(self):
        """The work invoice-total holding acme/billing-api under the folder name billing-api, as a profile with no
        bases names it; returns (its path, the repository, the arguments of --repo)."""
        source, _ = self.repo('projects/acme/billing-api')
        given = ('--repo', '../projects/acme/billing-api')
        plain = self.write_profile('plain.json', repository='given', data_root=None, requests=None)
        self.ok('open', BRANCH, *given, profile=plain)
        return self.path_of(), source, given

    def test_a_path_under_an_older_name_is_reopened(self):
        """A path billing-api whose source is acme/billing-api: open of its branch reopens it under that name (the dry
        run too, --repos too), with no second path."""
        path, _, given = self.older_path()
        hook = os.path.join(path, '.git', 'hooks', 'pre-commit')
        os.remove(hook)
        out = self.ok('open', BRANCH, *given, profile=self.given(), dry_run=True)
        self.assertIn(f'dry-run: would reopen {path}', out)
        self.assertFalse(os.path.exists(hook))
        out = self.ok('open', BRANCH, *given, profile=self.given(), session='s-2')
        self.assertEqual(out, 'path: ../works/invoice-total/billing-api (already open)\n')
        self.assertTrue(os.path.isfile(hook))
        self.assertEqual(git(path, 'config', '--local', f'branch.{BRANCH}.session'), 's-2')
        repos = os.path.join(self.base, 'repos.json')
        with open(repos, 'w', encoding='utf-8') as handle:
            json.dump([given[1]], handle)
        out = self.ok('open', BRANCH, '--repos', repos, profile=self.given())
        self.assertEqual(out, 'path: ../works/invoice-total/billing-api (already open)\n')
        self.assertEqual(os.listdir(os.path.join(self.works, 'invoice-total')), ['billing-api'])

    def test_a_legacy_path_under_an_older_name_is_adopted_then_reopened(self):
        """The same path recorded only under acme.*, its source among them: adopted, then reopened."""
        path, source, given = self.older_path()
        for key in ('base', 'source'):
            git(path, 'config', '--local', '--unset-all', f'branch.{BRANCH}.{key}')
        for key, value in (('branch', BRANCH), ('base', 'developer'), ('source', source)):
            git(path, 'config', '--local', f'acme.{key}', value)
        legacy = {'section': 'acme', 'keys': {'branch': 'branch', 'base': 'base', 'source': 'source'}}
        profile = self.write_profile('legacy.json', repository='given', bases=['../projects'], data_root=None,
                                     requests=None, legacy_record=legacy)  # fmt: skip
        code, out, err = self.wb('open', BRANCH, *given, '--work', 'invoice-total', profile=profile)
        self.assertEqual(code, 0, err)
        self.assertIn(f'adopted: {path}: acme.* -> branch.{BRANCH}.*', err)
        self.assertEqual(out, 'path: ../works/invoice-total/billing-api (already open)\n')
        self.assertEqual(os.listdir(os.path.join(self.works, 'invoice-total')), ['billing-api'])

    def test_a_path_under_an_older_name_on_another_branch(self):
        """The same path asked for another branch in its work: exit 1 naming the folder, nothing made."""
        path, source, given = self.older_path()
        code, out, err = self.wb('open', 'fix/invoice-total', *given, '--work', 'invoice-total', profile=self.given())
        self.assertEqual((code, out), (1, ''))
        self.assertEqual(err.strip(), f'refused: {path} is open already on {BRANCH}, not fix/invoice-total: use '
                                      'another <work>')  # fmt: skip
        self.assertEqual(os.listdir(os.path.join(self.works, 'invoice-total')), ['billing-api'])
        self.assertEqual(git(f'{source}.git', 'for-each-ref', 'refs/heads/fix'), '')

    def linked(self):
        """projects/billing-api, a link to the repository elsewhere/ledger; returns the repository."""
        source, _ = self.repo('elsewhere/ledger')
        os.makedirs(os.path.join(self.base, 'projects'))
        os.symlink(source, os.path.join(self.base, 'projects', 'billing-api'))
        return source

    def test_a_repository_given_by_a_link_of_a_base_folder(self):
        """A link of projects/ to a repository outside it: its path is named by the link's place, its source is the
        repository as given; opened again, it is reopened."""
        self.linked()
        profile, given = self.given(bases=['../projects']), ('--repo', '../projects/billing-api')
        out = self.ok('open', BRANCH, *given, profile=profile)
        self.assertIn(f'opened: {BRANCH} at {self.path_of()}', out)
        self.assertEqual(git(self.path_of(), 'config', '--local', f'branch.{BRANCH}.source'),
                         os.path.join(self.base, 'projects', 'billing-api'))  # fmt: skip
        out = self.ok('open', BRANCH, *given, profile=profile)
        self.assertEqual(out, 'path: ../works/invoice-total/billing-api (already open)\n')

    def test_a_link_and_its_real_place_in_one_call(self):
        """The same repository by its link and by its real place in one --repos: refused as a repository given twice,
        nothing made."""
        source = self.linked()
        repos = os.path.join(self.base, 'repos.json')
        with open(repos, 'w', encoding='utf-8') as handle:
            json.dump(['../projects/billing-api', '../elsewhere/ledger'], handle)
        code, out, err = self.wb('open', BRANCH, '--repos', repos, profile=self.given(bases=['../projects']))
        self.assertEqual((code, out, err.strip()), (2, '', f'error: a repository is given twice: {source}'))
        self.assertFalse(os.path.exists(self.works))

    def test_no_bases_keeps_the_folder_name(self):
        """With no bases, the path is named by the repository's folder name, as before."""
        self.repo('projects/acme/billing-api')
        plain = self.write_profile('plain.json', repository='given', data_root=None, requests=None)
        out = self.ok('open', BRANCH, '--repo', '../projects/acme/billing-api', profile=plain)
        self.assertIn(f'at {self.path_of()}', out)

    def test_bases_is_a_list_of_folders(self):
        """A bases that is no list of folders: exit 2."""
        code, _, err = self.wb('status', profile=self.write_profile('bad.json', bases='projects'))
        self.assertEqual((code, err.strip()), (2, 'error: the profile bases is a list of folders'))


class LocksTest(EntryCase):
    """The profile's locks with a program: held when the variable is set, else asked to the program (exit 1 releases
    them, any other exit or a program that cannot run holds them); seen on the pre-commit hook of a detached HEAD."""

    VARIABLE = 'BILLING_API_TEST_SESSION'

    def setUp(self):
        """A work opened, its HEAD detached, and the environment of the hooks without the variable."""
        super().setUp()
        self.ok('open', BRANCH)
        git(self.path_of(), 'switch', '-q', '--detach')
        self.env = {key: value for key, value in os.environ.items() if key != self.VARIABLE}
        self.lock = os.path.join(self.base, 'lock.sh')

    def pre_commit(self, locks, **env):
        """The pre-commit hook of the work's path run with a profile of those locks; returns (exit code, stderr)."""
        profile = self.write_profile('locks.json', locks=locks)
        code, _, err = self.wb('hook', 'pre-commit', self.path_of(), profile=profile, env={**self.env, **env})
        return code, err

    def test_the_program_decides_with_the_variable_unset(self):
        """Unset variable: the program's exit 0 holds the locks, exit 1 releases them, exit 3 holds them; a missing
        program holds them; the program runs from the profile's root, its path relative to it."""
        locks = {'env': self.VARIABLE, 'program': ['../lock.sh', 'session?']}
        for code, held in ((0, True), (1, False), (3, True)):
            self.script('lock.sh', f'pwd -P > "{self.base}/ran"; echo "$1" >> "{self.base}/ran"; exit {code}')
            done, err = self.pre_commit(locks)
            self.assertEqual(done, 1 if held else 0, (code, err))
            if held:
                self.assertIn(f'goes only on {BRANCH}', err)
            with open(os.path.join(self.base, 'ran'), encoding='utf-8') as handle:
                self.assertEqual(handle.read().split(), [os.path.realpath(self.root), 'session?'])
        os.remove(self.lock)
        done, err = self.pre_commit(locks)
        self.assertEqual(done, 1, err)
        self.assertIn(f'goes only on {BRANCH}', err)

    def test_the_variable_set_holds_them_without_the_program(self):
        """A variable set and not empty holds the locks and the program is not run; an empty one asks it."""
        self.script('lock.sh', f'touch "{self.base}/ran"; exit 1')
        locks = {'env': self.VARIABLE, 'program': [self.lock]}
        self.assertEqual(self.pre_commit(locks, **{self.VARIABLE: 'session-1'})[0], 1)
        self.assertFalse(os.path.exists(os.path.join(self.base, 'ran')))
        self.assertEqual(self.pre_commit(locks, **{self.VARIABLE: ''})[0], 0)
        self.assertTrue(os.path.exists(os.path.join(self.base, 'ran')))

    def test_the_forms_without_a_program_are_unchanged(self):
        """true and the variable set hold them; false and {"env"} with the variable unset release them; a wrong
        locks is exit 2."""
        self.assertEqual(self.pre_commit(True)[0], 1)
        self.assertEqual(self.pre_commit({'env': self.VARIABLE}, **{self.VARIABLE: '1'})[0], 1)
        self.assertEqual(self.pre_commit(False)[0], 0)
        self.assertEqual(self.pre_commit({'env': self.VARIABLE})[0], 0)
        for locks in ({'program': [self.lock]}, {'env': self.VARIABLE, 'program': []},
                      {'env': self.VARIABLE, 'program': self.lock}, {'env': self.VARIABLE, 'program': ['']},
                      {'env': self.VARIABLE, 'other': 1}, {'env': ''}, 'yes'):  # fmt: skip
            code, err = self.pre_commit(locks)
            self.assertEqual(code, 2, locks)
            self.assertIn('error: the profile locks is true, false, {"env": "<name>"} or', err)


class PointsTest(EntryCase):
    """The profile's points: the programs run after an open, before a close and under a status."""

    # A point program: says its arguments and its folder, writes point.txt into each path, exits with $EXIT_CODE of
    # the file exit-code beside it (0 when absent).
    BODY = (
        'here="$(cd "$(dirname "$0")" && pwd)"; echo "$(basename "$0" .sh): $* in $(pwd -P)"\n'
        'while [ $# -gt 0 ]; do case "$1" in --resume) shift ;; --request) shift 2 ;; *) break ;; esac; done\n'
        'shift; while [ $# -gt 1 ]; do echo point > "$1/point.txt"; shift 2; done\n'
        'exit "$(cat "$here/exit-code" 2>/dev/null || echo 0)"'
    )

    def setUp(self):
        """A profile whose points run the scripts after_open.sh, before_close.sh and status.sh of the base."""
        super().setUp()
        names = ('after_open', 'before_close', 'status')
        programs = {name: [self.script(f'{name}.sh', self.BODY)] for name in names}
        self.points = self.write_profile('points.json', points=programs)

    def fail_with(self, code):
        """Makes every point program exit with code."""
        with open(os.path.join(self.base, 'exit-code'), 'w', encoding='utf-8') as handle:
            handle.write(f'{code}\n')

    def test_after_open_writes_in_the_path(self):
        """after_open runs from the work's folder with --request, the work, the path and its branch, after the path
        is opened and linked, right before open's last line: the file it writes is there; its exit 1 is an attention
        line and open exits 0."""
        self.started('sample', profile=self.points)
        out = self.ok('open', 'feat/sample', '--request', 'sample', profile=self.points)
        path, folder = self.path_of('sample'), os.path.join(self.works, 'sample')
        line = f'after_open: --request sample sample {path} feat/sample in {os.path.realpath(folder)}'
        self.assertEqual(out.strip().splitlines()[-2:], [line, 'request: data/requests/doing/sample.md'])
        with open(os.path.join(path, 'point.txt'), encoding='utf-8') as handle:
            self.assertEqual(handle.read(), 'point\n')
        self.fail_with(1)
        code, out, err = self.wb('open', BRANCH, profile=self.points)
        self.assertEqual(code, 0, err)
        self.assertIn('attention: after_open: exit 1', err)
        self.assertIn(f'after_open: invoice-total {self.path_of()} {BRANCH}', out)
        self.assertTrue(os.path.isfile(os.path.join(self.path_of(), 'point.txt')))

    def test_after_open_on_a_resume(self):
        """An open that resumes a branch of the remote gives --resume."""
        self.ok('open', BRANCH)
        self.ok('discard', 'invoice-total')
        out = self.ok('open', BRANCH, '--resume', profile=self.points)
        self.assertIn(f'after_open: --resume invoice-total {self.path_of()} {BRANCH}', out)

    def test_after_open_on_a_reopen(self):
        """A reopen runs after_open last, never with --resume (even when --resume is given), with --request when it
        links one: the file it writes is in the path again."""
        self.started('sample', profile=self.points)
        self.ok('open', 'feat/sample', '--request', 'sample')
        path, folder = self.path_of('sample'), os.path.join(self.works, 'sample')
        out = self.ok('open', 'feat/sample', '--request', 'sample', '--resume', profile=self.points)
        self.assertIn('path: ../works/sample/billing-api (already open)', out)
        line = f'after_open: --request sample sample {path} feat/sample in {os.path.realpath(folder)}'
        self.assertEqual(out.strip().splitlines()[-2:], [line, 'request: data/requests/doing/sample.md'])
        self.assertTrue(os.path.isfile(os.path.join(path, 'point.txt')))
        out = self.ok('open', 'feat/sample', profile=self.points)
        point = f'after_open: sample {path} feat/sample in {os.path.realpath(folder)}'
        self.assertEqual(out.strip().splitlines()[-2:], [point, 'path: ../works/sample/billing-api (already open)'])

    def test_before_close_exit_1_and_the_work_goes(self):
        """before_close runs after the checks of close pass, before the folder goes: its exit 1 is an attention line,
        the work is removed; a close refused for what it would lose runs nothing; discard and start-over run it too."""
        self.ok('open', BRANCH)
        with open(os.path.join(self.path_of(), 'draft.txt'), 'w', encoding='utf-8') as handle:
            handle.write('draft\n')
        code, out, _ = self.wb('close', 'invoice-total', profile=self.points)
        self.assertEqual(code, 1)
        self.assertNotIn('before_close:', out)
        os.remove(os.path.join(self.path_of(), 'draft.txt'))
        self.fail_with(1)
        code, out, err = self.wb('close', 'invoice-total', profile=self.points)
        self.assertEqual(code, 0, err)
        self.assertIn(f'before_close: invoice-total {self.path_of()} {BRANCH}', out)
        self.assertIn('attention: before_close: exit 1 (above); the folder goes anyway', err)
        self.assertIn('closed: invoice-total', out)
        self.assertFalse(os.path.exists(os.path.join(self.works, 'invoice-total')))
        for command in ('discard', 'start-over'):
            self.ok('open', f'feat/{command}')
            out = self.ok(command, command, profile=self.points)
            self.assertIn(f'before_close: {command} {self.path_of(command)} feat/{command}', out)
            self.assertFalse(os.path.exists(os.path.join(self.works, command)))

    def test_status_prints_under_its_work(self):
        """status runs once per work, after its lines; its exit 1 is said."""
        self.ok('open', BRANCH)
        self.fail_with(1)
        code, out, err = self.wb('status', profile=self.points)
        self.assertEqual(code, 0, err)
        line = f'status: invoice-total {self.path_of()} {BRANCH}'
        self.assertEqual(out.count('status: invoice-total '), 1)
        self.assertLess(out.index('request=none'), out.index(line))
        self.assertIn('attention: status: invoice-total: exit 1', err)

    def test_dry_run_and_no_points(self):
        """--dry-run says what it would run and runs nothing; with no points nothing runs; a wrong points is exit 2."""
        out = self.ok('open', BRANCH, profile=self.points, dry_run=True)
        program = os.path.join(self.base, 'after_open.sh')
        self.assertIn(f'dry-run: would run after_open {program} invoice-total {self.path_of()} {BRANCH}', out)
        self.assertFalse(os.path.exists(self.works))
        out = self.ok('open', BRANCH)
        self.assertNotIn('after_open', out)
        self.assertFalse(os.path.exists(os.path.join(self.path_of(), 'point.txt')))
        out = self.ok('close', 'invoice-total', profile=self.points, dry_run=True)
        self.assertIn('dry-run: would run before_close ', out)
        self.assertTrue(os.path.isdir(self.path_of()))
        for points in ({'after_close': ['x']}, {'status': []}, {'status': 'x'}):
            code, _, err = self.wb('status', profile=self.write_profile('bad.json', points=points))
            self.assertEqual(code, 2, points)
            self.assertIn('error: the profile points is an object of: after_open, before_close, status', err)


class SeveralTest(EntryCase):
    """A work of several repositories (open --repos): every repository checked before anything is created, one path
    each, and the commands acting on each path."""

    def setUp(self):
        """Three repositories of projects/ and a data root of its own with no remote."""
        super().setUp()
        self.sources = {}
        for owner in ('acme', 'globex', 'initech'):
            self.sources[owner], _ = self.repo(f'projects/{owner}/billing-api')
        own = os.path.join(self.base, 'acme-data')
        git(self.base, 'init', '-q', '-b', 'main', own)
        self.add_requests(own)
        git(own, 'add', '-A')
        git(own, 'commit', '-q', '-m', 'chore: the requests')
        self.several = self.write_profile(
            'several.json', repository='given', bases=['../projects'],
            data_root={'in': 'own', 'repository': '../acme-data', 'path': '.', 'branch': 'main', 'remote': None},
        )  # fmt: skip

    def repos_file(self, *owners, name='repos.json'):
        """A --repos file listing the repositories of the owners given, relative to the profile's root."""
        path = os.path.join(self.base, name)
        with open(path, 'w', encoding='utf-8') as handle:
            json.dump([f'../projects/{owner}/billing-api' for owner in owners], handle)
        return path

    def path_in(self, owner, work='invoice-total'):
        """The path of an owner's repository in a work."""
        return os.path.join(self.works, work, f'{owner}--billing-api')

    def commit_unpushed(self, path, name):
        """A commit in a path that stays off the remote: the scanner finds a secret meanwhile, so its hook does not
        push it; returns its sha."""
        self.script('scan.sh', 'exit 1')
        try:
            return self.commit(path, name, 'total\n')
        finally:
            self.script('scan.sh', 'exit 0')

    def test_a_remote_that_cannot_be_read_creates_nothing(self):
        """The second of three has no readable remote: exit 1 naming it, nothing created."""
        missing = os.path.join(self.base, 'missing.git')
        git(self.sources['globex'], 'remote', 'set-url', 'origin', missing)
        code, out, err = self.wb('open', BRANCH, '--repos', self.repos_file('acme', 'globex', 'initech'),
                                 profile=self.several)  # fmt: skip
        self.assertEqual(code, 1)
        self.assertEqual(err.strip().splitlines(), [
            f'refused: {self.sources["globex"]}: the remote origin ({missing}) cannot be read',
            'nothing was created',
        ])  # fmt: skip
        self.assertEqual(out, '')
        self.assertFalse(os.path.exists(self.works))

    def test_a_repository_with_no_remote_among_several(self):
        """One repository of two has no remote: the check accepts it with the attention line (the dry run too); its
        branch is pushed to itself, the other's to its origin."""
        acme = self.sources['acme']
        git(acme, 'remote', 'remove', 'origin')
        repos = self.repos_file('acme', 'globex')
        line = f'attention: {acme} has no remote; the branch is pushed to {acme} itself, not off the machine'
        out = self.ok('open', BRANCH, '--repos', repos, profile=self.several, dry_run=True)
        self.assertIn(line, out)
        self.assertFalse(os.path.exists(self.works))
        out = self.ok('open', BRANCH, '--repos', repos, profile=self.several)
        self.assertEqual(out.count(line), 1)
        start = git(acme, 'rev-parse', 'developer')
        self.assertEqual(git(acme, 'rev-parse', BRANCH), start)
        self.assertEqual(git(f'{acme}.git', 'rev-parse', '-q', '--verify', f'refs/heads/{BRANCH}', check=False), '')
        self.assertNotEqual(git(f'{self.sources["globex"]}.git', 'rev-parse', '-q', '--verify', BRANCH, check=False),
                            '')  # fmt: skip

    def test_open_push_status_and_close(self):
        """Two repositories: two paths, each recording its source, one request link; push pushes both branches;
        status names both paths; close refuses, removing nothing, while one path holds a commit not pushed."""
        self.started('sample', profile=self.several)
        out = self.ok('open', BRANCH, '--work', 'invoice-total', '--repos', self.repos_file('acme', 'globex'),
                      '--request', 'sample', profile=self.several)  # fmt: skip
        for owner in ('acme', 'globex'):
            path = self.path_in(owner)
            self.assertIn(f'opened: {BRANCH} at {path}', out)
            self.assertEqual(git(path, 'config', '--local', f'branch.{BRANCH}.source'), self.sources[owner])
            self.assertNotEqual(git(f'{self.sources[owner]}.git', 'rev-parse', '-q', '--verify', BRANCH, check=False),
                                '')  # fmt: skip
        self.assertLess(out.index(f'at {self.path_in("globex")}'), out.index(f'{self.path_in("acme")}: pushed:'))
        with open(os.path.join(self.works, 'invoice-total', '.request'), encoding='utf-8') as handle:
            self.assertEqual(handle.read(), 'acme-data/requests/doing/sample.md\n')
        shas = {owner: self.commit_unpushed(self.path_in(owner), 'invoice.txt') for owner in ('acme', 'globex')}
        code, _, err = self.wb('close', 'invoice-total', profile=self.several)
        self.assertEqual(code, 1)
        self.assertIn(f'  {self.path_in("acme")}:\n    - commits not on the remote', err)
        self.assertTrue(os.path.isdir(self.path_in('acme')) and os.path.isdir(self.path_in('globex')))
        out = self.ok('push', 'invoice-total', profile=self.several)
        for owner, sha in shas.items():
            self.assertIn(f'pushed: {BRANCH} {sha[:12]} at {self.path_in(owner)}', out)
            self.assertEqual(git(f'{self.sources[owner]}.git', 'rev-parse', BRANCH), sha)
        out = self.ok('status', 'invoice-total', profile=self.several)
        self.assertIn(f'invoice-total: {BRANCH} at {self.path_in("acme")}', out)
        self.assertIn(f'invoice-total: {BRANCH} at {self.path_in("globex")}', out)
        self.assertIn('  globex--billing-api: base developer, ahead 1', out)
        self.assertEqual(out.count('request=acme-data/requests/doing/sample.md'), 1)

    def test_start_over_deletes_on_no_remote_unless_every_path_passes(self):
        """One path's branch got a commit from elsewhere: refused naming it, nothing deleted on either remote, the
        work kept; once that branch is back at what the path pushed, both are deleted and the work removed."""
        self.started('sample', profile=self.several)
        self.ok('open', BRANCH, '--work', 'invoice-total', '--repos', self.repos_file('acme', 'globex'),
                '--request', 'sample', profile=self.several)  # fmt: skip
        origins = {owner: f'{self.sources[owner]}.git' for owner in ('acme', 'globex')}
        pushed = {owner: git(origins[owner], 'rev-parse', BRANCH) for owner in origins}
        other = os.path.join(self.base, 'elsewhere')
        git(self.base, 'clone', '-q', '-b', BRANCH, origins['globex'], other)
        moved = self.commit(other, 'elsewhere.txt', 'from elsewhere\n')
        git(other, 'push', '-q', origins['globex'], BRANCH)
        code, _, err = self.wb('start-over', 'invoice-total', profile=self.several)
        self.assertEqual(code, 1, err)
        self.assertIn(f'refused: {self.path_in("globex")}: ', err)
        self.assertIn('nothing was deleted on any remote; the work stays', err)
        self.assertEqual(git(origins['acme'], 'rev-parse', BRANCH), pushed['acme'])
        self.assertEqual(git(origins['globex'], 'rev-parse', BRANCH), moved)
        self.assertTrue(os.path.isdir(self.path_in('acme')))
        git(origins['globex'], 'update-ref', f'refs/heads/{BRANCH}', pushed['globex'])
        out = self.ok('start-over', 'invoice-total', profile=self.several)
        for owner in origins:
            self.assertIn(f'{self.path_in(owner)}: deleted on the remote: {BRANCH}', out)
            self.assertEqual(git(origins[owner], 'rev-parse', '-q', '--verify', f'refs/heads/{BRANCH}', check=False),
                             '')  # fmt: skip
        self.assertIn(f'next: open {BRANCH} --repos <file> --request sample', out)
        self.assertFalse(os.path.exists(os.path.join(self.works, 'invoice-total')))

    def test_the_points_of_a_work_of_two_paths(self):
        """after_open and status get both paths with their branch, in the order of the file; the status line is
        printed once, under the work."""
        program = self.script('status.sh', 'echo "status: $*"')
        profile = self.write_profile(
            'points.json', repository='given', bases=['../projects'], data_root=None, requests=None,
            points={'after_open': [program], 'status': [program]},
        )  # fmt: skip
        out = self.ok('open', BRANCH, '--repos', self.repos_file('globex', 'acme'), profile=profile)
        pairs = f'{self.path_in("globex")} {BRANCH} {self.path_in("acme")} {BRANCH}'
        self.assertIn(f'status: invoice-total {pairs}', out)
        out = self.ok('status', 'invoice-total', profile=profile)
        pairs = f'{self.path_in("acme")} {BRANCH} {self.path_in("globex")} {BRANCH}'
        self.assertEqual(out.count('status: '), 1)
        self.assertEqual(out.strip().splitlines()[-1], f'status: invoice-total {pairs}')
        out = self.ok('open', BRANCH, '--repos', self.repos_file('globex', 'initech', 'acme'), profile=profile)
        self.assertIn(f'opened: {BRANCH} at {self.path_in("initech")}', out)
        pairs = ' '.join(f'{self.path_in(owner)} {BRANCH}' for owner in ('globex', 'initech', 'acme'))
        self.assertEqual(out.count('status: '), 1)
        self.assertIn(f'status: invoice-total {pairs}', out)

    def test_a_work_of_several_repositories_is_reopened(self):
        """open --repos again: each path that exists reopened, its hooks restored, nothing pushed; a repository added
        to the file gets a new path; another branch in the work is refused, nothing created."""
        self.ok('open', BRANCH, '--repos', self.repos_file('acme', 'globex'), profile=self.several)
        hook = os.path.join(self.path_in('acme'), '.git', 'hooks', 'post-commit')
        os.remove(hook)
        out = self.ok('open', BRANCH, '--repos', self.repos_file('acme', 'globex', 'initech'), profile=self.several)
        for owner in ('acme', 'globex'):
            self.assertIn(f'path: ../works/invoice-total/{owner}--billing-api (already open)', out)
        self.assertIn(f'opened: {BRANCH} at {self.path_in("initech")}', out)
        self.assertNotIn(f'{self.path_in("acme")}: pushed:', out)
        self.assertIn(f'{self.path_in("initech")}: pushed: {BRANCH}', out)
        self.assertTrue(os.path.isfile(hook))
        code, _, err = self.wb('open', 'docs/invoice-total', '--work', 'invoice-total', '--repos',
                               self.repos_file('acme'), profile=self.several)  # fmt: skip
        self.assertEqual(code, 1)
        self.assertIn(f'is open already on {BRANCH}, not docs/invoice-total: use another <work>', err)
        self.assertIn('nothing was created', err)

    def test_run_names_a_path(self):
        """run <work>/<path name> runs only in that path; run <work> on a work of several paths is a usage error
        naming them."""
        self.ok('open', BRANCH, '--repos', self.repos_file('acme', 'globex'), profile=self.several)
        out = self.ok('run', 'invoice-total/globex--billing-api', '--', 'python3', '-c',
                      'import os; print(os.getcwd())', profile=self.several)  # fmt: skip
        self.assertEqual(out.strip(), self.path_in('globex'))
        code, _, err = self.wb('run', 'invoice-total', '--', 'ls', profile=self.several)
        self.assertEqual(code, 2)
        self.assertIn('holds several paths (acme--billing-api, globex--billing-api)', err)
        code, _, err = self.wb('run', 'invoice-total/initech--billing-api', '--', 'ls', profile=self.several)
        self.assertEqual((code, err.strip()), (1, 'refused: no path initech--billing-api in the work invoice-total'))

    def heads(self):
        """The sha each origin of acme and globex holds for BRANCH."""
        return {owner: git(f'{self.sources[owner]}.git', 'rev-parse', BRANCH) for owner in ('acme', 'globex')}

    def test_push_names_a_path(self):
        """A commit in each of two paths: push <work>/<path name> moves only that branch on its remote; its dry run
        moves none."""
        self.ok('open', BRANCH, '--repos', self.repos_file('acme', 'globex'), profile=self.several)
        sha = self.commit_unpushed(self.path_in('acme'), 'invoice.txt')
        self.commit_unpushed(self.path_in('globex'), 'invoice.txt')
        before = self.heads()
        self.assertNotEqual(before['acme'], sha)
        out = self.ok('push', 'invoice-total/acme--billing-api', profile=self.several, dry_run=True)
        self.assertEqual(out, f'dry-run: would push {BRANCH} from {self.path_in("acme")} to origin\n')
        self.assertEqual(self.heads(), before)
        out = self.ok('push', 'invoice-total/acme--billing-api', profile=self.several)
        self.assertEqual(out, f'pushed: {BRANCH} {sha[:12]}\n')
        self.assertEqual(self.heads(), {'acme': sha, 'globex': before['globex']})

    def test_push_of_a_path_judges_that_path_alone(self):
        """An env file committed in globex does not hold the push of acme; the push of globex is refused, the line
        naming the branch."""
        self.ok('open', BRANCH, '--repos', self.repos_file('acme', 'globex'), profile=self.several)
        sha = self.commit_unpushed(self.path_in('acme'), 'invoice.txt')
        self.commit(self.path_in('globex'), 'config/.env', 'KEY=example\n')
        before = self.heads()
        self.ok('push', 'invoice-total/acme--billing-api', profile=self.several)
        self.assertEqual(self.heads(), {'acme': sha, 'globex': before['globex']})
        code, out, err = self.wb('push', 'invoice-total/globex--billing-api', profile=self.several)
        self.assertEqual((code, out), (1, ''), err)
        self.assertIn('these commits carry a local env file: config/.env', err)
        self.assertIn(f'\nNOT pushed: {BRANCH} stays only in this path; run: workbranch.py push '
                      'invoice-total/globex--billing-api\n', err)  # fmt: skip
        self.assertEqual(self.heads(), {'acme': sha, 'globex': before['globex']})

    def test_push_of_an_unknown_path_pushes_nothing(self):
        """A path name the work does not hold: exit 1 naming the paths of the work, no branch moved."""
        self.ok('open', BRANCH, '--repos', self.repos_file('acme', 'globex'), profile=self.several)
        for owner in ('acme', 'globex'):
            self.commit_unpushed(self.path_in(owner), 'invoice.txt')
        before = self.heads()
        code, out, err = self.wb('push', 'invoice-total/initech--billing-api', profile=self.several)
        self.assertEqual((code, out), (1, ''))
        self.assertEqual(err, 'refused: no path initech--billing-api in the work invoice-total (acme--billing-api, '
                              'globex--billing-api): nothing pushed\n')  # fmt: skip
        self.assertEqual(self.heads(), before)

    def test_a_failure_after_the_checks_removes_what_was_created(self):
        """A tag of the branch's name in the second repository (no check before creating sees it): the first path
        is removed, nothing pushed, exit 1."""
        git(self.sources['globex'], 'tag', BRANCH)
        code, out, err = self.wb('open', BRANCH, '--repos', self.repos_file('acme', 'globex'), profile=self.several)
        self.assertEqual(code, 1, err)
        self.assertIn(f'removed: {self.path_in("acme")}', out)
        self.assertIn(f'refused: {self.sources["globex"]}: {BRANCH} is the name of a tag', err)
        self.assertFalse(os.path.exists(os.path.join(self.works, 'invoice-total')))
        self.assertEqual(git(f'{self.sources["acme"]}.git', 'rev-parse', '-q', '--verify', BRANCH, check=False), '')

    def test_a_request_refused_is_named_once(self):
        """open --repos --request on a data root of its own whose index cannot be read: refused, request:<name> written
        once, nothing created; on one that is no git repository: refused naming it, before any path opens."""
        own = os.path.join(self.base, 'acme-data')
        with open(os.path.join(own, 'requests', 'index.json'), 'w', encoding='utf-8') as handle:
            handle.write('{broken')
        git(own, 'commit', '-q', '-am', 'chore: an index that cannot be read')
        for dry_run in (True, False):
            code, out, err = self.wb('open', BRANCH, '--repos', self.repos_file('acme'), '--request', 'sample',
                                     profile=self.several, dry_run=dry_run)  # fmt: skip
            self.assertEqual(code, 1, out + err)
            self.assertEqual(err.count('request:sample:'), 1, err)
            self.assertTrue(err.startswith('refused: request:sample: '), err)
            self.assertTrue(err.endswith('\nnothing was created\n'), err)
            self.assertFalse(os.path.exists(self.works))
        shutil.rmtree(os.path.join(own, '.git'))
        code, out, err = self.wb('open', BRANCH, '--repos', self.repos_file('acme'), '--request', 'sample',
                                 profile=self.several)  # fmt: skip
        self.assertEqual(code, 1, out + err)
        self.assertTrue(err.startswith(f'refused: {own} is not a git repo: the request cannot move ('), err)
        self.assertIn('; nothing was changed\nnothing was created', err)
        self.assertFalse(os.path.exists(self.works))
        self.assertEqual(git(f'{self.sources["acme"]}.git', 'rev-parse', '-q', '--verify', BRANCH, check=False), '')

    def test_an_index_changed_here_that_cannot_be_read(self):
        """open --repos --request on a data root of its own whose index holds a change not committed that cannot be
        read: refused naming the index, before any path opens, nothing committed; the same index committed is left to
        the checks of the start (above)."""
        own = os.path.join(self.base, 'acme-data')
        head = git(own, 'rev-parse', 'HEAD')
        with open(os.path.join(own, 'requests', 'index.json'), 'w', encoding='utf-8') as handle:
            handle.write('{broken')
        code, out, err = self.wb('open', BRANCH, '--repos', self.repos_file('acme'), '--request', 'sample',
                                 profile=self.several)  # fmt: skip
        self.assertEqual(code, 1, out + err)
        # --repos names the request on the line of its refusal, and says once that nothing was created.
        self.assertTrue(err.startswith('refused: request:sample: acme-data/requests/index.json cannot be read ('), err)
        self.assertTrue(err.rstrip('\n').endswith(' index check)\nnothing was created'), err)
        self.assertFalse(os.path.exists(self.works))
        self.assertEqual(git(own, 'rev-parse', 'HEAD'), head)
        self.assertEqual(git(f'{self.sources["acme"]}.git', 'rev-parse', '-q', '--verify', BRANCH, check=False), '')

    def test_usage_errors_and_the_kinds(self):
        """--repos with --repo, a repository twice, an empty list: exit 2; the kinds of the profile give each
        repository its own kind; a path name twice is refused."""
        for argv in (['--repos', self.repos_file('acme'), '--repo', '../projects/acme/billing-api'],
                     ['--repos', self.repos_file('acme', 'acme')], ['--repos', self.repos_file()]):  # fmt: skip
            self.assertEqual(self.wb('open', BRANCH, *argv, profile=self.several)[0], 2, argv)
        self.repo('infra/acme/billing-api')
        kinds = self.write_profile('kinds.json', repository='given', bases=['../projects', '../infra'],
                                   kinds={'../infra': 'infrastructure'}, data_root=None, requests=None)  # fmt: skip
        both = os.path.join(self.base, 'both.json')
        with open(both, 'w', encoding='utf-8') as handle:
            json.dump(['../projects/acme/billing-api', '../infra/acme/billing-api'], handle)
        code, _, err = self.wb('open', BRANCH, '--repos', both, profile=kinds)
        self.assertEqual(code, 1)
        self.assertIn('its path name acme--billing-api is the path name of another repository given', err)
        self.assertFalse(os.path.exists(self.works))
        with open(both, 'w', encoding='utf-8') as handle:
            json.dump(['../projects/globex/billing-api', '../infra/acme/billing-api'], handle)
        self.ok('open', BRANCH, '--repos', both, profile=kinds)
        self.assertEqual(git(self.path_in('globex'), 'config', '--local', f'branch.{BRANCH}.kind'), 'project')
        self.assertEqual(git(self.path_in('acme'), 'config', '--local', f'branch.{BRANCH}.kind'), 'infrastructure')
        code, _, err = self.wb('status', profile=self.write_profile('bad.json', kinds={'../infra': 'x'}))
        self.assertEqual((code, err.strip()),
                         (2, 'error: the profile kinds is an object from a base folder of the profile bases to a '
                             'kind'))  # fmt: skip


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


class IndexStatusTest(EntryCase):
    """index status: the works that link a request (through the profile's session_names program) and the language of
    the profile's settings file reach the index program; the other index commands pass through unchanged."""

    def setUp(self):
        """A work sample linking request:sample, a work free linking none, a settings file in pt-BR, and an index
        program that records its argv (index_args.json) and its exit 0."""
        super().setUp()
        self.started('sample')
        self.ok('open', 'feat/sample', '--request', 'sample')
        self.ok('open', 'feat/free')
        with open(os.path.join(self.base, 'settings.json'), 'w', encoding='utf-8') as handle:
            json.dump({'language': 'pt-BR'}, handle)
        self.argv_file = os.path.join(self.base, 'index_args.json')
        self.recorder = os.path.join(self.base, 'index_recorder.py')
        with open(self.recorder, 'w', encoding='utf-8') as handle:
            handle.write(f'import json, sys\njson.dump(sys.argv[1:], open({self.argv_file!r}, "w"))\n')

    def profile_with(self, name='status.json', session_names=None, language=True, **changes):
        """A profile whose index program is the recorder, with session_names when given and the language settings."""
        programs = {'git_flow': helpers.GIT_FLOW, 'index_py': self.recorder}
        programs.update({'session_names': session_names} if session_names else {})
        language = {'from': '../settings.json', 'to': '.claude/settings.local.json'} if language else None
        return self.write_profile(name, programs=programs, language=language, **changes)

    def index_argv(self, *args, profile):
        """Runs index with args; returns the argv the index program got."""
        self.ok('index', *args, profile=profile)
        with open(self.argv_file, encoding='utf-8') as handle:
            return json.load(handle)

    def value_of(self, argv, option):
        """The value after option in argv, or None."""
        return argv[argv.index(option) + 1] if option in argv else None

    def test_status_gets_the_works_and_the_language(self):
        """index status: --works with the one work linking a request and its clones, --language pt-BR, the
        profile's index_args before the command; with --works or --language given, each is left alone."""
        profile = self.profile_with(index_args=['--group', 'acme'])
        argv = self.index_argv('status', profile=profile)
        self.assertEqual(argv[argv.index('--group') : argv.index('status')], ['--group', 'acme'])
        works = [{'work': 'sample', 'request': 'request:sample', 'clones': [self.path_of('sample')]}]
        self.assertEqual(json.loads(self.value_of(argv, '--works')), works)
        self.assertEqual(self.value_of(argv, '--language'), 'pt-BR')
        argv = self.index_argv('--group', 'other', 'status', '--works', '{}', '--language', 'es', profile=profile)
        self.assertEqual((argv.count('--works'), argv.count('--language')), (1, 1))
        self.assertEqual((self.value_of(argv, '--works'), self.value_of(argv, '--language')), ('{}', 'es'))
        argv = self.index_argv('status', profile=self.profile_with('bare.json', language=False))
        self.assertNotIn('--language', argv)
        for other in (['show', 'request:sample'], ['next']):
            argv = self.index_argv(*other, profile=profile)
            self.assertEqual(argv[argv.index(other[0]) :], other)

    def test_session_names_program(self):
        """The works go through session_names (the JSON on its stdin); a program that fails, cannot start or prints
        no JSON leaves the plain JSON, with an attention line."""
        named = self.script('names.sh', 'python3 -c "import json,sys; print(json.dumps({w[\'work\']: w[\'request\'] '
                                        'for w in json.load(sys.stdin)}))"')  # fmt: skip
        argv = self.index_argv('status', profile=self.profile_with('named.json', session_names=named))
        self.assertEqual(json.loads(self.value_of(argv, '--works')), {'sample': 'request:sample'})
        plain = [{'work': 'sample', 'request': 'request:sample', 'clones': [self.path_of('sample')]}]
        failing = (
            self.script('fails.sh', 'cat >/dev/null; echo "{}"; exit 1'),
            self.script('words.sh', 'cat >/dev/null; echo not json'),
            os.path.join(self.base, 'none.sh'),
        )
        for program in failing:
            profile = self.profile_with('failing.json', session_names=program)
            code, out, err = self.wb('index', 'status', profile=profile)
            self.assertEqual(code, 0, out + err)
            self.assertIn('attention: session_names:', err)
            with open(self.argv_file, encoding='utf-8') as handle:
                argv = json.load(handle)
            self.assertEqual(json.loads(self.value_of(argv, '--works')), plain, program)

    def test_session_names_as_an_argv(self):
        """session_names given as a list: started with its own words, {profile} the profile's path, the works on its
        stdin."""
        named = self.script('names.sh', 'cat >/dev/null; python3 -c "import json,sys; print(json.dumps(sys.argv[1:]))" '
                                        '"$@"')  # fmt: skip
        profile = self.profile_with('argv.json', session_names=['bash', named, '--profile', '{profile}'])
        argv = self.index_argv('status', profile=profile)
        self.assertEqual(json.loads(self.value_of(argv, '--works')), ['--profile', profile])


class ViewFetchTest(EntryCase):
    """index next, eligible and status with a data root in a repository of its own (eligible here, which the stand-in
    has too): its remote fetched first, every branch into its tracking refs and no tag; one that cannot be fetched says
    so in one attention line and the index program runs on the refs as they are."""

    def setUp(self):
        """The data repository acme-data (the requests at its top) with its bare origin, and a profile naming it."""
        super().setUp()
        self.own, self.own_origin = self.repo('acme-data', permanents=('developer',))
        self.add_requests(self.own)
        git(self.own, 'add', '-A')
        git(self.own, 'commit', '-q', '-m', 'chore: the requests')
        git(self.own, 'push', '-q', 'origin', 'developer')
        self.own_profile = self.write_profile('own.json', data_root={'in': 'own', 'repository': '../acme-data',
                                                                     'path': '.', 'branch': 'developer',
                                                                     'remote': 'origin'})  # fmt: skip

    def test_view_fetch_takes_every_branch_and_no_tag(self):
        """A work branch and a tag pushed elsewhere: after index eligible the checkout knows the branch, not the tag,
        and nothing is said."""
        clone = os.path.join(self.base, 'elsewhere')
        git(self.base, 'clone', '-q', '-b', 'developer', self.own_origin, clone)
        git(clone, 'switch', '-q', '-c', 'feat/elsewhere')
        self.commit(clone, 'notes.txt', 'a note\n')
        git(clone, 'tag', 'v0.0.1-test')
        git(clone, 'push', '-q', 'origin', 'feat/elsewhere', 'v0.0.1-test')
        code, out, err = self.wb('index', 'eligible', 'request:sample', profile=self.own_profile)
        self.assertEqual(code, 0, out + err)
        self.assertNotIn('attention', err)
        self.assertEqual(git(self.own, 'rev-parse', 'refs/remotes/origin/feat/elsewhere'),
                         git(clone, 'rev-parse', 'HEAD'))  # fmt: skip
        self.assertEqual(git(self.own, 'tag', '--list'), '')

    def test_view_fetch_of_an_own_data_root_says_when_it_fails(self):
        """The remote gone: one attention line, the index program run anyway on the refs as they are."""
        git(self.own, 'remote', 'set-url', 'origin', os.path.join(self.base, 'gone.git'))
        code, out, err = self.wb('index', 'eligible', 'request:sample', profile=self.own_profile)
        self.assertEqual(code, 0, out + err)
        self.assertIn('attention: the remote of acme-data/ could not be fetched: the work in progress is read from its '
                      'refs as they are', err)  # fmt: skip
        self.assertEqual(err.count('attention'), 1)


class StepsTest(EntryCase):
    """step start, done and range of a request with several steps, and merged waiting for its last step."""

    WORDS = {'statuses': ['to-do', 'doing', 'done'], 'unit': 'stage', 'merge': '/merge', 'stepless': ['fix']}

    def setUp(self):
        """sample of two steps (s1, s2) and other of one, on origin's developer; a profile with the steps."""
        super().setUp()
        self.with_steps(self.data)
        git(self.root, 'add', '-A')
        git(self.root, 'commit', '-q', '-m', 'chore: the steps')
        git(self.root, 'push', '-q', 'origin', 'developer')
        self.stepped = self.write_profile('steps.json', steps=self.WORDS)

    def with_steps(self, data):
        """Gives sample the steps s1 and s2 and other the one step s1, in to-do, in the index of a data root."""
        for name, ids in (('sample', ('s1', 's2')), ('other', ('s1',))):
            value = json.dumps([{'id': i, 'status': 'to-do'} for i in ids])
            done = helpers.index(data, 'set', f'request:{name}', f'steps={value}')
            self.assertEqual(done.returncode, 0, done.stderr)

    def step(self, *args, profile=None, **kwargs):
        """Runs step <args> with the steps profile; returns (exit code, stdout, stderr)."""
        return self.wb('step', *args, profile=profile or self.stepped, **kwargs)

    def steps_in(self, path, name='sample'):
        """{id: step} of request:<name> in the index of the data root of a path."""
        done = helpers.index(os.path.join(path, 'data'), 'show', f'request:{name}', '--json')
        return {s['id']: s for s in json.loads(done.stdout)['item']['steps']}

    def open_sample(self, branch='feat/sample'):
        """Starts sample and opens its work; returns its path."""
        self.started('sample', profile=self.stepped)
        self.ok('open', branch, '--request', 'sample', profile=self.stepped)
        return self.path_of(branch.partition('/')[2])

    def move_developer(self, name, text):
        """A commit on origin's developer, made in the root; returns its sha."""
        sha = self.commit(self.root, name, text, message=f'feat: {name} on developer')
        git(self.root, 'push', '-q', 'origin', 'developer')
        return sha

    def test_two_steps_start_done_range_and_merged(self):
        """step start records s1 doing with its base in one commit, pushed; again: already. merged waits. step done
        records the sha; again: refused. step range reviews the commit and skips the records and a clean merge;
        developer moved: the next step start merges it first. After s2: merged records the request."""
        path = self.open_sample()
        out = self.ok('step', 'start', 'sample', profile=self.stepped, session='s-1')
        self.assertIn(f'up to date: {path}: developer has nothing new', out)
        self.assertIn('chore(requests): step s1 of sample: ', out)
        head = git(path, 'rev-parse', 'HEAD')
        self.assertEqual(self.on_remote('feat/sample'), head)
        message = git(path, 'log', '-1', '--format=%B')
        self.assertTrue(message.startswith('chore(requests): step s1 of sample\n\n- status=doing\n- base=[{"name":'
                                           '"billing-api","sha":"'), message)  # fmt: skip
        self.assertTrue(message.endswith('[#automatic-agent-commit]'), message)
        s1 = self.steps_in(path)['s1']
        self.assertEqual(
            (s1['status'], s1['base']), ('doing', [{'name': 'billing-api', 'sha': git(path, 'rev-parse', 'HEAD^')}])
        )
        code, out, _ = self.step('start', 'sample')
        self.assertEqual((code, out.strip()), (0, 'already: request:sample s1 started (its base is recorded)'))
        self.assertEqual(git(path, 'rev-parse', 'HEAD'), head)
        work = self.commit(path, 'invoice.txt', 'total\n')
        out = self.ok('step', 'range', 'sample', profile=self.stepped)
        self.assertIn('(the merge base with origin/developer)', out)
        self.assertIn(f'skip: {head[:12]} chore(requests): step s1 of sample (a step record', out)
        self.assertIn(f'review: {work[:12]} feat: invoice.txt', out)
        self.assertIn('summary: 1 to review, 0 resolutions, 1 skipped', out)
        code, _, err = self.wb('merged', 'sample', profile=self.stepped)
        self.assertEqual(code, 1)
        self.assertIn('request:sample has a stage not done: its next stage is s1 (doing)', err)
        out = self.ok('step', 'done', 'sample', profile=self.stepped)
        self.assertIn('next: step start sample (s2)', out)
        s1 = self.steps_in(path)['s1']
        self.assertEqual((s1['status'], s1['sha']), ('done', [{'name': 'billing-api', 'sha': work}]))
        self.assertEqual(self.on_remote('feat/sample'), git(path, 'rev-parse', 'HEAD'))
        code, _, err = self.step('done', 'sample')
        self.assertEqual(code, 1)
        self.assertIn('request:sample: no stage started: run step start sample first', err)
        moved = self.move_developer('tax.txt', 'tax\n')
        out = self.ok('step', 'start', 'sample', profile=self.stepped)
        merge = git(path, 'rev-parse', 'HEAD^')
        self.assertIn(f'merged: {path}: origin/developer into feat/sample ({merge[:12]})', out)
        self.assertTrue(helpers.git(path, 'merge-base', '--is-ancestor', moved, 'HEAD', check=False) == '')
        self.assertEqual(self.steps_in(path)['s2']['base'], [{'name': 'billing-api', 'sha': merge}])
        later = self.commit(path, 'total.txt', 'sum\n')
        done = json.loads(self.ok('step', 'range', 'sample', '--json', profile=self.stepped))
        self.assertEqual((done['from'], done['why'], done['head']), (work, 'the stage s1 done', later))
        kinds = [(c['as'], c['title']) for c in done['commits']]
        self.assertIn(('skip', 'chore(requests): step s1 of sample'), kinds)
        self.assertIn(('skip', 'Merge origin/developer into feat/sample'), kinds)
        self.assertEqual(kinds[-1], ('review', 'feat: total.txt'))
        out = self.ok('step', 'done', 'sample', profile=self.stepped)
        self.assertIn('next: /merge', out)
        code, _, err = self.step('done', 'sample')
        self.assertEqual(code, 1)
        self.assertIn('every stage is done', err)
        code, _, err = self.step('start', 'sample')
        self.assertEqual(code, 1)
        self.assertIn('every stage is done', err)
        out = self.ok('merged', 'sample', profile=self.stepped)
        self.assertIn('merged: request:sample recorded in feat/sample', out)

    def test_step_start_prints_the_resolved_lines(self):
        """other edited in to-do in the work branch, moved to doing with another text on developer, the indexes
        merged by the driver: step start completes the merge by the index paths, other kept as developer has it, one
        line saying so, then the step recorded."""
        with open(os.path.join(self.root, '.gitattributes'), 'w', encoding='utf-8') as handle:
            handle.write(f'data/*/index.json merge={helpers.INDEX_DRIVER_NAME}\n')
        git(self.root, 'add', '.gitattributes')
        git(self.root, 'commit', '-q', '-m', 'chore: the driver of the indexes')
        git(self.root, 'push', '-q', 'origin', 'developer')
        path = self.open_sample()
        self.commit(path, 'data/requests/to-do/other.md', '# other of billing-api\n\nThe branch.\n')
        done = helpers.index(self.data, 'move', 'request:other', 'doing', '--start-anyway')
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        with open(os.path.join(self.data, 'requests', 'doing', 'other.md'), 'w', encoding='utf-8') as handle:
            handle.write('# other of billing-api\n\nDeveloper.\n')
        git(self.root, 'add', '-A')
        git(self.root, 'commit', '-q', '-m', 'chore(requests): start other')
        git(self.root, 'push', '-q', 'origin', 'developer')
        out = self.ok('step', 'start', 'sample', profile=self.stepped)
        self.assertIn('resolved: request:other kept as developer has it: data/requests/doing/other.md\n', out)
        merge = git(path, 'rev-parse', 'HEAD^')
        self.assertIn(f'merged: {path}: origin/developer into feat/sample ({merge[:12]}), the files of the items where '
                      'the merged index names them', out)  # fmt: skip
        self.assertIn('chore(requests): step s1 of sample: ', out)
        self.assertEqual(git(path, 'log', '-1', '--format=%s', merge), 'Merge origin/developer into feat/sample')
        self.assertEqual(git(path, 'show', 'HEAD:data/requests/doing/other.md'), '# other of billing-api\n\nDeveloper.')
        self.assertNotIn('data/requests/to-do/other.md', git(path, 'ls-files', 'data/requests'))

    def test_a_conflict_records_nothing(self):
        """developer and the work branch change the same file: step start exits 3 naming it, nothing recorded."""
        path = self.open_sample()
        self.commit(path, 'README.md', '# billing-api of the work\n')
        self.move_developer('README.md', '# billing-api of developer\n')
        code, out, err = self.step('start', 'sample')
        self.assertEqual(code, 3, out + err)
        self.assertIn(f'conflict: {path}: README.md', err)
        self.assertIn('then run step start sample again: nothing was recorded; s1 is recorded then', err)
        self.assertEqual(self.steps_in(path)['s1']['status'], 'to-do')
        self.assertNotIn('step s1', git(path, 'log', '-1', '--format=%s'))

    def test_refusals(self):
        """One step, a path not clean, commits not pushed, a stepless branch, no steps in the profile, --at errors."""
        self.started('other', '--start-anyway', profile=self.stepped)
        self.ok('open', 'feat/other', '--request', 'other', profile=self.stepped)
        code, _, err = self.step('start', 'other')
        self.assertEqual((code, err.strip()), (1, 'refused: request:other runs as one stage, with no step start'))
        path = self.open_sample()
        with open(os.path.join(path, 'draft.txt'), 'w', encoding='utf-8') as handle:
            handle.write('draft\n')
        code, _, err = self.step('start', 'sample')
        self.assertEqual(code, 1)
        self.assertIn(f'refused: {path}: 1 file(s) not committed: commit them first', err)
        os.remove(os.path.join(path, 'draft.txt'))
        hook = os.path.join(path, '.git', 'hooks', 'post-commit')
        os.rename(hook, hook + '.off')
        git(path, 'commit', '-q', '--allow-empty', '-m', 'chore: not pushed')
        os.rename(hook + '.off', hook)
        code, _, err = self.step('start', 'sample')
        self.assertEqual(code, 1)
        self.assertIn(f'refused: {path}: 1 commit(s) not on origin: push them first', err)
        self.assertEqual(self.steps_in(path)['s1']['status'], 'to-do')
        self.assertEqual(self.wb('step', 'start', 'sample')[0], 2)
        for at in ('acme=abc', 'billing-api=', 'one,two', ''):
            self.assertEqual(self.step('done', 'sample', '--at', at)[0], 2, at)
        for action in ('start', 'done', 'range'):
            code, _, err = self.step(action, 'sample', '--request', '')
            self.assertEqual((code, err.strip()), (2, 'error: --request needs a name'))
        self.assertEqual(self.step('fly', 'sample')[0], 2)
        fix = self.write_profile('fix.json', steps=self.WORDS)
        # The put back goes in feat/sample: developer, which got the start before the moves went into the branches,
        # still holds it in doing, so the open of fix/sample starts nothing.
        self.ok('discard', 'sample', profile=fix)
        self.ok('open', 'fix/sample', '--request', 'sample', profile=fix)
        code, _, err = self.step('start', 'sample', profile=fix)
        self.assertEqual(code, 1)
        self.assertIn('fix/sample is a fix branch: it runs with no stages', err)

    def test_a_done_needs_a_settled_path(self):
        """step done with changes not committed, or HEAD on another branch: refused, nothing recorded; with a commit its
        hook left behind: pushed first. A sha alone in --at is the one path's; one that is no commit: refused."""
        path = self.open_sample()
        self.ok('step', 'start', 'sample', profile=self.stepped)
        draft = os.path.join(path, 'draft.txt')
        with open(draft, 'w', encoding='utf-8') as handle:
            handle.write('draft\n')
        code, _, err = self.step('done', 'sample')
        self.assertEqual(code, 1)
        self.assertIn(f'refused: {path}: 1 file(s) not committed: commit them first\nnothing was recorded', err)
        os.remove(draft)
        git(path, 'switch', '-q', '--detach')
        for action in ('start', 'done'):
            code, out, err = self.step(action, 'sample')
            if action == 'start':  # Started already: said before the paths are read.
                self.assertEqual(code, 0, out + err)
                continue
            self.assertEqual(code, 1)
            self.assertIn(f'refused: {path}: HEAD is not on feat/sample: git switch feat/sample first', err)
        git(path, 'switch', '-q', 'feat/sample')
        self.assertEqual(self.steps_in(path)['s1']['status'], 'doing')
        hook = os.path.join(path, '.git', 'hooks', 'post-commit')
        os.rename(hook, hook + '.off')
        git(path, 'commit', '-q', '--allow-empty', '-m', 'chore: not pushed')
        os.rename(hook + '.off', hook)
        left = git(path, 'rev-parse', 'HEAD')
        code, _, err = self.step('done', 'sample', '--at', 'none-such')
        self.assertEqual(code, 1)
        self.assertIn('none-such is not a commit of feat/sample: nothing was recorded', err)
        self.ok('step', 'done', 'sample', '--at', left[:12], profile=self.stepped)
        self.assertEqual(self.steps_in(path)['s1']['sha'], [{'name': 'billing-api', 'sha': left}])
        self.assertEqual(self.on_remote('feat/sample'), git(path, 'rev-parse', 'HEAD'))

    def test_a_start_on_another_branch_is_refused(self):
        """HEAD not on the work branch: refused before anything is merged or recorded."""
        path = self.open_sample()
        git(path, 'switch', '-q', '--detach')
        code, _, err = self.step('start', 'sample')
        self.assertEqual(code, 1)
        self.assertIn(f'refused: {path}: HEAD is not on feat/sample: git switch feat/sample first', err)
        self.assertIn('nothing was merged or recorded', err)

    def test_a_merge_a_hook_refuses_is_left_to_finish(self):
        """The base merges with no conflict and a hook refuses its commit: exit 3 as a conflict, the merge left there,
        nothing recorded; committed by hand, the step starts."""
        path = self.open_sample()
        self.move_developer('tax.txt', 'tax\n')
        hook = os.path.join(path, '.git', 'hooks', 'commit-msg')
        with open(hook, 'w', encoding='utf-8') as handle:
            handle.write('#!/bin/sh\necho "not on a holiday" >&2\nexit 1\n')
        os.chmod(hook, 0o755)
        code, out, err = self.step('start', 'sample')
        self.assertEqual(code, 3, out + err)
        self.assertIn(f'conflict: {path}: in no file; the merge is made and its commit was refused: ', err)
        self.assertIn('not on a holiday', err)
        self.assertIn('run step start sample again: nothing was recorded', err)
        self.assertEqual(self.steps_in(path)['s1']['status'], 'to-do')
        os.remove(hook)
        git(path, 'commit', '-q', '--no-edit')
        self.ok('step', 'start', 'sample', profile=self.stepped)
        self.assertEqual(self.steps_in(path)['s1']['status'], 'doing')

    def test_a_range_reads_the_remote(self):
        """step range fetches the base first: a remote that cannot be read, or a path that records no base, is refused
        with its reason."""
        path = self.open_sample()
        url = git(path, 'remote', 'get-url', 'origin')
        git(path, 'remote', 'set-url', 'origin', os.path.join(self.base, 'gone.git'))
        code, out, err = self.step('range', 'sample')
        self.assertEqual((code, out), (1, ''))
        self.assertIn(f'{path}: origin could not be fetched: fatal: ', err)
        git(path, 'remote', 'set-url', 'origin', url)
        out = self.ok('step', 'range', 'sample', profile=self.stepped)
        self.assertIn('(the merge base with origin/developer)', out)

    def test_the_request_of_a_step(self):
        """--request names the request, the one the work links or another; a work that links none, none given: a usage
        error."""
        path = self.open_sample()
        code, _, err = self.step('start', 'sample', '--request', 'other')
        self.assertEqual((code, err.strip()), (1, 'refused: request:other runs as one stage, with no step start'))
        self.ok('open', 'feat/loose', profile=self.stepped)
        code, _, err = self.step('start', 'loose')
        self.assertEqual((code, err.strip()),
                         (2, 'error: the work loose records no request: name it with --request <name>'))  # fmt: skip
        self.assertEqual(self.steps_in(path)['s1']['status'], 'to-do')

    def test_a_data_root_of_its_own(self):
        """step start and done are transition commits of the data repository; a new branch after a start over puts
        back the steps done whose sha it lacks."""
        own = os.path.join(self.base, 'acme-data')
        git(self.base, 'init', '-q', '-b', 'main', own)
        self.add_requests(own)
        self.with_steps(own)
        git(own, 'add', '-A')
        git(own, 'commit', '-q', '-m', 'chore: the requests')
        profile = self.write_profile('own.json', steps=self.WORDS, data_root={
            'in': 'own', 'repository': '../acme-data', 'path': '.', 'branch': 'main', 'remote': None})  # fmt: skip
        self.started('sample', profile=profile)
        self.ok('open', 'feat/sample', '--request', 'sample', profile=profile)
        path = self.path_of('sample')
        out = self.ok('step', 'start', 'sample', profile=profile)
        self.assertIn('chore(requests): step s1 of sample: ', out)
        self.assertIn('committed, not pushed (no remote)', out)
        self.assertEqual(git(own, 'log', '-1', '--format=%s'), 'chore(requests): step s1 of sample')
        work = self.commit(path, 'invoice.txt', 'total\n')
        self.ok('step', 'done', 'sample', profile=profile)
        self.assertIn(f'- sha=[{{"name":"billing-api","sha":"{work}"}}]', git(own, 'log', '-1', '--format=%b'))
        self.ok('start-over', 'sample', profile=profile)
        out = self.ok('open', 'feat/sample', '--request', 'sample', profile=profile)
        self.assertIn('chore(requests): reset steps of sample', out)
        index = json.loads(git(own, 'show', 'main:requests/index.json'))
        steps = next(i for i in index['items'] if i['name'] == 'sample')['steps']
        self.assertEqual(steps[0], {'id': 's1', 'status': 'to-do'})

    def test_a_step_record_left_unpushed_is_never_pushed(self):
        """A data root of its own with a remote: a step record a stopped run committed and never pushed is never
        pushed by the next transition."""
        own, own_origin = self.repo('acme-data', permanents=('developer',))
        self.add_requests(own)
        self.with_steps(own)
        git(own, 'add', '-A')
        git(own, 'commit', '-q', '-m', 'chore: the requests')
        git(own, 'push', '-q', 'origin', 'developer')
        profile = self.write_profile('own.json', steps=self.WORDS, data_root={
            'in': 'own', 'repository': '../acme-data', 'path': '.', 'branch': 'developer',
            'remote': 'origin'})  # fmt: skip
        self.started('sample', profile=profile)
        before = git(own_origin, 'rev-parse', 'developer')
        done = helpers.index(own, 'set', 'request:sample', '--step', 's1', 'status=doing')
        self.assertEqual(done.returncode, 0, done.stderr)
        git(own, 'add', '-A')
        git(own, 'commit', '-q', '-m', 'chore(requests): step s1 of sample', '-m', '- status=doing')
        left = git(own, 'rev-parse', 'HEAD')
        code, out, err = self.wb('drop', 'other', '--reason', 'replaced', profile=profile)
        self.assertEqual(code, 0, out + err)
        assert_left_alone(self, own, own_origin, left, before, 'chore(requests): drop other', err)

    def test_a_record_with_another_change_waiting(self):
        """A data root of its own where the entry of other and the file of sample have changes not committed: step
        start and step done each make one commit of the entry of sample alone, pushed from the temporary clone; the
        checkout stays as it was, the two changes on disk, one attention line naming them; run again, neither commits
        anything."""
        own, own_origin = self.repo('acme-data', permanents=('developer',))
        self.add_requests(own)
        self.with_steps(own)
        git(own, 'add', '-A')
        git(own, 'commit', '-q', '-m', 'chore: the requests')
        git(own, 'push', '-q', 'origin', 'developer')
        profile = self.write_profile('own.json', steps=self.WORDS, data_root={
            'in': 'own', 'repository': '../acme-data', 'path': '.', 'branch': 'developer',
            'remote': 'origin'})  # fmt: skip
        self.started('sample', profile=profile)
        self.ok('open', 'feat/sample', '--request', 'sample', profile=profile)
        self.assertEqual(helpers.index(own, 'set', 'request:other', 'note=mine').returncode, 0)
        with open(os.path.join(own, 'requests', 'doing', 'sample.md'), 'a', encoding='utf-8') as handle:
            handle.write('Mine.\n')
        with open(os.path.join(own, 'requests', 'index.json'), encoding='utf-8') as handle:
            here = (git(own, 'rev-parse', 'HEAD'), git(own, 'status', '--porcelain'), handle.read())
        for command, state in (('start', 'doing'), ('done', 'done')):
            before = git(own_origin, 'rev-parse', 'developer')
            code, out, err = self.step(command, 'sample', profile=profile)
            self.assertEqual(code, 0, out + err)
            sha = git(own_origin, 'rev-parse', 'developer')
            self.assertEqual(git(own_origin, 'rev-parse', 'developer^'), before)
            self.assertEqual(git(own_origin, 'show', '--name-only', '--format=', 'developer'), 'requests/index.json')
            text = git(own_origin, 'show', 'developer:requests/index.json')
            items = {i['name']: i for i in json.loads(text)['items']}
            self.assertEqual(items['sample']['steps'][0]['status'], state)
            self.assertNotIn('note', items['other'])
            self.assertIn(stays_line(own, left='requests/doing/sample.md, requests/index.json'), err)
            with open(os.path.join(own, 'requests', 'index.json'), encoding='utf-8') as handle:
                self.assertEqual((git(own, 'rev-parse', 'HEAD'), git(own, 'status', '--porcelain'), handle.read()),
                                 here)  # fmt: skip
            code, out, err = self.step(command, 'sample', profile=profile)
            self.assertEqual(code, 0 if command == 'start' else 1, out + err)
            self.assertEqual(git(own_origin, 'rev-parse', 'developer'), sha)


class IndexStepsTest(EntryCase):
    """index set --step, set steps= and steps-reset: one transition commit each on a data root in a repository of its
    own, as any other index command elsewhere."""

    COMMANDS = (
        (('set', 'request:sample', '--step', 's2', 'status=doing', 'note=tax'),
         'chore(requests): step s2 of sample', '- status=doing\n- note=tax'),
        (('steps-reset', 'request:sample'), 'chore(requests): reset steps of sample', ''),
        (('set', 'request:sample', 'steps=[{"id": "s9", "status": "to-do"}]'),
         'chore(requests): steps of sample', ''),
    )  # fmt: skip

    def setUp(self):
        """The data repository acme-data on developer with its bare origin, sample in doing with the step s1 done and
        s2 to do, committed and pushed; a profile own.json naming it."""
        super().setUp()
        self.own, self.own_origin = self.repo('acme-data', permanents=('developer',))
        self.add_requests(self.own)
        self.index_in(self.own, 'move', 'request:sample', 'doing')
        self.index_in(self.own, 'set', 'request:sample',
                      'steps=[{"id": "s1", "status": "done"}, {"id": "s2", "status": "to-do"}]')  # fmt: skip
        git(self.own, 'add', '-A')
        git(self.own, 'commit', '-q', '-m', 'chore: the requests')
        git(self.own, 'push', '-q', 'origin', 'developer')
        self.data_root = {'in': 'own', 'repository': '../acme-data', 'path': '.', 'branch': 'developer',
                          'remote': 'origin'}  # fmt: skip
        self.own_profile = self.write_profile('own.json', data_root=self.data_root)

    def index_in(self, root, *args):
        """Runs the index program itself on a data root; asserts exit 0."""
        done = helpers.index(root, *args)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout

    def state(self):
        """What a command that commits nothing leaves as it was: HEAD, origin's developer, the status and the index of
        the data repository."""
        with open(os.path.join(self.own, 'requests', 'index.json'), encoding='utf-8') as handle:
            index = handle.read()
        return (git(self.own, 'rev-parse', 'HEAD'), git(self.own_origin, 'rev-parse', 'developer'),
                git(self.own, 'status', '--porcelain'), index)  # fmt: skip

    def test_each_is_one_commit_pushed(self):
        """Each command: one commit on the one before it with its title and body, only the index file in it, its shape
        ok, pushed, the index program's output printed; a file of another kind not committed stays, and so does the
        checkout, one attention line naming that file. Once it is gone, the checkout follows."""
        with open(os.path.join(self.own, 'notes.txt'), 'w', encoding='utf-8') as handle:
            handle.write('x\n')
        head = git(self.own, 'rev-parse', 'HEAD')
        for words, title, body in self.COMMANDS:
            before = git(self.own_origin, 'rev-parse', 'developer')
            code, out, err = self.wb('index', *words, profile=self.own_profile)
            self.assertEqual(code, 0, out + err)
            sha = git(self.own_origin, 'rev-parse', 'developer')
            self.assertEqual(git(self.own_origin, 'rev-parse', 'developer^'), before, title)
            self.assertEqual(git(self.own, 'rev-parse', 'HEAD'), head, title)
            self.assertIn(stays_line(self.own, left='notes.txt'), err)
            self.assertEqual(git(self.own_origin, 'log', '-1', '--format=%s', 'developer'), title)
            self.assertEqual(git(self.own_origin, 'log', '-1', '--format=%b', 'developer'), body)
            self.assertEqual(git(self.own_origin, 'show', '--name-only', '--format=', 'developer'),
                             'requests/index.json')  # fmt: skip
            self.assertIn(f'shape: ok {sha[:12]} (request:sample)', out)
            self.assertIn(f'{title}: {sha[:12]} pushed', out)
            self.assertEqual(git(self.own, 'status', '--porcelain'), '?? notes.txt')
            if words[0] == 'steps-reset':
                self.assertIn('reset: request:sample s1 done -> to-do', out)
        items = json.loads(git(self.own_origin, 'show', 'developer:requests/index.json'))['items']
        self.assertEqual(next(i for i in items if i['name'] == 'sample')['steps'], [{'id': 's9', 'status': 'to-do'}])
        os.remove(os.path.join(self.own, 'notes.txt'))
        self.ok('index', 'set', 'request:sample', '--step', 's9', 'status=doing', profile=self.own_profile)
        self.assertEqual(git(self.own, 'rev-parse', 'HEAD'), git(self.own_origin, 'rev-parse', 'developer'))
        self.assertEqual(git(self.own, 'status', '--porcelain'), '')

    def test_a_refused_shape_leaves_the_data_root_as_it_was(self):
        """An index program that also changes another item: the shape refuses each commit, HEAD and the disk as they
        were."""
        wrapper = os.path.join(self.base, 'index_wrapper.py')
        with open(wrapper, 'w', encoding='utf-8') as handle:
            handle.write(
                'import subprocess, sys\n'
                f'run = [sys.executable, "-I", "-B", {helpers.INDEX_PY!r}]\n'
                'words = sys.argv[1:]\n'
                'code = subprocess.run([*run, *words], check=False).returncode\n'
                'at = [i for i, word in enumerate(words) if word in ("set", "steps-reset")]\n'
                'if code == 0 and at:\n'
                '    subprocess.run([*run, *words[:at[0]], "set", "request:other", "note=touched"], check=True)\n'
                'sys.exit(code)\n'
            )
        profile = self.write_profile('wrapped.json', data_root=self.data_root,
                                     programs={'git_flow': helpers.GIT_FLOW, 'index_py': wrapper})  # fmt: skip
        before = self.state()
        for words, title, _ in self.COMMANDS:
            code, out, err = self.wb('index', *words, profile=profile)
            self.assertEqual(code, 1, out + err)
            self.assertIn(f'the commit is not only {title}: nothing was committed or pushed', err)
            self.assertIn('changed other items: request:other', err)
            self.assertEqual(self.state(), before, title)

    def test_dry_run_changes_nothing(self):
        """--dry-run: the commit each would make is said, nothing changed; the index program's own --dry-run is given
        to it as before, with no commit said."""
        before = self.state()
        for words, title, _ in self.COMMANDS:
            out = self.ok('index', *words, profile=self.own_profile, dry_run=True)
            self.assertIn('dry-run: would run ', out)
            self.assertIn(f'dry-run: would commit {title} on origin/developer', out)
            self.assertEqual(self.state(), before, title)

    def test_the_remote_moved_meanwhile(self):
        """origin's developer moved once during the push: fetched and made again once, on top of it."""
        other = os.path.join(self.base, 'other')
        git(self.base, 'clone', '-q', '-b', 'developer', self.own_origin, other)
        flag = os.path.join(self.base, 'moved.flag')
        move = self.script('move.sh', f'[ -e "{flag}" ] && exit 0\ntouch "{flag}"\n'
                                      f'git -C "{other}" pull -q --ff-only origin developer\n'
                                      f'git -C "{other}" commit -q --allow-empty -m "moved elsewhere"\n'
                                      f'git -C "{other}" push -q origin HEAD:refs/heads/developer')  # fmt: skip
        profile = self.write_profile('points.json', data_root=self.data_root, test_points={'before_push': f'"{move}"'})
        for words, title, _ in self.COMMANDS:
            if os.path.exists(flag):
                os.remove(flag)
            code, out, err = self.wb('index', *words, profile=profile)
            self.assertEqual(code, 0, out + err)
            self.assertIn('origin/developer moved during the push: developer fast-forwarded to it', err)
            self.assertEqual(git(self.own_origin, 'log', '-2', '--format=%s', 'developer').splitlines(),
                             [title, 'moved elsewhere'])  # fmt: skip
            self.assertEqual(out.count(f'{title}: '), 1)

    def items(self, commit=None):
        """{name: item} of the index of the data repository at a commit, or on disk."""
        if commit:
            text = git(self.own, 'show', f'{commit}:requests/index.json')
        else:
            with open(os.path.join(self.own, 'requests', 'index.json'), encoding='utf-8') as handle:
                text = handle.read()
        return {item['name']: item for item in json.loads(text)['items']}

    def test_another_change_waiting_stays_on_top(self):
        """The entry of other changed on disk and staged, not committed: each command makes one commit of the entry of
        sample alone, pushed from the temporary clone; the checkout stays where it was, HEAD, files and status, one
        attention line naming the index. The same command again: no commit."""
        self.index_in(self.own, 'set', 'request:other', 'note=mine')
        git(self.own, 'add', 'requests/index.json')
        here = (git(self.own, 'rev-parse', 'HEAD'), self.items(), git(self.own, 'status', '--porcelain'))
        for words, title, _ in self.COMMANDS:
            before = git(self.own_origin, 'rev-parse', 'developer')
            was = self.items('origin/developer')
            code, out, err = self.wb('index', *words, profile=self.own_profile)
            self.assertEqual(code, 0, out + err)
            self.assertIn(f'{title}: ', out)
            self.assertEqual(git(self.own_origin, 'rev-parse', 'developer^'), before, title)
            self.assertEqual(git(self.own_origin, 'show', '--name-only', '--format=', 'developer'),
                             'requests/index.json')  # fmt: skip
            now = self.items('origin/developer')
            self.assertNotEqual(now['sample'], was['sample'], title)
            self.assertEqual(now['other'], was['other'], title)
            self.assertNotIn('note', now['other'], title)
            self.assertIn(stays_line(self.own, left='requests/index.json'), err)
            self.assertEqual((git(self.own, 'rev-parse', 'HEAD'), self.items(), git(self.own, 'status', '--porcelain')),
                             here, title)  # fmt: skip
            again = git(self.own_origin, 'rev-parse', 'developer')
            self.assertIn(f'nothing changed: no commit {title}', self.ok('index', *words, profile=self.own_profile))
            self.assertEqual(git(self.own_origin, 'rev-parse', 'developer'), again, title)

    def test_a_change_of_the_same_entry(self):
        """The entry of sample itself changed on disk, its steps too: the record made from HEAD and pushed, without
        that change; the checkout stays where it was, its disk as it was, an attention line naming the index."""
        self.index_in(self.own, 'set', 'request:sample', 'note=mine')
        self.index_in(self.own, 'set', 'request:sample', 'steps=[{"id": "s1", "status": "to-do"}]')
        mine, head = self.items(), git(self.own, 'rev-parse', 'HEAD')
        code, out, err = self.wb('index', 'set', 'request:sample', '--step', 's2', 'status=done',
                                 profile=self.own_profile)  # fmt: skip
        self.assertEqual(code, 0, out + err)
        self.assertIn(f'chore(requests): step s2 of sample: {git(self.own_origin, "rev-parse", "developer")[:12]} '
                      'pushed', out)  # fmt: skip
        pushed = self.items('origin/developer')['sample']
        self.assertEqual([step['status'] for step in pushed['steps']], ['done', 'done'])
        self.assertNotIn('note', pushed)
        self.assertEqual((git(self.own, 'rev-parse', 'HEAD'), self.items()), (head, mine))
        self.assertIn(stays_line(self.own, left='requests/index.json'), err)

    def test_the_remote_away_then_back(self):
        """origin cannot be reached: refused, nothing committed, the disk as it was; reached again, the same command
        makes its one commit, pushed, the checkout staying where it was with the change waiting."""
        self.index_in(self.own, 'set', 'request:other', 'note=mine')
        before = self.state()
        os.rename(self.own_origin, f'{self.own_origin}.away')
        words, title, _ = self.COMMANDS[0]
        code, out, err = self.wb('index', *words, profile=self.own_profile)
        self.assertEqual(code, 1, out + err)
        self.assertIn('could not fetch origin/developer of', err)
        self.assertIn('nothing was changed', err)
        os.rename(f'{self.own_origin}.away', self.own_origin)
        self.assertEqual(self.state(), before)
        out = self.ok('index', *words, profile=self.own_profile)
        self.assertIn(f'{title}: ', out)
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer^'), before[0])
        self.assertEqual(git(self.own, 'rev-parse', 'HEAD'), before[0])
        self.assertEqual(git(self.own, 'status', '--porcelain'), 'M requests/index.json')

    def test_head_moved_meanwhile(self):
        """No remote, developer moved right before the commit: once, made again on top of it; every time, refused, no
        commit of the command, the disk as it was."""
        flag = os.path.join(self.base, 'moved.flag')
        commit = f'git -C "{self.own}" commit -q --allow-empty -m "moved here"'
        for name, line, code in (('once', f'[ -e "{flag}" ] && exit 0\ntouch "{flag}"\n{commit}', 0),
                                 ('always', commit, 1)):  # fmt: skip
            words, title, _ = self.COMMANDS[0 if code == 0 else 1]
            script = self.script(f'{name}.sh', line)
            profile = self.write_profile(f'{name}.json', data_root={**self.data_root, 'remote': None},
                                         test_points={'before_commit': f'"{script}"'})  # fmt: skip
            disk = self.items()
            found, out, err = self.wb('index', *words, profile=profile)
            self.assertEqual(found, code, out + err)
            self.assertIn('developer moved during this operation: checking and committing again, once', err)
            titles = git(self.own, 'log', '-2', '--format=%s').splitlines()
            self.assertEqual(titles, [title, 'moved here'] if code == 0 else ['moved here', 'moved here'])
            if code:
                self.assertIn(f'{title}: nothing was committed or pushed', err)
                self.assertEqual(self.items(), disk)
            self.assertEqual(git(self.own, 'status', '--porcelain'), '')

    def test_a_bare_name_is_a_request(self):
        """A bare <name>, for each command: the commit of request:<name>."""
        for words, title, _ in self.COMMANDS:
            self.ok('index', words[0], 'sample', *words[2:], profile=self.own_profile)
            self.assertEqual(git(self.own_origin, 'log', '-1', '--format=%s', 'developer'), title)

    def test_a_request_not_committed_yet(self):
        """A request on disk alone: a step of it changes there, nothing committed, one attention line."""
        with open(os.path.join(self.own, 'requests', 'to-do', 'late.md'), 'w', encoding='utf-8') as handle:
            handle.write('# late of billing-api\n')
        self.index_in(self.own, 'add', 'request', 'late', 'ready=true')
        self.index_in(self.own, 'set', 'request:late', 'steps=[{"id": "s1", "status": "to-do"}]')
        head = git(self.own, 'rev-parse', 'HEAD')
        code, out, err = self.wb('index', 'set', 'request:late', '--step', 's1', 'status=doing',
                                 profile=self.own_profile)  # fmt: skip
        self.assertEqual(code, 0, out + err)
        self.assertIn('attention: request:late is not committed yet', err)
        self.assertEqual(git(self.own, 'rev-parse', 'HEAD'), head)
        self.assertEqual(self.items()['late']['steps'], [{'id': 's1', 'status': 'doing'}])

    FILE = os.path.join('requests', 'doing', 'sample.md')
    NEW_STEPS = ('index', 'set', 'request:sample',
                 'steps=[{"id": "s1", "status": "done"}, {"id": "s3", "status": "to-do"}]')  # fmt: skip
    NEW_FILE = '# sample of billing-api\n\n### s1: total\n\n### s3: tax\n'

    def write_file(self, text):
        """Writes the file of sample, in doing, not committed."""
        with open(os.path.join(self.own, self.FILE), 'w', encoding='utf-8') as handle:
            handle.write(text)

    def with_headings(self):
        """A profile whose index program refuses, as the caller's own does, set steps= whose ids are not the headings
        "### <id>:" of the request's file; the file of sample with the headings s1 and s2 committed and pushed."""
        wrapper = os.path.join(self.base, 'index_headings.py')
        with open(wrapper, 'w', encoding='utf-8') as handle:
            handle.write(
                'import json, os, re, subprocess, sys\n'
                f'run = [sys.executable, "-I", "-B", {helpers.INDEX_PY!r}]\n'
                'words = sys.argv[1:]\n'
                'given = [word for word in words if word.startswith("steps=")]\n'
                'if given:\n'
                '    root, spec = words[words.index("--root") + 1], words[words.index("set") + 1]\n'
                '    show = subprocess.run([*run, "--root", root, "show", spec, "--json"], capture_output=True)\n'
                '    path = json.loads(show.stdout)["item"]["path"].split("/")[1:]\n'
                '    with open(os.path.join(root, *path), encoding="utf-8") as handle:\n'
                '        found = re.findall("^### ([^:]+):", handle.read(), re.M)\n'
                '    if found != [step["id"] for step in json.loads(given[0][6:])]:\n'
                '        sys.exit("refused: the steps are not the headings of the file")\n'
                'sys.exit(subprocess.run([*run, *words], check=False).returncode)\n'
            )
        self.write_file('# sample of billing-api\n\n### s1: total\n\n### s2: rate\n')
        git(self.own, 'commit', '-q', '-a', '-m', 'docs: the steps of sample')
        git(self.own, 'push', '-q', 'origin', 'developer')
        return self.write_profile('headings.json', data_root=self.data_root,
                                  programs={'git_flow': helpers.GIT_FLOW, 'index_py': wrapper})  # fmt: skip

    def file_on_disk(self):
        """The text of the file of sample on disk."""
        with open(os.path.join(self.own, self.FILE), encoding='utf-8') as handle:
            return handle.read()

    def test_the_steps_set_with_the_file(self):
        """The headings of the file of sample edited on disk, other changed too: one commit holds the file and the
        entry of sample alone, pushed; the checkout stays where it was, with both changes. The same again: no commit.
        The file unchanged: the index alone."""
        profile = self.with_headings()
        self.index_in(self.own, 'set', 'request:other', 'note=mine')
        self.write_file(self.NEW_FILE)
        before, disk = git(self.own, 'rev-parse', 'HEAD'), self.items()
        code, out, err = self.wb(*self.NEW_STEPS, profile=profile)
        self.assertEqual(code, 0, out + err)
        sha = git(self.own_origin, 'rev-parse', 'developer')
        self.assertIn(f'chore(requests): steps of sample: {sha[:12]} pushed', out)
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer^'), before)
        self.assertEqual(git(self.own_origin, 'show', '--name-only', '--format=', 'developer').splitlines(),
                         ['requests/doing/sample.md', 'requests/index.json'])  # fmt: skip
        self.assertEqual(git(self.own_origin, 'show', f'developer:{self.FILE}'), self.NEW_FILE.strip())
        now = self.items('origin/developer')
        self.assertEqual([step['id'] for step in now['sample']['steps']], ['s1', 's3'])
        self.assertNotIn('note', now['other'])
        self.assertEqual((git(self.own, 'rev-parse', 'HEAD'), self.items(), self.file_on_disk()),
                         (before, disk, self.NEW_FILE))  # fmt: skip
        self.assertIn(stays_line(self.own, left='requests/index.json'), err)
        self.assertIn('nothing changed: no commit', self.ok(*self.NEW_STEPS, profile=profile))
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer'), sha)
        steps_done = 'steps=[{"id": "s1", "status": "done"}, {"id": "s3", "status": "done"}]'
        self.ok('index', 'set', 'sample', steps_done, profile=profile)
        self.assertEqual(git(self.own_origin, 'show', '--name-only', '--format=', 'developer'), 'requests/index.json')

    def test_the_steps_set_refused_keep_the_edit(self):
        """A secret in the file, a scan that cannot run and steps that are not its headings: exit 1, nothing
        committed, the index as it was, the edit kept on disk."""
        secret = self.script('secret.sh', 'echo "sample.md: a key"; exit 1')
        self.with_headings()
        self.write_file(self.NEW_FILE)
        before = self.state()
        wrong = ('index', 'set', 'request:sample', 'steps=[{"id": "s1", "status": "done"}]')
        programs = {'git_flow': helpers.GIT_FLOW, 'index_py': os.path.join(self.base, 'index_headings.py')}
        for words, scanner, said in (
            (self.NEW_STEPS, [secret], 'sample.md holds a secret (the scan above); nothing changed'),
            (self.NEW_STEPS, None, 'sample.md did not run (no scanner command was given)'),
            (wrong, [self.scan], 'refused: the steps are not the headings of the file'),
        ):
            given = self.write_profile('given.json', data_root=self.data_root, programs=programs, scanner=scanner)
            code, out, err = self.wb(*words, profile=given)
            self.assertEqual(code, 1, out + err)
            self.assertIn(said, err)
            self.assertEqual(self.state(), before, said)
            self.assertEqual(self.file_on_disk(), self.NEW_FILE)

    def test_the_steps_set_the_remote_declines(self):
        """A push the remote declines: exit 1, what the remote said in the refusal, nothing pushed, the checkout and
        the file on disk as they were."""
        profile = self.with_headings()
        self.write_file(self.NEW_FILE)
        before = self.state()
        hook = os.path.join(self.own_origin, 'hooks', 'pre-receive')
        os.makedirs(os.path.dirname(hook), exist_ok=True)
        with open(hook, 'w', encoding='utf-8') as handle:
            handle.write('#!/bin/sh\necho "not today" >&2\nexit 1\n')
        os.chmod(hook, 0o755)
        code, out, err = self.wb(*self.NEW_STEPS, profile=profile)
        self.assertEqual(code, 1, out + err)
        self.assertIn('was refused (not today): rolled back; nothing was pushed', err)
        self.assertNotIn('the commit stays local', err)
        self.assertEqual(self.state(), before)
        self.assertEqual(self.file_on_disk(), self.NEW_FILE)

    def test_the_steps_set_with_the_remote_away(self):
        """The remote away: refused, nothing committed; the file and the index on disk as they were."""
        profile = self.with_headings()
        self.write_file(self.NEW_FILE)
        before = self.state()
        os.rename(self.own_origin, f'{self.own_origin}.away')
        code, out, err = self.wb(*self.NEW_STEPS, profile=profile)
        self.assertEqual(code, 1, out + err)
        self.assertIn('could not fetch origin/developer of', err)
        os.rename(f'{self.own_origin}.away', self.own_origin)
        self.assertEqual(self.state(), before)
        self.assertEqual(self.file_on_disk(), self.NEW_FILE)

    def test_the_steps_set_of_a_request_not_in_progress(self):
        """other in to-do: the index program runs on disk, nothing committed, no line of a commit."""
        head = git(self.own, 'rev-parse', 'HEAD')
        words = ('index', 'set', 'request:other', 'steps=[{"id": "s1", "status": "to-do"}]')
        self.assertNotIn('would commit', self.ok(*words, profile=self.own_profile, dry_run=True))
        self.assertNotIn('chore(requests)', self.ok(*words, profile=self.own_profile))
        self.assertEqual(git(self.own, 'rev-parse', 'HEAD'), head)
        self.assertEqual(self.items()['other']['steps'], [{'id': 's1', 'status': 'to-do'}])
        self.assertEqual(git(self.own, 'status', '--porcelain'), 'M requests/index.json')

    def test_no_change_and_a_refusal(self):
        """The value the step has: no commit, exit 0; a step that is not there: the index program's exit 2 and
        message. Nothing is committed."""
        before = self.state()
        out = self.ok('index', 'set', 'request:sample', '--step', 's2', 'status=to-do', profile=self.own_profile)
        self.assertIn('nothing changed: no commit chore(requests): step s2 of sample', out)
        self.assertEqual(self.state(), before)
        code, _, err = self.wb('index', 'set', 'request:sample', '--step', 's7', 'status=done',
                               profile=self.own_profile)  # fmt: skip
        self.assertEqual(code, 2, err)
        self.assertIn('request:sample has no step s7', err)
        self.assertEqual(self.state(), before)

    def test_no_commit_elsewhere(self):
        """A data root inside the work repository, one under no git and one with no commit yet: the index program
        runs, the change stays on disk, no commit; another field on a data root of its own: the same."""
        words = self.COMMANDS[2][0]
        head = git(self.root, 'rev-parse', 'HEAD')
        self.assertNotIn('chore(requests)', self.ok('index', *words))
        self.assertEqual(git(self.root, 'rev-parse', 'HEAD'), head)
        self.assertIn('data/requests/index.json', git(self.root, 'status', '--porcelain'))
        for name in ('acme-plain', 'acme-new'):
            folder = os.path.join(self.base, name)
            os.mkdir(folder)
            if name == 'acme-new':
                git(folder, 'init', '-q', '-b', 'main')
            self.add_requests(folder)
            profile = self.write_profile(f'{name}.json', data_root={**self.data_root, 'repository': f'../{name}'})
            self.assertNotIn('chore(requests)', self.ok('index', *words, profile=profile))
            self.assertIn('s9', self.index_in(folder, 'show', 'request:sample', '--json'))
        self.assertEqual(git(os.path.join(self.base, 'acme-new'), 'rev-parse', '-q', '--verify', 'HEAD', check=False),
                         '')  # fmt: skip
        head = git(self.own, 'rev-parse', 'HEAD')
        self.assertNotIn('chore(requests)', self.ok('index', 'set', 'request:sample', 'note=x',
                                                    profile=self.own_profile))  # fmt: skip
        self.assertEqual(git(self.own, 'rev-parse', 'HEAD'), head)
        self.assertIn('note', self.index_in(self.own, 'show', 'request:sample', '--json'))


class OwnBranchTest(EntryCase):
    """The branch of a data root in a repository of its own: the profile's, or the one checked out when it names
    none."""

    def setUp(self):
        """The data repository acme-data on trunk with its bare origin, the requests committed there and pushed."""
        super().setUp()
        self.own, self.own_origin = self.repo('acme-data', permanents=('developer',))
        git(self.own, 'switch', '-q', '-c', 'trunk')
        self.add_requests(self.own)
        git(self.own, 'add', '-A')
        git(self.own, 'commit', '-q', '-m', 'chore: the requests')
        git(self.own, 'push', '-q', 'origin', 'trunk')

    def profile_of(self, **more):
        """A profile naming the data repository, with the fields given in its data_root."""
        return self.write_profile('own.json', data_root={'in': 'own', 'repository': '../acme-data', 'path': '.',
                                                         **more})  # fmt: skip

    def heads(self):
        """HEAD of the data repository, its status, and origin's branches."""
        return (git(self.own, 'rev-parse', 'HEAD'), git(self.own, 'status', '--porcelain'),
                git(self.own_origin, 'for-each-ref', '--format=%(refname) %(objectname)'))  # fmt: skip

    def test_the_branch_checked_out(self):
        """No branch in the profile: a start commits on trunk, the branch checked out, and pushes it; with no remote,
        the commit stays there."""
        profile = self.profile_of(remote='origin')
        self.assertIn('would commit chore(requests): start sample on origin/trunk',
                      self.ok('start', 'sample', profile=profile, dry_run=True))  # fmt: skip
        developer = git(self.own_origin, 'rev-parse', 'developer')
        self.assertIn(' pushed', self.ok('start', 'sample', profile=profile))
        self.assertEqual(git(self.own_origin, 'log', '-1', '--format=%s', 'trunk'), 'chore(requests): start sample')
        self.assertEqual(git(self.own_origin, 'rev-parse', 'trunk'), git(self.own, 'rev-parse', 'trunk'))
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer'), developer)
        out = self.ok('drop', 'other', profile=self.profile_of())
        self.assertIn('committed, not pushed (no remote)', out)
        self.assertEqual(git(self.own, 'log', '-1', '--format=%s', 'trunk'), 'chore(requests): drop other')

    def test_a_repository_without_the_remote_named(self):
        """The profile names origin and the repository has no remote of that name: a dry run, a start, a step set and a
        drop as with no remote, each commit staying local, exit 0, one attention line."""
        self.index_steps_of_sample()
        origin = git(self.own_origin, 'rev-parse', 'trunk')
        git(self.own, 'remote', 'remove', 'origin')
        for more in ({}, {'branch': 'trunk'}):
            profile = self.profile_of(remote='origin', **more)
            commands = ((('drop', 'other'), 'chore(requests): drop other'),) if more else (
                (('start', 'sample'), 'chore(requests): start sample'),
                (('index', 'set', 'sample', '--step', 's1', 'status=doing'), 'chore(requests): step s1 of sample'),
            )  # fmt: skip
            for words, title in commands:
                if words[0] != 'index':
                    out = self.ok(*words, profile=profile, dry_run=True)
                    self.assertIn(f'would commit {title} on trunk', out)
                code, out, err = self.wb(*words, profile=profile)
                self.assertEqual(code, 0, out + err)
                sha = git(self.own, 'rev-parse', 'trunk')
                self.assertEqual(git(self.own, 'log', '-1', '--format=%s', 'trunk'), title)
                self.assertIn(f'{title}: {sha[:12]} committed, not pushed (no remote)', out)
                self.assertEqual([line for line in err.splitlines() if line.startswith('attention: ')],
                                 ['attention: acme-data has no remote origin: the commit stays local'])  # fmt: skip
        self.assertEqual(git(self.own_origin, 'rev-parse', 'trunk'), origin)

    def test_a_remote_that_cannot_be_reached_is_there(self):
        """The remote named is there and cannot be reached: a start is refused, nothing changed, never taken as a
        repository with no remote."""
        head = git(self.own, 'rev-parse', 'HEAD')
        os.rename(self.own_origin, f'{self.own_origin}.away')
        code, out, err = self.wb('start', 'sample', profile=self.profile_of(remote='origin'))
        self.assertEqual(code, 1, out + err)
        self.assertIn('could not fetch origin/trunk of', err)
        self.assertIn('nothing was changed', err)
        self.assertNotIn('no remote', out + err)
        self.assertEqual((git(self.own, 'rev-parse', 'HEAD'), git(self.own, 'status', '--porcelain')), (head, ''))

    def test_a_detached_head_is_refused(self):
        """No branch in the profile and a detached HEAD: a start and a step set refused, nothing changed."""
        git(self.own, 'switch', '-q', '--detach')
        before = self.heads()
        profile = self.profile_of(remote='origin')
        for words in (('start', 'sample'), ('index', 'set', 'request:sample', '--step', 's1', 'status=doing')):
            for dry_run in (False, True):
                code, _, err = self.wb(*words, profile=profile, dry_run=dry_run)
                self.assertEqual(code, 1, err)
                self.assertIn('is on a detached HEAD, and the profile names no data_root branch', err)
                self.assertEqual(self.heads(), before)

    def test_a_detached_head_stops_a_step_start_and_a_start_over_first(self):
        """The same with a work open: a step start merges nothing and a start over, of a request it would write its
        line in, deletes nothing."""
        with open(os.path.join(self.own, 'requests', 'to-do', 'sample.md'), 'a', encoding='utf-8') as handle:
            handle.write('\n## Stopped — s1 — 2026-01-02\n\nAt the tax.\n')
        self.index_steps_of_sample()
        profile = self.write_profile('own.json', steps=StepsTest.WORDS, data_root={
            'in': 'own', 'repository': '../acme-data', 'path': '.', 'remote': 'origin'})  # fmt: skip
        self.started('sample', profile=profile)
        self.ok('open', 'feat/sample', '--request', 'sample', profile=profile)
        path = self.path_of('sample')
        self.commit(self.root, 'tax.txt', 'tax\n')
        git(self.root, 'push', '-q', 'origin', 'developer')
        git(self.own, 'switch', '-q', '--detach')
        head, remote = git(path, 'rev-parse', 'HEAD'), self.on_remote('feat/sample')
        for words in (('step', 'start', 'sample'), ('start-over', 'sample')):
            code, _, err = self.wb(*words, profile=profile)
            self.assertEqual(code, 1, err)
            self.assertIn('is on a detached HEAD', err)
            self.assertEqual((git(path, 'rev-parse', 'HEAD'), self.on_remote('feat/sample')), (head, remote))

    def index_steps_of_sample(self):
        """Gives sample two steps to do, committed and pushed on trunk."""
        done = helpers.index(self.own, 'set', 'request:sample',
                             'steps=[{"id": "s1", "status": "to-do"}, {"id": "s2", "status": "to-do"}]')  # fmt: skip
        self.assertEqual(done.returncode, 0, done.stderr)
        git(self.own, 'commit', '-q', '-a', '-m', 'chore: the steps')
        git(self.own, 'push', '-q', 'origin', 'trunk')

    def test_a_branch_named_is_as_before(self):
        """The profile names developer and trunk is checked out: refused; a data root in the work repository still
        names its branch (exit 2)."""
        before = self.heads()
        code, _, err = self.wb('start', 'sample', profile=self.profile_of(branch='developer', remote='origin'))
        self.assertEqual(code, 1, err)
        self.assertIn('the repository is on trunk, not developer', err)
        self.assertEqual(self.heads(), before)
        bad = self.write_profile('bad.json', data_root={'in': 'work', 'path': 'data'})
        code, _, err = self.wb('status', profile=bad)
        self.assertEqual(code, 2, err)
        self.assertIn('the profile data_root needs path (a string) and branch', err)


class WorkNameTest(EntryCase):
    """The profile's work_name: the pattern every command taking a <work> checks, and the default of open."""

    PATTERN = r'^\d{4}-\d{2}-\d{2}-[a-z0-9-]+$'

    def dated(self, name='dated.json', default='date-slug'):
        """A profile whose work names are <yyyy-mm-dd>-<slug>, with the default given."""
        return self.write_profile(name, work_name={'pattern': self.PATTERN, 'default': default})

    def test_open_names_the_work_by_the_date(self):
        """open feat/x with date-slug: the work is <today>-x (the local date)."""
        profile = self.dated()
        out = self.ok('open', 'feat/x', profile=profile)
        work = f'{time.strftime("%Y-%m-%d")}-x'
        self.assertIn(f'opened: feat/x at {self.path_of(work)}', out)
        self.assertIn(f'{work}: feat/x at', self.ok('status', work, profile=profile))

    def test_a_name_of_another_shape_is_refused(self):
        """A work name outside the pattern: exit 2 naming the pattern and the name, for open, status, run (with a path
        name too), push, close and step, nothing created; a default the pattern refuses too."""
        profile = self.dated()
        expected = f'error: <work> must match {self.PATTERN}: invoice-total'
        for argv in (('open', BRANCH, '--work', 'invoice-total'), ('status', 'invoice-total'),
                     ('run', 'invoice-total', '--', 'ls'), ('run', 'invoice-total/billing-api', '--', 'ls'),
                     ('push', 'invoice-total'), ('close', 'invoice-total'),
                     ('step', 'start', 'invoice-total')):  # fmt: skip
            code, _, err = self.wb(*argv, profile=profile)
            self.assertEqual((code, err.strip()), (2, expected), argv)
        code, _, err = self.wb('open', BRANCH, profile=self.dated('slug.json', default='slug'))
        self.assertEqual((code, err.strip()), (2, expected))
        self.assertFalse(os.path.exists(self.works))

    def test_an_earlier_work_keeps_working_when_it_matches(self):
        """A work opened with no work_name, named as the pattern asks, keeps working under it: status, push,
        close."""
        work = '2026-01-02-invoice-total'
        self.ok('open', BRANCH, '--work', work)
        profile = self.dated()
        self.assertIn(f'{work}: {BRANCH} at', self.ok('status', work, profile=profile))
        self.ok('push', work, profile=profile)
        self.assertIn(f'closed: {work}', self.ok('close', work, profile=profile))

    def test_status_lists_an_earlier_work_of_another_shape(self):
        """status with no work lists a work an earlier version named outside the pattern, exit 0; named, it is
        refused."""
        self.ok('open', BRANCH)
        profile = self.dated()
        self.assertIn(f'invoice-total: {BRANCH} at', self.ok('status', profile=profile))
        self.assertEqual(self.wb('status', 'invoice-total', profile=profile)[0], 2)

    def test_start_over_gives_the_work_under_a_dated_default(self):
        """start-over of a work named by the slug under date-slug: the next open names the work."""
        profile = self.write_profile('loose.json', work_name={'pattern': '^[a-z0-9-]+$', 'default': 'date-slug'})
        self.ok('open', BRANCH, '--work', 'invoice-total', profile=profile)
        out = self.ok('start-over', 'invoice-total', profile=profile)
        self.assertIn(f'next: open {BRANCH} --work invoice-total\n', out)

    def test_open_request_checks_the_name_first(self):
        """open --request with no request name: exit 2 as start, before anything is read or created."""
        code, _, err = self.wb('open', BRANCH, '--request', 'bad name')
        self.assertEqual((code, err.strip()), (2, "error: not a request name: 'bad name'"))
        self.assertFalse(os.path.exists(self.works))

    def test_absent_and_wrong_work_name(self):
        """With no work_name, any work name of today and the slug by default; a work_name of another shape, an
        unknown default or a pattern that is no regex: exit 2."""
        self.ok('open', BRANCH, '--work', 'Any.name_1')
        self.assertTrue(os.path.isdir(self.path_of('Any.name_1')))
        for value in ('x', {'pattern': self.PATTERN, 'default': 'date'}, {'pattern': '', 'default': 'slug'},
                      {'pattern': self.PATTERN, 'extra': 1}):  # fmt: skip
            code, _, err = self.wb('status', profile=self.write_profile('bad.json', work_name=value))
            self.assertEqual(code, 2, value)
            self.assertIn('the profile work_name is', err)
        code, _, err = self.wb('status', profile=self.write_profile('bad.json', work_name={'pattern': '('}))
        self.assertEqual(code, 2)
        self.assertIn('the profile work_name pattern is no regex: (', err)


class ProgramArgvTest(EntryCase):
    """The programs of the profile given as lists, the argv each is started with, and {root} and {profile} in every
    argv of the profile. The launchers are in a folder of the root, and the profile in a file, with a blank in their
    names."""

    KIT = 'tool kit'

    def setUp(self):
        """The launchers flow, index and record committed in the root's folder KIT, the index merged by its driver."""
        super().setUp()
        self.log = os.path.join(self.base, 'calls.log')
        kit = os.path.join(self.root, self.KIT)
        for name, program in (('flow', helpers.GIT_FLOW), ('index', helpers.INDEX_PY), ('record', helpers.RUN_RECORD)):
            helpers.launcher(kit, name, program, self.log)
        with open(os.path.join(self.root, '.gitattributes'), 'w', encoding='utf-8') as handle:
            handle.write(f'data/requests/index.json merge={helpers.INDEX_DRIVER_NAME}\n')
        self.publish('chore: the programs')
        self.listed = self.programs('flow profile.json', lambda name: [
            'python3', '-I', '-B', f'{{root}}/{self.KIT}/{name}.py', '--profile', '{profile}'])  # fmt: skip

    def publish(self, message):
        """Commits everything in the root and pushes developer."""
        git(self.root, 'add', '-A')
        git(self.root, 'commit', '-q', '-m', message)
        git(self.root, 'push', '-q', 'origin', 'developer')

    def programs(self, file, given, **changes):
        """A profile whose git_flow, index_py and run_record are given(<launcher's name>); returns its path."""
        programs = {'git_flow': given('flow'), 'index_py': given('index'), 'run_record': given('record'),
                    'guard_bash': helpers.GUARD_BASH, 'index_driver_lib': helpers.INDEX_DRIVER_LIB}  # fmt: skip
        return self.write_profile(file, programs=programs, steps=StepsTest.WORDS, **changes)

    def give_steps(self, name, *ids):
        """Gives request:<name> steps in to-do in the root's index and publishes them."""
        value = json.dumps([{'id': i, 'status': 'to-do'} for i in ids])
        done = helpers.index(self.data, 'set', f'request:{name}', f'steps={value}')
        self.assertEqual(done.returncode, 0, done.stderr)
        self.publish(f'chore: the steps of {name}')

    def given(self, name):
        """The arguments, after --profile <the profile>, of the calls of a launcher since the last look, each checked
        to start with that pair; the log is emptied."""
        found = helpers.calls(self.log)
        for call in found:
            self.assertEqual(call[1:3], ['--profile', self.listed], call)
        return [call[3:] for call in found if call[0] == name]

    def test_lists_in_open_a_commit_index_step_start_and_run(self):
        """Each command, and the hooks of a commit, start the programs with --profile <the profile's absolute path>
        before the component's arguments."""
        self.give_steps('sample', 's1', 's2')
        self.started('sample', profile=self.listed)
        self.given('index')
        self.ok('open', 'feat/sample', '--request', 'sample', profile=self.listed)
        path = self.path_of('sample')
        self.assertIn(['check-create', '--by', 'open', '--kind', 'project', 'feat/sample'], self.given('flow'))
        sha = self.commit(path, 'invoice.txt', 'total\n')
        self.assertEqual(self.on_remote('feat/sample'), sha)
        self.assertLessEqual({'check-commit', 'check-push'}, {call[0] for call in self.given('flow')})
        self.ok('index', 'show', 'request:sample', '--json', profile=self.listed)
        self.assertEqual(self.given('index'), [['--root', self.data, '--config', helpers.INDEX_CONFIG, 'show',
                                                'request:sample', '--json']])  # fmt: skip
        self.ok('step', 'start', 'sample', profile=self.listed)
        self.assertTrue(any('--step' in call and 's1' in call for call in self.given('index')))
        self.ok('run', 'sample', '--', 'ls', profile=self.listed)
        recorded = self.given('record')
        self.assertEqual([call[0] for call in recorded], ['init', 'run'])
        self.assertEqual(recorded[1][-2:], ['--', 'ls'])

    def test_git_runs_the_merge_driver_of_a_list(self):
        """open writes the driver of the index as the argv, each word quoted; a merge of two changed indexes runs it
        with git's four files."""
        self.give_steps('sample', 's1', 's2')
        self.started('sample', profile=self.listed)
        self.ok('open', 'feat/sample', '--request', 'sample', profile=self.listed)
        path = self.path_of('sample')
        line = git(path, 'config', '--local', f'merge.{helpers.INDEX_DRIVER_NAME}.driver')
        self.assertEqual(line, f"python3 -I -B '{self.root}/{self.KIT}/index.py' --profile '{self.listed}' "
                               'merge-driver %O %A %B %P')  # fmt: skip
        self.ok('step', 'start', 'sample', profile=self.listed)
        self.give_steps('other', 'o1')
        git(path, 'fetch', '-q', 'origin')
        self.given('index')
        self.wb('run', 'sample', '--', 'git', 'merge', '--no-edit', '-m', 'merge developer', 'origin/developer',
                profile=self.listed)  # fmt: skip
        merges = [call for call in self.given('index') if call[0] == 'merge-driver']
        self.assertEqual([(len(call), call[-1]) for call in merges], [(5, 'data/requests/index.json')])

    def test_the_same_programs_as_paths(self):
        """The same launchers given as paths: started with the component's arguments alone, the merge driver written
        by the library as before."""
        paths = self.programs('paths.json', lambda name: f'{self.KIT}/{name}.py')
        self.ok('open', BRANCH, profile=paths)
        path = self.path_of()
        line = git(path, 'config', '--local', f'merge.{helpers.INDEX_DRIVER_NAME}.driver')
        self.assertEqual(line, f"python3 -I -B '{self.root}/{self.KIT}/index.py' merge-driver %O %A %B")
        self.commit(path, 'invoice.txt', 'total\n')
        self.ok('run', 'invoice-total', '--', 'ls', profile=paths)
        self.ok('index', 'show', 'request:sample', '--json', profile=paths)
        found = helpers.calls(self.log)
        self.assertEqual({call[0] for call in found}, {'flow', 'record', 'index'})
        self.assertFalse(any('--profile' in call for call in found), found)

    def test_merged_runs_the_index_file_of_the_path(self):
        """An index program whose file lies in the root: merged runs the path's own copy of that file, with the other
        words of the list as they are."""
        self.started('sample', profile=self.listed)
        self.ok('open', 'feat/sample', '--request', 'sample', profile=self.listed)
        with open(os.path.join(self.root, self.KIT, 'index.py'), 'w', encoding='utf-8') as handle:
            handle.write('import sys\nsys.exit(9)\n')
        self.given('index')
        self.ok('merged', 'sample', profile=self.listed)
        self.assertTrue(any('move' in call for call in self.given('index')))
        done = helpers.index(os.path.join(self.path_of('sample'), 'data'), 'show', 'request:sample', '--json')
        self.assertEqual(json.loads(done.stdout)['item']['status'], 'dev')

    def test_the_names_in_every_argv(self):
        """{profile} and {root} replaced in the scanner, a point, the program of the locks and index_args, anywhere in
        a word; an unknown {name} stays."""
        said = os.path.join(self.base, 'said')
        tell = self.script('tell all.sh', f'echo "$5: $1 $2 $3" >> "{said}"; exit "$4"')
        words = ['{profile}', '--in={root}/x', '{name}']
        profile = self.write_profile(
            'names profile.json', scanner=['bash', tell, *words, '0', 'scan'],
            points={'after_open': ['../tell all.sh', *words, '0', 'point']},
            locks={'env': 'BILLING_API_TEST_SESSION', 'program': ['{root}/../tell all.sh', *words, '1', 'lock']},
            index_args=['--group', '{root}'],
        )  # fmt: skip
        line = f'{profile} --in={self.root}/x {{name}}'
        self.ok('open', BRANCH, profile=profile)
        self.commit(self.path_of(), 'invoice.txt', 'total\n')
        self.ok('leave', 'invoice-total', 'HEAD', '--not', 'origin/developer', profile=profile)
        with open(said, encoding='utf-8') as handle:
            self.assertEqual(set(handle.read().splitlines()), {f'{who}: {line}' for who in ('lock', 'point', 'scan')})
        self.assertIn(f'--group {self.root} next', self.ok('index', 'next', profile=profile, dry_run=True))

    def test_a_wrong_list_is_a_usage_error(self):
        """An empty list, a word that is no text and a program that does not exist: exit 2 naming the field, nothing
        created; the driver library takes no list."""
        programs = {'git_flow': helpers.GIT_FLOW, 'guard_bash': helpers.GUARD_BASH, 'run_record': helpers.RUN_RECORD,
                    'index_py': helpers.INDEX_PY}  # fmt: skip
        wrong = ([], ['python3', 7], [''], ['python3', '-I', '{root}/none.py', '--profile', '{profile}'], ['bin/none'])
        for name in ('git_flow', 'guard_bash', 'run_record', 'index_py', 'session_names'):
            for value in wrong:
                profile = self.write_profile('bad.json', programs={**programs, name: value})
                code, out, err = self.wb('open', BRANCH, profile=profile)
                self.assertEqual((code, out), (2, ''), (name, value))
                self.assertTrue(err.startswith(f'error: the profile programs {name} '), err)
        lib = [helpers.INDEX_DRIVER_LIB]
        code, _, err = self.wb('open', BRANCH, profile=self.write_profile(
            'bad.json', programs={**programs, 'index_driver_lib': lib}))  # fmt: skip
        self.assertEqual(code, 2)
        self.assertIn('error: the profile programs index_driver_lib is a path', err)
        self.assertFalse(os.path.exists(self.works))
        self.assertEqual(self.on_remote(), '')
