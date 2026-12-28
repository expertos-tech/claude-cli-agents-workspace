#!/usr/bin/env python3
"""aiwp-profile.py: the product's profile of the unified work-branch command, rendered for this workspace.

The components ship the product's profile (<components>/aiwp-cmds/profiles/product.json) written for the layout of
their repository: its root and the paths of the components resolve only there. render makes the same profile for the
workspace given: the root set to the absolute workspace, every path into the components (the profile's caller.scripts,
with or without {root}/ before it) made absolute into the components folder given; nothing else changes (a relative
path keeps resolving against the root, a placeholder is filled by the command). It only maps paths: the logic stays in
the components.

The rendered profile is stored content-addressed in <ws>/.work/cache/aiwp-cmds/profile-<sha12>.json (12 hex of the
sha256 of its canonical JSON), mode 444, written by a temporary file and a rename, never changed in place: the clone
hooks name its path, so a new content gets a new name and an old hook keeps its old file.

Usage:
  aiwp-profile.py render --root <ws> --components <dir> [--secrets-cmd <cmd>]
      Prints the path of the rendered profile. --secrets-cmd: the secret scan is that program (it gets the repository
      and the range), the stand-in of the tests (scripts/aiwp-cmds.sh gives it from AIWP_SECRETS_CMD).
  aiwp-profile.py --help

Examples:
  python3 -I -B scripts/aiwp-profile.py render --root "$PWD" --components "$AIWP_COMPONENTS"
  python3 -I -B scripts/aiwp-profile.py render --root /srv/ws --components /srv/ws/scripts/components \\
      --secrets-cmd /srv/ws/tmp/no-secrets.sh

Exit: 0 printed; 1 the profile could not be read or stored; 2 a usage error (an argument missing, a root that is not a
folder, components that hold no aiwp-cmds/profiles/product.json).
"""

import hashlib
import json
import os
import sys
import tempfile

SOURCE = os.path.join('aiwp-cmds', 'profiles', 'product.json')
CACHE = os.path.join('.work', 'cache', 'aiwp-cmds')
ROOT_MARK = '{root}/'


class Usage(Exception):
    """A usage error: exit 2."""


class Failed(Exception):
    """A profile that cannot be read or stored: exit 1."""


def load(path):
    """The JSON object of the file at path; raises Failed when it cannot be read or is not an object."""
    try:
        with open(path, encoding='utf-8') as handle:
            data = json.load(handle)
    except OSError as error:
        raise Failed(f'the profile {path} cannot be read: {error.strerror or error}') from error
    except ValueError as error:
        raise Failed(f'the profile {path} is not JSON: {error}') from error
    if not isinstance(data, dict):
        raise Failed(f'the profile {path} is not a JSON object')
    return data


def mapped(value, prefixes, dest):
    """value with every string that is one of prefixes, or starts with one and a /, made dest and the rest of it;
    recursive over dicts and lists; any other value as it is."""
    if isinstance(value, dict):
        return {key: mapped(entry, prefixes, dest) for key, entry in value.items()}
    if isinstance(value, list):
        return [mapped(entry, prefixes, dest) for entry in value]
    if isinstance(value, str):
        for prefix in sorted(prefixes, key=len, reverse=True):
            if value == prefix or value.startswith(prefix + '/'):
                return dest + value[len(prefix) :]
    return value


def rendered(profile, root, dest, secrets_cmd=None):
    """The profile for the workspace root (absolute) and the components folder dest (absolute): root set, the paths
    into the components (caller.scripts, with or without {root}/) made absolute, and, with secrets_cmd, the secret
    scan that program. Raises Failed for a profile with no caller.scripts."""
    caller = profile.get('caller')
    source = caller.get('scripts') if isinstance(caller, dict) else None
    if not isinstance(source, str) or not source:
        raise Failed('the profile has no caller.scripts: the folder of the components it names')
    source = source.removeprefix(ROOT_MARK).rstrip('/')
    made = mapped(profile, (source, ROOT_MARK + source), dest)
    made['root'] = root
    if secrets_cmd:
        made['caller']['secret_scan'] = {'command': [secrets_cmd]}
    return made


def canonical(data):
    """The canonical JSON text of data: keys sorted, no spaces, as UTF-8 bytes."""
    return json.dumps(data, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')


def store(ws, data):
    """Writes data in <ws>/.work/cache/aiwp-cmds/profile-<sha12>.json unless that file already holds it (a temporary
    file in the same folder, renamed over, then mode 444), the folder made 700 when missing; returns the path. Raises
    Failed when it cannot be written."""
    text = canonical(data) + b'\n'
    folder = os.path.join(ws, CACHE)
    path = os.path.join(folder, f'profile-{hashlib.sha256(text).hexdigest()[:12]}.json')
    try:
        with open(path, 'rb') as handle:
            if handle.read() == text:
                return path
    except OSError:
        pass
    try:
        if not os.path.isdir(folder):
            os.makedirs(folder, exist_ok=True)
            os.chmod(folder, 0o700)
        fd, temp = tempfile.mkstemp(prefix='.profile-', suffix='.tmp', dir=folder)
        try:
            with os.fdopen(fd, 'wb') as handle:
                handle.write(text)
            os.chmod(temp, 0o444)
            os.replace(temp, path)
        except BaseException:
            if os.path.exists(temp):
                os.unlink(temp)
            raise
    except OSError as error:
        raise Failed(f'the profile cannot be stored in {folder}: {error.strerror or error}') from error
    return path


def parse(argv):
    """(root, components, secrets_cmd) of a render command line; raises Usage."""
    if not argv or argv[0] != 'render':
        raise Usage('the command is render (--help)')
    given = {'--root': None, '--components': None, '--secrets-cmd': None}
    rest = list(argv[1:])
    while rest:
        word = rest.pop(0)
        if word not in given:
            raise Usage(f'unknown argument: {word} (--help)')
        if not rest or not rest[0]:
            raise Usage(f'{word} needs a value')
        given[word] = rest.pop(0)
    for name in ('--root', '--components'):
        if given[name] is None:
            raise Usage(f'render needs {name} (--help)')
    root = os.path.realpath(given['--root'])
    if not os.path.isdir(root):
        raise Usage(f'--root is not a folder: {given["--root"]}')
    components = os.path.realpath(given['--components'])
    if not os.path.isfile(os.path.join(components, SOURCE)):
        raise Usage(f'--components holds no {SOURCE}: {given["--components"]}')
    return root, components, given['--secrets-cmd']


def main(argv):
    """Runs the command line; returns the exit code."""
    if argv[:1] in (['--help'], ['-h']):
        print(__doc__, end='')
        return 0
    try:
        root, components, secrets_cmd = parse(argv)
        profile = load(os.path.join(components, SOURCE))
        print(store(root, rendered(profile, root, components, secrets_cmd)))
    except Usage as error:
        print(f'error: {error}', file=sys.stderr)
        return 2
    except Failed as error:
        print(f'error: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
