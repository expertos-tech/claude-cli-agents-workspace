"""--follow-local: the local branches and tags of the repository brought to what a publication published.

follow_local() brings each local branch a publication moved to the commit the remote holds now (created when absent, a
fast-forward when it is an ancestor; a branch holding commits the remote lacks, or a move that fails, is an attention
line, left as it is) and writes each of its tags locally when absent (follow_branch, follow_tag); checked_out() gives
the branches checked out in a worktree of the repository.

Alone (args as the command line gives them, flow from flow.load_flow()):

    from publication.local_branches import checked_out, follow_local
    print(checked_out('/srv/acme'))   # {'developer': '/srv/acme'}
    follow_local(args, flow, [('qa', old, new, 'fast-forward to developer')], [('v1.2.0-rc.1', new)])
"""

import shlex

from .common import Refused, Usage, ancestor, attention, commits, count, git, git_network, has_commit, short


def checked_out(repo):
    """{branch: worktree path} of the branches checked out in a worktree of repo (its own working tree among them)."""
    found, path = {}, None
    for line in git(repo, 'worktree', 'list', '--porcelain').stdout.splitlines():
        if line.startswith('worktree '):
            path = line[len('worktree ') :]
        elif line.startswith('branch refs/heads/') and path:
            found[line[len('branch refs/heads/') :]] = path
    return found


def follow_branch(args, flow, name, new, worktrees):
    """Brings the local branch name to new, the commit published on the remote: created when absent, a fast-forward
    when it is an ancestor (merge --ff-only in the worktree that has it checked out, else update-ref with its old
    value); a branch holding commits the remote lacks, or a move that fails, is an attention line, left as it is."""
    repo, remote, dry = args.repo, flow['remote'], args.dry_run
    ref, quoted = f'refs/heads/{name}', shlex.quote(repo)
    local = git(repo, 'rev-parse', '--verify', '--quiet', ref, ok=(0, 1)).stdout.strip()
    if not has_commit(repo, new) and dry:
        print(f'local {name} would follow {remote}/{name} (its new commit is made at the push)')
        return
    if not has_commit(repo, new):
        attention(
            f'local {name}: {short(new)} is not in the repository; the local branch is left as it is',
            f'git -C {quoted} fetch {remote}',
        )
        return
    if local == new:
        print(f'local {name} {short(new)} (already there)')
        return
    if not local:
        if dry:
            print(f'local {name} would be created at {short(new)}')
            return
        done = git(repo, 'update-ref', ref, new, '', ok=(0, 1, 128))
        if done.returncode:
            attention(
                f'local {name} was not created at {short(new)}: {(done.stderr or done.stdout).strip()}',
                f'git -C {quoted} branch {shlex.quote(name)} {new}',
            )
            return
        print(f'local {name} created at {short(new)}')
        return
    if not ancestor(repo, local, new):
        number = count(repo, new, local)
        attention(
            f'local {name} ({short(local)}) holds {commits(number)} {remote}/{name} lacks: left as it is',
            f'see them: git -C {quoted} log --oneline {new}..{ref}',
            f'then merge {remote}/{name} into {name} where it is checked out, or move it by hand',
        )
        return
    path = worktrees.get(name)
    how = f'fast-forward, in {path}' if path else 'fast-forward'
    if dry:
        print(f'local {name} {short(local)}..{short(new)} would be moved ({how})')
        return
    if path:
        done = git(path, 'merge', '--ff-only', '--quiet', new, ok=(0, 1, 128))
        again = f'git -C {shlex.quote(path)} merge --ff-only {new}'
    else:
        done = git(repo, 'update-ref', ref, new, local, ok=(0, 1, 128))
        again = f'git -C {quoted} update-ref {ref} {new} {local}'
    if done.returncode:
        said = ' '.join(line.strip() for line in (done.stderr or done.stdout).strip().splitlines()[-3:])
        attention(
            f'local {name} ({short(local)}) was not moved to {short(new)}: {said or f"exit {done.returncode}"}',
            f'once it can move (its changes committed or put aside): {again}',
        )
        return
    print(f'local {name} {short(local)}..{short(new)} ({how})')


def follow_tag(args, flow, name, sha):
    """Writes the local tag name, published on sha, when absent (fetched from the remote, within --timeout); a local
    tag on another commit, or a fetch that fails, is an attention line."""
    repo, remote, quoted = args.repo, flow['remote'], shlex.quote(args.repo)
    ref = f'refs/tags/{name}'
    there = git(repo, 'rev-parse', '--verify', '--quiet', f'{ref}^{{commit}}', ok=(0, 1, 128)).stdout.strip()
    if there == sha:
        return
    if there:
        attention(
            f'local tag {name} is on {short(there)}, not on {short(sha)} where {remote} holds it: left as it is',
            f'git -C {quoted} tag -d {shlex.quote(name)}',
            f'git -C {quoted} fetch --no-tags {remote} {ref}:{ref}',
        )
        return
    if args.dry_run:
        print(f'local tag {name} would be written on {short(sha)}')
        return
    try:
        done = git_network(repo, args.timeout, 'fetch', '--quiet', '--no-tags', remote, f'{ref}:{ref}', ok=(0, 1, 128))
        said = (done.stderr or done.stdout).strip() if done.returncode else ''
    except (Refused, Usage) as err:
        said = str(err)
    if said:
        attention(f'local tag {name} was not written: {said}', f'git -C {quoted} fetch --no-tags {remote} {ref}:{ref}')
        return
    print(f'local tag {name} {short(sha)} (fetched)')


def follow_local(args, flow, updates, tags):
    """--follow-local: after a publication, each local branch it published brought to the commit the remote holds now
    and each of its tags written locally when absent; never fatal. With no remote there is nothing to follow: the
    publication moves the local branches itself."""
    if not getattr(args, 'follow_local', False) or flow['local']:
        return
    worktrees = checked_out(args.repo)
    last = {}
    for name, _old, new, _how in updates:
        last[name] = new
    for name, new in last.items():
        follow_branch(args, flow, name, new, worktrees)
    for name, sha in sorted(set(tags)):
        follow_tag(args, flow, name, sha)
