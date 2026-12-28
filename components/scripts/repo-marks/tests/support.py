"""What the tests of repo-marks share: the library imported from the copy test-repo-marks.sh made (REPO_MARKS_LIB) or
from the folder above, its entry run as a program, git with an invented identity and no global configuration, and
PairCase: one pair of repositories (a local repository and its bare remote) built once per test class, marked, and
brought back by git after every test. Invented data only (acme, example.com)."""

import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.environ.get('REPO_MARKS_LIB') or os.path.dirname(HERE)
if LIB not in sys.path:
    sys.path.insert(0, LIB)
ENTRY = os.path.join(LIB, 'repo-marks.py')

os.environ.update(
    GIT_AUTHOR_NAME='Test',
    GIT_AUTHOR_EMAIL='test@example.com',
    GIT_COMMITTER_NAME='Test',
    GIT_COMMITTER_EMAIL='test@example.com',
    GIT_CONFIG_GLOBAL=os.devnull,
    GIT_CONFIG_NOSYSTEM='1',
    GIT_TERMINAL_PROMPT='0',
)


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


# Every throwaway folder in TMPDIR, which the runner gives (test-repo-marks.sh --tmp), never elsewhere. git never walks
# up out of it: a git command in a folder that is no repository fails instead of reaching the repository holding it.
# Absolute and real, added to the ceilings the runner set.
# The folder TMPDIR may not lie in: the copy the runner made (REPO_MARKS_LIB), whose parent holds the run's TMPDIR, or,
# run from its own place, the components' folder above ./repo-marks/.
CEILING = scratch(os.path.dirname(HERE) if os.environ.get('REPO_MARKS_LIB') else os.path.dirname(os.path.dirname(HERE)))
os.environ['GIT_CEILING_DIRECTORIES'] = ':'.join(
    [CEILING] + [p for p in os.environ.get('GIT_CEILING_DIRECTORIES', '').split(':') if p and p != CEILING]
)


def git(path, *args, check=True):
    """Runs git -C <path> <args>; its standard output, stripped. check: a failure raises with git's message."""
    done = subprocess.run(['git', '-C', path, *args], capture_output=True, text=True, check=False)
    if check and done.returncode != 0:
        raise AssertionError(f'git {" ".join(args)}: {done.stderr.strip()}')
    return done.stdout.strip()


def cli(*args):
    """Runs repo-marks.py with the arguments; its CompletedProcess, output and errors as text."""
    return subprocess.run([sys.executable, '-I', '-B', ENTRY, *args], capture_output=True, text=True, check=False)


def write(path, text, mode=None):
    """Writes a text file, its folders made; mode, when given, set after."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write(text)
    if mode is not None:
        os.chmod(path, mode)


def read(path):
    """The text of a file."""
    with open(path, encoding='utf-8') as handle:
        return handle.read()


def mode_of(path):
    """The permission bits of a path, links not followed."""
    return stat.S_IMODE(os.lstat(path).st_mode)


def remove(path):
    """Removes a folder whatever the modes below it."""
    for folder, dirs, _files in os.walk(path):
        for name in dirs:
            if not os.path.islink(os.path.join(folder, name)):
                os.chmod(os.path.join(folder, name), 0o755)
    shutil.rmtree(path, ignore_errors=True)


def build_pair(root):
    """The pair of a class, built once in root: acme.git, a bare remote; acme, its local repository on main with
    developer one commit ahead (pushed), the annotated tag v1.0.0, origin/HEAD, an untracked file, an ignored one, an
    ignored folder, an empty folder, a symbolic link, a read-only file and a commit no ref names (orphan.txt holds its
    sha); shared, a folder with no repository."""
    local, remote = os.path.join(root, 'acme'), os.path.join(root, 'acme.git')
    git(root, 'init', '-q', '--bare', '-b', 'main', remote)
    git(root, 'init', '-q', '-b', 'main', local)
    write(os.path.join(local, 'README.md'), '# acme\n')
    write(os.path.join(local, 'src', 'app.sh'), '#!/bin/sh\necho acme\n', 0o755)
    write(os.path.join(local, 'docs', 'guide.md'), '# guide\n')
    write(os.path.join(local, '.gitignore'), '*.log\nbuild/\n')
    git(local, 'add', '-A')
    git(local, 'commit', '-q', '-m', 'chore: first')
    git(local, 'remote', 'add', 'origin', remote)
    git(local, 'push', '-q', '-u', 'origin', 'main')
    git(local, 'switch', '-q', '-c', 'developer')
    write(os.path.join(local, 'docs', 'developer.md'), '# developer\n')
    git(local, 'add', '-A')
    git(local, 'commit', '-q', '-m', 'docs: developer')
    git(local, 'push', '-q', '-u', 'origin', 'developer')
    git(local, 'switch', '-q', 'main')
    git(local, 'tag', '-a', 'v1.0.0', '-m', 'v1.0.0')
    git(local, 'push', '-q', 'origin', 'v1.0.0')
    git(local, 'remote', 'set-head', 'origin', 'main')
    orphan = git(local, 'commit-tree', 'HEAD^{tree}', '-p', 'HEAD', '-m', 'chore: no ref names it')
    write(os.path.join(local, 'orphan.txt'), orphan + '\n')
    write(os.path.join(local, 'notes.txt'), 'notes\n')
    write(os.path.join(local, 'app.log'), 'log\n')
    write(os.path.join(local, 'build', 'out.txt'), 'out\n')
    os.makedirs(os.path.join(local, 'tmp', 'empty'))
    os.symlink('README.md', os.path.join(local, 'latest'))
    write(os.path.join(local, 'locked.txt'), 'locked\n', 0o444)
    write(os.path.join(root, 'shared', 'data.json'), '{"name": "acme"}\n')
    os.makedirs(os.path.join(root, 'shared', 'inner'))


class PairCase(unittest.TestCase):
    """A test class with one pair built once (setUpClass): <base>/world/acme and <base>/world/acme.git, marked whole as
    'base' in <base>/world.marks.git. Every test is followed by a back to that mark, passed or failed."""

    @classmethod
    def setUpClass(cls):
        """Builds the pair once and marks it."""
        cls.base = os.path.realpath(tempfile.mkdtemp(prefix='repo-marks-'))
        cls.root = os.path.join(cls.base, 'world')
        cls.store = os.path.join(cls.base, 'world.marks.git')
        cls.acme = os.path.join(cls.root, 'acme')
        cls.remote = os.path.join(cls.root, 'acme.git')
        os.makedirs(cls.root)
        build_pair(cls.root)
        done = cli('mark', '--store', cls.store, '--root', cls.root, '--name', 'base')
        if done.returncode != 0:
            raise AssertionError(f'mark: {done.stdout}{done.stderr}')

    @classmethod
    def tearDownClass(cls):
        """Removes the pair and its store."""
        remove(cls.base)

    def setUp(self):
        """Brings the pair back after the test, whatever its result."""
        self.addCleanup(cli, 'back', '--quiet', '--store', self.store, '--root', self.root, '--name', 'base')

    def marks(self, command, *more, name='base'):
        """Runs one command of repo-marks.py on the pair: its CompletedProcess."""
        return cli(command, '--store', self.store, '--root', self.root, '--name', name, *more)

    def back(self, *more, name='base'):
        """Brings the pair back to a mark and asserts it passed; returns its output."""
        done = self.marks('back', *more, name=name)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        return done.stdout

    def same(self, *more, name='base'):
        """Asserts the pair is equal to a mark."""
        done = self.marks('check', *more, name=name)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn(f'same: {name}', done.stdout)
