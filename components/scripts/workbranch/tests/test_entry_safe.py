"""Tests of the command line on what may lose, publish or hide the work of somebody: a discard whose request cannot go
back, the changes of another session, two commits in one push, a base the remote lacks, commits made by hand in a data
root of its own, a record that lost its base, and what the answers name. Invented data only (billing-api)."""

import json
import os

import helpers
from helpers import git
from test_entry import BRANCH, STATUSES, EntryCase
from workbranch import transition

MARKER = '[#automatic-agent-commit]'
# A git flow of a test, run as a file: the tests' own flow, but for the start of a branch, which FIX_BASE and FALLBACK
# change. As a flow with versions does, it reads the remote's tracking ref, then the local branch.
FLOW = """import subprocess, sys
args = sys.argv[1:]
def tip(repo, remote, base):
    for ref in ([f'refs/remotes/{{remote}}/{{base}}'] if remote else []) + [f'refs/heads/{{base}}']:
        done = subprocess.run(['git', '-C', repo, 'rev-parse', '-q', '--verify', ref], capture_output=True, text=True)
        if done.returncode == 0:
            return done.stdout.strip()
    return None
if args[0] == 'start':
    repo, remote, branch = args[2], args[4], args[-1]
    base = {fix_base!r} if branch.startswith('fix/') else 'developer'
    sha, origin = tip(repo, remote, base), 'tip'
    if sha is None and {fallback!r} and base == 'developer':
        base, origin = 'main', 'pre-adoption'
        sha = tip(repo, remote, base)
        print('the flow is not adopted here yet', file=sys.stderr)
    if sha is None:
        sys.exit(f'refused: no {{base}}')
    print(base, sha, origin)
    sys.exit(0)
sys.exit(subprocess.run([sys.executable, '-I', '-B', {flow!r}, *args]).returncode)
"""


class SafeCase(EntryCase):
    """What the tests below share: a git flow of their own and the texts of files. No test of its own."""

    def flow_profile(self, name='flow.json', fix_base='developer', fallback=False, **changes):
        """A profile whose git flow is FLOW with the values given; returns its path."""
        flow = os.path.join(self.base, f'{name}.py')
        with open(flow, 'w', encoding='utf-8') as handle:
            handle.write(FLOW.format(fix_base=fix_base, fallback=fallback, flow=helpers.GIT_FLOW))
        programs = {'git_flow': flow, 'guard_bash': helpers.GUARD_BASH, 'run_record': helpers.RUN_RECORD,
                    'index_py': helpers.INDEX_PY, 'index_driver_lib': helpers.INDEX_DRIVER_LIB}  # fmt: skip
        return self.write_profile(name, programs=programs, **changes)

    @staticmethod
    def write(path, text):
        """Writes a file, its folder made."""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(text)

    @staticmethod
    def edit_index(data, name, **fields):
        """Writes fields of request:name in the index.json of a data root, as an edit by hand does."""
        file = os.path.join(data, 'requests', 'index.json')
        with open(file, encoding='utf-8') as handle:
            found = json.load(handle)
        next(item for item in found['items'] if item['name'] == name).update(fields)
        with open(file, 'w', encoding='utf-8') as handle:
            json.dump(found, handle, indent=2)
            handle.write('\n')


class OwnCase(SafeCase):
    """A data root in a repository of its own, acme-data on developer, with a bare origin. No test of its own."""

    def setUp(self):
        """The data repository with sample and other in to-do, committed and pushed; a scanner finding lines that hold
        AKIA; the profile own.json, its plans and archive included."""
        super().setUp()
        self.own, self.own_origin = self.repo('acme-data', permanents=('developer',))
        self.add_requests(self.own)
        self.save('chore: the requests')
        git(self.own, 'push', '-q', 'origin', 'developer')
        self.scan = self.script('scan.sh', 'if git -C "$1" log -p $2 | grep -q "^+.*AKIA"; then echo "scan: a key"; '
                                           'exit 1; fi; exit 0')  # fmt: skip
        self.data_root = {'in': 'own', 'repository': '../acme-data', 'path': '.', 'branch': 'developer',
                          'remote': 'origin'}  # fmt: skip
        self.requests = {**STATUSES, 'planning': 'planning', 'promoted': 'promoted'}
        self.own_profile = self.profile_of('own.json')

    def profile_of(self, name, **changes):
        """A profile of the data repository, with the changes given."""
        return self.write_profile(name, **{'data_root': self.data_root, 'requests': self.requests, **changes})

    def save(self, message):
        """Commits everything of the data repository; returns the sha."""
        git(self.own, 'add', '-A')
        git(self.own, 'commit', '-q', '-m', message)
        return git(self.own, 'rev-parse', 'HEAD')

    def note(self, text='a note\n'):
        """A commit made by hand in the data repository, not pushed; returns its sha."""
        self.write(os.path.join(self.own, 'notes.txt'), text)
        return self.save('docs: a note')

    def index_in(self, *args):
        """Runs the index program on the data repository; asserts exit 0."""
        done = helpers.index(self.own, *args)
        self.assertEqual(done.returncode, 0, done.stderr)

    def by_hand(self, name):
        """A request written by hand in to-do: its index entry and its file, not committed."""
        self.index_in('add', 'request', name, 'ready=true')
        self.write(os.path.join(self.own, 'requests', 'to-do', f'{name}.md'), f'# {name} of billing-api\n')

    def state(self):
        """HEAD, origin's developer, the status and the text of every file of the data repository."""
        files = {}
        for folder, dirs, names in os.walk(self.own):
            dirs[:] = [d for d in dirs if d != '.git']
            for name in names:
                with open(os.path.join(folder, name), encoding='utf-8') as handle:
                    files[os.path.join(folder, name)] = handle.read()
        return (git(self.own, 'rev-parse', 'HEAD'), git(self.own_origin, 'rev-parse', 'developer'),
                git(self.own, 'status', '--porcelain'), files)  # fmt: skip

    def subjects(self, since):
        """The subjects of origin's developer after a commit, oldest first."""
        return git(self.own_origin, 'log', '--reverse', '--format=%s', f'{since}..developer').splitlines()

    def own_status(self, name):
        """The status of request:name in the index of origin's developer."""
        text = git(self.own_origin, 'show', 'developer:requests/index.json')
        return next(item['status'] for item in json.loads(text)['items'] if item['name'] == name)

    def refused(self, *args, said, profile=None):
        """Runs a command that must refuse, exit 1, with each text of said in its stderr and the data repository as it
        was; returns its stderr."""
        before = self.state()
        code, out, err = self.wb(*args, profile=profile or self.own_profile)
        self.assertEqual(code, 1, out + err)
        for text in said:
            self.assertIn(text, err)
        self.assertEqual(self.state(), before)
        return err


class DiscardRequestTest(OwnCase):
    """discard judges whether the request can go back before it deletes anything, in both layouts of the data root."""

    def layouts(self):
        """(the data root, its shown name, the profile) of a data root inside the work repository and of one of its
        own, each with a work of its own linking sample."""
        for data, shown, profile, branch in ((self.data, 'data', self.profile, 'feat/inside'),
                                             (self.own, 'acme-data', self.own_profile, 'feat/own')):  # fmt: skip
            self.ok('start', 'sample', profile=profile)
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
        self.ok('start', 'sample', profile=self.own_profile)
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
    """start and merged of a request the branch has leave the changes of another session alone (the edit of the
    request's own file goes with them: HandRequestTest)."""

    def test_an_index_with_changes_refuses(self):
        """index.json with a change not committed, of this request or of another one: start and merged refuse before
        anything is written."""
        self.ok('start', 'sample', profile=self.own_profile)
        self.ok('open', 'feat/sample', '--request', 'sample', profile=self.own_profile)
        said = ("requests/index.json has changes not committed (another session's?): commit it by path first; nothing "
                'was changed')  # fmt: skip
        for name in ('sample', 'other'):
            self.edit_index(self.own, name, note='mine')
            self.refused('merged', 'sample', said=[said])
            self.refused('start', 'other', '--start-anyway', said=[said])
            git(self.own, 'checkout', '-q', '--', 'requests/index.json')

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
        self.ok('start', 'sample', profile=self.own_profile)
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
        self.ok('start', 'invoice-total', profile=self.own_profile)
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
        """origin moves between the build and the push: once, both made again on top; every time, both stay here, on
        what it had the first time, and none is there."""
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
        self.ok('start', 'invoice-total', profile=profile)
        self.assertEqual(self.subjects(before), ['moved elsewhere', 'chore(requests): add invoice-total',
                                                 'chore(requests): start invoice-total'])  # fmt: skip
        self.by_hand('tax')
        profile = self.profile_of('always.json', test_points={'before_push': f'"{always}"'})
        code, out, err = self.wb('start', 'tax', profile=profile)
        self.assertEqual(code, 0, out + err)
        self.assertIn('attention: the push of acme-data failed (origin/developer has commits that are not here): the '
                      'commit stays local', err)  # fmt: skip
        self.assertEqual(git(self.own, 'log', '-3', '--format=%s').splitlines(),
                         ['chore(requests): start tax', 'chore(requests): add tax', 'moved elsewhere'])  # fmt: skip
        self.assertEqual(git(self.own, 'status', '--porcelain'), '')
        self.assertEqual(git(self.own_origin, 'log', '--format=%s', '--grep=tax', 'developer'), '')


class BaseTest(SafeCase):
    """The base of an open: never a stale local copy of a branch with versions, never one the remote lacks."""

    def test_a_type_of_another_base_waits_for_the_remote(self):
        """The remote away, local start on, no version tag anywhere: a fix, which starts from main, is refused and
        nothing is left; a feature opens with the attention line."""
        profile = self.flow_profile(fix_base='main', local_start=True)
        os.rename(self.origin, f'{self.origin}.away')
        code, out, err = self.wb('open', 'fix/rate', profile=profile)
        self.assertEqual((code, out), (1, ''), err)
        self.assertIn('could not fetch main from origin: a fix/ branch starts from the last version of main of the '
                      'remote; nothing was created', err)  # fmt: skip
        self.assertFalse(os.path.exists(os.path.join(self.works, 'rate')))
        out = self.ok('open', BRANCH, profile=profile)
        self.assertIn('attention: could not fetch developer from origin; the branch starts from the local developer',
                      out)  # fmt: skip

    def test_a_base_the_remote_lacks(self):
        """The remote answers and has no developer: refused, no path and no branch; developer back there: it opens."""
        sha = git(self.origin, 'rev-parse', 'developer')
        git(self.origin, 'update-ref', '-d', 'refs/heads/developer')
        # The flow of the product may name another base there, as the test below does.
        for profile in (self.flow_profile(), *([] if helpers.REAL else [self.profile])):
            code, out, err = self.wb('open', BRANCH, profile=profile)
            self.assertEqual((code, out), (1, ''), err)
            self.assertIn(f'origin has no developer, the base of {BRANCH}: create developer there first, or choose a '
                          'branch of another type; nothing was created', err)  # fmt: skip
            self.assertFalse(os.path.exists(os.path.join(self.works, 'invoice-total')))
            self.assertEqual(self.on_remote(), '')
        git(self.origin, 'update-ref', 'refs/heads/developer', sha)
        self.assertIn('base: developer (', self.ok('open', BRANCH))

    def test_a_base_the_flow_names_instead(self):
        """The remote has no developer and the flow, asked again on what the remote has, names main: it opens from it,
        with an attention line."""
        git(self.origin, 'update-ref', '-d', 'refs/heads/developer')
        out = self.ok('open', BRANCH, profile=self.flow_profile(fallback=True))
        self.assertIn('base: main (', out)
        self.assertIn(f'attention: origin has no developer: {BRANCH} starts from main', out)
        self.assertIn('attention: the flow is not adopted here yet', out)


class HandCommitsTest(OwnCase):
    """Commits a person made in the data repository and did not push: every transition sits on them and pushes them."""

    def assert_carried(self, words, title, profile=None):
        """A note committed by hand, then the command: exit 0, both on the remote in order, the note's line said."""
        before = git(self.own, 'rev-parse', 'HEAD')
        note = self.note(f'before {title}\n')
        out = self.ok(*words, profile=profile or self.own_profile)
        self.assertEqual(self.subjects(before), ['docs: a note', title])
        self.assertIn(f'with a commit it sits on, not a transition of the index: {note[:12]} docs: a note', out)
        self.assertEqual(git(self.own, 'rev-parse', 'HEAD'), git(self.own_origin, 'rev-parse', 'developer'))

    def test_each_transition_sits_on_them(self):
        """start, put back, merged, repair, drop and archive, each with one commit made by hand ahead."""
        self.assert_carried(('start', 'sample'), 'chore(requests): start sample')
        self.ok('open', 'feat/sample', '--request', 'sample', profile=self.own_profile)
        self.assert_carried(('discard', 'sample'), 'chore(requests): put back sample')
        self.ok('start', 'sample', profile=self.own_profile)
        self.ok('open', 'feat/again', '--request', 'sample', profile=self.own_profile)
        self.assert_carried(('merged', 'again'), 'chore(requests): merged sample into developer')
        self.index_in('set', 'request:sample', 'steps=[{"id": "s1", "status": "done"}, '
                                               '{"id": "s2", "status": "to-do"}]')  # fmt: skip
        self.save('chore: the steps')
        git(self.own, 'push', '-q', 'origin', 'developer')
        self.assert_carried(('repair', 'sample', '--reason', 's2 left'), 'chore(requests): repair sample')
        self.assert_carried(('drop', 'other'), 'chore(requests): drop other')
        self.assert_carried(('archive',), 'chore(archive): archive 1 requests and 0 plans')

    def test_a_step_command_sits_on_them_too(self):
        """An index command that changes the steps, made from what HEAD holds: the same."""
        self.index_in('set', 'request:sample', 'steps=[{"id": "s1", "status": "to-do"}]')
        self.save('chore: the steps')
        git(self.own, 'push', '-q', 'origin', 'developer')
        self.assert_carried(('index', 'set', 'sample', '--step', 's1', 'status=doing'),
                            'chore(requests): step s1 of sample')  # fmt: skip

    def test_an_item_of_a_local_commit_alone(self):
        """Requests committed here and never pushed: one starts, one is dropped; the dry run reads them too."""
        before = git(self.own, 'rev-parse', 'HEAD')
        self.by_hand('invoice-total')
        self.by_hand('tax')
        self.save('docs: two requests')
        self.assertIn('would commit chore(requests): start invoice-total',
                      self.ok('start', 'invoice-total', profile=self.own_profile, dry_run=True))  # fmt: skip
        self.ok('start', 'invoice-total', profile=self.own_profile)
        self.assertEqual(self.subjects(before), ['docs: two requests', 'chore(requests): start invoice-total'])
        self.by_hand('rate')
        self.save('docs: a request')
        self.ok('drop', 'rate', profile=self.own_profile)
        self.assertEqual((self.own_status('invoice-total'), self.own_status('rate')), ('doing', 'dropped'))

    def test_the_first_commit_of_the_index(self):
        """The index itself is only in a local commit: a start works, both on the remote."""
        new, origin = self.repo('acme-new', permanents=('developer',))
        self.add_requests(new)
        git(new, 'add', '-A')
        git(new, 'commit', '-q', '-m', 'chore: the first index')
        profile = self.profile_of('new.json', data_root={**self.data_root, 'repository': '../acme-new'})
        self.ok('start', 'sample', profile=profile)
        self.assertEqual(git(origin, 'log', '-2', '--format=%s', 'developer').splitlines(),
                         ['chore(requests): start sample', 'chore: the first index'])  # fmt: skip

    def test_nothing_to_move(self):
        """Nothing to archive, or a merge recorded already: exit 0, nothing pushed, one attention line naming the
        commit and how to push it."""
        self.ok('start', 'sample', profile=self.own_profile)
        self.ok('open', 'feat/sample', '--request', 'sample', profile=self.own_profile)
        self.ok('merged', 'sample', profile=self.own_profile)
        note = self.note()
        before = self.state()
        for words in (('archive',), ('merged', 'sample')):
            code, out, err = self.wb(*words, profile=self.own_profile)
            self.assertEqual(code, 0, out + err)
            attention = [line for line in err.splitlines() if line.startswith('attention: ')]
            self.assertEqual(len(attention), 1, err)
            self.assertIn(f'{note[:12]} docs: a note', attention[0])
            self.assertIn(f'git -C {self.own} push origin developer', attention[0])
            self.assertEqual(self.state(), before)

    def test_a_secret_in_one_of_them(self):
        """A key in the commit made by hand: refused naming it, nothing pushed, the commit kept."""
        note = self.note('AKIA0000\n')
        self.refused('start', 'sample', said=[f'{note[:12]} docs: a note: a secret in the commits that would leave'])

    def test_the_refusal_of_the_operation_is_the_one_said(self):
        """An unknown name and a promoted plan: their own refusals, no word of the commits made by hand."""
        self.write(os.path.join(self.own, 'plans', 'planning', 'p.md'), '# p\n')
        self.index_in('add', 'plan', 'p')
        self.index_in('move', 'plan:p', 'promoted')
        self.save('docs: a plan')
        for words, said in ((('drop', 'none'), 'request:none cannot be dropped'),
                            (('drop', 'plan:p'), 'plan:p is promoted')):  # fmt: skip
            err = self.refused(*words, said=[said])
            self.assertNotIn('not a transition', err)
            self.assertNotIn('not on origin/developer', err)


class FailedPushTest(OwnCase):
    """A push that fails in a data root of its own: the transition stays local, the command goes on, and the next one
    sends it. Inside the work repository it is undone and refused."""

    def reach(self, there):
        """Takes the data repository's origin away, or puts it back."""
        away = f'{self.own_origin}.away'
        os.rename(*((away, self.own_origin) if there else (self.own_origin, away)))

    def accept(self, yes, origin=None):
        """Has a bare origin, the data repository's by default, decline every push, or take them again."""
        hook = os.path.join(origin or self.own_origin, 'hooks', 'pre-receive')
        if yes:
            os.remove(hook)
            return
        self.write(hook, '#!/bin/sh\necho "not today" >&2\necho "ask acme" >&2\nexit 1\n')
        os.chmod(hook, 0o755)

    def other(self):
        """Another clone of the data repository, of the same folder name: the paths of an index begin with it."""
        path = os.path.join(self.base, 'elsewhere', 'acme-data')
        if not os.path.isdir(path):
            git(self.base, 'clone', '-q', '-b', 'developer', self.own_origin, path)
        return path

    def elsewhere(self, name='moved.txt', text='moved elsewhere\n'):
        """A commit pushed to origin's developer from another clone, one file in it."""
        other = self.other()
        git(other, 'pull', '-q', '--ff-only', 'origin', 'developer')
        self.write(os.path.join(other, name), text)
        git(other, 'add', '-A')
        git(other, 'commit', '-q', '-m', 'moved elsewhere')
        git(other, 'push', '-q', 'origin', 'developer')

    def assert_kept(self, words, title, why, profile=None):
        """The command exits 0 with title committed on the branch as it was, not pushed, and one line saying why and
        how it goes; returns its sha."""
        before = git(self.own, 'rev-parse', 'HEAD')
        code, out, err = self.wb(*words, profile=profile or self.own_profile)
        self.assertEqual(code, 0, f'{words}: {out}{err}')
        sha = git(self.own, 'rev-parse', 'HEAD')
        self.assertEqual(git(self.own, 'log', '-1', '--format=%s'), title)
        self.assertEqual(git(self.own, 'rev-parse', 'HEAD^'), before)
        self.assertIn(f'{title}: {sha[:12]} committed, not pushed', out.splitlines())
        said = [line for line in err.splitlines() if line.startswith('attention: the push of acme-data failed (')]
        self.assertEqual(len(said), 1, err)
        self.assertIn(why, said[0])
        if 'not here' in why:
            self.assertIn(f'bring in what origin/developer has first (git -C {self.own} merge origin/developer), then '
                          'the next command that writes there sends it', said[0])  # fmt: skip
        else:
            self.assertTrue(said[0].endswith(
                '): the commit stays local; the next command that writes there sends it, or: git -C '
                f'{self.own} push origin developer'), said[0])  # fmt: skip
        return sha

    def assert_each_stays(self, why):
        """start, the open of its work, put back, merged, repair, drop and archive while no push goes: each one commit
        on the one before it, the work opened, removed or kept as the command says; returns the titles."""
        titles = []

        def kept(title, *words):
            """assert_kept of a command, its title kept."""
            self.assert_kept(words, title, why)
            titles.append(title)

        kept('chore(requests): start sample', 'start', 'sample')
        self.ok('open', 'feat/sample', '--request', 'sample', profile=self.own_profile)
        self.assertTrue(os.path.isdir(self.path_of('sample')))
        kept('chore(requests): put back sample', 'discard', 'sample')
        self.assertFalse(os.path.exists(os.path.join(self.works, 'sample')))
        kept('chore(requests): start sample', 'start', 'sample')
        self.ok('open', 'feat/again', '--request', 'sample', profile=self.own_profile)
        kept('chore(requests): merged sample into developer', 'merged', 'again')
        self.index_in('set', 'request:sample', 'steps=[{"id": "s1", "status": "done"}, '
                                               '{"id": "s2", "status": "to-do"}]')  # fmt: skip
        self.save('chore: the steps')
        titles.append('chore: the steps')
        kept('chore(requests): repair sample', 'repair', 'sample', '--reason', 's2 left')
        kept('chore(requests): drop other', 'drop', 'other')
        kept('chore(archive): archive 1 requests and 0 plans', 'archive')
        return titles

    def assert_sent(self, before, titles):
        """The next command sends the commits waiting, in order, and its own."""
        self.by_hand('invoice-total')
        self.ok('start', 'invoice-total', profile=self.own_profile)
        self.assertEqual(self.subjects(before), [*titles, 'chore(requests): add invoice-total',
                                                 'chore(requests): start invoice-total'])  # fmt: skip
        self.assertEqual(git(self.own, 'rev-parse', 'HEAD'), git(self.own_origin, 'rev-parse', 'developer'))

    def test_each_command_with_the_remote_away(self):
        """The remote cannot be read: every transition stays local; once it is back, the next sends them all."""
        before = git(self.own_origin, 'rev-parse', 'developer')
        self.reach(False)
        titles = self.assert_each_stays('acme-data.git')
        self.reach(True)
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer'), before)
        self.assert_sent(before, titles)

    def test_each_command_the_remote_declines(self):
        """The remote declines the push: the same, with the first line it said and no other."""
        before = git(self.own_origin, 'rev-parse', 'developer')
        self.accept(False)
        titles = self.assert_each_stays('failed (not today)')
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer'), before)
        self.accept(True)
        self.assert_sent(before, titles)

    def test_the_next_transition_sends_the_one_waiting_first(self):
        """A start alone waits, for each failure: the next command pushes it, then its own."""
        for number, (stop, resume, why) in enumerate((
            (lambda: self.reach(False), lambda: self.reach(True), 'acme-data.git'),
            (lambda: self.accept(False), lambda: self.accept(True), 'not today'),
        )):  # fmt: skip
            before = git(self.own_origin, 'rev-parse', 'developer')
            for name in (f'one-{number}', f'two-{number}'):
                self.by_hand(name)
            self.save('docs: two requests')
            git(self.own, 'push', '-q', 'origin', 'developer')
            stop()
            first, second = (f'chore(requests): start {kind}-{number}' for kind in ('one', 'two'))
            left = self.assert_kept(('start', f'one-{number}'), first, why)
            resume()
            out = self.ok('start', f'two-{number}', profile=self.own_profile)
            self.assertIn(f'pushed: {first} {left[:12]}', out)
            self.assertEqual(self.subjects(before), ['docs: two requests', first, second])

    def test_an_open_that_resets_the_steps(self):
        """An open whose branch lacks the commit of a step done, the remote away: the steps put back in a commit that
        stays local, the path there."""
        profile = self.profile_of('steps.json', steps={'statuses': ['to-do', 'doing', 'done'], 'unit': 'stage',
                                                       'merge': '/merge', 'stepless': ['fix']})  # fmt: skip
        self.ok('start', 'sample', profile=profile)
        self.index_in('set', 'request:sample', 'steps=[{"id": "s1", "status": "done", "sha": [{"name": "billing-api", '
                                               f'"sha": "{"a" * 40}"}}]}}]')  # fmt: skip
        self.save('chore: the steps')
        git(self.own, 'push', '-q', 'origin', 'developer')
        self.reach(False)
        self.assert_kept(('open', 'feat/sample', '--request', 'sample'), 'chore(requests): reset steps of sample',
                         'acme-data.git', profile=profile)  # fmt: skip
        self.assertTrue(os.path.isdir(self.path_of('sample')))

    def open_sample(self, dry_run=False, profile=None):
        """open feat/sample --request sample, new or already open: exit 0, no commit made in the data repository;
        returns (stdout, the attention lines of a push)."""
        head = git(self.own, 'rev-parse', 'HEAD')
        code, out, err = self.wb('open', 'feat/sample', '--request', 'sample', profile=profile or self.own_profile,
                                 dry_run=dry_run)  # fmt: skip
        self.assertEqual(code, 0, out + err)
        self.assertEqual(git(self.own, 'rev-parse', 'HEAD'), head)
        return out, [line for line in err.splitlines() if line.startswith('attention: the push of ')]

    def test_an_open_sends_what_waits(self):
        """A start the remote declined, then the push allowed: the open of a new path sends it, no commit of its own;
        the open of the same path, already open, sends a drop left the same way; nothing waiting: no line."""
        for title, words in (('chore(requests): start sample', ('start', 'sample')),
                             ('chore(requests): drop other', ('drop', 'other'))):  # fmt: skip
            self.accept(False)
            left = self.assert_kept(words, title, 'failed (not today)')
            self.accept(True)
            out, said = self.open_sample()
            self.assertIn(f'pushed: {title} {left[:12]}', out.splitlines())
            self.assertEqual(said, [])
            self.assertEqual(git(self.own_origin, 'rev-parse', 'developer'), left)
            self.assertEqual(out.splitlines()[-1], 'request: acme-data/requests/doing/sample.md')
        out, said = self.open_sample()
        self.assertEqual((said, 'chore(requests)' in out), ([], False))

    def test_an_open_that_cannot_send(self):
        """A start waits and the remote is away, declines, the profile has no scanner, or origin has commits that are
        not here: one line, exit 0, the path open, nothing sent."""
        before = git(self.own_origin, 'rev-parse', 'developer')
        self.accept(False)
        self.assert_kept(('start', 'sample'), 'chore(requests): start sample', 'not today')
        tail = f'the next command that writes there sends it, or: git -C {self.own} push origin developer'

        def assert_unsent(why, end, profile=None):
            """The open says why on one line that ends with end, and nothing went."""
            out, said = self.open_sample(profile=profile)
            self.assertEqual(len(said), 1, said)
            self.assertIn(why, said[0])
            self.assertTrue(said[0].endswith(f'the commit stays local; {end}'), said[0])
            self.assertNotIn('pushed: chore', out)
            self.assertTrue(os.path.isdir(self.path_of('sample')))

        assert_unsent('failed (not today)', tail)
        self.accept(True)
        self.reach(False)
        assert_unsent('acme-data.git', tail)
        self.reach(True)
        assert_unsent('and none is given', 'the next command that writes there is refused until that is fixed',
                      profile=self.profile_of('bare.json', scanner=None))  # fmt: skip
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer'), before)
        self.elsewhere()
        there = git(self.own_origin, 'rev-parse', 'developer')
        assert_unsent('origin/developer has commits that are not here',
                      f'bring in what origin/developer has first (git -C {self.own} merge origin/developer), then the '
                      'next command that writes there sends it')  # fmt: skip
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer'), there)

    def test_an_open_names_the_commit_that_holds_it(self):
        """A transition that holds a key, then a commit made by hand on one: the line names it, nothing sent."""
        before = git(self.own_origin, 'rev-parse', 'developer')
        self.index_in('move', 'request:sample', 'doing')
        with open(os.path.join(self.own, 'requests', 'index.json'), encoding='utf-8') as handle:
            item = next(one for one in json.load(handle)['items'] if one['name'] == 'sample')
        *earlier, last = item.get('history') or [{'from': 'to-do', 'to': 'doing'}]
        self.edit_index(self.own, 'sample', history=[*earlier, {**last, 'accepted': 'order; key AKIA0000'}])
        left = self.save('chore(requests): start sample')
        _, said = self.open_sample()
        self.assertEqual(len(said), 1, said)
        self.assertIn(f'failed ({left[:12]} chore(requests): start sample: a secret in the commits that would leave',
                      said[0])  # fmt: skip
        self.assertTrue(said[0].endswith('the next command that writes there is refused until that is fixed'), said[0])
        note = self.note()
        _, said = self.open_sample()
        self.assertEqual(len(said), 1, said)
        self.assertIn(f'failed ({note[:12]} docs: a note: not a transition of the index): the commit stays local; the '
                      'next command that writes there sends it', said[0])  # fmt: skip
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer'), before)

    def test_a_dry_run_of_an_open_says_what_it_would_send(self):
        """A start waiting: named, nothing sent; on it a commit made by hand: nothing would go, that one named."""
        self.accept(False)
        left = self.assert_kept(('start', 'sample'), 'chore(requests): start sample', 'not today')
        self.accept(True)
        before = self.state()
        out, said = self.open_sample(dry_run=True)
        self.assertIn(f'dry-run: would scan and push: chore(requests): start sample {left[:12]}', out)
        self.assertEqual((said, self.state()), ([], before))
        note = self.note()
        before = self.state()
        out, said = self.open_sample(dry_run=True)
        self.assertIn(f'dry-run: would push nothing of acme-data: {note[:12]} docs: a note: not a transition', out)
        self.assertEqual((said, self.state()), ([], before))

    def test_an_open_that_sends_nothing(self):
        """An open with no request, and one with a data root inside the work repository: a commit waiting stays, no
        line."""
        self.accept(False)
        self.assert_kept(('start', 'sample'), 'chore(requests): start sample', 'not today')
        self.accept(True)
        before = self.state()
        self.ok('start', 'sample')
        there = git(self.origin, 'rev-parse', 'developer')
        self.commit(self.root, 'tax.txt', 'tax\n')
        for words, profile in ((('open', 'feat/plain'), self.own_profile),
                               (('open', 'feat/inside', '--request', 'sample'), self.profile)):  # fmt: skip
            code, out, err = self.wb(*words, profile=profile)
            self.assertEqual((code, 'the push of' in err), (0, False), out + err)
        self.assertEqual((self.state(), git(self.origin, 'rev-parse', 'developer')), (before, there))

    def test_behind_with_nothing_of_its_own(self):
        """origin holds a commit the branch lacks: brought in, the transition on top, pushed; a step command too."""
        before = git(self.own, 'rev-parse', 'HEAD')
        self.elsewhere()
        code, out, err = self.wb('start', 'sample', profile=self.own_profile)
        self.assertEqual((code, 'attention' in err), (0, False), out + err)
        self.assertEqual(self.subjects(before), ['moved elsewhere', 'chore(requests): start sample'])
        self.ok('index', 'set', 'sample', 'steps=[{"id": "s1", "status": "to-do"}]', profile=self.own_profile)
        before = git(self.own, 'rev-parse', 'HEAD')
        self.elsewhere(text='again\n')
        self.ok('index', 'set', 'sample', '--step', 's1', 'status=doing', profile=self.own_profile)
        self.assertEqual(self.subjects(before), ['moved elsewhere', 'chore(requests): step s1 of sample'])
        self.assertEqual(git(self.own, 'status', '--porcelain'), '')

    def test_behind_and_refused_changes_nothing(self):
        """origin has the request started meanwhile: the start is refused by what origin says, the branch left where it
        was."""
        self.assertEqual(helpers.index(self.other(), 'move', 'request:sample', 'doing').returncode, 0)
        self.elsewhere()
        self.refused('start', 'sample', said=['request:sample is in doing on origin/developer already'])

    def test_behind_with_a_file_in_the_way(self):
        """The commit of origin brings a file that is here, not committed: nothing brought in, the commit stays local,
        the file as it was."""
        self.elsewhere('notes.txt')
        self.write(os.path.join(self.own, 'notes.txt'), 'mine\n')
        self.assert_kept(('start', 'sample'), 'chore(requests): start sample',
                         'origin/developer has commits that are not here')  # fmt: skip
        with open(os.path.join(self.own, 'notes.txt'), encoding='utf-8') as handle:
            self.assertEqual(handle.read(), 'mine\n')

    def test_diverged(self):
        """A commit made by hand here and another one on origin: the transition stays on the one here, untouched; once
        a person merged, the next command sends all."""
        note = self.note()
        self.elsewhere()
        there = git(self.own_origin, 'rev-parse', 'developer')
        self.assert_kept(('start', 'sample'), 'chore(requests): start sample',
                         'origin/developer has commits that are not here')  # fmt: skip
        self.assertEqual(git(self.own, 'rev-parse', 'HEAD^'), note)
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer'), there)
        git(self.own, 'merge', '-q', '-m', 'chore: bring origin in', 'origin/developer')
        self.ok('drop', 'other', profile=self.own_profile)
        self.assertEqual(git(self.own, 'rev-parse', 'HEAD'), git(self.own_origin, 'rev-parse', 'developer'))
        self.assertEqual(git(self.own, 'rev-parse', 'HEAD^^^'), note)

    def test_moved_during_the_push_on_a_commit_made_by_hand(self):
        """origin moves right before the push, a commit made by hand under the transition: neither undone."""
        other = self.other()
        move = self.script('move.sh', f'git -C "{other}" commit -q --allow-empty -m "moved elsewhere"\n'
                                      f'git -C "{other}" push -q origin HEAD:refs/heads/developer')  # fmt: skip
        note = self.note()
        self.assert_kept(('start', 'sample'), 'chore(requests): start sample',
                         'origin/developer has commits that are not here',
                         profile=self.profile_of('move.json', test_points={'before_push': f'"{move}"'}))  # fmt: skip
        self.assertEqual(git(self.own, 'rev-parse', 'HEAD^'), note)

    def test_what_still_refuses(self):
        """The remote declining: a wrong status, an unknown name, the order, and the change of another session in the
        index refuse, with nothing changed."""
        self.ok('start', 'sample', profile=self.own_profile)
        self.accept(False)
        self.refused('start', 'sample', said=['request:sample is in doing'])
        self.refused('drop', 'none', said=['request:none cannot be dropped'])
        self.refused('start', 'other', said=['request:other'])
        self.edit_index(self.own, 'sample', note='mine')
        self.refused('drop', 'other', said=['requests/index.json has changes not committed'])

    def test_a_secret_waiting(self):
        """A key in a commit made by hand, the remote away: the transition stays on it, nothing sent; the remote back:
        the next one is refused naming that commit, undone, nothing pushed, the ones that waited still here."""
        note = self.note('AKIA0000\n')
        self.reach(False)
        self.assert_kept(('start', 'sample'), 'chore(requests): start sample', 'acme-data.git')
        self.reach(True)
        self.refused('drop', 'other', said=[f'{note[:12]} docs: a note: a secret in the commits that would leave'])

    def test_a_dry_run_changes_nothing(self):
        """The remote away or declining, and a commit waiting: a dry run reads the branch as it is here, exit 0."""
        self.accept(False)
        self.assert_kept(('start', 'sample'), 'chore(requests): start sample', 'not today')
        before = self.state()
        for words in (('drop', 'other'), ('start', 'other', '--start-anyway')):
            self.assertIn('dry-run: would commit ', self.ok(*words, profile=self.own_profile, dry_run=True))
            self.reach(False)
            self.assertIn('dry-run: would commit ', self.ok(*words, profile=self.own_profile, dry_run=True))
            self.reach(True)
            self.assertEqual(self.state(), before)

    def test_in_the_work_repository_it_is_undone(self):
        """A data root inside the work repository, the remote declining, then away: refused, nothing committed."""
        head = git(self.root, 'rev-parse', 'HEAD')
        for said in ('rolled back; nothing was pushed', 'could not fetch origin'):
            if said == 'could not fetch origin':
                os.rename(self.origin, f'{self.origin}.away')
            else:
                self.accept(False, self.origin)
            code, out, err = self.wb('start', 'sample')
            self.assertEqual(code, 1, out + err)
            self.assertIn(said, err)
            self.assertNotIn('stays local', err)
            self.assertEqual(git(self.root, 'rev-parse', 'HEAD'), head)
            self.assertEqual(git(self.root, 'status', '--porcelain'), '')

    def test_close_still_reads_the_remote(self):
        """close of a work whose remote cannot be read: refused, the path there, on both layouts."""
        for name, profile in (('inside', self.profile), ('own', self.own_profile)):
            self.ok('open', f'feat/{name}', profile=profile)
        os.rename(self.origin, f'{self.origin}.away')
        for name, profile in (('inside', self.profile), ('own', self.own_profile)):
            code, out, err = self.wb('close', name, profile=profile)
            self.assertEqual(code, 1, out + err)
            self.assertIn('origin could not be fetched: what the remote has is unknown (fatal: ', err)
            self.assertTrue(os.path.isdir(self.path_of(name)))


class ReposBaseTest(SafeCase):
    """open --repos knows the remote as the open of one repository does."""

    def setUp(self):
        """Two repositories of projects/ and the file listing them."""
        super().setUp()
        self.sources = {owner: self.repo(f'projects/{owner}/billing-api') for owner in ('acme', 'globex')}
        self.changes = {'repository': 'given', 'bases': ['../projects'], 'data_root': None, 'requests': None}

    def repos_file(self, *owners):
        """A --repos file of the owners given."""
        path = os.path.join(self.base, 'repos.json')
        self.write(path, json.dumps([f'../projects/{owner}/billing-api' for owner in owners]))
        return path

    def test_a_remote_away(self):
        """The remote of globex away, one repository and two: with local start each path opens, globex from its local
        base with the attention line; without it refused; a fix, which starts from main, refused: nothing created."""
        source, origin = self.sources['globex']
        os.rename(origin, f'{origin}.away')
        profile = self.flow_profile('several.json', fix_base='main', **self.changes)
        for owners in (('globex',), ('acme', 'globex')):
            file = self.repos_file(*owners)
            code, out, err = self.wb('open', BRANCH, '--repos', file, profile=profile)
            self.assertEqual((code, out), (1, ''), err)
            self.assertIn('cannot be read', err)
            code, out, err = self.wb('open', 'fix/rate', '--repos', file, '--local-start', profile=profile)
            self.assertEqual((code, out), (1, ''), err)
            self.assertIn(f'refused: {source}: could not fetch main from origin: a fix/ branch starts from the last '
                          'version of main of the remote', err)  # fmt: skip
            self.assertFalse(os.path.exists(self.works) and os.listdir(self.works))
        for number, owners in enumerate((('globex',), ('acme', 'globex'))):
            out = self.ok('open', f'feat/local-{number}', '--repos', self.repos_file(*owners), '--local-start',
                          profile=profile)  # fmt: skip
            self.assertEqual(out.count('attention: could not fetch developer from origin; the branch starts from the '
                                       'local developer'), 1)  # fmt: skip
            self.assertEqual(out.count('opened: '), len(owners))

    def test_a_stale_base(self):
        """acme still has origin/developer and a local developer, its remote no longer: opened from main, the base the
        flow names there, with the flow's attention; with a flow that names none, refused, nothing created."""
        source, origin = self.sources['acme']
        git(origin, 'update-ref', '-d', 'refs/heads/developer')
        self.assertNotEqual(git(source, 'rev-parse', 'refs/remotes/origin/developer'), '')
        file = self.repos_file('acme', 'globex')
        code, out, err = self.wb('open', BRANCH, '--repos', file, profile=self.flow_profile('none.json',
                                                                                          **self.changes))  # fmt: skip
        self.assertEqual((code, out), (1, ''), err)
        self.assertIn(f'refused: {source}: the base developer is not on origin ({origin}), the base of {BRANCH}: '
                      'create developer there first, or choose a branch of another type', err)  # fmt: skip
        self.assertFalse(os.path.exists(self.works))
        out = self.ok('open', BRANCH, '--repos', file, profile=self.flow_profile('main.json', fallback=True,
                                                                               **self.changes))  # fmt: skip
        self.assertEqual((out.count('base: main ('), out.count('base: developer (')), (1, 1))
        self.assertIn('attention: the flow is not adopted here yet', out)
        self.assertEqual([name for name in os.listdir(os.path.join(source, '.git')) if name.startswith('workbranch-')],
                         [])  # fmt: skip


class LostBaseTest(SafeCase):
    """A path whose record lost its base and that has a second local branch."""

    def setUp(self):
        """A work open, with the local branch side and a commit its hook did not push (the scanner failed meanwhile),
        then its base unset."""
        super().setUp()
        self.ok('open', BRANCH, session='s-1')
        self.path = self.path_of()
        self.script('scan.sh', 'exit 1')
        self.sha = self.commit(self.path, 'invoice.txt', 'total\n')
        self.script('scan.sh', 'exit 0')
        git(self.path, 'branch', 'side')
        git(self.path, 'config', '--local', '--unset', f'branch.{BRANCH}.base')

    def test_status_and_push(self):
        """status shows the path, its base and what depends on it as ?; push sends the commit."""
        out = self.ok('status', 'invoice-total')
        self.assertIn(f'invoice-total: {BRANCH} at {self.path}', out)
        self.assertIn('  base=?, ahead ?, not pushed 1, uncommitted 0, in its base: ?', out)
        listed = json.loads(self.ok('status', '--json'))
        self.assertEqual((listed[0]['base'], listed[0]['ahead'], listed[0]['in_base']), (None, None, None))
        self.assertIn(f'pushed: {BRANCH} {self.sha[:12]}', self.ok('push', 'invoice-total/billing-api'))
        self.assertEqual(self.on_remote(), self.sha)

    def test_close_and_discard_refuse(self):
        """close, discard and start-over refuse what they cannot judge, the path and its branch kept; so does merged,
        with no base to name."""
        before = self.on_remote()
        for words in (('close',), ('discard',), ('start-over',), ('merged', '--request', 'sample')):
            code, out, err = self.wb(words[0], 'invoice-total', *words[1:])
            self.assertEqual(code, 1, (words, out, err))
            self.assertIn('base', err)
            self.assertTrue(os.path.isdir(self.path))
        self.assertEqual(self.on_remote(), before)


class RunPlaceTest(SafeCase):
    """run on lines the place judge took for a way out, and on a find that wipes the path."""

    def test_null_device_and_config_reads_run(self):
        """/dev/null as an operand and a reading git config run in the path, the exit code passed through."""
        self.ok('open', BRANCH)
        self.ok('run', 'invoice-total', '--', 'cp', '/dev/null', 'empty.txt')
        self.assertTrue(os.path.isfile(os.path.join(self.path_of(), 'empty.txt')))
        self.assertIn('origin', self.ok('run', 'invoice-total', '--', 'git', 'config', '--list'))
        code, _, err = self.wb('run', 'invoice-total', '--', 'git', 'config', '--get', 'acme.none')
        self.assertEqual(code, 1, err)
        self.assertNotIn('refused', err)
        for words in (('config', 'user.name', 'x'), ('config', '--global', '--list')):
            code, _, err = self.wb('run', 'invoice-total', '--', 'git', *words)
            self.assertEqual(code, 1, words)
            self.assertIn('git reaches a remote system or acts outside the work branch path', err)

    def test_a_find_that_wipes_the_path(self):
        """find -delete of the whole path is refused as rm -rf . is, nothing run; a narrowed one runs."""
        self.ok('open', BRANCH)
        path = self.path_of()
        self.write(os.path.join(path, 'build', 'app.pyc'), 'x\n')
        for words in (('.', '-delete'), ('-delete',), ('.', '-exec', 'rm', '-rf', '{}', '+')):
            code, _, err = self.wb('run', 'invoice-total', '--', 'find', *words)
            self.assertEqual(code, 1, words)
            self.assertIn(f'find deletes or moves the .git of {path}, with its hooks', err)
            self.assertTrue(os.path.isfile(os.path.join(path, 'build', 'app.pyc')))
        self.ok('run', 'invoice-total', '--', 'find', '.', '-name', '*.pyc', '-delete')
        self.assertFalse(os.path.exists(os.path.join(path, 'build', 'app.pyc')))
        self.ok('run', 'invoice-total', '--', 'find', 'build', '-delete')
        self.assertFalse(os.path.exists(os.path.join(path, 'build')))


class EmptyWorkTest(SafeCase):
    """close and discard of a work folder that holds no work branch path."""

    def test_an_empty_work_goes(self):
        """An empty folder and one with only the component's .request: removed, exit 0, before_close not run; a dry
        run removes nothing."""
        point = self.script('before.sh', 'echo before_close ran')
        profile = self.write_profile('points.json', points={'before_close': [point]})
        for command, word in (('close', 'closed'), ('discard', 'discarded')):
            for held in ((), ('.request',)):
                folder = os.path.join(self.works, 'late')
                os.makedirs(folder)
                for name in held:
                    self.write(os.path.join(folder, name), 'data/requests/doing/gone.md\n')
                out = self.ok(command, 'late', profile=profile, dry_run=True)
                self.assertIn(f'dry-run: would remove {folder}', out)
                self.assertTrue(os.path.isdir(folder))
                out = self.ok(command, 'late', profile=profile)
                self.assertIn(f'{word}: late', out)
                self.assertNotIn('before_close ran', out)
                self.assertFalse(os.path.exists(folder))

    def test_a_file_of_the_person_is_kept(self):
        """Any other entry: refused naming it, with no work_files too; one work_files names goes; a link in the place
        of the folder is refused, what it points at untouched."""
        folder = os.path.join(self.works, 'late')
        globs = self.write_profile('globs.json', work_files=['*.log'])
        self.write(os.path.join(folder, 'notes.txt'), 'mine\n')
        for command in ('close', 'discard'):
            for profile in (self.profile, globs):
                code, _, err = self.wb(command, 'late', profile=profile)
                self.assertEqual(code, 1, err)
                self.assertIn('  - notes.txt', err)
                self.assertTrue(os.path.isfile(os.path.join(folder, 'notes.txt')))
        os.rename(os.path.join(folder, 'notes.txt'), os.path.join(folder, 'run.log'))
        self.ok('close', 'late', profile=globs)
        self.assertFalse(os.path.exists(folder))
        elsewhere = os.path.join(self.base, 'elsewhere')
        os.makedirs(elsewhere)
        os.symlink(elsewhere, folder)
        for command in ('close', 'discard'):
            code, _, err = self.wb(command, 'late')
            self.assertEqual(code, 1, err)
            self.assertIn('is a link, not a work folder', err)
        self.assertTrue(os.path.islink(folder) and os.path.isdir(elsewhere))


class AgentTest(SafeCase):
    """The agent's line of a commit and the owner of a path."""

    VARIABLE = 'BILLING_API_TEST_AGENT'

    def test_agent_env(self):
        """agent_env: the variable set, no session: the line last after a blank one, in a transition, a step record
        and merged in a work branch; not set or empty, a session given: no line."""
        done = helpers.index(self.data, 'set', 'request:sample',
                             'steps=[{"id": "s1", "status": "to-do"}, {"id": "s2", "status": "to-do"}]')  # fmt: skip
        self.assertEqual(done.returncode, 0, done.stderr)
        git(self.root, 'commit', '-q', '-am', 'chore: the steps')
        git(self.root, 'push', '-q', 'origin', 'developer')
        words = {'statuses': ['to-do', 'doing', 'done'], 'unit': 'stage', 'merge': '/merge', 'stepless': []}
        profile = self.write_profile('agent.json', agent_env=self.VARIABLE, steps=words)
        agent, person = {**os.environ, self.VARIABLE: '1'}, {**os.environ, self.VARIABLE: ''}
        self.ok('start', 'sample', profile=profile, env=agent)
        message = git(self.origin, 'log', '-1', '--format=%B', 'developer')
        self.assertTrue(message.endswith(f'\n\n{MARKER}'), message)
        self.ok('open', 'feat/sample', '--request', 'sample', profile=profile, env=agent)
        path = self.path_of('sample')
        for command, step in (('start', 's1'), ('done', 's1'), ('start', 's2')):
            if command == 'done':
                self.commit(path, 'invoice.txt', 'total\n')
            out = self.ok('step', command, 'sample', profile=profile, env=agent)
            self.assertIn(f'chore(requests): step {step} of sample: ', out)
            self.assertTrue(git(path, 'log', '-1', '--format=%B').endswith(f'\n\n{MARKER}'))
        self.commit(path, 'tax.txt', 'tax\n')
        self.ok('step', 'done', 'sample', profile=profile, env=person, session='s-1')
        self.assertNotIn(MARKER, git(path, 'log', '-1', '--format=%B'))
        self.ok('merged', 'sample', profile=profile, env=agent)
        self.assertTrue(git(path, 'log', '-1', '--format=%B').endswith(f'\n\n{MARKER}'))
        self.ok('drop', 'other', profile=profile, env=person, session='s-1')
        self.assertNotIn(MARKER, git(self.origin, 'log', '-1', '--format=%B', 'developer'))
        code, _, err = self.wb('status', profile=self.write_profile('bad.json', agent_env=7))
        self.assertEqual(code, 2, err)

    def test_a_reopen_keeps_the_owner(self):
        """Reopened with no session, s-one stays; reopened by s-two, s-two."""
        self.ok('open', BRANCH, session='s-one')
        self.ok('open', BRANCH)
        self.assertIn('owner=s-one', self.ok('status', 'invoice-total'))
        self.ok('open', BRANCH, session='s-two')
        self.assertIn('owner=s-two', self.ok('status', 'invoice-total'))


class DropReadmeTest(SafeCase):
    """A drop that enters the archive writes its README, as an archive does."""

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
        transition accepts it and pushes it first."""
        before = git(self.origin, 'rev-parse', 'developer')
        self.ok('drop', 'other', '--reason', 'replaced')
        self.assertEqual(git(self.origin, 'rev-parse', 'developer^'), before)
        names = git(self.origin, 'show', '--name-only', '--no-renames', '--format=', 'developer').splitlines()
        self.assertIn('data/archive/README.md', names)
        self.assertIn('- archive/README.md written', git(self.origin, 'log', '-1', '--format=%b', 'developer'))
        git(self.origin, 'update-ref', 'refs/heads/developer', before)
        left = git(self.root, 'rev-parse', 'HEAD')
        self.assertIn(f'pushed: chore(requests): drop other {left[:12]}', self.ok('start', 'sample'))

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
        file = os.path.join(self.root, given)
        os.makedirs(os.path.dirname(file), exist_ok=True)
        with open(file, 'wb') as handle:
            handle.write(self.TEXT)
        git(self.root, 'add', '-A')
        git(self.root, 'commit', '-q', '-m', 'docs: the text of the archive')
        git(self.root, 'push', '-q', 'origin', 'developer')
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
        profile = self.write_profile('absolute.json', archive_readme=os.path.join(self.root, 'texts/archive.md'))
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
        self.ok('start', 'sample', profile=profile)


class AnswersTest(SafeCase):
    """The exit codes and what each answer names."""

    def test_a_data_root_in_no_repository(self):
        """start, drop and archive on a data root that is no git repository: exit 1, naming it, the dry run too."""
        plain = os.path.join(self.base, 'acme-plain')
        os.makedirs(plain)
        self.add_requests(plain)
        profile = self.write_profile('plain.json', data_root={'in': 'own', 'repository': '../acme-plain', 'path': '.',
                                                              'branch': 'developer', 'remote': 'origin'})  # fmt: skip
        for words in (('start', 'sample'), ('drop', 'other'), ('archive',)):
            for dry_run in (False, True):
                code, _, err = self.wb(*words, profile=profile, dry_run=dry_run)
                self.assertEqual(code, 1, (words, err))
                self.assertTrue(err.startswith(f'refused: {plain} is not a git repository: '), err)
                self.assertTrue(err.strip().endswith('; nothing was changed'), err)

    def test_a_readme_is_no_request(self):
        """start README, with or without .md: exit 2."""
        for name in ('README', 'README.md', 'request:README'):
            code, _, err = self.wb('start', name)
            self.assertEqual(code, 2, err)
            self.assertIn('a request is given by its name, never README', err)

    def test_a_remote_away_says_where_the_commit_stays(self):
        """push, and the push of the hook after a commit, with the remote away: the branch that stays and how to push
        it again."""
        self.ok('open', BRANCH)
        path = self.path_of()
        os.rename(self.origin, f'{self.origin}.away')
        self.commit(path, 'invoice.txt', 'total\n')
        code, _, err = self.wb('push', 'invoice-total')
        self.assertEqual(code, 1)
        self.assertIn('the remote origin cannot be read: nothing pushed', err)
        self.assertIn(f'NOT pushed: {BRANCH} stays only in this path', err)
        self.assertIn(f'git -C {path} push origin HEAD:refs/heads/{BRANCH}', err)

    def test_merged_names_the_path_and_the_work(self):
        """merged refused for a change not committed names the path; for a sha the base lacks, on a data root of its
        own, the work."""
        self.ok('start', 'sample')
        self.ok('open', 'feat/sample', '--request', 'sample')
        path = self.path_of('sample')
        self.write(os.path.join(path, 'draft.txt'), 'x\n')
        code, _, err = self.wb('merged', 'sample')
        self.assertEqual(code, 1)
        self.assertIn(f'{path} has changes not committed', err)
        os.remove(os.path.join(path, 'draft.txt'))
        code, _, err = self.wb('merged', 'sample', '--request', 'nope')
        self.assertEqual(code, 1)
        self.assertIn(f'request:nope in {path}: ', err)
        index = os.path.join(path, 'data', 'requests', 'index.json')
        os.rename(index, os.path.join(self.base, 'index.json'))
        code, _, err = self.wb('merged', 'sample')
        self.assertEqual(code, 1)
        self.assertIn(f'{path} has no index of requests/ (requests/index.json): nothing to move', err)
        os.rename(os.path.join(self.base, 'index.json'), index)
        sha = self.commit(path, 'invoice.txt', 'total\n')
        own = os.path.join(self.base, 'acme-data')
        git(self.base, 'init', '-q', '-b', 'main', own)
        self.add_requests(own)
        git(own, 'add', '-A')
        git(own, 'commit', '-q', '-m', 'chore: the requests')
        profile = self.write_profile('own.json', data_root={'in': 'own', 'repository': '../acme-data', 'path': '.',
                                                            'branch': 'main', 'remote': None})  # fmt: skip
        code, _, err = self.wb('merged', 'sample', '--request', 'sample', '--sha', sha, profile=profile)
        self.assertEqual(code, 1)
        self.assertIn(f'the work sample ({path}): developer does not hold {sha[:12]} yet: ', err)


class MarkerTest(helpers.RepoCase):
    """The agent's line as the tests above write it is the package's own."""

    def test_the_marker(self):
        """MARKER is transition.MARKER."""
        self.assertEqual(MARKER, transition.MARKER)
