"""promote --close: after a production, the branches below the last brought to the commit it holds.

close_moves() computes the close of each branch below the last (a fast-forward, or a merge commit, or the tree a
caller's program gives, --close-program, through close_tree()); closed_publish() publishes a promotion with its close
and its closing check; close_only() and close_pending() judge a close left or stopped; close_steps() logs it;
squash_only() and proof_base() judge a target that took its last commits by a squash merge.

Alone:

    from publication.close import close_pending
    left = close_pending('/srv/acme', flow, after, final)   # the ways down a close leaves
"""

import os
import re
import sys
import tempfile

from .closing_check import closing
from .common import Refused, ancestor, commits, count, git, network, resolve, short, tree_of
from .descent import held_down
from .ending import close_conflict_lines, steps, summary
from .log import logged
from .merges import Quarantine, merge, merge_tree, took
from .order import order_by, order_spend
from .proofs import command
from .publishing import PENDING, publish
from .pull import route_of
from .state import KNOWN
from .version_commit import release_chain
from .waydown import ANY_EXIT, forced


def closed_publish(args, flow, run, source, heads, updates, tagging, squashed, final, order, checked, down=True):
    """The end of a promotion (down False: the closing check leaves the ways down out, promote_ref of a version commit
    on a candidate the branch below went past, without --close): its updates and its tags (tagging: the tags to push,
    those the remote holds, the local
    objects reused) published in one atomic push, with --close the close of every branch below the last (close_moves)
    in the same push; then the summary, the closing check (of checked, the branches to check, or of the updates) and
    the order spent. A branch whose close conflicts is left as it is, the rest published all the same: its pending
    lines and the commands for a person printed, exit 1, the order unspent; a close with nothing to do after a
    publication with nothing to do is already closed, exit 0. Without --close, the publication as before."""
    repo = args.repo
    tags, present, reuse = tagging
    after = dict(heads, **{name: new for name, _old, new, _how in updates})
    if args.close:
        # The tags of this publication count before the close is judged: the commit they mark, not tagged on the
        # remote yet, is the newest version the last branch holds, so a branch below that holds only the descent tag
        # of an older version (a fix that went down) still lacks it.
        KNOWN.update(dict(tags + present))
    with Quarantine(repo, args.dry_run) as env:
        closes, conflicts = close_moves(args, flow, heads, after, final, env) if args.close else ([], [])
        every = updates + closes
        if args.close and not every and not tags:
            if conflicts:
                for line in close_conflict_lines(args, flow, conflicts):
                    print(line)
                print(
                    f'nothing published: nothing left to publish but the close of {flow["remote"]}/'
                    + f', {flow["remote"]}/'.join(c['branch'] for c in conflicts)
                    + ', which waits for a person'
                )
                return 1
            print(f'already closed: every branch below {flow["branches"][-1]} holds {short(final)}')
            return 0
        status = publish(
            repo,
            flow,
            every,
            tags,
            args.dry_run,
            args.timeout,
            pushed=lambda: close_steps(
                args, flow, run, source, every[: len(updates)], tags + present, every[len(updates) :]
            ),
            present=present,
            reuse=reuse,
            route=route_of(args, flow, run, every, tags + present),
            squashed=squashed,
        )
    updates, closes = every[: len(updates)], every[len(updates) :]  # a resume's recorded commits (matched)
    if status == PENDING:
        return 0
    for line in close_conflict_lines(args, flow, conflicts) if conflicts else []:
        print(line)
    print(summary(flow, every, tags, args.dry_run))
    code = closing(args, flow, (updates if checked is None else checked) + closes, tags + present, down)
    if conflicts:
        return max(code, 1)
    return order_spend(args, order, code, order_by(args, every, tags))


def close_moves(args, flow, before, after, final, env):
    """--close, after a publication on the last branch of the chain: final, the commit the last branch holds; before,
    the tips before the publication; after, the tips once its updates are made. Every branch below closes, from the
    top, onto the new tip of the branch right above it (onto): the branch right under the last onto final, the next
    one onto that branch's new tip (its close commit, or final when it fast-forwarded), and so on; a branch whose
    branch above was left to a person by a conflict closes onto final. Nothing when it holds onto already (close: <b>
    holds <last> already); a fast-forward to onto when its tip is an ancestor of onto and, below the branch right
    under the last, of the branch above as it was before the publication; otherwise a close commit whose parents are
    its tip and onto: its tree printed by --close-program, run as <program> <repo> <tip> <final> before anything
    moves, or with no program the merge of onto a way down makes (merge(), the drivers of --merge-config applied); a
    merge that conflicts leaves that branch as it is and the close goes on below it. A branch below the one right
    under the last whose tip is an ancestor of final but not of the branch above as it was before: a join holds its
    commits without their code (a merge that took the tip as a parent and kept another tree), so it gets the close
    commit, its tree the program's, or with no program the tip's. The fixes a promotion made on the version commit of
    final (of --ref) come into that tree first (with_fixes), so the program runs on them; a conflict there is one of
    the close. Returns the updates (branch, old, new, how) and the
    conflicts, from the top, each {branch, tip, from, sha, paths}."""
    repo, chain = args.repo, flow['branches']
    last, updates, conflicts = chain[-1], [], []
    onto = final
    # A pull request into the last branch leaves a commit of its own there (final): the fixes are read from --ref.
    published = final if args.ref is None else resolve(repo, args.ref, '--ref')
    for i in range(len(chain) - 2, -1, -1):
        name = chain[i]
        tip = after[name]
        right_under = i == len(chain) - 2
        if held_down(repo, flow, onto, tip, env):
            print(f'close: {name} holds {last} already ({short(tip)})')
            onto = tip
            continue
        under_before = right_under or ancestor(repo, tip, before[chain[i + 1]], env)
        if ancestor(repo, tip, onto, env) and under_before:
            updates.append((name, tip, onto, f'fast-forward to {last}'))
            continue
        joined = not under_before and ancestor(repo, tip, final, env)
        message = f"Merge branch '{last}' into {name}"
        if args.close_program or joined:
            fixed, paths = with_fixes(repo, flow, tip, published, env)
            if fixed is None:
                conflicts.append({'branch': name, 'tip': tip, 'from': last, 'sha': onto, 'paths': paths})
                onto = final
                continue
            tree = close_tree(args, name, fixed, final, env) if args.close_program else tree_of(repo, fixed, env)
            new = git(repo, 'commit-tree', tree, '-p', tip, '-p', onto, '-m', message, env=env).stdout.strip()
            how = f'close of {last}: a join holds its commits without their code' if joined else f'close of {last}'
            updates.append((name, tip, new, how))
            onto = new
            continue
        new, paths = merge(repo, tip, onto, message, env)
        if new is None:
            conflicts.append({'branch': name, 'tip': tip, 'from': last, 'sha': onto, 'paths': paths})
            onto = final
            continue
        updates.append((name, tip, new, f'merge of {last}'))
        onto = new
    return updates, conflicts


def with_fixes(repo, flow, tip, final, env):
    """The tip a close commit is made from, with the fixes final holds over its version commit (release_chain) and the
    tip does not: their changes merged into it, but those of the changelog, which the close program writes. Returns
    (a commit on the tip, the tip itself with no such fix; []), or (None, the conflicting paths)."""
    made, fixes = release_chain(repo, final)
    chain = [made, *fixes]
    base = next((sha for sha in reversed(chain) if ancestor(repo, sha, tip, env)), made)
    if base == chain[-1]:
        return tip, []
    ours = without_changelog(repo, base, final, flow['changelog'], env)
    done = merge_tree(repo, tip, final, f'--merge-base={ours}', '--name-only', '--no-messages', env=env)
    lines = done.stdout.splitlines()
    if done.returncode == 1:
        return None, sorted({line for line in lines[1:] if line})
    message = f'The fixes of {short(final)}'
    return git(repo, 'commit-tree', lines[0], '-p', tip, '-m', message, env=env).stdout.strip(), []


def without_changelog(repo, base, final, changelog, env):
    """A commit of the tree of base with the changelog of final, so a merge from it sees no change of the changelog."""
    entry = git(repo, 'ls-tree', final, '--', changelog, env=env).stdout.split()
    if not entry:
        return base
    with tempfile.TemporaryDirectory(prefix='publication-index-') as folder:
        own = dict(os.environ if env is None else env, GIT_INDEX_FILE=os.path.join(folder, 'index'))
        git(repo, 'read-tree', base, env=own)
        git(repo, 'update-index', '--add', '--cacheinfo', f'{entry[0]},{entry[2]},{changelog}', env=own)
        tree = git(repo, 'write-tree', env=own).stdout.strip()
    return git(repo, 'commit-tree', tree, '-p', base, '-m', 'the changelog of the close', env=env).stdout.strip()


def close_tree(args, name, tip, final, env):
    """The tree of the close commit of name, printed by --close-program, run as <program> <repo> <tip> <final> within
    --timeout (env: the objects of a dry run's Quarantine). A program that fails (what it needs is missing) or prints
    no tree of the repository is refused, its output shown: nothing has moved."""
    program = args.close_program
    done = network(
        [program, args.repo, tip, final], args.timeout, f'the close program for {name}', env=env, ok=ANY_EXIT
    )
    said = ['  ' + line for line in (done.stdout + done.stderr).splitlines() if line.strip()]
    if done.returncode:
        raise Refused(
            f'the close program {program} did not close {name} (exit {done.returncode}): nothing published',
            said + ['give it what it needs, then run the same command again'],
        )
    tree = done.stdout.strip()
    kind = (
        git(args.repo, 'cat-file', '-t', tree, env=env, ok=(0, 1, 128)).stdout.strip()
        if re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}', tree)
        else ''
    )
    if kind != 'tree':
        raise Refused(
            f'the close program {program} printed no tree of the repository for {name}: nothing published',
            said or ['  (it printed nothing)'],
        )
    if done.stderr.strip():
        print(done.stderr.rstrip(), file=sys.stderr)
    return tree


def close_steps(args, flow, run, source, updates, tags, closes):
    """Logs a promotion's push: its steps (steps()), then close for each branch the close moved, from the last
    branch."""
    steps(args, run, source, updates, tags)
    for name, _old, new, _how in closes:
        logged(args, 'close', run, flow['branches'][-1], name, new)


def close_pending(repo, flow, after, final):
    """The ways down a close leaves: a branch below the last that holds commits beyond final which the branch below it
    lacks (every branch takes final, not what the one above it holds of its own)."""
    chain, found = flow['branches'], []
    for i in range(len(chain) - 2, 0, -1):
        upper, lower = chain[i], chain[i - 1]
        if not held_down(repo, flow, after[upper], final) and not held_down(repo, flow, after[upper], after[lower]):
            found.append(f'{upper} holds {commits(count(repo, after[lower], after[upper]))} {lower} lacks')
    return found


def close_only(args, flow, heads, final, target):
    """--close, the last branch at final already (published, its close left or stopped): only the ways down the
    close leaves count as pending (close_pending), refused like any other; the rest the close takes."""
    left = close_pending(args.repo, flow, heads, final)
    if left:
        raise Refused(
            f'no promotion to {target} while a way down is pending: ' + '; '.join(left),
            ['bring it down first:', '  ' + command(args, 'down')],
        )


def squash_only(args, flow, branch, old, new, reason, instead):
    """old, the remote tip of branch, must be an ancestor of new, or the move would need a forced push: refused. With
    --pull-request, a tip that new took by a squash merge (took) is no refusal: the branch goes by pull request,
    [branch] returned; otherwise []."""
    if ancestor(args.repo, old, new):
        return []
    if args.pull_request and took(args.repo, old, new):
        return [branch]
    raise forced(args, flow, branch, old, new, reason, instead)


def proof_base(repo, old, new, squashed):
    """The base a proof of new is recorded against: old, the tip it is published over; for a target that took its
    last commits by a squash merge (squashed), not an ancestor of new, their merge base."""
    if not squashed:
        return old
    return git(repo, 'merge-base', old, new).stdout.strip()
