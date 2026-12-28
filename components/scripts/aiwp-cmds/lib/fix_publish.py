"""fix_publish: bugfix plan, bugfix publish and bugfix down of a work. By "program", the version commit of each
repository made on the fix by plumbing, proven, then published with its way down in one atomic push; by "session", the
version files written in the fix path, then the version commit the session made, proven, published the same way.
bugfix down: a publication left halfway first, then what the way down still waits for (lib/down_steps.py).

Use alone, with the folder lib/ on sys.path; ctx is release.Context (publish and down take the locks of the
repositories):

    import fix_publish

    code = fix_publish.program_fix_plan(ctx, '2026-12-22-login')  # read only: what each repository publishes
    code = fix_publish.bugfix_down(ctx, ['bugfix', 'down', '2026-12-22-login'], '2026-12-22-login')
"""

import os
import sys

from down_paths import way_down_paths
from down_steps import way_down_rest
from fix_migration import HOLD, migration_point
from fix_publication import (
    fix_needs_build,
    fix_prove,
    fix_tagged,
    fix_version_line,
    fix_version_stop,
    fix_words,
    published_point,
    pull_request_merged,
    scan_leaving,
)
from fix_work import fix_clone_ready, fix_keep, fix_log, fix_order, fix_paths, fix_state, has_paths, own_commits
from promote_session import to_root
from release_basics import Exit, captured, fetch, git, refuse, remote_tip, rev, shows, today
from release_plans import fix_plan_program, version_lines
from release_steps import left_pending, publish_step


def program_fix_plan(ctx, work):
    """bugfix plan <work>, version by "program": read only, what each repository of the fix publishes; one whose
    version cannot be made yet (no entry in its changelog) is a STOP line, the others still said, exit 0."""
    branch, target, repos = fix_paths(ctx, work)
    for _item, src in repos:
        fetch(src, ctx.remote)
    for item, src in fix_order(ctx, repos):
        state, sha = fix_state(ctx, src, work), rev(item['path'], 'HEAD')
        tip = remote_tip(src, ctx.remote, target)
        if (
            state.get('commit')
            and tip
            and git(src, 'merge-base', '--is-ancestor', state['commit'], tip).returncode == 0
        ):
            print(f'{ctx.shown(src)}: published {state.get("tag")} on {target} at {state["commit"][:12]}; then its way '
                  'down')  # fmt: skip
            continue
        found = fix_version_stop(ctx, src, sha, target)
        if found:
            print(f'{ctx.shown(src)}: publish {found[0]} on {target} from {sha[:12]} ({found[2]}); then its way down')
    migration_point(ctx, 'version', work, repos, branch)
    print(f'next: {ctx.command} bugfix publish {work} --test <repo>=<its build command>... | --untested <repo>...')
    return 0


def program_fix_publish(ctx, argv, work, tests, untested):
    """bugfix publish <work> [--test <repo>=<command>]... [--untested <repo>]..., version by "program": for each
    repository of the fix, in order, the version commit on the fix (by plumbing, logged), its proof, then the
    publication of the fix with its way down in one atomic push. A repository that needs its version commit and names
    no build is a usage error, exit 2, before any version commit is made."""
    ctx.orders('bugfix', 'merge', work)
    branch, target, repos = fix_paths(ctx, work)
    code = ctx.under_locks([src for _, src in repos], f'bugfix {target}', argv)
    if code is not None:
        return code
    for _item, src in repos:
        fetch(src, ctx.remote)
    migration_point(ctx, 'version', work, repos, branch)
    hold = migration_point(ctx, 'mode', work, repos, branch) in HOLD
    ordered, runs, unmade = fix_order(ctx, repos), [], 0
    missing = [
        ctx.shown(src) for item, src in ordered if fix_needs_build(ctx, item, src, work, target, tests, untested)
    ]
    if missing:
        refuse(
            'the build of each repo to publish: --test <repo>=<command> (or --untested <repo> when it has none) '
            f'for: {" ".join(missing)}; nothing changed',
            2,
        )
    for item, src in ordered:
        path, state = ctx.shown(src), fix_state(ctx, src, work)
        tip = remote_tip(src, ctx.remote, target)
        commit = state.get('commit') if state.get('commit') and rev(src, state['commit']) else ''
        # Published: its target holds the version commit, tagged (fix_tagged), and no pull request of a protected
        # target waits for the publication's resume to tag what it merged (its side branch still on the remote, G-118).
        merged = commit and tip and git(src, 'merge-base', '--is-ancestor', commit, tip).returncode == 0
        published = merged and fix_tagged(ctx, src, work, commit)
        published = published and not pull_request_merged(ctx, src, target, state.get('tag'), commit)
        if not merged:
            sha = fix_clone_ready(ctx, item, 'moved')
            own_commits(ctx, src, item['path'], branch, target)
            if not commit or rev(src, f'{commit}^') != sha:
                tag, label, message = fix_version_line(ctx, src, sha, target)
                if ctx.dry_run:
                    print(f'dry run: would make the version commit of {path}: {tag} on the fix {sha[:12]}')
                    unmade += 1
                    continue
                code, out, err = captured(ctx.version('fix-commit', src, sha, target, tag, label, today(ctx.clock)))
                sys.stderr.write(err)
                commit = out.strip()
                if code != 0 or not commit:
                    raise Exit(code or 1)
                fix_keep(ctx, src, work, commit=commit, tag=tag, message=message, branch=branch, target=target)
                state = fix_state(ctx, src, work)
                print(f'version: {path}: {tag}, commit {commit[:12]} on the fix {sha[:12]} ({message})')
        if published:
            print(f'published already: {path}, {state.get("tag") or commit[:12]} on {target}')
            continue
        key = path if path in tests or path in untested else path.removeprefix('projects/')
        # A pull request of the target merged: the proof made before it stands (the target holds the commit now).
        again = not (merged and state.get('plan'))
        if again and (path in tests or key in tests or path in untested or key in untested):
            command = tests.get(path) or tests.get(key)
            plan = fix_prove(ctx, src, work, commit, target, command, command is None)
            state = {**state, 'plan': plan, 'untested': command is None}
        if not state.get('plan'):
            refuse(f'{path} has no proof of its version commit: {ctx.command} bugfix publish {work} --test '
                   f'{path}=<its build command> | --untested {path}; nothing moved')  # fmt: skip
        runs.append((path, src, state, commit))
    if ctx.dry_run and unmade:
        return 0
    for number, (path, src, state, commit) in enumerate(runs, 1):
        words = fix_words(ctx, src, work, target, commit, [state['tag']], {state['tag']: state.get('message')},
                          state['plan'], state.get('untested'), branch=branch, hold=hold)  # fmt: skip
        if ctx.dry_run:
            code = shows(ctx.pub(*words, '--dry-run'))
            if code != 0:
                return code
            continue
        scan_leaving(ctx, src, commit)
        # The order is held, never spent here: a fix ends at fix done (fix_done spends it, as today), whatever the
        # repository whose publication would say it spent its own (BR-4, O-1(a)).
        code, pending = publish_step(ctx, ctx.pub(*words, '--follow-local'), 'merge', number == len(runs),
                                     what=work, work=work, kind='bugfix', held=[])  # fmt: skip
        if code == 0 and pending:
            return left_pending(f'bugfix publish {work}')
        if code != 0:
            refuse(f'the fix stops at {path} (above): what was published before it stands; bugfix publish {work} '
                   'again goes on from where it stopped')  # fmt: skip
    if not ctx.dry_run:
        print(f'fix published: {branch} on {", ".join(ctx.shown(src) for _item, src in ordered)}')
        migration_point(ctx, published_point(ctx, target, repos, hold), work, repos, branch)
        if way_down_rest(ctx, work, branch, target, repos) != 0 and any(
            git(entry['path'], 'diff', '--name-only', '--diff-filter=U').stdout.strip()
            for _low, entry in way_down_paths(ctx, work)
            if os.path.isdir(entry.get('path') or '')
        ):
            refuse('stopped: a conflict of the way down to adapt in its path (above)')
    return 0


def session_fix_plan(ctx, work):
    """bugfix plan <work>, version by "session": the version files of the fix written in its path, its tags recorded;
    the session then makes the version commit there. Under the person's order of the fix, checked and not spent (O-1:
    the version of a fix is made under its order)."""
    branch, target, repos = fix_paths(ctx, work)
    ctx.orders('bugfix', 'merge', work)
    item = repos[0][0]
    code, out, err = captured(
        ctx.version('fix', target, '--repo', ctx.root, '--path', item['path'], '--date', today(ctx.clock))
    )
    sys.stderr.write(err)
    if code != 0:
        raise Exit(code)
    found = version_lines(out)
    tags = found.get('tags', '')
    messages = dict(line[len('message=') :].split(' ', 1) for line in out.splitlines()
                    if line.startswith('message=') and ' ' in line)  # fmt: skip
    for line in out.splitlines():
        if not line.startswith(('tags=', 'message=')):
            print(line)
    if not tags:
        refuse('the version program gave no tags for the fix')
    code, _, err = captured(ctx.workbranch('record', work, f'tag={tags}'))
    if code != 0:
        refuse(f'the tags of the fix could not be recorded: {err.strip()}')
    fix_keep(ctx, ctx.root, work, tags=tags.split(), messages=messages, branch=branch, target=target)
    migration_point(ctx, 'version', work, repos, branch)
    print(f'proof: {ctx.command} prove {work} <sha>: the plan of the profile for a fix of {target} on the version '
          'commit')  # fmt: skip
    print(f'next: the version commit "chore(release): {tags}" in the path (its hooks push it); then '
          f'{ctx.command} prove {work} <sha> and {ctx.command} bugfix publish {work}')  # fmt: skip
    print(f'path: {ctx.shown(item["path"])} ({branch})')
    return 0


def session_fix_commit(ctx, work, verb):
    """(the fix's path entry, its target, its tags, its version commit) of a fix work whose HEAD is the version commit
    "chore(release): <tags>"; refused otherwise."""
    _branch, target, repos = fix_paths(ctx, work)
    item = repos[0][0]
    head = fix_clone_ready(ctx, item, verb)
    tags = (fix_state(ctx, ctx.root, work).get('tags')) or []
    if not tags:
        refuse(f'the fix of {work} has no version yet: {ctx.command} bugfix plan {work} first; nothing {verb}')
    subject = git(item['path'], 'log', '-1', '--format=%s', 'HEAD').stdout.strip()
    if subject != f'chore(release): {" ".join(tags)}':
        refuse(f'HEAD of the fix is not its version commit "chore(release): {" ".join(tags)}" ({ctx.command} bugfix '
               f'plan {work}); nothing {verb}')  # fmt: skip
    return item, target, tags, head


def session_fix_prove(ctx, work, sha):
    """prove <work> <sha> of a fix work: the plan of a fix of its target on its version commit, against the remote's
    tip of the target."""
    item, target, _tags, head = session_fix_commit(ctx, work, 'proven')
    if rev(item['path'], sha) != head:
        refuse(f'HEAD of the fix is {head[:12]}, not {sha[:12]}: name the version commit; nothing proven')
    root = ctx.root
    fetch(root, ctx.remote, tags=False)
    to_root(ctx, item, head)
    folder = ctx.lock_dir(root)
    os.makedirs(folder, exist_ok=True)
    words = ['prove', root, '--flow', ctx.flow(root), '--plan', fix_plan_program(ctx, target), '--commit', head,
             '--base', remote_tip(root, ctx.remote, target)]  # fmt: skip
    if ctx.dry_run:
        return shows(ctx.pub(*words, '--dry-run'))
    return shows(ctx.pub(*words, *ctx.lock_words(folder), '--log',
                         fix_log(ctx, root, work)))  # fmt: skip


def session_fix_publish(ctx, argv, work):
    """bugfix publish <work>, version by "session": the version commit of the fix path, proven, published on its
    target with its tags, its way down in the same atomic push; the fix path's branch brings only its own commits (the
    merge lock, own_commits), judged once the remote is read, before anything moves."""
    root = ctx.root
    ctx.orders('bugfix', 'merge', work)
    code = ctx.under_locks([root], 'bugfix', argv)
    if code is not None:
        return code
    item, target, tags, head = session_fix_commit(ctx, work, 'moved')
    fetch(root, ctx.remote)
    branch, _target, repos = fix_paths(ctx, work)
    own_commits(ctx, root, item['path'], item.get('branch') or branch, target)
    messages = fix_state(ctx, root, work).get('messages') or {}
    hold = migration_point(ctx, 'mode', work, repos, branch) in HOLD
    words = fix_words(ctx, root, work, target, head, tags, messages, fix_plan_program(ctx, target), False,
                      origin=item['path'], branch=item.get('branch'), hold=hold)  # fmt: skip
    if ctx.dry_run:
        return shows(ctx.pub(*words, '--dry-run'))
    scan_leaving(ctx, root, head)
    code, pending = publish_step(ctx, ctx.pub(*words, '--follow-local'), 'merge', True, what=work, work=work,
                                 kind='bugfix', held=[])  # fmt: skip
    if code == 0 and not pending:
        print(f'fix published: {" ".join(tags)} at {head[:12]}')
        migration_point(ctx, published_point(ctx, target, repos, hold), work, repos, branch)
        way_down_rest(ctx, work, branch, target, repos)
    elif code == 0:
        return left_pending(f'bugfix publish {work}')
    return code


def bugfix_down(ctx, argv, work):
    """bugfix down <work>: under the person's order and the lock of each repository, what the fix's way down still
    waits for: the publication of the fix itself, when it was left halfway (bugfix publish run again); a path a person
    resolved and proved, published (publication down --into); a step left, brought down; a step that conflicts, or
    that the migration record sends to a path, opened in its path; with nothing left, the fix done. The fix of a work
    with no path is the record of the way down an adoption left pending (recorded_fix). A fix whose
    publication never started (no log of it in any repository) is refused first, before the order; a work with no
    fix, after it."""
    if not has_paths(ctx, work):
        ctx.orders('bugfix', 'merge', work)
    branch, target, repos = fix_paths(ctx, work)
    if not any(os.path.isfile(fix_log(ctx, src, work)) for _item, src in repos):
        refuse(f'no fix of {work} published: {ctx.command} bugfix publish {work} first')
    ctx.orders('bugfix', 'merge', work)
    code = ctx.under_locks([src for _item, src in repos], 'bugfix down', argv)
    if code is not None:
        return code
    for _item, src in repos:
        fetch(src, ctx.remote)
    if fix_unpublished(ctx, work, target, repos):
        if ctx.by == 'session':
            return session_fix_publish(ctx, argv, work)
        return program_fix_publish(ctx, argv, work, {}, [])
    return way_down_rest(ctx, work, branch, target, repos)


def fix_unpublished(ctx, work, target, repos):
    """Whether the fix's version commit, made already, is not on its target yet: its publication was left halfway (a
    pull request of a protected branch merged since, or a push that failed), which the way down waits for first."""
    for item, src in repos:
        state = fix_state(ctx, src, work)
        if ctx.by == 'program':
            commit = state.get('commit')
        else:
            commit = rev(item['path'], 'HEAD') if state.get('tags') else ''
        tip = remote_tip(src, ctx.remote, target)
        held = tip and git(src, 'merge-base', '--is-ancestor', commit or 'HEAD', tip).returncode == 0
        if commit and rev(src, commit) and not held:
            return True
    return False
