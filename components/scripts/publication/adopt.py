"""adopt: a branch of the chain the remote lacks, created once at a commit.

run_adopt() is publication.py adopt: the branch created on the remote at --at, a commit the branch above holds, or else
the branch below it (the way down from above then left pending), by a plain push of a creation, never forced;
chain_state() reads the chain on the remote; left_down() gives the ways down a branch leaves with its neighbours.

Alone (args as the command line gives them, flow from flow.load_flow()):

    from publication.adopt import run_adopt
    raise SystemExit(run_adopt(args, flow))
"""

import shlex

from .closing_check import closing
from .common import Refused, Usage, commits, count, git, git_network, has_commit, resolve, short
from .descent import held_down
from .local_branches import follow_local
from .log import logged
from .remote import read_remote


def chain_state(repo, flow, fetch, timeout):
    """The tips of the chain's branches the remote holds, the others left out: read with one ls-remote, then, with
    fetch, the objects of those branches fetched; each one must be in the repository. Each call within timeout
    seconds."""
    remote, chain = flow['remote'], flow['branches']
    heads, _tags = read_remote(repo, flow, timeout)
    present = [b for b in chain if b in heads]
    if fetch and present and not flow['local']:
        git_network(repo, timeout, 'fetch', '--quiet', '--no-tags', remote, *[f'refs/heads/{b}' for b in present])
    for branch in present:
        if not has_commit(repo, heads[branch]):
            raise Usage(
                f'{remote}/{branch} {short(heads[branch])} is not in the repository: '
                f'run git -C {shlex.quote(repo)} fetch {remote} first'
            )
    return {b: heads[b] for b in present}


def left_down(repo, flow, heads, name):
    """The ways down the branch name leaves, between it and its neighbours in the chain the remote holds: the branch
    above holding commits it lacks, and it holding commits the branch below lacks (a squash merge holds them, took)."""
    chain, found = flow['branches'], []
    at = chain.index(name)
    for upper, lower in ((chain[at + 1], name), (name, chain[at - 1] if at else None)):
        if lower in heads and upper in heads and not held_down(repo, flow, heads[upper], heads[lower]):
            found.append(f'{upper} holds {commits(count(repo, heads[lower], heads[upper]))} {lower} lacks')
    return found


def run_adopt(args, flow):
    """Creates on the remote a branch of the chain it lacks, at --at, which the branch above holds, or else the branch
    below it (a commit only the branch below has: the way down from above left pending): a plain push of a creation,
    never forced; the branch that holds --at and the branch created read again after it. Present at --at: nothing
    moves."""
    repo, remote, chain = args.repo, flow['remote'], flow['branches']
    name = args.branch[0]
    if name not in chain[:-1]:
        raise Usage(
            f'--branch {name}: not a branch of the chain below the last ({", ".join(chain[:-1])}): the branch '
            'above it holds --at'
        )
    above = chain[chain.index(name) + 1]
    below = chain[chain.index(name) - 1] if chain.index(name) else None
    run = f'adopt {name}'
    heads = chain_state(repo, flow, not args.dry_run, args.timeout)
    sha = resolve(repo, args.at, '--at')
    holder = next((b for b in (above, below) if b in heads and held_down(repo, flow, sha, heads[b])), None)
    nor = f' nor by {remote}/{below} ({short(heads[below])})' if below in heads else ''
    if holder is None and above not in heads:
        raise Refused(
            f'{remote} holds no branch {above}, the branch above {name}: it must hold --at {short(sha)}'
            + (f', or {remote}/{below}, the branch below it' if below else '')
            + (f' (--at is not held by {remote}/{below})' if nor else '')
        )
    if holder is None:
        raise Refused(
            f'--at {short(sha)} is not held by {remote}/{above} ({short(heads[above])}){nor}: {name} is created '
            f'only at a commit the branch above it or the branch below it holds',
            [f'give a commit of {remote}/{above}' + (f' or of {remote}/{below}' if below else '')],
        )
    if name in heads:
        if heads[name] != sha:
            raise Refused(
                f'{remote}/{name} is at {short(heads[name])}, not at --at {short(sha)}: adopt never moves a branch',
                ['to move it, publish it with promote, fix or down'],
            )
        print(f'branch {name} present at {short(sha)}')
        for line in left_down(repo, flow, heads, name):
            print(f'pending: {line}')
        return 0
    after = dict(heads, **{name: sha})
    if args.dry_run:
        print(f'branch {name} would be created at {short(sha)}')
        for line in left_down(repo, flow, after, name):
            print(f'pending: {line}')
        follow_local(args, flow, [(name, '', sha, 'created')], [])
        print(f'dry run: would create {name} on {remote} by a plain push; nothing published')
        return 0
    if flow['local']:
        done = git(repo, 'update-ref', f'refs/heads/{name}', sha, '', ok=(0, 1, 128))
        flags = ['*']
    else:
        done = git_network(
            repo, args.timeout, 'push', '--porcelain', remote, f'{sha}:refs/heads/{name}', ok=(0, 1, 128)
        )
        flags = [line.split('\t')[0] for line in done.stdout.splitlines() if line.count('\t') == 2]
    if done.returncode or flags != ['*']:
        said = [line for line in (done.stdout + done.stderr).splitlines() if line.strip()]
        raise Refused(
            f'{remote} did not take {name} as a new branch at {short(sha)}'
            + (': it was created meanwhile, and the push moved it' if not done.returncode else ''),
            ['  ' + line for line in said] + ['see the branch with the status command'],
        )
    logged(args, 'pushed', run, holder, name, sha)
    now, _tags = read_remote(repo, flow, args.timeout)
    if now.get(holder) != heads[holder]:
        raise Refused(
            f'{remote}/{holder} moved during the adoption ({short(heads[holder])} to '
            f'{short(now.get(holder, "gone"))}): {name} was created at {short(sha)}, held by the old tip',
            [f'check that {name} is where it should be (the status command), then adopt again'],
        )
    try:
        if not flow['local']:
            git_network(repo, args.timeout, 'fetch', '--quiet', '--no-tags', remote, f'refs/heads/{name}')
    except Refused as err:
        raise Refused(
            f'{err}, after the push: {name} created, its remote-tracking ref not updated',
            [f'run git -C {shlex.quote(repo)} fetch {remote}'],
        ) from err
    # The remote-tracking ref fetched first, so it shows where the branch is now.
    if now.get(name) != sha:
        raise Refused(
            f'{remote}/{name} is at {short(now.get(name, "gone"))}, not at {short(sha)}: someone moved it meanwhile; '
            'nothing else changed',
            [f'{name} was created at {short(sha)}: see where it is with the status command'],
        )
    print(f'branch {name} created at {short(sha)}')
    for line in left_down(repo, flow, dict(now, **{name: sha}), name):
        print(f'pending: {line}')
    return closing(args, flow, [(name, '', sha, 'created')], [], False)
