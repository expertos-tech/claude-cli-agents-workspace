"""Tests of the command line, workbranch/workbranch.py, run by its path as a caller runs it, on throwaway repositories
with a bare origin and a profile written for each test (entry_support.py). The release: release (the requests a
publication reached moved to a released status) and open --release (a release path, HEAD detached at a commit the
remote holds). Invented data only (billing-api)."""

import json
import os
import subprocess
import sys

import helpers
from entry_support import BRANCH, ENTRY, EntryCase, assert_left_alone, stays_line
from helpers import git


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
