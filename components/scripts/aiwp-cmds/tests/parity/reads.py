"""What the new variant of a scenario read of the new command and its components, told by the access times of its slot's
copy (slots.py): every file and folder of the copy gets the access time 0 before the run; after it, a file whose time
moved was read (opened, run, imported) and a folder whose time moved was listed. Looking a path up moves nothing. Where
access times do not move (a noatime mount, another system), the probe says so and the reads are "all"."""

import os
import stat

PARTS = ('command', 'components')
PROBE = '.atime-probe'


def reset(folder):
    """Gives every file and folder of the copy's parts the access time 0, its modification time kept. A folder gets it
    after it was listed here, so the listing of this walk is not taken for one of the run."""
    for part in PARTS:
        for top, names, files in os.walk(os.path.join(folder, part)):
            for name in ['', *names, *files]:
                path = os.path.join(top, name) if name else top
                info = os.lstat(path)
                if not stat.S_ISLNK(info.st_mode):
                    os.utime(path, ns=(0, info.st_mtime_ns))


def usable(folder):
    """Whether access times move here: the probe file of the slot, its time set to 0, read, then asked."""
    probe = os.path.join(folder, PROBE)
    if not os.path.exists(probe):
        with open(probe, 'w', encoding='utf-8') as handle:
            handle.write('probe\n')
    os.utime(probe, ns=(0, os.lstat(probe).st_mtime_ns))
    with open(probe, encoding='utf-8') as handle:
        handle.read()
    return os.lstat(probe).st_atime_ns > 0


def names_of(digests, folder):
    """The names of the entries of a folder, as the files of a digest map ({<part>/<path>: digest}) say."""
    prefix = f'{folder}/'
    return sorted({path[len(prefix) :].split('/', 1)[0] for path in digests if path.startswith(prefix)})


def walked(path, rel, info, found):
    """Reads one folder of the copy whose own state (info) was taken before it is listed here: whether the run listed
    it, then each entry, a sub-folder's state taken before its own listing. The folder's access time is put back after
    this listing, so collecting again finds the same."""
    if info.st_atime_ns > 0:
        found['listed'].add(rel)
    with os.scandir(path) as entries:
        children = [(entry.name, entry.path, entry.stat(follow_symlinks=False)) for entry in entries]
    os.utime(path, ns=(info.st_atime_ns, info.st_mtime_ns))
    for name, full, child in sorted(children):
        if stat.S_ISDIR(child.st_mode):
            walked(full, f'{rel}/{name}', child, found)
        elif stat.S_ISREG(child.st_mode) and child.st_atime_ns > 0:
            found['read'].add(f'{rel}/{name}')


def collect(folder, digests):
    """{"files": {<part>/<path>: digest}, "folders": {<part>/<folder>: [names]}}: the files the run read, with their
    digests (digests: the map the copy was made from), and the entries of every folder it listed or read a file of."""
    found = {'listed': set(), 'read': set()}
    for part in PARTS:
        path = os.path.join(folder, part)
        if os.path.isdir(path):
            walked(path, part, os.lstat(path), found)
    folders = found['listed'] | {os.path.dirname(rel) for rel in found['read']}
    return {
        'files': {rel: digests.get(rel) for rel in sorted(found['read'])},
        'folders': {rel: names_of(digests, rel) for rel in sorted(folders)},
    }
