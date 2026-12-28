"""down_paths: the paths of a way down: the step a publication stopped at (a conflict), the steps the remote still
waits for, the open paths of a work's way down (the works <work>-to-<lower>, on fix-<upper>-<sha12>/<slug>), a path
opened with the merge of its step started and its analysis package written, and the proof of a step resolved in its
path (prove <path work>[/<name>] <sha>).

Use alone, with the folder lib/ on sys.path; ctx is a release_context.CallContext (or release.Context):

    import down_paths

    waiting = down_paths.waiting_steps(ctx, src)  # [(upper, lower)], from the top
    paths = down_paths.way_down_paths(ctx, '2026-12-22-login')  # [(lower, status entry)]
    step = down_paths.conflict_in(lines, src)  # (lower, upper, sha, files), or None
"""

import json
import os
import re
import shutil
import sys

from fix_migration import migration_point
from fix_work import fix_clone_ready, fix_keep, fix_log, fix_paths, fix_state
from release_basics import captured, fetch, git, refuse, remote_tip, rev, shows
from release_context import lock_folder
from release_plans import plan_program, write_plan
from release_programs import fix_merge_config, merge_config

CONFLICT = re.compile(r'^pending: (\S+) cannot take (\S+) \(([0-9a-f]+)\) without a person: conflict in (.+)$')


CARRIED = re.compile(r'^ +git -C .* merge ([0-9a-f]{40})\b')


WAITING = re.compile(r'^pending: (\S+) holds \d+ commits? (\S+) lacks$')


DOWN_BRANCH = re.compile(r'^fix-([a-z]+)-([0-9a-f]{12})/([a-z0-9]+(?:-[a-z0-9]+)*)$')


PRODUCTION = re.compile(r'^\d{4}-\d{2}-\d{2}-promote-main$')


PATH_WORK = re.compile(r'^\d{4}-\d{2}-\d{2}-[a-z0-9-]+-to-[a-z0-9]+$')


def status_of(ctx, work):
    """The status entries of a work (workbranch status --json); none when it is not there."""
    code, out, _err = captured(ctx.workbranch('status', work, '--json'))
    try:
        found = json.loads(out) if code == 0 else []
    except ValueError:
        found = []
    return found if isinstance(found, list) else []


def conflict_in(lines, src):
    """The step a way down stopped at, read from publication's lines: (lower, upper, sha, files), or None."""
    found = sha = None
    for line in lines:
        found = CONFLICT.match(line) or found
        carried = CARRIED.match(line)
        sha = carried.group(1) if carried else sha
    if not found:
        return None
    return found.group(1), found.group(2), sha or rev(src, found.group(3)), found.group(4).split(', ')


def waiting_steps(ctx, src):
    """The steps of the way down the remote still waits for, from the top: [(upper, lower)] (publication status)."""
    code, out, err = captured(ctx.pub('status', src, '--flow', ctx.flow(src)))
    if code != 0:
        sys.stderr.write(err)
        refuse(f'the way down of {ctx.shown(src)} cannot be read (above); nothing moved')
    return [found.groups() for found in map(WAITING.match, out.splitlines()) if found]


def way_down_paths(ctx, work, item=None):
    """The open paths of a work's way down, [(lower, status entry)] from the top of the chain: the works
    <work>-to-<lower>, each path on the branch of a way down; with item, the one of that repository (its folder)."""
    chain = ctx.publication['flow']['branches']
    found = []
    for lower in reversed(chain[:-1]):
        for entry in status_of(ctx, f'{work}-to-{lower}'):
            if not DOWN_BRANCH.match(entry.get('branch') or ''):
                continue
            if item is None or os.path.basename(entry['path']) == os.path.basename(item['path']):
                found.append((lower, entry))
    return found


def path_entry(ctx, given):
    """The status entry of a way-down path named <work>[/<name>], or None when it names none."""
    work, _, name = given.partition('/')
    if not PATH_WORK.match(work):
        return None
    found = [entry for entry in status_of(ctx, work) if DOWN_BRANCH.match(entry.get('branch') or '')
             and (not name or os.path.basename(entry['path']) == name)]  # fmt: skip
    return found[0] if len(found) == 1 else None


def path_name(entry):
    """How a way-down path is named: <its work>/<its folder>."""
    return f'{os.path.basename(os.path.dirname(entry["path"]))}/{os.path.basename(entry["path"])}'


def source_of(ctx, work, entry):
    """The repository a path of the way down of a work came from: the root, or the repository of the fix (or of the
    production) whose path has the same folder name."""
    if ctx.by == 'session':
        return ctx.root
    _branch, _target, repos = fix_paths(ctx, work)
    found = [src for item, src in repos if os.path.basename(item['path']) == os.path.basename(entry['path'])]
    if len(found) != 1:
        refuse(f'the repository of {ctx.shown(entry["path"])} is not among the paths of {work}')
    return found[0]


def bring(src, path, commit):
    """Brings a path's commit into its repository (a local fetch); refused when it cannot."""
    if rev(src, commit):
        return
    done = git(src, 'fetch', '-q', '--no-tags', path, 'HEAD')
    if done.returncode != 0 or not rev(src, commit):
        refuse(f'the commit {commit[:12]} could not be brought from {path}: {done.stderr.strip()}')


def close_slug(entry):
    """The slug of the way-down path of a production's close: close-<its first version, dots as dashes>."""
    first = ((entry.get('tags') or '').split() or ['0.0.0'])[0]
    return 'close-' + re.sub(r'[^0-9]+', '-', first).strip('-')


def package_folder(ctx, work, lower, src):
    """Where the analysis package of a step goes: way-down/<work>/<lower>/ beside the works folder, with the key of the
    repository between them where the version is by program (way-down/<work>/<key>/<lower>/: several repositories)."""
    key = [os.path.basename(lock_folder(ctx.profile, src))] if ctx.by == 'program' else []
    return os.path.join(os.path.dirname(os.path.normpath(ctx.profile.works)), 'way-down', work, *key, lower)


def write_package(ctx, repo, upper, lower, work, src=None):
    """The analysis package of a step (the profile's fix.package: --repo, --upper, --lower, --out), written anew in the
    folder of src (the repository; repo when not given); returns it, or None (said) when the profile names none or it
    could not be made."""
    words = (ctx.publication.get('fix') or {}).get('package')
    low = remote_tip(repo, ctx.remote, lower)
    if not words or not low:
        return None
    folder = package_folder(ctx, work, lower, src or repo)
    shutil.rmtree(folder, ignore_errors=True)
    code, _out, err = captured([*ctx.profile.argv(words), '--repo', repo, '--upper', upper, '--lower', low, '--out',
                                folder])  # fmt: skip
    if code != 0:
        first = (err.strip().splitlines() or ['no output'])[0]
        print(f'attention: the analysis package of the way down into {lower} could not be made: {first}',
              file=sys.stderr)  # fmt: skip
        return None
    return folder


def start_merge(ctx, src, path, upper, sha, lower, production):
    """The merge of the step started in its path, by the merge drivers of the way down; returns the files in
    conflict (said by open_path once the migration record of the step had its say)."""
    config, attributes = (merge_config(ctx, src), None) if production else fix_merge_config(ctx, src)
    options = [*(['-c', f'include.path={config}'] if config else []),
               *(['-c', f'core.attributesFile={attributes}'] if attributes else [])]  # fmt: skip
    done = git(path, *options, 'merge', '--no-ff', '--no-commit', sha)
    conflicts = git(path, 'diff', '--name-only', '--diff-filter=U').stdout.split()
    if done.returncode != 0 and not conflicts:
        refuse(f'the merge of {sha[:12]} could not start in {ctx.shown(path)}: {done.stderr.strip()}')
    return conflicts


def open_path(ctx, src, work, step, slug, production=False, repos=(), branch=''):
    """The path of a step of a way down that waits for a person: fix-<upper>-<sha12>/<slug> opened by workbranch
    (--by flow), the merge of the step started there with its drivers, its conflicts said, the analysis package
    written; for a fix, the migration record of the step (its guide, the files it keeps as the branch below has them,
    the merge committed when nothing is left to the person). Prints the next line; returns 1."""
    lower, upper, sha, _files = step
    chain = ctx.publication['flow'].get('branches') or []
    above = chain[chain.index(lower) + 1] if lower in chain[:-1] else upper
    # The path is named by the branch right above the one it goes into (the way down takes each step from there), as
    # the close of a production carries main through qa into developer.
    name = f'fix-{above}-{sha[:12]}/{slug}'
    code = shows(ctx.workbranch('open', name, '--by', 'flow', '--fix', work,
                                *(['--repo', src] if ctx.by == 'program' else [])))  # fmt: skip
    if code != 0:
        refuse(f'the path of the way down into {lower} could not be opened (above); nothing moved', code)
    found = [entry for low, entry in way_down_paths(ctx, work) if low == lower and entry.get('branch') == name]
    if not found:
        refuse(f'the path of the way down into {lower} is not in the work {work}-to-{lower} after its open')
    path = found[0]['path']
    start_merge(ctx, src, path, upper, sha, lower, production)
    mode = None if production else migration_point(ctx, 'step', work, repos, branch, lower, path)
    folder = write_package(ctx, path, sha, lower, work, src)
    left = git(path, 'diff', '--name-only', '--diff-filter=U').stdout.split()
    for name in left:
        print(f'conflict: {name}')
    if mode in ('already-fixed', 'mixed') and not left:
        # The records of the step the migration program left in the path (its outcomes) go with the merge commit.
        git(path, 'add', '-u')
        done = git(path, 'commit', '-q', '--no-edit')
        if done.returncode != 0:
            refuse(f'the merge of the way down could not be committed in {ctx.shown(path)}: {done.stderr.strip()}')
        print(f'merged: {upper} {sha[:12]} into {name}, the migration record of the step into {lower} applied')
    test = ' --test <the build and the tests execute-before-commit.sh names>' if ctx.by == 'program' else ''
    again = f'{ctx.command} promote main {work} HEAD' if production else f'{ctx.command} bugfix down {work}'
    person = bool(left or mode == 'adapt' or rev(path, 'MERGE_HEAD'))
    package = f'; the analysis package in {ctx.shown(folder)}/' if folder else ''
    start, commit = ('adapt each file in', 'git add, git commit; ') if person else ('the merge is committed in', '')
    print(f'next: {start} {ctx.shown(path)} (the fix kept, the newer work of {lower} kept, a version never lowered'
          f'{package}), {commit}then {ctx.command} prove {path_name(found[0])} <its sha>{test}, and {again} publishes '
          'it')  # fmt: skip
    print(f'waiting: the way down into {lower} waits in its path')
    return 1


def stopped_down(ctx, src, work, lines, code, slug, production=False, repos=(), branch=''):
    """After a way down that stopped: the path of the step a conflict left, else the exit as it is."""
    step = conflict_in(lines, src)
    if step is None:
        return code
    return open_path(ctx, src, work, step, slug, production, repos, branch)


def path_plan(ctx, src, work, entry):
    """The plan of the proof of a way-down path: the profile's plan program (down-main of a production, down-fix of a
    fix) where the version is by session, else the plan its prove recorded; None when there is none yet."""
    if ctx.by == 'session':
        return plan_program(ctx, 'down-main' if PRODUCTION.match(work) else 'down-fix')
    return (fix_state(ctx, src, work).get('paths') or {}).get(path_name(entry))


def path_prove(ctx, given, sha, command):
    """prove <path work>[/<name>] <sha> [--test <command>]: the proof of a step of a way down resolved in its path,
    its plan (path_plan; by "program", the plan file of the command, recorded for the publication) run on the path's
    commit against the remote's tip of the branch the step goes into, logged in the fix's log."""
    entry = path_entry(ctx, given)
    lower = entry.get('base') or ''
    work = path_name(entry).partition('/')[0].removesuffix(f'-to-{lower}')
    if entry.get('merging'):
        refuse(f'the way down into {lower} in {ctx.shown(entry["path"])} is not committed yet: adapt each file, git '
               'add, git commit there first; nothing proven')  # fmt: skip
    head = fix_clone_ready(ctx, entry, 'proven')
    if rev(entry['path'], sha) != head:
        refuse(f'HEAD of {path_name(entry)} is {head[:12]}, not {sha[:12]}: name its commit; nothing proven')
    src = source_of(ctx, work, entry)
    fetch(src, ctx.remote, tags=False)
    bring(src, entry['path'], head)
    folder = ctx.lock_dir(src)
    os.makedirs(folder, exist_ok=True)
    plan = write_plan(folder, command) if ctx.by == 'program' else path_plan(ctx, src, work, entry)
    words = ['prove', src, '--flow', ctx.flow(src), '--plan', plan, '--commit', head, '--base',
             remote_tip(src, ctx.remote, lower)]  # fmt: skip
    if ctx.dry_run:
        return shows(ctx.pub(*words, '--dry-run'))
    log = ctx.log(src, 'main') if PRODUCTION.match(work) else fix_log(ctx, src, work)
    code = shows(ctx.pub(*words, *ctx.lock_words(folder), '--log',
                         log))  # fmt: skip
    if code == 0 and ctx.by == 'program':
        paths = fix_state(ctx, src, work).get('paths') or {}
        fix_keep(ctx, src, work, paths={**paths, path_name(entry): plan})
    return code
