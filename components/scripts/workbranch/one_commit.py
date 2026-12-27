"""One transition commit made on a base and not pushed: the Move an operation fills, the Written commit to make, the
commit of the paths the operation wrote alone (git commit --only), checked by the index program's shape (that move and
nothing else), the secret scans of what it carries, its undo, and the test seam run at fixed moments (MOMENTS).

_make is the core: the operation, the secret scan of what it carries edited, HEAD checked before and after, the commit
and its shape; anything wrong is rolled back (work_tree.rollback) and refused. commit (./commit_move.py) runs it once,
or twice with first, between the fetch and the push. "module docstring", in the docstrings below, is the docstring of
./transition.py, the contract of a transition commit.

Used alone, with the folder above ./workbranch/ on sys.path; nothing runs on import:

    from workbranch import common
    from workbranch.one_commit import Move, shape_problems

    base = common.rev('/srv/acme', 'HEAD^')
    move = Move('chore(requests): start billing-api')
    move.shape = ['request:billing-api', '--to', 'doing']
    problems = shape_problems('/srv/acme', 'data', base, common.rev('/srv/acme', 'HEAD'), move.shape, '/opt/index.py')
    print(problems or move.message(agent_marker=False))
"""

import dataclasses
import os

from . import common, leave
from .data_root import index_run
from .work_tree import Before, head_moved, rollback, status_map, written

MARKER = '[#automatic-agent-commit]'
MOMENTS = ('AFTER_CHECKS', 'AFTER_OPERATION', 'BEFORE_COMMIT', 'BEFORE_PUSH', 'AT_PUSH')


class Move:
    """What an operation of a transition commit wrote, filled by the operation itself: items (the kind:name of the
    items it moves, set as soon as it knows them, before it writes, so a rollback finds their files), shape (the
    arguments of index_py shape after the commit: the items and options such as --to <status>), title and body (the
    caller's, which the operation may replace), nothing (True when there is nothing to move: nothing is
    committed), and base (the commit the data root the operation runs on holds, set by commit_from_head; else
    None)."""

    def __init__(self, title, body='', base=None):
        """A move with the caller's title and body, no items yet."""
        self.title = title
        self.body = body
        self.items = []
        self.shape = []
        self.nothing = False
        self.base = base

    def message(self, agent_marker):
        """The commit message: the title, the body when there is one, and MARKER last when agent_marker."""
        msg = self.title
        if self.body:
            msg += '\n\n' + self.body
        if agent_marker:
            msg += '\n\n' + MARKER
        return msg


@dataclasses.dataclass(frozen=True)
class Written:
    """A transition commit to make (_make): its title, its operation, its body and the paths the caller edited that it
    carries, each as commit's."""

    title: str
    operation: object
    body: str = ''
    edited: tuple = ()


def refusal(title, problems):
    """A common.Refused of a title and its problems, one indented line each."""
    lines = [line for problem in problems for line in str(problem).splitlines() if line.strip()]
    return common.Refused('\n'.join([f'{title}:', *(f'  {line}' for line in lines)]))


def edited_shape(shape, own, edited):
    """The shape of a move whose commit carries a path the caller edited (edited, among own): with --edited added
    when it has neither --edited nor --add (a new item, checked whole); else the shape as it is."""
    if not any(path in edited for path in own) or '--edited' in shape or '--add' in shape:
        return list(shape)
    return [*shape, '--edited']


def shape_problems(repo, rel, base, made, shape, index_py, index_args=()):
    """Why made is not exactly the move on base, one line each: one commit on base, and index_py shape made <shape>."""
    return _shape(repo, rel, base, made, shape, index_py, index_args)[0]


def _shape(repo, rel, base, made, shape, index_py, index_args=()):
    """shape_problems, with the line index_py shape printed when it passed: (problems, that line)."""
    problems = []
    if common.out(repo, 'rev-list', '--parents', '-n', '1', made) != f'{made} {base}':
        problems.append('the commit is not one commit on the remote branch')
    data = os.path.join(repo, rel) if rel != '.' else repo
    done = index_run(index_py, data, *index_args, 'shape', made, *shape)
    if done.returncode != 0:
        problems.extend((done.stdout + done.stderr).strip().splitlines() or [f'index shape: exit {done.returncode}'])
    return problems, done.stdout.strip()


def _hook(hook, moment):
    """Runs the test seam at a moment (module docstring); its result and errors are ignored."""
    if hook is None:
        return
    try:
        hook(moment)
    except Exception:  # noqa: BLE001 - a seam of the tests never stops the operation: the checks after it judge
        pass


class _Made:
    """A commit _make made on a base: its sha, title, items, the line index_py shape printed (said), whether every
    file it carries was scanned for secrets when it was made (scanned), and what its rollback needs."""

    def __init__(self, place, sha, move, own, before, said, scanned=False):
        """place: (repo, rel, branch, base), as rollback takes them."""
        self.place, self.sha, self.own, self.before, self.said = place, sha, own, before, said
        self.title, self.items, self.scanned = move.title, list(move.items), scanned

    def undo(self, say):
        """Undoes the commit (rollback); whether the repository is back on its base."""
        return rollback(*self.place, self.before, self.sha, self.own, say)


def push_scan_problems(repo, made, scanner):
    """The secret scan of the commits a transition made (each a _Made, the first on its base), before their push: one
    scan of them all (<tip> --not <base>) by the scanner given (the contract of leave.scan), but when every one was
    scanned whole when it was made (it carried a file the caller edited) or no scanner is given (a transition alone,
    the index program's own writing). [] when it passes, else one problem naming the commits, with what the scanner
    printed."""
    if not scanner or not made or all(one.scanned for one in made):
        return []
    base, tip = made[0].place[3], made[-1].sha
    problem = leave.scan(repo, [tip, '--not', base], scanner)
    return [f'{", ".join(f"{one.sha[:12]} {one.title}" for one in made)}: {problem}'] if problem else []


def _undo(made, say):
    """Undoes the commits of a run, the last one first; whether the repository is back where it was. Once one finds
    the branch moved by another operation, and says it, the ones under it only put the person's files back."""
    back = True
    for one in reversed(made):
        back = one.undo(say if back else lambda line: None) and back
    return back


def _make(top, rel, branch, where, base, what, hook, options):
    """Makes one commit (what: a Written) on base, HEAD of branch, not pushed: its operation, the secret scan of what
    it carries edited, the commit and its shape. where: the remote branch, for the messages; options: index_py,
    index_args, scanner, say and agent_marker, as commit's. Returns a _Made, or None when there is nothing to move.
    Raises common.Refused with every reason, rolled back to base."""
    index_py, index_args = options['index_py'], options['index_args']
    scanner, say = options['scanner'], options['say']
    title, edited = what.title, set(what.edited)
    name = os.path.basename(os.path.join(top, rel) if rel != '.' else top)
    before = Before(top, rel)
    move = Move(title, what.body)
    try:
        what.operation(move)
    except common.Refused as exc:
        own = written(top, rel, before, move.items, index_py, base, name, index_args)
        rollback(top, rel, branch, base, before, None, own, say)
        raise refusal(
            f'{title} was refused by the operation: rolled back; nothing was committed or pushed', [exc]
        ) from exc
    if move.nothing:
        return None
    own = written(top, rel, before, move.items, index_py, base, name, index_args)
    if not move.shape:
        rollback(top, rel, branch, base, before, None, own, say)
        raise common.Refused(f'{move.title}: the operation named no shape: rolled back; nothing was committed')
    move.shape = edited_shape(move.shape, own, edited)
    dirty = [p for p in own if p in before.status and p not in edited]
    if dirty:
        rollback(top, rel, branch, base, before, None, own, say)
        raise refusal(
            f"{move.title}: files of this move had changes not committed (another session's?), kept as they "
            'were; commit them by path first; nothing was committed or pushed',
            dirty,
        )
    # A commit that carries a file the caller edited: every file it carries is scanned, as the operation left
    # it (an edited file the operation moved is scanned at its new path).
    carried = own if any(p in edited for p in own) else []
    scanned, problems = leave.scan_files(top, base, carried, scanner, say)
    if problems:
        rollback(top, rel, branch, base, before, None, own, say)
        raise refusal(f'{move.title}: nothing was committed or pushed', problems)
    _hook(hook, 'AFTER_OPERATION')
    problem = head_moved(top, branch, base)
    if problem:
        rollback(top, rel, branch, base, before, None, own, say)
        raise refusal(f'{move.title}: rolled back; nothing was committed or pushed', [problem])
    _hook(hook, 'BEFORE_COMMIT')
    made, why = _commit(top, own, move.message(options['agent_marker']))
    if made is None:
        problem = head_moved(top, branch, base)
        rollback(top, rel, branch, base, before, None, own, say)
        if problem:
            raise refusal(f'{move.title}: the commit failed; rolled back; nothing was committed or pushed', [problem])
        raise refusal(f'the commit of {move.title} failed: rolled back; nothing was pushed', [why])
    if common.out(top, 'rev-list', '--parents', '-n', '1', made) != f'{made} {base}':
        parent = common.rev(top, f'{made}^')
        problem = (
            f'the commit was made on {parent[:12] if parent else "no parent"}, not on {where} '
            f'{base[:12]}: {branch} moved during this operation; another operation is moving the repository; '
            'run it again once it ends'
        )
        rollback(top, rel, branch, base, before, made, own, say)
        raise refusal(f'{move.title}: its commit was undone; nothing was pushed', [problem])
    problems = [
        f'{path} changed between the secret scan and the commit; nothing changed'
        for path, blob in sorted(scanned.items())
        if common.out(top, 'rev-parse', '-q', '--verify', f'{made}:{path}', check=False) != blob
    ]
    if problems:
        rollback(top, rel, branch, base, before, made, own, say)
        raise refusal(f'{move.title}: its commit was undone; nothing was pushed', problems)
    problems, said = _shape(top, rel, base, made, move.shape, index_py, index_args)
    if problems:
        rollback(top, rel, branch, base, before, made, own, say)
        if status_map(top) != before.status:
            say(
                'attention: the repository holds files that were not there before (git status): something else '
                'wrote them during the commit (a git hook?); nothing deletes them'
            )
        raise refusal(f'the commit is not only {move.title}: rolled back, nothing was pushed', problems)
    return _Made((top, rel, branch, base), made, move, own, before, said, scanned=bool(carried))


def _commit(repo, own, message):
    """Stages the own paths and commits them alone (git commit --only), whatever else the index holds: (the new HEAD,
    ''), or (None, what git and its hooks said) when git refused. A path neither on disk nor in HEAD is left out."""
    paths = [
        p
        for p in own
        if os.path.lexists(os.path.join(repo, p))
        or common.git(repo, 'cat-file', '-e', f'HEAD:{p}', check=False).returncode == 0
    ]
    if not paths:
        return None, 'nothing of the move is on disk or in HEAD'
    for words in (('add', '-A', '--', *paths), ('commit', '-q', '-m', message, '--only', '--', *paths)):
        done = common.git(repo, *words, check=False)
        if done.returncode != 0:
            return None, (done.stdout + done.stderr).strip() or f'git {words[0]}: exit {done.returncode}'
    return common.rev(repo, 'HEAD'), ''
