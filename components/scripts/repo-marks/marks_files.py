"""The paths of a folder outside git: which folders are repositories, what each other path is (a file with its mode and
blob id, a symbolic link with its target, a folder with its mode), and how to make a folder equal to such a list.
Needs no git: usable alone to snapshot and restore plain folders, with the blobs kept anywhere (a dict will do).

An entry is [kind, mode, blob]: kind 'file', 'link' or 'dir'; mode the permission bits (0 for a link); blob the git
blob id of the content (of the target text for a link), '' for a folder. Paths are relative, '/' separated."""

import hashlib
import os
import shutil
import stat

# The git folder entries a mark keeps by git itself, never as files: the objects, the refs and the index.
BY_GIT = ('objects', 'refs', 'packed-refs', 'index')


def blob_id(data, fmt='sha1'):
    """The git blob id of the bytes, in the object format given (sha1 or sha256)."""
    return hashlib.new(fmt, b'blob %d\0' % len(data) + data).hexdigest()


def repo_kind(folder, names):
    """'work' when the folder holds a .git folder, 'bare' when it is a bare repository, None otherwise."""
    if '.git' in names and os.path.isdir(os.path.join(folder, '.git')) and not os.path.islink(folder + '/.git'):
        return 'work'
    if {'HEAD', 'objects', 'refs'} <= set(names) and os.path.isfile(os.path.join(folder, 'HEAD')):
        if os.path.isdir(os.path.join(folder, 'objects')) and os.path.isdir(os.path.join(folder, 'refs')):
            return 'bare'
    return None


def kind_of(path):
    """'link', 'dir' or 'file' of a path, never following a link; anything else raises OSError."""
    mode = os.lstat(path).st_mode
    if stat.S_ISLNK(mode):
        return 'link'
    if stat.S_ISDIR(mode):
        return 'dir'
    if stat.S_ISREG(mode):
        return 'file'
    raise OSError(f'neither a file, a link nor a folder: {path}')


def scan(root, targets):
    """The repositories ([rel, bare]) and the other paths ({rel: kind}) below the children of root given as targets.
    A repository's .git folder, and a bare repository whole, are never paths; a work tree's files are."""
    repos, paths = [], {}
    pending = [t for t in sorted(targets, reverse=True) if os.path.lexists(os.path.join(root, t))]
    while pending:
        rel = pending.pop()
        path = os.path.join(root, rel)
        kind = kind_of(path)
        if kind != 'dir':
            paths[rel] = kind
            continue
        names = sorted(os.listdir(path))
        found = repo_kind(path, names)
        if found == 'bare':
            repos.append([rel, True])
            continue
        paths[rel] = 'dir'
        if found == 'work':
            repos.append([rel, False])
            names.remove('.git')
        pending.extend(f'{rel}/{name}' for name in reversed(names))
    return repos, paths


def listing(top, skip=()):
    """Every path below top ({rel: kind}), the entries of top named in skip left out with everything below them."""
    paths, pending = {}, [n for n in sorted(os.listdir(top), reverse=True) if n not in skip]
    while pending:
        rel = pending.pop()
        kind = kind_of(os.path.join(top, rel))
        paths[rel] = kind
        if kind == 'dir':
            pending.extend(f'{rel}/{name}' for name in sorted(os.listdir(os.path.join(top, rel)), reverse=True))
    return paths


def content(path, kind):
    """The bytes a blob keeps of a path: the file's content, or the target of a link."""
    if kind == 'link':
        return os.fsencode(os.readlink(path))
    with open(path, 'rb') as handle:
        return handle.read()


def describe(top, kinds, fmt='sha1'):
    """{rel: [kind, mode, blob]} of the paths given ({rel: kind}, relative to top)."""
    entries = {}
    for rel, kind in kinds.items():
        path = os.path.join(top, rel)
        if kind == 'dir':
            entries[rel] = ['dir', stat.S_IMODE(os.lstat(path).st_mode), '']
        else:
            mode = 0 if kind == 'link' else stat.S_IMODE(os.lstat(path).st_mode)
            entries[rel] = [kind, mode, blob_id(content(path, kind), fmt)]
    return entries


def writable(folder):
    """Gives the owner read, write and search on a folder (apply sets its mode back)."""
    try:
        mode = stat.S_IMODE(os.lstat(folder).st_mode)
        if mode & 0o700 != 0o700:
            os.chmod(folder, mode | 0o700)
    except OSError:
        pass


def remove_tree(path):
    """Removes a path, a folder with everything below it, whatever the modes; its parent made writable first."""
    if not os.path.lexists(path):
        return
    writable(os.path.dirname(path))
    if os.path.islink(path) or not os.path.isdir(path):
        os.unlink(path)
        return
    writable(path)
    for folder, dirs, _files in os.walk(path):
        for name in dirs:
            if not os.path.islink(os.path.join(folder, name)):
                writable(os.path.join(folder, name))
    shutil.rmtree(path)


def apply(top, want, have, reader):
    """Makes the paths below top equal to want, have being what is there now (both {rel: entry}); reader(shas) gives
    {sha: bytes} of the blobs to write. Extra paths go, missing ones come, modes are set, folders last and deepest
    first. Returns the number of paths changed."""
    changed = 0
    for rel in sorted(have, key=lambda r: (-r.count('/'), r)):
        if rel not in want or want[rel][0] != have[rel][0]:
            remove_tree(os.path.join(top, rel))
            changed += 1
    for rel in sorted((r for r, e in want.items() if e[0] == 'dir'), key=lambda r: (r.count('/'), r)):
        if not os.path.isdir(os.path.join(top, rel)) or os.path.islink(os.path.join(top, rel)):
            writable(os.path.dirname(os.path.join(top, rel)))
            os.mkdir(os.path.join(top, rel), 0o700)
            changed += 1
    writes = [r for r, e in want.items() if e[0] != 'dir' and (r not in have or have[r][::2] != e[::2])]
    data = reader(sorted({want[r][2] for r in writes})) if writes else {}
    for rel in writes:
        put(os.path.join(top, rel), want[rel], data[want[rel][2]])
    changed += len(writes)
    changed += modes(top, want, have)
    return changed


def put(path, entry, data):
    """Writes one file or link of an entry, replacing what is at its path."""
    writable(os.path.dirname(path))
    if os.path.lexists(path):
        os.unlink(path)
    if entry[0] == 'link':
        os.symlink(os.fsdecode(data), path)
        return
    with open(path, 'wb') as handle:
        handle.write(data)


def modes(top, want, have):
    """Sets the mode of every file and folder of want that differs; folders deepest first, after the files, so a
    read-only folder ends read-only. Returns the number of modes set that differed from what was there before."""
    changed = 0
    order = sorted(want, key=lambda r: (want[r][0] == 'dir', -r.count('/'), r))
    for rel in order:
        kind, mode, _blob = want[rel]
        if kind == 'link':
            continue
        path = os.path.join(top, rel)
        if stat.S_IMODE(os.lstat(path).st_mode) != mode:
            os.chmod(path, mode)
            if rel in have and have[rel][1] != mode:
                changed += 1
    return changed


def touch(top, rels, when):
    """Gives every path of rels (below top) the access and modification time when (seconds), links not followed."""
    for rel in rels:
        os.utime(os.path.join(top, rel), (when, when), follow_symlinks=False)
