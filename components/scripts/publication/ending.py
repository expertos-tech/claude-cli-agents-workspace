"""The end of a publication: what it prints and logs last, and the completion of one that waited.

complete() ends a publication whose pull requests were all merged; finish() and finish_tags() resume a run stopped after
its push and before its tag; summary(), conflict_lines(), close_conflict_lines() and held_lines() are its last lines;
steps() logs the steps of a push the remote took; delete_work() deletes the work branch of a fix (fix --branch);
no_pending() refuses while a way down is pending; fix_route() and held_publish() publish a fix whose way down a
protected branch holds; again_words() and resume_tags() keep what a run again needs.

Alone:

    from publication.ending import summary
    print(summary(flow, updates, tags, False))   # published: 2 branches and 1 tag to origin in one atomic push
"""

import re
import shlex

from .closing_check import closing
from .common import Refused, Usage, attention, git, has_commit, holds, ref_ok, short
from .descent import is_descent, pending, templated
from .log import log_read, logged
from .merges import took
from .order import order_by, order_spend, order_words
from .proofs import command
from .publishing import HELD, PENDING, publish
from .pull import WHO, delete_sides, open_pull_requests, route_of
from .push import push_alone
from .remote import remote_objects
from .sides import forget_answers
from .state import HALFWAY
from .tags import caller_tags
from .versions import dotted, next_tag, tags_of, version_at


def again_words(args, close=True):
    """The options of this run that a command completing an earlier publication keeps: --pull-request and --who,
    --log and --order; for promote, --close and --close-program, so a production completed is closed too, unless
    close is False (that publication was not on the last branch, where --close is a usage error)."""
    words = ['--pull-request', args.pull_request] + (['--who', args.who] if args.who != WHO else [])
    words += (['--log', args.log] if args.log else []) + order_words(args)
    if close and getattr(args, 'close', False):
        words += ['--close'] + (['--close-program', args.close_program] if args.close_program else [])
    return words


def resume_tags(args, flow, state, branch, sha):
    """tags_of() for a publication whose pull requests were merged, on the commit the branch holds now: a tag of the
    flow's template for that version, on that commit on the remote already, is left out and not numbered again."""
    template = flow['tags'].get(branch)
    if not args.tag and template:
        version = version_at(args.repo, flow, sha)
        head = re.escape(template.replace('{version}', dotted(version))).replace(re.escape('{n}'), r'\d+')
        there = sorted(
            name
            for name, at in state['tags'].items()
            if at == sha and re.fullmatch(head, name) and not is_descent(flow, name)
        )
        if there:
            return [], [(there[-1], sha)], {}, f'version {dotted(version)}'
    return tags_of(args, flow, state, branch, sha)


def local_tags(repo):
    """The names of the tags of the repository."""
    return set(git(repo, 'for-each-ref', '--format=%(refname:strip=2)', 'refs/tags').stdout.split())


def check_work_branch(repo, flow, name, tags):
    """fix --branch: a valid branch name, never a branch of the chain or a tag (of tags, or a name the flow's tag or
    descent templates make); a usage error otherwise."""
    if name.startswith('-') or not ref_ok(repo, f'refs/heads/{name}'):
        raise Usage(f'--branch {name!r}: not a branch name')
    if name in flow['branches']:
        raise Usage(f'--branch {name}: a branch of the flow, never deleted')
    if name in tags or is_descent(flow, name) or templated(flow, name):
        raise Usage(f'--branch {name}: a tag, not a work branch')


def delete_work(args, flow, run, target, sha):
    """fix --branch: the work branch of the fix deleted on the remote, by a plain push of its deletion (never forced),
    once target on the remote holds sha, the commit published; logs deleted. Returns the branch for the closing check
    to see gone, or [] (no --branch, a dry run, a flow with no remote, already gone, target not holding sha)."""
    if args.command != 'fix' or not args.branch:
        return []
    branch, remote = args.branch[0], flow['remote']
    if flow['local']:
        print(f'no remote: nothing to delete for the work branch {branch}')
        return []
    if args.dry_run:
        print(f'would delete: work branch {branch}')
        return []
    try:
        there = remote_objects(args.repo, remote, args.timeout)
    except (Refused, Usage) as err:
        attention(f'{remote} cannot be read: {branch} stays on the remote: {err}')
        return []
    if f'refs/heads/{branch}' not in there:
        print(f'already gone from the remote: {branch}')
        return []
    tip = there.get(f'refs/heads/{target}')
    if tip is None or not holds(args.repo, tip, sha):
        attention(f'{target} of the remote does not show {sha[:12]}: {branch} stays on the remote')
        return []
    try:
        done = push_alone(args.repo, args.timeout, remote, f':refs/heads/{branch}')
    except (Refused, Usage) as err:
        attention(f'the work branch {branch} was not deleted: {err}')
        return [branch]
    if done.returncode:
        said = (done.stderr or done.stdout).strip().splitlines()
        attention(f'{remote} kept the work branch {branch}' + (f': {said[-1]}' if said else ''))
        return [branch]
    logged(args, 'deleted', run, branch, target, sha)
    print(f'deleted: work branch {branch}')
    return [branch]


def complete(
    args,
    flow,
    state,
    run,
    merged,
    updates,
    tags,
    extra,
    steps_of,
    conflict,
    order,
    closes_left=(),
    squashed=(),
    work=None,
    rebuild=None,
):
    """The end of a publication whose pull requests were all merged: the rest of it (the updates, the branches no pull
    request took, and the tags, on the commits the branches hold now) in one atomic push; then the side branches
    deleted, the closing check (the side branches gone among it) and the order spent. extra: (present, reuse) of the
    tags; steps_of(updates, tags) logs the push. A branch refused again as protected goes by pull request too.
    closes_left: the closes of --close stopped by a conflict, left to a person: their lines printed, exit 1, the order
    unspent. squashed: the branches no fast-forward can reach, sent to a pull request at once (publish). work: the
    target and the commit of a fix, whose work branch (fix --branch) is deleted then (delete_work). rebuild (a fix's
    resume): the rule of fix_route, a protected branch of the way down below the target that no pull request took held
    and the rest published in one new atomic push, rebuild(held, updates) giving its updates and tags (fix_held); the
    target its pull request took is logged pushed at its tip first, so down finds the fix whose way down is held."""
    heads, (present, reuse) = state['heads'], extra
    held_down_now, taken = {}, [branch for _side, branch, _sha in merged]
    route = route_of(args, flow, run, updates, tags + present)
    if rebuild and work:
        route = fix_route(args, flow, run, work[0], updates, tags + present, held_down_now, taken)
    status = publish(
        args.repo,
        flow,
        updates,
        tags,
        args.dry_run,
        args.timeout,
        pushed=lambda: steps_of(updates, tags + present),
        present=present,
        reuse=reuse,
        route=route,
        squashed=squashed,
    )
    if status == HELD:
        target = work[0]
        took_it = [(target, heads[target], heads[target], 'merged')] if target in taken else []

        def logs(done, tagged):
            steps_of(took_it + done, tagged)

        conflict = None
    while status == HELD:
        built = rebuild(held_down_now, updates)
        status, updates, tags, present = held_publish(args, flow, run, target, held_down_now, built, logs, taken)
    if status == PENDING:
        return 0
    for line in conflict_lines(args, flow, conflict) if conflict else []:
        print(line)
    for line in close_conflict_lines(args, flow, closes_left) if closes_left else []:
        print(line)
    hold = getattr(args, 'hold_down', False) or bool(held_down_now)
    for line in held_lines(args, flow, heads, updates, held_down_now) if hold else []:
        print(line)
    delete_sides(args, flow, run, merged)
    forget_answers(args, flow, merged)
    gone = delete_work(args, flow, run, *work) if work else []
    print(summary(flow, updates, tags, args.dry_run))
    held = [(branch, heads[branch], heads[branch], '') for _side, branch, _sha in merged]
    done = conflict is None and not hold
    pr = [side for side, _branch, _sha in merged]
    code = closing(args, flow, updates + held, tags + present, done, pr=pr, gone=gone)
    if closes_left:
        return max(code, 1)
    return order_spend(args, order, code, order_by(args, updates + held, tags) if done else [])


def summary(flow, updates, tags, dry):
    """The last line."""
    what = (
        f'{len(updates)} branch'
        + ('' if len(updates) == 1 else 'es')
        + f' and {len(tags)} tag'
        + ('' if len(tags) == 1 else 's')
    )
    remote, atomic = flow['remote'], HALFWAY.get('atomic', True)
    if dry and not atomic:
        return f'dry run: would finish publishing {what} to {remote}, one ref at a time; nothing published'
    if dry:
        return f'dry run: would publish {what} to {remote} in one atomic push; nothing published'
    if not atomic:
        return f'published: {what} to {remote}, one ref at a time ({remote} takes no atomic push)'
    return f'published: {what} to {remote} in one atomic push'


def steps(args, run, branch, updates, tags, chain=None):
    """Logs the steps of a push the remote took: pushed for each branch updated, its branch what it came from (branch,
    or with chain the branch above it in the chain for a way down), then tagged for each tag."""
    for name, _old, new, _how in updates:
        source = branch
        if chain and (branch is None or name != updates[0][0]):
            source = chain[chain.index(name) + 1]
        logged(args, 'pushed', run, source, name, new)
    for name, sha in tags:
        logged(args, 'tagged', run, branch or '', name, sha)


def no_pending(repo, flow, heads, args, what, joined=None):
    """Refused while a way down is pending (joined: pending())."""
    left = pending(repo, flow, heads, joined)
    if left:
        raise Refused(
            f'{what} while a way down is pending: ' + '; '.join(left),
            ['bring it down first:', '  ' + command(args, 'down')],
        )


def conflict_lines(args, flow, conflict):
    """What to do about a way down stopped by a conflict."""
    remote, name, tip = flow['remote'], conflict['branch'], conflict['tip']
    return [
        f'pending: {name} cannot take {conflict["from"]} ({short(conflict["sha"])}) without a person: conflict in '
        + ', '.join(conflict['paths']),
        'next: resolve the merge in a worktree of your choice, then prove it and bring it down:',
        f'  git -C {shlex.quote(args.repo)} worktree add --detach <path> {tip}',
        f'  git -C <path> merge {conflict["sha"]}  # resolve, then commit',
        '  ' + command(args, 'prove', '--commit', '<merge>', '--base', tip, plan=True).replace("'<merge>'", '<merge>'),
        '  ' + command(args, 'down', '--into', name, '--ref', '<merge>', plan=True).replace("'<merge>'", '<merge>'),
        f'  (the plan: any planned proof of {remote}/{name}; --plan is needed only with --ref)',
    ]


def close_conflict_lines(args, flow, conflicts):
    """What to do about the closes stopped by a conflict, the rest published: a pending line for each branch left as
    it is; then, for the highest of them, the merge to resolve, prove and bring down with down --into (the --log, the
    --order and the --merge-config of the run kept); the ones below it, by down again once it is down."""
    extra = (['--log', args.log] if args.log else []) + order_words(args)
    lines = [
        f'pending: {c["branch"]} cannot take {c["from"]} ({short(c["sha"])}) without a person: conflict in '
        + ', '.join(c['paths'])
        for c in conflicts
    ]
    name, tip, final = conflicts[0]['branch'], conflicts[0]['tip'], conflicts[0]['sha']
    lines += [
        f'next: the close of {name} waits for a person: resolve the merge in a worktree of your choice, prove it and '
        'bring it down:',
        f'  git -C {shlex.quote(args.repo)} worktree add --detach <path> {tip}',
        f'  git -C <path> merge {final}  # resolve, then commit',
        '  ' + command(args, 'prove', '--commit', '<merge>', '--base', tip, plan=True).replace("'<merge>'", '<merge>'),
        '  '
        + command(args, 'down', '--into', name, '--ref', '<merge>', *extra, plan=True).replace("'<merge>'", '<merge>'),
    ]
    if len(conflicts) > 1:
        lines.append(
            '  then ' + ', '.join(c['branch'] for c in conflicts[1:]) + ': run down again once '
            f'{name} is down; it brings each down or names its conflict'
        )
    return lines


def held_lines(args, flow, heads, updates, held=None):
    """fix --hold-down, or a protected branch below --on (held, {branch: reason}, fix_held): the way down it leaves,
    after heads take updates (pending: <upper> holds <n> commits <lower> lacks), and the down command that clears it,
    the --log, the --order and the --pull-request of this run kept."""
    after = dict(heads, **{name: new for name, _old, new, _how in updates})
    extra = (['--log', args.log] if args.log else []) + order_words(args)
    if held:
        extra = ['--pull-request', args.pull_request] + (['--who', args.who] if args.who != WHO else []) + extra
        why = f'{", ".join(sorted(held, key=flow["branches"].index))} protected, by pull request'
    else:
        why = '--hold-down'
    return [f'pending: {line}' for line in pending(args.repo, flow, after)] + [
        f'next: the way down is held ({why}); bring it down with:',
        '  ' + command(args, 'down', *extra),
    ]


def fix_route(args, flow, run, level, updates, tags, held, taken=()):
    """The route of a fix's publish() to a protected branch, with --pull-request (else None, the refusal of today):
    --on among the protected branches, a branch a pull request already took (taken, at the resume) or one above --on,
    open_pull_requests() as for any publication; only branches of its way down below --on, they are kept in held
    ({branch: reason}) and HELD is returned, so the fix publishes the rest (fix_held), at its first call or at its
    resume after the pull request of --on merged."""
    if not args.pull_request:
        return None
    chain = flow['branches']

    def route(found):
        if level in found or set(found) & set(taken) or any(chain.index(b) > chain.index(level) for b in found):
            return open_pull_requests(args, flow, run, updates, tags, found)
        held.update(found)
        return HELD

    return route


def held_publish(args, flow, run, level, held, built, logs, taken=()):
    """One new atomic push of a fix whose way down a protected branch holds: built, the updates and the tags of
    fix_held; logs(updates, tags) logs it; the route fix_route's, so a branch refused in it is held too (HELD again) or
    goes by pull request. Returns (status, updates, tags to push, tags the remote holds)."""
    updates, (tags, present, reuse) = built
    status = publish(
        args.repo,
        flow,
        updates,
        tags,
        args.dry_run,
        args.timeout,
        pushed=lambda: logs(updates, tags + present),
        present=present,
        reuse=reuse,
        route=fix_route(args, flow, run, level, updates, tags + present, held, taken),
    )
    return status, updates, tags, present


def finish(args, flow, state, run, left, down, order=None):
    """Resumes a run of the log stopped after its push and before its tag: the target must still be at the logged
    commit, a tested step of it logged; then only its tag is published (or logged, when the remote has it already).
    order: the line of the order of the run, spent when the tag is pushed and the closing check passes."""
    entry, mine = left
    repo, remote, target, sha = args.repo, flow['remote'], entry['target'], entry.get('sha', '')
    tip = state['heads'][target]
    if tip != sha:
        raise Refused(
            f'{remote}/{target} is at {short(tip)}, no longer at {short(sha)} that {run} pushed in the log '
            f'{args.log}: the run cannot resume',
            ['if that run is over, log its missing step with the log command, or give a new --log'],
        )
    if not any(e.get('step') == 'tested' and e.get('sha') == sha for e in mine):
        raise Refused(f'the log {args.log} has no tested step of {short(sha)} for {run}: the run cannot resume')
    if args.tag:
        return finish_tags(args, flow, state, run, entry, down, order)
    version = version_at(repo, flow, sha)
    print(f'resume {run}: {target} {short(sha)} pushed, its tag missing, version {dotted(version)}')
    head = re.escape(flow['tags'][target].replace('{version}', dotted(version))).replace(re.escape('{n}'), r'\d+')
    there = sorted(
        name
        for name, at in state['tags'].items()
        if at == sha and re.fullmatch(head, name) and not is_descent(flow, name)
    )
    if there:
        print(f'tag {there[-1]} {short(sha)} (already on {remote})')
        logged(args, 'tagged', run, entry.get('branch', ''), there[-1], sha)
        gone = delete_work(args, flow, run, target, sha)
        print(summary(flow, [], [], args.dry_run))
        return closing(args, flow, [(target, sha, sha, '')], [], down, gone=gone) if gone else 0
    tag = next_tag(flow, state['tags'], target, version)
    tags = [(tag, sha)]
    publish(
        repo,
        flow,
        [],
        tags,
        args.dry_run,
        args.timeout,
        pushed=lambda: logged(args, 'tagged', run, entry.get('branch', ''), tag, sha),
    )
    gone = delete_work(args, flow, run, target, sha)
    print(summary(flow, [], tags, args.dry_run))
    code = closing(args, flow, [(target, sha, sha, '')], tags, down, gone=gone)
    return order_spend(args, order, code, order_by(args, [], tags))


def finish_tags(args, flow, state, run, entry, down, order):
    """finish with the caller's --tag: each tag checked as a publication checks it; those the remote holds on the
    logged commit already are logged, not pushed again; the others pushed, in one atomic push."""
    target, sha, branch = entry['target'], entry.get('sha', ''), entry.get('branch', '')
    tags, present, reuse = caller_tags(args.repo, flow, state, args.tag, sha)
    print(f'resume {run}: {target} {short(sha)} pushed, its tag missing, tags {" ".join(args.tag)}')
    if not tags:
        for name, at in present:
            print(f'tag {name} {short(at)} (already on {flow["remote"]})')
            logged(args, 'tagged', run, branch, name, at)
        gone = delete_work(args, flow, run, target, sha)
        print(summary(flow, [], [], args.dry_run))
        return closing(args, flow, [(target, sha, sha, '')], [], down, gone=gone) if gone else 0
    publish(
        args.repo,
        flow,
        [],
        tags,
        args.dry_run,
        args.timeout,
        present=present,
        reuse=reuse,
        pushed=lambda: [logged(args, 'tagged', run, branch, name, at) for name, at in tags + present],
    )
    gone = delete_work(args, flow, run, target, sha)
    print(summary(flow, [], tags, args.dry_run))
    code = closing(args, flow, [(target, sha, sha, '')], tags + present, down, gone=gone)
    return order_spend(args, order, code, order_by(args, [], tags))


def logged_fix(args, flow, heads):
    """The last fix of the log whose way down is pending: a branch below its target lacks its commit. Its target
    must still hold the logged commit, or the run is refused. Found by the log alone, its fix branch may be gone."""
    if not args.log:
        return None
    chain = flow['branches']
    for entry in reversed([e for e in log_read(args.log) if e.get('repo') == args.repo]):
        target = entry.get('target')
        if entry.get('step') != 'pushed' or entry.get('run') != f'fix {target}' or target not in chain[1:]:
            continue
        sha, below = entry.get('sha', ''), chain[: chain.index(target)]
        if not has_commit(args.repo, sha) or not took(args.repo, sha, heads[target]):
            raise Refused(
                f'{flow["remote"]}/{target} ({short(heads[target])}) no longer holds {short(sha)}, the fix '
                f'of the log {args.log}: its way down cannot be found'
            )
        return entry if any(not took(args.repo, sha, heads[b]) for b in below) else None
    return None
