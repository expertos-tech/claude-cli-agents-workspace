"""status and down: the way down the chain, read and done.

run_status() is publication.py status: the remote, each branch of the chain and the ways down pending. run_down() is
publication.py down: what a branch holds and the one below it lacks brought down the chain in one atomic push, or a ref
brought into one branch (--into); down_resume() ends one whose pull requests were merged; top_pending() is the highest
branch where a way down starts.

Alone (args as the command line gives them, flow from flow.load_flow()):

    from publication.down import run_status
    raise SystemExit(run_status(args, flow))
"""

from .closing_check import closing
from .common import Refused, Usage, resolve, short
from .descent import held_down, pending, squash_descents_of, with_descents
from .ending import complete, conflict_lines, logged_fix, steps, summary
from .log import log_read, logged
from .merges import Quarantine, took
from .order import order_by, order_spend, order_take
from .proofs import require_proof
from .publishing import PENDING, publish
from .pull import pull_requests, route_of
from .remote import remote_state
from .sides import kept_answers
from .tags import caller_tags
from .versions import carried
from .waydown import way_down


def pr_run(args, merged):
    """The run and the target of the last pr step the log holds for the side branches of merged: (run, target), or
    None without a log or such a step."""
    if not args.log:
        return None
    names = {side for side, _branch, _sha in merged}
    found = [
        e
        for e in log_read(args.log)
        if e.get('repo') == args.repo
        and e.get('step') == 'pr'
        and e.get('branch') in names
        and isinstance(e.get('run'), str)
    ]
    return (found[-1]['run'], found[-1]['run'].partition(' ')[2] or None) if found else None


def down_resume(args, flow, state, resolved, merged):
    """down, its pull requests merged: each branch a pull request took keeps the commit it merged, the way down goes on
    from the top (a branch that took it by a squash merge holds it), --tag on the commit of the highest branch moved or
    taken; then complete(). The run and the order's target: the pr step of the log (the fix whose way down it is),
    else down and the branch above the highest branch a pull request took."""
    repo, chain, heads = args.repo, flow['branches'], state['heads']
    held = {branch for _side, branch, _sha in merged}
    found = pr_run(args, merged)
    top = chain[max(chain.index(b) for b in held) + 1]
    run, target = found if found and found[1] in chain else ('down', top)
    order = order_take(args, 'bugfix', target)
    if resolved and resolved[0] in held:
        resolved = None
    if resolved:
        require_proof(repo, flow, args, resolved[1], heads[resolved[0]])
    print(f'{run}: its pull request merged, the way down goes on')
    with Quarantine(repo, args.dry_run) as env:
        squashed = squash_descents_of(args, flow, state, merged, heads, len(chain), [], env)
        decided = kept_answers(args, flow, state, merged)
        updates, conflict = way_down(args, flow, heads, len(chain) - 1, resolved, env, None, decided)
        tags, present, reuse = [], [], {}
        if args.tag:
            moved = [(chain.index(n), new) for n, _old, new, _how in updates]
            moved += [(chain.index(b), heads[b]) for b in held]
            tags, present, reuse = caller_tags(repo, flow, state, args.tag, max(moved)[1])
        tags, present, reuse = with_descents(
            args, flow, state, heads, updates, (tags, present, reuse), env, squashed, decided
        )
        code = complete(
            args,
            flow,
            state,
            run,
            merged,
            updates,
            tags,
            (present, reuse),
            lambda done, tagged: steps(args, run, None, done, tagged, chain),
            conflict,
            order,
        )
    return 1 if conflict else code


def run_down(args, flow):
    """Brings down the chain what a branch holds and the one below it lacks."""
    repo, chain = args.repo, flow['branches']
    resolved = None
    if args.into is not None:
        if args.into not in chain[:-1]:
            raise Usage(f'--into {args.into}: not a branch of the chain below the last ({", ".join(chain[:-1])})')
        resolved = (args.into, resolve(repo, args.ref, '--ref'))
    state = remote_state(repo, flow, not args.dry_run, args.timeout)
    heads = state['heads']
    if resolved and not took(repo, resolved[1], heads[resolved[0]]):
        carried(repo, flow, heads, resolved[1], resolved[0], chain[chain.index(resolved[0]) + 1 :])
    merged = pull_requests(args, flow, state, chain[:-1])
    if merged == PENDING:
        return 0
    if merged:
        return down_resume(args, flow, state, resolved, merged)
    if not pending(repo, flow, heads):
        raise Refused('nothing to bring down: every branch holds the branches above it')
    fix = logged_fix(args, flow, heads)
    run = fix['run'] if fix else 'down'
    order = order_take(args, 'bugfix', fix['target'] if fix else top_pending(repo, flow, heads))
    if fix:
        print(f'{run}: {fix.get("branch", "")} {short(fix["sha"])}, from the log, its way down pending')
    if resolved:
        require_proof(repo, flow, args, resolved[1], heads[resolved[0]])
        logged(args, 'tested', run, chain[chain.index(resolved[0]) + 1], resolved[0], resolved[1])
    with Quarantine(repo, args.dry_run) as env:
        decided = []
        updates, conflict = way_down(args, flow, heads, len(chain) - 1, resolved, env, None, decided)
        tags, present, reuse = [], [], {}
        if args.tag and updates:
            tags, present, reuse = caller_tags(repo, flow, state, args.tag, updates[0][2])
        tags, present, reuse = with_descents(
            args, flow, state, heads, updates, (tags, present, reuse), env, decided=decided
        )
        status = publish(
            repo,
            flow,
            updates,
            tags,
            args.dry_run,
            args.timeout,
            pushed=lambda: steps(args, run, None, updates, tags + present, chain),
            present=present,
            reuse=reuse,
            route=route_of(args, flow, run, updates, tags + present),
        )
    if status == PENDING:
        return 0
    if conflict:
        for line in conflict_lines(args, flow, conflict):
            print(line)
    if updates or not conflict:
        print(summary(flow, updates, tags, args.dry_run))
    code = closing(args, flow, updates, tags + present, conflict is None)
    return 1 if conflict else order_spend(args, order, code, order_by(args, updates, tags))


def top_pending(repo, flow, heads):
    """The highest branch of the chain that holds commits the branch below it lacks, or None: where a way down
    starts."""
    chain = flow['branches']
    for i in range(len(chain) - 1, 0, -1):
        if not held_down(repo, flow, heads[chain[i]], heads[chain[i - 1]]):
            return chain[i]
    return None


def run_status(args, flow):
    """The remote tip of each branch with its tags, and the ways down pending."""
    repo = args.repo
    state = remote_state(repo, flow, False, args.timeout)
    heads, tags = state['heads'], state['tags']
    print(f'remote: {flow["remote"]}')
    for branch in flow['branches']:
        here = sorted(name for name, sha in tags.items() if sha == heads[branch])
        print(f'branch {branch} {short(heads[branch])}' + (f' {" ".join(here)}' if here else ''))
    left = pending(repo, flow, heads)
    for line in left:
        print(f'pending: {line}')
    print('way down: ' + ('pending' if left else 'none'))
    return 0
