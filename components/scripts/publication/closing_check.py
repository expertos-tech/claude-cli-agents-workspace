"""The closing check of a publication: what is missing on the remote, the local branches and the worktree.

closing_check() reads, read only, whether the remote holds each branch and tag at its commit, whether a way down is
left, whether the side branches of the pull requests and a work branch are gone, whether the local branches hold what
was published and the working tree is clean; closing_report() prints the pending lines and the verdict; closing() is the
check at the end of every publication; run_check() is publication.py check.

Alone:

    from publication.closing_check import closing_check, closing_report
    from publication.flow import load_flow
    flow = load_flow('/srv/acme', '/srv/acme-flow.json')
    want = {'branches': [('qa', '3f2a9c1...')], 'tags': [('v1.2.0-rc.1', '3f2a9c1...')], 'local': True,
            'clean': False, 'down': True, 'gone': [], 'pr': []}
    found = closing_check('/srv/acme', flow, 120, want)
    raise SystemExit(closing_report(found))
"""

import os

from .common import Refused, Usage, git, has_commit, holds, pairs, ref_ok, short
from .descent import pending
from .local_branches import follow_local
from .remote import read_remote


def closing_check(repo, flow, timeout, want):
    """What is missing after a publication, read only: the pending lines, empty when all of it holds. want: branches
    and tags, a list of (name, commit) each; local, clean and down, booleans; gone and pr, lists of branch names. The
    remote is read once; a remote that cannot be read is its own line, and the checks of the remote are left out."""
    remote, found = flow['remote'], []
    remote_needed = want['branches'] or want['tags'] or want['down'] or want['gone'] or want['pr']
    heads, tags = None, None
    if remote_needed:
        try:
            heads, tags = read_remote(repo, flow, timeout)
        except (Refused, Usage) as err:
            found.append(f'the remote {remote} cannot be read: {err}')
    if heads is not None:
        for name, sha in want['branches']:
            if name not in heads:
                found.append(f'{short(sha)} is not on {remote}/{name}: {remote} holds no branch {name}')
            elif not has_commit(repo, heads[name]):
                found.append(
                    f'{short(sha)} is not known on {remote}/{name}: its tip {short(heads[name])} is not in '
                    f'the repository (fetch it)'
                )
            elif not holds(repo, heads[name], sha):
                found.append(f'{short(sha)} is not on {remote}/{name} ({short(heads[name])})')
        for name, sha in want['tags']:
            if name not in tags:
                found.append(f'tag {name} is not on {remote}')
            elif tags[name] != sha:
                found.append(f'tag {name} is on {short(tags[name])} on {remote}, not on {short(sha)}')
        if want['down']:
            chain = flow['branches']
            absent = [b for b in chain if b not in heads or not has_commit(repo, heads[b])]
            if absent:
                found += [f'a way down cannot be judged: {remote}/{b} is not in the repository' for b in absent]
            else:
                found += [f'a way down: {line}' for line in pending(repo, flow, {b: heads[b] for b in chain})]
        found += [f'branch {name} is still on {remote}' for name in want['gone'] if name in heads]
        found += [f'pull-request branch {name} is still on {remote}' for name in want['pr'] if name in heads]
    if want['local']:
        for name, sha in want['branches']:
            local = git(repo, 'rev-parse', '--verify', '--quiet', f'refs/heads/{name}', ok=(0, 1)).stdout.strip()
            if not local:
                found.append(f'{short(sha)} is not on the local branch {name}: there is no local branch {name}')
            elif not holds(repo, local, sha):
                found.append(f'{short(sha)} is not on the local branch {name} ({short(local)})')
    if want['clean']:
        found += [f'a change not committed: {line}' for line in uncommitted(repo)]
    return found


def uncommitted(repo):
    """The lines of git status (porcelain v1, every untracked file listed), sorted, that count against a clean working
    tree: a repository inside it that it does not track (an untracked "<path>/" holding a .git) is no change of it, nor
    is a commit moved in a submodule (submodules ignored)."""
    done = git(repo, 'status', '--porcelain=v1', '--untracked-files=all', '--ignore-submodules=all')
    found = []
    for line in sorted(done.stdout.splitlines()):
        path = line[3:]
        if not line.strip() or (line.startswith('?? ') and path.endswith('/') and os.path.lexists(
                os.path.join(repo, path, '.git'))):  # fmt: skip
            continue
        found.append(line)
    return found


def closing_report(found):
    """Prints the pending lines and the verdict; 0 when nothing is pending, 1 otherwise."""
    for line in found:
        print(f'pending: {line}')
    if found:
        print(f'closing check: failed ({len(found)} pending)')
        return 1
    print('closing check: passed')
    return 0


def closing(args, flow, updates, tags, down, pr=(), gone=()):
    """The closing check at the end of a publication: the branches and the tags it published, with down no way down
    pending, the side branches of pr and the branches of gone (the work branch fix --branch deleted) gone; nothing in a
    dry run or when nothing was published. With --follow-local, the local branches and tags follow what it published
    first (a dry run says what they would do)."""
    if not (updates or tags):
        return 0
    follow_local(args, flow, updates, tags)
    if args.dry_run:
        return 0
    want = {
        'branches': [(name, new) for name, _old, new, _how in updates],
        'tags': list(tags),
        'local': False,
        'clean': False,
        'down': down,
        'gone': list(gone),
        'pr': list(pr),
    }
    return closing_report(closing_check(args.repo, flow, args.timeout, want))


def run_check(args, flow):
    """The closing check, read only: what is missing on the remote, the local branches and the working tree."""
    repo = args.repo
    for name in (args.gone or []) + (args.pr_branch or []):
        if not ref_ok(repo, f'refs/heads/{name}'):
            raise Usage(f'not a branch name: {name!r}')
    want = {
        'branches': pairs(repo, '--branch', args.branch, 'heads'),
        'tags': pairs(repo, '--tag', args.tag, 'tags'),
        'local': args.local,
        'clean': args.clean,
        'down': args.down,
        'gone': args.gone or [],
        'pr': args.pr_branch or [],
    }
    return closing_report(closing_check(repo, flow, args.timeout, want))
