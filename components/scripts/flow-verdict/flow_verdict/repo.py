"""The repository judged, read with git: its folders, its configuration, its current branch, its refs.

Repo(path) finds the repository holding path (common.Usage when there is none, or no folder): gitdir, top and start
are its git folder, its top folder and the folder given, links resolved. Each answer of git is read once and kept:
config(key, inline) and config_all(key, inline), the -c values of a command first; current(), the current branch
(None when HEAD is detached); refs(prefix), branches(), tags(annotated=False), has(ref) and commit_of(rev).
git_dir(folder) is the git folder of the repository holding a folder, None when there is none. Only git reads: no
ref moves, nothing is written.

Alone, with the folder ./flow-verdict/ on sys.path:

    from flow_verdict.repo import Repo
    repo = Repo('/srv/acme')
    print(repo.top, repo.current(), repo.branches(), repo.tags(annotated=True))
"""

import os
import subprocess

from .common import Usage


class Repo:
    """The repository judged, read with git; every answer cached."""

    def __init__(self, path):
        """Finds the repository holding path; raises Usage when there is none."""
        if not os.path.isdir(path):
            raise Usage(f'{path}: not a folder')
        self.gitdir = git_dir(path)
        if self.gitdir is None:
            raise Usage(f'{path}: not in a git repository')
        code, top = self.run(path, 'rev-parse', '--show-toplevel')
        self.top = os.path.realpath(top) if code == 0 and top else self.gitdir
        self.start = os.path.realpath(path)
        self.cache = {}

    @staticmethod
    def run(where, *args):
        """git -C where args: (exit code, stdout stripped)."""
        try:
            done = subprocess.run(['git', '-C', where, *args], capture_output=True, text=True, check=False)
        except OSError as err:
            raise Usage(f'git cannot run: {err}') from err
        return done.returncode, done.stdout.strip()

    def git(self, *args):
        """git args in the repository, cached: (exit code, stdout stripped)."""
        if args not in self.cache:
            self.cache[args] = self.run(self.top, *args)
        return self.cache[args]

    def config(self, key, inline):
        """The value of a git configuration key, -c of the command first; None when unset."""
        if key.lower() in inline:
            return inline[key.lower()]
        code, out = self.git('config', '--get', key)
        return out if code == 0 else None

    def config_all(self, key, inline):
        """Every value of a multi-valued git configuration key, -c of the command first."""
        if key.lower() in inline:
            return [inline[key.lower()]]
        code, out = self.git('config', '--get-all', key)
        return out.splitlines() if code == 0 and out else []

    def current(self):
        """The current branch; None when HEAD is detached."""
        code, out = self.git('symbolic-ref', '-q', 'HEAD')
        return out[len('refs/heads/') :] if code == 0 and out.startswith('refs/heads/') else None

    def refs(self, prefix):
        """The refs under prefix: [(short name, object type)], sorted."""
        code, out = self.git('for-each-ref', '--format=%(refname) %(objecttype)', prefix)
        found = []
        for line in out.splitlines() if code == 0 else []:
            name, _, kind = line.rpartition(' ')
            found.append((name[len(prefix) :], kind))
        return sorted(found)

    def branches(self):
        """The local branches."""
        return [name for name, _ in self.refs('refs/heads/')]

    def tags(self, annotated=False):
        """The local tags; with annotated, only the annotated ones."""
        return [name for name, kind in self.refs('refs/tags/') if not annotated or kind == 'tag']

    def has(self, ref):
        """Whether a full ref exists."""
        return self.git('show-ref', '--verify', '-q', ref)[0] == 0

    def commit_of(self, rev):
        """The commit a revision names; None when it names none."""
        code, out = self.git('rev-parse', '-q', '--verify', f'{rev}^{{commit}}')
        return out if code == 0 and out else None


def git_dir(folder):
    """The absolute git folder of the repository holding folder, links resolved; None when there is none."""
    if not os.path.isdir(folder):
        return None
    code, out = Repo.run(folder, 'rev-parse', '--absolute-git-dir')
    return os.path.realpath(out) if code == 0 and out else None
