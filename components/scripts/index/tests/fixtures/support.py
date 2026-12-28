"""Fixtures of the index tests: the component's library loaded from its folder, the path of its entry and of its
driver library, the configuration of the tests (config.json: requests and plans, invented), and throwaway git
repositories holding a data root named data. Invented data only (billing-api)."""

import importlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

FIXTURES = os.path.dirname(os.path.abspath(__file__))
COMPONENT = os.path.dirname(os.path.dirname(FIXTURES))
ENTRY = os.path.join(COMPONENT, 'index.py')
DRIVER_LIB = os.path.join(COMPONENT, 'index-driver.sh')
CONFIG = os.path.join(FIXTURES, 'config.json')
# The configuration with every optional rule: start order, steps, repair, archive, drop and labels.
MORE = os.path.join(FIXTURES, 'config-more.json')
PACKAGE = 'index_under_test'

ENV = {
    'GIT_AUTHOR_NAME': 'Test',
    'GIT_AUTHOR_EMAIL': 'test@example.com',
    'GIT_COMMITTER_NAME': 'Test',
    'GIT_COMMITTER_EMAIL': 'test@example.com',
    'GIT_CONFIG_GLOBAL': os.devnull,
    'GIT_CONFIG_NOSYSTEM': '1',
    'GIT_TERMINAL_PROMPT': '0',
    'LC_ALL': 'C',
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


# Every throwaway folder in TMPDIR, which the caller gives (test-index.sh --tmp), never elsewhere.
scratch(os.path.dirname(COMPONENT))
# git never walks up out of that folder: a git command in a folder of the tests that is no repository fails ("not a git
# repository") instead of reaching the repository holding it. Absolute and real, as git compares it with the real
# current folder; added to the ceilings the caller set, never in their place.
CEILING = tempfile.tempdir
os.environ['GIT_CEILING_DIRECTORIES'] = ':'.join(
    [CEILING] + [p for p in os.environ.get('GIT_CEILING_DIRECTORIES', '').split(':') if p and p != CEILING]
)


def lib(name):
    """A module of the component's library, loaded from the component's folder."""
    if PACKAGE not in sys.modules:
        spec = importlib.util.spec_from_file_location(
            PACKAGE, os.path.join(COMPONENT, '__init__.py'), submodule_search_locations=[COMPONENT]
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules[PACKAGE] = module
        spec.loader.exec_module(module)
    return importlib.import_module(f'{PACKAGE}.{name}')


def git(path, *args, check=True):
    """git -C path args: its stdout, stripped; a failure raises with git's message."""
    done = subprocess.run(['git', '-C', path, *args], capture_output=True, text=True, check=False)
    if check and done.returncode != 0:
        raise AssertionError(f'git {" ".join(args)}: {done.stderr.strip()}')
    return done.stdout.strip()


class Case(unittest.TestCase):
    """A test with a throwaway repository self.repo (on developer) holding the data root self.data, removed after the
    test."""

    def setUp(self):
        """Creates the repository and its data root."""
        self.base = os.path.realpath(tempfile.mkdtemp(prefix='index-'))
        self.addCleanup(shutil.rmtree, self.base, True)
        self.repo = os.path.join(self.base, 'billing-api')
        self.data = os.path.join(self.repo, 'data')
        os.makedirs(self.data)
        git(self.repo, 'init', '-q', '-b', 'developer')
        self.write('README.md', '# billing-api\n')
        self.commit('chore: first commit')

    def run_index(self, *args, root=None, config=CONFIG, entry=ENTRY):
        """Runs the entry with --root (the data root unless given; '' for none) and --config (None for none)."""
        argv = [sys.executable, '-I', '-B', entry]
        root = self.data if root is None else root
        if root:
            argv += ['--root', root]
        if config:
            argv += ['--config', config]
        return subprocess.run(argv + list(args), capture_output=True, text=True, check=False)

    def ok(self, *args, **kwargs):
        """Runs the entry and asserts exit 0; returns its stdout."""
        done = self.run_index(*args, **kwargs)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        return done.stdout

    def write(self, rel, text):
        """Writes a file of the repository."""
        full = os.path.join(self.repo, rel)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, 'w', encoding='utf-8') as handle:
            handle.write(text)

    def read_index(self, collection='requests'):
        """The parsed index.json of a collection of the data root."""
        with open(os.path.join(self.data, collection, 'index.json'), encoding='utf-8') as handle:
            return json.load(handle)

    def item(self, spec):
        """The item show --json prints."""
        return json.loads(self.ok('show', spec, '--json'))['item']

    def commit(self, message):
        """Commits everything; returns the new sha."""
        git(self.repo, 'add', '-A')
        git(self.repo, 'commit', '-q', '-m', message)
        return git(self.repo, 'rev-parse', 'HEAD')

    def seed(self, *names, **fields):
        """Adds requests in to-do with their files and the fields given (each <field>=<value>), committed."""
        for name in names:
            self.ok('add', 'request', name, *[f'{k}={v}' for k, v in fields.items()])
            self.write(f'data/requests/to-do/{name}.md', f'# {name}\n')
        return self.commit('chore(requests): add')

    def place(self, spec, status=None, **fields):
        """Adds an item with the configuration MORE, its file and the fields given (each a JSON text or a text), then
        moves it to status when given. Not committed."""
        kind, name = spec.split(':')
        self.ok('add', kind, name, *[f'{k}={v}' for k, v in fields.items()], config=MORE)
        first = 'to-do' if kind == 'request' else 'planning'
        self.write(f'data/{kind}s/{first}/{name}.md', f'# {name}\n')
        if status and status != first:
            self.ok('move', spec, status, config=MORE)

    def more(self, *args, **kwargs):
        """Runs the entry with the configuration MORE."""
        return self.run_index(*args, config=MORE, **kwargs)

    def ok_more(self, *args, **kwargs):
        """Runs the entry with the configuration MORE and asserts exit 0; returns its stdout."""
        return self.ok(*args, config=MORE, **kwargs)

    def fails(self, code, words, *args, **kwargs):
        """Runs the entry with the configuration MORE, asserts the exit code, nothing on stdout and words in stderr."""
        done = self.more(*args, **kwargs)
        self.assertEqual((done.returncode, done.stdout), (code, ''), done.stderr)
        self.assertIn(words, done.stderr)
