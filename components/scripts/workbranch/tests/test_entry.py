"""Tests of the command line, workbranch/workbranch.py, run by its path as a caller runs it, on throwaway repositories
with a bare origin and a profile written for each test. Invented data only (billing-api)."""

import json
import os
import subprocess
import sys

import helpers
from helpers import git

ENTRY = os.path.join(helpers.LIB, 'workbranch', 'workbranch.py')
BRANCH = 'feat/invoice-total'
STATUSES = {'requests': 'requests', 'to_do': 'to-do', 'doing': 'doing', 'delivered': 'dev', 'released': ['qa', 'main'],
            'dropped': 'dropped'}  # fmt: skip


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
        for name, fields in (('sample', []), ('other', ['after=sample'])):
            path = os.path.join(data, 'requests', 'to-do', f'{name}.md')
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='utf-8') as handle:
                handle.write(f'# {name} of billing-api\n')
            done = subprocess.run([sys.executable, '-I', '-B', helpers.INDEX_PY, '--root', data, 'add', 'request', name,
                                   'ready=true', *fields], capture_output=True, text=True, check=False)  # fmt: skip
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
            'programs': {'git_flow': helpers.GIT_FLOW, 'guard_bash': helpers.GUARD_BASH,
                         'run_record': helpers.RUN_RECORD, 'index_py': helpers.INDEX_PY,
                         'index_driver_lib': helpers.INDEX_DRIVER_LIB},  # fmt: skip
            'scanner': [self.scan],
            'data_root': {'in': 'work', 'path': 'data', 'branch': 'developer'},
            'requests': STATUSES,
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

    def wb(self, *args, profile=None, session=None, dry_run=False):
        """Runs the entry with the profile; returns (exit code, stdout, stderr)."""
        argv = [sys.executable, '-I', '-B', ENTRY, '--profile', profile or self.profile]
        argv += ['--session', session] if session else []
        argv += ['--dry-run'] if dry_run else []
        done = subprocess.run([*argv, *args], capture_output=True, text=True, stdin=subprocess.DEVNULL, check=False)
        return done.returncode, done.stdout, done.stderr

    def ok(self, *args, **kwargs):
        """Runs the entry and asserts exit 0; returns its stdout."""
        code, out, err = self.wb(*args, **kwargs)
        self.assertEqual(code, 0, f'{args}: {out}{err}')
        return out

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

    def test_dry_run_changes_nothing(self):
        """--dry-run of open, start and close prints what it would do and creates, commits and pushes nothing."""
        before = git(self.origin, 'rev-parse', 'developer')
        out = self.ok('open', BRANCH, dry_run=True)
        self.assertIn(f'dry-run: would open {BRANCH} at {self.path_of()}', out)
        self.assertFalse(os.path.exists(self.works))
        self.assertIn('dry-run: would commit chore(requests): start sample', self.ok('start', 'sample', dry_run=True))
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
        self.assertIn('NOT pushed: the commit stays only in this path', err)
        self.assertEqual(git(path, 'rev-parse', 'HEAD'), sha)
        self.assertEqual(self.on_remote(), pushed)

    def test_start_over_stops_with_the_command(self):
        """The branch on the remote: start-over exits 1 with the forced push for a person, nothing deleted; once it
        ran, start-over removes the work."""
        self.ok('open', BRANCH)
        path = self.path_of()
        sha = self.commit(path, 'invoice.txt', 'total\n')
        code, _, err = self.wb('start-over', 'invoice-total')
        self.assertEqual(code, 1)
        command = f'git -C {path} push --force-with-lease=refs/heads/{BRANCH}:{sha} origin :refs/heads/{BRANCH}'
        self.assertIn(command, err)
        self.assertTrue(os.path.isdir(path))
        self.assertEqual(self.on_remote(), sha)
        git(path, 'push', '-q', f'--force-with-lease=refs/heads/{BRANCH}:{sha}', 'origin', f':refs/heads/{BRANCH}')
        out = self.ok('start-over', 'invoice-total')
        self.assertIn(f'not on the remote: {BRANCH}', out)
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


class RunTest(EntryCase):
    """run: the judge of place decides, the execution record keeps what ran."""

    def test_run_deny_and_ask(self):
        """A line that stays runs, its exit code passed through, recorded; a path outside is denied; a remote is
        refused with the recorded command; another session's work is denied."""
        self.ok('open', BRANCH, session='s-1')
        code, out, _ = self.wb('run', 'invoice-total', '--level', '1', '--', 'python3', '-c',
                               'print("billing-api ok"); raise SystemExit(3)', session='s-1')  # fmt: skip
        self.assertEqual((code, out), (3, 'billing-api ok\n'))
        with open(os.path.join(self.root, 'run-record', 'billing-api.json'), encoding='utf-8') as handle:
            steps = json.load(handle)['steps']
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


class RequestsTest(EntryCase):
    """start, open --request, merged, discard, drop and index, on a data root inside the work repository."""

    def test_start_open_and_merged(self):
        """start moves the request to doing on the remote; open --request links the work; merged records the move
        to dev in the work branch, pushed by its hook."""
        self.assertIn('chore(requests): start sample', self.ok('start', 'sample', session='s-1'))
        self.assertEqual(self.status_on_origin('sample'), 'doing')
        message = git(self.origin, 'log', '-1', '--format=%B', 'developer')
        self.assertTrue(message.endswith('[#automatic-agent-commit]'), message)
        self.ok('open', 'feat/sample', '--request', 'sample')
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

    def test_start_held_by_its_order(self):
        """other waits for sample: refused naming the decision; --start-anyway starts it, the reason in the body."""
        code, _, err = self.wb('start', 'other')
        self.assertEqual(code, 1)
        self.assertIn("request:other starts only with the person's decision: after sample (to-do)", err)
        self.assertEqual(self.status_on_origin('other'), 'to-do')
        self.ok('start', 'other', '--start-anyway')
        self.assertEqual(self.status_on_origin('other'), 'doing')
        self.assertIn("started by the person's decision", git(self.origin, 'log', '-1', '--format=%B', 'developer'))

    def test_discard_puts_the_request_back(self):
        """discard removes the work whatever it holds and puts its request back to to-do; the branch stays."""
        self.ok('start', 'sample')
        self.ok('open', 'feat/sample', '--request', 'sample')
        self.commit(self.path_of('sample'), 'invoice.txt', 'total\n')
        out = self.ok('discard', 'sample')
        self.assertIn('chore(requests): put back sample', out)
        self.assertEqual(self.status_on_origin('sample'), 'to-do')
        self.assertFalse(os.path.exists(os.path.join(self.works, 'sample')))
        self.assertNotEqual(self.on_remote('feat/sample'), '')

    def test_drop_and_index(self):
        """drop moves a request in to-do to dropped with its reason; one in doing is refused; index passes through."""
        self.ok('start', 'sample')
        code, _, err = self.wb('drop', 'sample', '--reason', 'replaced')
        self.assertEqual(code, 1)
        self.assertIn('only a request in to-do drops', err)
        self.ok('drop', 'other', '--reason', 'replaced by  sample', '--substitute', 'sample')
        self.assertEqual(self.status_on_origin('other'), 'dropped')
        body = git(self.origin, 'log', '-1', '--format=%B', 'developer')
        self.assertIn('- reason: replaced by sample\n- substitute: sample', body)
        out = self.ok('index', 'show', 'request:other', '--json')
        self.assertEqual(json.loads(out)['item']['status'], 'dropped')
        code, _, _ = self.wb('index', 'show', 'request:none', '--json')
        self.assertEqual(code, 2)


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
