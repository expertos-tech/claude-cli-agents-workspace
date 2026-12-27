"""The lab folder: a temporary folder of the runner's own, in a place nothing versioned lives in, holding everything it
writes; the probe that tells whether commits can be made here; digests and JSON files whole or not at all."""

import hashlib
import json
import os
import shutil
import subprocess
import tempfile

MARKER = '.aiwp-parity-lab'
LEFT_OUT = ('tests', 'docs', 'tmp', '__pycache__', '.ruff_cache')
# What decides a recording; the other modules judge recordings, and a change of theirs only judges them again.
RECORDING = ('builders', 'closure', 'fresh', 'newside', 'profiles', 'reads', 'record', 'runs', 'slots', 'state',
             'store', 'suite', 'translate', 'trees', 'world')  # fmt: skip


class Refused(Exception):
    """The run cannot start: exit 2."""


def git(folder, *words):
    """(exit code, output) of a git question."""
    done = subprocess.run(['git', '-C', folder, *words], capture_output=True, text=True, stdin=subprocess.DEVNULL,
                          check=False)  # fmt: skip
    return done.returncode, done.stdout.strip()


def shown(repository, base, path):
    """The text of a file of the repository at a commit; None when the commit has no such file."""
    done = subprocess.run(['git', '-C', repository, 'show', f'{base}:{path}'], capture_output=True,
                          stdin=subprocess.DEVNULL, check=False)  # fmt: skip
    return done.stdout.decode('utf-8', 'replace') if done.returncode == 0 else None


def listed(repository, base, folder):
    """The names of the files directly in a folder of the repository at a commit, sorted ([] with no such folder)."""
    code, out = git(repository, 'ls-tree', '--name-only', f'{base}:{folder}')
    return sorted(out.splitlines()) if code == 0 and out else []


def temporary(path):
    """Whether a path lies strictly inside a temporary folder of this machine."""
    places = {os.path.realpath(place) for place in (tempfile.gettempdir(), '/tmp', '/var/tmp') if os.path.isdir(place)}
    return any(path != place and os.path.commonpath([path, place]) == place for place in places)


def ignored(path):
    """Whether git ignores a path in the repository that holds it."""
    folder = path
    while not os.path.isdir(folder):
        folder = os.path.dirname(folder)
    code, top = git(folder, 'rev-parse', '--show-toplevel')
    if code != 0:
        return False
    return path != os.path.realpath(top) and git(top, 'check-ignore', '-q', '--', os.path.join(path, MARKER))[0] == 0


def check(given):
    """The physical path of a lab folder that may be used: a new or an empty one, or one of the runner's own, in a
    temporary or git-ignored place. Raises Refused with the reason."""
    path = os.path.realpath(given)
    if os.path.lexists(path) and not os.path.isdir(path):
        raise Refused(f'the lab is not a folder: {given}')
    if not temporary(path) and not ignored(path):
        raise Refused(f'the lab must lie in a temporary folder or where git ignores it: {given}')
    if os.path.isdir(path) and os.listdir(path) and not os.path.isfile(os.path.join(path, MARKER)):
        raise Refused(f'the lab folder is not empty and not one of this runner (no {MARKER} in it): {given}')
    return path


def own(path):
    """Makes the lab folder and its marker."""
    os.makedirs(path, exist_ok=True)
    marker = os.path.join(path, MARKER)
    if not os.path.exists(marker):
        with open(marker, 'w', encoding='utf-8') as handle:
            handle.write('A lab of the parity runner of aiwp-cmds.sh: everything here is thrown away.\n')


def base_commit(repository, base):
    """The commit a base names; raises Refused for a repository or a base that cannot be read."""
    code, _ = git(repository, 'rev-parse', '--git-dir')
    if code != 0:
        raise Refused(f'not a git repository: {repository}')
    code, sha = git(repository, 'rev-parse', '-q', '--verify', f'{base}^{{commit}}')
    if code != 0:
        raise Refused(f'the base cannot be read in {repository}: {base}')
    return sha


def probe(lab, environment=None):
    """Whether an ordinary commit on main can be made here, in the environment given (default: this process's): '' or
    what git said. The scenarios make such commits, so a refusal here is theirs too. The probe's repository is made once
    and kept (<lab>/probe): each time, the sha of main is kept, a commit made on it, and main put back by git to the sha
    kept. A probe that cannot make its repository leaves nothing."""
    folder = os.path.join(lab, 'probe')
    identity = ['-c', 'user.name=t', '-c', 'user.email=t@example.com', '-c', 'commit.gpgsign=false']

    def git_said(*words):
        """'' or what git said to a command in the probe."""
        done = subprocess.run(['git', *words], cwd=folder, env=environment, capture_output=True, text=True,
                              stdin=subprocess.DEVNULL, check=False)  # fmt: skip
        return '' if done.returncode == 0 else ((done.stderr or done.stdout).strip() or f'exit {done.returncode}')

    def wrote(text):
        """Writes the probe's file."""
        with open(os.path.join(folder, 'file.txt'), 'w', encoding='utf-8') as handle:
            handle.write(text)

    if not os.path.isdir(os.path.join(folder, '.git')) or git_said('rev-parse', '--verify', '-q', 'refs/heads/main'):
        shutil.rmtree(folder, ignore_errors=True)
        os.makedirs(folder)
        wrote('probe\n')
        for words in (['init', '-q', '-b', 'main'], ['add', 'file.txt'], [*identity, 'commit', '-q', '-m', 'probe']):
            said = git_said(*words)
            if said:
                shutil.rmtree(folder, ignore_errors=True)
                return said
    kept = subprocess.run(['git', 'rev-parse', 'refs/heads/main'], cwd=folder, env=environment, capture_output=True,
                          text=True, check=False).stdout.strip()  # fmt: skip
    wrote('probe again\n')
    said = git_said('add', 'file.txt') or git_said(*identity, 'commit', '-q', '-m', 'probe again')
    back = git_said('update-ref', 'refs/heads/main', kept) or git_said('read-tree', '--reset', '-u', 'HEAD')
    if back:
        shutil.rmtree(folder, ignore_errors=True)
    return said or back


def files_below(folder, left_out=LEFT_OUT):
    """The files of a folder, relative, sorted, without the folders left out."""
    found = []
    for top, names, files in os.walk(folder):
        names[:] = sorted(name for name in names if name not in left_out)
        found += [os.path.relpath(os.path.join(top, name), folder) for name in files]
    return sorted(found)


def digest(pairs):
    """A short digest of (name, bytes) pairs."""
    made = hashlib.sha256()
    for name, data in pairs:
        made.update(f'{name}\0{len(data)}\0'.encode())
        made.update(data)
    return made.hexdigest()[:16]


def read(path):
    """The bytes of a file."""
    with open(path, 'rb') as handle:
        return handle.read()


def write_json(path, value):
    """Writes a JSON file, whole or not at all."""
    temp = f'{path}.{os.getpid()}.part'
    with open(temp, 'w', encoding='utf-8') as handle:
        json.dump(value, handle, indent=1, sort_keys=True)
        handle.write('\n')
    os.replace(temp, path)


def read_json(path):
    """A JSON file, or None when it is not there or is not whole."""
    try:
        with open(path, encoding='utf-8') as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return None


def remove(path):
    """Removes a folder of the lab, a read-only tree included."""
    if not os.path.lexists(path):
        return
    for top, names, _ in os.walk(path):
        for name in [top, *(os.path.join(top, n) for n in names)]:
            if not os.path.islink(name):
                try:
                    os.chmod(name, 0o755)
                except OSError:
                    pass
    shutil.rmtree(path)
