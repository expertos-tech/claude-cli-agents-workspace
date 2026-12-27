"""commit: one transition commit of a data root, made on <remote>/<branch> as a fetch just read it and pushed by a plain
fast-forward, or made on the tip of a branch and left for the caller to push (on='head').

The contract (the order of the checks, the commits a stopped run left ahead, hand, stays, first, on='head' and the test
seam) is the docstring of ./transition.py, which the docstrings below name "module docstring". Each turn of commit's
loop runs these steps in this order: the place the commit sits on (_place), the commits made on it (_made_on), what is
told of them (_told), their push (_pushed), and, after a push that failed, the commits undone and the branch brought to
the remote branch to make them again, once (_again).

Used alone, with the folder above ./workbranch/ on sys.path; nothing runs on import:

    from workbranch import requests
    from workbranch.commit_move import commit

    operation = requests.move_operation('/opt/index.py', '/srv/acme/data', 'request:billing-api', 'doing')
    done = commit('/srv/acme', 'data', 'developer', 'origin', 'chore(requests): start billing-api', operation,
                  '/opt/index.py', clean='own', scanner=['/opt/scan-secrets.sh'])
    print(done and done['sha'])
"""

import dataclasses
import os
import shutil
import subprocess
import sys

from . import common
from .data_root import locate, remote_copy
from .one_commit import Written, _hook, _make, _undo, push_scan_problems, refusal
from .upstream import (
    Stand,
    _bring,
    _push,
    failed_push,
    fetch,
    held_line,
    kept_line,
    moved_line,
    pending_scan_problems,
    publish_pending,
    refused_push,
    stand,
    under_lines,
)
from .work_tree import head_moved, left_lines, repo_problems

CLEAN = ('repo', 'own')
ON = ('remote', 'head')


def commit(
    repo, data_root, branch, remote, title, operation, index_py, body='', checks=None, agent_marker=False, say=None,
    hook=None, clean='repo', on='remote', edited=(), shape_line=False, index_args=(), scanner=None, pending=None,
    tell=None, at_push=None, first=None, hand=False, stays=True,
):  # fmt: skip
    """Makes one transition commit of the data root on branch of repo, on <remote>/<branch>, and pushes it (on='head':
    on the tip of branch, not pushed).

    repo: the top of the repository; data_root: the data root, relative to repo ('.' for the repository itself) or
    absolute; title, body: the commit message, ending with MARKER when agent_marker (the caller says whether a Claude
    Code session runs it); checks(data copy): the problems (strings) of the operation read on a copy of the remote's
    data root (removed after), called only when the remote has one; operation(move): writes the move and fills the
    Move given (items first, then shape; nothing=True for nothing to move), raising common.Refused when the index
    script refused; index_py: the path of the index program (shape and show); say(line): the attention and progress
    lines
    (default: stderr); hook: the test seam (module docstring); clean: 'repo' (nothing uncommitted in the whole
    repository) or 'own' (nothing uncommitted in what the move writes: the index.json files before the operation, the
    files of its items after it, a refusal then putting the person's version back). on: 'remote' (fetched, on
    <remote>/<branch>, pushed) or 'head' (on the tip of branch, no fetch, no push: the caller pushes; module
    docstring). edited: paths relative to repo whose changes not committed before the operation belong to the move;
    a commit that carries one is judged by index_py shape with --edited (added unless the shape has it or --add).
    shape_line: tell the line index_py shape prints when the commit passed it. With clean='own', each path git status
    still shows once the commit is made is told, one line "left uncommitted: <path>" each. index_args: the global
    options of the index program, given before each of its commands. scanner: the argv of the secret scan of a commit
    that carries an edited path, and of every commit left unpushed (module docstring); with none, such a commit is
    refused. pending(parent, sha, title): with on='remote', the shape of the transition a commit's title names (None
    for no transition's title); given, the commits a stopped run left on <branch> ahead of <remote>/<branch> are
    pushed first when each is a transition commit alone and passes the secret scan, and any other commit ahead is
    named in the refusal (publish_pending); not given, any commit ahead refuses. tell(line): the line of each commit
    so pushed, the shape line and the left uncommitted lines (default: say). at_push: the test seam run while the push
    runs (module docstring). first: a Written, the commit made right before this one (a request written by hand, new in
    the index), checked as it is; the checks and the operation then read the data root with it, both commits go in one
    push, and a refusal of either undoes both. hand: a branch ahead with commits that are no transition is no refusal:
    the commit sits on them and all are pushed together, each scanned for secrets first, and a push that fails leaves
    the commit on branch (module docstring); it takes pending. stays False, with hand: nothing stays on branch (module
    docstring, "With stays False").

    Returns None when there was nothing to move, else {'sha', 'title', 'items', 'redone'} ('pushed' False with
    on='head', and with 'kept' True for a commit whose push failed; 'first' {'sha', 'title'} of the commit made before
    it; 'sha' None when only that one was made; 'under' the lines of the commits it sat on, pushed with it). Raises
    common.Refused with every reason, the repository rolled back to where it was and nothing pushed; common.Usage for a
    wrong place."""
    say = say or (lambda line: print(line, file=sys.stderr))
    if clean not in CLEAN:
        raise common.Usage(f'clean is one of {", ".join(CLEAN)}: {clean}')
    if on not in ON:
        raise common.Usage(f'on is one of {", ".join(ON)}: {on}')
    edited = {str(path).replace(os.sep, '/') for path in edited}
    top, rel = locate(repo, data_root)
    run = _Run(top, rel, branch, remote, title, operation, index_py, body, checks, agent_marker, say, hook, clean, on,
               edited, shape_line, index_args, scanner, pending, tell, at_push, first, hand, stays)  # fmt: skip
    redone = stuck = False
    while True:
        place = _place(run, stuck)
        if place.why and not stays:
            raise refusal(f'{title}: nothing was committed or pushed', [place.why])
        found = _made_on(run, place)
        if found is None:
            stuck = True
            continue
        made, moved = found
        if not made:
            return None
        done = _told(run, made, moved, redone)
        if on == 'head':
            left_lines(top, clean, tell or say)
            return {**done, 'redone': False, 'pushed': False}
        result, again, why = _pushed(run, place, made, done, redone)
        if result is not None:
            return result
        stuck, redone = _again(run, place.base, made, again, why, redone, stuck), True


@dataclasses.dataclass(frozen=True)
class _Run:
    """What the steps of one call of commit read: its parameters as commit has them once checked (say never None,
    edited the paths with '/', repo and data_root as locate gives them: top, the repository's top, and rel, the data
    root relative to it), and what follows from them."""

    top: str
    rel: str
    branch: str
    remote: str
    title: str
    operation: object
    index_py: object
    body: str
    checks: object
    agent_marker: bool
    say: object
    hook: object
    clean: str
    on: str
    edited: object
    shape_line: bool
    index_args: tuple
    scanner: object
    pending: object
    tell: object
    at_push: object
    first: object
    hand: bool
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
    def tracking(self):
        """The tracking ref of the remote branch."""
        return f'refs/remotes/{self.remote}/{self.branch}'

    @property
    def where(self):
        """The remote branch, for the messages."""
        return f'{self.remote}/{self.branch}'

    @property
    def options(self):
        """What _make takes of commit's parameters."""
        return {'index_py': self.index_py, 'index_args': self.index_args, 'scanner': self.scanner, 'say': self.say,
                'agent_marker': self.agent_marker}  # fmt: skip

    @property
    def keeps(self):
        """Whether a push that fails may leave the commit on branch: hand, with on='remote'."""
        return self.hand and self.on == 'remote'


def _place(run, stuck):
    """Step 1 of commit: the Stand the commit sits on. With hand, stand (stuck: the branch could not be fast-forwarded,
    so the commit goes on its tip as it is); with on='remote', <remote>/<branch> right after the fetch, the transition
    commits a stopped run left ahead of it pushed first when pending is given (publish_pending); with on='head', the tip
    of branch."""
    top, rel, branch, remote, on = run.top, run.rel, run.branch, run.remote, run.on
    pending, index_py, tell, say = run.pending, run.index_py, run.tell, run.say
    index_args, scanner = run.index_args, run.scanner
    if run.keeps:
        place = stand(top, rel, branch, remote, pending, index_py, tell or say, index_args, scanner, stuck)
    elif on == 'remote':
        fetch(top, remote)
        base, left = common.rev(top, run.tracking), []
        if pending is not None and base is not None:
            base, left, *_ = publish_pending(
                top, rel, branch, remote, base, pending, index_py, tell or say, index_args, scanner
            )
        place = Stand(base, tuple(left))
    else:
        place = Stand(common.rev(top, f'refs/heads/{branch}'))
    return place


def _made_on(run, place):
    """Step 2 of commit: the commits made on place, first (when given) then the transition, each after the checks of
    the repository, and the transition's after the caller's checks on a copy of the data root; the commits held ahead
    scanned for secrets. Anything refused: the commits made are undone, the last first, and the refusal raised.
    Returns (the commits made, each a _Made; the transition's, None when it had nothing to move), ([], None) when
    nothing was made (with one line naming the commits held, when there are), or None when the branch, behind, could
    not be fast-forwarded to the base (stuck)."""
    top, rel, branch, remote, where, name = run.top, run.rel, run.branch, run.remote, run.where, run.name
    title, operation, body, edited, clean, say = run.title, run.operation, run.body, run.edited, run.clean, run.say
    first, checks, hook, options, scanner = run.first, run.checks, run.hook, run.options, run.scanner
    base, left, held, behind = place.base, list(place.problems), place.held, place.behind
    read = 'head' if place.why else run.on
    made = []
    try:
        if first is not None:
            carried = edited | {str(path).replace(os.sep, '/') for path in first.edited}
            problems = repo_problems(top, rel, branch, remote, base, clean, read, carried, bool(behind))
            problems += left
            if problems:
                raise refusal(f'{first.title}: nothing was committed or pushed', problems)
            if behind and not _bring(top, base):
                return None
            behind = None
            one = _make(top, rel, branch, where, base, first, None, options)
            made += [one] if one else []
        at = made[-1].sha if made else base
        tmp, copy = remote_copy(top, at, rel, name)
        try:
            problems = repo_problems(top, rel, branch, remote, at, clean, read, edited, bool(behind)) + left
            if copy is not None and checks is not None:
                problems += list(checks(copy) or [])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        if problems:
            raise refusal(f'{title}: nothing was committed or pushed', problems)
        _hook(hook, 'AFTER_CHECKS')
        problem = head_moved(top, branch, behind or at)
        if problem:
            raise refusal(f'{title}: nothing was committed or pushed', [problem])
        if behind and not _bring(top, base):
            return None
        moved = _make(top, rel, branch, where, at, Written(title, operation, body, edited), hook, options)
        made += [moved] if moved else []
        if not made:
            if held:
                say(held_line(top, branch, remote, held))
            return [], None
        problems = [] if place.why else pending_scan_problems(top, held, scanner)
        if problems:
            raise refusal(f'{title}: rolled back; nothing was committed or pushed', problems)
    except (common.Refused, common.Usage, OSError, subprocess.SubprocessError):
        _undo(made, say)
        raise
    return made, moved


def _told(run, made, moved, redone):
    """Step 3 of commit: what it returns of the commits made, {'sha', 'title', 'items', 'redone'} of the transition
    (moved, None when only first was made), with 'first' when first was made; with shape_line, the line index_py
    shape printed for each commit told first."""
    shape_line, tell, say, title, first = run.shape_line, run.tell, run.say, run.title, run.first
    for one in made:
        if shape_line and one.said:
            (tell or say)(one.said)
    done = {'sha': moved.sha if moved else None, 'title': moved.title if moved else title,
            'items': moved.items if moved else [], 'redone': redone}  # fmt: skip
    if first is not None and made[0] is not moved:
        done['first'] = {'sha': made[0].sha, 'title': made[0].title}
    return done


def _pushed(run, place, made, done, redone):
    """Step 4 of commit: the push of the commits made (done: what _told returns of them), after their secret scan and
    HEAD checked, the last pushed by its sha. Returns (what commit returns, None, ''), when they were pushed, or stay on
    branch with a line saying why (kept: the place's why, or a push that failed with hand); else (None, the tip of the
    remote branch to make them again on, or None; git's message of the push that failed), the commits still made.
    Raises common.Refused, the commits undone, for a secret, HEAD moved, or a push that failed with stays False."""
    top, branch, remote, where, data = run.top, run.branch, run.remote, run.where, run.data
    hook, at_push, scanner, say, tell, clean = run.hook, run.at_push, run.scanner, run.say, run.tell, run.clean
    keeps, stays, base, held = run.keeps, run.stays, place.base, place.held
    tip = made[-1].sha
    kept, missing, again = place.why, place.missing, None
    if not kept:
        problems = push_scan_problems(top, made, scanner)
        if problems:
            _undo(made, say)
            raise refusal(f'{done["title"]}: rolled back; nothing was committed or pushed', problems)
        _hook(hook, 'BEFORE_PUSH')
        problem = head_moved(top, branch, tip)
        if problem:
            _undo(made, say)
            raise refusal(f'{done["title"]}: its commit was undone; nothing was pushed', [problem])
        _hook(hook, 'AT_PUSH')
        during = (lambda: _hook(at_push, 'AT_PUSH')) if at_push is not None else None
        pushed, why = _push(top, remote, tip, branch, during)
        if pushed:
            if head_moved(top, branch, tip):
                say(
                    f'attention: {branch} moved during the push (another operation): only {tip[:12]} was pushed; '
                    f'{branch} stays where that one put it'
                )
            left_lines(top, clean, tell or say)
            return ({**done, 'under': under_lines(held)} if held else done), None, ''
        if keeps:
            kept, missing, again = failed_push(top, branch, remote, base, tip, why)
            if held or redone or head_moved(top, branch, tip):
                again = None
            if not stays and not again:
                _undo(made, say)
                raise refused_push(done['title'], where, kept, redone and missing)
    if kept and not again:
        say(kept_line(data, branch, remote, kept, missing))
        left_lines(top, clean, tell or say)
        return {**done, 'pushed': False, 'kept': True}, None, ''
    return None, again, why


def _again(run, base, made, again, why, redone, stuck):
    """Step 5 of commit, after a push that failed (why: git's message): the commits made undone, then branch
    fast-forwarded to the remote branch that moved (again, or its tip a new fetch reads), so the next turn makes them
    again on it, once. Returns stuck: with again, whether branch could not be fast-forwarded to it (the next turn
    goes on the tip of branch as it is); else as it was given. Raises common.Refused when they are not made again:
    branch moved meanwhile, the remote cannot be fetched, refused the push, moved again (redone), no longer holds base,
    or branch cannot be fast-forwarded to it."""
    top, branch, remote, where, tracking, say = run.top, run.branch, run.remote, run.where, run.tracking, run.say
    if not _undo(made, say):
        raise common.Refused(
            f'the push of {branch} failed and {branch} moved meanwhile: another operation is moving the '
            'repository; nothing was pushed; run it again once it ends'
        )
    if again:
        stuck = not _bring(top, again)
        if not stuck:
            say(moved_line(branch, where))
        return stuck
    try:
        fetch(top, remote)
    except common.Refused as exc:
        raise common.Refused(f'the push of {branch} failed and {remote} cannot be fetched: rolled back') from exc
    now = common.rev(top, tracking)
    if now == base:
        raise common.Refused(f'the push of {branch} was refused ({why}): rolled back; nothing was pushed')
    if redone:
        raise common.Refused(
            f'{remote}/{branch} moved again during the push: rolled back; nothing was pushed; run it again'
        )
    if now is None or not common.is_ancestor(top, base, now):
        raise common.Refused(f'{remote}/{branch} moved and no longer holds {branch}: rolled back; nothing was pushed')
    if not _bring(top, tracking):
        raise common.Refused(
            f'{remote}/{branch} moved and {branch} could not be fast-forwarded to it: rolled back; nothing was pushed'
        )
    say(moved_line(branch, where))
    return stuck
