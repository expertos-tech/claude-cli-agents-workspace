"""One side of a change: the working tree, or the tree of a commit read from git objects with no checkout.

Tree(repo, rev) reads the tree of rev (a commit or a tree), or, with rev None, the working tree: the tracked and
untracked files git does not ignore. files() lists its paths, sorted; has() and has_dir() say whether a file or a
folder is in it; read() returns a file's text, None when it is missing or binary; grep() finds the lines that hold a
fixed text. Each answer is read once and kept.

Alone, with the folder ./change-control/ on sys.path:

    from change_control.tree import Tree
    head = Tree('/srv/acme', 'HEAD')   # Tree('/srv/acme', None): the working tree
    print(len(head.files()), head.has('bin/deploy.sh'), head.has_dir('docs'))
    for path, number, text in head.grep('--dry-run'):
        print(f'{path}:{number}: {text}')
"""

import os
import posixpath

from .common import git


class Tree:
    """One side of the change: the working tree (rev None) or the tree of a commit, read without a checkout."""

    def __init__(self, repo, rev):
        """Remember repo and rev; the file list is read on first use."""
        self.repo, self.rev = repo, rev
        self._files = None
        self._dirs = None
        self._text = {}

    def files(self):
        """The sorted paths of the tree: for the working tree, tracked and untracked files git does not ignore."""
        if self._files is None:
            if self.rev:
                out = git(self.repo, 'ls-tree', '-r', '-z', '--name-only', self.rev)
                paths = [p for p in out.decode().split('\0') if p]
            else:
                out = git(self.repo, 'ls-files', '-z', '--cached', '--others', '--exclude-standard')
                paths = [p for p in out.decode().split('\0') if p and os.path.lexists(os.path.join(self.repo, p))]
            self._files = sorted(set(paths))
            self._dirs = set()
            for p in self._files:
                d = posixpath.dirname(p)
                while d and d not in self._dirs:
                    self._dirs.add(d)
                    d = posixpath.dirname(d)
        return self._files

    def has(self, path):
        """Whether path is a file of the tree."""
        return path in self._fileset()

    def has_dir(self, path):
        """Whether path is a folder of the tree."""
        self.files()
        return path in self._dirs

    def _fileset(self):
        """The paths as a set, built once."""
        if not hasattr(self, '_set'):
            self._set = set(self.files())
        return self._set

    def read(self, path):
        """The text of path, None when it is missing or binary."""
        if path not in self._text:
            data = None
            if self.rev:
                if self.has(path):
                    data = git(self.repo, 'cat-file', 'blob', f'{self.rev}:{path}')
            else:
                full = os.path.join(self.repo, path)
                if os.path.isfile(full):
                    with open(full, 'rb') as handle:
                        data = handle.read()
            self._text[path] = None if data is None or b'\0' in data[:8000] else data.decode('utf-8', 'replace')
        return self._text[path]

    def grep(self, token):
        """The lines holding token as fixed text: a sorted list of (path, line number, text)."""
        args = ['grep', '-z', '-n', '-I', '-F', '-e', token]
        args += [self.rev, '--'] if self.rev else ['--untracked', '--']
        out = git(self.repo, *args, ok=(0, 1)).decode('utf-8', 'replace')
        hits, prefix = [], f'{self.rev}:' if self.rev else ''
        for record in out.split('\n'):
            parts = record.split('\0')
            if len(parts) >= 3:
                path = parts[0][len(prefix) :] if prefix and parts[0].startswith(prefix) else parts[0]
                hits.append((path, int(parts[1]), '\0'.join(parts[2:])))
        return sorted(hits)
