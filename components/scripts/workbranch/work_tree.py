"""The working tree of the repository a transition commit is made in: what git status shows (status_map), the state
right before an operation (Before), the paths the operation wrote (written, own_paths), the checks of the repository
before a commit (repo_problems, head_moved), the rollback that puts back only those paths, never with git reset --hard
(rollback, restore), and the lines of what stays uncommitted after it (left_lines).

A file the person left uncommitted outside the paths of the operation is never staged, committed or touched; one the
person had changed before the operation gets the person's bytes back on a rollback.

Used alone, with the folder above ./workbranch/ on sys.path; nothing runs on import:

    from workbranch import common
    from workbranch.work_tree import Before, repo_problems, rollback, written

    base = common.rev('/srv/acme', 'refs/remotes/origin/developer')
    print(repo_problems('/srv/acme', 'data', 'developer', 'origin', base, clean='own'))
    before = Before('/srv/acme', 'data')
    ...  # an operation writes under /srv/acme/data
    own = written('/srv/acme', 'data', before, ['request:billing-api'], '/opt/index.py', base, 'data')
    rollback('/srv/acme', 'data', 'developer', base, before, None, own, print)
"""

import json
import os
import shutil
import subprocess

from . import common
from .data_root import has_index, index_files, index_run, prefix_of, remote_copy, under


def repo_problems(repo, rel, branch, remote, base, clean='repo', on='remote', edited=(), bring=False):
    """Why the repository cannot make a transition commit on base (the sha of <remote>/<branch> read right after the
    fetch; with on='head', the tip of branch itself), one line each: HEAD not on branch, a file not committed (clean
    'repo': any in the repository; 'own': an index.json of the data root, the files of the items being judged after
    the operation; never a path of edited, whose changes belong to the move; 'any': none is judged, commit_from_head),
    an edited path git ignores, branch not equal to base (bring: behind it is no problem, the caller fast-forwards it
    next), no index at base (but for a commit whose edited paths hold an index.json of the data root: it brings the
    first index of the branch)."""
    problems = []
    head = common.out(repo, 'symbolic-ref', '-q', '--short', 'HEAD', check=False) or 'a detached HEAD'
    if head != branch:
        problems.append(f'the repository is on {head}, not {branch}')
    for path in sorted(edited):
        if common.git(repo, 'check-ignore', '-q', '--', path, check=False).returncode == 0:
            problems.append(f'{path} is ignored by git: a transition commit never carries it; nothing changed')
    if clean == 'repo':
        if edited:
            dirty = [path for path in status_map(repo) if path not in edited]
        else:
            dirty = [line for line in common.git(repo, 'status', '--porcelain').stdout.splitlines() if line]
        if dirty:
            problems.append(
                f'{len(dirty)} file(s) not committed in the repository (git status): commit or remove them first'
            )
    elif clean == 'own':
        for path in index_files(status_map(repo), rel):
            if path in edited:
                continue
            problems.append(f"{path} has changes not committed (another session's?): commit it by path first")
    where = f'{remote}/{branch}' if on == 'remote' else branch
    if base is None:
        problems.append(f'{remote} has no {branch}' if on == 'remote' else f'the repository has no commit on {branch}')
        return problems
    if common.rev(repo, f'refs/heads/{branch}') is None:
        problems.append(f'the repository has no {branch} branch')
    else:
        ahead = int(common.out(repo, 'rev-list', '--count', f'{base}..refs/heads/{branch}'))
        behind = int(common.out(repo, 'rev-list', '--count', f'refs/heads/{branch}..{base}'))
        if ahead:
            problems.append(f'{branch} has {ahead} commit(s) not on {remote}/{branch}: they are published first')
        if behind and not bring:
            problems.append(
                f'{branch} is {behind} commit(s) behind {remote}/{branch}: bring them first '
                f'(git merge --ff-only {remote}/{branch})'
            )
    if not has_index(repo, base, rel) and not index_files(edited, rel):
        place = 'the repository root' if rel == '.' else f'{rel}/'
        problems.append(
            f'{where} has no index at {place} (no <collection>/index.json): its items move only through the index'
        )
    return problems


def head_moved(repo, branch, want):
    """Why HEAD is not <branch> at want (another operation moved it meanwhile), or None when it is."""
    head = common.rev(repo, 'HEAD') or 'none'
    ref = common.out(repo, 'symbolic-ref', '-q', 'HEAD', check=False) or 'a detached HEAD'
    if head == want and ref == f'refs/heads/{branch}':
        return None
    on = ref[len('refs/heads/') :] if ref.startswith('refs/heads/') else ref
    return (
        f'{branch} moved during this operation (HEAD {head[:12]} on {on}, not {want[:12]} on {branch}): another '
        'operation is moving the repository; run it again once it ends'
    )


def status_map(repo):
    """{path: its two status letters} of every path git status shows (untracked files one by one, no renames: both
    paths of a rename), relative to the repository."""
    raw = common.git(repo, 'status', '--porcelain', '-z', '-uall', '--no-renames').stdout
    return {entry[3:]: entry[:2] for entry in raw.split('\0') if len(entry) > 3}


def data_folders(data):
    """The folders under the data root (itself included), never inside a .git."""
    found = set()
    for path, dirs, _files in os.walk(data):
        dirs[:] = [d for d in dirs if d != '.git']
        found.add(path)
    return found


class Before:
    """The repository right before the operation: folders (data_folders), status (status_map) and saved (the bytes and
    mode of each file under the data root the status shows, None for one it shows deleted), so a rollback puts back
    exactly what the person had."""

    def __init__(self, repo, rel):
        """Reads the folders, the status and the files of the data root it shows."""
        self.folders = data_folders(os.path.join(repo, rel) if rel != '.' else repo)
        self.status = status_map(repo)
        self.saved = {}
        for path in self.status:
            if not under(path, rel):
                continue
            full = os.path.join(repo, path)
            if os.path.isfile(full) and not os.path.islink(full):
                with open(full, 'rb') as handle:
                    self.saved[path] = (handle.read(), os.stat(full).st_mode)
            elif not os.path.lexists(full):
                self.saved[path] = None

    def put_back(self, repo, path):
        """Writes the file at path as it was before the operation (removed when it was absent); False when it was
        neither a file nor absent (left as it is)."""
        if path not in self.saved:
            return False
        full = os.path.join(repo, path)
        kept = self.saved[path]
        if kept is None:
            if os.path.isfile(full) or os.path.islink(full):
                os.remove(full)
            return True
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, 'wb') as handle:
            handle.write(kept[0])
        os.chmod(full, kept[1] & 0o7777)
        return True


def own_paths(repo, rel, items, index_py, copy, index_args=()):
    """The files under the data root the operation wrote, relative to the repository, sorted: of each item, its file
    in the index of the copy of the remote (copy, may be None) and in the repository's, and the index.json of the
    collections of those files. index_args: the global options of the index program."""
    data = os.path.join(repo, rel) if rel != '.' else repo
    prefix = prefix_of(rel)
    paths = set()
    for spec in items:
        for root in (copy, data):
            if not root or not os.path.isdir(root):
                continue
            try:
                done = index_run(index_py, root, *index_args, 'show', spec, '--json')
                path = json.loads(done.stdout)['item']['path']
            except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError):
                continue
            parts = str(path).split('/')
            if len(parts) < 3:
                continue
            paths.add(prefix + '/'.join(parts[1:]))
            paths.add(f'{prefix}{parts[1]}/index.json')
    return sorted(paths)


def _own(repo, rel, base, name, items, index_py, index_args=()):
    """own_paths of the items, read on a copy of the data root at base (removed after) and in the repository."""
    if not items:
        return []
    try:
        tmp, copy = remote_copy(repo, base, rel, name)
    except common.Refused:
        tmp, copy = None, None
    try:
        return own_paths(repo, rel, items, index_py, copy, index_args)
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)


def written(repo, rel, before, items, index_py, base, name, index_args=()):
    """The own paths of the operation, relative to the repository, sorted: the files of its items and the index.json of
    their collections (own_paths, read on the remote's copy and in the repository), and every path under the data root
    whose status changed since before (a file the operation added, an archive README...)."""
    now = status_map(repo)
    changed = {p for p in set(now) | set(before.status) if under(p, rel) and now.get(p) != before.status.get(p)}
    return sorted(set(_own(repo, rel, base, name, items, index_py, index_args)) | changed)


def restore(repo, source, path):
    """Puts a path back, in the index and the working tree, as the commit source holds it: removed when it holds none
    (or source is None)."""
    if source and common.git(repo, 'cat-file', '-e', f'{source}:{path}', check=False).returncode == 0:
        common.git(repo, 'checkout', '-q', source, '--', path, check=False)
        return
    # Forced: the path is the operation's own, and a git hook may have staged other bytes of it during the commit.
    common.git(repo, 'rm', '-q', '-f', '--cached', '--ignore-unmatch', '--', path, check=False)
    full = os.path.join(repo, path)
    if os.path.isfile(full) or os.path.islink(full):
        os.remove(full)


def rollback(repo, rel, branch, base, before, made, own, say):
    """Takes the repository back to before the operation, undoing only what it wrote, never with git reset --hard.
    HEAD at made (the commit it made): branch goes back to its parent; nothing committed and HEAD still base: it stays
    on base (both a compare-and-swap of HEAD). Then each own path (and each path of made) is put back as that commit
    holds it, but a path the person had changed before the operation (before), which gets the person's bytes back.
    HEAD anywhere else (another operation moved branch): branch stays where that one put it; the own paths are put back
    as HEAD holds them, anything else changed under the data root since before is named through say, and it returns
    False. A folder under the data root not in before and left empty goes. Nothing outside those paths is touched.
    Returns True when the repository is back where it was."""
    data = os.path.join(repo, rel) if rel != '.' else repo
    head = common.rev(repo, 'HEAD')
    target = None
    if made and head == made:
        target = common.rev(repo, f'{made}^')
    elif head and head == base:
        target = base
    moved = (
        target is not None
        and common.git(
            repo, 'update-ref', '-m', 'workbranch: roll back a transition commit', 'HEAD', target, head, check=False
        ).returncode
        == 0
    )
    source = target if moved else head
    paths = set(own)
    if moved and made:
        names = common.git(repo, 'diff', '--name-only', '-z', '--no-renames', target, made, check=False).stdout
        paths |= {p for p in names.split('\0') if p}
    for path in sorted(paths):
        if path in before.status:
            if made:
                common.git(repo, 'reset', '-q', '--', path, check=False)
            before.put_back(repo, path)
        else:
            restore(repo, source, path)
    if not moved:
        where = 'the repository' if rel == '.' else f'{rel}/'
        say(
            f'attention: {branch} was moved by another operation: it stays where that one put it; only the files of '
            f'this operation under {where} were undone'
        )
        now = status_map(repo)
        left = sorted(p for p in now if under(p, rel) and p not in paths and now.get(p) != before.status.get(p))
        if left:
            say(
                f'attention: these files under {where} were not written by this operation and stay as they are '
                '(something else wrote them):'
            )
            for path in left:
                say(f'  {path}')
    for folder in sorted(data_folders(data) - before.folders, key=lambda p: p.count(os.sep), reverse=True):
        try:
            os.rmdir(folder)
        except OSError:
            pass
    return moved


def left_lines(repo, clean, tell):
    """With clean='own': one line "left uncommitted: <path>" per path git status still shows after the commit (a
    file of another kind the person left, never staged or committed by the move), sorted."""
    if clean != 'own':
        return
    for path in sorted(status_map(repo)):
        tell(f'left uncommitted: {path}')
