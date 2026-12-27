"""The store of marks: one bare repository, made once, where no gc runs by itself. A mark <name> is, under
refs/marks/<name>/, the refs of every repository it marked (_r<n>/..., _h<n> for a detached HEAD) and one state commit
(_state) whose tree holds manifest.json and blobs/<id> of every file it keeps; every object of every repository marked
is copied in. Usable alone with a Git of marks_git: init_store, write_blobs, write_state, read_state, blobs, names,
drop, and copy_objects between any two repositories."""

import json
import os
import re

from marks_git import MarkError

ROOT = 'refs/marks/'
# Raised when the manifest changes shape: a store's marks of another format are refused, never misread.
FORMAT = 1
COMPONENT = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]*')


def check_name(name):
    """Raises ValueError unless name is a mark name: components of letters, digits, '.', '_' and '-' joined by '/',
    each starting with a letter or a digit, none holding '..' or ending in '.' or '.lock'."""
    for part in name.split('/'):
        if not COMPONENT.fullmatch(part) or '..' in part or part.endswith(('.', '.lock')):
            raise ValueError(f'not a mark name: {name!r} (letters, digits, ".", "_", "-", parts joined by "/")')


def is_store(git, store):
    """Whether the path is a bare repository."""
    if not os.path.isdir(store):
        return False
    done = git.run('--git-dir', store, 'rev-parse', '--is-bare-repository', check=False)
    return done.returncode == 0 and done.stdout.strip() == b'true'


def init_store(git, store, dry_run=False):
    """Makes the store when it is missing: 'created' ('would create' with dry_run), or 'exists'."""
    if is_store(git, store):
        return 'exists'
    if os.path.lexists(store) and (not os.path.isdir(store) or os.listdir(store)):
        raise MarkError(f'{store} exists and is no store (a bare repository)')
    if dry_run:
        return 'would create'
    git.run('init', '-q', '--bare', store)
    for key, value in (('gc.auto', '0'), ('maintenance.auto', 'false'), ('core.logAllRefUpdates', 'false')):
        git.run('--git-dir', store, 'config', key, value)
    return 'created'


def object_format(git, words):
    """The object format of a repository: sha1 or sha256."""
    return git.out(*words, 'rev-parse', '--show-object-format').strip() or 'sha1'


def lacking(git, words, shas):
    """The ids of shas a repository does not hold."""
    if not shas:
        return []
    out = git.out(*words, 'cat-file', '--batch-check=%(objectname)', data=''.join(f'{s}\n' for s in shas).encode())
    return [line.split()[0] for line in out.splitlines() if line.endswith(' missing')]


def copy_objects(git, source, target, shas):
    """Copies the objects named (ids) from one repository to another (their git words) in one pack; returns how many."""
    if not shas:
        return 0
    pack = git.run(*source, 'pack-objects', '-q', '--stdout', data=''.join(f'{s}\n' for s in shas).encode()).stdout
    git.run(*target, 'index-pack', '--stdin', data=pack)
    return len(shas)


def write_blobs(git, store, files, payloads):
    """Writes the files (absolute paths) and the payloads (bytes) into the store as blobs; returns their ids, the files'
    first, in the order given."""
    shas = []
    if files:
        if any('\n' in f for f in files):
            raise MarkError('a path holding a newline cannot be marked')
        listed = b''.join(os.fsencode(f) + b'\n' for f in files)
        shas = git.out('--git-dir', store, 'hash-object', '-w', '--no-filters', '--stdin-paths', data=listed).split()
    for data in payloads:
        shas.append(git.out('--git-dir', store, 'hash-object', '-w', '--no-filters', '--stdin', data=data).strip())
    return shas


def write_state(git, store, name, manifest, blob_ids, refs):
    """Records the mark: its state commit (manifest.json, and blobs/<id> for each id of blob_ids, already in the store)
    and its refs ([suffix, sha]: refs/marks/<name>/<suffix>); a mark of that name is replaced. Returns the commit."""
    data = json.dumps(manifest, sort_keys=True, separators=(',', ':')).encode()
    kept = git.out('--git-dir', store, 'hash-object', '-w', '--stdin', data=data).strip()
    entries = [f'100644 blob {kept}\tmanifest.json\n']
    if blob_ids:
        listed = ''.join(f'100644 blob {s}\t{s}\n' for s in sorted(blob_ids)).encode()
        folder = git.out('--git-dir', store, 'mktree', data=listed).strip()
        entries.append(f'040000 tree {folder}\tblobs\n')
    tree = git.out('--git-dir', store, 'mktree', data=''.join(entries).encode()).strip()
    commit = git.out('--git-dir', store, 'commit-tree', tree, '-m', f'repo-marks {name}').strip()
    drop(git, store, name)
    lines = [f'update {ROOT}{name}/_state {commit}\n'] + [f'update {ROOT}{name}/{s} {sha}\n' for s, sha in refs]
    git.run('--git-dir', store, 'update-ref', '--stdin', data=''.join(lines).encode())
    return commit


def read_state(git, store, name):
    """The manifest of a mark, or None when the store has no such mark."""
    if not is_store(git, store):
        return None
    done = git.run('--git-dir', store, 'cat-file', 'blob', f'{ROOT}{name}/_state:manifest.json', check=False)
    if done.returncode != 0:
        return None
    manifest = json.loads(done.stdout)
    if manifest.get('format') != FORMAT:
        raise MarkError(f'the mark {name} has the format {manifest.get("format")}, not {FORMAT}: mark it again')
    return manifest


def blobs(git, store, shas):
    """{id: bytes} of the blobs named, read from the store in one call; one missing raises MarkError."""
    if not shas:
        return {}
    out = git.run('--git-dir', store, 'cat-file', '--batch', data=''.join(f'{s}\n' for s in shas).encode()).stdout
    found, at = {}, 0
    for sha in shas:
        end = out.index(b'\n', at)
        head = out[at:end].split()
        if len(head) != 3:
            raise MarkError(f'the store lacks the blob {sha}')
        size = int(head[2])
        found[sha] = out[end + 1 : end + 1 + size]
        at = end + 2 + size
    return found


def mark_refs(git, store, name):
    """The refs of the store that belong to the mark (not those of a mark named below it)."""
    prefix = f'{ROOT}{name}/'
    out = git.out('--git-dir', store, 'for-each-ref', '--format=%(refname)', f'{ROOT}{name}')
    return [ref for ref in out.splitlines() if ref.startswith(prefix) and ref[len(prefix) :].startswith('_')]


def drop(git, store, name, dry_run=False):
    """Deletes the refs of a mark (its objects stay until someone runs a gc there); whether it existed."""
    if not is_store(git, store):
        return False
    refs = mark_refs(git, store, name)
    if refs and not dry_run:
        git.run('--git-dir', store, 'update-ref', '--stdin', data=''.join(f'delete {r}\n' for r in refs).encode())
    return bool(refs)


def names(git, store, prefix=''):
    """The names of the marks of the store, sorted; those starting with prefix only when given."""
    if not is_store(git, store):
        return []
    out = git.out('--git-dir', store, 'for-each-ref', '--format=%(refname)', 'refs/marks/')
    found = (ref[len(ROOT) : -len('/_state')] for ref in out.splitlines() if ref.endswith('/_state'))
    return sorted(name for name in found if name.startswith(prefix) and is_name(name))


def is_name(name):
    """Whether name is a mark name (check_name): a ref of a marked repository ending in /_state never reads as one."""
    try:
        check_name(name)
    except ValueError:
        return False
    return True
