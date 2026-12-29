"""The moves of the index of a data root kept in the work repository (data root in work), made inside a work branch.

A move of such an index (a start, the birth of a request in progress, a put back, a drop, an archive, a repair) is a
commit of a work branch path, never of the root or its base branch: commit writes the move with the operation given (a
transition.Move filled as transition.commit's operations fill it), checks the probe of that commit with the index
program's shape (that move and nothing else) before HEAD moves, then commits its paths alone (git commit --only) on the
path's branch, where the path's own hooks run (its post-commit pushes the branch). A file of the move with changes not
committed before it (another session's) refuses; any other file not committed stays as it is, never in the commit. A
refusal puts back what the operation wrote, and the person's bytes of those files.

resolve_items completes a merge into a work branch that stopped only on the files of indexed items, of collections whose
index.json the index's merge driver merges (git check-attr), decided by the index paths: an item its index puts at
different paths on the two sides (moved two ways, or moved on one side and edited on the other) is kept where the merged
index names it, from the side that has it there, the other paths go, and the merge is committed with the message given;
an item both sides hold at the same path (a content conflict of its text) leaves the merge stopped for the person. It
prints nothing: it returns the items it kept, which resolved_lines says.

Everything comes as a parameter: the path, the data root relative to it, the index program and its global options, the
name of the merge driver.
"""

import os
import shutil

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


# The side of a stopped merge an item's file is kept from (resolve_items): the commit merged in, the branch, a stage of
# the conflict.
THEIRS, OURS, MERGE = 'theirs', 'ours', 'merge'
# The kinds of item a file of a collection can be, tried in this order.
KINDS = ('request', 'plan')


def declared(path, index, merged_by):
    """Whether git declares the index file (a path relative to the work path) merged by the driver named merged_by
    (git check-attr merge); False with no driver named."""
    if not merged_by:
        return False
    said = common.out(path, 'check-attr', 'merge', '--', index, check=False)
    return said.endswith(f': merge: {merged_by}')


def conflict_items(path, rel, found, merged_by):
    """({(collection, name): [its paths]}, problems) of the paths a stopped merge left unmerged (found: unmerged's):
    each must be the file of an item, <data root>/<collection>/.../<name>.md, whose collection's index.json is declared
    merged by the driver merged_by (declared); any other path, an index.json still unmerged among them, is one problem
    "<path> (not the file of an item of an index)"."""
    prefix = transition.prefix_of(rel)
    items, problems = {}, []
    for file in sorted(found):
        parts = file[len(prefix) :].split('/') if file.startswith(prefix) else []
        index = f'{prefix}{parts[0]}/index.json' if parts else ''
        if len(parts) < 2 or not file.endswith('.md') or not declared(path, index, merged_by):
            problems.append(f'{file} (not the file of an item of an index)')
            continue
        items.setdefault((parts[0], os.path.basename(file)[: -len('.md')]), []).append(file)
    return items, problems


def item_place(index_py, data, rel, name, index_args=()):
    """(spec, the path of its file relative to the work path) of the item of that name, a request or a plan, in the
    index of the data root at data (the work path's, or a copy of it at a commit), or None when it names none; rel:
    the data root relative to the work path."""
    if data is None:
        return None
    for kind in KINDS:
        code, item, _ = requests.show(index_py, data, f'{kind}:{name}', index_args)
        if code == 0:
            return f'{kind}:{name}', requests.in_repo(rel, item.get('path', ''))
    return None


def kept_side(where, theirs, ours, stages):
    """The side an item's file is kept from, at where (the path its merged index names): THEIRS when the commit merged
    in names it there (theirs: its (spec, path), or None), OURS when the branch does (ours), else MERGE when the
    conflict left a stage 3 or 2 there (stages: the stages of where); None when no side holds it."""
    if theirs and theirs[1] == where:
        return THEIRS
    if ours and ours[1] == where:
        return OURS
    return MERGE if stages & {'2', '3'} else None


def place(path, side, where, stages):
    """Writes the file of an item at where, from its side (kept_side), and stages it."""
    if side == THEIRS:
        common.git(path, 'checkout', 'MERGE_HEAD', '--', where)
    elif side == OURS:
        common.git(path, 'checkout', 'HEAD', '--', where)
    else:
        common.git(path, 'checkout', '--theirs' if '3' in stages else '--ours', '--', where)
    common.git(path, 'add', '--', where)


def remove(path, file):
    """Removes one more copy of an item's file from the merge (the index and the disk), and its folder once empty."""
    common.git(path, 'rm', '-q', '-f', '--ignore-unmatch', '--', file, check=False)
    full = os.path.join(path, file)
    if os.path.lexists(full):
        os.remove(full)
    try:
        os.rmdir(os.path.dirname(full))
    except OSError:
        pass


def resolution(path, rel, index_py, found, items, index_args=()):
    """(the plan, problems) of the items of a stopped merge (items: conflict_items'): for each, (spec, side, where, the
    other paths to remove), read from its index path in the merged working tree (where), at MERGE_HEAD (theirs) and at
    HEAD (ours). A problem, one each: an item no merged index names; the same path on both sides, "<path> (a content
    conflict of the file, not a move: resolve it by hand)"; a path its merged index names that no side holds."""
    data = os.path.join(path, rel) if rel != '.' else path
    name = os.path.basename(os.path.normpath(data))
    plan, problems, copies = [], [], {}
    try:
        for rev in ('MERGE_HEAD', 'HEAD'):
            copies[rev] = transition.remote_copy(path, common.rev(path, rev), rel, name)
        for (_, item), files in sorted(items.items()):
            merged = item_place(index_py, data, rel, item, index_args)
            if merged is None:
                problems.append(f'{files[0]} ({item} is in no merged index)')
                continue
            spec, where = merged
            theirs, ours = (item_place(index_py, copies[rev][1], rel, item, index_args) for rev in copies)
            if theirs and ours and theirs[1] == ours[1]:
                problems.append(f'{ours[1]} (a content conflict of the file, not a move: resolve it by hand)')
                continue
            side = kept_side(where, theirs, ours, found.get(where, set()))
            if side is None:
                problems.append(f'{where} (no side holds the path its merged index names)')
                continue
            others = sorted({*files, *(found_at[1] for found_at in (theirs, ours) if found_at)} - {where})
            plan.append((spec, side, where, others))
    finally:
        for tmp, _ in copies.values():
            shutil.rmtree(tmp, ignore_errors=True)
    return plan, problems


def resolve_items(path, rel, index_py, message, index_args=(), merged_by=None):
    """Completes a merge stopped only on the files of indexed items under the data root <path>/<rel>, the items the
    index driver merged two ways kept where the merged index names them: every path left unmerged is the file of an item
    of a collection whose index.json is declared merged by the driver merged_by and is merged (conflict_items); each
    item kept at the path its merged index names, from the commit merged in when that is its path there, from the branch
    when that is its path here, else from the stage 3, then 2, the merge left there (resolution); its other copies
    removed, all staged; then the merge committed with message (never git's default). Nothing is printed. Returns (True,
    '', kept) when it committed, kept the items placed, [(spec, side, path)], side THEIRS, OURS or MERGE (resolved_lines
    says them); (False, why, []) when it leaves the merge as it is, why "the merge in <path> has no conflict left to
    resolve", or "the merge in <path> stays stopped: paths left unmerged that are no file of an item of a merged index:"
    and a line "  <path> (<reason>)" per path (a path that is no such file, an item that did not move two ways, a
    content conflict, or that no merged index names); (False, why, kept) when paths stay unmerged after the files were
    placed ("the merge in <path> still has paths unmerged") or the commit fails (what git said, then "the commit of the
    merge failed in <path> (above): the resolution is staged"), the resolution staged."""
    found = unmerged(path)
    if not found:
        return False, f'the merge in {path} has no conflict left to resolve', []
    items, problems = conflict_items(path, rel, found, merged_by)
    plan, more = resolution(path, rel, index_py, found, items, index_args) if not problems else ([], [])
    problems += more
    if problems:
        head = f'the merge in {path} stays stopped: paths left unmerged that are no file of an item of a merged index:'
        return False, '\n  '.join([head, *problems]), []
    for _, side, where, others in plan:
        place(path, side, where, found.get(where, set()))
        for other in others:
            remove(path, other)
    kept = [(spec, side, where) for spec, side, where, _ in plan]
    if unmerged(path):
        return False, f'the merge in {path} still has paths unmerged', kept
    done = common.git(path, 'commit', '-q', '-m', message, check=False)
    if done.returncode != 0:
        said = (done.stdout + done.stderr).strip() or f'git commit: exit {done.returncode}'
        return False, f'{said}\nthe commit of the merge failed in {path} (above): the resolution is staged', kept
    return True, '', kept


def resolved_lines(kept, theirs):
    """The line of each item resolve_items kept (kept: its [(spec, side, path)]): "resolved: <spec> kept as <theirs>
    has it: <path>" (theirs: how the commit merged in is named), "resolved: <spec> kept as this branch has it:
    <path>", "resolved: <spec> kept as the merge left it: <path>"."""
    said = {THEIRS: f'as {theirs} has it', OURS: 'as this branch has it', MERGE: 'as the merge left it'}
    return [f'resolved: {spec} kept {said[side]}: {where}' for spec, side, where in kept]
