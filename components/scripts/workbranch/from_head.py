"""commit_from_head: one transition commit of a data root in a repository of its own, built from what HEAD holds, never
from the working tree: of the index file of one item (the steps of a request, with the item's file when it was edited)
or of the moves an operation names (a release); and the way the working tree follows the new HEAD (advance, follow),
another session's change to an index file kept on disk on top of it, merged by the index program's merge-driver.

The contract is the docstring of ./transition.py ("commit_from_head makes..."), which the docstrings below name "module
docstring". Each turn of commit_from_head's loop runs these steps in this order: the place the commit sits on and the
checks of the repository (_head_place), the commit built on a copy of the data root at that place (_head_made), its
checks (_head_checked), HEAD moved to it (_head_advanced), its push and its lines (_head_pushed).

Used alone, with the folder above ./workbranch/ on sys.path; nothing runs on import:

    from workbranch import requests
    from workbranch.from_head import commit_from_head

    told = {}
    done = commit_from_head(
        '/srv/acme', '.', 'main', 'origin', 'chore(requests): promote requests to qa', None,
        lambda copy: requests.release_operation('/opt/index.py', copy, 'qa', 'acme=4f2a9c1', told, read='/srv/acme'),
        '/opt/index.py', scanner=['/opt/scan-secrets.sh'],
    )
    print(done and done['title'], told.get('left'))
"""

import dataclasses
import os
import shutil
import sys

from . import common, leave
from .data_root import index_files, index_run, item_in, locate, prefix_of, remote_copy
from .one_commit import Move, _hook, _shape, edited_shape, refusal
from .upstream import (
    Stand,
    _push,
    failed_push,
    held_line,
    kept_line,
    moved_line,
    pending_scan_problems,
    refused_push,
    stand,
    under_lines,
)
from .work_tree import head_moved, left_lines, repo_problems, restore, status_map


def commit_from_head(
    repo, data_root, branch, remote, title, spec, operation_on, index_py, body='', agent_marker=False, say=None,
    hook=None, index_args=(), scanner=None, pending=None, tell=None, at_push=None, with_file=False, stays=True,
):  # fmt: skip
    """Makes one transition commit of the index file of the item spec, from what HEAD holds (module docstring), and
    pushes it when remote is given ('' or None: it stays on branch). operation_on(data): the operation (as commit's) on
    the data root at data, the copy it is run on; its Move's base is the commit that copy holds. with_file: the item's
    file goes with it as it is on disk, when it has changes not committed. spec None: a commit of the moves of the
    items the operation names in move.items (module docstring, moved_files); nothing to move: move.nothing. stays: as
    commit's with hand. The other parameters: as commit's.

    The data root is in a repository of its own: the commits ahead, a branch behind and a push that fails are as commit
    has them with hand (stand, failed_push), and the branch is judged as commit judges it, but for what is not
    committed. HEAD moved by another operation, or the remote moved during the push: made again, once.

    Returns None when the item, and its file with with_file, stay as HEAD holds them, else {'sha', 'title', 'items',
    'redone', 'pushed'} ('kept' and 'under': as commit's). Raises common.Refused with every reason, nothing committed or
    pushed."""
    say = say or (lambda line: print(line, file=sys.stderr))
    tell = tell or say
    top, rel = locate(repo, data_root)
    run = _Head(top, rel, branch, remote, title, spec, operation_on, index_py, body, agent_marker, say, hook,
                index_args, scanner, pending, tell, at_push, with_file, stays)  # fmt: skip
    redone = stuck = False
    while True:
        place = _head_place(run, stuck)
        found = _head_made(run, place)
        if found is None:
            return None
        move, made, specs, scanned, blobs = found
        said = _head_checked(run, place, move, made, scanned, blobs)
        step = _head_advanced(run, place, made, scanned, redone)
        if step == 'stuck':
            stuck = True
            continue
        if step == 'again':
            redone = True
            continue
        result, stuck_now = _head_pushed(run, place, move, made, specs, scanned, said, redone)
        if result is not None:
            return result
        stuck, redone = stuck_now, True


@dataclasses.dataclass(frozen=True)
class _Head:
    """What the steps of one call of commit_from_head read: its parameters as it has them once checked (say and tell
    never None, repo and data_root as locate gives them: top, the repository's top, and rel, the data root relative to
    it), and what follows from them."""

    top: str
    rel: str
    branch: str
    remote: str
    title: str
    spec: object
    operation_on: object
    index_py: object
    body: str
    agent_marker: bool
    say: object
    hook: object
    index_args: tuple
    scanner: object
    pending: object
    tell: object
    at_push: object
    with_file: bool
    stays: bool

    @property
    def data(self):
        """The data root's folder."""
        return os.path.join(self.top, self.rel) if self.rel != '.' else self.top

    @property
    def name(self):
        """The data root's folder name, the name of its copies."""
        return os.path.basename(self.data)

    @property
    def where(self):
        """The remote branch, for the messages."""
        return f'{self.remote}/{self.branch}'


def _head_place(run, stuck):
    """Step 1 of commit_from_head: the Stand the commit sits on (with a remote, stand; stuck: the branch could not be
    fast-forwarded, so the commit goes on its tip as it is; with none, the tip of branch), once the repository passed
    its checks (repo_problems, nothing uncommitted judged); then the test seam at AFTER_CHECKS. Raises common.Refused
    with every reason, nothing committed or pushed."""
    top, rel, branch, remote, title = run.top, run.rel, run.branch, run.remote, run.title
    pending, index_py, tell, index_args, scanner = run.pending, run.index_py, run.tell, run.index_args, run.scanner
    if remote:
        place = stand(top, rel, branch, remote, pending, index_py, tell, index_args, scanner, stuck)
    else:
        place = Stand(common.rev(top, f'refs/heads/{branch}'))
    base, behind = place.base, place.behind
    if place.why and not run.stays:
        raise refusal(f'{title}: nothing was committed or pushed', [place.why])
    read = 'remote' if remote and not place.why else 'head'
    problems = repo_problems(top, rel, branch, remote, base, 'any', read, bring=bool(behind))
    problems += place.problems
    if problems:
        raise refusal(f'{title}: nothing was committed or pushed', problems)
    _hook(run.hook, 'AFTER_CHECKS')
    return place


def _head_made(run, place):
    """Step 2 of commit_from_head: the commit built from the data root at the place's base: the operation run on a copy
    of it (with with_file, the item's file as it is on disk put in the copy first, scanned for secrets), then a commit
    of the index file of the item, and its file, or of the files of the moves (moved_files), made with no ref moved
    (leave.file_commit); the copies removed after. Returns (the Move, the commit, the items, {path: blob} of the files
    scanned, {path: blob} of the commit's files), or None when nothing moves (with one line naming the commits held,
    when there are). Raises common.Refused with every reason, nothing committed or pushed."""
    top, rel, branch, remote, title, name = run.top, run.rel, run.branch, run.remote, run.title, run.name
    spec, index_py, index_args, say, scanner = run.spec, run.index_py, run.index_args, run.say, run.scanner
    with_file, operation_on, body = run.with_file, run.operation_on, run.body
    agent_marker, hook = run.agent_marker, run.hook
    base, held = place.base, place.held
    move = Move(title, body, base)
    tmp, copy = remote_copy(top, base, rel, name)
    kept_tmp, at_base = remote_copy(top, base, rel, name) if spec is None else (None, None)
    try:
        was = item_in(index_py, copy, spec, index_args) if spec else None
        scanned = {}
        if with_file and was:
            own = '/'.join(str(was['path']).split('/')[1:])
            edited = [prefix_of(rel) + own] if prefix_of(rel) + own in status_map(top) else []
            scanned, problems = leave.scan_files(top, base, edited, scanner, say)
            if problems:
                raise refusal(f'{title}: nothing was committed or pushed', problems)
            for path in scanned:
                shutil.copy(os.path.join(top, path), os.path.join(copy, own))
        try:
            operation_on(copy)(move)
        except common.Refused as exc:
            raise refusal(f'{title} was refused by the operation: nothing was committed or pushed', [exc]) from exc
        now = item_in(index_py, copy, spec, index_args) if spec else None
        if move.nothing if spec is None else (now is None or (now == was and not scanned)):
            if held:
                say(held_line(top, branch, remote, held))
            return None
        if spec is None:
            specs = list(move.items)
            files, problems = moved_files(top, rel, base, index_py, at_base, copy, specs, index_args)
            if problems:
                raise refusal(f'{move.title}: nothing was committed or pushed', problems)
        else:
            specs = [spec]
            index = f'{prefix_of(rel)}{str(now["path"]).split("/")[1]}/index.json'
            files = {path: os.path.join(copy, path[len(prefix_of(rel)) :]) for path in (index, *scanned)}
        _hook(hook, 'AFTER_OPERATION')
        made, blobs = leave.file_commit(top, base, files, message=move.message(agent_marker))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        if kept_tmp:
            shutil.rmtree(kept_tmp, ignore_errors=True)
    return move, made, specs, scanned, blobs


def _head_checked(run, place, move, made, scanned, blobs):
    """Step 3 of commit_from_head: the checks of the commit made: each file scanned is the blob committed, index_py
    shape passes (with --edited when a file the person edited goes with it), and, before a push, the commits held and
    the commit itself pass the secret scan; then the test seam at BEFORE_COMMIT. Returns the line index_py shape
    printed. Raises common.Refused with every reason, nothing committed or pushed (no ref moved yet)."""
    top, rel, remote, title, index_py = run.top, run.rel, run.remote, run.title, run.index_py
    index_args, scanner = run.index_args, run.scanner
    base, held = place.base, place.held
    problems = [
        f'{path} changed between the secret scan and the commit; nothing changed'
        for path, blob in sorted(scanned.items())
        if blobs[path] != blob
    ]
    if problems:
        raise refusal(f'{title}: nothing was committed or pushed', problems)
    shape = edited_shape(move.shape, scanned, scanned)
    problems, said = _shape(top, rel, base, made, shape, index_py, index_args)
    if problems:
        raise refusal(f'the commit is not only {title}: nothing was committed or pushed', problems)
    problems = [] if place.why else pending_scan_problems(top, held, scanner)
    if remote and not place.why and scanner and not problems:
        problem = leave.scan(top, [made, '--not', base], scanner)
        problems = [f'{made[:12]} {move.title}: {problem}'] if problem else []
    if problems:
        raise refusal(f'{title}: nothing was committed or pushed', problems)
    _hook(run.hook, 'BEFORE_COMMIT')
    return said


def _head_advanced(run, place, made, scanned, redone):
    """Step 4 of commit_from_head: branch moved to the commit made (advance), first fast-forwarded to the base when it
    was behind it. Returns None when HEAD is on the commit; 'stuck' when branch could not be fast-forwarded to the base
    (the next turn goes on its tip as it is); 'again' when another operation moved HEAD (the next turn makes it again,
    once, said). Raises common.Refused when HEAD moved once more (redone)."""
    top, rel, branch, title, index_py, say = run.top, run.rel, run.branch, run.title, run.index_py, run.say
    base, behind, where = place.base, place.behind, run.where
    problem = advance(top, rel, branch, behind, base, where, index_py, say) if behind else None
    if problem and head_moved(top, branch, behind) is None:
        return 'stuck'
    problem = problem or advance(top, rel, branch, base, made, title, index_py, say, scanned)
    if problem:
        if redone:
            raise refusal(f'{title}: nothing was committed or pushed', [problem])
        say(f'{branch} moved during this operation: checking and committing again, once')
        return 'again'
    return None


def _head_pushed(run, place, move, made, specs, scanned, said, redone):
    """Step 5 of commit_from_head: the push of the commit made, with a remote and nothing keeping it here, then its
    lines (said: the line index_py shape printed; the one of a commit that stays; left uncommitted). Returns (what
    commit_from_head returns, None); or (None, stuck) when the push failed because the remote branch moved, the commit
    undone and branch brought to the remote's tip to make it again (stuck: it could not be brought there). Raises
    common.Refused, the commit undone, when its push failed with stays False."""
    top, rel, branch, remote, title, index_py = run.top, run.rel, run.branch, run.remote, run.title, run.index_py
    say, tell, hook, at_push, stays = run.say, run.tell, run.hook, run.at_push, run.stays
    data, where = run.data, run.where
    base, held = place.base, place.held
    done = {'sha': made, 'title': move.title, 'items': specs, 'redone': redone, 'pushed': False}
    kept, missing = place.why, place.missing
    if remote and not kept:
        _hook(hook, 'BEFORE_PUSH')
        _hook(hook, 'AT_PUSH')
        during = (lambda: _hook(at_push, 'AT_PUSH')) if at_push is not None else None
        done['pushed'], why = _push(top, remote, made, branch, during)
        if not done['pushed']:
            kept, missing, again = failed_push(top, branch, remote, base, made, why)
            undo = again and not held and not redone
            if undo and advance(top, rel, branch, made, base, f'undo {title}', index_py, say, scanned) is None:
                stuck = advance(top, rel, branch, base, again, where, index_py, say) is not None
                if not stuck:
                    say(moved_line(branch, where))
                return None, stuck
            if not stays:
                if not undo:
                    advance(top, rel, branch, made, base, f'undo {title}', index_py, say, scanned)
                raise refused_push(title, where, kept, redone and missing)
    if said:
        tell(said)
    if kept:
        say(kept_line(data, branch, remote, kept, missing))
        done['kept'] = True
    left_lines(top, 'own', tell)
    return ({**done, 'under': under_lines(held)} if held and done['pushed'] else done), None


def moved_files(repo, rel, base, index_py, before, after, specs, index_args=()):
    """The files of a commit of the moves of specs made on a copy (commit_from_head with no spec), and its problems:
    ({path relative to repo: the file in after, None for one after no longer holds}, [one line each]). The files: of
    each item, its file at its path in before (the copy of the data root at base) and in after (the copy the
    operation moved), and the index.json of their collections. The problems: an item one of the copies does not have,
    and a change not committed in the repository (another session's) to the file of an item: the commit holds the
    moves alone, and such a change would be lost under them. A change not committed to an index.json, the entry of an
    item included, is no problem: it never enters the commit and follows on top of it (advance, follow)."""
    prefix = prefix_of(rel)
    status = status_map(repo)
    files, problems = {}, []
    for spec in specs:
        was, now = item_in(index_py, before, spec, index_args), item_in(index_py, after, spec, index_args)
        if was is None or now is None:
            where = f'at {base[:12]}' if was is None else 'after the move'
            problems.append(f'{spec}: the index {where} does not have it')
            continue
        for item in (was, now):
            parts = str(item['path']).split('/')
            path = prefix + '/'.join(parts[1:])
            index = f'{prefix}{parts[1]}/index.json'
            for one in (path, index):
                full = os.path.join(after, one[len(prefix) :])
                files[one] = full if os.path.isfile(full) else None
            if path in status:
                problems.append(f"{path} has changes not committed (another session's?): commit it by path first")
    return files, sorted(set(problems), key=problems.index)


def advance(repo, rel, branch, old, new, what, index_py, say, carried=()):
    """Moves <branch>, checked out at old, to new (a compare-and-swap of HEAD), then each file that differs between
    them, in git's index and on disk: an index.json of the data root follows (follow), what is not committed in it kept;
    any other is put as new holds it, but for those of carried, the person's edits the commit holds, which stay on disk
    as they are. what: what the move brings, for the messages. Returns None, or why nothing was moved: HEAD is not
    branch at old, or one of those other files has changes not committed."""
    names = common.git(repo, 'diff', '--name-only', '-z', '--no-renames', old, new).stdout
    names = [path for path in names.split('\0') if path]
    copies = []
    try:
        for commit_sha in (old, new):
            copies.append(remote_copy(repo, commit_sha, rel, 'data'))

        def sides(path):
            """The file at path in the copies of old and new."""
            return [os.path.join(copy or os.devnull, path[len(prefix_of(rel)) :]) for _, copy in copies]

        indexes = [path for path in index_files(names, rel) if all(os.path.isfile(side) for side in sides(path))]
        kept = {*indexes, *carried}
        held = sorted(path for path in status_map(repo) if path in names and path not in kept)
        if held:
            return f'not committed here, and changed by {what}: {", ".join(held)}'
        problem = head_moved(repo, branch, old)
        if problem:
            return problem
        done = common.git(repo, 'update-ref', '-m', f'workbranch: {what}', 'HEAD', new, old, check=False)
        if done.returncode != 0:
            return head_moved(repo, branch, old) or f'{branch} could not be moved: {done.stderr.strip()}'
        for path in names:
            if path not in kept:
                restore(repo, new, path)
                continue
            why = follow(os.path.join(repo, path), *sides(path), index_py) if path in indexes else None
            if why:
                say(
                    f'attention: {path} on disk stays as it was: its change not committed cannot be merged with {what} '
                    f'({why})'
                )
            common.git(repo, 'reset', '-q', '--', path, check=False)
            if common.git(repo, 'diff', '--cached', '--quiet', 'HEAD', '--', path, check=False).returncode != 0:
                say(f"attention: git's index still holds the old {path}: run git reset -q -- {path} in {repo}")
    finally:
        for tmp, _ in copies:
            shutil.rmtree(tmp, ignore_errors=True)
    return None


# How many times follow reads a file again when another session writes it meanwhile.
FOLLOW_TRIES = 3


def follow(file, old, new, index_py):
    """Brings the change of an index file from old to new (two files, in folders of the caller's own) into file, the one
    on disk, whatever else changed there kept: file as old holds it becomes new; else the three-way merge of the index
    program (merge-driver <old> <a copy of file> <new>). Returns None, or why file was left as it was, on one line."""

    def read(path):
        """The bytes of a file."""
        with open(path, 'rb') as handle:
            return handle.read()

    mine = f'{old}.ours'
    for _ in range(FOLLOW_TRIES):
        try:
            ours = read(file)
            text = read(new)
            if ours != read(old):
                with open(mine, 'wb') as handle:
                    handle.write(ours)
                root = os.path.dirname(os.path.dirname(old))
                done = index_run(index_py, root, 'merge-driver', old, mine, new)
                if done.returncode != 0:
                    lines = [line for line in (done.stdout + done.stderr).splitlines() if line.startswith('conflict: ')]
                    return '; '.join(line.removeprefix('conflict: ') for line in lines) or f'exit {done.returncode}'
                text = read(mine)
            if read(file) != ours:
                continue
            if text != ours:
                with open(file, 'wb') as handle:
                    handle.write(text)
            return None
        except OSError as error:
            return str(error)
    return 'another session keeps writing it'
