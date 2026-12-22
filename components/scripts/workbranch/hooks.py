"""The git hooks of a work branch path and what each one does.

install writes pre-commit, post-commit, post-merge, post-rewrite and pre-push into the path's own <git dir>/hooks as
one-line bash scripts that exec a command the caller gives (an argv) with the hook name, the path
($(git rev-parse --show-toplevel)) and git's own arguments, and points core.hooksPath of the path's own
configuration file there, so a hooks path set elsewhere is never used. That command calls the handlers below.

A release path (a checkout where a version commit is made: no local branch, HEAD detached) has the same hooks with
another rule: a commit goes on its detached HEAD, nothing is pushed after it, and a push from it is refused in a
session (its publication pushes, never the path).

The handlers take locks as a parameter: whether the flow locks of a session apply is the caller's decision, never
tested here. The force refusal and the checks of what leaves hold with or without them.
"""

import os
import shlex

from . import common, leave, push, record

HOOKS = {
    'pre-commit': 'the commit lock of the git flow',
    'post-commit': 'pushes the work branch after each commit',
    'post-merge': 'pushes the work branch after a merge or a pull',
    'post-rewrite': 'pushes the work branch at the end of a rebase',
    'pre-push': 'refuses a force and, in a session, any ref but the own branch; checks what leaves',
}


def install(path, command):
    """Writes the hooks of the work branch path, each exec'ing command (an argv list) with the hook name, the path and
    git's arguments, and sets core.hooksPath of the path's own configuration file to that folder. Returns the folder.
    Raises common.Usage for an empty command, common.Refused when the path is no repository."""
    if not command or not all(isinstance(part, str) and part for part in command):
        raise common.Usage('the hook command is a non-empty argv list')
    gitdir = common.out(path, 'rev-parse', '--absolute-git-dir', check=False)
    if not gitdir or not os.path.isabs(gitdir):
        # Never a folder resolved against the current directory: the hooks go only inside the path's own git dir.
        raise common.Refused(f'{path} is no repository: no git dir for its hooks')
    folder = os.path.join(gitdir, 'hooks')
    os.makedirs(folder, exist_ok=True)
    quoted = ' '.join(shlex.quote(part) for part in command)
    for name, what in HOOKS.items():
        target = os.path.join(folder, name)
        with open(target, 'w', encoding='utf-8') as handle:
            handle.write(f'#!/usr/bin/env bash\n# Written by workbranch.hooks.install: {what}.\n'
                         f'exec {quoted} {name} "$(git rev-parse --show-toplevel)" "$@"\n')  # fmt: skip
        os.chmod(target, 0o755)
    # The path's own configuration file, by its path and from outside any repository: only ever the value
    # <git dir>/hooks.
    config = os.path.join(gitdir, 'config')
    if common.out(os.sep, 'config', '--file', config, '--get-all', 'core.hooksPath', check=False) != folder:
        common.git(os.sep, 'config', '--file', config, '--replace-all', 'core.hooksPath', folder)
    return folder


def rebasing(path):
    """The branch a rebase in progress at path works on (refs/heads/<name>), or None when no rebase runs."""
    for name in ('rebase-merge/head-name', 'rebase-apply/head-name'):
        file = common.out(path, 'rev-parse', '--git-path', name)
        if not os.path.isabs(file):
            file = os.path.join(path, file)
        if os.path.isfile(file):
            with open(file, encoding='utf-8') as handle:
                return handle.readline().strip() or None
    return None


def pre_commit(path, git_flow, locks):
    """The pre-commit hook: with locks, a commit goes only on the path's own branch (a rebase of it, HEAD detached,
    included), and the git flow's check-commit accepts that branch on the recorded base; in a release path, only on
    its detached HEAD. Without locks it allows at once. Raises common.Refused with the reason."""
    if not locks:
        return
    rec = record.read(path)
    branch = rec['branch']
    if branch is None:
        current = common.git(path, 'symbolic-ref', '-q', 'HEAD', check=False).stdout.strip()
        if current:
            raise common.Refused(f'a commit in this release path goes on its detached HEAD, never on {current}: '
                                 f'git checkout --detach')  # fmt: skip
        return
    if not rec['base']:
        raise common.Refused(f'{branch} records no base: commit in a work branch path made by open')
    current = common.git(path, 'symbolic-ref', '-q', 'HEAD', check=False).stdout.strip() or rebasing(path)
    if current != f'refs/heads/{branch}':
        shown = current[len('refs/heads/') :] if current and current.startswith('refs/heads/') else current
        raise common.Refused(
            f'a commit in this path goes only on {branch}, its own branch, never on {shown or "a detached HEAD"}: '
            f'git switch {branch}; other work is another work branch'
        )
    code, _, why = common.flow(git_flow, 'check-commit', '--repo', path, branch, rec['base'])
    if code != 0:
        raise common.Refused(why)


def post(path, remote, git_flow, rewrite=None):
    """The post-commit, post-merge and post-rewrite hooks (rewrite: post-rewrite's argument, amend or rebase): pushes
    the work branch, skipping the amend's post-rewrite (its post-commit pushed it) and the commits inside a rebase
    (its post-rewrite pushes at the end). Never fails the commit: returns the text of what happened, or None when it
    skipped. A release path pushes nothing: None."""
    if rewrite == 'amend':
        return None
    try:
        if record.branch_of(path) is None:
            return None
    except common.Refused:
        pass
    if common.git(path, 'symbolic-ref', '-q', 'HEAD', check=False).returncode != 0:
        return None
    if rewrite != 'rebase' and rebasing(path):
        return None
    try:
        sha = push.push(path, remote, git_flow)
    except common.Refused as error:
        return str(error)
    return f'pushed {record.branch_of(path)} {sha[:12]}'


def scratch(path, remote):
    """Whether the destination of a push, as git gives it to the pre-push hook, is a scratch destination of the work
    branch path: an absolute path (never a named remote of the path, never a URL) to a folder strictly inside the
    path's own tmp/, symbolic links resolved. A throwaway repository of a test lives there; nothing pushed there
    leaves the machine."""
    if not remote or not os.path.isabs(remote):
        return False
    if remote in common.out(path, 'remote', check=False).split():
        return False
    real = common.physical(remote)
    top = common.physical(path)
    if real is None or top is None:
        return False
    tmp = os.path.join(top, 'tmp')
    return real != tmp and common.inside(real, tmp)


def pre_push(path, remote, lines, git_flow, locks, origin=None):
    """The pre-push hook: lines are git's "<local ref> <local sha> <remote ref> <remote sha>", all read first. Each
    ref is asked to the git flow's check-push (never a force; with locks, only the own branch), then what leaves is
    judged (leave.check, with the record's checks and scanner). To a scratch destination of the path (scratch) any
    branch passes, a permanent one included; with locks a tag and a ref outside refs/heads/ stay refused, a force is
    always refused, and what leaves is judged with the commits of origin (the path's own remote, when given) counted
    as sent. A release path: refused with locks (push.RELEASE_PUSH); without them judged as a path with no record
    (never a force, what leaves). Raises common.Refused with the reason."""
    lines = [line.split() for line in lines if line.strip()]
    if any(len(parts) != 4 for parts in lines):
        raise common.Refused('a ref line of the push is not "<local ref> <local sha> <remote ref> <remote sha>"')
    try:
        rec = record.read(path)
    except common.Refused:
        if locks:
            raise
        rec = {'branch': '-', 'leave': None, 'scanner': None}
    if rec['branch'] is None:
        if locks:
            raise common.Refused(push.RELEASE_PUSH)
        rec = {**rec, 'branch': '-'}
    to_scratch = scratch(path, remote)
    flags = ['--locks'] if locks and not to_scratch else []
    for _, local_sha, remote_ref, remote_sha in lines:
        if locks and to_scratch and not remote_ref.startswith('refs/heads/'):
            what = 'a tag' if remote_ref.startswith('refs/tags/') else 'a ref outside refs/heads/'
            raise common.Refused(f'a work branch path never pushes {what} ({remote_ref}), a scratch destination '
                                 f'included')  # fmt: skip
        code, _, why = common.flow(
            git_flow, 'check-push', '--repo', path, *flags, rec['branch'], remote_ref, remote_sha, local_sha
        )
        if code != 0:
            raise common.Refused(why)
    checks = rec['leave'] if isinstance(rec['leave'], list) else list(leave.CHECKS)
    also = origin if to_scratch and origin and origin != remote else None
    for _, local_sha, _, _ in lines:
        problems = leave.check(path, remote, local_sha, checks, rec['scanner'], also=also)
        if problems:
            raise common.Refused('\n'.join(problems))
