"""fix: a branch above the first moved to a fix with its tag, and the fix brought down the chain in one push.

run_fix() is publication.py fix: the fix checked (built on the branch, carrying no other branch's work, proved), its
tags, its way down (none with --hold-down), the pull requests of a protected branch, and a fix whose pull requests were
merged ended (fix_resume); fix_held() builds the way down a protected branch held; fix_level(), fix_sha(), fix_tip() and
fix_publish() are the steps of run_fix().

Alone (args as the command line gives them, flow from flow.load_flow()):

    from publication.fix import run_fix
    raise SystemExit(run_fix(args, flow))
"""

from .closing_check import closing
from .common import Refused, Usage, ancestor, commits, count, git, resolve, short
from .descent import is_version, squash_descents_of, with_descents
from .ending import (
    again_words,
    check_work_branch,
    complete,
    conflict_lines,
    delete_work,
    finish,
    fix_route,
    held_lines,
    held_publish,
    no_pending,
    resume_tags,
    steps,
    summary,
)
from .log import logged, pushed_unlogged, unfinished
from .merges import Quarantine, took
from .order import order_by, order_spend, order_take
from .proofs import command, require_proof
from .publishing import HELD, PENDING, publish
from .pull import pull_requests
from .remote import fetch_from, remote_state
from .sides import foreign_sides, kept_answers
from .state import KNOWN
from .versions import carried, tags_of
from .waydown import forced, way_down


def run_fix(args, flow):
    """Moves --on to --ref with its tag and brings it down the chain, in one atomic push."""
    repo, chain = args.repo, flow['branches']
    level = fix_level(flow, args.on)
    run = f'fix {level}'
    sha = fix_sha(args)
    state = remote_state(repo, flow, not args.dry_run, args.timeout)
    heads = state['heads']
    if args.branch:
        check_work_branch(repo, flow, args.branch[0], state['tags'])
    # side branches of an earlier run: a branch below that merged one by a merge commit holds --ref, which is not
    # another branch's work; that run checked it, and pull_requests() judges them
    sides = args.pull_request and any(
        name.startswith(f'fix-{b}/') for name in state['all'] for b in chain[: chain.index(level) + 1]
    )
    if sha is not None and not sides and not took(repo, sha, heads[level]):
        carried(repo, flow, heads, sha, level)
    order = order_take(args, 'bugfix', level)
    merged = pull_requests(args, flow, state, chain[: chain.index(level) + 1])
    if merged == PENDING:
        return 0
    if merged:
        sha = sha or resolve(repo, args.ref, '--ref')
        foreign_sides(
            args,
            flow,
            merged,
            sha,
            lambda ref, on: command(args, 'fix', '--on', on or level, '--ref', ref, *again_words(args), plan=True),
        )
        return fix_resume(args, flow, state, run, level, sha, merged, order)
    left = unfinished(args, flow, run, level) or pushed_unlogged(args, flow, state, run, level, sha)
    if left and (args.ref == left[0].get('branch') or sha == left[0].get('sha')):
        return finish(args, flow, state, run, left, False, None if args.hold_down else order)
    if sha is None:
        sha = resolve(repo, args.ref, '--ref')
    tip = fix_tip(args, flow, heads, level, sha)
    tags, present, reuse, what = tags_of(args, flow, state, level, sha)
    require_proof(repo, flow, args, sha, tip)
    logged(args, 'tested', run, args.ref, level, sha)
    print(f'fix {level}: {short(sha)}, {what}')
    status, updates, tags, present, conflict, held = fix_publish(
        args, flow, state, run, level, tip, sha, (tags, present, reuse)
    )
    if status == PENDING:
        return 0
    for line in conflict_lines(args, flow, conflict) if conflict else []:
        print(line)
    if args.hold_down or held:
        for line in held_lines(args, flow, heads, updates, held):
            print(line)
    gone = delete_work(args, flow, run, level, sha)
    print(summary(flow, updates, tags, args.dry_run))
    done = conflict is None and not args.hold_down and not held
    code = closing(args, flow, updates, tags + present, done, gone=gone)
    return order_spend(args, order, code, order_by(args, updates, tags) if done else [])


def fix_level(flow, level):
    """--on of a fix: a branch of the chain above the first, else a usage error. Returns it."""
    chain = flow['branches']
    if level not in chain[1:]:
        raise Usage(
            f'--on {level}: not a branch of the chain above the first ({", ".join(chain[1:])}); '
            f'work on {chain[0]} is not a fix'
        )
    return level


def fix_sha(args):
    """The commit --ref of a fix names: fetched from --from (fetch_from), else read in <repo>. None when <repo> lacks
    it and a --log may name the run that published it; without --log, that is a usage error."""
    repo = args.repo
    if args.from_path:
        sha = fetch_from(args)
    else:
        found = git(repo, 'rev-parse', '--verify', '--quiet', f'{args.ref}^{{commit}}', ok=(0, 1, 128))
        sha = found.stdout.strip() if found.returncode == 0 else None
    if sha is None and not args.log:
        resolve(repo, args.ref, '--ref')
    return sha


def fix_tip(args, flow, heads, level, sha):
    """The tip of --on on the remote the fix sha is published over: refused while a way down is pending, when sha is
    that tip, and when sha is not built on it (forced). Returns the tip."""
    repo = args.repo
    no_pending(repo, flow, heads, args, f'no fix on {level}')
    tip = heads[level]
    if sha == tip:
        raise Refused(f'nothing to fix: --ref is the tip of {flow["remote"]}/{level} ({short(tip)})')
    if not ancestor(repo, tip, sha):
        raise forced(
            args,
            flow,
            level,
            tip,
            sha,
            f'--ref {short(sha)} is not built on {flow["remote"]}/{level} ({short(tip)}): publishing it '
            f'would drop the {commits(count(repo, sha, tip))} of {level} it lacks',
            f'build the fix on {flow["remote"]}/{level} ({short(tip)}), prove it and run fix again',
        )
    return tip


def fix_publish(args, flow, state, run, level, tip, sha, tagging):
    """The publication of a fix: --on moved from tip to sha with its tags (tagging: the tags to push, those the remote
    holds, the local objects reused) and, but with --hold-down, its way down (way_down), with the descent tags of the
    publication (with_descents), in one atomic push; while a protected branch below --on holds it, the way down built
    again and published (fix_held, held_publish). Returns (status, updates, tags, present, conflict, held)."""
    repo, chain, heads = args.repo, flow['branches'], state['heads']
    tags, present, reuse = tagging
    after = dict(heads, **{level: sha})
    KNOWN.update(dict(tags + present) if flow['descent'] else {})  # the way down judged with the fix's own tags
    own = sorted(name for name, _sha in tags + present if is_version(flow, name))
    decided, held = [], {}
    with Quarantine(repo, args.dry_run) as env:
        down, conflict = (
            ([], None) if args.hold_down else way_down(args, flow, after, chain.index(level), None, env, own, decided)
        )
        updates = [(level, tip, sha, 'fix')] + down
        first = (tags, present, reuse)
        tags, present, reuse = with_descents(args, flow, state, heads, updates, first, env, decided=decided)
        status = publish(
            repo,
            flow,
            updates,
            tags,
            args.dry_run,
            args.timeout,
            pushed=lambda: steps(args, run, args.ref, updates, tags + present, flow['branches']),
            present=present,
            reuse=reuse,
            route=fix_route(args, flow, run, level, updates, tags + present, held),
        )

        def logs(done, tagged):
            steps(args, run, args.ref, done, tagged, chain)

        while status == HELD:
            built = fix_held(args, flow, state, level, held, updates, decided, first, env)
            status, updates, tags, present = held_publish(args, flow, run, level, held, built, logs)
            conflict = None
    return status, updates, tags, present, conflict, held


def fix_held(args, flow, state, level, held, updates, decided, first, env, squashed=()):
    """A fix whose atomic push was refused for a protected branch of its way down below --on (held): that branch and
    every branch below it are held, as with --hold-down, and the rest, --on at --ref with its tags and each step above
    the protected branch with the tags it took, goes in one new atomic push. Returns its updates and its tags (to
    push, those the remote holds, the local objects reused); first: the fix's own tags; squashed: the descent tags of
    the branches a pull request merged by a squash (fix_resume), kept, those branches holding their commit already."""
    chain, remote = flow['branches'], flow['remote']
    cut = max(chain.index(b) for b in held)
    for name in sorted(held, key=chain.index, reverse=True):
        print(f'protected: {remote}/{name} ({held[name]})')
    print(
        f'nothing published: the push is atomic; {chain[cut]} and the branches below it are held, '
        f'the rest goes in one new atomic push'
    )
    keep = [u for u in updates if chain.index(u[0]) > cut]
    steps_kept = [d for d in decided if chain.index(d[0]) > cut]
    return keep, with_descents(args, flow, state, state['heads'], keep, first, env, squashed, steps_kept)


def fix_resume(args, flow, state, run, level, sha, merged, order):
    """fix, its pull requests merged: each branch a pull request took keeps the commit it merged; --on takes --ref
    when no pull request took it; the way down goes on from there (a branch that took it by a squash merge holds it),
    and the tags go on the commit --on holds; then complete()."""
    repo, chain, heads = args.repo, flow['branches'], state['heads']
    held = {branch for _side, branch, _sha in merged}
    after, updates = dict(heads), []
    if level not in held and heads[level] != sha:
        tip = heads[level]
        if not ancestor(repo, tip, sha):
            raise forced(
                args,
                flow,
                level,
                tip,
                sha,
                f'--ref {short(sha)} is not built on {flow["remote"]}/{level} ({short(tip)})',
                f'see what moved {level}, then publish again',
            )
        require_proof(repo, flow, args, sha, tip)
        updates.append((level, tip, sha, 'fix'))
        after[level] = sha
    tags, present, reuse, what = resume_tags(args, flow, state, level, after[level])
    print(f'fix {level}: {short(after[level])}, {what}, its pull request merged')
    with Quarantine(repo, args.dry_run) as env:
        squashed = squash_descents_of(args, flow, state, merged, after, chain.index(level), tags + present, env)
        own = sorted(name for name, _sha in tags + present if is_version(flow, name))
        decided = kept_answers(args, flow, state, merged)
        down, conflict = (
            ([], None) if args.hold_down else way_down(args, flow, after, chain.index(level), None, env, own, decided)
        )
        first = (tags, present, reuse)
        tags, present, reuse = with_descents(args, flow, state, heads, updates + down, first, env, squashed, decided)
        return complete(
            args,
            flow,
            state,
            run,
            merged,
            updates + down,
            tags,
            (present, reuse),
            lambda done, tagged: steps(args, run, args.ref, done, tagged, chain),
            conflict,
            order,
            work=(level, after[level]),
            rebuild=lambda held, ups: fix_held(args, flow, state, level, held, ups, decided, first, env, squashed),
        )
