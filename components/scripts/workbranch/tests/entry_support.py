"""What the tests of the entry (test_entry_*.py, test_entry_safe_*.py) and of the moves (test_moves.py) share: the
entry's path, the profile's defaults, the base classes that build, from the repositories helpers.RepoCase lends, a
root repository with its data root and a profile for each test (EntryCase; OwnRoot, SafeCase and OwnCase over it),
and the checks several of them make. It holds no test, and its name does not start with test_, so discovery never
takes it for tests. Invented data only (billing-api)."""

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
