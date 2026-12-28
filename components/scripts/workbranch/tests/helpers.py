"""Fixtures of the work branch tests: the package imported from the copy test-workbranch.sh made in a temporary
folder, the programs the libraries are given as paths, and throwaway repositories with a bare origin. Invented data
only (billing-api).

The programs are the stand-ins of standins/, or, when test-workbranch.sh runs with --real (WORKBRANCH_PROGRAMS=real),
the real components of this folder: the flow through the launcher the runner bound to fixtures/flow-table.json
(WORKBRANCH_GIT_FLOW), ./shell-line/, ./run-record/ and ./index/ with its driver library. Either way the index program
is given the configuration fixtures/index-config.json (INDEX_ARGS).

The repositories of repo() and enclosing() are built once per process and kind, and marked by ./repo-marks/ (Kept):
each test gets them renamed into its own folder, at the paths it always had, and when it ends they are put back and
brought back to their mark by git, whatever the test did to them; with no ./repo-marks/ beside this component (a copy
of it alone), each test builds them in its own folder."""

import atexit
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
# The components' folder: the one above ./workbranch/, where the real components are.
COMPONENTS = os.path.dirname(os.path.dirname(HERE))
FIXTURES = os.path.join(HERE, 'fixtures')
# The configuration of the index (its kinds, statuses and layout), given to the index program before each command.
INDEX_CONFIG = os.path.join(FIXTURES, 'index-config.json')
INDEX_ARGS = ('--config', INDEX_CONFIG)
# The programs the libraries are given as paths (never found by the libraries themselves): stand-ins written for the
# tests, each answering what the package asks of it (its docstring), or the real components (--real).
STANDINS = os.path.join(HERE, 'standins')
REAL = os.environ.get('WORKBRANCH_PROGRAMS') == 'real'
if REAL:
    GIT_FLOW = os.environ['WORKBRANCH_GIT_FLOW']
    GUARD_BASH = os.path.join(COMPONENTS, 'shell-line', 'shell-line.py')
    RUN_RECORD = os.path.join(COMPONENTS, 'run-record', 'run-record.py')
    INDEX_PY = os.path.join(COMPONENTS, 'index', 'index.py')
    INDEX_DRIVER_LIB = os.path.join(COMPONENTS, 'index', 'index-driver.sh')
else:
    GIT_FLOW = os.path.join(STANDINS, 'git_flow.py')
    GUARD_BASH = os.path.join(STANDINS, 'bash_guard.py')
    RUN_RECORD = os.path.join(STANDINS, 'run_record.py')
    INDEX_PY = os.path.join(STANDINS, 'index_store.py')
    INDEX_DRIVER_LIB = os.path.join(STANDINS, 'index_driver.sh')
INDEX_DRIVER_NAME = 'json-index'
# The folder holding the package: the copy test-workbranch.sh made, or the folder above the package.
LIB = os.environ.get('WORKBRANCH_LIB') or os.path.dirname(os.path.dirname(HERE))
if LIB not in sys.path:
    sys.path.insert(0, LIB)
# repo-marks, which keeps the repositories of the tests (Kept), imported from the components' folder; a copy of this
# component alone, with no repo-marks beside it, builds them in each test's folder as they are (lent).
MARKS = os.path.join(COMPONENTS, 'repo-marks')
if os.path.isfile(os.path.join(MARKS, 'marks.py')) and MARKS not in sys.path:
    sys.path.insert(0, MARKS)
try:
    import marks  # noqa: E402
except ImportError:
    marks = None

ENV = {
    'GIT_AUTHOR_NAME': 'Test',
    'GIT_AUTHOR_EMAIL': 'test@example.com',
    'GIT_COMMITTER_NAME': 'Test',
    'GIT_COMMITTER_EMAIL': 'test@example.com',
    'GIT_CONFIG_GLOBAL': os.devnull,
    'GIT_CONFIG_NOSYSTEM': '1',
    'GIT_TERMINAL_PROMPT': '0',
}
os.environ.update(ENV)


def scratch(holder):
    """The folder the tests write their throwaway folders in: TMPDIR, required, with no fallback, an existing folder
    outside holder (the folder of these tests' code). Anything else stops the run with exit 2, naming TMPDIR."""
    given = os.environ.get('TMPDIR', '')
    if not given or not os.path.isdir(given):
        print(f'usage: TMPDIR={given}: set it to an existing folder outside {holder} (no fallback)', file=sys.stderr)
        sys.exit(2)
    real = os.path.realpath(given)
    if (real + os.sep).startswith(os.path.realpath(holder) + os.sep):
        print(f'usage: TMPDIR={given}: inside {holder}', file=sys.stderr)
        sys.exit(2)
    tempfile.tempdir = real
    return real


# Every throwaway folder in TMPDIR, which the runner gives (test-workbranch.sh --tmp), never elsewhere. git never walks
# up out of it: a git command in a folder of the tests that is no repository fails ("not a git repository") instead of
# reaching the repository holding TMPDIR. Absolute and real, as git compares it with the real current folder; added to
# the ceilings the runner set, which stop git above TMPDIR too, never in their place.
CEILING = scratch(COMPONENTS)
os.environ['GIT_CEILING_DIRECTORIES'] = ':'.join(
    [CEILING] + [p for p in os.environ.get('GIT_CEILING_DIRECTORIES', '').split(':') if p and p != CEILING]
)
for name in ('CLAUDECODE', 'CLAUDE_CODE_SESSION_ID', 'CLAUDE_PROJECT_DIR'):
    os.environ.pop(name, None)


def git(path, *args, check=True):
    """Runs git -C <path> <args> and returns its stdout, stripped; a failure raises with git's message."""
    done = subprocess.run(['git', '-C', path, *args], capture_output=True, text=True, check=False)
    if check and done.returncode != 0:
        raise AssertionError(f'git {" ".join(args)}: {done.stderr.strip()}')
    return done.stdout.strip()


class Kept:
    """Repositories built once per process under a folder of their own (<pairs>/<n>/world) by build(world), marked
    there by repo-marks, and lent to one test at a time: placed renames them into the test's folder at the same relative
    paths (leaves), returned renames them back and brings them back to their mark by git."""

    folder = None
    worlds = {}

    def __init__(self, build, leaves):
        """build: makes the repositories in the folder given; leaves: their paths relative to it."""
        if Kept.folder is None:
            Kept.folder = os.path.realpath(tempfile.mkdtemp(prefix='pairs-'))
            atexit.register(shutil.rmtree, Kept.folder, True)
        place = os.path.join(Kept.folder, str(len(os.listdir(Kept.folder))))
        self.world, self.store = os.path.join(place, 'world'), os.path.join(place, 'marks.git')
        self.build, self.leaves, self.marked = build, leaves, False

    @classmethod
    def of(cls, key, build, leaves):
        """The kept repositories of a kind (key), made the first time it is asked."""
        if key not in cls.worlds:
            cls.worlds[key] = cls(build, leaves)
        return cls.worlds[key]

    def placed(self, base):
        """Renames the repositories, at their mark, into base: built and marked the first time."""
        if not self.marked:
            marks_rebuilt(self)
        for rel in self.leaves:
            target = os.path.join(base, rel)
            if os.path.lexists(target):
                raise AssertionError(f'kept repositories: {target} exists already')
            os.makedirs(os.path.dirname(target), exist_ok=True)
            os.rename(os.path.join(self.world, rel), target)

    def returned(self, base):
        """Renames the repositories back out of base and brings them back to their mark by git; ones that cannot be
        brought back are built again at their next use, said on stderr."""
        for rel in self.leaves:
            source, home = os.path.join(base, rel), os.path.join(self.world, rel)
            if os.path.lexists(source) and not os.path.lexists(home):
                os.makedirs(os.path.dirname(home), exist_ok=True)
                os.rename(source, home)
        try:
            left, _summary = marks.back(self.store, self.world, 'kept')
        except (marks.MarkError, OSError, ValueError) as error:
            left = [str(error)]
        if left:
            print(f'helpers: kept repositories not brought back ({"; ".join(left[:3])}): built again', file=sys.stderr)
            self.marked = False


def marks_rebuilt(kept):
    """Builds a Kept's repositories from nothing in its folder and marks them."""
    for path in (kept.world, kept.store):
        shutil.rmtree(path, ignore_errors=True)
    os.makedirs(kept.world)
    kept.build(kept.world)
    marks.mark(kept.store, kept.world, 'kept')
    kept.marked = True


# The kept repositories each test folder holds now, returned when its test ends: {base: [Kept...]}.
LENT = {}


def lent(base, key, build, leaves):
    """The repositories of a kind placed in base (a RepoCase's folder) and returned when its test ends; in a folder of
    no RepoCase, or with no repo-marks, built there as they are."""
    if base not in LENT or marks is None:
        build(base)
        return
    kept = Kept.of(key, build, leaves)
    kept.placed(base)
    LENT[base].append(kept)


def returned(base):
    """Returns every kept repository lent to base."""
    for kept in reversed(LENT.pop(base, [])):
        kept.returned(base)


def build_repo(base, name, permanents):
    """Builds a source repository <base>/<name> on developer with one commit, and its bare origin <base>/<name>.git
    holding the permanent branches given."""
    origin = os.path.join(base, f'{name}.git')
    source = os.path.join(base, name)
    git(base, 'init', '-q', '--bare', '-b', 'main', origin)
    git(base, 'init', '-q', '-b', 'main', source)
    with open(os.path.join(source, 'README.md'), 'w', encoding='utf-8') as handle:
        handle.write('# billing-api\n')
    git(source, 'add', 'README.md')
    git(source, 'commit', '-q', '-m', 'chore: first commit')
    git(source, 'remote', 'add', 'origin', origin)
    for branch in permanents:
        if branch != 'main':
            git(source, 'branch', '-f', branch, 'main')
        git(source, 'push', '-q', 'origin', f'{branch}:refs/heads/{branch}')
    git(source, 'switch', '-q', 'developer')
    git(source, 'fetch', '-q', 'origin')


class RepoCase(unittest.TestCase):
    """A test with a temporary folder: self.base, removed after the test. repo() lends it a source repository and its
    bare origin with developer, qa and main, kept for the whole process (Kept)."""

    def setUp(self):
        """Creates the temporary folder of the test; the repositories lent to it are returned before it goes."""
        self.base = os.path.realpath(tempfile.mkdtemp(prefix='workbranch-'))
        self.addCleanup(shutil.rmtree, self.base, True)
        LENT[self.base] = []
        self.addCleanup(returned, self.base)

    def repo(self, name='billing-api', permanents=('developer', 'qa', 'main')):
        """A source repository <base>/<name> on developer with one commit, and its bare origin <base>/<name>.git
        holding the permanent branches given; returns (source, origin)."""
        permanents = tuple(permanents)
        origin = os.path.join(self.base, f'{name}.git')
        source = os.path.join(self.base, name)
        lent(self.base, ('repo', name, permanents), lambda base: build_repo(base, name, permanents),
             (name, f'{name}.git'))  # fmt: skip
        git(source, 'remote', 'set-url', 'origin', origin)
        return source, origin

    def commit(self, path, name, text, message=None):
        """Writes a file in path, commits it and returns the new sha."""
        full = os.path.join(path, name)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, 'w', encoding='utf-8') as handle:
            handle.write(text)
        git(path, 'add', '--', name)
        git(path, 'commit', '-q', '-m', message or f'feat: {name}')
        return git(path, 'rev-parse', 'HEAD')


def index(root, *args):
    """Runs the index program on the data root with the configuration (INDEX_ARGS); returns its CompletedProcess."""
    return subprocess.run([sys.executable, '-I', '-B', INDEX_PY, '--root', root, *INDEX_ARGS, *args],
                          capture_output=True, text=True, check=False)  # fmt: skip


def steps(root):
    """The steps of the execution records written under root (run-record/*.json, whatever each record's name)."""
    folder, found = os.path.join(root, 'run-record'), []
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if name.endswith('.json'):
            with open(os.path.join(folder, name), encoding='utf-8') as handle:
                found += json.load(handle)['steps']
    return found


def launcher(folder, name, program, log):
    """A Python file <folder>/<name>.py that adds its arguments to log (one JSON list a line, name first), then runs
    the Python program given with them, less a leading --profile <file>; returns its path."""
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, f'{name}.py')
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write(
            'import json\nimport subprocess\nimport sys\n\ngiven = sys.argv[1:]\n'
            f'with open({log!r}, "a", encoding="utf-8") as log:\n'
            f'    log.write(json.dumps([{name!r}, *given]) + "\\n")\n'
            'given = given[2:] if given[:1] == ["--profile"] else given\n'
            f'sys.exit(subprocess.run([sys.executable, "-I", "-B", {program!r}, *given]).returncode)\n'
        )
    return path


def calls(log):
    """The calls the launchers added to log, in order: [name, argument...] each; the log is emptied."""
    if not os.path.isfile(log):
        return []
    with open(log, encoding='utf-8') as handle:
        found = [json.loads(line) for line in handle]
    os.remove(log)
    return found


# The git commands a test runs where it takes a repository to be: in a folder of the tests that is none, each must
# fail, never reach the repository holding TMPDIR (a commit, an identity, a ref).
STRAY = (('add', '-A'), ('commit', '-q', '-m', 'chore: the requests'), ('config', 'user.name', 'Test'),
         ('update-ref', 'refs/heads/stray', 'HEAD'))  # fmt: skip


def stray_git(folder):
    """Writes a file in folder and runs each command of STRAY there; returns [exit code, stderr] of each, in order."""
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, 'requests.md'), 'w', encoding='utf-8') as handle:
        handle.write('# the requests of billing-api\n')
    said = []
    for args in STRAY:
        done = subprocess.run(['git', '-C', folder, *args], capture_output=True, text=True, check=False)
        said.append([done.returncode, done.stderr.strip()])
    return said


def snapshot(repo):
    """What no test may change in a repository it does not own: the log of every ref, the refs, the status and the
    configuration file."""
    with open(os.path.join(repo, '.git', 'config'), encoding='utf-8') as handle:
        config = handle.read()
    return {
        'log': git(repo, 'log', '--all', '--format=%H %an %s'),
        'refs': git(repo, 'for-each-ref', '--format=%(refname) %(objectname)'),
        'head': git(repo, 'symbolic-ref', 'HEAD'),
        'status': git(repo, 'status', '--porcelain', '--untracked-files=all'),
        'config': config,
    }


def build_enclosing(base):
    """Builds a repository <base>/enclosing with one commit, its tmp/ ignored: a repository holding a run's folder."""
    repo = os.path.join(base, 'enclosing')
    git(base, 'init', '-q', '-b', 'developer', repo)
    with open(os.path.join(repo, '.gitignore'), 'w', encoding='utf-8') as handle:
        handle.write('/tmp/\n')
    git(repo, 'add', '.gitignore')
    git(repo, 'commit', '-q', '-m', 'chore: first commit')


def enclosing(base):
    """A repository <base>/enclosing with one commit, its tmp/ ignored: the repository that holds the
    run's folder when TMPDIR lies in one. Kept for the whole process (Kept) when base is a RepoCase's folder."""
    lent(base, ('enclosing',), build_enclosing, ('enclosing',))
    return os.path.join(base, 'enclosing')
