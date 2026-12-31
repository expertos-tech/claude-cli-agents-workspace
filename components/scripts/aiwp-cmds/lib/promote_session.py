"""promote_session: the promotions where the version is by "session" (the root, a release path completed by the
session): the release path of the version commit after every refusal (promote qa|main --open), its proof (prove
<work> <sha>), and its publication with its tags (promote qa|main <work> <sha>; main with the close of the cycle in the
same push and a way down that stops opened in its path), then its closing check.

Use alone, with the folder lib/ on sys.path; ctx is release.Context (the open and the publication take the lock of the
root):

    import promote_session

    entry = promote_session.release_entry(ctx, '2026-12-22-promote-qa', 'qa')  # its workbranch status entry
    code = promote_session.session_prove(ctx, '2026-12-22-promote-qa', 'HEAD')
"""

import json
import os
import sys

from down_paths import close_slug, conflict_in, stopped_down, waiting_steps, way_down_paths
from down_steps import run_down
from github_release import releases
from release_basics import TIMEOUT, Exit, captured, fetch, git, refuse, remote_tip, rev, shows, today
from release_closing import session_closing
from release_fix import changelog_entries, data_root_untouched, route
from release_log import version_under
from release_plans import plan_commands, plan_program, version_lines
from release_programs import documents, merge_config
from release_steps import NO_PROOF, index_in, left_pending, publish_step


def release_entry(ctx, work, target=None):
    """The status of a work's release path (workbranch status --json); refused when the work has none, or (target
    given) when it is the release path of another target."""
    code, out, err = captured(ctx.workbranch('status', work, '--json'))
    if code != 0:
        sys.stderr.write(err)
        raise Exit(code)
    try:
        entries = [item for item in json.loads(out) if item.get('release')]
    except (ValueError, AttributeError):
        entries = []
    if len(entries) != 1 or (target is not None and entries[0].get('flow') != target):
        refuse(f'{work} is no promotion to {target or "qa or main"} ({ctx.command} promote {target or "qa"} '
               '--open makes one)')  # fmt: skip
    return entries[0]


def session_open(ctx, argv, target):
    """promote qa|main --open: the release path of the version commit, after every refusal."""
    root = ctx.root
    ctx.orders('promote', target)
    code = ctx.under_locks([root], f'promote {target}', argv)
    if code is not None:
        return code
    done = git(root, 'fetch', '-q', '--tags', ctx.remote, timeout=TIMEOUT)
    if done.returncode != 0:
        refuse('could not fetch the remote at the root; nothing was created')
    code, out, err = captured(ctx.pub('status', root, '--flow', ctx.flow(root)))
    if code != 0:
        sys.stderr.write(err)
        refuse(f'{ctx.remote} has no qa, or cannot be read (above): this repository has not adopted the git flow yet; '
               'nothing was created')  # fmt: skip
    join = ''
    if target == 'qa':
        if 'way down: pending' in out.splitlines():
            sys.stdout.write(''.join(f'{line}\n' for line in out.splitlines() if line.startswith('pending: ')))
            refuse('a way down is pending (above): qa holds what developer lacks; nothing was created')
        start, qa = remote_tip(root, ctx.remote, 'developer'), remote_tip(root, ctx.remote, 'qa')
        if start == qa:
            refuse('nothing to promote: qa is developer; nothing was created')
        code, out, err = captured(ctx.version('plan', 'qa', '--repo', root, '--start', start))
        sys.stderr.write(err)
        if code != 0:
            raise Exit(code)
        tags = version_lines(out).get('tags', '')
    else:
        code, out, err = captured(ctx.version('plan', 'main', '--repo', root))
        sys.stderr.write(err)
        if code != 0:
            raise Exit(code)
        found = version_lines(out)
        start, tags, join = found.get('start', ''), found.get('tags', ''), found.get('join', '-')
        join = '' if join == '-' else join
        if not start:
            refuse('the version program gave no candidate; nothing was created')
    if not tags:
        refuse('the version program gave no tags; nothing was created')
    day = today(ctx.clock)
    work = f'{day}-promote-{target}'
    if ctx.dry_run:
        at = 'developer' if target == 'qa' else 'the candidate'
        print(f'dry run: would open the release path {work} at {at} {start[:12]} for {tags}')
        return 0
    code, out, err = captured(ctx.workbranch('open', '--release', target, '--at', start, '--work', work, '--set',
                                             f'tag={tags}'))  # fmt: skip
    sys.stdout.write(out)
    sys.stderr.write(err)
    if code != 0:
        raise Exit(code)
    path = next((line.split(' at ', 1)[1].strip() for line in out.splitlines()
                 if line.startswith(f'opened: a release path for {target} at ')), '')  # fmt: skip
    if not path:
        refuse(f'the release path of {work} could not be told from the output of open (above)')

    def abandon(text):
        """Discards the release path and refuses."""
        captured(ctx.workbranch('discard', work))
        refuse(f'{text}; nothing was created')

    words = ['write', target, '--repo', root, '--path', path, '--start', start, '--tags', tags, '--date', day]
    code = shows(ctx.version(*words, *(['--join', join] if join else [])))
    if code != 0:
        abandon('the version files could not be written (above)')
    name = os.path.basename(path)
    code = (
        shows(ctx.workbranch('release', target, '--at', f'{name}={start}', '--stage', path))
        if index_in(ctx, path)
        else 0
    )
    if code not in (0, 3):
        abandon(f'the requests that reached {target} could not be moved (above)')
    print(f'proof: {ctx.command} prove {work} <sha>: the plan of the profile for {target} on the version commit')
    print(f'next: the rest of the version commit in the path, then one commit "chore(release): {tags}"; then '
          f'{ctx.command} prove {work} <sha> and {ctx.command} promote {target} {work} <sha>, <sha> that '
          'commit')  # fmt: skip
    print(f'path: {ctx.shown(path)}')
    return 0


def session_commit(ctx, work, sha, verb, target=None):
    """(the release path's entry, the commit) of a work whose release path holds sha at HEAD: the version commit, or
    the last of the fixes made on it."""
    entry = release_entry(ctx, work, target)
    if entry.get('uncommitted'):
        refuse(f'the release path has files not committed: commit them in "chore(release): {entry.get("tags")}" '
               f'first; nothing {verb}')  # fmt: skip
    head, commit = rev(entry['path'], 'HEAD'), rev(entry['path'], sha)
    if not commit or commit != head:
        refuse(
            f'HEAD of the release path is {head[:12]}, not {sha[:12]}, the commit the checks judged: name the '
            f'version commit, or prove HEAD and run them again on it; nothing {verb}'
        )
    return entry, commit


def session_fixes(ctx, entry, commit, target, verb):
    """The version commit under the commit of a release path, the fixes made on it checked: nothing of the data root,
    and the entry of each in every changelog the version program names for what they change (refused by it when they
    change what the promotion gives no version)."""
    path = entry['path']
    made = version_under(path, commit)
    if made == commit:
        return made
    data_root_untouched(ctx, path, made, commit, verb)
    code, out, err = captured(ctx.version('fixes', target, '--path', path, '--start', made, '--tags',
                                          entry.get('tags') or ''))  # fmt: skip
    if code != 0:
        sys.stderr.write(err)
        refuse(f'the fixes on the version commit {made[:12]} cannot be published (above); nothing {verb}')
    changelog_entries(path, [line.partition('=')[2] for line in out.splitlines() if line.startswith('changelog=')],
                      made, commit, verb)  # fmt: skip
    return made


def to_root(ctx, entry, commit):
    """Brings the release path's commit into the root (a local fetch); refused when it cannot."""
    root = ctx.root
    if rev(root, commit):
        return
    done = git(root, 'fetch', '-q', '--no-tags', entry['path'], 'HEAD')
    if done.returncode != 0 or not rev(root, commit):
        refuse(f'the commit {commit[:12]} could not be brought to the root: {done.stderr.strip()}')


def session_prove(ctx, work, sha):
    """prove <work> <sha>: the plan of the release path's target on its commit, against the remote's tip of it."""
    entry, commit = session_commit(ctx, work, sha, 'proven')
    target = entry.get('flow') or 'qa'
    session_fixes(ctx, entry, commit, target, 'proven')
    root = ctx.root
    fetch(root, ctx.remote, tags=False)
    to_root(ctx, entry, commit)
    base = remote_tip(root, ctx.remote, target)
    folder = ctx.lock_dir(root)
    os.makedirs(folder, exist_ok=True)
    words = ['prove', root, '--flow', ctx.flow(root), '--plan', plan_program(ctx, target), '--commit', commit,
             '--base', base]  # fmt: skip
    if ctx.dry_run:
        return shows(ctx.pub(*words, '--dry-run'))
    code = shows(ctx.pub(*words, *ctx.lock_words(folder), '--log', ctx.log(root, target)))
    if code != 0:
        print(f'error: the proof of {commit[:12]} did not pass; nothing moved on {target}: {route(ctx, target, work)}',
              file=sys.stderr)  # fmt: skip
    return code


def candidate_of(root, commit):
    """The candidate a version commit of main is built on: its parent, or the second parent of a join of main and the
    candidate (the version program makes it so, with the candidate's tree)."""
    parent = rev(root, f'{commit}^')
    two = git(root, 'rev-list', '--parents', '-n', '1', parent).stdout.split()[1:] if parent else []
    if len(two) == 2 and rev(root, f'{parent}^{{tree}}') == rev(root, f'{two[1]}^{{tree}}'):
        return two[1]
    return parent


def session_publish(ctx, argv, target, work, sha):
    """promote qa|main <work> <sha>: the version commit's requests checked, main its candidate and its documents too,
    then the publication (main: with the close of the cycle in its same push)."""
    root = ctx.root
    ctx.orders('promote', target)
    code = ctx.under_locks([root], f'promote {target}', argv)
    if code is not None:
        return code
    entry, commit = session_commit(ctx, work, sha, 'moved', target)
    if target == 'main' and not ctx.dry_run:
        fetch(root, ctx.remote)
        for lower, path in way_down_paths(ctx, work):
            if lower in {low for _upper, low in waiting_steps(ctx, root)}:
                code, lines = run_down(ctx, root, work, [], (lower, path), False, production=True)
                if code != 0:
                    return stopped_down(ctx, root, work, lines, code, close_slug(entry), production=True)
    made = session_fixes(ctx, entry, commit, target, 'moved')
    parent = candidate_of(entry['path'], made) if target == 'main' else rev(entry['path'], f'{made}^')
    name = os.path.basename(entry['path'])
    code = shows(ctx.workbranch('release', target, '--at', f'{name}={parent}', '--check', made, '--stage',
                                entry['path'])) if index_in(ctx, entry['path']) else 0  # fmt: skip
    if code != 0:
        refuse(
            'the version commit moves its requests otherwise than the promotion does (above): make it again '
            f'({ctx.command} close {work} --discard, then {ctx.command} promote {target} --open); nothing moved'
        )
    tags = (entry.get('tags') or '').split()
    words = ['promote', root, '--flow', ctx.flow(root), '--plan', plan_program(ctx, target), '--to', target,
             '--ref', commit, '--from', entry['path'], *[w for tag in tags for w in ('--tag', tag)],
             '--log', ctx.log(root, target)]  # fmt: skip
    if not ctx.dry_run:
        to_root(ctx, entry, commit)
        code, out, err = captured(ctx.pub(*words, '--dry-run'))
        if code != 0 and NO_PROOF.search(out + err):
            for line in plan_commands(plan_program(ctx, target), f'{ctx.remote}/{target}'):
                print(f'plan: {line}')
            refuse(f'no recorded passing proof of {commit[:12]} for the command(s) of its plan above: run each '
                   f'({ctx.command} prove {work} {commit[:12]}), then this again; nothing moved')  # fmt: skip
    if target == 'main':
        fetch(root, ctx.remote)
        to_root(ctx, entry, commit)
        code, out, err = captured(ctx.version('candidate', 'main', '--repo', root))
        found = version_lines(out.replace(' ', '\n'))
        if code != 0 or found.get('start') != parent:
            sys.stderr.write(err)
            refuse(f'the newest candidate of qa is {found.get("rc") or "none"}, not the one the production opened on '
                   f'({parent[:12]}): open the production again; nothing moved')  # fmt: skip
        main = remote_tip(root, ctx.remote, 'main')
        if main != commit and not documents(ctx, root, main, commit):
            refuse('the documents of the production have findings (above); nothing moved on main and nothing is '
                   f'tagged: {route(ctx, target, work)}')  # fmt: skip
        config = merge_config(ctx, root)
        words += ['--close', *(['--merge-config', config] if config else [])]
    words += ctx.pull_request(root, target)
    if ctx.dry_run:
        return shows(ctx.pub(*words, '--dry-run'))
    lines = []
    code, pending = publish_step(ctx, ctx.pub(*words, '--follow-local'), target, True, what=' '.join(tags),
                                 seen=lines)  # fmt: skip
    if code == 0 and not pending:
        print(f'promotion done: {" ".join(tags)} at {commit[:12]} ({work})')
        if target == 'main':
            releases(ctx, [(work, root, ' '.join(tags))])
        session_closing(ctx, work, target, ' '.join(tags), commit)
    elif code == 0:
        return left_pending(f'promotion to {target}')
    elif target == 'main' and conflict_in(lines, root):
        return stopped_down(ctx, root, work, lines, code, close_slug(entry), production=True)
    return code
