"""fix_publication: the pieces of a fix's publication: its version (the version program's fix-plan), the proof of its
version commit, whether a repository still needs a build, whether it is published and tagged (a pull request of a
protected target merged or not), the migration point once published, the secret scan of what would leave, and the argv
of publication.py fix.

Use alone, with the folder lib/ on sys.path; ctx is a release_context.CallContext (or release.Context):

    import fix_publication

    tag, label, message = fix_publication.fix_version_line(ctx, src, sha, 'qa')
    words = fix_publication.fix_words(ctx, src, work, 'qa', commit, [tag], {tag: message}, plan, False)
    fix_publication.scan_leaving(ctx, src, commit)  # refused on a secret
"""

import os
import sys

from down_paths import waiting_steps
from fix_work import fix_keep, fix_log, fix_state, fix_tags
from release_basics import TIMEOUT, Exit, captured, git, refuse, remote_tip, rev, shows
from release_log import logged
from release_plans import write_plan
from release_programs import carried_series, down_program, fix_merge_config


def fix_version_line(ctx, src, sha, target):
    """(tag, label, message) of the fix of sha on target (the version program's fix-plan); refused when none."""
    code, out, err = captured(ctx.version('fix-plan', src, sha, target))
    sys.stderr.write(err)
    if code != 0:
        raise Exit(code)
    fields = (out.strip().split('\t') + [''] * 4)[:4]
    if not fields[0] or not fields[1]:
        refuse(f'the version program gave no version for the fix of {ctx.shown(src)}')
    return fields[0], fields[1], fields[3] or fields[0]


def fix_version_stop(ctx, src, sha, target):
    """The version of the fix of sha on target, as fix_version_line, for a read-only plan: (tag, label, message), or
    None after a line "<path>: STOP: <why>" when the version program gives none (its first line said), the plan
    going on with the next repository."""
    code, out, err = captured(ctx.version('fix-plan', src, sha, target))
    fields = (out.strip().split('\t') + [''] * 4)[:4]
    if code == 0 and fields[0] and fields[1]:
        return fields[0], fields[1], fields[3] or fields[0]
    lines = [line.strip() for line in err.splitlines() if line.strip()] or ['the version program gave no version']
    print(f'{ctx.shown(src)}: STOP: {lines[0].removeprefix("refused: ").removeprefix("error: ")}')
    return None


def fix_prove(ctx, src, work, commit, target, command, untested):
    """The proof of a fix's version commit: the plan file of the command (none: --untested), run against the remote's
    tip of the target and logged in the fix's log; its plan kept. Returns the plan."""
    folder = ctx.lock_dir(src)
    os.makedirs(folder, exist_ok=True)
    plan = write_plan(folder, None if untested else command)
    words = ['prove', src, '--flow', ctx.flow(src), '--plan', plan, '--commit', commit, '--base',
             remote_tip(src, ctx.remote, target), *(['--untested'] if untested else [])]  # fmt: skip
    if ctx.dry_run:
        code = shows(ctx.pub(*words, '--dry-run'))
    else:
        code = shows(ctx.pub(*words, *ctx.lock_words(folder), '--log',
                             fix_log(ctx, src, work)))  # fmt: skip
    if code != 0:
        refuse(f'the proof of the fix of {ctx.shown(src)} did not pass (above); nothing moved')
    if not ctx.dry_run:
        fix_keep(ctx, src, work, plan=plan, untested=untested)
    return plan


def fix_needs_build(ctx, item, src, work, target, tests, untested):
    """Whether a repository of the fix still needs its version commit and names no build, neither --test nor
    --untested (by its path or its key under projects/); a published one, or one whose path is gone (refused later,
    when its turn comes), needs none."""
    path = ctx.shown(src)
    if {path, path.removeprefix('projects/')} & ({*tests} | {*untested}) or not os.path.isdir(item['path']):
        return False
    state = fix_state(ctx, src, work)
    commit = state.get('commit') if state.get('commit') and rev(src, state['commit']) else ''
    tip = remote_tip(src, ctx.remote, target)
    if commit and tip and git(src, 'merge-base', '--is-ancestor', commit, tip).returncode == 0:
        return False
    return not commit or rev(src, f'{commit}^') != rev(item['path'], 'HEAD')


def fix_tagged(ctx, src, work, commit):
    """Whether the publication of a fix tagged its version commit: a tagged step of that commit in the fix's log (the
    publication's, --log), or each tag the fix decided on that commit here (fetched from the remote). Its target
    holding the commit is not enough: a publication one ref at a time stops after its branches, and a pull request a
    person merged leaves the tag to the publication; the same publication, run again, pushes what is left (its
    resume), as today's command pushes the tag it had not."""
    if logged(fix_log(ctx, src, work), 'tagged', lambda item: item.get('sha') == commit):
        return True
    tags = fix_tags(ctx, src, work)
    return bool(tags) and all(rev(src, f'refs/tags/{tag}') == commit for tag in tags)


def pull_request_merged(ctx, src, target, tag, commit):
    """Whether the side branch of the pull request of a protected target (publication's fix-<target>/<tag or short
    sha>) is still on the remote, its tag not there yet: the publication's resume tags what it merged (G-118)."""
    if tag and rev(src, f'refs/tags/{tag}'):
        return False
    names = [name for name in (tag, (commit or '')[:7]) if name]
    return any(rev(src, f'refs/remotes/{ctx.remote}/fix-{target}/{name}') for name in names)


def published_point(ctx, target, repos, hold):
    """The words of the migration point of a published fix: published, --held when its way down is held for a path,
    else --lower for each branch below the target its push took down when a step stopped (none at or below it; no
    branch reached: --held too)."""
    if hold:
        return 'published --held'
    waiting = {lower for _item, src in repos for _upper, lower in waiting_steps(ctx, src)}
    if not waiting:
        return 'published'
    chain, reached = ctx.publication['flow']['branches'], []
    for lower in reversed(chain[: chain.index(target)]):
        if lower in waiting:
            break
        reached.append(lower)
    if not reached:
        return 'published --held'
    return ' '.join(['published', *[word for lower in reached for word in ('--lower', lower)]])


def scan_leaving(ctx, src, commit):
    """The secret scan of the commits of a fix that would leave (commit and what it holds that the remote lacks), with
    the scanner of the profile (lib/scan_bridge.py), before its publication; refused on a secret, or when the scan
    cannot run. A profile with no secret_scan, or a repository with no remote, scans nothing."""
    remote = ctx.publication['flow'].get('remote')
    if not ctx.profile.section('secret_scan') or not remote or git(src, 'remote', 'get-url', remote).returncode != 0:
        return
    listed = git(src, 'ls-remote', remote, timeout=TIMEOUT)
    if listed.returncode != 0:
        refuse(f'could not read the remote of {ctx.shown(src)}: what would leave is unknown; nothing moved')
    known = sorted({rev(src, line.split()[0]) for line in listed.stdout.splitlines() if line.split()} - {''})
    revs = [commit, *(['--not', *known] if known else [])]
    counted = git(src, 'rev-list', '--count', *revs)
    if counted.returncode == 0 and counted.stdout.strip() == '0':
        return
    bridge = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scan_bridge.py')
    code, out, err = captured([sys.executable, '-I', '-B', bridge, '--profile', ctx.profile.file, src, ' '.join(revs)])
    sys.stderr.write(out + err)
    if code == 1:
        refuse(f'a secret in the commits of {ctx.shown(src)} that would leave: rewrite the fix without it; nothing '
               'moved')  # fmt: skip
    if code != 0:
        refuse(f'the secret scan of {ctx.shown(src)} did not run (above): nothing leaves unscanned; nothing moved')


def fix_words(ctx, src, work, target, commit, tags, messages, plan, untested, origin=None, branch=None, hold=False):
    """The argv of publication's fix of a fix: --on the target at the version commit, its tags and their messages,
    its way down decided by the down program, merged by the drivers (their paths as the caller's attributes), the work
    branch of the fix deleted on the remote once published (--branch), with the route of a protected branch; hold: its
    way down held for a path (--hold-down), a step its migration record sends to one."""
    words = ['fix', src, '--flow', ctx.flow(src), '--plan', plan, '--on', target, '--ref', commit,
             *(['--from', origin] if origin else []), *[w for tag in tags for w in ('--tag', tag)],
             *[w for tag in tags if messages.get(tag) for w in ('--tag-message', f'{tag}={messages[tag]}')],
             '--log', fix_log(ctx, src, work), *(['--untested'] if untested else []),
             *(['--branch', branch] if branch else []), *(['--hold-down'] if hold else []),
             *carried_series(ctx, tags)]  # fmt: skip
    program = down_program(ctx, src, tags)
    config, attributes = fix_merge_config(ctx, src)
    words += ['--down-program', program] if program else []
    words += ['--merge-config', config] if config else []
    words += ['--merge-attributes', attributes] if config and attributes else []
    return words + ctx.pull_request(src)
