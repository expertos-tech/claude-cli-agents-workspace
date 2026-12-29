"""The push of a work branch, never forced.

Only the recorded branch leaves, from a HEAD on it, to the same name on the remote. A rewrite of what the remote
holds (an amend or a rebase of pushed commits) is refused with the reason, how to keep the change, and, for a person
who really wants the rewrite, the exact commands to run in a terminal outside Claude Code: this library never runs
them. What leaves is judged first (leave.check, with the checks and the scanner the record holds); the pre-push hook
judges it again, but for the secret scan, which runs once: when git will run the pre-push hook exactly as hooks.install
wrote it (hook_files.in_force), that hook alone scans; else push scans, and a hook that is there does too. Nothing tells
the hook to skip its scan. On success the record keeps pushed=<sha>, the lease of a start over.
"""

import shlex

from . import common, hook_files, leave, record

PUSH_TIMEOUT = 120
# The refusal of a push from a release path (a checkout where a version commit is made, with no branch).
RELEASE_PUSH = 'a release path pushes nothing: its publication does'


def flow_type(git_flow, branch):
    """The type the git flow gives a branch name (git_flow type <branch>), or None when it gives none."""
    code, said, _ = common.flow(git_flow, 'type', branch)
    return said if code == 0 and said else None


def require_work_type(git_flow, branch):
    """Refuses (common.Refused) a recorded branch the git flow gives no work type: a permanent branch, or a name of no
    type, as a record moved onto main or onto a tag's name."""
    if flow_type(git_flow, branch) in (None, 'permanent'):
        raise common.Refused(f'the recorded branch {branch} is not a work branch of the flow: nothing leaves')


def work_branch_of(path, git_flow):
    """The record of the work branch at path, refused (common.Refused) when the git flow gives its branch no work
    type (require_work_type), or for a release path (RELEASE_PUSH)."""
    rec = record.read(path)
    if rec['branch'] is None:
        raise common.Refused(RELEASE_PUSH)
    require_work_type(git_flow, rec['branch'])
    return rec


def stays(branch, again, then=''):
    """The line that ends a refused push: where the branch stays, what to do first (then) and the command that sends
    it (again: a text, None when the caller gives none)."""
    return (f'NOT pushed: {branch} stays only in this path' + (f'; {then}' if then else '') +
            (f'; run: {again}' if again else ''))  # fmt: skip


def remote_sha(path, remote, branch, again=None):
    """The sha the remote holds for the branch (git ls-remote), or None when it has none. Raises common.Refused when
    the remote cannot be read, saying where the branch stays and how to push it again."""
    done = common.git(path, 'ls-remote', remote, f'refs/heads/{branch}', check=False, timeout=60)
    if done.returncode != 0:
        raise common.Refused(
            f'the remote {remote} cannot be read: nothing pushed\n' +
            stays(branch, again, f'once the remote answers, commit again or push: git -C {shlex.quote(path)} push '
                                 f'{shlex.quote(remote)} HEAD:refs/heads/{branch}')
        )  # fmt: skip
    for line in done.stdout.splitlines():
        sha, _, ref = line.partition('\t')
        if ref.strip() == f'refs/heads/{branch}':
            return sha.strip()
    return None


def force_refused(path, remote, branch, held, again=None):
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
        f'{stays(branch, again)}'
    )


def said_by_hook(said):
    """What the pre-push hook said when it refused the push whose output is said, without git's own last line (error:
    failed to push some refs); None when the hook refused nothing (the remote did, or the push failed)."""
    lines = said.splitlines()
    if not any(line.startswith('refused: ') for line in lines[:-1]) or any(line.startswith(' ! [') for line in lines):
        return None
    return '\n'.join(lines[:-1])


def push(path, remote, git_flow, hook_command=None, again=None):
    """Pushes the work branch at path to the same name on remote, never forced. git_flow: the path of the git flow.
    hook_command: the argv hooks.install was given for the hooks of the path, by which push knows its pre-push hook will
    scan for secrets (module docstring; None: push scans). again: the command that pushes the path, named by a refusal.
    Returns the sha pushed; raises common.Refused with the reason and what to do (the commit stays local)."""
    rec = work_branch_of(path, git_flow)
    branch = rec['branch']
    current = common.git(path, 'symbolic-ref', '-q', '--short', 'HEAD', check=False).stdout.strip()
    if current != branch:
        where = f'HEAD is on {current}' if current else 'HEAD is detached'
        raise common.Refused(f'HEAD is not on {branch}: nothing pushed; {where}: what is committed there stays only in '
                             'this path')  # fmt: skip
    sha = common.rev(path, 'HEAD')
    if sha is None:
        raise common.Refused(f'{branch} has no commit: nothing pushed')
    held = remote_sha(path, remote, branch, again)
    if held and held != sha:
        if not common.rev(path, held):
            raise common.Refused(
                f'refused: the remote holds commits of {branch} this path lacks ({held[:12]}): git -C '
                f'{shlex.quote(path)} fetch {shlex.quote(remote)}, merge them, then push; NOT pushed: {branch}' +
                (f'; run: {again}' if again else '')
            )  # fmt: skip
        if not common.is_ancestor(path, held, sha):
            raise common.Refused(force_refused(path, remote, branch, held, again))
    checks = rec['leave'] if isinstance(rec['leave'], list) else list(leave.CHECKS)
    hook_scans = 'secrets' in checks and hook_files.in_force(path, 'pre-push', hook_command)
    own = [name for name in checks if name != 'secrets'] if hook_scans else checks
    problems = leave.check(path, remote, sha, own, rec['scanner'])
    if problems:
        raise common.Refused('refused: ' + '\n'.join(problems) + f'\n{stays(branch, again)}')
    done = common.git(path, 'push', '-q', remote, f'HEAD:refs/heads/{branch}', check=False,
                      timeout=PUSH_TIMEOUT + (leave.SCAN_TIMEOUT if hook_scans else 0))  # fmt: skip
    if done.returncode != 0:
        said = (done.stderr or done.stdout).strip()
        by_hook = said_by_hook(said) if hook_scans else None
        if by_hook is not None:
            raise common.Refused(f'{by_hook}\n{stays(branch, again)}')
        raise common.Refused(
            f'{said}\n' +
            stays(branch, again, 'fix what the lines above say (an amend or a rebase of commits not pushed yet is '
                                 'fine), then commit again or push')
        )  # fmt: skip
    record.write(path, pushed=sha)
    return sha
