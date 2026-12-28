"""promote_program: the promotion to qa where the version is by "program" (the repositories given): the repositories
of the projects, the release plan after the fetch (a production left halfway resumed in it), the version commit of
each repository it promotes (promote qa --open), the proof of a commit (prove <repo> <sha>), the publication of each
proven version commit and its end (promote qa <project>...), and the listing (promote qa|main --plan). The production
(promote_main) shares program_repos, program_plan and reopened.

Use alone, with the folder lib/ on sys.path; ctx is release.Context where a call takes the locks (it runs that same
call again under them; made with held true, it runs where it is), else a release_context.CallContext:

    import promote_program

    code = promote_program.program_listing(ctx, 'qa', ['acme'])  # read only: the release plan of acme
    repos = promote_program.program_repos(ctx, ['acme'])  # [(path, repository)], in order
"""

import os
import sys

import order_bridge
from release_basics import Exit, captured, fetch, git, refuse, remote_tip, rev, shows, today
from release_closing import promotion_closing
from release_log import (
    merged_ref,
    opened_version,
    passed_in_cycle,
    proof_target,
    proven,
    read_log,
    taken_tag,
    version_logged,
)
from release_plans import plan_rows, write_plan
from release_steps import left_pending, publish_step, release_requests, resumes


def program_repos(ctx, projects, target='qa'):
    """The repositories of the projects (and of what they depend on), each its absolute path, in order."""
    code, out, err = captured(ctx.version('repos', target, *projects))
    sys.stderr.write(err)
    if code != 0:
        raise Exit(code)
    paths = [line for line in out.splitlines() if line.strip()]
    found = []
    for path in paths:
        src = os.path.realpath(ctx.profile.path(path))
        if not os.path.isdir(src):
            refuse(f'repo not found: {path}')
        found.append((path, src))
    return found


def production_left(ctx, src):
    """The production of a repository its publication left halfway, read from its log and the remote (fetched):
    (tag, version commit) when the newest version commit of main the log holds went through the publication's check
    (its step tested after it), main of the remote is at it and its tag is not there (one ref at a time, the branches
    go first: a push stopped at developer leaves the tag out, so the plan reads a way down pending); None otherwise."""
    items = read_log(ctx.log(src, 'main'))
    at = next((n for n in range(len(items) - 1, -1, -1) if items[n].get('step') == 'version'), None)
    if at is None or not items[at].get('sha') or not items[at].get('target'):
        return None
    sha, tag = items[at]['sha'], items[at]['target']
    if not any(item.get('step') == 'tested' and item.get('sha') == sha for item in items[at + 1 :]):
        return None
    if remote_tip(src, ctx.remote, 'main') != sha or rev(src, f'refs/tags/{tag}'):
        return None
    return tag, sha


def production_resumed(ctx, rows, said, sources):
    """The rows of a production's plan that stopped (said, its stop lines) where what stops a repository is its own
    production left halfway (production_left): its row becomes the action resume at that tag and commit, and its stop
    line goes. Returns the rows, said without those lines, and how many rows were resumed."""
    lines, resumed = said.splitlines(keepends=True), 0
    for row in rows:
        src = sources.get(row['path'])
        left = production_left(ctx, src) if row['action'] == 'stop' and src else None
        if left is None:
            continue
        row.update(action='resume', tag=left[0], sha=left[1])
        lines = [line for line in lines if not line.startswith(f'stop: {row["path"]}: ')]
        resumed += 1
    return rows, ''.join(lines), resumed


def program_plan(ctx, projects, majors, target='qa', pins=(), sources=None):
    """The release plan's rows, after the fetch (pins: the candidates --rc confirms, of main). A production's plan that
    stops only at productions left halfway (sources, {path: repository}) goes on with them (production_resumed), as the
    command of today goes on with a cycle close that stopped halfway."""
    words = ['plan', target, '--date', today(ctx.clock)]
    for key in majors:
        words += ['--major', key]
    for pin in pins:
        words += ['--rc', pin]
    code, out, err = captured(ctx.version(*words, *projects))
    if code == 1 and target == 'main' and sources:
        rows, err, resumed = production_resumed(ctx, plan_rows(out, target), err, sources)
        if resumed and not any(line.startswith('stop: ') for line in err.splitlines()):
            sys.stderr.write(err)
            return rows
    sys.stderr.write(err)
    if code != 0:
        refuse(
            'the promotion stops before anything changes (above); settle it and run '
            f'{ctx.publication["orders"]["commands"]["promote"]} {target} again'
        )
    return plan_rows(out, target)


def reopened(ctx, log, src, run, branch, tag, sha):
    """An open that names a version commit made before logs it again (the step version): an untested proof of it from
    before is spent (proven), as the command of today never passed --untested on to a rerun. Nothing in a dry run."""
    if ctx.dry_run:
        return
    code, _, err = captured(ctx.pub('log', log, 'version', '--repo', src, '--run', run, '--branch', branch, '--target',
                                    tag, '--sha', sha))  # fmt: skip
    if code != 0:
        refuse(f'the version commit of {ctx.shown(src)} could not be logged again: {err.strip()}')


def program_open(ctx, argv, projects, majors):
    """promote qa --open <project>... [--major <repo>]...: the version commit of each repository it promotes."""
    ctx.orders('promote', 'qa')
    repos = program_repos(ctx, projects)
    code = ctx.under_locks([src for _, src in repos], 'promote qa', argv)
    if code is not None:
        return code
    for _, src in repos:
        fetch(src, ctx.remote)
    sources = dict(repos)
    made, rows = 0, program_plan(ctx, projects, majors)
    for row in rows:
        path, action, tag, sha = row['path'], row['action'], row['tag'], row['sha']
        src = sources.get(path) or os.path.realpath(ctx.profile.path(path))
        if action == 'promote':
            major = '1' if path in majors or path.removeprefix('projects/') in majors else '0'
            made += 1
            before = version_logged(ctx.log(src), src, tag, sha)
            if before is not None:
                print(f'version: {path}: {tag}, commit {before[:12]} on developer {sha[:12]} (made before: its log)')
                reopened(ctx, ctx.log(src), src, 'promote qa', 'developer', tag, before)
                print(f'prove: {ctx.command} prove {path} {before} --test <its build command> | --untested')
                continue
            if ctx.dry_run:
                print(f'dry run: would make the version commit of {path}: {tag} on developer {sha[:12]} ({row["why"]})')
                continue
            code, out, err = captured(ctx.version('commit', src, sha, tag, row['label'], today(ctx.clock), major,
                                                  row['components'] or '-'))  # fmt: skip
            sys.stderr.write(err)
            commit = out.strip()
            if code != 0 or not commit:
                raise Exit(code or 1)
            os.makedirs(ctx.lock_dir(src), exist_ok=True)
            code, _, err = captured(ctx.pub('log', ctx.log(src), 'version', '--repo', src, '--run', 'promote qa',
                                            '--branch', 'developer', '--target', tag, '--sha', commit))  # fmt: skip
            if code != 0:
                refuse(f'the version commit of {path} could not be logged: {err.strip()}')
            print(f'version: {path}: {tag}, commit {commit[:12]} on developer {sha[:12]} ({row["why"]})')
            print(f'prove: {ctx.command} prove {path} {commit} --test <its build command> | --untested')
        elif action == 'done':
            print(f'already promoted: {path}: developer and qa at {sha[:12]}, tagged {tag}; nothing pushed')
        elif action in ('push', 'tag'):
            print(f'version: {path}: {tag} at {sha[:12]} (made before; {action} left)')
            reopened(ctx, ctx.log(src), src, 'promote qa', 'developer', tag, sha)
            print(f'prove: {ctx.command} prove {path} {sha} --test <its build command> | --untested (unless proven)')
            made += 1
        elif action == 'reuse':
            print(f'{path}: reused {tag} at {sha[:12]} ({row["why"]})')
        else:
            print(f'{path}: left out ({row["why"]})')
    reused = any(row['action'] in ('reuse', 'done') for row in rows)
    if not made and not ctx.dry_run and not reused:
        print(f'nothing to promote: no repository of {" ".join(projects)} gets a version')
        return 1
    if made:
        print(f'next: each prove line above, then {ctx.command} promote qa {" ".join(projects)}')
    return 0


def program_prove(ctx, argv, repo, sha, command):
    """prove <repo> <sha> --test <command> | --untested: the plan file of the command, run and logged."""
    path = repo if repo.startswith('projects/') else f'projects/{repo}'
    src = os.path.realpath(ctx.profile.path(path))
    if not os.path.isdir(src) or git(src, 'rev-parse', '--git-dir').returncode != 0:
        refuse(f'repo not found: {path}')
    fetch(src, ctx.remote)
    commit = rev(src, sha)
    if not commit:
        refuse(f'{sha} is no commit of {path}', 2)
    target = proof_target(ctx, src, commit)
    base = remote_tip(src, ctx.remote, target)
    if not base:
        refuse(f'{path} has no {target}: it has not adopted the git flow yet')
    folder = ctx.lock_dir(src)
    os.makedirs(folder, exist_ok=True)
    plan = write_plan(folder, command)
    log = ctx.log(src, target)
    if target == 'main' and base != commit and merged_ref(log, src, base) == commit:
        # main holds the commit by the merge of its pull request: its proof is against the base it was published on.
        earlier = [item for item in read_log(log) if item.get('step') == 'tested' and item.get('sha') == commit]
        base = earlier[-1].get('target') or base if earlier else base
    if command is not None and passed_in_cycle(log, commit, base, plan):
        print(f'tests: {path} at {commit[:12]}: passed before this run (its log)')
        return 0
    words = ['prove', src, '--flow', ctx.flow(src), '--plan', plan, '--commit', commit, '--base', base]
    words += ['--untested'] if command is None else []
    if ctx.dry_run:
        return shows(ctx.pub(*words, '--dry-run'))
    words += [*ctx.lock_words(folder), '--log', log]
    code = shows(ctx.pub(*words))
    if code != 0:
        if target == 'qa':
            what, how = (
                'the build',
                (
                    'the normal flow, a fix/<slug> branch opened from developer and its merge, then '
                    'prove it again and promote qa again (it goes on from where it stopped)'
                ),
            )
        else:
            what, how = (
                'the full suites',
                ('a fix of qa (a new candidate of qa), then prove it and promote main again, on that candidate'),
            )
        print(f'error: {what} of {path} failed on {commit[:12]} (exit {code}); nothing moved on {target} and nothing '
              f'is tagged: fix it by {how}', file=sys.stderr)  # fmt: skip
        return code
    run = 'plan' if command is not None else 'plan untested'
    code, out, err = captured(ctx.pub('log', log, 'recorded', '--repo', src, '--run', run, '--branch', target,
                                      '--target', plan, '--sha', commit))  # fmt: skip
    if code != 0:
        refuse(f'the plan of the proof could not be logged: {err.strip()}')
    print(f'plan: {ctx.shown(plan)}')
    return 0


def program_publish(ctx, argv, projects):
    """promote qa <project>...: each logged version commit with its logged proof, dry runs first, then the pushes;
    then the requests that reached qa, a repository the remote holds promoted already (done) among them."""
    ctx.orders('promote', 'qa')
    repos = program_repos(ctx, projects)
    code = ctx.under_locks([src for _, src in repos], 'promote qa', argv)
    if code is not None:
        return code
    for _, src in repos:
        fetch(src, ctx.remote)
    sources = dict(repos)
    follow = []
    rows, report, missing, publish = program_plan(ctx, projects, []), [], [], []
    for row in rows:
        path, action, tag, sha = row['path'], row['action'], row['tag'], row['sha']
        src = sources.get(path) or os.path.realpath(ctx.profile.path(path))
        log = ctx.log(src)
        if action == 'promote':
            commit = version_logged(log, src, tag, sha)
            # The version --open made with a --major: its tag is not the plan's, which knows no --major.
            opened = None if commit else opened_version(log, src, sha)
            if opened and opened[0] != tag:
                taken_tag(ctx, log, src, sha)
                tag, commit = opened
            if commit is None:
                taken_tag(ctx, log, src, sha)
                refuse(f'no version commit of {tag} on developer {sha[:12]} in {path}: {ctx.command} promote qa --open '
                       f'{" ".join(projects)} makes it; nothing moved')  # fmt: skip
        elif action in ('push', 'tag', 'done'):
            commit = sha
        elif action == 'reuse':
            report.append(f'  {path}: reused {tag} at {sha} ({row["why"]})')
            continue
        else:
            report.append(f'  {path}: left out ({row["why"]})')
            continue
        if action == 'done':
            report.append(f'  {path}: {tag} at {commit}')
            follow.append((path, src, tag, commit))
            continue
        proof = proven(log, commit)
        if proof is None:
            missing.append(f'{ctx.command} prove {path} {commit} --test <its build command> | --untested')
            continue
        publish.append((path, src, tag, commit, proof['target'], proof['run'] == 'plan untested'))
        report.append(f'  {path}: {tag} at {commit}')
    if missing:
        print('error: a repository to promote has no proof of its version commit: run first', file=sys.stderr)
        for line in missing:
            print(f'  {line}', file=sys.stderr)
        print('nothing moved', file=sys.stderr)
        return 1
    if not publish and not any(row['action'] in ('done', 'reuse') for row in rows):
        print('nothing to promote: no repository gets a version (above)')
        for line in report:
            print(line)
        return 1
    words = {}
    for path, src, tag, commit, plan, untested in publish:
        words[path] = ['promote', src, '--flow', ctx.flow(src), '--plan', plan, '--to', 'qa', '--ref', commit,
                       '--tag', tag, '--log', ctx.log(src), *(['--untested'] if untested else []),
                       *ctx.pull_request(src, 'qa')]  # fmt: skip
        code, out, err = captured(ctx.pub(*words[path], '--dry-run'))
        if code != 0 and resumes(out + err, words[path], 'qa'):
            code = 0
        if code != 0 or ctx.dry_run:
            sys.stdout.write(out)
            sys.stderr.write(err)
        if code != 0:
            refuse(f'the promotion of {path} would be refused (above); nothing moved')
    if ctx.dry_run:
        return 0
    held = []
    for number, (path, _src, _tag, _commit, _plan, _untested) in enumerate(publish, 1):
        code, pending = publish_step(ctx, ctx.pub(*words[path], '--follow-local'), 'qa', number == len(publish),
                                     held=held)  # fmt: skip
        if code == 0 and pending:
            return left_pending('promotion to qa')
        if code != 0:
            refuse(f'the promotion stops at {path} (above): what was published before it stands; the promotion to qa '
                   'again goes on from where it stopped')  # fmt: skip
    for path, src, tag, commit in follow:
        # A promotion the remote holds already: publication pushes nothing and the local refs follow it.
        proof = proven(ctx.log(src), commit)
        folder = ctx.lock_dir(src)
        os.makedirs(folder, exist_ok=True)
        plan = proof['target'] if proof else write_plan(folder, None)
        code = shows(ctx.pub('promote', src, '--flow', ctx.flow(src), '--plan', plan, '--to', 'qa', '--ref', commit,
                             '--tag', tag, '--log', ctx.log(src), '--follow-local'))  # fmt: skip
        if code != 0:
            refuse(f'the local refs of {path} could not follow the remote (above); nothing moved there')
    return program_end(ctx, [(path, src, tag, commit) for path, src, tag, commit, _plan, _untested in publish], follow,
                       held, report)  # fmt: skip


def program_end(ctx, published, follow, held, report):
    """The end of promote qa <project>...: the requests that reached qa, then the closing check of every repository
    published or found promoted already (published, follow: (path, src, tag, commit) each; promotion_closing on qa and
    developer, as today's close_repo), then the session's order spent (held, or nothing published) and the report. A
    check that finds something pending: exit 1, the order kept, and the same promotion again goes on from there."""
    at = ','.join(f'{path}={commit}' for path, _src, _tag, commit in [*published, *follow])
    code = release_requests(ctx, 'qa', at) if at else None
    if code is None:
        pass
    elif code == 3:
        print('requests to qa: none reached')
    elif code != 0:
        refuse('the promotion stands, but its requests could not move to qa (above): nothing committed there; the '
               'promotion to qa again moves them')  # fmt: skip
    missing = promotion_closing(ctx, [*published, *follow], ('qa', 'developer'), True)
    if missing:
        refuse(f'the promotion stands, but the closing check found what is pending (above) in {" ".join(missing)}: '
               'settle it, and the promotion to qa again goes on from where it stopped')  # fmt: skip
    if held or not published:
        order_bridge.spent(ctx.profile, 'promote', 'qa', 'qa')
    print('promotion done')
    for line in report:
        print(line)
    return 0


def program_listing(ctx, target, projects):
    """promote qa|main --plan [<project>...]: read only."""
    return shows(ctx.version('listing', target, *projects))
