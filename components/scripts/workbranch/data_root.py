"""A data root in the repository that holds it: where it is (locate), the paths under it, the index program run on it,
and the copies of it a check reads, each made at a commit with the working tree left alone.

The data root is a folder of the repository (data_root 'data' in it) or the repository itself ('.'); its index is a
<collection>/index.json in a folder of it. The index program (index_py) is a Python file run as python3 -I -B
<index_py> --root <data root> [<index_args>] <command>, or a list, the argv it is started with (common.program_argv).
remote_copy extracts the data root at a commit inside the repository's own git folder; view_copy makes a temporary
repository of its own that keeps the repository's tracking refs of a remote, so an index program's in-progress view
reads there as in a clone (the docstring of ./transition.py, "The copies of a data root the checks read").

Used alone, with the folder above ./workbranch/ on sys.path; nothing runs on import:

    import shutil

    from workbranch.data_root import item_in, locate, remote_copy

    top, rel = locate('/srv/acme', 'data')
    tmp, copy = remote_copy(top, 'origin/developer', rel, 'data')
    try:
        print(item_in('/opt/index.py', copy, 'request:billing-api') if copy else 'no data root there')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
"""

import json
import os
import shutil
import subprocess
import tempfile

from . import common


def index_run(index_py, data, *args):
    """Runs the index program (index_py: a path or an argv, common.program_argv) with --root <data> <args> and returns
    its CompletedProcess (text, captured)."""
    return subprocess.run(
        common.program_argv(index_py, '--root', data, *args),
        capture_output=True,
        text=True,
        check=False,
        timeout=300,
    )


class NotARepository(common.Usage):
    """A repo given to locate that is not the top of a git work tree."""


def locate(repo, data_root):
    """(the repository's physical top, the data root's path relative to it, '.' for the top itself). data_root is
    absolute or relative to repo. Raises NotARepository for a repo that is not the top of a git work tree,
    common.Usage for a data root outside it or missing."""
    top = common.physical(repo)
    if top is None:
        raise common.Usage(f'not a folder: {repo}')
    done = common.git(top, 'rev-parse', '--show-toplevel', check=False)
    if done.returncode != 0 or os.path.realpath(done.stdout.strip()) != top:
        raise NotARepository(f'not the top of a git work tree: {repo}')
    data = common.physical(data_root if os.path.isabs(data_root) else os.path.join(top, data_root))
    if data is None or not common.inside(data, top):
        raise common.Usage(f'the data root is no folder of {repo}: {data_root}')
    return top, os.path.relpath(data, top).replace(os.sep, '/')


def prefix_of(rel):
    """The prefix of the paths under a data root, relative to the repository: '' for '.', else '<rel>/'."""
    return '' if rel == '.' else rel + '/'


def tree_of(base, rel):
    """The tree-ish of the data root at the commit base."""
    return f'{base}^{{tree}}' if rel == '.' else f'{base}:{rel}'


def under(path, rel):
    """Whether a path relative to the repository lies under the data root rel."""
    return rel == '.' or path.startswith(prefix_of(rel))


def index_files(status, rel):
    """The index.json files of the data root (<data root>/<collection>/index.json) among the paths of a status_map."""
    prefix = prefix_of(rel)
    return sorted(
        p for p in status if p.startswith(prefix) and p.endswith('/index.json') and '/' not in p[len(prefix) : -11]
    )


def has_index(repo, base, rel):
    """Whether the data root at the commit base holds an index: a <collection>/index.json in a folder of it."""
    tree = tree_of(base, rel)
    done = common.git(repo, 'ls-tree', '-d', '--name-only', tree, check=False)
    if done.returncode != 0:
        return False
    for name in done.stdout.splitlines():
        if common.git(repo, 'cat-file', '-e', f'{base}:{prefix_of(rel)}{name}/index.json', check=False).returncode == 0:
            return True
    return False


def item_in(index_py, data, spec, index_args=()):
    """The item of the index of the data root for spec, or None."""
    try:
        return json.loads(index_run(index_py, data, *index_args, 'show', spec, '--json').stdout)['item']
    except (ValueError, KeyError, TypeError):
        return None


def remote_copy(repo, base, rel, name):
    """Extracts the data root at the commit base into a new temporary folder inside the repository's own git folder
    (never the system's temporary folder): returns (the folder, the copy's data root <folder>/<name>, or None when
    base is None or holds no data root there). The caller removes the folder. Raises common.Refused when git cannot
    extract it (the folder removed)."""
    gitdir = common.out(repo, 'rev-parse', '--absolute-git-dir')
    tmp = tempfile.mkdtemp(prefix='workbranch-index.', dir=gitdir)
    if base is None:
        return tmp, None
    tree = tree_of(base, rel)
    if common.out(repo, 'cat-file', '-t', tree, check=False) != 'tree':
        return tmp, None
    dest = os.path.join(tmp, name)
    env = {'GIT_INDEX_FILE': os.path.join(tmp, '.index')}
    try:
        common.git(repo, 'read-tree', tree, env=env)
        common.git(repo, 'checkout-index', '-a', f'--prefix={dest}/', env=env)
    except common.Refused:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    os.remove(env['GIT_INDEX_FILE'])
    os.makedirs(dest, exist_ok=True)
    return tmp, dest


def view_copy(repo, tip, rel, remote, leave=()):
    """A copy of the data root at the commit tip that keeps the in-progress view: a temporary repository of its own
    (a new folder of the system's temporary folder, never inside a git folder) named as repo's top, sharing repo's
    objects (no object copied), with repo's tracking refs of remote as repo holds them (refs/remotes/<remote>/*, never
    fetched from the remote; those of the branches in leave left out) and HEAD detached at tip, the data root alone
    checked out. An index program run there sees a work tree and those refs, so it counts the work branches of the
    remote as a clone of repo would (a detached HEAD skips none of them). For a check that decides before anything
    is created; remote_copy stays for everything else. Returns (the folder, the copy's data root, or None when tip is
    None or holds no data root there); the caller removes the folder. Raises common.Refused when git cannot make it
    (the folder removed)."""
    top = common.out(repo, 'rev-parse', '--show-toplevel')
    tmp = tempfile.mkdtemp(prefix='workbranch-view.')
    if tip is None or common.out(repo, 'cat-file', '-t', tree_of(tip, rel), check=False) != 'tree':
        return tmp, None
    copy = os.path.join(tmp, os.path.basename(top))
    try:
        common.git(tmp, 'init', '-q', copy)
        objects = common.out(repo, 'rev-parse', '--path-format=absolute', '--git-path', 'objects')
        alternates = common.out(copy, 'rev-parse', '--path-format=absolute', '--git-path', 'objects/info/alternates')
        os.makedirs(os.path.dirname(alternates), exist_ok=True)
        with open(alternates, 'w', encoding='utf-8') as handle:
            handle.write(objects + '\n')
        tracking = f'refs/remotes/{remote}/'
        if common.out(repo, 'for-each-ref', '--count=1', '--format=%(refname)', tracking):
            common.git(copy, 'fetch', '-q', '--no-tags', top, f'+{tracking}*:{tracking}*')
        for branch in leave:
            common.git(copy, 'update-ref', '-d', f'{tracking}{branch}', check=False)
        common.git(copy, 'update-ref', '--no-deref', 'HEAD', tip)
        common.git(copy, 'checkout', '-q', tip, '--', rel)
    except (common.Refused, OSError) as error:
        shutil.rmtree(tmp, ignore_errors=True)
        raise common.Refused(f'the copy of the data root at {tip[:12]} could not be made ({error})') from error
    return tmp, os.path.normpath(os.path.join(copy, rel))
