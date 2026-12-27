"""The moves of the index of a data root kept in the work repository (data root in work), made inside a work branch.

A move of such an index (a start, the birth of a request in progress, a put back, a drop, an archive, a repair) is a
commit of a work branch path, never of the root or its base branch: commit writes the move with the operation given (a
transition.Move filled as transition.commit's operations fill it), checks the probe of that commit with the index
program's shape (that move and nothing else) before HEAD moves, then commits its paths alone (git commit --only) on the
path's branch, where the path's own hooks run (its post-commit pushes the branch). A file of the move with changes not
committed before it (another session's) refuses; any other file not committed stays as it is, never in the commit. A
refusal puts back what the operation wrote, and the person's bytes of those files.

resolve_items finishes a merge of the base into a work branch that stopped only on the files of indexed items that moved
differently on the two sides (a rename on each side): each such file is kept where the merged index names it, the other
paths go, and the merge is committed; a path changed on both sides (a content conflict) leaves the merge stopped for the
person.

Everything comes as a parameter: the path, the data root relative to it, the index program and its global options.
"""

import os

from . import common, requests, transition


def head_branch(path):
    """The branch HEAD of the path is on, or '' for a detached HEAD."""
    return common.out(path, 'symbolic-ref', '-q', '--short', 'HEAD', check=False)


def unclean(path, branch, rel, place=None):
    """Why the path cannot take a move of the index now, one line each: HEAD off its branch, an index.json of the data
    root with changes not committed (with place, one line naming the path: dirty_line)."""
    problems = []
    head = head_branch(path)
    if head != branch:
        problems.append(f'{path} is on {head or "a detached HEAD"}, not {branch}: git switch {branch} there first')
    status = transition.status_map(path)
    files = transition.index_files(status, rel)
    if files and place:
        problems.append(dirty_line(place, {file: status[file] for file in files}))
    elif files:
        problems += [f"{file} has changes not committed (another session's?): commit it by path first"
                     for file in files]  # fmt: skip
    return problems


def dirty_line(place, status):
    """The refusal of a move whose files have changes not committed in the path, naming it: place (the path as shown,
    the command to run again); status: {path: its two status letters}."""
    shown, again = place
    lines = ';'.join(f'{letters} {path}' for path, letters in sorted(status.items()))
    return (
        f'the clone {shown} has changes not committed in what the commit would hold ({lines}): commit or restore '
        f'them, then {again} again'
    )


def commit(path, rel, branch, title, operation, index_py, *, body='', checks=None, agent_marker=False, index_args=(),
           say=None, place=None):  # fmt: skip
    """Makes one move of the index of the data root <path>/<rel> a commit of branch at path. checks(copy): the
    problems read on a copy of the data root at HEAD (removed after); operation(move): writes the move on <path>/<rel>
    (transition.Move). place: (the path as shown, the command to run again), so a file of the move with changes not
    committed refuses naming the path (dirty_line); None: naming each file. Returns None when the operation has
    nothing to move, else {'sha', 'title', 'said' (the shape line), 'output' (what the commit and its hooks printed)}.
    Raises common.Refused with every reason, what the operation wrote put back and nothing committed."""
    say = say or (lambda line: None)
    data = os.path.join(path, rel) if rel != '.' else path
    name = os.path.basename(data)
    problems = unclean(path, branch, rel, place)
    base = common.rev(path, 'HEAD')
    if base is None:
        problems.append(f'{branch} has no commit at {path}')
    if not problems and checks is not None:
        tmp, copy = transition.remote_copy(path, base, rel, name)
        try:
            problems += list(checks(copy) or []) if copy else [f'{branch} holds no data root at {rel}']
        finally:
            transition.shutil.rmtree(tmp, ignore_errors=True)
    if problems:
        raise transition.refusal(f'{title}: nothing was committed or pushed', problems)
    before = transition.Before(path, rel)
    move = transition.Move(title, body)
    try:
        operation(move)
    except common.Refused as exc:
        own = transition.written(path, rel, before, move.items, index_py, base, name, index_args)
        transition.rollback(path, rel, branch, base, before, None, own, say)
        raise transition.refusal(f'{title} was refused by the operation: nothing was committed or pushed',
                                 [exc]) from exc  # fmt: skip
    if move.nothing:
        return None
    own = transition.written(path, rel, before, move.items, index_py, base, name, index_args)

    def undo(problems, what):
        """Puts back what the operation wrote and refuses with the problems."""
        transition.rollback(path, rel, branch, base, before, None, own, say)
        return transition.refusal(f'{move.title}: {what}', problems)

    if not move.shape:
        raise undo(['the operation named no shape'], 'nothing was committed or pushed')
    dirty = [p for p in own if p in before.status]
    if dirty and place:
        raise undo([dirty_line(place, {p: before.status[p] for p in dirty})], 'nothing was committed or pushed')
    if dirty:
        raise undo(dirty, "files of this move had changes not committed (another session's?), kept as they were; "
                          'commit them by path first; nothing was committed or pushed')  # fmt: skip
    present = [p for p in own if os.path.lexists(os.path.join(path, p))
               or common.git(path, 'cat-file', '-e', f'HEAD:{p}', check=False).returncode == 0]  # fmt: skip
    if not present:
        raise undo(['nothing of the move is on disk or in HEAD'], 'nothing was committed or pushed')
    message = move.message(agent_marker)
    gitdir = common.out(path, 'rev-parse', '--absolute-git-dir')
    scratch = transition.tempfile.mkdtemp(prefix='workbranch-move.', dir=gitdir)
    env = {'GIT_INDEX_FILE': os.path.join(scratch, 'index')}
    try:
        common.git(path, 'read-tree', base, env=env)
        common.git(path, 'add', '-A', '--', *present, env=env)
        tree = common.out(path, 'write-tree', env=env)
        probe = common.out(path, 'commit-tree', tree, '-p', base, stdin=message + '\n')
    except common.Refused as error:
        raise undo([error], 'nothing was committed or pushed') from error
    finally:
        transition.shutil.rmtree(scratch, ignore_errors=True)
    problems, said = transition._shape(path, rel, base, probe, move.shape, index_py, index_args)
    if problems:
        raise undo(problems, 'the commit is not only that move (above): nothing was committed or pushed; the move '
                             'written was put back')  # fmt: skip
    common.git(path, 'add', '-A', '--', *present, check=False)
    done = common.git(path, 'commit', '-q', '-m', message, '--only', '--', *present, check=False)
    output = (done.stdout + done.stderr).strip()
    if done.returncode != 0:
        raise undo([output or f'git commit: exit {done.returncode}'], 'the commit failed: nothing was committed')
    sha = common.rev(path, 'HEAD')
    if common.out(path, 'rev-parse', f'{sha}^{{tree}}') != tree:
        say(f'attention: the commit of {move.title} at {path} holds more than its probe (a git hook?): {sha[:12]}')
    return {'sha': sha, 'title': move.title, 'said': said, 'output': output}


def unmerged(path):
    """{path: the set of its stages} of every path git holds unmerged."""
    found = {}
    for line in common.out(path, 'ls-files', '-u', '-z', check=False).split('\0'):
        meta, _, file = line.partition('\t')
        if file:
            found.setdefault(file, set()).add(meta.split()[-1])
    return found


def item_paths(path, rel, index_py, files, index_args=()):
    """The paths, relative to the path, where the index of <path>/<rel> as it is on disk names the items whose files
    are among files (an item: the file's name less .md, a request or a plan), or None when one cannot be read."""
    data = os.path.join(path, rel) if rel != '.' else path
    named = set()
    for file in files:
        stem = os.path.splitext(os.path.basename(file))[0]
        for kind in ('request', 'plan'):
            code, item, _ = requests.show(index_py, data, f'{kind}:{stem}', index_args)
            if code == 0:
                named.add(requests.in_repo(rel, item.get('path', '')))
                break
        else:
            return None
    return named


def resolve_items(path, rel, index_py, message, index_args=()):
    """Finishes a merge stopped only on files of indexed items under the data root <path>/<rel> that moved differently
    on the two sides: each kept where the merged index (on disk, its conflict resolved by the driver) names it, with the
    content of the side that has it there, the other paths removed, then the merge committed with message. Returns
    (True, '') when it committed; (False, why) when it leaves the merge as it is: a path outside the data root, an
    index.json still in conflict, a path changed on both sides (a content conflict), an item the index cannot show."""
    found = unmerged(path)
    if not found:
        return False, 'nothing is in conflict'
    prefix = transition.prefix_of(rel)
    for file, stages in sorted(found.items()):
        if not file.startswith(prefix) or not file.endswith('.md'):
            return False, f'{file} is in conflict and is no file of an item of the index'
        if {'2', '3'} <= stages:
            return False, f'{file} changed on both sides (a content conflict): resolve it by hand'
    named = item_paths(path, rel, index_py, found, index_args)
    if named is None:
        return False, 'the merged index does not name every item in conflict'
    for file, stages in sorted(found.items()):
        if file in named:
            common.git(path, 'checkout', '--theirs' if '3' in stages else '--ours', '--', file)
            common.git(path, 'add', '--', file)
        else:
            common.git(path, 'rm', '-q', '-f', '--ignore-unmatch', '--', file)
    if unmerged(path):
        return False, 'paths stay in conflict after the files of the items were placed'
    done = common.git(path, 'commit', '-q', '--no-edit', '-m', message, check=False)
    if done.returncode != 0:
        return False, (done.stdout + done.stderr).strip() or f'git commit: exit {done.returncode}'
    return True, ''
