"""fix_work: the fix of a work: its paths and repositories (one fix-qa/<slug> or fix-main/<slug> branch, or the record
of a fix with no path), the merge lock of its branch, what it decided per repository (<lock folder>/bugfix-<work>.json)
and its log, the tags it published, the order of its repositories, and a path ready to publish.

Use alone, with the folder lib/ on sys.path; ctx is a release_context.CallContext (or release.Context):

    import fix_work

    branch, target, repos = fix_work.fix_paths(ctx, '2026-12-22-login')  # fix-qa/login, qa, [(entry, repository)]
    for _entry, src in repos:
        decided = fix_work.fix_state(ctx, src, '2026-12-22-login')  # {} until its version commit is made
        tags = fix_work.fix_tags(ctx, src, '2026-12-22-login')  # the tags it published
"""

import json
import os
import sys

import fix_record
from release_basics import Exit, captured, git, refuse, rev
from release_log import logged


def own_commits(ctx, src, path, branch, target):
    """The merge lock of the git flow (the profile's caller.programs.git_flow check-merge): the fix path's branch brings
    only its own commits into its target, nothing of another permanent branch, judged against the permanent branches
    of the repository's remote (fetched) given to the path; refused otherwise, nothing changed."""
    remote = ctx.remote if git(src, 'remote', 'get-url', ctx.remote).returncode == 0 else ''
    for name in ctx.publication['flow']['branches']:
        truth = f'refs/remotes/{remote}/{name}' if remote else f'refs/heads/{name}'
        if rev(src, truth):
            git(path, 'fetch', '-q', '--no-tags', src, f'+{truth}:refs/remotes/{ctx.remote}/{name}')
    code, _out, err = captured([sys.executable, '-I', '-B', ctx.profile.program('git_flow'), 'check-merge', '--repo',
                                path, '--remote', ctx.remote, branch, target])  # fmt: skip
    if code != 0:
        why = (err.strip().splitlines() or ['the merge lock refused it'])[-1]
        refuse(f'refused: {why.removeprefix("refused: ")}; nothing changed')


def has_paths(ctx, work):
    """Whether a work has paths open (a release path left out), read with workbranch status."""
    code, out, _err = captured(ctx.workbranch('status', work, '--json'))
    try:
        return code == 0 and any(not item.get('release') for item in json.loads(out))
    except (ValueError, AttributeError, TypeError):
        return False


def fix_paths(ctx, work):
    """The fix of a work: (its branch, its target, [(path entry, repository)]), each path on the same fix-qa/<slug> or
    fix-main/<slug> branch, its base the branch it fixes; the repository is the path's source (the repositories given)
    or the root. Refused otherwise."""
    code, out, err = captured(ctx.workbranch('status', work, '--json'))
    if code != 0:
        sys.stderr.write(err)
        raise Exit(code)
    try:
        entries = [item for item in json.loads(out) if not item.get('release')]
    except (ValueError, AttributeError):
        entries = []
    recorded = None if entries else recorded_fix(ctx, work)
    if recorded:
        return recorded
    if not entries:
        refuse(f'no fix in {work}: open it first ({ctx.command} open fix-qa/<slug> or fix-main/<slug> --work {work})')
    chain = ctx.publication['flow']['branches']
    branch, target = entries[0].get('branch') or '', entries[0].get('base') or ''
    for item in entries:
        if item.get('branch') != branch:
            refuse(f'the fix of {work} is {branch}, and {ctx.shown(item["path"])} is on {item.get("branch")}: one fix '
                   'per work, on one branch')  # fmt: skip
    if target not in chain[1:] or not branch.startswith(f'fix-{target}/'):
        refuse(f'{work} is on {branch or "no branch"}, not on a fix of qa or main (fix-qa/<slug>, fix-main/<slug>): '
               'bugfix publishes only those')  # fmt: skip
    found = []
    for item in entries:
        if ctx.by == 'session':
            found.append((item, ctx.root))
            continue
        name = f'{work}/{os.path.basename(item["path"])}' if len(entries) > 1 else work
        code, out, err = captured(ctx.workbranch('record', name, 'source'))
        values = dict(line.split('=', 1) for line in out.splitlines() if '=' in line)
        if code != 0 or not values.get('source'):
            sys.stderr.write(err)
            refuse(f'the repository of {ctx.shown(item["path"])} is not in its record (source)')
        found.append((item, os.path.realpath(ctx.profile.path(values['source']))))
    return branch, target, found


def recorded_fix(ctx, work):
    """The fix of a work with no path that a record names (the way down an adoption left pending, lib/fix_record.py),
    once published (what it decided holds its commit, and its log the pushed step of it): (its branch, its target,
    [(an entry, repository)]), else None. The entry's path is where a path of the repository would be, never there."""
    found = fix_record.read(ctx.profile.path(ctx.publication['locks']), work)
    if not found or found[2] not in ctx.publication['flow']['branches'][1:]:
        return None
    path, branch, target = found
    src = os.path.realpath(ctx.profile.path(path))
    commit, run = fix_state(ctx, src, work).get('commit'), f'fix {target}'

    def published(entry):
        """Whether a log entry is the push of the fix's commit."""
        return (entry.get('run'), entry.get('sha')) == (run, commit)

    if not commit or not logged(fix_log(ctx, src, work), 'pushed', published):
        return None
    entry = {'path': os.path.join(ctx.profile.works, work, os.path.basename(ctx.lock_dir(src))), 'branch': branch,
             'base': target, 'record': True}  # fmt: skip
    return branch, target, [(entry, src)]


def fix_state_file(ctx, src, work):
    """The file of what a fix decided for a repository: <lock folder>/bugfix-<work>.json."""
    return os.path.join(ctx.lock_dir(src), f'bugfix-{work}.json')


def fix_state(ctx, src, work):
    """What a fix decided for a repository ({} when nothing yet)."""
    try:
        with open(fix_state_file(ctx, src, work), encoding='utf-8') as handle:
            found = json.load(handle)
    except (OSError, ValueError):
        return {}
    return found if isinstance(found, dict) else {}


def fix_keep(ctx, src, work, **values):
    """Adds values to what a fix decided for a repository."""
    state = {**fix_state(ctx, src, work), **values}
    os.makedirs(ctx.lock_dir(src), exist_ok=True)
    with open(fix_state_file(ctx, src, work), 'w', encoding='utf-8') as handle:
        json.dump(state, handle, indent=2, sort_keys=True)
        handle.write('\n')


def fix_log(ctx, src, work):
    """The log of the fix of a work in a repository."""
    return os.path.join(ctx.lock_dir(src), f'bugfix-{work}.log')


def fix_order(ctx, repos):
    """The repositories of a fix in the order they are published (the version program's fix-order, by "program"); the
    root alone as it is."""
    if ctx.by == 'session' or len(repos) < 2:
        return repos
    by_path = {ctx.shown(src): (item, src) for item, src in repos}
    code, out, err = captured(ctx.version('fix-order', *by_path))
    sys.stderr.write(err)
    if code != 0:
        raise Exit(code)
    return [by_path[line] for line in out.splitlines() if line in by_path]


def fix_clone_ready(ctx, item, verb):
    """The commit of a fix path's HEAD, refused when the path has files not committed or commits not pushed."""
    path = item['path']
    if item.get('uncommitted'):
        refuse(f'{ctx.shown(path)} has files not committed: commit them first; nothing {verb}')
    if item.get('not_pushed'):
        work = os.path.basename(os.path.dirname(path))
        refuse(f'{ctx.shown(path)} has commits not pushed: {ctx.command} push {work} first; nothing {verb}')
    return rev(path, 'HEAD')


def fix_tags(ctx, src, work):
    """The tags the fix published in a repository, from what it decided."""
    state = fix_state(ctx, src, work)
    return state.get('tags') or ([state['tag']] if state.get('tag') else [])
