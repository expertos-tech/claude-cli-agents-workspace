"""Tests of the command line on what may lose, publish or hide the work of somebody: a discard whose request cannot go
back, the changes of another session, two commits in one push, a base the remote lacks, commits made by hand in a data
root of its own, a record that lost its base, and what the answers name. Invented data only (billing-api)."""

import json
import os

import helpers
from helpers import git
from test_entry import BRANCH, STATUSES, EntryCase, OwnRoot, assert_left_alone, stays_line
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

    def with_work(self):
        """sample started and a work linking it, for merged and discard; shipped in main, for archive; late delivered
        with a step left, for repair; all pushed. Returns the profile."""
        profile = self.profile_of('steps.json', steps={'statuses': ['to-do', 'doing', 'done'], 'unit': 'stage',
                                                       'merge': '/merge', 'stepless': []})  # fmt: skip
        self.started('sample', profile=profile)
        self.ok('open', 'feat/sample', '--request', 'sample', profile=profile)
        self.by_hand('shipped')
        self.index_in('move', 'request:shipped', 'main')
        self.by_hand('late')
        self.index_in('set', 'request:late', 'steps=[{"id": "s1", "status": "done"}, {"id": "s2", "status": "to-do"}]')
        self.index_in('move', 'request:late', 'dev')
        self.save('chore: shipped and late')
        git(self.own, 'push', '-q', 'origin', 'developer')
        return profile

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


class PushScanTest(OwnCase):
    """Every transition commit pushed is scanned for secrets first with the profile's scanner, merged and the steps
    included: a scan that refuses undoes it, nothing pushed, the checkout as it was."""

    def test_each_pushed_commit_is_scanned_first(self):
        """A scanner that refuses every range: start, drop, archive, merged, repair, set steps= and a step each refused
        naming the scan, nothing pushed or changed."""
        profile = self.with_work()
        refusing = self.profile_of('refusing.json', scanner=[self.script('refuse.sh', 'echo "scan: refused"; exit 1')],
                                   steps={'statuses': ['to-do', 'doing', 'done'], 'unit': 'stage', 'merge': '/merge',
                                          'stepless': []})  # fmt: skip
        steps = 'steps=[{"id": "s1", "status": "to-do"}]'
        for words in (('start', 'other', '--start-anyway'), ('drop', 'other'), ('archive',), ('merged', 'sample'),
                      ('repair', 'late', '--reason', 'r'), ('index', 'set', 'sample', steps), None,
                      ('index', 'set', 'sample', '--step', 's1', 'status=doing')):  # fmt: skip
            if words is None:
                self.ok('index', 'set', 'sample', steps, profile=profile)
                continue
            with self.subTest(words=words):
                before = self.state()
                code, out, err = self.wb(*words, profile=refusing)
                self.assertEqual(code, 1, out + err)
                self.assertIn('a secret in the commits that would leave', err)
                self.assertIn('scan: refused', err)
                self.assertIn('nothing was committed or pushed', err)
                self.assertEqual(self.state(), before)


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
    """Commits a person made in the data repository and did not push: no transition pushes them, nor sits on them; each
    is made on origin's branch as it is, and the checkout stays as it was, one attention line naming the commits."""

    def assert_alone(self, words, title, profile=None):
        """A note committed by hand, then the command: exit 0, the transition alone on origin's developer, the note
        never pushed, the checkout on the note, the attention line said."""
        before = git(self.own_origin, 'rev-parse', 'developer')
        note = self.note(f'before {title}\n')
        code, out, err = self.wb(*words, profile=profile or self.own_profile)
        self.assertEqual(code, 0, out + err)
        assert_left_alone(self, self.own, self.own_origin, note, before, title, err)
        self.assertNotIn('with a commit it sits on', out)
        self.assertNotIn('notes.txt', git(self.own_origin, 'ls-tree', '-r', '--name-only', 'developer'))

    def test_no_transition_pushes_them(self):
        """start, open --request, merged, repair, drop and archive, each with one commit made by hand ahead."""
        profile = self.with_work()
        self.by_hand('tax')
        self.by_hand('gone')
        self.save('chore: tax and gone')
        git(self.own, 'push', '-q', 'origin', 'developer')
        self.assert_alone(('start', 'tax'), 'chore(requests): start tax', profile)
        opened = ('open', 'feat/other', '--request', 'other', '--start-anyway')
        self.assert_alone(opened, 'chore(requests): start other', profile)
        self.assert_alone(('merged', 'sample'), 'chore(requests): merged sample into developer', profile)
        self.assert_alone(('repair', 'late', '--reason', 's2 left'), 'chore(requests): repair late', profile)
        self.assert_alone(('drop', 'gone'), 'chore(requests): drop gone', profile)
        self.assert_alone(('archive',), 'chore(archive): archive 2 requests and 0 plans', profile)

    def test_a_step_command_never_pushes_them_either(self):
        """An index command that changes the steps: the same."""
        self.index_in('set', 'request:sample', 'steps=[{"id": "s1", "status": "to-do"}]')
        self.save('chore: the steps')
        git(self.own, 'push', '-q', 'origin', 'developer')
        self.started('sample', profile=self.own_profile)
        self.assert_alone(('index', 'set', 'sample', '--step', 's1', 'status=doing'),
                          'chore(requests): step s1 of sample')  # fmt: skip
        self.assert_alone(('index', 'set', 'sample', 'steps=[{"id": "s1", "status": "doing"}, {"id": "s2", '
                           '"status": "to-do"}]'), 'chore(requests): steps of sample')  # fmt: skip

    def test_an_item_of_a_local_commit_alone_is_refused(self):
        """A request committed here and never pushed: origin's branch lacks it, so a start and a drop of it are
        refused naming that branch, nothing changed, nothing pushed; a start and an open --request name the push, the
        open before any path opens."""
        self.by_hand('invoice-total')
        self.save('docs: a request')
        for words in (('start', 'invoice-total'), ('drop', 'invoice-total')):
            with self.subTest(words=words):
                err = self.refused(*words, said=['request:invoice-total', 'origin/developer'])
                self.assertNotIn('pushed: ', err)
        said = (
            f'request:invoice-total is in the checkout of {self.own} only, not on origin/developer (a commit not '
            f'pushed): push it first (git -C {self.own} push origin developer), then run it again'
        )
        self.refused('start', 'invoice-total', said=[f'{said}; nothing was changed'])
        before = self.state()
        code, out, err = self.wb('open', 'feat/invoice-total', '--request', 'invoice-total', profile=self.own_profile)
        self.assertEqual(code, 1, out + err)
        self.assertIn(f'{said}; nothing was created', err)
        self.assertFalse(os.path.exists(os.path.join(self.works, 'invoice-total')))
        self.assertEqual(self.on_remote('feat/invoice-total'), '')
        self.assertEqual(self.state(), before)

    def test_nothing_to_move(self):
        """Nothing to archive, or a merge recorded already, with a commit made by hand ahead: exit 0, nothing pushed,
        no attention line, the checkout as it was."""
        self.started('sample', profile=self.own_profile)
        self.ok('open', 'feat/sample', '--request', 'sample', profile=self.own_profile)
        self.ok('merged', 'sample', profile=self.own_profile)
        self.note()
        before = self.state()
        for words in (('archive',), ('merged', 'sample')):
            code, out, err = self.wb(*words, profile=self.own_profile)
            self.assertEqual(code, 0, out + err)
            self.assertNotIn('attention: ', err)
            self.assertEqual(self.state(), before)

    def test_a_secret_in_one_of_them_is_never_read(self):
        """A key in the commit made by hand: it never leaves, so it refuses nothing; the start goes alone."""
        before = git(self.own_origin, 'rev-parse', 'developer')
        note = self.note('AKIA0000\n')
        code, out, err = self.wb('start', 'sample', profile=self.own_profile)
        self.assertEqual(code, 0, out + err)
        assert_left_alone(self, self.own, self.own_origin, note, before, 'chore(requests): start sample', err)
        self.assertNotIn('AKIA', git(self.own_origin, 'log', '-p', 'developer'))

    def test_the_refusal_of_the_operation_is_the_one_said(self):
        """An unknown name and a promoted plan: their own refusals, no word of the commits made by hand."""
        self.write(os.path.join(self.own, 'plans', 'planning', 'p.md'), '# p\n')
        self.index_in('add', 'plan', 'p')
        self.index_in('move', 'plan:p', 'promoted')
        self.save('docs: a plan')
        git(self.own, 'push', '-q', 'origin', 'developer')
        self.note()
        for words, said in ((('drop', 'none'), 'request:none cannot be dropped'),
                            (('drop', 'plan:p'), 'plan:p is promoted')):  # fmt: skip
            err = self.refused(*words, said=[said])
            self.assertNotIn('not a transition', err)
            self.assertNotIn('holds commits its remote lacks', err)


class FailedPushTest(OwnCase):
    """A data root of its own: every transition is pushed from a temporary clone of its remote, so a remote that cannot
    be read, or that declines the push, refuses the command and nothing changes; no commit stays waiting. Inside the
    work repository the move is a commit of the work branch, refused the same way."""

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

    def local_state(self):
        """HEAD, the status and the text of every file of the data repository (its origin not read: it may be away)."""
        files = {}
        for folder, dirs, names in os.walk(self.own):
            dirs[:] = [d for d in dirs if d != '.git']
            for name in names:
                with open(os.path.join(folder, name), encoding='utf-8') as handle:
                    files[os.path.join(folder, name)] = handle.read()
        return git(self.own, 'rev-parse', 'HEAD'), git(self.own, 'status', '--porcelain'), files

    def assert_each_refuses(self, profile, said):
        """start, drop, archive, merged, discard and repair: each exit 1 with said, the data repository as it was, the
        work still there, no temporary clone left."""
        for words in (('start', 'other', '--start-anyway'), ('drop', 'other'), ('archive',), ('merged', 'sample'),
                      ('discard', 'sample'), ('repair', 'late', '--reason', 'a step left')):  # fmt: skip
            with self.subTest(words=words):
                before = self.local_state()
                code, out, err = self.wb(*words, profile=profile)
                self.assertEqual(code, 1, out + err)
                self.assertIn(said, err)
                self.assertEqual(self.local_state(), before)
                self.assertNotIn('the commit stays local', err)
                self.assertTrue(os.path.isdir(self.path_of('sample')))
                self.assertEqual([n for n in os.listdir(os.path.join(self.own, '.git'))
                                  if n.startswith('workbranch-moves.')], [])  # fmt: skip

    def test_each_command_with_the_remote_away(self):
        """The remote cannot be read: every transition refused before anything is made."""
        profile = self.with_work()
        there = git(self.own_origin, 'rev-parse', 'developer')
        self.reach(False)
        try:
            self.assert_each_refuses(profile, 'could not fetch origin/developer of')
        finally:
            self.reach(True)
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer'), there)

    def test_each_command_the_remote_declines(self):
        """The remote declines the push: refused with what it said, rolled back, nothing pushed; taken again, the
        same command goes."""
        profile = self.with_work()
        there = git(self.own_origin, 'rev-parse', 'developer')
        self.accept(False)
        self.assert_each_refuses(profile, 'was refused (not today): rolled back; nothing was pushed')
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer'), there)
        self.accept(True)
        self.ok('drop', 'other', profile=profile)
        self.assertEqual(self.own_status('other'), 'dropped')

    def test_a_refused_push_still_says_what_was_made(self):
        """The remote declining the push of a drop --by and of an archive: exit 1, nothing pushed, and what the
        operation made before it was undone still said: the item dropped and the references moved to the substitute,
        the items archived."""
        profile = self.with_work()
        self.by_hand('gone')
        self.index_in('set', 'request:other', 'after={"gone": "required"}')
        self.save('chore: gone')
        git(self.own, 'push', '-q', 'origin', 'developer')
        self.accept(False)
        code, out, err = self.wb('drop', 'gone', '--by', 'sample', profile=profile)
        self.assertEqual(code, 1, out + err)
        self.assertIn('was refused (not today): rolled back; nothing was pushed', err)
        self.assertRegex(out, r'(moved|dropped): request:gone to-do -> dropped')
        self.assertIn('moved: request:other after gone -> sample', out)
        code, out, err = self.wb('archive', profile=profile)
        self.assertEqual(code, 1, out + err)
        self.assertRegex(out, r'moved: request:shipped main -> archived')
        self.assertEqual(self.own_status('gone'), 'to-do')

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
        """The commit of origin brings a file that is here, not committed, with other bytes: the transition pushed
        on top of origin; the checkout stays as it was, the file as it was, one attention line naming it."""
        self.elsewhere('notes.txt')
        self.write(os.path.join(self.own, 'notes.txt'), 'mine\n')
        head = git(self.own, 'rev-parse', 'HEAD')
        code, out, err = self.wb('start', 'sample', profile=self.own_profile)
        self.assertEqual(code, 0, out + err)
        self.assertEqual(self.own_status('sample'), 'doing')
        self.assertEqual(git(self.own, 'rev-parse', 'HEAD'), head)
        self.assertIn(stays_line(self.own, left='notes.txt'), err)
        with open(os.path.join(self.own, 'notes.txt'), encoding='utf-8') as handle:
            self.assertEqual(handle.read(), 'mine\n')

    def test_diverged(self):
        """A commit made by hand here and another one on origin: the transition pushed on origin's; the checkout
        stays on its own commit, one attention line naming the commits."""
        note = self.note()
        self.elsewhere()
        there = git(self.own_origin, 'rev-parse', 'developer')
        code, out, err = self.wb('drop', 'other', profile=self.own_profile)
        self.assertEqual(code, 0, out + err)
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer^'), there)
        self.assertEqual(git(self.own, 'rev-parse', 'HEAD'), note)
        self.assertIn(stays_line(self.own), err)

    def test_what_still_refuses(self):
        """The remote declining: a wrong status, an unknown name and the order refuse, with nothing changed; the change
        of another session in the index refuses nothing: the drop is refused by the remote alone, the change on disk
        as it was."""
        self.started('sample', profile=self.own_profile)
        self.accept(False)
        self.refused('start', 'sample', said=['request:sample is in doing'])
        self.refused('drop', 'none', said=['request:none cannot be dropped'])
        self.refused('start', 'other', said=['request:other'])
        self.edit_index(self.own, 'sample', note='mine')
        err = self.refused('drop', 'other', said=['was refused (not today): rolled back; nothing was pushed'])
        self.assertNotIn('has changes not committed', err)

    def test_a_dry_run_changes_nothing(self):
        """--dry-run reads the checkout as it is, no clone, exit 0, whether the remote is there or away."""
        before = self.state()
        for words in (('drop', 'other'), ('start', 'other', '--start-anyway')):
            self.assertIn('dry-run: would commit ', self.ok(*words, profile=self.own_profile, dry_run=True))
            self.reach(False)
            self.assertIn('dry-run: would commit ', self.ok(*words, profile=self.own_profile, dry_run=True))
            self.reach(True)
            self.assertEqual(self.state(), before)

    def test_in_the_work_repository_it_is_refused(self):
        """A data root inside the work repository, the remote declining, then away: the open of the request refused,
        nothing on the root or its base, no path left."""
        head, there = git(self.root, 'rev-parse', 'HEAD'), git(self.origin, 'rev-parse', 'developer')
        for away in (False, True):
            if away:
                self.accept(True, self.origin)
                os.rename(self.origin, f'{self.origin}.away')
            else:
                self.accept(False, self.origin)
            code, out, err = self.wb('open', 'feat/sample', '--request', 'sample')
            self.assertNotEqual(code, 0, out + err)
            self.assertNotIn('stays local', err)
            self.assertEqual(git(self.root, 'rev-parse', 'HEAD'), head)
            self.assertEqual(git(self.root, 'status', '--porcelain'), '')
            self.assertFalse(os.path.isdir(os.path.join(self.works, 'sample')), err)
        os.rename(f'{self.origin}.away', self.origin)
        self.assertEqual(git(self.origin, 'rev-parse', 'developer'), there)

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
        self.ok('open', 'feat/sample', '--request', 'sample', profile=profile, env=agent)
        path = self.path_of('sample')
        message = git(path, 'log', '-1', '--format=%B')
        self.assertTrue(message.startswith('chore(requests): start sample'), message)
        self.assertTrue(message.endswith(f'\n\n{MARKER}'), message)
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
        self.assertNotIn(MARKER, git(self.origin, 'log', '-1', '--format=%B', 'docs/drop-other'))
        code, _, err = self.wb('status', profile=self.write_profile('bad.json', agent_env=7))
        self.assertEqual(code, 2, err)

    def test_a_reopen_keeps_the_owner(self):
        """Reopened with no session, s-one stays; reopened by s-two, s-two."""
        self.ok('open', BRANCH, session='s-one')
        self.ok('open', BRANCH)
        self.assertIn('owner=s-one', self.ok('status', 'invoice-total'))
        self.ok('open', BRANCH, session='s-two')
        self.assertIn('owner=s-two', self.ok('status', 'invoice-total'))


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


class AnswersTest(SafeCase):
    """The exit codes and what each answer names."""

    def test_a_data_root_in_no_repository(self):
        """start, drop, archive and open --request on a data root that is no git repository: exit 1, naming it, the
        dry run too; open refuses before any path opens: no clone, no branch pushed."""
        plain = os.path.join(self.base, 'acme-plain')
        os.makedirs(plain)
        self.add_requests(plain)
        profile = self.write_profile('plain.json', data_root={'in': 'own', 'repository': '../acme-plain', 'path': '.',
                                                              'branch': 'developer', 'remote': 'origin'})  # fmt: skip
        for words in (('start', 'sample'), ('drop', 'other'), ('archive',), ('open', 'feat/sample', '--request',
                                                                            'sample')):  # fmt: skip
            for dry_run in (False, True):
                code, out, err = self.wb(*words, profile=profile, dry_run=dry_run)
                self.assertEqual(code, 1, (words, err))
                self.assertTrue(err.startswith(f'refused: {plain} is not a git repo: the request cannot move ('), err)
                self.assertTrue(err.strip().endswith('; nothing was changed'), err)
                self.assertEqual(out, '')
                self.assertFalse(os.path.exists(os.path.join(self.works, 'sample')))
                self.assertEqual(self.on_remote('feat/sample'), '')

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
        self.started('sample')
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
