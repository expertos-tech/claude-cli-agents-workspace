"""The pull-request route of a protected branch: nothing published, each commit pushed to a side branch.

open_pull_requests() pushes the commit each protected branch was to take to its side branch and runs the caller's
program (--pull-request) to open the pull request; route_of() is that route for publishing.publish(); pull_requests()
reads, on a run again, which side branches were merged; delete_sides() deletes them once merged; next_line() says what
the person (--who, WHO by default) does next.

Alone (args holds the options of the command line, among them pull_request, who, repo and timeout):

    from publication.pull import route_of
    route = route_of(args, flow, 'promote main', updates, tags)   # None without --pull-request
"""

import shlex
import sys

from .common import Refused, Usage, ancestor, git_network, has_commit, network, ref_ok, short, tree_of
from .descent import is_descent
from .log import logged
from .merges import took
from .publishing import PENDING
from .push import push_specs
from .sides import keep_answers, load_sides, own_sides, save_sides, side_name


def route_of(args, flow, run, updates, tags):
    """The route of publish() to a protected branch: with --pull-request, open_pull_requests() for these updates and
    tags; without it, None (the refusal of today)."""
    if not args.pull_request:
        return None
    return lambda found: open_pull_requests(args, flow, run, updates, tags, found)


def open_pull_requests(args, flow, run, updates, tags, found):
    """--pull-request, a protected branch: nothing published; the commit each branch of found ({branch: reason}) was to
    take is pushed to its side branch (one plain push, never forced), and the program opens a pull request from it
    into the branch, through network() and its time limit. Nothing is tagged. Prints the pending lines; returns
    PENDING."""
    repo, remote = args.repo, flow['remote']
    tags = [(name, sha) for name, sha in tags if not is_descent(flow, name)]  # a side branch is named by its version
    sides = [(side_name(args, name, new, tags), name, new) for name, _old, new, _how in updates if name in found]
    for side, _name, _sha in sides:
        if not ref_ok(repo, f'refs/heads/{side}'):
            raise Usage(f'the side branch {side!r} is not a valid branch name')
    for _side, name, _sha in sides:
        print(f'protected: {remote}/{name} ({found[name]})')
    print('nothing published: the push is atomic; the protected branches go by pull request, nothing tagged')
    if not args.dry_run:
        specs = [f'{sha}:refs/heads/{side}' for side, _name, sha in sides]
        done = push_specs(repo, args.timeout, remote, specs)
        if done.returncode:
            said = [line for line in (done.stdout + done.stderr).splitlines() if line.strip()]
            raise Refused(
                f'{remote} rejected the push of the side branches: nothing published', ['  ' + line for line in said]
            )
        kept = load_sides(repo, remote)
        save_sides(repo, remote, dict(kept, **{side: {'branch': name, 'commit': sha} for side, name, sha in sides}))
        keep_answers(repo, remote, sides)
    for side, _name, sha in sides:
        print(f'side branch {side} {short(sha)}' + (' (dry run: not pushed)' if args.dry_run else ''))
    for side, name, sha in sides:
        if args.dry_run:
            print(f'would open: pull request {side} -> {name}')
            continue
        title = f'{run}: {name} to {short(sha)}' + ''.join(f' {t}' for t, at in sorted(tags) if at == sha)
        try:
            done = network(
                [args.pull_request, repo, side, name, title], args.timeout, f'the pull-request program for {side}'
            )
        except Usage as err:
            raise Refused(
                f'{err}: the pull request {side} -> {name} is not open',
                [
                    f'the side branch {side} is on {remote}: open a pull request from it into {name}, then run '
                    'the same command again'
                ],
            ) from err
        if done.stdout.strip():
            print(done.stdout.rstrip(), file=sys.stderr)
        logged(args, 'pr', run, side, name, sha)
        print(f'opened: pull request {side} -> {name}')
    next_line(args, len(sides))
    for side, name, _sha in sides:
        print(f'pending: pull request {side} -> {name}')
    return PENDING


def next_line(args, number):
    """What the person (--who) does next while pull requests are open."""
    plural = number > 1
    print(
        f'next: {args.who} merges the pull request' + ('s' if plural else '') + '; the same command, run again, '
        'tags what was merged and deletes the side branch' + ('es' if plural else '')
    )


def pull_requests(args, flow, state, branches):
    """--pull-request: the side branches of this command into branches on the remote (<command>-<branch>/...), only
    those this script made (own_sides: a branch of that name it did not make, a work branch, is never one), judged
    against the branch tips: merged when the tip is the side branch's commit, or has its tree (a merge commit, a squash
    merge) and is not one of its ancestors; still open when the side branch holds the tip (the tip is one of its
    ancestors, even with the same tree, as a way down that changes no file makes; or it took it by a squash merge),
    refused otherwise. Returns None when there is none (or no --pull-request), PENDING after printing the open ones,
    or the merged ones [(side, branch, sha)]."""
    if not args.pull_request:
        return None
    repo, remote, heads = args.repo, flow['remote'], state['heads']
    mine = own_sides(args, flow)
    sides = sorted(
        (name, branch, sha)
        for name, sha in state['all'].items()
        for branch in branches
        if name.startswith(f'{args.command}-{branch}/') and name in mine
    )
    if not sides:
        return None
    for side, _branch, sha in sides:
        if has_commit(repo, sha):
            continue
        if args.dry_run:
            raise Usage(
                f'{remote}/{side} {short(sha)} is not in the repository and a dry run fetches nothing: run '
                f'git -C {shlex.quote(repo)} fetch {remote} {side} first'
            )
        git_network(repo, args.timeout, 'fetch', '--quiet', '--no-tags', remote, f'refs/heads/{side}')
        if not has_commit(repo, sha):
            raise Usage(f'the fetch of {remote}/{side} did not bring {short(sha)} into the repository')
    merged, still = [], []
    for side, branch, sha in sides:
        tip = heads[branch]
        if tip == sha:
            merged.append((side, branch, sha))
        elif ancestor(repo, tip, sha):  # the tip is behind the side branch: nothing merged yet, whatever its tree
            still.append((side, branch, sha))
        elif tree_of(repo, tip) == tree_of(repo, sha):
            merged.append((side, branch, sha))
        elif took(repo, tip, sha):
            still.append((side, branch, sha))
        else:
            raise Refused(
                f'{remote}/{branch} ({short(tip)}) holds neither the side branch {side} ({short(sha)}) nor '
                f'its tree: the pull request merged another tree, or {branch} moved since; nothing tagged',
                [
                    f'see the pull request {side} -> {branch}; once it is settled, delete the side branch '
                    f'(git -C {shlex.quote(repo)} push {remote} --delete {side}) and publish again'
                ],
            )
    for side, branch, _sha in merged:
        print(f'merged: pull request {side} -> {branch} ({short(heads[branch])})')
    if still:
        print('nothing published: a pull request is still open, nothing tagged')
        next_line(args, len(still))
        for side, branch, _sha in still:
            print(f'pending: pull request {side} -> {branch}')
        return PENDING
    return merged


def delete_sides(args, flow, run, merged):
    """Deletes the side branches of the merged pull requests on the remote, one plain atomic push of deletions (never
    forced), and logs deleted for each; one it cannot delete is left to the closing check, which names it."""
    if not merged:
        return
    if args.dry_run:
        for side, _branch, _sha in merged:
            print(f'would delete: side branch {side}')
        return
    specs = [f':refs/heads/{side}' for side, _branch, _sha in merged]
    try:
        done = push_specs(args.repo, args.timeout, flow['remote'], specs)
    except (Refused, Usage) as err:
        print(f'attention: the side branches were not deleted: {err}', file=sys.stderr)
        return
    if done.returncode:
        print(
            f'attention: {flow["remote"]} kept the side branches: {(done.stderr or done.stdout).strip()}',
            file=sys.stderr,
        )
        return
    for side, branch, sha in merged:
        logged(args, 'deleted', run, side, branch, sha)
        print(f'deleted: side branch {side}')
    kept = load_sides(args.repo, flow['remote'])
    save_sides(args.repo, flow['remote'], {k: v for k, v in kept.items() if k not in {s for s, _b, _sha in merged}})


WHO = 'the person'
