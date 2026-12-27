"""The operations of repo-marks on a store and a folder of repositories (init, mark, back, check, drop, names) and the
pattern of a test (Pair, case): a world built once, marked, and brought back by git before each case, never built
again. Usable alone: put this folder on sys.path and import marks."""

import os
import subprocess
import time

import marks_check
import marks_files
import marks_repo
import marks_store
from marks_git import Git, MarkError, gitdir_of, words_of


class NoMark(MarkError):
    """The store holds no mark of that name."""


def outside(root, store):
    """Raises ValueError when the store lies inside the root: a mark would hold its own store."""
    real_root, real_store = os.path.realpath(root), os.path.realpath(store)
    if real_store == real_root or real_store.startswith(real_root + os.sep):
        raise ValueError(f'the store {store} lies inside the root {root}')


def targets_of(root, only):
    """The targets of a new mark and whether it covers the whole root: the children given (each a child of root), else
    every child of root."""
    if not only:
        return sorted(os.listdir(root)), True
    for name in only:
        if not name or '/' in name or name in ('.', '..') or not os.path.lexists(os.path.join(root, name)):
            raise ValueError(f'not a child of {root}: {name!r}')
    return sorted(set(only)), False


def top(rel):
    """The child of the root a relative path is below."""
    return rel.split('/', 1)[0]


def init(store, git=None, dry_run=False):
    """Makes the store when it is missing: 'created', 'exists' or, with dry_run, 'would create'."""
    return marks_store.init_store(git or Git(), store, dry_run)


def mark(store, root, name, only=(), git=None, dry_run=False):
    """Marks the targets of root into the store under name (a mark of that name replaced); the store is made when
    missing. Returns {'targets', 'repositories', 'paths'}; with dry_run, reads and writes nothing in the store."""
    git = git or Git()
    marks_store.check_name(name)
    if not os.path.isdir(root):
        raise ValueError(f'no folder {root}')
    outside(root, store)
    targets, whole = targets_of(root, only)
    fmt = marks_store.object_format(git, ['--git-dir', store]) if marks_store.is_store(git, store) else 'sha1'
    repos, kinds = marks_files.scan(root, targets)
    entries = {}
    for rel, bare in sorted(repos):
        if marks_store.object_format(git, words_of(os.path.join(root, rel), bare)) != fmt:
            raise MarkError(f'{rel} is not a {fmt} repository, as the store is')
        entries[rel] = marks_repo.read_repo(git, root, rel, bare, fmt)
    paths = marks_files.describe(root, kinds, fmt)
    summary = {'targets': targets, 'repositories': sorted(entries), 'paths': len(paths)}
    if dry_run:
        return summary
    marks_store.init_store(git, store)
    blob_ids = keep_blobs(git, store, root, entries, paths, fmt)
    refs = keep_refs(git, store, root, entries)
    manifest = {
        'format': marks_store.FORMAT,
        'objects_format': fmt,
        'targets': targets,
        'whole': whole,
        'children': targets if whole else None,
        'repositories': entries,
        'paths': paths,
    }
    marks_store.write_state(git, store, name, manifest, blob_ids, refs)
    return summary


def keep_blobs(git, store, root, entries, paths, fmt):
    """Writes every blob a mark names into the store (the files and links of the paths, of each git folder, the kept
    indexes); returns their ids. A file that changed since it was read fails the mark."""
    files, payloads, wanted_files, wanted_payloads = [], [], [], []

    def take(folder, table):
        """Lists the files of a table for one write, the targets of its links as payloads."""
        for rel, (kind, _mode, blob) in sorted(table.items()):
            if kind == 'file':
                files.append(os.path.join(folder, rel))
                wanted_files.append(blob)
            elif kind == 'link':
                payloads.append(marks_files.content(os.path.join(folder, rel), 'link'))
                wanted_payloads.append(blob)

    take(root, paths)
    for rel, entry in sorted(entries.items()):
        gitdir = gitdir_of(os.path.join(root, rel), entry['bare'])
        take(gitdir, entry['meta'])
        if entry['policy'] == 'file':
            data = marks_files.content(os.path.join(gitdir, 'index'), 'file')
            entry['index_blob'] = marks_files.blob_id(data, fmt)
            payloads.append(data)
            wanted_payloads.append(entry['index_blob'])
    written = marks_store.write_blobs(git, store, files, payloads)
    if written != wanted_files + wanted_payloads:
        raise MarkError('a file changed while it was being marked: mark again')
    return sorted(set(written))


def keep_refs(git, store, root, entries):
    """Copies the objects of each repository into the store and returns the refs that keep them there:
    _r<n>/<ref without refs/> per ref, _h<n> for a detached HEAD (n: the repository's place, from 1)."""
    refs, into = [], ['--git-dir', store]
    for number, rel in enumerate(sorted(entries), 1):
        entry = entries[rel]
        words = words_of(os.path.join(root, rel), entry['bare'])
        marks_store.copy_objects(git, words, into, marks_store.lacking(git, into, entry['objects']))
        refs += [[f'_r{number}/{ref[len("refs/") :]}', sha] for ref, sha in sorted(entry['refs'].items())]
        head = os.path.join(gitdir_of(os.path.join(root, rel), entry['bare']), 'HEAD')
        said = marks_files.content(head, 'file').decode('utf-8', 'replace').strip()
        if said and not said.startswith('ref:'):
            refs.append([f'_h{number}', said])
    return refs


def load(git, store, root, name, only):
    """The manifest of a mark, the targets a back or check covers and whether it covers the whole root."""
    marks_store.check_name(name)
    outside(root, store)
    manifest = marks_store.read_state(git, store, name)
    if manifest is None:
        raise NoMark(f'no mark {name} in {store}')
    if not only:
        return manifest, manifest['targets'], manifest['whole']
    strange = sorted(set(only) - set(manifest['targets']))
    if strange:
        raise ValueError(f'not a target of the mark {name}: {", ".join(strange)}')
    return manifest, sorted(set(only)), False


def view(manifest, targets, whole):
    """The fingerprint of a mark for the targets given."""
    return {
        'children': manifest['children'] if whole else None,
        'repositories': {rel: e for rel, e in manifest['repositories'].items() if top(rel) in targets},
        'paths': {rel: e for rel, e in manifest['paths'].items() if top(rel) in targets},
    }


def compare(git, root, manifest, targets, whole):
    """The differences of the targets of root from the mark."""
    want = view(manifest, targets, whole)
    marked = {rel: entry['objects'] for rel, entry in want['repositories'].items()}
    now = marks_check.fingerprint(git, root, targets, whole, manifest['objects_format'], marked)
    return marks_check.differences(want, now)


def check(store, root, name, only=(), git=None):
    """The lines saying how the targets of root differ from the mark; none when they are equal."""
    git = git or Git()
    manifest, targets, whole = load(git, store, root, name, only)
    return compare(git, root, manifest, targets, whole)


def back(store, root, name, only=(), git=None, when=None, dry_run=False):
    """Brings the targets of root back to the mark by git, then checks them. Returns (differences left, summary
    {'repositories', 'paths', 'remade'}); with dry_run, changes nothing and returns the differences found now."""
    git = git or Git()
    manifest, targets, whole = load(git, store, root, name, only)
    want = view(manifest, targets, whole)
    summary = {'repositories': sorted(want['repositories']), 'paths': len(want['paths']), 'remade': []}
    if dry_run:
        return compare(git, root, manifest, targets, whole), summary
    os.makedirs(root, exist_ok=True)
    fmt = manifest['objects_format']

    def reader(shas):
        """The blobs named, from the store."""
        return marks_store.blobs(git, store, shas)

    if whole:
        for child in sorted(set(os.listdir(root)) - set(targets)):
            marks_files.remove_tree(os.path.join(root, child))
    for rel, bare in reversed(marks_repo.find_repos(root, targets)):
        if rel not in want['repositories'] or want['repositories'][rel]['bare'] != bare:
            marks_files.remove_tree(os.path.join(root, rel))
    for rel in sorted(want['repositories'], key=lambda r: (r.count('/'), r)):
        if marks_repo.restore(git, store, root, want['repositories'][rel], fmt, reader):
            summary['remade'].append(rel)
    _repos, kinds = marks_files.scan(root, targets)
    marks_files.apply(root, want['paths'], marks_files.describe(root, kinds, fmt), reader)
    marks_files.touch(root, sorted(want['paths']), time.time() if when is None else when)
    for rel, entry in sorted(want['repositories'].items()):
        if entry['policy'] != 'none':
            marks_repo.refresh(git, os.path.join(root, rel))
    return compare(git, root, manifest, targets, whole), summary


def drop(store, name, git=None, dry_run=False):
    """Deletes a mark's refs from the store; whether it existed."""
    marks_store.check_name(name)
    return marks_store.drop(git or Git(), store, name, dry_run)


def names(store, prefix='', git=None):
    """The names of the marks of the store, sorted."""
    return marks_store.names(git or Git(), store, prefix)


class Pair:
    """A world of repositories (a local repository and its bare remote, say) built once under root by build(root),
    marked, and brought back by git before each case: the test pattern of repo-marks. The store sits beside the root
    (<root>.marks.git) unless given."""

    def __init__(self, root, build, name='pair', store=None, git='git'):
        """Keeps where the world lives, how it is built and the name of its mark."""
        self.root = os.path.abspath(root)
        self.build = build
        self.name = name
        self.store = store or self.root.rstrip(os.sep) + '.marks.git'
        self.git = Git(git)
        self.builds = 0

    def ready(self):
        """The world at its mark: built and marked the first time ('built'), brought back by git later ('back')."""
        if self.name in names(self.store, self.name, self.git):
            self.back()
            return 'back'
        os.makedirs(self.root, exist_ok=True)
        self.build(self.root)
        mark(self.store, self.root, self.name, git=self.git)
        self.builds += 1
        return 'built'

    def back(self):
        """Brings the world back to its mark; a difference left after it raises MarkError."""
        left, _summary = back(self.store, self.root, self.name, git=self.git)
        if left:
            raise MarkError('the world differs from its mark after back: ' + '; '.join(left[:5]))

    def branch(self, repo, branch, remote='origin'):
        """Saves the sha of HEAD of the repository, starts the case's branch from it and pushes it with its upstream
        to the remote; returns the saved sha. Runs the caller's git, with the caller's environment."""
        sha = run_git(repo, 'rev-parse', 'HEAD').strip()
        run_git(repo, 'switch', '-q', '-c', branch)
        run_git(repo, 'push', '-q', '-u', remote, branch)
        return sha


def run_git(repo, *words):
    """Runs the caller's git in a repository; its output, or MarkError with git's message."""
    done = subprocess.run(['git', '-C', repo, *words], capture_output=True, text=True, check=False)
    if done.returncode != 0:
        raise MarkError(f'git {" ".join(words)}: {done.stderr.strip()}')
    return done.stdout


def case(test, pair):
    """Readies the pair for a unittest case and brings it back when the case ends, passed or failed: 'built' or
    'back'."""
    state = pair.ready()
    test.addCleanup(pair.back)
    return state
