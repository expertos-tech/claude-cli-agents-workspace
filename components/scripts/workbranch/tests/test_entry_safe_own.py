"""Tests of the command line on what may lose, publish or hide the work of somebody, run by its path on throwaway
repositories with a bare origin (entry_support.py). With a data root of its own: a discard whose request cannot go
back, the changes of another session, an open --request refused before any path opens, the first index of a branch,
what a drop prints and the README it writes, and the commit of a request written by hand and its move in one push.
Invented data only (billing-api)."""

import json
import os

import helpers
from entry_support import BRANCH, OwnCase, OwnRoot, SafeCase, stays_line
from helpers import git


class DiscardRequestTest(OwnCase):
    """discard judges whether the request can go back before it deletes anything, with a data root of its own (one
    kept in the work repository puts it back in the work's branch: test_moves.BranchMovesTest)."""

    def layouts(self):
        """(the data root, its shown name, the profile) of a data root of its own, with a work linking sample."""
        for data, shown, profile, branch in ((self.own, 'acme-data', self.own_profile, 'feat/own'),):
            self.started('sample', profile=profile)
            self.ok('open', branch, '--request', 'sample', profile=profile)
            yield data, shown, profile, branch

    def assert_kept(self, branch, profile, *said):
        """discard and its dry run are refused with each text of said, the path, its branch and its request there."""
        work = branch.partition('/')[2]
        for dry_run in (True, False):
            code, out, err = self.wb('discard', work, profile=profile, dry_run=dry_run)
            self.assertEqual(code, 1, out + err)
            for text in (*said, f'{work} was not deleted'):
                self.assertIn(text, err)
            self.assertTrue(os.path.isdir(self.path_of(work)))
            self.assertTrue(os.path.isfile(os.path.join(self.works, work, '.request')))
            self.assertNotEqual(self.on_remote(branch), '')

    def test_the_file_in_doing_and_the_index_in_to_do(self):
        """The index says to-do while the file is still in doing: refused naming the file and the status."""
        for data, shown, profile, branch in self.layouts():
            with self.subTest(data=shown):
                self.edit_index(data, 'sample', status='to-do')
                self.assert_kept(branch, profile, 'request:sample is in to-do in the index',
                                 f'{shown}/requests/doing/sample.md')  # fmt: skip

    def test_a_file_of_the_name_in_to_do(self):
        """The file is in doing, as the index says, and to-do holds another one: refused naming both."""
        for data, shown, profile, branch in self.layouts():
            with self.subTest(data=shown):
                self.write(os.path.join(data, 'requests', 'to-do', 'sample.md'), '# another\n')
                self.assert_kept(branch, profile, f'{shown}/requests/to-do/sample.md exists already',
                                 f'{shown}/requests/doing/sample.md')  # fmt: skip

    def test_the_file_gone_from_doing(self):
        """The file is no longer in doing: one attention line, exit 0, the work removed."""
        for data, shown, profile, branch in self.layouts():
            with self.subTest(data=shown):
                work = branch.partition('/')[2]
                os.remove(os.path.join(data, 'requests', 'doing', 'sample.md'))
                code, out, err = self.wb('discard', work, profile=profile)
                self.assertEqual(code, 0, out + err)
                self.assertIn(f'attention: request:sample is in doing in the index, and {shown}/requests/doing/'
                              'sample.md is not there: left as it is', err)  # fmt: skip
                self.assertFalse(os.path.exists(os.path.join(self.works, work)))

    def test_the_index_of_the_remote_says_otherwise(self):
        """The remote's index has the request back in to-do, read only at the put back: refused, the work there."""
        self.started('sample', profile=self.own_profile)
        self.ok('open', 'feat/own', '--request', 'sample', profile=self.own_profile)
        # Of the same folder name: the paths of an index begin with it.
        other = os.path.join(self.base, 'elsewhere', 'acme-data')
        git(self.base, 'clone', '-q', '-b', 'developer', self.own_origin, other)
        self.assertEqual(helpers.index(other, 'move', 'request:sample', 'to-do').returncode, 0)
        git(other, 'add', '-A')
        git(other, 'commit', '-q', '-m', 'chore(requests): put back sample')
        git(other, 'push', '-q', 'origin', 'developer')
        code, out, err = self.wb('discard', 'own', profile=self.own_profile)
        self.assertEqual(code, 1, out + err)
        self.assertIn('own was not deleted', err)
        self.assertIn('acme-data/requests/doing/sample.md', err)
        self.assertTrue(os.path.isdir(self.path_of('own')))


class OtherSessionTest(OwnCase):
    """The transitions leave the changes of another session alone, never stopped by them (the edit of the request's
    own file goes with them: HandRequestTest)."""

    def notes_of(self, text):
        """{name: its note} of the items of the text of an index."""
        return {item['name']: item.get('note') for item in json.loads(text)['items']}

    def test_an_index_with_changes_never_stops_a_transition(self):
        """index.json with another session's change not committed, to the entry of the request moved or of another
        one: open --request, merged, drop, archive, repair and a step each made on origin's developer as it is and
        pushed, the change in none of them; the checkout stays, HEAD and files, one attention line naming the
        index."""
        profile = self.with_work()
        self.by_hand('tax')
        self.save('chore: tax')
        git(self.own, 'push', '-q', 'origin', 'developer')
        self.edit_index(self.own, 'sample', note='mine')
        head = git(self.own, 'rev-parse', 'HEAD')
        with open(os.path.join(self.own, 'requests', 'index.json'), encoding='utf-8') as handle:
            disk = handle.read()
        for words, title in ((('merged', 'sample'), 'chore(requests): merged sample into developer'),
                             (('open', 'feat/tax', '--request', 'tax'), 'chore(requests): start tax'),
                             (('drop', 'other'), 'chore(requests): drop other'),
                             (('archive',), 'chore(archive): archive 2 requests and 0 plans'),
                             (('repair', 'late', '--reason', 's2 left'), 'chore(requests): repair late'),
                             (('index', 'set', 'late', '--step', 's2', 'status=doing'),
                              'chore(requests): step s2 of late')):  # fmt: skip
            with self.subTest(words=words):
                before = git(self.own_origin, 'rev-parse', 'developer')
                code, out, err = self.wb(*words, profile=profile)
                self.assertEqual(code, 0, out + err)
                self.assertEqual(self.subjects(before), [title])
                self.assertIsNone(
                    self.notes_of(git(self.own_origin, 'show', 'developer:requests/index.json'))['sample']
                )
                self.assertIn(stays_line(self.own, left='requests/index.json'), err)
                with open(os.path.join(self.own, 'requests', 'index.json'), encoding='utf-8') as handle:
                    self.assertEqual((git(self.own, 'rev-parse', 'HEAD'), handle.read()), (head, disk))

    def test_with_no_remote_the_change_stays_on_top(self):
        """No remote: start, merged, drop and a step each committed from what HEAD holds, without the change of
        another session to the index, which stays on disk on top of the moves, one line saying so."""
        profile = self.profile_of('local.json', data_root={**self.data_root, 'remote': None},
                                  steps={'statuses': ['to-do', 'doing', 'done'], 'unit': 'stage', 'merge': '/merge',
                                         'stepless': []})  # fmt: skip
        self.index_in('set', 'request:sample', 'steps=[{"id": "s1", "status": "to-do"}]')
        self.save('chore: the steps')
        self.edit_index(self.own, 'other', note='mine')
        kept = "requests/index.json kept its change not committed (another session's?), on top of the moves"
        for words, title in ((('start', 'sample'), 'chore(requests): start sample'),
                             (('index', 'set', 'sample', '--step', 's1', 'status=done'),
                              'chore(requests): step s1 of sample'),
                             (('drop', 'other'), 'chore(requests): drop other')):  # fmt: skip
            with self.subTest(words=words):
                before = git(self.own, 'rev-parse', 'HEAD')
                out = self.ok(*words, profile=profile)
                self.assertIn(kept, out)
                self.assertEqual(git(self.own, 'log', '--format=%s', f'{before}..HEAD').splitlines(), [title])
                self.assertIsNone(self.notes_of(git(self.own, 'show', 'HEAD:requests/index.json'))['other'])
                with open(os.path.join(self.own, 'requests', 'index.json'), encoding='utf-8') as handle:
                    self.assertEqual(self.notes_of(handle.read())['other'], 'mine')
                self.assertEqual(git(self.own, 'status', '--porcelain'), 'M requests/index.json')
        self.ok('open', 'feat/sample', '--request', 'sample', profile=profile)
        out = self.ok('merged', 'sample', profile=profile)
        self.assertIn(kept, out)
        self.assertEqual(git(self.own, 'log', '-1', '--format=%s'), 'chore(requests): merged sample into developer')

    def test_with_no_remote_an_edited_file_moves_with_its_edit(self):
        """No remote: the file of the request a drop moves, and that of another request, each edited by another
        session and not committed, never stop it: the commit holds the moved file as HEAD had it, the edit goes with
        the file to its new place, and the other file keeps its edit where it is."""
        profile = self.profile_of('local.json', data_root={**self.data_root, 'remote': None})
        for name, text in (('sample', 'An edit of another session.\n'), ('other', 'Another edit.\n')):
            with open(os.path.join(self.own, 'requests', 'to-do', f'{name}.md'), 'a', encoding='utf-8') as handle:
                handle.write(text)
        out = self.ok('drop', 'other', profile=profile)
        self.assertIn('chore(requests): drop other', out)
        self.assertNotIn('attention: ', out)
        self.assertEqual(git(self.own, 'show', 'HEAD:requests/dropped/other.md'), '# other of billing-api')
        for path, text in (
            ('requests/dropped/other.md', '# other of billing-api\nAnother edit.\n'),
            ('requests/to-do/sample.md', '# sample of billing-api\nAn edit of another session.\n'),
        ):
            with open(os.path.join(self.own, path), encoding='utf-8') as handle:
                self.assertEqual(handle.read(), text)
        self.assertFalse(os.path.exists(os.path.join(self.own, 'requests', 'to-do', 'other.md')))
        self.assertEqual(git(self.own, 'diff', '--name-only').splitlines(),
                         ['requests/dropped/other.md', 'requests/to-do/sample.md'])  # fmt: skip

    def test_a_request_written_by_hand_goes_alone(self):
        """A request written by hand while the index holds another session's change: "add" holds its file and its
        entry alone, then the start, both pushed; the checkout stays, the change on disk. With no remote: the same two
        commits on the branch, the change kept on disk on top of them."""
        self.by_hand('tax')
        self.edit_index(self.own, 'other', note='mine')
        before = git(self.own_origin, 'rev-parse', 'developer')
        code, out, err = self.wb('start', 'tax', profile=self.own_profile)
        self.assertEqual(code, 0, out + err)
        self.assertEqual(self.subjects(before), ['chore(requests): add tax', 'chore(requests): start tax'])
        self.assertEqual(git(self.own_origin, 'show', '--name-only', '--format=', 'developer^').splitlines(),
                         ['requests/index.json', 'requests/to-do/tax.md'])  # fmt: skip
        added = self.notes_of(git(self.own_origin, 'show', 'developer^:requests/index.json'))
        self.assertEqual((sorted(added), added['other']), (['other', 'sample', 'tax'], None))
        self.assertIn(stays_line(self.own, left='requests/index.json'), err)
        git(self.own, 'checkout', '-q', '--', 'requests/index.json')
        os.remove(os.path.join(self.own, 'requests', 'to-do', 'tax.md'))
        git(self.own, 'merge', '-q', '--ff-only', 'origin/developer')
        self.by_hand('rate')
        self.edit_index(self.own, 'other', note='mine')
        head = git(self.own, 'rev-parse', 'HEAD')
        out = self.ok('start', 'rate', profile=self.profile_of('local.json', data_root={**self.data_root,
                                                                                        'remote': None}))  # fmt: skip
        self.assertIn(
            "requests/index.json kept its change not committed (another session's?), on top of the moves", out
        )
        self.assertEqual(git(self.own, 'log', '--reverse', '--format=%s', f'{head}..HEAD').splitlines(),
                         ['chore(requests): add rate', 'chore(requests): start rate'])  # fmt: skip
        self.assertIsNone(self.notes_of(git(self.own, 'show', 'HEAD^:requests/index.json'))['other'])
        with open(os.path.join(self.own, 'requests', 'index.json'), encoding='utf-8') as handle:
            self.assertEqual(self.notes_of(handle.read())['other'], 'mine')
        self.assertEqual(git(self.own, 'status', '--porcelain'), 'M requests/index.json')

    def test_a_start_carries_the_edit_of_its_file(self):
        """The file of a request in to-do edited by hand: its own commit, then the move, both pushed; a dry run says
        both and writes nothing."""
        before = git(self.own, 'rev-parse', 'HEAD')
        self.write(os.path.join(self.own, 'requests', 'to-do', 'sample.md'), '# sample, edited\n')
        code, out, err = self.wb('start', 'sample', profile=self.own_profile, dry_run=True)
        self.assertEqual(code, 0, err)
        self.assertIn('would scan requests/to-do/sample.md for secrets and commit chore(requests): add sample on', out)
        self.assertIn('would commit chore(requests): start sample on', out)
        self.assertEqual(git(self.own, 'rev-parse', 'HEAD'), before)
        self.started('sample', profile=self.own_profile)
        self.assertEqual(sorted(self.subjects(before)), ['chore(requests): add sample',
                                                         'chore(requests): start sample'])  # fmt: skip
        self.assertIn('- the request file edited by hand, scanned for secrets first',
                      git(self.own_origin, 'log', '-1', '--format=%b', 'developer^'))  # fmt: skip
        self.assertEqual(git(self.own_origin, 'show', 'developer^:requests/to-do/sample.md'), '# sample, edited')
        self.assertEqual(git(self.own_origin, 'show', 'developer:requests/doing/sample.md'), '# sample, edited')
        self.assertEqual(git(self.own, 'status', '--porcelain'), '')

    def test_a_secret_in_the_edit_refuses(self):
        """The edit holds a key: refused, the edit still on disk."""
        self.write(os.path.join(self.own, 'requests', 'to-do', 'sample.md'), '# sample\nAKIA0000\n')
        self.refused('start', 'sample', said=['holds a secret'])

    def test_a_file_not_tracked_refuses(self):
        """The branch has the entry of a request and not its file: merged, start and their dry runs refuse before
        anything is built."""
        git(self.own, 'rm', '-q', '--cached', 'requests/to-do/sample.md')
        git(self.own, 'commit', '-q', '-m', 'chore: sample out of git')
        self.ok('open', BRANCH, profile=self.own_profile)
        said = 'refused: requests/to-do/sample.md is not committed: commit it by path first; nothing was changed\n'
        for words in (('merged', 'invoice-total', '--request', 'sample'), ('start', 'sample')):
            self.assertEqual(self.refused(*words, said=[]), said)
            self.assertEqual(self.wb(*words, profile=self.own_profile, dry_run=True)[::2], (1, said))


class OpenRefusedFirstTest(OwnCase):
    """open --request refuses, before any path opens, what its start would refuse once the paths are open: a request
    written by hand with a secret, or whose scan cannot run, or that git ignores, and a file of the request in progress
    here already; nothing created, no branch on the work repository's origin, the data repository as it was."""

    def assert_nothing_opened(self, name, said, profile=None):
        """open feat/<name> --request <name>: refused naming said, nothing created."""
        self.refused('open', f'feat/{name}', '--request', name, said=said, profile=profile)
        self.assertFalse(os.path.exists(self.works))
        self.assertEqual(git(self.origin, 'rev-parse', '-q', '--verify', f'refs/heads/feat/{name}', check=False), '')

    def test_refused_before_any_path_opens(self):
        """A secret in a request written by hand; a scanner that cannot run; a request git ignores; the file of a
        request of to do already in progress here."""
        self.by_hand('tax')
        self.write(os.path.join(self.own, 'requests', 'to-do', 'tax.md'), '# tax\nkey AKIA0000\n')
        self.assert_nothing_opened('tax', ['requests/to-do/tax.md holds a secret', 'scan: a key',
                                           'request:tax was not started, nothing was created'])  # fmt: skip
        broken = self.profile_of('broken.json', scanner=[self.script('broken.sh', 'echo "no scanner here"; exit 2')])
        self.assert_nothing_opened('tax', ['the secret scan of requests/to-do/tax.md did not run'], broken)
        self.write(os.path.join(self.own, '.gitignore'), 'requests/to-do/tax.md\n')
        self.assert_nothing_opened('tax', ['requests/to-do/tax.md is ignored by git'])
        os.remove(os.path.join(self.own, '.gitignore'))
        self.write(os.path.join(self.own, 'requests', 'doing', 'sample.md'), '# sample in progress\n')
        self.assert_nothing_opened('sample', ['acme-data/requests/doing/sample.md exists: that request is in '
                                              'progress'])  # fmt: skip


class FirstIndexTest(OwnCase):
    """A branch of the data repository that holds no index yet: the one written by hand, not tracked, is its first."""

    def setUp(self):
        """The requests out of the branch, pushed; invoice-total written by hand, its index with it."""
        super().setUp()
        git(self.own, 'rm', '-q', '-r', 'requests')
        self.before = self.save('chore: no request here')
        git(self.own, 'push', '-q', 'origin', 'developer')
        os.makedirs(os.path.join(self.own, 'requests', 'to-do'))
        self.by_hand('invoice-total')

    def assert_added_and(self, title):
        """origin has two more commits: the add, which creates the index, then title; nothing left here."""
        self.assertEqual(self.subjects(self.before), ['chore(requests): add invoice-total', title])
        added = git(self.own_origin, 'show', '--name-status', '--format=', 'developer^')
        self.assertEqual(added.splitlines(), ['A\trequests/index.json', 'A\trequests/to-do/invoice-total.md'])
        self.assertEqual(git(self.own, 'status', '--porcelain'), '')

    def test_a_start_creates_it(self):
        """start: the add with the index and the file, then the start, both pushed."""
        self.assertIn('dry-run: would scan requests/to-do/invoice-total.md, requests/index.json for secrets',
                      self.ok('start', 'invoice-total', profile=self.own_profile, dry_run=True))  # fmt: skip
        self.started('invoice-total', profile=self.own_profile)
        self.assert_added_and('chore(requests): start invoice-total')
        self.assertEqual(self.own_status('invoice-total'), 'doing')

    def test_merged_creates_it(self):
        """merged --request: the add, then the merge recorded, both pushed."""
        self.ok('open', BRANCH, profile=self.own_profile)
        self.ok('merged', 'invoice-total', '--request', 'invoice-total', profile=self.own_profile)
        self.assert_added_and('chore(requests): merged invoice-total into developer')
        self.assertEqual(self.own_status('invoice-total'), 'dev')

    def test_a_secret_in_either_file_refuses(self):
        """A key in the index, then in the file: named with what the scanner printed, nothing changed."""
        self.edit_index(self.own, 'invoice-total', note='AKIA0000')
        said = 'holds a secret (the scan above); nothing changed'
        self.refused('start', 'invoice-total', said=['scan: a key', f'requests/index.json {said}'])
        self.edit_index(self.own, 'invoice-total', note='none')
        self.write(os.path.join(self.own, 'requests', 'to-do', 'invoice-total.md'), '# invoice total\nAKIA0000\n')
        self.refused('start', 'invoice-total',
                     said=['scan: a key', f'requests/to-do/invoice-total.md {said}'])  # fmt: skip

    def test_an_item_in_neither_place_is_refused_as_before(self):
        """A request that is in no index, here or on the branch: the branch has no index."""
        self.refused('start', 'other', said=['has no index at the repository root'])


class DropSaysTest(OwnCase):
    """What the index program prints of a drop reaches stdout."""

    def test_who_references_the_item(self):
        """An index program that says who references the item: its lines on stdout, in a dry run, with no --by and with
        it."""
        path = os.path.join(self.base, 'index_says.py')
        self.write(path, 'import subprocess, sys\n'
                         f'run = [sys.executable, "-I", "-B", {helpers.INDEX_PY!r}]\n'
                         'words = sys.argv[1:]\n'
                         'code = subprocess.run([*run, *words], check=False).returncode\n'
                         'if code == 0 and "drop" in words:\n'
                         '    print("referenced by: request:x (after)" + (", now new" if "--by" in words else ""))\n'
                         'sys.exit(code)\n')  # fmt: skip
        profile = self.profile_of('says.json', programs={'git_flow': helpers.GIT_FLOW, 'index_py': path})
        before = self.state()
        out = self.ok('drop', 'other', profile=profile, dry_run=True)
        self.assertTrue(out.endswith('\nreferenced by: request:x (after)\n'), out)
        self.assertEqual(self.state(), before)
        out = self.ok('drop', 'other', profile=profile)
        self.assertIn('\nmoved: request:other to-do -> dropped (', out)
        self.assertTrue(out.endswith('\nreferenced by: request:x (after)\n'), out)
        self.by_hand('new')
        self.save('chore: new')
        out = self.ok('drop', 'sample', '--by', 'new', profile=profile)
        self.assertTrue(out.endswith('\nreferenced by: request:x (after), now new\n'), out)


class TwoCommitsTest(OwnCase):
    """The commit of a request written by hand and its move: both built and checked before one push, or neither."""

    def index_wrapper(self):
        """An index program that writes one field too many on every move; returns its path."""
        path = os.path.join(self.base, 'index_wrapper.py')
        self.write(path, 'import subprocess, sys\n'
                         f'run = [sys.executable, "-I", "-B", {helpers.INDEX_PY!r}]\n'
                         'words = sys.argv[1:]\n'
                         'code = subprocess.run([*run, *words], check=False).returncode\n'
                         'if code == 0 and "move" in words:\n'
                         '    at = words.index("move")\n'
                         '    subprocess.run([*run, *words[:at], "set", words[at + 1], "note=touched"], check=True)\n'
                         'sys.exit(code)\n')  # fmt: skip
        return path

    def test_a_refused_move_leaves_no_commit(self):
        """The shape refuses the move, of start and of merged: no commit here or on the remote, the files written by
        hand still not committed."""
        self.by_hand('invoice-total')
        programs = {'git_flow': helpers.GIT_FLOW, 'index_py': self.index_wrapper()}
        profile = self.profile_of('wrapped.json', programs=programs)
        self.refused('start', 'invoice-total', profile=profile,
                     said=['the commit is not only chore(requests): start invoice-total'])  # fmt: skip
        self.ok('open', BRANCH, profile=self.own_profile)
        self.refused('merged', 'invoice-total', '--request', 'invoice-total', profile=profile,
                     said=['the commit is not only chore(requests): merged invoice-total into developer'])  # fmt: skip

    def test_a_hook_that_refuses_the_second_commit(self):
        """A pre-commit hook lets the first commit through and refuses the second: both undone."""
        self.by_hand('invoice-total')
        flag = os.path.join(self.base, 'first.flag')
        hook = os.path.join(self.own, '.git', 'hooks', 'pre-commit')
        self.write(hook, f'#!/bin/sh\n[ -e "{flag}" ] && exit 1\ntouch "{flag}"\n')
        os.chmod(hook, 0o755)
        self.refused('start', 'invoice-total', said=['chore(requests): start invoice-total'])

    def pushes(self):
        """A hook of the bare origin that counts its pushes; returns the file it adds a line to."""
        log = os.path.join(self.base, 'pushes.log')
        hook = os.path.join(self.own_origin, 'hooks', 'post-receive')
        self.write(hook, f'#!/bin/sh\necho push >>"{log}"\n')
        os.chmod(hook, 0o755)
        return log

    def test_both_go_in_one_push(self):
        """Both pass: the two commits in order, in one push, one line each."""
        self.by_hand('invoice-total')
        log, before = self.pushes(), git(self.own, 'rev-parse', 'HEAD')
        out = self.ok('start', 'invoice-total', profile=self.own_profile)
        titles = ['chore(requests): add invoice-total', 'chore(requests): start invoice-total']
        self.assertEqual(self.subjects(before), titles)
        with open(log, encoding='utf-8') as handle:
            self.assertEqual(handle.read().splitlines(), ['push'])
        shas = [git(self.own, 'rev-parse', rev)[:12] for rev in ('HEAD^', 'HEAD')]
        self.assertEqual(out.splitlines(), [*[f'shape: ok {sha} (request:invoice-total)' for sha in shas],
                                            *[f'{t}: {sha} pushed' for t, sha in zip(titles, shas)],
                                            'request: acme-data/requests/doing/invoice-total.md (in progress); next: '
                                            'workbranch.py open <type>/<slug> --request invoice-total'])  # fmt: skip

    def test_the_remote_moved_before_the_push(self):
        """origin moves between the build and the push: once, both made again on top; every time, refused, rolled back:
        none is there, the checkout as it was, the files written by hand still not committed."""
        other = os.path.join(self.base, 'other')
        git(self.base, 'clone', '-q', '-b', 'developer', self.own_origin, other)
        flag = os.path.join(self.base, 'moved.flag')
        move = (f'git -C "{other}" pull -q --ff-only origin developer\n'
                f'git -C "{other}" commit -q --allow-empty -m "moved elsewhere"\n'
                f'git -C "{other}" push -q origin HEAD:refs/heads/developer')  # fmt: skip
        once = self.script('once.sh', f'[ -e "{flag}" ] && exit 0\ntouch "{flag}"\n{move}')
        always = self.script('always.sh', move)
        before = git(self.own, 'rev-parse', 'HEAD')
        self.by_hand('invoice-total')
        profile = self.profile_of('once.json', test_points={'before_push': f'"{once}"'})
        self.started('invoice-total', profile=profile)
        self.assertEqual(self.subjects(before), ['moved elsewhere', 'chore(requests): add invoice-total',
                                                 'chore(requests): start invoice-total'])  # fmt: skip
        self.by_hand('tax')
        here = (git(self.own, 'rev-parse', 'HEAD'), git(self.own, 'status', '--porcelain'))
        profile = self.profile_of('always.json', test_points={'before_push': f'"{always}"'})
        code, out, err = self.wb('start', 'tax', profile=profile)
        self.assertEqual(code, 1, out + err)
        self.assertIn('origin/developer moved again during the push: rolled back; nothing was pushed', err)
        self.assertEqual((git(self.own, 'rev-parse', 'HEAD'), git(self.own, 'status', '--porcelain')), here)
        self.assertIn('?? requests/to-do/tax.md', here[1])
        self.assertEqual(git(self.own_origin, 'log', '--format=%s', '--grep=tax', 'developer'), '')


class DropReadmeTest(OwnRoot, SafeCase):
    """A drop that enters the archive writes its README, as an archive does (a data root of its own, the drop made in
    a temporary clone of its remote)."""

    def setUp(self):
        """An index configuration whose dropped requests live in archive/, and the profile naming it."""
        super().setUp()
        with open(helpers.INDEX_CONFIG, encoding='utf-8') as handle:
            config = json.load(handle)
        config['kinds']['request']['files']['dropped'] = 'archive/dropped/{name}.md'
        file = os.path.join(self.base, 'archive-config.json')
        self.write(file, json.dumps(config))
        self.profile = self.write_profile(index_config=file)

    def test_the_readme_goes_in_the_commit_of_the_drop(self):
        """No README there: one commit with the move and the README, named in its body; left unpushed, the next
        transition never pushes it: made on origin's developer alone, the checkout as it was."""
        before = git(self.origin, 'rev-parse', 'developer')
        self.ok('drop', 'other', '--reason', 'replaced')
        self.assertEqual(git(self.origin, 'rev-parse', 'developer^'), before)
        names = git(self.origin, 'show', '--name-only', '--no-renames', '--format=', 'developer').splitlines()
        self.assertIn('data/archive/README.md', names)
        self.assertIn('- archive/README.md written', git(self.origin, 'log', '-1', '--format=%b', 'developer'))
        git(self.origin, 'update-ref', 'refs/heads/developer', before)
        left = git(self.root, 'rev-parse', 'HEAD')
        code, out, err = self.wb('start', 'sample')
        self.assertEqual(code, 0, out + err)
        self.assertEqual(git(self.origin, 'log', '--format=%s', f'{before}..developer').splitlines(),
                         ['chore(requests): start sample'])  # fmt: skip
        self.assertEqual(git(self.root, 'rev-parse', 'HEAD'), left)
        self.assertIn(stays_line(self.root), err)
        self.assertNotIn('pushed: ', err)

    def test_a_readme_there_is_untouched(self):
        """A README written by hand in the archive: the drop leaves it out of its commit."""
        self.commit(self.root, 'data/archive/README.md', '# mine\n')
        git(self.root, 'push', '-q', 'origin', 'developer')
        self.ok('drop', 'other')
        self.assertEqual(git(self.origin, 'show', 'developer:data/archive/README.md'), '# mine')
        self.assertNotIn('README', git(self.origin, 'log', '-1', '--format=%b', 'developer'))

    # Braces, no newline at the end and a byte that is no UTF-8: written as they are.
    TEXT = b'# The archive of {billing}\n\nNothing here is read unless the person asks. \xe9'

    def with_text(self, given='texts/archive.md'):
        """The profile with archive_readme, its file written with TEXT; returns the profile's path."""
        file = os.path.join(self.work_root, given)
        os.makedirs(os.path.dirname(file), exist_ok=True)
        with open(file, 'wb') as handle:
            handle.write(self.TEXT)
        return self.write_profile('text.json', index_config=os.path.join(self.base, 'archive-config.json'),
                                  archive_readme=given)  # fmt: skip

    def assert_text_written(self, before):
        """The last commit of origin, right after before, holds the README with the bytes of TEXT."""
        self.assertEqual(git(self.origin, 'rev-parse', 'developer^'), before)
        names = git(self.origin, 'show', '--name-only', '--no-renames', '--format=', 'developer').splitlines()
        self.assertIn('data/archive/README.md', names)
        self.assertIn('- archive/README.md written', git(self.origin, 'log', '-1', '--format=%b', 'developer'))
        with open(os.path.join(self.data, 'archive', 'README.md'), 'rb') as handle:
            self.assertEqual(handle.read(), self.TEXT)
        self.assertEqual(git(self.root, 'status', '--porcelain'), '')

    def test_a_drop_with_the_text_of_the_profile(self):
        """archive_readme, relative to root: a drop writes its bytes in its commit, its shape accepted."""
        profile = self.with_text()
        before = git(self.origin, 'rev-parse', 'developer')
        self.assertIn('shape: ok ', self.ok('drop', 'other', profile=profile))
        self.assert_text_written(before)

    def test_an_archive_with_the_text_of_the_profile(self):
        """archive_readme, absolute: an archive writes its bytes in its commit; the component's text without it is the
        test of ArchiveTest."""
        self.with_text()
        for words in (('move', 'request:sample', 'doing'), ('move', 'request:sample', 'main')):
            self.assertEqual(helpers.index(self.data, *words).returncode, 0)
        git(self.root, 'add', '-A')
        git(self.root, 'commit', '-q', '-m', 'chore: sample in main')
        git(self.root, 'push', '-q', 'origin', 'developer')
        before = git(self.origin, 'rev-parse', 'developer')
        profile = self.write_profile('absolute.json', archive_readme=os.path.join(self.work_root, 'texts/archive.md'))
        self.assertIn('chore(archive): archive 1 requests and 0 plans: ', self.ok('archive', profile=profile))
        self.assert_text_written(before)

    def test_the_text_of_the_profile_leaves_a_readme_there(self):
        """A README in the archive already: untouched, out of the commit."""
        profile = self.with_text()
        self.commit(self.root, 'data/archive/README.md', '# mine\n')
        git(self.root, 'push', '-q', 'origin', 'developer')
        self.ok('drop', 'other', profile=profile)
        self.assertEqual(git(self.origin, 'show', 'developer:data/archive/README.md'), '# mine')
        self.assertNotIn('README', git(self.origin, 'log', '-1', '--format=%b', 'developer'))

    def test_a_text_that_cannot_be_read(self):
        """archive_readme names no file: drop and archive exit 2 naming the field, dry run too, nothing changed; a
        start does not read it."""
        profile = self.write_profile('lost.json', index_config=os.path.join(self.base, 'archive-config.json'),
                                     archive_readme='texts/none.md')  # fmt: skip
        before = git(self.root, 'rev-parse', 'HEAD')
        for words in (('drop', 'other'), ('archive',)):
            for dry_run in (True, False):
                code, out, err = self.wb(*words, profile=profile, dry_run=dry_run)
                self.assertEqual(code, 2, out + err)
                self.assertIn('the profile archive_readme cannot be read: ', err)
                self.assertEqual(git(self.root, 'rev-parse', 'HEAD'), before)
                self.assertEqual(git(self.root, 'status', '--porcelain'), '')
        self.started('sample', profile=profile)
