#!/usr/bin/env python3
"""release: the promotions of the git flow for aiwp-cmds.sh, on the publication component (components/scripts/
publication), in three calls: --open makes the version commit, prove records the proof of it, and the publication
publishes the commit proven, with its tags, in one atomic push. What differs between two layouts is a fact of the
profile's caller.publication.version: "program", where the repositories are given and a program of the side makes each
version commit by plumbing, or "session", where the repository is the root and the session completes the version
commit in a release path (a workbranch checkout that pushes nothing).

Usage:
  release.py --profile <file> [--session <id>] [--dry-run] promote <args>
  release.py --profile <file> [--session <id>] [--dry-run] prove <args>
  release.py --profile <file> [--session <id>] gate-lock -- <the gate's argv>

promote, version "program":
  promote qa --plan [<project>...]                       read only: the projects, or the release plan of the ones named
  promote qa --open <project>... [--major <repo>]...     the order, the lock of each repository, the fetch, the release
                                                         plan, and the version commit of each repository it promotes,
                                                         logged as the step version; a prove line for each
  promote qa <project>...                                every logged version commit with its logged proof, each checked
                                                         by a dry run first, then published in the plan's order
  prove <repo> <sha> --test <command> | --untested       the plan of the proof, a file made from the command alone
                                                         (<locks>/<key>/plans/<sha256>.sh), run on <sha> against the
                                                         remote's qa and logged (the step recorded, run plan)
promote, version "session":
  promote qa --open                                      the order, the lock, the fetch, the refusals before anything
                                                         is created, the release path <UTC date>-promote-qa at the tip
                                                         of developer with its version files written and its requests
                                                         staged; the next and path lines
  prove <work> <sha>                                     the plan the profile names for qa (plans.qa) on the release
                                                         path's commit, against the remote's qa
  promote qa <work> <sha>                                the release path's version commit, its requests checked, then
                                                         published with its tags
gate-lock: the gate's argv run under the lock of the repository of the work it merges (--merge <work>/<path>), so a
merge and a publication exclude each other; any other gate call runs as it is.

The lock of a repository is <caller.publication.locks>/<key> of the root (the key: its path from the root, with the
first folder of the profile's bases left out and "/" written "--", or the root's folder name), held through
publication.py lock for the whole command; its log is promote-qa.log there. The order goes through lib/order_bridge.py.
Exit: 0 done; 1 refused or failed; 2 a usage error.
"""

import datetime
import hashlib
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import caller  # noqa: E402
import order_bridge  # noqa: E402

HELD = '--held'
TIMEOUT = 120


class Context:
    """One call: the profile, its publication section, the session, the dry run."""

    def __init__(self, profile, session, dry_run, held):
        """Reads the publication section; raises caller.Usage when the profile has none."""
        self.profile, self.session, self.dry_run, self.held = profile, session, dry_run, held
        self.publication = profile.section('publication')
        if not self.publication:
            raise caller.Usage('the profile has no caller.publication: the publications are not set up for it')
        self.root = profile.root
        self.component = os.path.join(profile.scripts, 'publication', 'publication.py')
        self.workbranch_py = os.path.join(profile.scripts, 'workbranch', 'workbranch.py')
        self.by = self.publication['version']['by']
        self.command = str(profile.data.get('command') or 'aiwp-cmds.sh')
        self.remote = profile.data.get('remote') or 'origin'
        self.scratch = tempfile.mkdtemp(prefix='aiwp-release-')

    def close(self):
        """Removes the temporary files of this call."""
        for name in os.listdir(self.scratch):
            os.unlink(os.path.join(self.scratch, name))
        os.rmdir(self.scratch)

    def version(self, *words):
        """The argv of the version program of the side, with its mode and arguments."""
        return [*self.profile.argv(self.publication['version']['run']), *words]

    def pub(self, *words):
        """The argv of publication.py."""
        return [sys.executable, '-I', '-B', self.component, *words]

    def workbranch(self, *words):
        """The argv of workbranch.py with the profile and the session."""
        options = ['--profile', self.profile.file] + (['--session', self.session] if self.session else [])
        return [sys.executable, '-I', '-B', self.workbranch_py, *options, *words]

    def lock_dir(self, src):
        """The lock folder of a repository: <locks>/<key> of the root."""
        return lock_folder(self.profile, src)

    def log(self, src, target='qa'):
        """The log of the promotion of a repository to a target."""
        return os.path.join(self.lock_dir(src), f'promote-{target}.log')

    def flow(self, src):
        """A flow file for the repository: the profile's flow, its remote null when the repository has none."""
        flow = dict(self.publication['flow'])
        if flow.get('remote') and git(src, 'remote', 'get-url', flow['remote']).returncode != 0:
            flow['remote'] = None
        path = os.path.join(self.scratch, f'flow-{hashlib.sha256(src.encode()).hexdigest()[:12]}.json')
        with open(path, 'w', encoding='utf-8') as handle:
            json.dump(flow, handle)
        return path

    def shown(self, path):
        """A path as said: relative to the root when inside it."""
        real, root = os.path.realpath(path), os.path.realpath(self.root)
        return os.path.relpath(real, root) if real.startswith(root + os.sep) else path

    def orders(self, kind, target, work=None):
        """The order check before anything else; raises caller.Refused when there is none."""
        if self.held or self.dry_run:
            return
        code = order_bridge.check(self.profile, self.component, kind, target, work)
        if code != 0:
            raise Exit(code)

    def under_locks(self, sources, what, argv):
        """Runs this same call again under the lock of each repository (publication.py lock, nested, in order); returns
        None when this call holds them already (or is a dry run, which takes none)."""
        if self.held or self.dry_run:
            return None
        words = [sys.executable, '-I', '-B', os.path.abspath(__file__), HELD, *argv]
        for src in reversed(sources):
            folder = self.lock_dir(src)
            os.makedirs(folder, exist_ok=True)
            words = self.pub('lock', folder, '--what', what, *(['--session', self.session] if self.session else []),
                             '--', *words)  # fmt: skip
        return subprocess.run(words, stdin=subprocess.DEVNULL, check=False).returncode


def lock_folder(profile, src):
    """The lock folder of a repository: <caller.publication.locks>/<key> of the root, the key its path from the root
    with the first folder of the profile's bases left out and "/" written "--", or the root's folder name."""
    root = os.path.realpath(profile.root)
    rel = os.path.relpath(os.path.realpath(src), root)
    if rel == '.':
        key = os.path.basename(root)
    else:
        parts = rel.split(os.sep)
        bases = [base for base in profile.data.get('bases') or [] if base not in ('.', '')]
        if len(parts) > 1 and parts[0] in bases:
            parts = parts[1:]
        key = '--'.join(parts)
    return os.path.join(profile.path(profile.section('publication')['locks']), key)


class Exit(Exception):
    """Ends the call with an exit code, its reason said already."""

    def __init__(self, code):
        """The code."""
        super().__init__(code)
        self.code = code


def git(folder, *words, timeout=None):
    """A git call in folder, captured."""
    try:
        return subprocess.run(['git', '-C', folder, *words], capture_output=True, text=True, stdin=subprocess.DEVNULL,
                              check=False, timeout=timeout)  # fmt: skip
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(words, 124, '', f'git {words[0]}: no answer within {timeout} seconds')


def rev(folder, name):
    """The commit a name gives in folder, or ''."""
    done = git(folder, 'rev-parse', '-q', '--verify', f'{name}^{{commit}}')
    return done.stdout.strip() if done.returncode == 0 else ''


def shows(words, **options):
    """Runs a command, its output passed through; returns its exit code."""
    return subprocess.run(words, stdin=subprocess.DEVNULL, check=False, **options).returncode


def captured(words):
    """Runs a command; returns (exit code, stdout, stderr)."""
    done = subprocess.run(words, capture_output=True, text=True, stdin=subprocess.DEVNULL, check=False)
    return done.returncode, done.stdout, done.stderr


def refuse(text, code=1):
    """Says the error and ends the call."""
    sys.stdout.flush()
    print(f'error: {text}', file=sys.stderr)
    raise Exit(code)


def fetch(src, remote, tags=True):
    """The branches (and tags) of the remote; a repository with none: nothing. Refused when it cannot."""
    if git(src, 'remote', 'get-url', remote).returncode != 0:
        return
    done = git(src, 'fetch', '-q', *(['--tags'] if tags else []), remote, timeout=TIMEOUT)
    if done.returncode != 0:
        first = (done.stderr.strip().splitlines() or ['no answer'])[0]
        refuse(f'could not fetch the branches and tags of {src}: {first}; nothing changed')


def remote_tip(src, remote, branch):
    """The tip of a branch as the remote holds it after the fetch (a repository with no remote: its own branch)."""
    if git(src, 'remote', 'get-url', remote).returncode == 0:
        return rev(src, f'refs/remotes/{remote}/{branch}')
    return rev(src, f'refs/heads/{branch}')


def read_log(path):
    """The entries of a log of JSON lines (other lines left out)."""
    try:
        with open(path, encoding='utf-8') as handle:
            lines = handle.read().splitlines()
    except FileNotFoundError:
        return []
    found = []
    for line in lines:
        try:
            item = json.loads(line)
        except ValueError:
            continue
        if isinstance(item, dict):
            found.append(item)
    return found


def logged(path, step, test):
    """The newest entry of a step in a log for which test holds, or None."""
    return next((item for item in reversed(read_log(path)) if item.get('step') == step and test(item)), None)


def version_logged(log, src, tag, base):
    """The newest version commit the log holds for tag on base (its one parent), still in the repository, or None."""
    entry = logged(log, 'version', lambda item: item.get('target') == tag and rev(src, f'{item.get("sha")}^') == base)
    return entry['sha'] if entry else None


def plan_text(command):
    """The plan of a proof made from a --test command alone (None: --untested): the same command, the same file."""
    if command is None:
        return '#!/usr/bin/env bash\n# The plan of a proof given --untested: no build nor unit tests run.\nexit 0\n'
    return ('#!/usr/bin/env bash\n# The plan of a proof of aiwp-cmds.sh prove: the --test command, in the worktree of '
            f'the commit.\ncd "$1" || exit 2\n{command}\n')  # fmt: skip


def write_plan(folder, command):
    """Writes the plan file of a command under <folder>/plans/ (its name the sha256 of its text); returns its path."""
    text = plan_text(command)
    plans = os.path.join(folder, 'plans')
    os.makedirs(plans, exist_ok=True)
    path = os.path.join(plans, f'{hashlib.sha256(text.encode()).hexdigest()}.sh')
    if not os.path.isfile(path):
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(text)
    os.chmod(path, 0o755)
    return path


def plan_rows(text):
    """The rows of a release plan in TSV: dicts of path, project, role, action, tag, label, sha, components, why."""
    names = ('path', 'project', 'role', 'action', 'tag', 'label', 'sha', 'components', 'why')
    rows = []
    for line in text.splitlines():
        if line.strip():
            fields = line.split('\t') + [''] * len(names)
            rows.append(dict(zip(names, fields[: len(names)])))
    return rows


def today():
    """The UTC date of the versions and of a release path's name."""
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d')


# ---------- The repositories given (version by "program") ----------


def program_repos(ctx, projects):
    """The repositories of the projects (and of what they depend on), each its absolute path, in order."""
    code, out, err = captured(ctx.version('repos', 'qa', *projects))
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


def program_plan(ctx, projects, majors):
    """The release plan's rows, after the fetch."""
    words = ['plan', 'qa', '--date', today()]
    for key in majors:
        words += ['--major', key]
    code, out, err = captured(ctx.version(*words, *projects))
    sys.stderr.write(err)
    if code != 0:
        refuse('the promotion stops before anything changes (above); settle it and run the promotion to qa again')
    return plan_rows(out)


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
    made = 0
    for row in program_plan(ctx, projects, majors):
        path, action, tag, sha = row['path'], row['action'], row['tag'], row['sha']
        src = sources.get(path) or os.path.realpath(ctx.profile.path(path))
        if action == 'promote':
            major = '1' if path in majors or path.removeprefix('projects/') in majors else '0'
            made += 1
            before = version_logged(ctx.log(src), src, tag, sha)
            if before is not None:
                print(f'version: {path}: {tag}, commit {before[:12]} on developer {sha[:12]} (made before: its log)')
                print(f'prove: {ctx.command} prove {path} {before} --test <its build command> | --untested')
                continue
            if ctx.dry_run:
                print(f'dry run: would make the version commit of {path}: {tag} on developer {sha[:12]} ({row["why"]})')
                continue
            code, out, err = captured(ctx.version('commit', src, sha, tag, row['label'], today(), major,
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
        elif action in ('push', 'tag', 'done'):
            print(f'version: {path}: {tag} at {sha[:12]} (made before; {action} left)')
            if action != 'done':
                print(
                    f'prove: {ctx.command} prove {path} {sha} --test <its build command> | --untested (unless proven)'
                )
                made += 1
        elif action == 'reuse':
            print(f'{path}: reused {tag} at {sha[:12]} ({row["why"]})')
        else:
            print(f'{path}: left out ({row["why"]})')
    if not made and not ctx.dry_run:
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
    base = remote_tip(src, ctx.remote, 'qa')
    if not base:
        refuse(f'{path} has no qa: it has not adopted the git flow yet')
    folder = ctx.lock_dir(src)
    os.makedirs(folder, exist_ok=True)
    plan = write_plan(folder, command)
    log = ctx.log(src)
    if (
        command is not None
        and logged(log, 'tested', lambda item: item.get('sha') == commit and item.get('target') == base)
        and logged(log, 'recorded', lambda item: item.get('sha') == commit and item.get('target') == plan)
    ):
        print(f'tests: {path} at {commit[:12]}: passed before this run (its log)')
        return 0
    words = ['prove', src, '--flow', ctx.flow(src), '--plan', plan, '--commit', commit, '--base', base]
    words += ['--untested'] if command is None else []
    if ctx.dry_run:
        return shows(ctx.pub(*words, '--dry-run'))
    words += ['--lock', folder, *(['--session', ctx.session] if ctx.session else []), '--log', ctx.log(src)]
    code = shows(ctx.pub(*words))
    if code != 0:
        return code
    run = 'plan' if command is not None else 'plan untested'
    code, out, err = captured(ctx.pub('log', ctx.log(src), 'recorded', '--repo', src, '--run', run, '--branch', 'qa',
                                      '--target', plan, '--sha', commit))  # fmt: skip
    if code != 0:
        refuse(f'the plan of the proof could not be logged: {err.strip()}')
    print(f'plan: {ctx.shown(plan)}')
    return 0


def program_publish(ctx, argv, projects):
    """promote qa <project>...: each logged version commit with its logged proof, dry runs first, then the pushes."""
    ctx.orders('promote', 'qa')
    repos = program_repos(ctx, projects)
    code = ctx.under_locks([src for _, src in repos], 'promote qa', argv)
    if code is not None:
        return code
    for _, src in repos:
        fetch(src, ctx.remote)
    sources = dict(repos)
    rows, report, missing, publish = program_plan(ctx, projects, []), [], [], []
    for row in rows:
        path, action, tag, sha = row['path'], row['action'], row['tag'], row['sha']
        src = sources.get(path) or os.path.realpath(ctx.profile.path(path))
        log = ctx.log(src)
        if action == 'promote':
            commit = version_logged(log, src, tag, sha)
            if commit is None:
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
            continue
        proof = logged(log, 'recorded', lambda item, c=commit: item.get('sha') == c
                       and item.get('run') in ('plan', 'plan untested'))  # fmt: skip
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
    if not publish and not any(row['action'] == 'done' for row in rows):
        print('nothing to promote: no repository gets a version (above)')
        for line in report:
            print(line)
        return 1
    words = {}
    for path, src, tag, commit, plan, untested in publish:
        words[path] = ['promote', src, '--flow', ctx.flow(src), '--plan', plan, '--to', 'qa', '--ref', commit,
                       '--tag', tag, '--log', ctx.log(src), *(['--untested'] if untested else [])]  # fmt: skip
        code, out, err = captured(ctx.pub(*words[path], '--dry-run'))
        if code != 0 or ctx.dry_run:
            sys.stdout.write(out)
            sys.stderr.write(err)
        if code != 0:
            refuse(f'the promotion of {path} would be refused (above); nothing moved')
    if ctx.dry_run:
        return 0
    for number, (path, _src, _tag, _commit, _plan, _untested) in enumerate(publish, 1):
        argv_path = ctx.pub(*words[path], '--follow-local')
        if number == len(publish):
            code = order_bridge.run(ctx.profile, argv_path, 'promote', 'qa', what='qa')
        else:
            code = shows(argv_path)
        if code != 0:
            refuse(f'the promotion stops at {path} (above): what was published before it stands; the promotion to qa '
                   'again goes on from where it stopped')  # fmt: skip
    at = ','.join(f'{path}={commit}' for path, _src, _tag, commit, _plan, _untested in publish)
    code = shows(ctx.workbranch('release', 'qa', '--at', at)) if at else 3
    if code == 3:
        print('requests to qa: none reached')
    elif code != 0:
        refuse('the promotion stands, but its requests could not move to qa (above): nothing committed there; the '
               'promotion to qa again moves them')  # fmt: skip
    print('promotion done')
    for line in report:
        print(line)
    return 0


def program_listing(ctx, projects):
    """promote qa --plan [<project>...]: read only."""
    return shows(ctx.version('listing', 'qa', *projects))


# ---------- The root, the version commit made by the session (version by "session") ----------


def release_entry(ctx, work):
    """The status of a work's release path (workbranch status --json); refused when the work has none."""
    code, out, err = captured(ctx.workbranch('status', work, '--json'))
    if code != 0:
        sys.stderr.write(err)
        raise Exit(code)
    try:
        entries = [item for item in json.loads(out) if item.get('release')]
    except (ValueError, AttributeError):
        entries = []
    if len(entries) != 1:
        refuse(f'{work} is no promotion to qa ({ctx.command} promote qa --open makes one)')
    return entries[0]


def plan_program(ctx, target):
    """The plan of the proof of a promotion to target, the program the profile names (plans.<target>)."""
    words = (ctx.publication.get('plans') or {}).get(target)
    if not words:
        refuse(f'the profile names no plan of the proof of a promotion to {target} (caller.publication.plans)', 2)
    plan = ctx.profile.argv(words)
    if len(plan) != 1 or not os.access(plan[0], os.X_OK):
        refuse(f'the plan of the proof of {target} is one executable, an absolute path: {" ".join(plan)}', 2)
    return plan[0]


def session_open(ctx, argv):
    """promote qa --open: the release path of the version commit, after every refusal."""
    root = ctx.root
    ctx.orders('promote', 'qa')
    code = ctx.under_locks([root], 'promote qa', argv)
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
    tags = next((line[5:] for line in out.splitlines() if line.startswith('tags=')), '')
    if not tags:
        refuse('the version program gave no tags; nothing was created')
    work = f'{today()}-promote-qa'
    if ctx.dry_run:
        print(f'dry run: would open the release path {work} at developer {start[:12]} for {tags}')
        return 0
    code, out, err = captured(ctx.workbranch('open', '--release', 'qa', '--at', start, '--work', work, '--set',
                                             f'tag={tags}'))  # fmt: skip
    sys.stdout.write(out)
    sys.stderr.write(err)
    if code != 0:
        raise Exit(code)
    path = next((line.split(' at ', 1)[1].strip() for line in out.splitlines()
                 if line.startswith('opened: a release path for qa at ')), '')  # fmt: skip
    if not path:
        refuse(f'the release path of {work} could not be told from the output of open (above)')

    def abandon(text):
        """Discards the release path and refuses."""
        captured(ctx.workbranch('discard', work))
        refuse(f'{text}; nothing was created')

    code = shows(ctx.version('write', 'qa', '--repo', root, '--path', path, '--start', start, '--tags', tags))
    if code != 0:
        abandon('the version files could not be written (above)')
    name = os.path.basename(path)
    code = shows(ctx.workbranch('release', 'qa', '--at', f'{name}={start}', '--stage', path))
    if code not in (0, 3):
        abandon('the requests that reached qa could not be moved (above)')
    print(f'proof: {ctx.command} prove {work} <sha>: the plan of the profile for qa on the version commit')
    print(f'next: the rest of the version commit in the path, then one commit "chore(release): {tags}"; then '
          f'{ctx.command} prove {work} <sha> and {ctx.command} promote qa {work} <sha>, <sha> that commit')  # fmt: skip
    print(f'path: {ctx.shown(path)}')
    return 0


def session_commit(ctx, work, sha, verb):
    """(the release path's entry, the commit) of a work whose release path holds the version commit sha at HEAD."""
    entry = release_entry(ctx, work)
    if entry.get('flow') != 'qa':
        refuse(f'{work} is no promotion to qa ({ctx.command} promote qa --open makes one)')
    if entry.get('uncommitted'):
        refuse(f'the release path has files not committed: commit them in "chore(release): {entry.get("tags")}" '
               f'first; nothing {verb}')  # fmt: skip
    head, commit = rev(entry['path'], 'HEAD'), rev(entry['path'], sha)
    if not commit or commit != head:
        refuse(f'HEAD of the release path is {head[:12]}, not {sha[:12]}: name the version commit; nothing {verb}')
    return entry, commit


def session_prove(ctx, work, sha):
    """prove <work> <sha>: the plan of qa on the release path's commit, against the remote's qa."""
    entry, commit = session_commit(ctx, work, sha, 'proven')
    root = ctx.root
    fetch(root, ctx.remote, tags=False)
    done = git(root, 'fetch', '-q', '--no-tags', entry['path'], 'HEAD')
    if done.returncode != 0 or not rev(root, commit):
        refuse(f'the commit {commit[:12]} could not be brought to the root: {done.stderr.strip()}')
    base = remote_tip(root, ctx.remote, 'qa')
    folder = ctx.lock_dir(root)
    os.makedirs(folder, exist_ok=True)
    words = ['prove', root, '--flow', ctx.flow(root), '--plan', plan_program(ctx, 'qa'), '--commit', commit, '--base',
             base]  # fmt: skip
    if ctx.dry_run:
        return shows(ctx.pub(*words, '--dry-run'))
    return shows(ctx.pub(*words, '--lock', folder, *(['--session', ctx.session] if ctx.session else []), '--log',
                         ctx.log(root)))  # fmt: skip


def session_publish(ctx, argv, work, sha):
    """promote qa <work> <sha>: the version commit's requests checked, then the publication."""
    root = ctx.root
    ctx.orders('promote', 'qa')
    code = ctx.under_locks([root], 'promote qa', argv)
    if code is not None:
        return code
    entry, commit = session_commit(ctx, work, sha, 'moved')
    parent = rev(entry['path'], f'{commit}^')
    name = os.path.basename(entry['path'])
    code = shows(ctx.workbranch('release', 'qa', '--at', f'{name}={parent}', '--check', commit, '--stage',
                                entry['path']))  # fmt: skip
    if code != 0:
        refuse('the version commit moves its requests otherwise than the promotion does (above): make it again; '
               'nothing moved')  # fmt: skip
    tags = (entry.get('tags') or '').split()
    words = ['promote', root, '--flow', ctx.flow(root), '--plan', plan_program(ctx, 'qa'), '--to', 'qa',
             '--ref', commit, '--from', entry['path'], *[w for tag in tags for w in ('--tag', tag)],
             '--log', ctx.log(root)]  # fmt: skip
    if ctx.dry_run:
        return shows(ctx.pub(*words, '--dry-run'))
    code = order_bridge.run(ctx.profile, ctx.pub(*words, '--follow-local'), 'promote', 'qa', what=' '.join(tags))
    if code == 0:
        print(f'promotion done: {" ".join(tags)} at {commit[:12]}')
    return code


# ---------- The command line ----------

USAGE = {
    'program': 'usage: promote qa --plan [<project>...] | promote qa --open <project>... [--major <repo>]... | '
    'promote qa <project>...; prove <repo> <sha> --test <command> | --untested',
    'session': 'usage: promote qa --open | promote qa <work> <sha>; prove <work> <sha>',
}


def promote(ctx, argv, words):
    """promote <target> ...: the forms of the profile's layout."""
    said = USAGE[ctx.by]
    if not words or words[0] not in ('qa', 'main'):
        refuse(said, 2)
    if words[0] == 'main':
        refuse('promote main is not available yet: the production of the git flow is not in this command; nothing was '
               'changed', 2)  # fmt: skip
    rest = words[1:]
    if ctx.by == 'session':
        if rest == ['--open']:
            return session_open(ctx, argv)
        if len(rest) == 2 and not rest[0].startswith('-') and rest[1] and not rest[1].startswith('-'):
            return session_publish(ctx, argv, rest[0], rest[1])
        refuse(said, 2)
    if rest[:1] == ['--plan']:
        if any(word.startswith('-') for word in rest[1:]):
            refuse(said, 2)
        return program_listing(ctx, rest[1:])
    opened, projects, majors = rest[:1] == ['--open'], [], []
    rest = rest[1:] if opened else rest
    while rest:
        word = rest.pop(0)
        if word == '--major' and opened:
            if not rest or not rest[0]:
                refuse('--major needs a repo', 2)
            key = rest.pop(0)
            majors.append(key if key.startswith('projects/') else f'projects/{key}')
        elif word in ('--test', '--untested'):
            refuse(f'{word} goes with prove: {ctx.command} prove <repo> <sha> --test <command> | --untested', 2)
        elif word.startswith('-'):
            refuse(f'unknown option: {word}', 2)
        else:
            projects.append(word)
    if not projects:
        refuse(f'usage: promote qa {"--open " if opened else ""}<project>... ({ctx.command} promote qa --plan lists '
               'them)', 2)  # fmt: skip
    if opened:
        return program_open(ctx, argv, projects, majors)
    return program_publish(ctx, argv, projects)


def prove(ctx, words):
    """prove ...: the forms of the profile's layout."""
    said = USAGE[ctx.by]
    if ctx.by == 'session':
        if len(words) != 2 or any(not w or w.startswith('-') for w in words):
            refuse(said, 2)
        return session_prove(ctx, words[0], words[1])
    if len(words) < 3 or words[0].startswith('-') or words[1].startswith('-'):
        refuse(said, 2)
    repo, sha, rest = words[0], words[1], words[2:]
    if rest == ['--untested']:
        return program_prove(ctx, None, repo, sha, None)
    if len(rest) == 2 and rest[0] == '--test' and rest[1].strip():
        return program_prove(ctx, None, repo, sha, rest[1])
    refuse(said, 2)
    return 2


def gate_lock(profile, session, words):
    """The gate's argv, under the lock of the repository of the work its --merge names."""
    if '--merge' not in words or not os.path.isfile(os.path.join(profile.scripts, 'publication', 'publication.py')):
        os.execvp(words[0], words)
    at = words.index('--merge')
    target = words[at + 1] if at + 1 < len(words) else ''
    record = [sys.executable, '-I', '-B', os.path.join(profile.scripts, 'workbranch', 'workbranch.py'), '--profile',
              profile.file, 'record', target, 'source', 'base']  # fmt: skip
    code, out, _ = captured(record) if target else (1, '', '')
    values = dict(line.split('=', 1) for line in out.splitlines() if '=' in line)
    if code != 0 or not values.get('source'):
        os.execvp(words[0], words)
    folder = lock_folder(profile, values['source'])
    os.makedirs(folder, exist_ok=True)
    locked = [sys.executable, '-I', '-B', os.path.join(profile.scripts, 'publication', 'publication.py'), 'lock',
              folder, '--what', f'merge into {values.get("base") or "its base"}',
              *(['--session', session] if session else []), '--', *words]  # fmt: skip
    os.execv(locked[0], locked)
    return 2


def session_of(profile, given):
    """The session id: the one given, else the variable the profile's session_env names, when it is one."""
    if given:
        return given
    variable = str(profile.caller.get('session_env') or '')
    value = os.environ.get(variable, '') if variable else ''
    return value if order_bridge.SESSION_ID.fullmatch(value or '-') else ''


def main(argv):
    """Runs one command; returns the exit code."""
    if argv[:1] in (['--help'], ['-h']):
        print(__doc__, end='')
        return 0
    original, held = list(argv), argv[:1] == [HELD]
    words = argv[1:] if held else list(argv)
    file = session = None
    dry_run = False
    try:
        while words and words[0] in ('--profile', '--session', '--dry-run'):
            if words[0] == '--dry-run':
                dry_run, words = True, words[1:]
                continue
            if len(words) < 2 or not words[1]:
                raise caller.Usage(f'{words[0]} needs a value')
            if words[0] == '--profile':
                file = words[1]
            else:
                session = words[1]
            words = words[2:]
        if not file or not words:
            raise caller.Usage('release.py --profile <file> promote|prove|gate-lock ... (--help)')
        profile = caller.Profile(file)
        session = session_of(profile, session)
        if words[0] == 'gate-lock':
            if words[1:2] != ['--'] or len(words) < 3:
                raise caller.Usage('gate-lock -- <the gate argv>')
            return gate_lock(profile, session, words[2:])
        if words[0] not in ('promote', 'prove'):
            raise caller.Usage(f'not a command of release.py: {words[0]}')
        ctx = Context(profile, session, dry_run, held)
        try:
            rest = original[1:] if held else original
            if words[0] == 'promote':
                return promote(ctx, rest, words[1:])
            return prove(ctx, words[1:])
        finally:
            ctx.close()
    except Exit as done:
        return done.code
    except caller.Usage as error:
        print(f'error: {error}', file=sys.stderr)
        return 2
    except caller.Refused as error:
        print(f'refused: {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
