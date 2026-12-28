"""down_steps: the way down of a published fix, step by step: publication.py down of a repository (a resolved path
published, a step brought down), the way down of each repository until nothing waits, the fix done (its closing check,
its migration record closed, its works closed, its order spent); and bugfix analyze, bugfix migration and bugfix
regularize.

Use alone, with the folder lib/ on sys.path; ctx is release.Context (regularize takes the lock of the repository):

    import down_steps

    code = down_steps.bugfix_analyze(ctx, '2026-12-22-login')  # the analysis package of each step waiting
    code = down_steps.way_down_rest(ctx, work, branch, target, repos)  # 0 once the fix is done
"""

import json
import os
import sys

import order_bridge
from down_paths import (
    bring,
    open_path,
    path_name,
    path_plan,
    stopped_down,
    waiting_steps,
    way_down_paths,
    write_package,
)
from fix_migration import HOLD, migration_argv, migration_point
from fix_work import fix_clone_ready, fix_log, fix_paths, fix_state, fix_tags
from release_basics import captured, fetch, git, refuse, remote_tip, repo_word, rev, shows
from release_closing import flow_closing
from release_programs import carried_series, down_program, fix_merge_config, merge_config
from release_steps import PENDING


def run_down(ctx, src, work, tags, into, last, production=False):
    """publication down of a repository (into: (lower, path entry), the step a person resolved in its path, with its
    plan), the way down of the fix (its down program and drivers) or of a production's close; the order of the fix
    only with last. Returns (exit code, the lines it printed)."""
    words = ['down', src, '--flow', ctx.flow(src)]
    if into:
        lower, entry = into
        if entry.get('merging'):
            refuse(f'the way down into {lower} in {ctx.shown(entry["path"])} is not committed yet: adapt each file, '
                   'git add, git commit there, then prove it; nothing moved')  # fmt: skip
        sha = fix_clone_ready(ctx, entry, 'moved')
        fetch(src, ctx.remote)
        bring(src, entry['path'], sha)
        plan = path_plan(ctx, src, work, entry)
        if not plan:
            refuse(f'{ctx.shown(entry["path"])} has no proof yet: {ctx.command} prove {path_name(entry)} {sha[:12]} '
                   '--test <its build and tests>; nothing moved')  # fmt: skip
        words += ['--into', lower, '--ref', sha, '--plan', plan]
    program = None if production else down_program(ctx, src, tags)
    config, attributes = (merge_config(ctx, src), None) if production else fix_merge_config(ctx, src)
    words += ['--down-program', program] if program else []
    words += ['--merge-config', config] if config else []
    words += ['--merge-attributes', attributes] if config and attributes else []
    words += [] if production else carried_series(ctx, tags)
    log = ctx.log(src, 'main') if production else fix_log(ctx, src, work)
    words += ['--log', log, '--follow-local', *ctx.pull_request(src), *(['--dry-run'] if ctx.dry_run else [])]
    lines = []
    code = order_bridge.run(ctx.profile, ctx.pub(*words), 'bugfix', 'merge', work=work, what=work, lines=lines,
                            order=last and not production and not ctx.dry_run, held=[])  # fmt: skip
    return code, lines


def down_repo(ctx, work, branch, target, item, src, mode, last, repos):
    """The way down of the fix in one repository: each path resolved, published (down --into); each step left, brought
    down; the step its migration record sends to a path, or the one a conflict stops, opened in its path; the step into
    a protected branch left to its pull request. Returns 0 when nothing is left, else 1."""
    tags, slug, chain = fix_tags(ctx, src, work), branch.partition('/')[2], ctx.publication['flow']['branches']
    below = chain[chain.index(target) - 1]
    for _round in range(len(chain) * 2):
        waiting = waiting_steps(ctx, src)
        lows = {lower for _upper, lower in waiting}
        resolved = [(low, entry) for low, entry in way_down_paths(ctx, work, item) if low in lows]
        if resolved:
            lower, entry = resolved[0]
            code, lines = run_down(ctx, src, work, tags, (lower, entry), last)
            if code != 0:
                return stopped_down(ctx, src, work, lines, code, slug, False, repos, branch)
            migration_point(ctx, 'outcomes', work, repos, branch, lower, entry['path'])
            continue
        if not waiting:
            return 0
        upper, lower = waiting[0]
        if mode in HOLD and upper == target and lower == below:
            return open_path(ctx, src, work, (lower, upper, remote_tip(src, ctx.remote, upper), []), slug, False,
                             repos, branch)  # fmt: skip
        code, lines = run_down(ctx, src, work, tags, None, last)
        if code != 0:
            return stopped_down(ctx, src, work, lines, code, slug, False, repos, branch)
        if any(line.startswith(PENDING) for line in lines):
            # A protected branch (G-117): its step goes by its own pull request, the rest of the fix stands.
            print(f'waiting: the way down into {lower} goes by its pull request (above); once it is merged, '
                  f'{ctx.command} bugfix down {work} goes on')  # fmt: skip
            return 1
    refuse(f'the way down of {ctx.shown(src)} does not end; nothing more moved')
    return 1


def fix_done(ctx, work, branch, repos, target):
    """The end of a fix: the closing check of today's (fix_closing), then its migration record closed, then its works
    (the fix and each path of its way down) closed, all or none: one that would lose what it holds keeps every one."""
    if fix_closing(ctx, work, repos, target):
        return 1
    migration_point(ctx, 'done', work, repos, branch)
    works = [work] + sorted({path_name(entry).partition('/')[0] for _l, entry in way_down_paths(ctx, work)})
    works = [name for name in works if os.path.isdir(os.path.join(ctx.profile.works, name))]  # a record has none
    for name in works:
        # The publication pushed from the source, so each clone learns the remote first: its close judges the branch
        # against the remote's tips as they are now.
        code, out, _err = captured(ctx.workbranch('status', name, '--json'))
        try:
            clones = [item['path'] for item in json.loads(out) if item.get('path')] if code == 0 else []
        except (ValueError, AttributeError, TypeError):
            clones = []
        for path in clones:
            if os.path.isdir(path):
                fetch(path, ctx.remote)
        code, out, err = captured(ctx.workbranch('--dry-run', 'close', name))
        if code != 0:
            sys.stdout.write(out)
            sys.stderr.write(err)
            refuse(f'the fix stands (published and taken down), but closing {name} would lose what is above: nothing '
                   f'is closed in any of its works; commit or push it there (or settle it), then {ctx.command} bugfix '
                   f'down {work} again')  # fmt: skip
    for name in works:
        if ctx.dry_run:
            print(f'dry run: would close {name}')
            continue
        if shows(ctx.workbranch('close', name)) != 0:
            refuse(f'the fix stands, but {name} could not be closed (above)')
        print(f'close: {name}')
    print(f'fix done: {branch}')
    # The order of the fix is spent here, once its whole operation ended (its publications only hold it).
    if not ctx.dry_run:
        order_bridge.spent(ctx.profile, 'bugfix', 'merge', work)
    return 0


def fix_closing(ctx, work, repos, target):
    """The closing check of a fix taken down to the end, before anything of it is closed (flow_closing), as today's
    commands end one: by "program", each repository's target and every branch below it, on the local branches too,
    the tags the fix decided on the remote on its version commit, no way down pending, the checkout clean, something
    pending refused naming the repositories (today's down_close_repo, its --tag); by "session", developer alone, with
    no way down pending and the checkout clean (today's down of the root), something pending said by "closing check:
    failed", then refused. Either way the order kept and the works open; False when nothing is pending."""
    if ctx.dry_run:
        return False
    if ctx.by == 'session':
        missing = flow_closing(ctx, [(work, src) for _item, src in repos], ('developer',), False, down=True)
        if missing:
            print('closing check: failed')
        where = ''
    else:
        chain = ctx.publication['flow']['branches']
        below = chain[: chain.index(target) + 1] if target in chain else chain
        tags = {src: (' '.join(fix_tags(ctx, src, work)), fix_state(ctx, src, work).get('commit') or '')
                for _item, src in repos}  # fmt: skip
        missing = flow_closing(ctx, [(ctx.shown(src), src) for _item, src in repos], below, True, down=True,
                               tags=tags)  # fmt: skip
        where = f' in {" ".join(missing)}'
    if missing:
        refuse(f'the fix stands, but its closing check found what is pending (above){where}: settle it, and '
               f'{ctx.command} bugfix down {work} again ends it')  # fmt: skip
    return False


def way_down_rest(ctx, work, branch, target, repos):
    """What the way down of a published fix still waits for, in each repository (down_repo); with nothing left, the
    fix done. Run by bugfix down, and by bugfix publish right after its push: a way down done in that push ends the
    fix there; a step that conflicts, or one its migration record holds, opens its path. Returns 0 when the fix is
    done, else 1."""
    mode = migration_point(ctx, 'mode', work, repos, branch) or 'code'
    left = [(item, src) for item, src in repos if way_down_paths(ctx, work, item) or waiting_steps(ctx, src)]
    for number, (item, src) in enumerate(left, 1):
        code = down_repo(ctx, work, branch, target, item, src, mode, number == len(left), repos)
        if code != 0:
            return code
    return fix_done(ctx, work, branch, repos, target)


def bugfix_analyze(ctx, work):
    """bugfix analyze <work>: the analysis package of the step each repository's way down waits for, written anew in
    way-down/<work>/<lower>/; a repository not published yet or whose way down is done, said. A fix whose
    publication never started (no log of it in any repository) is refused."""
    _branch, target, repos = fix_paths(ctx, work)
    if not any(os.path.isfile(fix_log(ctx, src, work)) for _item, src in repos):
        refuse(f'no fix of {work} published: nothing goes down yet ({ctx.command} bugfix publish {work} first)')
    for item, src in repos:
        fetch(src, ctx.remote)
        head = fix_state(ctx, src, work).get('commit', '') if item.get('record') else rev(item['path'], 'HEAD')
        tip, shown = remote_tip(src, ctx.remote, target), ctx.shown(item['path'] if ctx.by == 'session' else src)
        if not (head and tip and rev(src, head) and git(src, 'merge-base', '--is-ancestor', head, tip).returncode == 0):
            print(f'{shown}: not published yet: no way down to analyze')
            continue
        waiting = waiting_steps(ctx, src)
        if not waiting:
            print(f'{shown}: way down done: nothing to analyze')
            continue
        upper, lower = waiting[0]
        up = remote_tip(src, ctx.remote, upper)
        folder = write_package(ctx, src, up, lower, work)
        if folder is None:
            refuse(f'{shown}: the package of the way down into {lower} could not be written (above)')
        low = remote_tip(src, ctx.remote, lower)
        print(f'{shown}: the way down {upper} -> {lower}, {up[:12]} into {low[:12]}: {ctx.shown(folder)}/')
        for name in sorted(os.listdir(folder)):
            print(f'  {name}')
    return 0


def bugfix_migration(ctx, work, rest):
    """bugfix migration <work> <subcommand> [args]: the side's writer of the migration records (the profile's
    words.migration, mode command), the records of a way-down path where they travel with the step."""
    if not rest:
        refuse(f'usage: bugfix migration {work} create|suggest|record|outcome|status|check|show|corrections [args]', 2)
    branch, _target, repos = fix_paths(ctx, work)
    step = rest[rest.index('--step') + 1] if '--step' in rest[:-1] else None
    paths = way_down_paths(ctx, work)
    chosen = [entry for lower, entry in paths if lower == step] if step else [entry for _l, entry in paths[-1:]]
    records = ['--records', chosen[0]['path']] if chosen else []
    pairs = [word for item, _src in repos for word in (item['path'], branch)]
    argv = migration_argv(ctx, 'command', *records, work, *rest, '--', *pairs)
    if argv is None:
        refuse('the profile names no migration program (caller.words.migration)', 2)
    return shows(argv)


def bugfix_regularize(ctx, argv, words):
    """bugfix regularize [<repo>] <upper> <lower>: under the person's order of a fix and the lock of the repository,
    a way down a person made outside the flow ended by its descent tag (publication regularize)."""
    chain = ctx.publication['flow'].get('branches') or []
    pairs = [f'{chain[n + 1]} {chain[n]}' for n in range(len(chain) - 1)]
    if len(words) != (3 if ctx.by == 'program' else 2) or any(not w or w.startswith('-') for w in words):
        repo = '<repo> ' if ctx.by == 'program' else ''
        refuse(f'usage: bugfix regularize {repo}<upper> <lower> (a pair of the way down: {", ".join(reversed(pairs))})',
               2)  # fmt: skip
    if ctx.by == 'program':
        path = repo_word(words[0])
        src = os.path.realpath(ctx.profile.path(path))
        if not os.path.isdir(src) or git(src, 'rev-parse', '--git-dir').returncode != 0:
            refuse(f'repo not found: {path}')
    else:
        src = ctx.root
    upper, lower = words[-2:]
    if f'{upper} {lower}' not in pairs:
        refuse(f'usage: bugfix regularize <upper> <lower>: a pair of the way down ({", ".join(reversed(pairs))}), not '
               f'{upper} {lower}', 2)  # fmt: skip
    ctx.orders('bugfix', 'any')
    code = ctx.under_locks([src], f'bugfix regularize {upper} {lower}', argv)
    if code is not None:
        return code
    fetch(src, ctx.remote)
    os.makedirs(ctx.lock_dir(src), exist_ok=True)
    log = os.path.join(ctx.lock_dir(src), f'regularize-{upper}-{lower}.log')
    pub = ['regularize', src, '--flow', ctx.flow(src), '--upper', upper, '--lower', lower,
           *carried_series(ctx), '--log', log, *(['--dry-run'] if ctx.dry_run else [])]  # fmt: skip
    return order_bridge.run(ctx.profile, ctx.pub(*pub), 'bugfix', 'any', what=f'regularize {upper} {lower}',
                            order=not ctx.dry_run)  # fmt: skip
