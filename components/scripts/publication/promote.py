"""promote: a branch of the chain moved to the tip of the branch below it, a fast-forward, with its tag.

run_promote() is publication.py promote: the tip of the branch below, or a version commit (--ref) moving both branches
together (promote_ref), the proof required, the tags of the publication, the pull requests of a protected branch, and a
promotion whose pull requests were merged ended (promote_resume); join_of(), built_on(), past_candidate() and
went_past() judge a --ref; ref_judged(), ref_tags(), ref_subject() and ref_lines() are the steps of promote_ref();
caught_up() is --follow-local with the remote holding the promotion already.

Alone (args as the command line gives them, flow from flow.load_flow()):

    from publication.promote import run_promote
    raise SystemExit(run_promote(args, flow))
"""

import re
import shlex

from .close import close_moves, close_only, close_steps, closed_publish, proof_base, squash_only
from .common import Refused, Usage, ancestor, commits, count, git, resolve, short, tree_of
from .descent import is_descent
from .ending import again_words, complete, finish, no_pending, resume_tags, steps
from .local_branches import follow_local
from .log import logged, unfinished
from .merges import Quarantine
from .order import order_take
from .proofs import command, require_proof
from .publishing import PENDING
from .pull import pull_requests
from .remote import fetch_from, remote_state
from .sides import foreign_sides
from .version_commit import release_chain
from .versions import dotted, tags_of, version_at
from .waydown import RELEASE, forced, way_down


def run_promote(args, flow):
    """Moves --to to the tip of the branch below it, a fast-forward, with its tag."""
    repo, chain = args.repo, flow['branches']
    target = args.to
    if target not in chain[1:]:
        raise Usage(f'--to {target}: not a branch of the chain above the first ({", ".join(chain[1:])})')
    if args.close and target != chain[-1]:
        raise Usage(f'--close goes with --to {chain[-1]}, the last branch of the chain: the close follows a production')
    source = chain[chain.index(target) - 1]
    run = f'promote {target}'
    order = order_take(args, 'promote', target)
    sha = fetch_from(args) if args.from_path else None
    state = remote_state(repo, flow, not args.dry_run, args.timeout)
    heads = state['heads']
    merged = pull_requests(args, flow, state, chain[: chain.index(target) + 1])
    if merged == PENDING:
        return 0
    if merged:
        return promote_resume(args, flow, state, run, source, target, merged, order, sha)
    left = unfinished(args, flow, run, target)
    if left:
        return finish(args, flow, state, run, left, True, order)
    if args.ref is not None:
        return promote_ref(args, flow, state, run, source, target, sha or resolve(repo, args.ref, '--ref'), order)
    new, old = heads[source], heads[target]
    if new == old and args.close:
        close_only(args, flow, heads, new, target)
        return closed_publish(args, flow, run, source, heads, [], ([], [], {}), [], new, order, None)
    no_pending(repo, flow, heads, args, f'no promotion to {target}')
    if new == old and getattr(args, 'follow_local', False) and not flow['local']:
        return caught_up(args, flow, state, [source, target], new)
    if new == old:
        raise Refused(f'nothing to promote: {target} already holds {source} ({short(new)})')
    squashed = squash_only(
        args,
        flow,
        target,
        old,
        new,
        f'{target} is not an ancestor of {source}',
        f'bring {target} down into {source} first: ' + command(args, 'down'),
    )
    tags, present, reuse, what = tags_of(args, flow, state, target, new)
    require_proof(repo, flow, args, new, proof_base(repo, old, new, squashed))
    logged(args, 'tested', run, source, target, new)
    print(f'promote {target}: {source} {short(new)}, {what}')
    updates = [(target, old, new, f'fast-forward to {source}')]
    return closed_publish(args, flow, run, source, heads, updates, (tags, present, reuse), squashed, new, order, None)


def caught_up(args, flow, state, names, sha):
    """promote --follow-local with nothing to push, the remote holding the promotion already: the local branches names
    and the tags the remote holds on sha follow the remote (follow_local), nothing pushed; exit 0."""
    remote = flow['remote']
    print(f'nothing to push: {remote} holds the promotion already ({short(sha)}); the local refs follow it')
    tags = sorted((name, at) for name, at in state['tags'].items() if at == sha)
    follow_local(args, flow, [(name, sha, state['heads'][name], '') for name in names], tags)
    return 0


def promote_resume(args, flow, state, run, source, target, merged, order, sha):
    """promote, its pull requests merged (of --to, or of a branch below it its way down or its close moved): --to
    keeps the commit its pull request merged, and the tags go on it (with --ref, the branch below takes the version
    commit too, unless its own pull request took it; a side branch of an earlier publication with another --ref is
    refused, foreign_sides); a --to no pull request took moves as a promotion does, to the tip of the branch below
    (with --ref, to the version commit), its proof asked. A branch below that a pull request took keeps the commit it
    merged, which holds what it was to take. A pull request merged by a merge commit (or a
    squash merge), a tip that is not the side branch's commit, may leave the branches below without that tip: its way
    down (way_down: nothing where a branch holds it, a fast-forward where it can) goes in the same push, or with
    --close the close brings the tip down; then complete(), a close that conflicts left to a person (exit 1)."""
    repo, chain, heads = args.repo, flow['branches'], state['heads']
    held = {branch for _side, branch, _sha in merged}
    updates, squashed = [], []
    if args.ref is not None:
        sha = sha or resolve(repo, args.ref, '--ref')
        foreign_sides(
            args,
            flow,
            merged,
            sha,
            lambda ref, level: command(
                args,
                'promote',
                '--to',
                level or target,
                '--ref',
                ref,
                *again_words(args, close=(level or target) == chain[-1]),
                plan=True,
            ),
        )
        past = past_candidate(repo, flow, target, heads[source], sha) is not None  # went_past
        for name, how in ((source, f'version commit on {source}'), (target, f'fast-forward to {source}')):
            if name in held or heads[name] == sha or (past and name == source):
                continue
            if not ancestor(repo, heads[name], sha):
                raise forced(
                    args,
                    flow,
                    name,
                    heads[name],
                    sha,
                    f'{name} is not an ancestor of --ref {short(sha)}',
                    f'see what moved {name}, then publish again',
                )
            updates.append((name, heads[name], sha, how))
        if updates:
            require_proof(repo, flow, args, sha, None, hint=f'{sha}^')
    elif target not in held:
        sha, old = heads[source], heads[target]
        if sha != old:
            squashed = squash_only(
                args,
                flow,
                target,
                old,
                sha,
                f'{target} is not an ancestor of {source}',
                f'bring {target} down into {source} first: ' + command(args, 'down'),
            )
            require_proof(repo, flow, args, sha, proof_base(repo, old, sha, squashed))
            logged(args, 'tested', run, source, target, sha)
            updates.append((target, old, sha, f'fast-forward to {source}'))
    top = heads[target] if target in held else sha
    tags, present, reuse, what = resume_tags(args, flow, state, target, top)
    print(f'promote {target}: {short(top)}, {what}, its pull request merged')
    with Quarantine(repo, args.dry_run) as env:
        after = dict(heads, **{name: new for name, _old, new, _how in updates})
        down, conflict, closes, conflicts = [], None, [], []
        if args.close:
            closes, conflicts = close_moves(args, flow, heads, after, top, env)
        elif any(heads[branch] != made for _side, branch, made in merged):
            down, conflict = way_down(args, flow, after, chain.index(target), None, env)
        updates, closes = fold(updates, closes)
        updates, down = fold(updates, down)

        def logged_push(_done, tagged):
            """The steps of the push: the version commit's branches and the tags, the way down, the closes."""
            close_steps(args, flow, run, source, updates, tagged, closes)
            steps(args, run, None, down, [], chain)

        return complete(
            args,
            flow,
            state,
            run,
            merged,
            updates + down + closes,
            tags,
            (present, reuse),
            logged_push,
            conflict,
            order,
            conflicts,
            squashed,
        )


def fold(updates, more):
    """updates with the moves of more on the same branches folded in (the old value of updates, the new value and the
    how of more), and the moves of more on other branches: one move per branch in a push."""
    news = {name: (new, how) for name, _old, new, how in more}
    names = {name for name, _old, _new, _how in updates}
    return (
        [(name, old, *news[name]) if name in news else (name, old, new, how) for name, old, new, how in updates],
        [move for move in more if move[0] not in names],
    )


def join_of(args, flow, target, tip, old, sha):
    """promote --to the last branch --ref: the join sha is built on, or None. A join is the only parent of the version
    commit of sha (release_chain), with exactly two parents, old (the remote tip of target) and tip (the remote tip of
    the branch below, the candidate), in any order, and the tree of tip:
    the first production of a target that holds commits the candidate lacks."""
    repo = args.repo
    if target != flow['branches'][-1] or old == tip:
        return None
    sha = release_chain(repo, sha, tip)[0]
    parents = git(repo, 'rev-list', '--parents', '-n', '1', sha).stdout.split()[1:]
    if len(parents) != 1:
        return None
    join = parents[0]
    two = git(repo, 'rev-list', '--parents', '-n', '1', join).stdout.split()[1:]
    if sorted(two) != sorted([old, tip]) or tree_of(repo, join) != tree_of(repo, tip):
        return None
    return join


def built_on(args, flow, source, target, tip, old, sha, join=None):
    """promote --ref: the version commit of sha (release_chain: sha itself, or the commit its fixes are on) must be one
    commit on tip, the remote tip of source, its only parent, or on join (join_of), when target holds commits source
    lacks; otherwise refused, with why and the commands that build it again (never a forced push)."""
    repo, remote = args.repo, flow['remote']
    last, sha = sha, release_chain(repo, sha, tip)[0]
    parents = git(repo, 'rev-list', '--parents', '-n', '1', sha).stdout.split()[1:]
    if parents == [tip]:
        return
    if join is not None:
        if ancestor(repo, old, tip):
            raise Refused(
                f'--ref {short(sha)} is built on a join of {remote}/{target} ({short(old)}) and {remote}/{source} '
                f'({short(tip)}): a join is only for a {target} that holds commits {source} lacks',
                [f'build the version commit on {remote}/{source} ({short(tip)}) itself, prove it and promote it'],
            )
        return
    picked = sha if last == sha else f'{sha}^..{last}'
    again = [
        f'build the version commit again on {remote}/{source} ({short(tip)}), prove it and promote it:',
        f'  git -C {shlex.quote(repo)} worktree add --detach <path> {tip}',
        f'  git -C <path> cherry-pick {picked}  # or make the version commit there again',
        '  ' + command(args, 'prove', '--commit', '<new>', '--base', old, plan=True).replace("'<new>'", '<new>'),
        '  ' + command(args, 'promote', '--to', target, '--ref', '<new>', plan=True).replace("'<new>'", '<new>'),
    ]
    if not ancestor(repo, tip, last):
        raise Refused(
            f'--ref {short(last)} is not built on {remote}/{source} ({short(tip)}): publishing it would drop '
            f'the {commits(count(repo, last, tip))} of {source} it lacks, and this script never forces a push',
            again,
        )
    said = ', '.join(short(p) for p in parents) or 'none'
    raise Refused(
        f'--ref {short(last)} is not one commit on {remote}/{source} ({short(tip)}), nor fixes in one line on one: '
        + (f'its parents are {said}' if last == sha else f'the parents of its version commit {short(sha)} are {said}'),
        again,
    )


def past_candidate(repo, flow, target, tip, sha):
    """promote --to the last branch --ref: the candidate the branch below went past that sha publishes, or None: sha
    itself, a commit of the history of tip (the remote tip of the branch below) other than tip; or the only parent of
    the version commit of sha (release_chain: sha, or the commit its fixes are on), a commit of that history other than
    tip, when that is a version commit made on that candidate (its subject chore(release): ..., judged in full by
    promote_ref as on any version commit); any other commit on it: None."""
    if target != flow['branches'][-1] or sha == tip:
        return None
    if ancestor(repo, sha, tip):
        return sha
    sha = release_chain(repo, sha, tip)[0]
    parents = git(repo, 'rev-list', '--parents', '-n', '1', sha).stdout.split()[1:]
    subject = git(repo, 'log', '-1', '--format=%s', sha).stdout.strip()
    if len(parents) == 1 and parents[0] != tip and subject.startswith(RELEASE) and ancestor(repo, parents[0], tip):
        return parents[0]
    return None


def went_past(args, flow, source, target, tip, old, sha):
    """promote --to the last branch --ref: the candidate (past_candidate) when sha publishes a candidate the branch
    below went past and holds old (the remote tip of target); else None."""
    repo = args.repo
    candidate = past_candidate(repo, flow, target, tip, sha)
    return candidate if candidate and ancestor(repo, old, sha) else None


def promote_ref(args, flow, state, run, source, target, sha, order):
    """promote --ref: the branch below --to and --to move together to the version commit sha, or to the last of the
    fixes made on it (release_chain), with the tags, in one atomic push; a branch or a tag the remote holds at its
    value already is left out, so a run resumes by the state of the remote. A candidate the branch below went past
    (went_past, --to the last branch), sha itself (any commit,
    its subject not read) or a version commit on it (its subject judged as above): only --to moves to sha, with its
    tags; the branch below keeps the commits after the candidate (kept: ...). A version commit on it, without --close:
    the closing check judges the branch below holding the candidate and leaves the way down of that commit out,
    pending (way down left: ...)."""
    repo, remote, heads = args.repo, flow['remote'], state['heads']
    tip, old = heads[source], heads[target]
    join, past, above, squashed = ref_judged(args, flow, heads, source, target, tip, old, sha)
    tags, present, reuse, what = ref_tags(args, flow, state, target, old, sha)
    names = sorted(name for name, _sha in tags + present)
    made, fixes = (sha, []) if past and not above else release_chain(repo, sha, tip if tip != sha else None)
    ref_subject(repo, made, names, past, above)
    moves = [(source, f'version commit on {source}'), (target, f'fast-forward to {source}')]
    if past:
        moves = [(target, f'fast-forward to {short(sha)} of {source}')]
    updates = [(name, heads[name], sha, how) for name, how in moves if heads[name] != sha]
    if not updates and not tags and not args.close and getattr(args, 'follow_local', False) and not flow['local']:
        return caught_up(args, flow, state, [name for name, _how in moves], sha)
    if not updates and not tags and not args.close:
        if past:
            raise Refused(f'nothing to promote: {target} is at {short(sha)} on {remote}, with its tags')
        raise Refused(f'nothing to promote: {source} and {target} are at {short(sha)} on {remote}, with its tags')
    require_proof(
        repo,
        flow,
        args,
        sha,
        proof_base(repo, old, sha, squashed) if old != sha else None,
        hint=tip if tip != sha else f'{sha}^',
    )
    if updates or tags:
        logged(args, 'tested', run, source, target, sha)
        for fix in fixes:
            subject = git(repo, 'log', '-1', '--format=%s', fix).stdout.strip()
            print(f'fix: {short(fix)} on the version commit {short(made)}: {subject}')
        ref_lines(args, source, target, tip, old, sha, (join, past, above), what)
    for name, _how in moves:
        if heads[name] == sha:
            print(f'branch {name} {short(sha)} (already on {remote})')
    return closed_publish(
        args,
        flow,
        run,
        source,
        heads,
        updates,
        (tags, present, reuse),
        squashed,
        sha,
        order,
        [(source, past, past, '') if above else (source, sha, sha, ''), (target, sha, sha, '')],
        down=not above or args.close,
    )


def ref_judged(args, flow, heads, source, target, tip, old, sha):
    """The first step of promote --ref, before its tags: the join of a first production (join_of, when the branch
    below is not at sha), else the candidate the branch below went past (went_past) and whether sha is a version
    commit on it (above); no way down pending (with --close and both branches at sha already: only those the close
    leaves, close_only); sha built on the branch below (built_on); the commits of --to a squash merge took
    (squash_only), none when --to is at sha. Returns (join, past, above, squashed)."""
    repo = args.repo
    join = join_of(args, flow, target, tip, old, sha) if tip != sha else None
    past = None if join else went_past(args, flow, source, target, tip, old, sha)
    above = past is not None and past != sha  # a version commit on the candidate, not in the history below
    if args.close and old == sha == tip:
        close_only(args, flow, heads, sha, target)
    else:
        no_pending(repo, flow, heads, args, f'no promotion to {target}', target if join else None)
    if tip != sha and not past:
        built_on(args, flow, source, target, tip, old, sha, join)
    squashed = (
        []
        if old == sha
        else squash_only(
            args,
            flow,
            target,
            old,
            sha,
            f'{target} is not an ancestor of --ref {short(sha)}',
            f'bring {target} down into {source} first: ' + command(args, 'down'),
        )
    )
    return join, past, above, squashed


def ref_tags(args, flow, state, target, old, sha):
    """The tags of promote --ref: with --to at sha already, no --tag and a template for --to, the newest tag of that
    template for the version of the changelog at sha the remote holds on sha, present (a run that resumes); otherwise
    tags_of(). Returns the tags to push, those the remote holds already, the local tag objects reused, and the words
    of the publication's line."""
    repo = args.repo
    there = []
    if old == sha and not args.tag and flow['tags'].get(target):
        version = version_at(repo, flow, sha)
        head = re.escape(flow['tags'][target].replace('{version}', dotted(version))).replace(re.escape('{n}'), r'\d+')
        there = sorted(
            name
            for name, at in state['tags'].items()
            if at == sha and re.fullmatch(head, name) and not is_descent(flow, name)
        )
    if there:
        tags, present, reuse, what = [], [(there[-1], sha)], {}, f'version {dotted(version)}'
    else:
        tags, present, reuse, what = tags_of(args, flow, state, target, sha)
    return tags, present, reuse, what


def ref_subject(repo, sha, names, past, above):
    """The subject of the version commit sha of promote --ref: chore(release): and the names of the tags of the
    publication (names, sorted), in any order; not judged for a candidate the branch below went past (past), but for
    a version commit on it (above). Refused otherwise."""
    subject = git(repo, 'log', '-1', '--format=%s', sha).stdout.strip()
    words = subject[len(RELEASE) :].split() if subject.startswith(RELEASE) else None
    if (not past or above) and (words is None or sorted(words) != names):
        raise Refused(
            f'--ref {short(sha)} is not the version commit of this publication: its subject is '
            f'{subject!r}, not {" ".join([RELEASE, *names])!r}',
            ['give the version commit of these tags, or the tags of that commit'],
        )


def ref_lines(args, source, target, tip, old, sha, judged, what):
    """The lines of a promote --ref that publishes something: the join of a first production, the candidate it
    promotes in the history of the branch below and the commits that branch keeps after it, the way down a version
    commit on the candidate leaves without --close; else the version commit it promotes. judged: (join, past, above)
    of ref_judged(); what: the words of the publication's line."""
    repo = args.repo
    join, past, above = judged
    if join:
        print(
            f'join: {target} {short(old)} joined to {source} {short(tip)} (a first production: {target} holds '
            'commits never homologated)'
        )
    if above:
        print(f'promote {target}: {short(sha)} on {short(past)} in the history of {source} {short(tip)}, {what}')
    elif past:
        print(f'promote {target}: {short(sha)} in the history of {source} {short(tip)}, {what}')
    if past:
        print(f'kept: {source} holds {commits(count(repo, past, tip))} after {past[:12]}: they stay out')
    if above and not args.close:
        print(
            f'way down left: {target} holds {commits(count(repo, tip, sha))} {source} lacks: ' + command(args, 'down')
        )
    else:
        print(f'promote {target}: {short(sha)} on {source} {short(tip)}, {what}')
