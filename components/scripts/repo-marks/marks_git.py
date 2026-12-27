"""How repo-marks runs git: one program, an environment with none of the caller's GIT_* variables but the ceilings,
no global or system configuration, no hook and no automatic gc. Usable alone: Git('git').out('-C', path, 'status')."""

import os
import subprocess

# The caller's git variables that stay: the ceilings keep git inside the folders the caller allows.
KEPT = ('GIT_CEILING_DIRECTORIES',)
# Every command runs with these: no hook fires (a reference-transaction one included) and nothing starts a gc.
SAFE = ('-c', 'core.hooksPath=/dev/null', '-c', 'gc.auto=0', '-c', 'maintenance.auto=false')
# The identity of the state commits of a store: invented, fixed.
IDENTITY = {
    'GIT_AUTHOR_NAME': 'repo-marks',
    'GIT_AUTHOR_EMAIL': 'repo-marks@example.com',
    'GIT_COMMITTER_NAME': 'repo-marks',
    'GIT_COMMITTER_EMAIL': 'repo-marks@example.com',
}


class MarkError(Exception):
    """A git command or a file operation of repo-marks failed: the message says which."""


class Git:
    """A git program and the environment it runs with."""

    def __init__(self, program='git'):
        """Keeps the program (a name on PATH or a path) and builds its environment from the caller's."""
        self.program = program
        env = {name: value for name, value in os.environ.items() if not name.startswith('GIT_') or name in KEPT}
        env.update(IDENTITY)
        env.update(
            GIT_CONFIG_GLOBAL=os.devnull,
            GIT_CONFIG_NOSYSTEM='1',
            GIT_OPTIONAL_LOCKS='0',
            GIT_TERMINAL_PROMPT='0',
            LC_ALL='C',
        )
        self.env = env

    def run(self, *words, data=None, check=True):
        """Runs git with the words; returns the CompletedProcess (bytes). check: a failure raises MarkError."""
        try:
            done = subprocess.run(
                [self.program, *SAFE, *words], env=self.env, input=data, capture_output=True, check=False
            )
        except OSError as error:
            raise MarkError(f'git cannot start ({self.program}): {error}') from error
        if check and done.returncode != 0:
            said = done.stderr.decode('utf-8', 'replace').strip().splitlines()
            raise MarkError(f'git {" ".join(words)[:200]}: exit {done.returncode}: {" / ".join(said[-3:])}')
        return done

    def out(self, *words, data=None):
        """The standard output of a git command that must pass, decoded."""
        return self.run(*words, data=data).stdout.decode('utf-8', 'surrogateescape')

    def ok(self, *words):
        """Whether a git command exits 0."""
        return self.run(*words, check=False).returncode == 0


def words_of(path, bare):
    """The git words that name a repository by its git folder, never found by a search: a broken one fails, git never
    walks up to a repository holding it. A work tree is also the current folder."""
    return [f'--git-dir={path}'] if bare else ['-C', path, '--git-dir=.git', '--work-tree=.']


def gitdir_of(path, bare):
    """The git folder of a repository: the folder itself when bare, its .git folder otherwise."""
    return path if bare else os.path.join(path, '.git')
