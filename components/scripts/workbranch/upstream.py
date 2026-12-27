"""The remote branch of a transition commit: the fetch, and the push of a commit by its sha, a plain fast-forward, never
forced; the commits of the branch ahead of it, each judged a transition commit alone or not (pending_problems), pushed
first when every one is and passes the secret scan (publish_pending), or sat on with hand (Held); where a transition of
a data root in a repository of its own is made (stand, Stand); and what a push that fails leaves, with its lines
(failed_push, kept_line, refused_push, moved_line).

"module docstring", in the docstrings below, is the docstring of ./transition.py: "A stopped run", "With hand", "There
too" and "With stays False" say what these functions decide.

Used alone, with the folder above ./workbranch/ on sys.path; nothing runs on import:

    from workbranch import common
    from workbranch.upstream import ahead_commits, fetch

    fetch('/srv/acme', 'origin')
    base = common.rev('/srv/acme', 'refs/remotes/origin/developer')
    for _parents, sha, title in ahead_commits('/srv/acme', 'developer', base) or []:
        print('not pushed yet:', sha[:12], title)
"""

import dataclasses
import os
import shlex

from . import common, leave
from .one_commit import shape_problems


def fetch(repo, remote):
    """Fetches the remote in the repository; raises common.Refused when it cannot."""
    try:
        common.git(repo, 'fetch', '-q', remote)
    except common.Refused as exc:
        raise common.Refused(f'could not fetch {remote} ({exc}): nothing was committed or pushed') from exc


def unreachable(repo, remote):
    """Fetches the remote: None, or why it cannot be read, on one line."""
    try:
        fetch(repo, remote)
    except common.Refused as exc:
        return ' '.join(str(exc.__cause__ or exc).split())
    return None


def _push(repo, remote, made, branch, during=None):
    """Pushes the commit made, by its sha, to refs/heads/<branch> of the remote, never forced: (True, '') or (False,
    git's message). during: run once git push has started, before its result is read (common.git)."""
    try:
        done = common.git(repo, 'push', '-q', remote, f'{made}:refs/heads/{branch}', check=False, during=during)
    except common.Refused as exc:
        return False, str(exc)
    if done.returncode == 0:
        return True, ''
    return False, (done.stderr or done.stdout).strip() or f'exit {done.returncode}'


def said_by_remote(why):
    """The line of git's message of a push that failed that says why: the first one the remote printed, else the one of
    the ref git did not push, else the first."""
    lines = [line.strip() for line in why.splitlines() if line.strip()]
    for mark in ('remote: ', '! ['):
        for line in lines:
            if line.startswith(mark):
                return line.removeprefix('remote: ').strip()
    return lines[0] if lines else 'git said nothing'


def not_here(remote, branch):
    """Why a transition stays here when the remote has commits the branch does not hold."""
    return f'{remote}/{branch} has commits that are not here'


def ahead_commits(repo, branch, base):
    """The commits of <branch> not on base, oldest first, as (parents, sha, title); None when HEAD is not on branch,
    branch is not ahead of base or does not hold base: repo_problems judges those as before."""
    if common.out(repo, 'symbolic-ref', '-q', '--short', 'HEAD', check=False) != branch:
        return None
    tip = common.rev(repo, f'refs/heads/{branch}')
    if tip is None or tip == base or not common.is_ancestor(repo, base, tip):
        return None
    found = []
    for line in common.out(repo, 'rev-list', '--reverse', '--topo-order', '--parents', f'{base}..{tip}').splitlines():
        words = line.split()
        found.append((words[1:], words[0], common.out(repo, 'log', '-1', '--format=%s', words[0])))
    return found


def pending_problems(repo, rel, base, commits, pending, index_py, index_args=()):
    """Why the commits ahead of base (ahead_commits) are not one line of transition commits alone: {sha: one line}
    of each commit that is not: a commit whose one parent is not the commit before it (a merge, a side line), a title
    pending(parent, sha, title) names no transition of (None), or a commit index_py shape refuses for that
    transition's shape."""
    problems, parent = {}, base
    for parents, sha, title in commits:
        named = f'{sha[:12]} {title}'
        if parents != [parent]:
            problems[sha] = f'{named}: not a transition commit (not one commit on the one before it)'
        else:
            shape = pending(parent, sha, title)
            if shape is None:
                problems[sha] = f'{named}: not a transition commit'
            else:
                found = shape_problems(repo, rel, parent, sha, shape, index_py, index_args)
                if found:
                    problems[sha] = f'{named}: not that transition commit alone: {"; ".join(found)}'
        parent = sha
    return problems


@dataclasses.dataclass(frozen=True)
class Held:
    """A commit of the branch the remote does not have, that a transition sits on (commit's hand): its parents, sha and
    title, and whether it is a transition commit alone."""

    parents: tuple
    sha: str
    title: str
    transition: bool


def _held(commits, problems):
    """Each commit ahead (ahead_commits) as a Held, given the problems of those that are no transition
    (pending_problems)."""
    return tuple(Held(tuple(parents), sha, title, sha not in problems) for parents, sha, title in commits)


def under_lines(held):
    """The line of each commit a pushed transition sat on, oldest first."""
    return [
        f'pushed: {one.title} {one.sha[:12]}'
        if one.transition
        else f'with a commit it sits on, not a transition of the index: {one.sha[:12]} {one.title}'
        for one in held
    ]


def held_line(repo, branch, remote, held):
    """The attention line of a transition with nothing of its own to commit, on commits the remote does not have."""
    named = ', '.join(f'{one.sha[:12]} {one.title}' for one in held)
    return (
        f'attention: {branch} holds {len(held)} commit(s) not on {remote}/{branch}, and nothing was pushed: {named}; '
        f'to push them: git -C {shlex.quote(repo)} push {remote} {branch}'
    )


def pending_scan_problems(repo, commits, scanner):
    """The secret scan of every commit ahead (each a Held), on its own (git rev-list <sha> --not <its parents>), by
    the scanner given (the contract of leave.scan): one problem per commit with a secret found or whose scan cannot run
    (no scanner included), naming the commit, with what the scanner printed."""
    problems = []
    for one in commits:
        problem = leave.scan(repo, [one.sha, *(['--not', *one.parents] if one.parents else [])], scanner)
        if problem:
            problems.append(f'{one.sha[:12]} {one.title}: {problem}')
    return problems


def no_scanner_problems(commits):
    """The refusal of commits ahead with no scanner given: one line saying a commit left unpushed is pushed first
    only with a scanner, then one line naming each commit."""
    return [
        'a transition commit left unpushed is pushed first only with a scanner (its secret scan), and none is given: '
        'nothing was pushed',
        *(f'{sha[:12]} {title}: not scanned, not pushed' for _parents, sha, title in commits),
    ]


def publish_pending(repo, rel, branch, remote, base, pending, index_py, say, index_args=(), scanner=None, hand=False):
    """Pushes the transition commits a stopped run left on <branch> ahead of <remote>/<branch> (base), one by one, each
    by its sha, a plain fast-forward, one line "pushed: <title> <sha>" each: only when every commit ahead is a
    transition commit alone (pending_problems) and then every one passes the secret scan (pending_scan_problems,
    scanner: the argv of the scan, the one a transition's own scan uses). With no scanner, none is pushed
    (no_scanner_problems). Returns (the new base, the problems naming each commit that is not: then nothing is pushed,
    [], ''). With hand, a commit that is no transition is no problem: nothing is pushed here, and it returns (the tip of
    branch, [], every commit ahead as a Held, oldest first, ''), for the transition to sit on them; and so it returns,
    with those not pushed and git's message, when a push fails. Nothing ahead, or a branch the checks refuse for another
    reason: (base, [], [], ''), unchanged. Raises common.Refused when a push fails without hand, naming what was pushed
    before it."""
    commits = ahead_commits(repo, branch, base)
    if not commits:
        return base, [], [], ''
    problems = pending_problems(repo, rel, base, commits, pending, index_py, index_args)
    ahead = _held(commits, problems)
    if problems and hand:
        return ahead[-1].sha, [], ahead, ''
    if problems:
        return base, list(problems.values()), [], ''
    if not scanner:
        return base, no_scanner_problems(commits), [], ''
    problems = pending_scan_problems(repo, ahead, scanner)
    if problems:
        return base, problems, [], ''
    for at, (parents, sha, title) in enumerate(commits):
        parent = parents[0]
        pushed, why = _push(repo, remote, sha, branch)
        if not pushed and hand:
            return ahead[-1].sha, [], ahead[at:], why
        if not pushed:
            raise common.Refused(
                f'the push of {title} {sha[:12]}, a transition commit left unpushed, failed ({why}): nothing more was '
                f'committed or pushed; {remote}/{branch} holds {parent[:12]}'
            )
        say(f'pushed: {title} {sha[:12]}')
    if hand:
        unreachable(repo, remote)  # Each push moved the tracking ref: a remote lost since is no refusal.
    else:
        fetch(repo, remote)
    return common.rev(repo, f'refs/remotes/{remote}/{branch}'), [], [], ''


@dataclasses.dataclass(frozen=True)
class Stand:
    """Where a transition is made: on the commit base, unless problems says why not. held: the commits of the branch
    the remote does not have that it sits on; behind: the tip of the branch, to be fast-forwarded to base first, or
    None; why: why it stays here, not pushed, on one line, or None; missing: the remote has commits the branch does not
    hold; failed: git's message of the push of a commit of held that failed."""

    base: str
    problems: tuple = ()
    held: tuple = ()
    behind: str = None
    why: str = None
    missing: bool = False
    failed: str = ''


def stand(repo, rel, branch, remote, pending, index_py, tell, index_args, scanner, stuck):
    """The Stand of a transition of a data root in a repository of its own, after a fetch (module docstring, "There
    too"): <remote>/<branch>, the transitions left ahead of it pushed first, or the tip of branch, on the commits ahead
    (publish_pending, with hand); a branch behind it with nothing of its own is to be fast-forwarded (stuck: that was
    refused already, so the transition goes on the tip as it is). The remote cannot be fetched: the same on
    <remote>/<branch> as of the last fetch, nothing pushed."""
    away = unreachable(repo, remote)
    known = common.rev(repo, f'refs/remotes/{remote}/{branch}')
    tip = common.rev(repo, f'refs/heads/{branch}')
    if known is None or tip is None:
        return Stand(tip if away else known, why=away)
    if tip != known and not stuck and common.is_ancestor(repo, tip, known):
        return Stand(known, behind=tip, why=away)
    if not common.is_ancestor(repo, known, tip):
        lacking = not_here(remote, branch)
        return Stand(tip, why=f'{away}; {lacking}' if away else lacking, missing=True)
    if away:
        commits = ahead_commits(repo, branch, known) or []
        problems = pending_problems(repo, rel, known, commits, pending, index_py, index_args)
        return Stand(tip, held=_held(commits, problems), why=away)
    base, problems, held, failed = publish_pending(
        repo, rel, branch, remote, known, pending, index_py, tell, index_args, scanner, hand=True
    )
    return Stand(base, tuple(problems), tuple(held), failed=failed)


def failed_push(repo, branch, remote, base, made, why):
    """What a push of made, commits on base, that failed (why, git's message) leaves, read after a fetch: (why they
    stay here, on one line; whether the remote has commits made does not hold; the tip of those, when they are on base,
    so the transition can be made again on top of them, else None)."""
    away = unreachable(repo, remote)
    now = common.rev(repo, f'refs/remotes/{remote}/{branch}')
    if away or now is None or common.is_ancestor(repo, now, made):
        return away or said_by_remote(why), False, None
    return not_here(remote, branch), True, now if common.is_ancestor(repo, base, now) else None


def kept_line(data, branch, remote, why, missing=False, stops=False):
    """The attention line of a transition commit that stays on the branch, not pushed (why, on one line), of the data
    root at data; missing: the remote has commits the branch does not hold, so they come in first; stops: why refuses
    the next transition too (a secret, a scan that cannot run, another branch checked out)."""
    at = f'git -C {shlex.quote(data)}'
    said = f'attention: the push of {os.path.basename(data)} failed ({why}): the commit stays local; '
    if stops:
        return f'{said}the next command that writes there is refused until that is fixed'
    if missing:
        return (
            f'{said}bring in what {remote}/{branch} has first ({at} merge {remote}/{branch}), then the next command '
            'that writes there sends it'
        )
    return f'{said}the next command that writes there sends it, or: {at} push {remote} {branch}'


def refused_push(title, where, why, again=False):
    """The refusal of a transition whose push failed, with stays False (nothing stays): why on one line; again: the
    remote branch (where) moved again during the push made once more on it."""
    if again:
        return common.Refused(f'{where} moved again during the push: rolled back; nothing was pushed; run it again')
    return common.Refused(f'the push of {title} was refused ({why}): rolled back; nothing was pushed')


def moved_line(branch, where):
    """The line of a remote branch (where) that moved during the push, the branch brought to it."""
    return f'{where} moved during the push: {branch} fast-forwarded to it; checking and committing again, once'


def _bring(repo, base):
    """Fast-forwards the branch checked out to base; False when git refuses (a file not committed is in the way)."""
    return common.git(repo, 'merge', '-q', '--ff-only', base, check=False).returncode == 0
