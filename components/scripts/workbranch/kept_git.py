"""The hooks and the configuration of the .git of a path, kept while something that may write there runs.

They are what scans and holds the pushes of a work branch, so a container that mounts the path must not change them:

    kept = take('/w/acme/billing-api')
    ...                                    # the container runs
    put_back(kept)                         # ['hooks/pre-push', 'core.hookspath']: what it had changed, or []

put_back leaves them as they were and says what was not. The keys a push or a fetch of the path itself writes meanwhile
(OWN) are not compared. Usable alone: it takes a path and runs git on its configuration file, from outside any
repository.
"""

import dataclasses
import os
import re

from . import common, containers

# What the path's own git writes while the container runs: the push of a commit, the branch it follows.
OWN = re.compile(r'branch\..*\.(pushed|remote|merge)$', re.DOTALL)
FILES = (containers.LEDGER, os.path.join('info', 'attributes'), os.path.join('info', 'exclude'))


@dataclasses.dataclass(frozen=True)
class Kept:
    """The .git of a path (folder), its files {name: (content, mode)}, its configuration file as it is and read."""

    folder: str
    files: dict
    raw: bytes
    config: dict


def _content(file):
    """The (content, mode) of a file; None when it is no plain file that can be read."""
    if os.path.islink(file) or not os.path.isfile(file):
        return None
    try:
        with open(file, 'rb') as handle:
            return handle.read(), os.stat(file).st_mode & 0o777
    except OSError:
        return None


def _files(folder):
    """The files kept of a .git: every hook, and FILES."""
    found = {}
    for at, _folders, names in os.walk(os.path.join(folder, 'hooks')):
        for name in names:
            found[os.path.relpath(os.path.join(at, name), folder)] = _content(os.path.join(at, name))
    for name in FILES:
        if os.path.lexists(os.path.join(folder, name)):
            found[name] = _content(os.path.join(folder, name))
    return found


def _config(folder):
    """{key: [values]} of the configuration file of a .git; None when git cannot read it."""
    file = os.path.join(folder, 'config')
    done = common.git(os.sep, 'config', '--file', file, '--null', '--list', check=False)
    if done.returncode or os.path.islink(file):
        return None
    found = {}
    for one in filter(None, done.stdout.split('\0')):
        key, _line, value = one.partition('\n')
        if not OWN.match(key):
            found.setdefault(key, []).append(value)
    return found


def take(path):
    """What the .git of a path holds now; common.Refused when it is no repository."""
    folder = containers.git_folder(path)
    if folder is None:
        raise common.Refused(f'{path} is no repository: no .git to keep')
    raw = _content(os.path.join(folder, 'config'))
    return Kept(folder, _files(folder), raw[0] if raw else b'', _config(folder) or {})


def put_back(kept):
    """Leaves the .git as it was kept; what had changed in it, by its name ([]: nothing)."""
    changed, now = [], _files(kept.folder)
    for name in sorted({*kept.files, *now}):
        if kept.files.get(name) != now.get(name):
            changed.append(name)
            _write(os.path.join(kept.folder, name), kept.files.get(name))
    config = _config(kept.folder)
    if config is None:
        _write(os.path.join(kept.folder, 'config'), (kept.raw, 0o644))
        return [*changed, 'config']
    file = os.path.join(kept.folder, 'config')
    for key in sorted({*kept.config, *config}):
        if kept.config.get(key) == config.get(key):
            continue
        changed.append(key)
        common.git(os.sep, 'config', '--file', file, '--unset-all', key, check=False)
        for value in kept.config.get(key, []):
            common.git(os.sep, 'config', '--file', file, '--add', key, value)
    return changed


def _write(file, content):
    """Writes a file as it was kept; None: it was not there, or was no plain file, and goes."""
    if os.path.lexists(file):
        os.unlink(file)
    if content is not None:
        os.makedirs(os.path.dirname(file), exist_ok=True)
        with open(file, 'wb') as handle:
            handle.write(content[0])
        os.chmod(file, content[1])
