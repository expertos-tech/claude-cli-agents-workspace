"""The request a work records: the link between a work folder and the request it runs.

A work folder (the folder of one work, under the folder of the works) records the request it runs in its file
.request: one line, the request's path relative to the folder above the data root, as the caller gives it (for
example <data root>/requests/doing/<name>.md). One request is run by one work at a time, and a work runs one request.

Every place comes as a parameter: the work folder, the folder of the works, the doing folder of the requests and the
prefix its files are recorded with; nothing here names a folder of a workspace or of a maintenance.
"""

import os
import re

from . import common

RECORD = '.request'
# The name of a request file: one file, no folder.
NAME = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]*$')


def recorded(work_folder, prefix=None):
    """The request the work folder records (the first line of its .request), or None when it records none. With
    prefix (the folder its requests are recorded under, e.g. <data root>/requests/doing), a line that is not
    <prefix>/<a request file name> is no record either."""
    path = os.path.join(work_folder, RECORD)
    if not os.path.isfile(path):
        return None
    with open(path, encoding='utf-8', errors='replace') as handle:
        line = handle.readline().rstrip('\n')
    if not line:
        return None
    if prefix is not None:
        head = prefix.rstrip('/') + '/'
        name = line[len(head) :] if line.startswith(head) else ''
        if not NAME.fullmatch(name):
            return None
    return line


def recording(works_root, request):
    """The works of works_root (the names of its folders, sorted) whose .request records the request given."""
    if not os.path.isdir(works_root):
        return []
    found = []
    for name in sorted(os.listdir(works_root)):
        folder = os.path.join(works_root, name)
        if os.path.isdir(folder) and recorded(folder) == request:
            found.append(name)
    return found


def check(work_folder, request, works_root, prefix=None):
    """Raises common.Refused, before anything is created, when the work folder records another request (read with
    prefix, as recorded reads it) or another work of works_root records this one."""
    other = recorded(work_folder, prefix)
    if other is not None and other != request:
        raise common.Refused(
            f'{work_folder} records another request ({other}): use another branch; nothing was created'
        )
    own = os.path.realpath(work_folder)
    for name in recording(works_root, request):
        folder = os.path.join(works_root, name)
        if os.path.realpath(folder) != own:
            raise common.Refused(
                f'{request} is in progress in {folder}: resume it there, or start it over; nothing was created'
            )


def record(work_folder, request):
    """Records the request in the work folder's .request (written whole) and returns the path of that file."""
    path = os.path.join(work_folder, RECORD)
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write(f'{request}\n')
    return path


def stale(works_root, doing_folder, prefix):
    """The requests of doing_folder no work of works_root records, each as <prefix>/<its file name>, sorted (a file
    whose name starts with a dot is none)."""
    if not os.path.isdir(doing_folder):
        return []
    head = prefix.rstrip('/')
    found = []
    for name in sorted(os.listdir(doing_folder)):
        if name.startswith('.') or not os.path.isfile(os.path.join(doing_folder, name)):
            continue
        rel = f'{head}/{name}'
        if not recording(works_root, rel):
            found.append(rel)
    return found
