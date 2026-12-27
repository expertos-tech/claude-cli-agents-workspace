"""One repository of a mark: what is kept of it (refs, symbolic refs, every object, the files of its git folder, its
index, its status) and how it is brought back by git: the objects a case added removed and those it lost fetched from
the store, the refs moved back in one update-ref transaction (every ref the mark lacks deleted, a ref lock a case left
removed first), the git folder's files and the index as marked. Usable alone with a Git of marks_git; the work tree's
files are marks_files' (apply)."""

import os

import marks_files
import marks_store
from marks_git import gitdir_of, words_of


def find_repos(root, targets):
    """The repositories below the targets of root, [rel, bare], parents before the repositories nested in them."""
    repos, _paths = marks_files.scan(root, targets)
    return sorted(repos, key=lambda r: (r[0].count('/'), r[0]))


def read_refs(git, words):
    """({ref: sha}, {ref: target}): the refs of a repository, and its symbolic refs apart."""
    out = git.out(*words, 'for-each-ref', '--format=%(refname)%00%(objectname)%00%(symref)')
    refs, symrefs = {}, {}
    for line in out.splitlines():
        name, sha, target = line.split('\0')
        if target:
            symrefs[name] = target
        else:
            refs[name] = sha
    return refs, symrefs


def all_objects(git, words):
    """The ids of every object of a repository, reachable or not, sorted."""
    out = git.out(*words, 'cat-file', '--batch-all-objects', '--batch-check=%(objectname)')
    return sorted(set(out.split()))


def object_files(gitdir):
    """Every file below the objects folder of a git folder (loose objects, packs, graphs), relative to it, sorted."""
    top = os.path.join(gitdir, 'objects')
    if not os.path.isdir(top):
        return []
    return sorted(rel for rel, kind in marks_files.listing(top).items() if kind != 'dir')


def meta(gitdir, fmt):
    """{rel: entry} of the git folder's own files (config, HEAD, hooks, info, logs, ...), all but marks_files.BY_GIT."""
    return marks_files.describe(gitdir, marks_files.listing(gitdir, marks_files.BY_GIT), fmt)


def index_lines(git, words, bare):
    """The index as `ls-files -s -v` says it: tag, mode, id, stage and path of each entry; none for a bare one."""
    if bare:
        return []
    return [line for line in git.out(*words, 'ls-files', '-s', '-v', '-z').split('\0') if line]


def status_lines(git, words, bare):
    """The status of a work tree, untracked and ignored files each named; none for a bare one."""
    if bare:
        return []
    out = git.out(*words, 'status', '--porcelain=v1', '-z', '--untracked-files=all', '--ignored')
    return [line for line in out.split('\0') if line]


def index_policy(git, words, gitdir, lines):
    """How the index comes back: 'head' when it is HEAD's tree with no flag (read again from HEAD), 'file' when it is
    anything else (its bytes kept), 'none' when there is no index file."""
    if not os.path.isfile(os.path.join(gitdir, 'index')):
        return 'none'
    plain = all(line.startswith('H ') and line.split('\t', 1)[0].split(' ')[3] == '0' for line in lines)
    born = git.ok(*words, 'rev-parse', '-q', '--verify', 'HEAD^{commit}')
    if plain and born and git.ok(*words, 'diff-index', '--cached', '--quiet', 'HEAD', '--'):
        return 'head'
    return 'file'


def observe(git, root, rel, bare, fmt, marked=()):
    """What a check compares of one repository: bare or not, refs, symbolic refs, the git folder's files, status,
    index, and how many of the marked object ids it lacks."""
    path = os.path.join(root, rel)
    words = words_of(path, bare)
    refs, symrefs = read_refs(git, words)
    return {
        'bare': bare,
        'refs': refs,
        'symrefs': symrefs,
        'meta': meta(gitdir_of(path, bare), fmt),
        'status': status_lines(git, words, bare),
        'index': index_lines(git, words, bare),
        'missing': len(marks_store.lacking(git, words, list(marked))),
    }


def read_repo(git, root, rel, bare, fmt):
    """What a mark keeps of one repository: observe's reading, its path, every object id, its object files and the
    policy of its index."""
    path = os.path.join(root, rel)
    entry = observe(git, root, rel, bare, fmt)
    entry['path'] = rel
    entry['objects'] = all_objects(git, words_of(path, bare))
    entry['object_files'] = object_files(gitdir_of(path, bare))
    entry['policy'] = 'none' if bare else index_policy(git, words_of(path, bare), gitdir_of(path, bare), entry['index'])
    return entry


def usable(git, root, rel, bare):
    """Whether a marked repository is at its path, of its kind, and git reads it."""
    path = os.path.join(root, rel)
    if not os.path.isdir(path) or os.path.islink(path):
        return False
    if marks_files.repo_kind(path, os.listdir(path)) != ('bare' if bare else 'work'):
        return False
    return git.ok(*words_of(path, bare), 'rev-parse', '--git-dir')


def remake(git, root, rel, bare):
    """Makes an empty repository at the path of a marked one that is gone or broken; restore fills it."""
    path = os.path.join(root, rel)
    marks_files.remove_tree(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    git.run('init', '-q', *(['--bare'] if bare else []), path)


def prune_objects(gitdir, keep):
    """Removes the files of the objects folder the mark lacks (what a case wrote: loose objects, packs, graphs), so the
    objects never grow until a gc runs by itself; returns how many."""
    top, kept, removed = os.path.join(gitdir, 'objects'), set(keep), 0
    for rel in object_files(gitdir):
        if rel not in kept:
            marks_files.writable(os.path.dirname(os.path.join(top, rel)))
            os.unlink(os.path.join(top, rel))
            removed += 1
    return removed


def drop_ref_locks(gitdir):
    """Removes the lock files a case left below refs/ (a ref it locked, as another git would): update-ref refuses a
    locked ref, and no ref name ends in .lock. Returns how many went."""
    removed = 0
    for top, _names, files in os.walk(os.path.join(gitdir, 'refs')):
        for name in files:
            if name.endswith('.lock'):
                os.unlink(os.path.join(top, name))
                removed += 1
    return removed


def restore_refs(git, words, refs, symrefs):
    """Brings the refs of a repository to the marked ones: one transaction deletes every ref the mark lacks (a case's
    new branches and tags), one moves the others to their marked ids; then the symbolic refs. Returns how many moved."""
    now, now_sym = read_refs(git, words)
    deletes = sorted([r for r in now if r not in refs] + [r for r in now_sym if r not in symrefs])
    if deletes:
        git.run(*words, 'update-ref', '--no-deref', '--stdin', data=''.join(f'delete {r}\n' for r in deletes).encode())
    updates = sorted(r for r, sha in refs.items() if now.get(r) != sha)
    if updates:
        lines = ''.join(f'update {r} {refs[r]}\n' for r in updates)
        git.run(*words, 'update-ref', '--no-deref', '--stdin', data=lines.encode())
    links = sorted(r for r, target in symrefs.items() if now_sym.get(r) != target)
    for ref in links:
        git.run(*words, 'symbolic-ref', ref, symrefs[ref])
    return len(deletes) + len(updates) + len(links)


def restore_index(git, path, entry, reader):
    """Brings the index of a work tree back: read from HEAD (policy head), its kept bytes (file), or none. The index
    of the case goes first, its entries' flags with it: a skip-worktree entry would stop git from reading HEAD over
    it."""
    if entry['bare']:
        return
    index = os.path.join(gitdir_of(path, False), 'index')
    if os.path.lexists(index):
        os.unlink(index)
    if entry['policy'] == 'head':
        git.run(*words_of(path, False), 'read-tree', 'HEAD')
        return
    if entry['policy'] == 'file':
        marks_files.put(index, ['file', 0o644, entry['index_blob']], reader([entry['index_blob']])[entry['index_blob']])


def restore(git, store, root, entry, fmt, reader):
    """Brings one marked repository back by git, made again first when it is gone or broken; True when made again.
    The git folder's files go first (a case may have broken its config) and again last (update-ref writes logs)."""
    path = os.path.join(root, entry['path'])
    words, gitdir = words_of(path, entry['bare']), gitdir_of(path, entry['bare'])
    remade = not usable(git, root, entry['path'], entry['bare'])
    if remade:
        remake(git, root, entry['path'], entry['bare'])
    marks_files.apply(gitdir, entry['meta'], meta(gitdir, fmt), reader)
    prune_objects(gitdir, entry['object_files'])
    marks_store.copy_objects(git, [f'--git-dir={store}'], words, marks_store.lacking(git, words, entry['objects']))
    drop_ref_locks(gitdir)
    restore_refs(git, words, entry['refs'], entry['symrefs'])
    restore_index(git, path, entry, reader)
    marks_files.apply(gitdir, entry['meta'], meta(gitdir, fmt), reader)
    return remade


def refresh(git, path):
    """Refreshes the stat data of a work tree's index after its files were written or touched."""
    git.run(*words_of(path, False), 'update-index', '-q', '--refresh', check=False)
