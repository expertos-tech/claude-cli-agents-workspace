"""Unit tests of scripts/type-repo.py, in-process so the coverage gate measures them: the items of a type repository,
what a range touches, the test command of an item's README and the type of a path. The git cases share one
repository built once, each on a branch of its own, when git is on the machine. Names are invented (cache-test,
queue-test).
Run: python3 -I -m unittest discover -s scripts/tests -p test_type_repo.py
"""

import contextlib
import importlib.util
import io
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location('type_repo', SCRIPTS / 'type-repo.py')
tr = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tr)

ENV = {
    **os.environ,
    'GIT_CONFIG_GLOBAL': os.devnull,
    'GIT_CONFIG_NOSYSTEM': '1',
    'GIT_AUTHOR_NAME': 't',
    'GIT_AUTHOR_EMAIL': 't@example.com',
    'GIT_COMMITTER_NAME': 't',
    'GIT_COMMITTER_EMAIL': 't@example.com',
}


def run_main(*argv):
    """Runs main with the arguments; returns (exit code, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = tr.main(list(argv))
        except SystemExit as stop:
            code = stop.code
    return code, out.getvalue(), err.getvalue()


# The one type repository of the git cases, built once for the module (setUpModule): main holds one commit; each case
# runs on a branch of its own from it and goes back to main after (GitBase).
SHARED = {}


def setUpModule():
    """Builds the one repository of the git cases in a temporary folder, the environment of git fixed."""
    if not shutil.which('git'):
        return
    SHARED['patch'] = mock.patch.dict(os.environ, ENV)
    SHARED['patch'].start()
    SHARED['tmp'] = tempfile.mkdtemp()
    SHARED['repo'] = os.path.join(SHARED['tmp'], 'pocs')
    subprocess.run(['git', 'init', '-q', '-b', 'main', SHARED['repo']], check=True)
    subprocess.run(['git', '-C', SHARED['repo'], 'commit', '-q', '--allow-empty', '-m', 'start'], check=True)


def tearDownModule():
    """Removes the repository and restores the environment."""
    if 'tmp' in SHARED:
        shutil.rmtree(SHARED['tmp'], True)
        SHARED['patch'].stop()


@unittest.skipUnless(shutil.which('git'), 'git is not installed')
class GitBase(unittest.TestCase):
    """A case on the shared type repository: a branch of its own from main, deleted after, main untouched."""

    def setUp(self):
        """Saves main's sha and starts the case branch from it."""
        self.tmp = SHARED['tmp']
        self.repo = SHARED['repo']
        self.start = self.git('rev-parse', 'main')
        self.git('switch', '-q', '-c', 'case')
        self.addCleanup(self.back)

    def back(self):
        """Goes back to main at the saved sha by git and deletes the case branch and what it left on disk."""
        self.git('switch', '-q', '-f', 'main')
        self.git('reset', '-q', '--hard', self.start)
        self.git('clean', '-q', '-f', '-d', '-x')
        self.git('branch', '-q', '-D', 'case')

    def git(self, *args):
        """Runs git in the repository; returns its output."""
        return subprocess.run(
            ['git', '-C', self.repo, *args], capture_output=True, text=True, check=True
        ).stdout.strip()

    def put(self, path, text='x\n'):
        """Writes a file of the repository."""
        full = os.path.join(self.repo, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, 'w', encoding='utf-8') as handle:
            handle.write(text)

    def commit(self, message):
        """Commits everything; returns the sha."""
        self.git('add', '-A')
        self.git('commit', '-q', '-m', message)
        return self.git('rev-parse', 'HEAD')


class TestItems(GitBase):
    """The items: top folders named as an item; a dot folder, a file and a link left out."""

    def test_items_leave_out_dot_folders_files_and_links(self):
        """Only cache-test and queue-test are items."""
        self.put('cache-test/README.md')
        self.put('queue-test/src/app.py')
        self.put('.github/ci.yml')
        self.put('README.md')
        os.symlink('cache-test', os.path.join(self.repo, 'link'))
        self.commit('first')
        self.assertEqual(tr.items(self.repo), ['cache-test', 'queue-test'])
        code, out, _ = run_main('items', '--repo', self.repo)
        self.assertEqual((code, out), (0, 'cache-test\nqueue-test\n'))

    def test_items_of_a_folder_that_is_no_repository_or_a_bad_revision(self):
        """Exit 1, with git's reason."""
        self.put('cache-test/README.md')
        self.commit('first')
        code, _, err = run_main('items', '--repo', self.repo, '--rev', 'nope')
        self.assertEqual(code, 1)
        self.assertIn('error:', err)
        code, _, _ = run_main('items', '--repo', self.tmp)
        self.assertEqual(code, 1)


class TestTouched(GitBase):
    """pocs-tools-type-repos BR-4: what a range touches, per item, and the root files."""

    def test_changed_removed_and_root_in_one_range(self):
        """An item changed, one removed, one added, the index at the root: each named once."""
        self.put('cache-test/README.md')
        self.put('old-test/README.md')
        self.put('README.md', '| Item |\n')
        base = self.commit('first')
        self.put('cache-test/src/app.py')
        self.put('cache-test/README.md', 'y\n')
        self.git('rm', '-q', '-r', 'old-test')
        self.put('queue-test/README.md')
        self.put('README.md', '| Item |\n| queue-test |\n')
        tip = self.commit('second')
        self.assertEqual(
            tr.touched(self.repo, f'{base}..{tip}'),
            [('-', 'README.md'), ('cache-test', 'changed'), ('old-test', 'removed'), ('queue-test', 'changed')],
        )
        code, out, _ = run_main('touched', '--repo', self.repo, '--range', f'{base}..{tip}')
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines()[0], '-\tREADME.md')

    def test_only_the_root(self):
        """A range that changes the .gitignore alone touches no item."""
        self.put('cache-test/README.md')
        base = self.commit('first')
        self.put('.gitignore', 'excluded/\n')
        tip = self.commit('ignore')
        self.assertEqual(tr.touched(self.repo, f'{base}..{tip}'), [('-', '.gitignore')])

    def test_a_range_that_is_not_a_range(self):
        """Exit 1 naming the form."""
        self.put('cache-test/README.md')
        self.commit('first')
        code, _, err = run_main('touched', '--repo', self.repo, '--range', 'HEAD')
        self.assertEqual(code, 1)
        self.assertIn('<a>..<b>', err)


class TestWithGitFaked(unittest.TestCase):
    """The same reading with the answers of git faked, for a machine with no git (the coverage image)."""

    TREES = {
        'old': '040000 tree a1\tcache-test\x00040000 tree a2\told-test\x00',
        'new': '040000 tree b1\tqueue-test\x00040000 tree b2\tcache-test\x00040000 tree b3\t.github\x00'
        '100644 blob b4\tREADME.md\x00120000 blob b5\tlink\x00',
    }
    CHANGED = 'README.md\x00cache-test/src/app.py\x00old-test/README.md\x00queue-test/README.md\x00.github/ci.yml\x00'

    def setUp(self):
        """Puts the fake in place of subprocess.run."""
        patch = mock.patch.object(tr.subprocess, 'run', self.answer)
        patch.start()
        self.addCleanup(patch.stop)

    def answer(self, argv, **_):
        """What git prints for the command: a revision other than old and new, and the repository none, fail."""
        repo, command, last = argv[2], argv[3], argv[-1]
        rev = last.split('^')[0]
        if repo == 'none':
            return subprocess.CompletedProcess(argv, 128, '', 'fatal: not a git repository\n')
        if command == 'rev-parse' and last != '--git-dir' and rev not in self.TREES:
            return subprocess.CompletedProcess(argv, 1, '', '')
        out = {'ls-tree': self.TREES.get(rev, ''), 'diff': self.CHANGED}.get(command, '')
        return subprocess.CompletedProcess(argv, 0, out, '')

    def test_items(self):
        """Only the trees named as an item, sorted; git's reason, or the command when git gives none, at exit 1."""
        self.assertEqual(run_main('items', '--repo', 'r', '--rev', 'new')[:2], (0, 'cache-test\nqueue-test\n'))
        code, _, err = run_main('items', '--repo', 'none')
        self.assertEqual((code, err), (1, 'error: fatal: not a git repository\n'))
        code, _, err = run_main('items', '--repo', 'r', '--rev', 'nope')
        self.assertEqual(code, 1)
        self.assertIn('rev-parse --verify --quiet nope^{commit} failed in r', err)

    def test_touched(self):
        """Changed and removed items once each, and what is of no item by its path; a range of no form refused."""
        code, out, _ = run_main('touched', '--repo', 'r', '--range', 'old..new')
        self.assertEqual(code, 0)
        self.assertEqual(
            out.splitlines(),
            ['-\t.github/ci.yml', '-\tREADME.md', 'cache-test\tchanged', 'old-test\tremoved', 'queue-test\tchanged'],
        )
        for spec in ('new', 'old..', '..new', 'a..b..c'):
            code, _, err = run_main('touched', '--repo', 'r', '--range', spec)
            self.assertEqual((code, err), (1, f'error: --range is <a>..<b>: {spec}\n'))

    def test_help(self):
        """--help prints the document of the script."""
        code, out, _ = run_main('--help')
        self.assertEqual(code, 0)
        self.assertIn('Usage: python3 -I -B scripts/type-repo.py items', out)


class TestTestCommand(unittest.TestCase):
    """The command of an item's README: the first fenced block under "## How to test"."""

    def test_backticks_and_tildes(self):
        """Both fences; several lines kept as written."""
        text = '# x\n\n## How to test\n\nRun it:\n\n```bash\nmake deps\nmake test\n```\n\n## Result\n'
        self.assertEqual(tr.test_command(text), 'make deps\nmake test')
        text = '## How to test\n\n~~~\npytest -q\n~~~\n'
        self.assertEqual(tr.test_command(text), 'pytest -q')

    def test_missing_section_or_block(self):
        """No section, a section with no block, an empty block: refused."""
        texts = (
            '# x\n\n## How to run\n\n```\nrun\n```\n',
            '## How to test\n\nBy hand.\n',
            '## How to test\n\n```\n```\n',
        )
        for text in texts:
            with self.assertRaises(tr.Refused):
                tr.test_command(text)

    def test_the_placeholder_is_no_command(self):
        """A block of comments and blank lines (the template of init-repo.sh) is refused, naming the placeholder; a
        command after a comment is a command."""
        text = '## How to test\n\n```bash\n# the command that tests it, e.g. bash run-tests.sh\n\n```\n'
        with self.assertRaises(tr.Refused) as refused:
            tr.test_command(text)
        self.assertIn('only the placeholder', str(refused.exception))
        text = '## How to test\n\n```bash\n# run the tests\nbash run-tests.sh\n```\n'
        self.assertEqual(tr.test_command(text), '# run the tests\nbash run-tests.sh')

    def test_a_block_of_the_next_section_is_not_taken(self):
        """The block must be inside the section."""
        text = '## How to test\n\nNothing yet.\n\n## Result\n\n```\nnot this\n```\n'
        with self.assertRaises(tr.Refused):
            tr.test_command(text)

    def test_the_command_line(self):
        """Exit 0 with the command; a README with none exits 1; a missing file exits 1."""
        with tempfile.TemporaryDirectory() as tmp:
            readme = os.path.join(tmp, 'README.md')
            Path(readme).write_text('## How to test\n\n```\ntest -f README.md\n```\n', encoding='utf-8')
            self.assertEqual(run_main('test-command', '--readme', readme)[:2], (0, 'test -f README.md\n'))
            Path(readme).write_text('## How to test\n', encoding='utf-8')
            self.assertEqual(run_main('test-command', '--readme', readme)[0], 1)
            self.assertEqual(run_main('test-command', '--readme', os.path.join(tmp, 'none.md'))[0], 1)


class TestTypeOf(unittest.TestCase):
    """The type repository of a path."""

    def test_items_and_types_map_to_their_type(self):
        """An item path, with or without custom/ and a trailing /, and a type itself."""
        for path in ('custom/pocs/cache-test', 'pocs/cache-test/', 'custom/pocs', 'pocs'):
            self.assertEqual(tr.type_of(path), 'custom/pocs', path)
        self.assertEqual(tr.type_of('custom/tools/log-viewer'), 'custom/tools')
        self.assertEqual(run_main('type-of', 'tools/log-viewer')[:2], (0, 'custom/tools\n'))

    def test_any_other_path_is_a_usage_error(self):
        """custom, a project, a deeper path, a bad name: exit 2."""
        for path in ('custom', 'billing-api', 'custom/pocs/a/b', 'custom/pocs/.hidden', 'custom/other'):
            self.assertIsNone(tr.type_of(path), path)
        self.assertEqual(run_main('type-of', 'custom/x')[0], 2)
        self.assertEqual(run_main('frobnicate')[0], 2)


if __name__ == '__main__':
    unittest.main()
