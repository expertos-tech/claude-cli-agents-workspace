"""Fixtures of the work branch tests: the package imported from the copy test-workbranch.sh made outside the
workspace, and throwaway repositories with a bare origin. Invented data only (billing-api)."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

LIB = os.environ.get('WORKBRANCH_LIB') or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GIT_FLOW = os.environ.get('WORKBRANCH_GIT_FLOW') or os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'git-flow.py'
)
if LIB not in sys.path:
    sys.path.insert(0, LIB)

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
for name in ('CLAUDECODE', 'CLAUDE_CODE_SESSION_ID', 'CLAUDE_PROJECT_DIR'):
    os.environ.pop(name, None)


def git(path, *args, check=True):
    """Runs git -C <path> <args> and returns its stdout, stripped; a failure raises with git's message."""
    done = subprocess.run(['git', '-C', path, *args], capture_output=True, text=True, check=False)
    if check and done.returncode != 0:
        raise AssertionError(f'git {" ".join(args)}: {done.stderr.strip()}')
    return done.stdout.strip()


class RepoCase(unittest.TestCase):
    """A test with a temporary folder: self.base, removed after the test. repo() builds a source repository and its
    bare origin with developer, qa and main."""

    def setUp(self):
        """Creates the temporary folder of the test."""
        self.base = os.path.realpath(tempfile.mkdtemp(prefix='workbranch-'))
        self.addCleanup(shutil.rmtree, self.base, True)

    def repo(self, name='billing-api', permanents=('developer', 'qa', 'main')):
        """A source repository <base>/<name> on developer with one commit, and its bare origin <base>/<name>.git
        holding the permanent branches given; returns (source, origin)."""
        origin = os.path.join(self.base, f'{name}.git')
        source = os.path.join(self.base, name)
        git(self.base, 'init', '-q', '--bare', '-b', 'main', origin)
        git(self.base, 'init', '-q', '-b', 'main', source)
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
