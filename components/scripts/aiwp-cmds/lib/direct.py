"""direct: the promotion of the repositories of one kind of the git flow straight from developer to main, in one call:
no qa, no candidate, no suite of a project, a final tag (G-124). The kind and the programs are the profile's
caller.publication.direct (the product's: the repositories of custom/, custom/pocs and custom/tools, an item path
custom/<type>/<name> naming the repository of its type). release.py dispatches promote here; what is decided comes from
the side's programs: the kind of each target (caller.programs.git_flow kind), the targets as resolved and the plan of
each (direct.plan: targets, plan --tsv --date [--major]), its version commit (the version program's direct-commit, on
the tip of developer, logged in promote-main.log and taken again by a run that resumes), the copy of main of a
repository (direct.copy). Each target is published by publication's promote --to main on the chain developer -> main:
developer, main and its tags in one atomic push (one ref at a time on a remote that takes no atomic push), the local
refs following; a repository with no remote, its local refs. A type repository (its plan's label <item>=<X.Y.Z>,...)
releases every item changed since its last tag in one version commit, each with its tag <item>/vX.Y.Z, its message
"<item> <X.Y.Z>". Then the requests that reached main (workbranch release), and the order spent.

Usage (through release.py):
  promote main <target>... [--major <target>]...   the order of main, the lock of each target, the fetch, the plan,
                                                    the version commit of each one to promote, then each published
  promote main --plan [<target>...]                 read only, after a fetch: the plan of the targets; with none, every
                                                    repository of the kind, after the projects
"""

import json
import os
import sys

import github_release
import order_bridge
import release

# The options of a promotion of projects that take a value: their value is no target.
VALUED = ('--test', '--lock', '--rc', '--untested', '--major')
COLUMNS = ('path', 'action', 'tag', 'label', 'sha', 'main', 'why')
PUBLISHED = ('promote', 'push', 'tag')


def tags_of(row):
    """The tags of a row of the plan: one, or those of a type repository (comma separated in the plan), in order."""
    return [tag for tag in row['tag'].split(',') if tag]


def shown_tags(row):
    """The tags of a row as the messages say them: separated by a space."""
    return ' '.join(tags_of(row))


def tag_messages(row):
    """The --tag-message of each tag of a type repository, "<item> <X.Y.Z>" from the plan's label <item>=<X.Y.Z>,...
    (in the order of its tags); none for one tag of a repository's own version (its message is its name)."""
    labels = [label for label in (row.get('label') or '').split(',') if label]
    if not all('=' in label for label in labels) or len(labels) != len(tags_of(row)):
        return []
    return [f'{tag}={label.replace("=", " ", 1)}' for tag, label in zip(tags_of(row), labels)]


def settings(ctx):
    """The profile's direct promotion (caller.publication.direct), or None where it names none."""
    return ctx.publication.get('direct') if ctx.by == 'program' else None


def kind(ctx, word):
    """The git flow's kind of a target (caller.programs.git_flow kind)."""
    _code, out, _err = release.captured([sys.executable, '-I', '-B', ctx.profile.program('git_flow'), 'kind', word])
    return out.strip()


def is_direct(ctx, words):
    """Whether the words of a promotion name repositories of the kind: true when every word that is no option, nor the
    value of one, does; false when none does or the profile names no direct promotion; both kinds, a usage error."""
    given = settings(ctx)
    if not given:
        return False
    found, skip = set(), False
    for word in words:
        if skip:
            skip = False
        elif word in VALUED:
            skip = True
        elif not word.startswith('-'):
            found.add(kind(ctx, word) == given['kind'])
    if found == {True, False}:
        base = next((b for b in ctx.profile.data.get('bases') or [] if b not in ('.', '')), 'projects')
        release.refuse(f'promote main takes the projects of {base}/ or {given["many"]}, never both in one call: '
                       'promote each kind by its own call, each under its own '
                       f'{promote_command(ctx)} main', 2)  # fmt: skip
    return found == {True}


def promote_command(ctx):
    """The command of the person's order of a promotion (/promote)."""
    return ctx.publication['orders']['commands']['promote']


def no_qa(ctx, words, plan=False):
    """The refusal of a promotion to qa of repositories of the kind, which have none."""
    one = settings(ctx)['one']
    if plan:
        listed = ' '.join(words)
        release.refuse(f'{one} has no qa: it goes from developer straight to main, promote main --plan {listed}', 2)
    release.refuse(f'{one} has no qa: it goes from developer straight to main by {promote_command(ctx)} main (promote '
                   'main <target>)', 2)  # fmt: skip


def plan_argv(ctx, *words):
    """The argv of the side's plan of the direct promotion (direct.plan) with its words."""
    return [*ctx.profile.argv(settings(ctx)['plan']), *words]


def targets(ctx, given, say=True):
    """The repositories of the targets given (none: every one of the kind), [(path, repository)], in order; the
    program's refusal ends the call with its code, said; its other lines (an item named by its type) said only when
    say is true, so a call run again under its locks says them once."""
    code, out, err = release.captured(plan_argv(ctx, 'targets', '--root', ctx.root, *given))
    if say or code != 0:
        sys.stderr.write(err)
    if code != 0:
        raise release.Exit(code)
    return [(path, os.path.realpath(ctx.profile.path(path))) for path in out.splitlines() if path.strip()]


def listing(ctx, given):
    """promote main --plan [<target>...]: read only, after a fetch of each target, its plan; with no target, every
    repository of the kind (none: nothing)."""
    found = targets(ctx, given)
    for _path, src in found:
        release.fetch(src, ctx.remote)
    if not given and not found:
        return 0
    # The targets as resolved: an item of a type repository is its type, named once by targets above.
    chosen = [path for path, _src in found] if given else ['--all']
    return release.shows(plan_argv(ctx, 'plan', '--root', ctx.root, '--remote', ctx.remote, *chosen))


def parse(ctx, words):
    """The targets and the --major of promote main <target>... [--major <target>]...; a usage error for an option of a
    promotion of projects, or any other."""
    found, majors, rest = [], [], list(words)
    while rest:
        word = rest.pop(0)
        if word == '--major':
            if not rest:
                release.refuse('--major needs a target', 2)
            majors.append(rest.pop(0))
        elif word in VALUED:
            release.refuse(f'{word}: {settings(ctx)["one"]} is promoted from developer straight to main, with no '
                           'candidate and no suite of a project: promote main <target> '
                           '[--major <target>]', 2)  # fmt: skip
        elif word.startswith('-'):
            release.refuse(f'unknown option: {word}', 2)
        else:
            found.append(word)
    return found, majors


def plan(ctx, given, majors):
    """The plan of the targets as resolved (targets), after the fetch: dicts of its columns (path, action, tag, label,
    sha, main, why); a type repository's tag and label are lists, comma separated (tags_of, tag_messages)."""
    words = ['plan', '--root', ctx.root, '--remote', ctx.remote, '--tsv', '--date', release.today(ctx.clock)]
    words += [word for target in majors for word in ('--major', target)]
    code, out, err = release.captured(plan_argv(ctx, *words, *given))
    sys.stderr.write(err)
    if code != 0:
        release.refuse('the promotion stops before anything changes (above); settle it and run '
                       f'{promote_command(ctx)} main again')  # fmt: skip
    rows = []
    for line in out.splitlines():
        if line.strip():
            rows.append(dict(zip(COLUMNS, (line.split('\t') + [''] * len(COLUMNS))[: len(COLUMNS)])))
    return rows


def version_commit(ctx, path, src, row):
    """The version commit of a target to promote, on the tip of developer, by the side's version program
    (direct-commit), logged as the step version of promote-main.log; one a run that stopped logged is taken again.
    Returns its sha."""
    log, tag, sha = ctx.log(src, 'main'), row['tag'], row['sha']
    before = release.version_logged(log, src, tag, sha)
    if before:
        print(f'version: {path}: {shown_tags(row)}, commit {before[:12]} made before this run (its log)',
              file=sys.stderr)  # fmt: skip
        return before
    code, out, err = release.captured(
        ctx.version('direct-commit', src, sha, tag, row['label'], release.today(ctx.clock))
    )
    sys.stderr.write(err)
    commit = out.strip()
    if code != 0 or not commit:
        raise release.Exit(code or 1)
    os.makedirs(ctx.lock_dir(src), exist_ok=True)
    code, _out, err = release.captured(ctx.pub('log', log, 'version', '--repo', src, '--run', 'promote main',
                                               '--branch', 'developer', '--target', tag, '--sha', commit))  # fmt: skip
    if code != 0:
        release.refuse(f'the version commit of {path} could not be logged: {err.strip()}')
    print(f'version: {path}: {shown_tags(row)}, commit {commit[:12]} on developer {sha[:12]}', file=sys.stderr)
    return commit


def chain_flow(ctx, src):
    """The flow file of the repository on the chain developer -> main (the first and the last branch of the profile's
    flow), with no tag template: the tag is the plan's."""
    with open(ctx.flow(src), encoding='utf-8') as handle:
        flow = json.load(handle)
    flow['branches'], flow['tags'] = [flow['branches'][0], flow['branches'][-1]], {}
    path = os.path.join(ctx.scratch, f'direct-{os.path.basename(ctx.lock_dir(src))}.json')
    with open(path, 'w', encoding='utf-8') as handle:
        json.dump(flow, handle)
    return path


def publish(ctx, path, src, row, commit, last, held):
    """One target published by publication's promote --to main --ref <its version commit> --tag <each tag> on the
    chain developer -> main (a type repository: --tag-message <tag>=<item> <X.Y.Z> of each), its proof recorded
    untested first (no suite runs), the local refs following; the last one with the person's order, noted in held for
    the caller to spend. A target the remote holds promoted already (done): only the local refs follow, with no order;
    with no remote, nothing moves."""
    flow, folder, log, tag = chain_flow(ctx, src), ctx.lock_dir(src), ctx.log(src, 'main'), shown_tags(row)
    os.makedirs(folder, exist_ok=True)
    plan_file = release.write_plan(folder, None)
    remote = release.git(src, 'remote', 'get-url', ctx.remote).returncode == 0
    words = ['promote', src, '--flow', flow, '--plan', plan_file, '--to', 'main', '--ref', commit,
             *[word for name in tags_of(row) for word in ('--tag', name)],
             *[word for message in tag_messages(row) for word in ('--tag-message', message)],
             '--untested', '--log', log, '--follow-local']  # fmt: skip
    if row['action'] == 'done':
        if remote and release.shows(ctx.pub(*words)) != 0:
            release.refuse(f'the local refs of {path} could not follow the remote (above); nothing moved there')
        print(f'already in production: {path}: main and developer at {commit[:12]}, tagged {tag}; nothing pushed')
        return
    base = release.remote_tip(src, ctx.remote, 'main') or commit
    code, out, err = release.captured(ctx.pub('prove', src, '--flow', flow, '--plan', plan_file, '--commit', commit,
                                              '--base', base, '--untested', '--log', log))  # fmt: skip
    if code != 0:
        sys.stdout.write(out)
        sys.stderr.write(err)
        release.refuse(f'the proof of {path} could not be recorded (above); nothing moved')
    code, _pending = release.publish_step(ctx, ctx.pub(*words), 'main', last, held=held)
    if code != 0:
        release.refuse(f'the promotion stops at {path} (above): what was published before it stands; '
                       f'{promote_command(ctx)} main again goes on from where it stopped')  # fmt: skip
    print(f'in production: {path}: main and developer at {commit[:12]}, tagged {tag}')


def copy_main(ctx, path, commit):
    """The copy of main of a repository the profile names (direct.copy), made again at its new main; a failure leaves
    the old copy, said in an attention line, and the promotion stands."""
    copy = settings(ctx).get('copy')
    if not copy or path != copy['repository']:
        return
    if release.shows([*ctx.profile.argv(copy['run']), commit]) != 0:
        print(f'attention: the copy of main of {path}/ the stacks start from still holds the old main: {ctx.command} '
              f'{copy["refresh"]}')  # fmt: skip


def promote(ctx, argv, words):
    """promote main <target>... [--major <target>]...: under the person's order of main and the lock of each target,
    after the fetch, its plan; the version commit of each one to promote, every one before any push; then each target
    published, in order; the copy of main; the requests that reached main; the closing check of each target; the order
    spent; the report."""
    given, majors = parse(ctx, words)
    ctx.orders('promote', 'main')
    # Not held and no dry run: under_locks runs the call again under the locks, which says the lines of targets.
    found = targets(ctx, given, say=ctx.held or ctx.dry_run)
    code = ctx.under_locks([src for _path, src in found], 'promote main', argv)
    if code is not None:
        return code
    for _path, src in found:
        release.fetch(src, ctx.remote)
    # The plan takes the targets as resolved: an item of a type repository is its type, named once above.
    sources, rows = dict(found), plan(ctx, [path for path, _src in found], majors)
    if ctx.dry_run:
        for row in rows:
            print(f'dry run: would promote {row["path"]}: {row["action"]} {shown_tags(row) or row["why"]}')
        return 0
    made = {}
    for row in rows:
        src = sources.get(row['path']) or os.path.realpath(ctx.profile.path(row['path']))
        if row['action'] == 'promote':
            made[row['path']] = version_commit(ctx, row['path'], src, row)
        elif row['action'] in ('push', 'tag', 'done'):
            made[row['path']] = row['sha']
    publishing = [row['path'] for row in rows if row['action'] in PUBLISHED]
    report, held, at, published = [], [], [], []
    for row in rows:
        path = row['path']
        if path not in made:
            report.append(f'  {path}: left out ({row["why"]})')
            continue
        src = sources.get(path) or os.path.realpath(ctx.profile.path(path))
        publish(ctx, path, src, row, made[path], publishing[-1:] == [path], held)
        report.append(f'  {path}: {shown_tags(row)} at {made[path]}')
        at.append(f'{path}={made[path]}')
        published.append((path, src, shown_tags(row), made[path]))
    for item in at:
        copy_main(ctx, *item.split('=', 1))
    code = release.release_requests(ctx, 'main', ','.join(at)) if at else None
    if code == 3:
        print('requests to main: none reached')
    elif code not in (None, 0):
        release.refuse('the promotion stands, but its requests could not move to main (above): nothing committed '
                       f'there; {promote_command(ctx)} main again moves them')  # fmt: skip
    github_release.releases(ctx, [(path, src, tags) for path, src, tags, _commit in published])
    # The closing check of each target, as today's: its commit on main and developer, on the local branches too, its
    # tag on the remote on it, the checkout clean; something pending keeps the order.
    missing = release.promotion_closing(ctx, published, ('main', 'developer'), True)
    if missing:
        release.refuse(f'the promotion stands, but the closing check found what is pending (above) in '
                       f'{" ".join(missing)}: settle it, and {promote_command(ctx)} main again goes on from where it '
                       'stopped')  # fmt: skip
    if held or not publishing:
        order_bridge.spent(ctx.profile, 'promote', 'main', 'main')
    print('promotion done')
    for line in report:
        print(line)
    return 0
