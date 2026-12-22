"""The push of a work branch, never forced.

Only the recorded branch leaves, from a HEAD on it, to the same name on the remote. A rewrite of what the remote
holds (an amend or a rebase of pushed commits) is refused with the reason, how to keep the change, and, for a person
who really wants the rewrite, the exact commands to run in a terminal outside Claude Code: this library never runs
them. What leaves is judged first (leave.check, with the checks and the scanner the record holds); the pre-push hook
judges it again. On success the record keeps pushed=<sha>, the lease of a start over.
"""

import shlex

from . import common, leave, record

PUSH_TIMEOUT = 120
# The refusal of a push from a release path (a checkout where a version commit is made, with no branch).
RELEASE_PUSH = 'a release path pushes nothing: its publication does'


def flow_type(git_flow, branch):
    """The type the git flow gives a branch name (git_flow type <branch>), or None when it gives none."""
    code, said, _ = common.flow(git_flow, 'type', branch)
    return said if code == 0 and said else None


def work_branch_of(path, git_flow):
    """The record of the work branch at path, refused (common.Refused) when the git flow gives its branch no work
    type (a permanent branch, or a name of no type), or for a release path (RELEASE_PUSH)."""
    rec = record.read(path)
    if rec['branch'] is None:
        raise common.Refused(RELEASE_PUSH)
    kind = flow_type(git_flow, rec['branch'])
    if kind in (None, 'permanent'):
        raise common.Refused(f'the recorded branch {rec["branch"]} is not a work branch of the flow: nothing leaves')
    return rec


def remote_sha(path, remote, branch):
    """The sha the remote holds for the branch (git ls-remote), or None when it has none. Raises common.Refused when
    the remote cannot be read."""
    done = common.git(path, 'ls-remote', remote, f'refs/heads/{branch}', check=False, timeout=60)
    if done.returncode != 0:
        raise common.Refused(f'the remote {remote} cannot be read: nothing pushed')
    for line in done.stdout.splitlines():
        sha, _, ref = line.partition('\t')
        if ref.strip() == f'refs/heads/{branch}':
            return sha.strip()
    return None


def force_refused(path, remote, branch, held):
    """The text of a refused rewrite: why, how to keep the change, and the commands a person runs in a terminal
    outside Claude Code to replace the remote branch anyway (a deletion with a lease, then a plain push, so the hooks
    still judge what leaves)."""
    short = held[:12]
    quoted = shlex.quote(path)
    return (
        f'refused: {branch} on the remote ({short}) is not in what this push sends: that is a force push (an amend or '
        f'a rebase of pushed commits), which a work branch never does.\n'
        f'To keep the change, commit it on top of what is pushed: git -C {quoted} reset --soft {held}, then git '
        f'commit.\n'
        f'To replace the remote branch anyway, a person runs these in a terminal outside Claude Code (never the '
        f'session):\n'
        f'  git -C {quoted} push --force-with-lease=refs/heads/{branch}:{held} {shlex.quote(remote)} '
        f':refs/heads/{branch}\n'
        f'  git -C {quoted} push {shlex.quote(remote)} HEAD:refs/heads/{branch}\n'
        f'NOT pushed: the commit stays only in this path'
    )


def push(path, remote, git_flow):
    """Pushes the work branch at path to the same name on remote, never forced. git_flow: the path of the git flow.
    Returns the sha pushed; raises common.Refused with the reason and what to do (the commit stays local)."""
    rec = work_branch_of(path, git_flow)
    branch = rec['branch']
    current = common.git(path, 'symbolic-ref', '-q', '--short', 'HEAD', check=False).stdout.strip()
    if current != branch:
        raise common.Refused(f'HEAD is not on {branch}: nothing pushed')
    sha = common.rev(path, 'HEAD')
    if sha is None:
        raise common.Refused(f'{branch} has no commit: nothing pushed')
    held = remote_sha(path, remote, branch)
    if held and held != sha:
        if not common.rev(path, held):
            raise common.Refused(
                f'refused: the remote holds commits of {branch} this path lacks ({held[:12]}): git -C '
                f'{shlex.quote(path)} fetch {shlex.quote(remote)}, merge them, then push; NOT pushed'
            )
        if not common.is_ancestor(path, held, sha):
            raise common.Refused(force_refused(path, remote, branch, held))
    checks = rec['leave'] if isinstance(rec['leave'], list) else list(leave.CHECKS)
    problems = leave.check(path, remote, sha, checks, rec['scanner'])
    if problems:
        raise common.Refused('refused: ' + '\n'.join(problems) + '\nNOT pushed: the commit stays only in this path')
    done = common.git(path, 'push', '-q', remote, f'HEAD:refs/heads/{branch}', check=False, timeout=PUSH_TIMEOUT)
    if done.returncode != 0:
        said = (done.stderr or done.stdout).strip()
        raise common.Refused(
            f'{said}\nNOT pushed: the commit stays only in this path; fix what the lines above say (an amend or a '
            f'rebase of commits not pushed yet is fine), then commit again or push'
        )
    record.write(path, pushed=sha)
    return sha
