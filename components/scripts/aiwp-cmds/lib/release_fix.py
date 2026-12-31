"""release_fix: the fixes made inside a promotion, on its version commit, by the person's decision: the release path
where they are committed (a repository given: opened at its version commit by promote qa|main --fix <repo>; the root:
the release path of the promotion itself), what a chain of fixes must hold (a version commit under it, nothing of the
requests' data root, an entry in each changelog it touches), and which commit of a repository a promotion publishes.

Use alone, with the folder lib/ on sys.path; ctx is a release_context.CallContext (or release.Context):

    import release_fix

    made = release_fix.version_under(src, sha)  # the version commit under sha, or sha itself
    release_fix.fix_open(ctx, 'qa', 'projects/billing-api')  # its release path at the version commit; prints it
    path, commit = release_fix.fix_ready(ctx, '2026-12-22-promote-qa-billing-api', 'HEAD')  # checked, then logged
"""

import glob
import json
import os
import re
import sys

from release_basics import captured, git, refuse, remote_tip, rev, shows, today
from release_log import newest_version, version_under

# isort: split
# The package publication: release_log put its folder on the path.
from publication.common import Refused, Usage
from publication.version_commit import require_entries

# The work of the release path of one repository given: <date>-promote-<target>-<repository>.
FIX_WORK = re.compile(r'^\d{4}-\d{2}-\d{2}-promote-(qa|main)-[a-z0-9]')


def route(ctx, target, *items):
    """What the person decides when a promotion finds a defect before its publication, said after each refusal; items,
    the work of the root's release path, or the repositories with a finding, each fixed in its own."""
    item = items[0] if len(items) == 1 else '<repo>'
    if ctx.by == 'session':
        path, cancel = f'commit the fix in the release path of {item}', f'{ctx.command} close {item} --discard'
    else:
        path = f'{ctx.command} promote {target} --fix {item} opens the release path where the fix is committed'
        cancel = 'leave it unpublished (nothing moved)'
    return f'the person decides: fix it in the promotion ({path}, then prove its last commit), or cancel it ({cancel})'


def changelog_entries(path, changelogs, made, commit, verb):
    """Refuses fixes with no entry of their own in the version released by each of the changelogs; fixes that change
    nothing but changelogs (an entry corrected) need none."""
    changed = git(path, 'diff', '--name-only', made, commit).stdout.split()
    if all(os.path.basename(name) == 'CHANGELOG.md' or name in changelogs for name in changed):
        return
    for changelog in changelogs:
        try:
            require_entries(path, changelog, made, commit)
        except (Refused, Usage) as error:
            refuse(f'{error}; nothing {verb}')


def data_root_untouched(ctx, path, made, commit, verb):
    """Refuses fixes that change the requests' data root, where it lives in the work: only the version commit moves
    them."""
    data = ctx.profile.data.get('data_root') or {}
    if data.get('in') != 'work':
        return
    changed = git(path, 'diff', '--name-only', made, commit, '--', f':(top){data["path"]}').stdout.split('\n')
    if changed[0]:
        refuse(f'a fix of a promotion changes nothing of {data["path"]}/, which only its version commit moves: '
               f'{", ".join(filter(None, changed))}; nothing {verb}')  # fmt: skip


def slug(path):
    """The name of a repository in the name of a work."""
    return re.sub(r'[^a-z0-9]+', '-', path.removeprefix('projects/').lower()).strip('-')


def spent(ctx, target, path, entry):
    """Whether a release path is of a version published already: its last commit is on a branch of the remote (the
    target, or one below it, where a squash merge into a protected target leaves it only), and its
    version commit is not the newest one the log of the repository holds. It waits only for its close."""
    src = os.path.realpath(ctx.profile.path(path))
    head = rev(entry['path'], 'HEAD')
    tips = [remote_tip(src, ctx.remote, name) for name in ('main', 'qa', 'developer')]
    last = newest_version(ctx.log(src, target))
    held = any(tip and git(src, 'merge-base', '--is-ancestor', head, tip).returncode == 0 for tip in tips)
    if last is None or not held:
        return False
    return version_under(src, head) != version_under(src, last['sha'])


def fix_entry(ctx, target, path, opening=False):
    """The status entry of the release path open for the fixes of a repository in the promotion to target, or None;
    one left open by a version published already is not it. opening: the one just opened, still at the commit its
    version commit was made on, which a branch of the remote holds."""
    pattern = os.path.join(glob.escape(ctx.profile.works), f'????-??-??-promote-{target}-{slug(path)}')
    for folder in sorted(glob.glob(pattern), reverse=True):
        code, out, err = captured(ctx.workbranch('status', os.path.basename(folder), '--json'))
        if code != 0:
            sys.stderr.write(err)
            refuse(f'the release path {ctx.shown(folder)} cannot be read (above); nothing moved')
        entries = [item for item in json.loads(out) if item.get('release')]
        if entries and (opening or not spent(ctx, target, path, entries[0])):
            return entries[0]
    return None


def on_version(ctx, target, path, entry, made):
    """Refuses a release path whose commits are not on made, the version commit of this promotion (developer or the
    candidate moved since it was opened, so --open made another): its fix is made again on the new one."""
    if made and git(entry['path'], 'merge-base', '--is-ancestor', made, 'HEAD').returncode == 0:
        return
    work = os.path.basename(os.path.dirname(entry['path']))
    refuse(f'the release path {work} of {path} is on an earlier version commit, not on {made[:12]}, the one of this '
           f'promotion: {ctx.command} close {work} --discard, then {ctx.command} promote {target} --fix {path} and the '
           'fix again there; nothing moved')  # fmt: skip


def standing(ctx, src, path, target, commit):
    """The commit a promotion publishes for a repository, of the newest one its log holds: that commit, when its
    release path is open at it, or when it is the version commit alone; the version commit under it, when the release
    path of its fixes was discarded (the person cancelled them). A release path whose last commit is another one, or
    with files not committed, is refused: its fix is not proven yet."""
    entry = fix_entry(ctx, target, path)
    if entry is None:
        return version_under(src, commit)
    on_version(ctx, target, path, entry, version_under(src, commit))
    head = rev(entry['path'], 'HEAD')
    work = os.path.basename(os.path.dirname(entry['path']))
    if entry.get('uncommitted'):
        refuse(f'the release path of {path} has files not committed ({ctx.shown(entry["path"])}): commit the fix and '
               'prove it; nothing moved')  # fmt: skip
    if head != commit:
        refuse(f'the last commit of the release path of {path} ({head[:12]}) is not proven: {ctx.command} prove {work} '
               f'{head[:12]} --test <command> | --untested; nothing moved')  # fmt: skip
    return commit


def reopened_at(ctx, src, path, target, commit):
    """The commit --open goes on from, of the newest one the log holds: the commit itself, or the version commit under
    it when the release path of its fixes was discarded."""
    return commit if fix_entry(ctx, target, path) else version_under(src, commit)


def fix_open(ctx, target, path):
    """promote qa|main --fix <repo>: the release path of a repository at its version commit, where the person's fix is
    committed; one open already is said. Refused with no version commit, or with one published already."""
    ctx.orders('promote', target)
    src = os.path.realpath(ctx.profile.path(path))
    if not os.path.isdir(src) or git(src, 'rev-parse', '--git-dir').returncode != 0:
        refuse(f'repo not found: {path}')
    entry = newest_version(ctx.log(src, target))
    if entry is None or not rev(src, entry['sha']):
        refuse(f'no version commit of {path} to fix: {ctx.command} promote {target} --open makes it; nothing created')
    made, tag = version_under(src, entry['sha']), entry['target']
    for branch in ('qa', 'main') if target == 'qa' else ('main',):
        tip = remote_tip(src, ctx.remote, branch)
        if tip and git(src, 'merge-base', '--is-ancestor', made, tip).returncode == 0:
            refuse(f'{tag} of {path} is published on {branch} already: a defect found after that is a fix of {branch}; '
                   'nothing created')  # fmt: skip
    there = fix_entry(ctx, target, path)
    work = os.path.basename(os.path.dirname(there['path'])) if there else ''
    if there:
        on_version(ctx, target, path, there, made)
    if there is None:
        work = f'{today(ctx.clock)}-promote-{target}-{slug(path)}'
        if os.path.isdir(os.path.join(ctx.profile.works, work)):
            refuse(f'{work} is still open for a version published already: {ctx.command} close {work}, then this '
                   'again; nothing created')  # fmt: skip
        # The version commit is in no branch of the remote yet: the path opens at what it was built on, then takes it.
        parents = git(src, 'rev-list', '--parents', '-n', '1', f'{made}^').stdout.split()
        start = parents[2] if len(parents) == 3 and target == 'main' and joins(src, parents) else parents[0]
        code = shows(ctx.workbranch('open', '--release', target, '--at', start, '--work', work, '--repo', path, '--set',
                                    f'tag={tag}'))  # fmt: skip
        if code != 0:
            refuse(f'the release path of {path} could not be opened (above); nothing changed', code)
        if ctx.dry_run:
            return 0
        there = fix_entry(ctx, target, path, opening=True)
        if there is None or not at_version(src, there['path'], made):
            captured(ctx.workbranch('discard', work))
            refuse(f'the version commit {made[:12]} of {path} could not be taken to its release path; nothing created')
    print(f'fix: {path}: {tag}, version commit {made[:12]}, its release path {ctx.shown(there["path"])}')
    print(f'next: commit each fix there, on the version commit (never an amend), with its entry in the newest version '
          f'of its changelog; then {ctx.command} prove {work} <its last commit> --test <command> | --untested, and '
          f'the promotion again publishes it')  # fmt: skip
    print(f'cancel: {ctx.command} close {work} --discard')
    print(f'path: {ctx.shown(there["path"])}')
    return 0


def joins(src, parents):
    """Whether a commit (its parents: the commit, main, the candidate) is a join of a first production: it holds the
    candidate's tree."""
    return rev(src, f'{parents[0]}') and tree(src, parents[0]) == tree(src, parents[2])


def tree(src, name):
    """The tree of a commit."""
    return git(src, 'rev-parse', f'{name}^{{tree}}').stdout.strip()


def at_version(src, path, made):
    """Moves the HEAD of a release path just opened to a version commit only its repository holds."""
    if not rev(path, made):
        git(path, 'fetch', '-q', '--no-tags', '--upload-pack', 'git -c uploadpack.allowAnySHA1InWant=true upload-pack',
            src, made)  # fmt: skip
    return git(path, 'checkout', '-q', '--detach', made).returncode == 0


def fix_ready(ctx, work, sha):
    """prove <work> <sha> of the release path of a repository given: its fixes checked (at HEAD, all committed, on the
    version commit the log holds, in the changelog), brought to the repository and logged as what the promotion
    publishes. Returns (the repository as the root names it, the commit)."""
    code, out, err = captured(ctx.workbranch('status', work, '--json'))
    entries = [item for item in json.loads(out) if item.get('release')] if code == 0 else []
    if len(entries) != 1:
        sys.stderr.write(err)
        refuse(f'{work} is no release path of a promotion ({ctx.command} promote qa|main --fix <repo> opens one)')
    entry = entries[0]
    path, target = entry['path'], entry['flow']
    head = rev(path, 'HEAD')
    if entry.get('uncommitted'):
        refuse(f'the release path has files not committed: commit the fix in {ctx.shown(path)} first; nothing proven')
    if rev(path, sha) != head:
        refuse(f'HEAD of the release path is {head[:12]}, not {sha[:12]}: name its last commit; nothing proven')
    src = git(path, 'config', '--get', 'release.source').stdout.strip()
    if not src or not os.path.isdir(src):
        refuse(f'the repository of {ctx.shown(path)} is not in its record; nothing proven')
    log, made = ctx.log(os.path.realpath(src), target), version_under(path, head)
    last = newest_version(log)
    asked = version_under(os.path.realpath(src), last['sha']) if last else ''
    if asked:
        on_version(ctx, target, os.path.relpath(src, ctx.root), entry, asked)
    if asked != made:
        refuse(f'{head[:12]} is not fixes in one line (no merge) on the version commit of {work}; nothing proven')
    if head != made:
        changelog_entries(path, [ctx.publication['flow']['changelog']], made, head, 'proven')
    real = os.path.realpath(src)
    if not rev(real, head):
        done = git(real, 'fetch', '-q', '--no-tags', path, 'HEAD')
        if done.returncode != 0 or not rev(real, head):
            refuse(f'the commit {head[:12]} could not be brought to {src}: {done.stderr.strip()}')
    if last['sha'] != head and not ctx.dry_run:
        code, _, err = captured(ctx.pub('log', log, 'version', '--repo', real, '--run', last.get('run') or
                                        f'promote {target}', '--branch', last.get('branch') or target, '--target',
                                        last['target'], '--sha', head))  # fmt: skip
        if code != 0:
            refuse(f'the fix of {src} could not be logged: {err.strip()}')
    return os.path.relpath(src, ctx.root), head


def resumed_fixes(ctx, rows, sources):
    """The rows of the plan of qa where developer of the remote is at the fixes of a promotion of its log (its push
    stopped halfway, or is done): the plan reads a version commit alone, so its row goes on from there (push, tag or
    done), as with one."""
    for row in rows:
        src = sources.get(row['path'])
        if src is None or row['action'] not in ('promote', 'reuse'):
            continue
        tip, last = remote_tip(src, ctx.remote, 'developer'), newest_version(ctx.log(src))
        if last is None or last['sha'] != tip or version_under(src, tip) == tip:
            continue
        held, qa = rev(src, f'refs/tags/{last["target"]}'), remote_tip(src, ctx.remote, 'qa')
        if held and held != tip:
            continue
        action = 'push' if qa != tip else 'done' if held else 'tag'
        row.update(action=action, tag=last['target'], sha=tip, why='developer is at the fixes of its promotion')
    return rows
