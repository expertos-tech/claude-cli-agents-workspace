"""The life of a work branch path: open (new, or resumed from the remote), status, what closing would lose, the
deletion of its folder, of its merged branch on the remote and of the tracking ref of that branch in the repository it
was cloned from, and what a start over deletes on the remote. A branch is deleted on the remote only under a lease on a
known sha (leased_deletion: the tip a close judged merged, or the sha a path pushed last), the one forced push here;
never an update forced, never a permanent branch or a tag.

Everything it works on is given: the source repository, the remote URL and name, the branch, the path, the kind of
the repository in the git flow, the path of the git flow program, the hook command, the folder of the env files, the
index merge driver. The type, base and start of a branch are the git flow's (its check-create and start); the naming
of the work folder, the request and the transition commits are not here.
"""

import builtins
import json
import os
import shlex
import shutil
import stat
import subprocess
import tempfile

from . import common, driver, hooks, leave, push, record

FETCH_TIMEOUT = 120
ENV_NAMES = ('.env', 'local.settings.json')
ENV_PRUNE = ('.git', 'node_modules', '.terraform')
# The work types that start, in the git flows known, from the default base of a work branch: the first one the git flow
# given knows tells that base (default_base).
ORDINARY = ('feat', 'feature', 'docs', 'chore')
# Where a start the git flow gives comes from when it is no version: the base's tip, or the tip of the base used until
# the repository adopts the flow.
TIPS = ('tip', 'pre-adoption')
# Beside a work folder whose close has begun: the merged branches still to delete on their remotes.
PENDING = '.{name}.closing.json'


def fetch(path, remote):
    """Fetches the remote into the path, pruning the tracking refs of branches it no longer has, so "on the remote"
    means what it has now. Returns whether it worked."""
    return not unfetched(path, remote)


def unfetched(path, remote):
    """fetch, giving why it failed: what git said, on one line; '' when it worked."""
    done = common.git(path, 'fetch', '-q', '--prune', remote, check=False, timeout=FETCH_TIMEOUT)
    return '' if done.returncode == 0 else said_by_git(done, 'fetch')


def said_by_git(done, command):
    """What a git command that failed said, on one line; its exit code when it said nothing."""
    return ' '.join((done.stderr or done.stdout).split()) or f'git {command}: exit {done.returncode}'


def unknown_remote(remote, why):
    """What a close says it would lose when the remote could not be fetched."""
    return f'{remote} could not be fetched: what the remote has is unknown ({why})'


def off_remote(path, remote, kept=None):
    """The commits of HEAD and of the local branches that no tracking ref of the remote has (kept: a sha whose commits
    count as on the remote too, the tip a held commit stands for)."""
    done = common.git(path, 'rev-list', 'HEAD', '--branches', '--not', f'--remotes={remote}', *([kept] if kept else []),
                      check=False)  # fmt: skip
    return done.stdout.split() if done.returncode == 0 else []


def copy_env_files(source, path):
    """Copies the local env files of the folder source (.env, local.settings.json: git-ignored, never in a clone) to
    the same relative paths in path, never over a file there, never one of a repository nested in source, never
    following a symbolic link. Returns the relative paths copied."""
    copied = []
    for folder, dirs, files in os.walk(source, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in ENV_PRUNE and not os.path.lexists(os.path.join(folder, d, '.git')))
        for name in sorted(files):
            full = os.path.join(folder, name)
            if name not in ENV_NAMES or os.path.islink(full) or not os.path.isfile(full):
                continue
            rel = os.path.relpath(full, source)
            target = os.path.join(path, rel)
            if os.path.lexists(target):
                continue
            os.makedirs(os.path.dirname(target), exist_ok=True)
            if not common.inside(os.path.dirname(target), path):
                continue
            shutil.copy2(full, target)
            copied.append(rel)
    return copied


def configure_index_driver(path, lib, index_py):
    """Configures the merge driver of the index in the path's own configuration through the shell function
    index_driver_configure <path> <index_py> of lib (the index driver library, a bash file, its path given), with
    index_py the path of the index program. An index program given as an argv (a list): the configuration is written
    here, by driver.configure, for the driver lib names. Raises common.Refused when it fails."""
    if not isinstance(index_py, str):
        driver.configure(path, lib, index_py)
        return
    script = '. "$1" && index_driver_configure "$2" "$3"'
    done = subprocess.run(
        ['bash', '-c', script, 'bash', lib, path, index_py],
        capture_output=True,
        text=True,
        timeout=60,
        stdin=subprocess.DEVNULL,
        check=False,
    )
    if done.returncode != 0:
        raise common.Refused(f'the merge driver of the index could not be configured: {done.stderr.strip()}')


def open(
    source,
    url,
    branch,
    path,
    *,
    kind,
    git_flow,
    hook_command,
    remote,
    session=None,
    resume=False,
    checks=leave.CHECKS,
    scanner=None,
    env_files_from=None,
    index_driver=None,
    local_start=False,
    types=None,
    push_first=True,
    by='open',
    again=None,
):
    """Opens the work branch branch at path, a local clone of the repository source whose remote is url (named
    remote, always given), as the git flow decides (git_flow check-create --by open and start --kind kind), and, when
    types is given (a list of work types), only for a branch whose word before the first "/" is one of them (types
    None: the git flow's answer alone). resume: a branch the
    remote has already is gone on from there (without it, refused). Records base, session, kind, the checks of what
    leaves and the scanner; installs the hooks (hook_command, an argv); copies the env files of env_files_from (a
    folder) and configures the index merge driver (index_driver: (the driver library, the index program)) when given;
    records the start the git flow gave (on a resume too); then pushes the branch (a failed first push is an
    attention line). local_start: when the remote cannot be
    fetched, the branch starts from the local base of source (git_flow start --repo source with no remote), with an
    attention line, instead of a refusal, only for a type that starts from the default base of a work branch, at its
    tip; a type that starts from another permanent branch, tagged or not, or from a version, is refused ("could not
    fetch <base> from <remote>: a <type>/ branch starts from the last version of <base> of the remote"; stale_start),
    since a version is the remote's. Once fetched, a base the remote does not have is refused (no_base), a
    resume included, unless the git flow, asked with the remote's branches alone, names another base there
    (start_of). A repository with no
    remote is given its own path as url: its branch is pushed to it and judged on its local branches. Any failure
    before that push removes what it created and raises common.Refused. push_first False: no first push (the caller
    runs first_push once every path it opens exists). again: the command that pushes the path, as push.push takes it.
    by: who creates the branch, as the git flow's check-create is given it (--by): open, or flow for a branch only the
    git flow creates (a way down), whose type is the flow's alone (types not applied).
    Returns {'branch', 'base', 'start', 'from', 'resumed', 'pushed', 'lines'}."""
    if os.path.lexists(path):
        raise common.Refused(f'{path} exists already: a work branch is opened in a new path')
    code, _, why = common.flow(git_flow, 'check-create', '--by', by, '--kind', kind, branch)
    if code != 0:
        raise (common.Usage if code == common.EXIT_USAGE else common.Refused)(why)
    refused = type_refused(branch, types if by == 'open' else None)
    if refused:
        raise common.Refused(refused)
    if common.git(source, 'show-ref', '-q', '--verify', f'refs/tags/{branch}', check=False).returncode == 0:
        raise common.Refused(f'{branch} is the name of a tag')
    parent = os.path.dirname(os.path.abspath(path))
    made_parent = not os.path.isdir(parent)
    os.makedirs(parent, exist_ok=True)
    try:
        result = create(source, url, branch, path, kind, git_flow, hook_command, remote, session, resume, checks,
                        scanner, env_files_from, index_driver, local_start=local_start)  # fmt: skip
    except (common.Refused, common.Usage, OSError, subprocess.SubprocessError) as error:
        remove_folder(path)
        if made_parent:
            try:
                os.rmdir(parent)
            except OSError:
                pass
        raise common.Refused(f'{error}; nothing was created') from error
    if not push_first:
        return result
    result['lines'] += first_push(path, remote, git_flow, branch, result['resumed'], hook_command, again)
    result['pushed'] = record.read(path)['pushed'] is not None
    return result


def type_refused(branch, types):
    """Why the branch is refused by a list of accepted work types applied on top of the git flow's answer, or None
    when it is accepted. The type compared is the word before the first "/" of the name (none with no "/"), never what
    the git flow's type prints, which may be a class of the branch. types None: nothing refused here."""
    if types is None:
        return None
    kind = branch.split('/', 1)[0] if '/' in branch else None
    if kind in types:
        return None
    accepted = ', '.join(types) or 'none'
    return f'{branch} is of the type {kind or "none"}, not one of the types accepted here: {accepted}'


def local_clone(source, url, path, remote, *options):
    """Clones the repository source at path, a local clone whose remote is url (named remote), its hooks folder its own.
    options: more options of git clone. The tags of source are never copied, and the remote.<remote>.tagOpt git keeps of
    that is removed, so a later fetch follows tags as in any clone; its <remote>/HEAD is deleted. The tracking refs are
    source's until fetch, which prunes, or drop_tracking."""
    common.git(os.path.dirname(os.path.abspath(path)), 'clone', '-q', '--local', '--no-tags', *options, '-o', remote,
               '-c', f'core.hooksPath={os.path.join(path, ".git", "hooks")}', source, path)  # fmt: skip
    common.git(path, 'remote', 'set-url', remote, url)
    common.git(path, 'config', '--local', '--unset-all', f'remote.{remote}.tagOpt')
    head = f'refs/remotes/{remote}/HEAD'
    if common.git(path, 'symbolic-ref', '-q', head, check=False).returncode == 0:
        common.git(path, 'update-ref', '--no-deref', '-d', head)


def fetch_tags(path, remote):
    """Fetches every tag of the remote into the path. Returns whether it worked."""
    return common.git(path, 'fetch', '-q', '--tags', remote, check=False, timeout=FETCH_TIMEOUT).returncode == 0


def drop_tracking(path, remote):
    """Deletes every tracking ref of the remote in the path, each named in a command of its own (a git guard reads no
    ref given on stdin)."""
    for ref in common.out(path, 'for-each-ref', '--format=%(refname)', f'refs/remotes/{remote}').splitlines():
        common.git(path, 'update-ref', '--no-deref', '-d', ref)


def flow_start(git_flow, repo, remote, kind, branch):
    """(base, start sha, where it comes from, the lines the git flow said beside its answer) of git_flow start for a
    branch; common.Refused with its reason. remote '': the local branches of repo."""
    code, said, why = common.flow(git_flow, 'start', '--repo', repo, '--remote', remote, '--kind', kind, branch)
    if code != 0 or not said:
        raise common.Refused(why)
    base, start, origin = (said.split() + ['', '', ''])[:3]
    beside = [] if why == 'the git flow exit 0' else why.splitlines()
    return base, start, origin, [line if line.startswith('attention: ') else f'attention: {line}' for line in beside]


def start_of(path, source, remote, kind, git_flow, branch):
    """flow_start of a branch in path, a local clone of source just fetched, the base on the remote. When the base the
    git flow gives is not on the remote (it read a local branch the clone got from source), the local branches of the
    clone are deleted and it is asked again: another base, which the remote has, is taken, one attention line; else
    common.Refused (no_base)."""

    def on_remote(base):
        """Whether the fetch found the base on the remote."""
        return common.rev(path, f'refs/remotes/{remote}/{base}') is not None

    first, failed = '', None
    try:
        found = flow_start(git_flow, path, remote, kind, branch)
        if on_remote(found[0]):
            return found
        first = found[0]
    except common.Refused as error:
        failed = error
    common.git(path, 'switch', '-q', '--detach', check=False)
    for name in common.out(path, 'for-each-ref', '--format=%(refname:short)', 'refs/heads').splitlines():
        common.git(path, 'branch', '-q', '-D', name, check=False)
    try:
        base, start, origin, lines = flow_start(git_flow, path, remote, kind, branch)
        if on_remote(base):
            if first:
                lines = [f'attention: {remote} has no {first}: {branch} starts from {base}, the base the git flow '
                         'names there', *lines]  # fmt: skip
            return base, start, origin, lines
        first = first or base
    except common.Refused as error:
        failed = failed or error
    if not first:
        try:
            first = flow_start(git_flow, source, '', kind, branch)[0]
        except common.Refused:
            raise failed from None
        if on_remote(first):
            raise failed
    raise common.Refused(no_base(remote, first, branch))


def no_base(remote, base, branch):
    """The refusal of a branch whose base the remote does not have: the branch asked and the two ways out."""
    return (f'{remote} has no {base}, the base of {branch}: create {base} there first, or choose a branch of another '
            'type')  # fmt: skip


def base_on_remote(source, url, remote, kind, git_flow, branch):
    """The base open would start the branch from, read as open reads it (start_of) in a clone of its own inside the git
    folder of source, removed after; common.Refused as start_of, or when the remote cannot be fetched."""
    tmp = tempfile.mkdtemp(prefix='workbranch-base.', dir=common.out(source, 'rev-parse', '--absolute-git-dir'))
    try:
        path = os.path.join(tmp, 'clone')
        local_clone(source, url, path, remote, '--no-checkout')
        if not fetch(path, remote) or not fetch_tags(path, remote):
            raise common.Refused(f'could not fetch {remote} ({url})')
        return start_of(path, source, remote, kind, git_flow, branch)[0]
    finally:
        remove_folder(tmp)


def default_base(source, kind, git_flow):
    """The default base of a work branch as the git flow gives it for a type of ORDINARY it knows, on the local
    branches of source; '' when it gives that type no start there, None when it knows none of them."""
    for word in ORDINARY:
        name = f'{word}/default-base'
        if push.flow_type(git_flow, name) in (None, 'permanent'):
            continue
        try:
            return flow_start(git_flow, source, '', kind, name)[0]
        except common.Refused:
            return ''
    return None


def stale_start(source, remote, kind, git_flow, branch, base, origin):
    """Why a branch may not start from the local base of source while the remote cannot be fetched, or None when it
    may: a type whose start is a permanent branch other than the default base of a work branch, whether that branch has
    a version yet or not, and a start the git flow gives as a version, wait for the remote."""
    default = default_base(source, kind, git_flow)
    if origin in TIPS and (default is None or base == default):
        return None
    kind_of = push.flow_type(git_flow, branch) or branch.split('/', 1)[0]
    return (f'could not fetch {base} from {remote}: a {kind_of}/ branch starts from the last version of {base} of the '
            'remote')  # fmt: skip


def create(source, url, branch, path, kind, git_flow, hook_command, remote, session, resume, checks, scanner,
           env_files_from, index_driver, *, local_start=False):  # fmt: skip
    """The steps of open before the first push (open removes the path when one fails); local_start: as open's."""
    lines = []
    local_clone(source, url, path, remote)
    # The tracking refs of a local clone are the source's, not the remote's: the fetch, which prunes, makes each the
    # remote's, so "on the remote" means what the remote has; with no fetch they are dropped. The tags are the remote's
    # alone, so the last version of a permanent branch is read from them.
    tracked = fetch(path, remote)
    fetched = tracked and fetch_tags(path, remote)
    if not fetched and not local_start:
        raise common.Refused(f'could not fetch {remote} ({url})')
    if not tracked:
        drop_tracking(path, remote)
    held = ''
    if fetched:
        done = common.git(path, 'ls-remote', remote, f'refs/tags/{branch}', f'refs/heads/{branch}', check=False,
                          timeout=60)  # fmt: skip
        if done.returncode != 0:
            why = (done.stderr or done.stdout).strip() or f'git ls-remote: exit {done.returncode}'
            raise common.Refused(f'could not read {remote}:\n{why}')
        held = done.stdout
    if fetched:
        base, start, origin, said = start_of(path, source, remote, kind, git_flow, branch)
    else:
        base, start, origin, said = flow_start(git_flow, source, '', kind, branch)
        refused = stale_start(source, remote, kind, git_flow, branch, base, origin)
        if refused:
            raise common.Refused(refused)
    lines += said
    given = start
    if not fetched:
        lines.append(f'attention: could not fetch {base} from {remote}; the branch starts from the local {base}')
    resumed = False
    if f'refs/tags/{branch}' in held:
        raise common.Refused(f'{branch} is the name of a tag on {remote}')
    if f'refs/heads/{branch}' in held:
        if not resume:
            raise common.Refused(f'{branch} is on {remote} already: choose another slug (or resume it)')
        start = common.rev(path, f'refs/remotes/{remote}/{branch}')
        if start is None:
            raise common.Refused(f'could not fetch {branch} from {remote}')
        resumed, origin = True, 'remote'
    elif resume:
        lines.append(f'attention: {branch} is not on {remote}: it starts from {base}')
    common.git(path, 'switch', '-q', '--no-track', '-c', branch, start)
    others = [n for n in common.out(path, 'for-each-ref', '--format=%(refname:short)', 'refs/heads').splitlines()]
    for name in others:
        if name != branch:
            common.git(path, 'branch', '-q', '-D', name)
    record.write(path, base=base, session=session, kind=kind, leave=list(checks), scanner=scanner, pushed=None,
                 start=given or None)  # fmt: skip
    hooks.install(path, hook_command)
    if env_files_from:
        lines += [f'copied: {rel}' for rel in copy_env_files(env_files_from, path)]
    if index_driver:
        configure_index_driver(path, *index_driver)
    return {'branch': branch, 'base': base, 'start': start, 'from': origin, 'resumed': resumed, 'pushed': False,
            'lines': lines}  # fmt: skip


def open_release(
    source,
    url,
    sha,
    path,
    *,
    target,
    hook_command,
    remote,
    session=None,
    checks=leave.CHECKS,
    scanner=None,
    env_files_from=None,
    index_driver=None,
    fields=None,
):
    """Opens a release path at path: a local clone of the repository source whose remote is url (named remote), HEAD
    detached at sha, a commit some branch of the remote holds (after a fetch), and no local branch. Records, in the
    release section, base=target (the permanent branch the publication moves), flow=target, kind=release, the
    session, the checks of what leaves, the scanner, start=sha and the caller's fields (a dict of its record keys);
    installs the hooks; copies the env files and configures the index merge driver as open does. Pushes nothing. Any
    failure removes what it created and raises common.Refused. Returns {'sha', 'lines'}."""
    if os.path.lexists(path):
        raise common.Refused(f'{path} exists already: a release path is opened in a new path')
    parent = os.path.dirname(os.path.abspath(path))
    made_parent = not os.path.isdir(parent)
    os.makedirs(parent, exist_ok=True)
    try:
        lines = []
        local_clone(source, url, path, remote, '--no-checkout')
        if not fetch(path, remote) or not fetch_tags(path, remote):
            raise common.Refused(f'could not fetch {remote} ({url})')
        full = common.rev(path, sha)
        if full is None:
            raise common.Refused(f'--at {sha} is no commit of {source}')
        held = common.out(path, 'for-each-ref', '--contains', full, '--format=%(refname)', f'refs/remotes/{remote}',
                          check=False)  # fmt: skip
        if not held:
            raise common.Refused(f'{full[:12]} is on no branch of {remote}: a release path starts from a commit the '
                                 f'remote holds')  # fmt: skip
        common.git(path, 'checkout', '-q', '--detach', full)
        for name in common.out(path, 'for-each-ref', '--format=%(refname:short)', 'refs/heads').splitlines():
            if name:
                common.git(path, 'branch', '-q', '-D', name)
        record.write_release(path, base=target, flow=target, kind=record.RELEASE_KIND, session=session,
                             leave=list(checks), scanner=scanner, start=full, **(fields or {}))  # fmt: skip
        hooks.install(path, hook_command)
        if env_files_from:
            lines += [f'copied: {rel}' for rel in copy_env_files(env_files_from, path)]
        if index_driver:
            configure_index_driver(path, *index_driver)
    except (common.Refused, common.Usage, OSError, subprocess.SubprocessError) as error:
        remove_folder(path)
        if made_parent:
            try:
                os.rmdir(parent)
            except OSError:
                pass
        raise common.Refused(f'{error}; nothing was created') from error
    return {'sha': full, 'lines': lines}


def release_status(path, remote, *, refresh=True):
    """The status of a release path: {'branch': None, 'base', 'flow', 'head' (the sha of HEAD), 'ahead' (commits of
    HEAD not in <remote>/<base>, None when unknown), 'not_pushed', 'uncommitted', 'in_base' (HEAD in
    <remote>/<base>), 'fetched', 'session', 'detached', 'merging', 'record' (the record)}. refresh False: no fetch."""
    rec = record.read(path)
    base = rec['base']
    fetched = fetch(path, remote) if refresh else False
    tracking = f'refs/remotes/{remote}/{base}'
    head = common.rev(path, 'HEAD')
    done = common.git(path, 'rev-list', '--count', f'{tracking}..HEAD', check=False)
    dirty = common.git(path, 'status', '--porcelain', check=False).stdout
    return {
        'branch': None,
        'base': base,
        'flow': rec.get('flow'),
        'head': head,
        'ahead': int(done.stdout.strip()) if done.returncode == 0 else None,
        'not_pushed': len(off_remote(path, remote)),
        'uncommitted': len([line for line in dirty.splitlines() if line]),
        'in_base': bool(head and common.rev(path, tracking) and common.is_ancestor(path, head, tracking)),
        'fetched': fetched,
        'session': rec.get('session'),
        'detached': common.git(path, 'symbolic-ref', '-q', 'HEAD', check=False).returncode != 0,
        'merging': merging(path),
        'record': rec,
    }


def release_close(path, remote, *, refresh=True):
    """What closing a release path would lose, as close gives it ({'lose', 'delete', 'sha'}): its files not committed,
    its stashes, and its HEAD when it is not in <remote>/<base> after the publication (after a fetch; refresh False: as
    of the last fetch), "<name>: its version commit is not in <remote>/<base>", <name> the path's folder name. Nothing
    to delete on the remote: a release path has no branch."""
    rec = record.read(path)
    base = rec['base']
    why = unfetched(path, remote) if refresh else ''
    if why:
        return {'lose': [unknown_remote(remote, why)], 'delete': [], 'sha': None}
    lose = not_kept(path)
    tracking = f'refs/remotes/{remote}/{base}'
    head = common.rev(path, 'HEAD')
    if not head or not common.rev(path, tracking) or not common.is_ancestor(path, head, tracking):
        lose.append(f'{os.path.basename(path)}: its version commit is not in {remote}/{base}')
    return {'lose': lose, 'delete': [], 'sha': None}


def not_kept(path):
    """What the folder of a path alone holds, one line each: files not committed, stashes."""
    lose = []
    if common.out(path, 'status', '--porcelain', check=False):
        lose.append('files changed and not committed')
    if common.out(path, 'stash', 'list', check=False):
        lose.append('a stash')
    return lose


def first_push(path, remote, git_flow, branch, resumed, hook_command=None, again=None):
    """After open: a resumed branch tracks the remote and records its sha as pushed; a new one is pushed. Returns the
    lines to show; a failed push is an attention line, never a failure. hook_command, again: as push.push takes them."""
    if resumed:
        common.git(path, 'branch', '-q', f'--set-upstream-to={remote}/{branch}')
        sha = common.rev(path, 'HEAD')
        record.write(path, pushed=sha)
        return [f'resumed: {branch} from {remote} ({sha[:12]})']
    try:
        push.push(path, remote, git_flow, hook_command, again)
    except common.Refused as error:
        return [str(error), f'attention: the first push of {branch} failed (above); the next commit pushes it again']
    if common.rev(path, f'refs/remotes/{remote}/{branch}'):
        common.git(path, 'branch', '-q', f'--set-upstream-to={remote}/{branch}', check=False)
    return [f'pushed: {branch}']


def status(path, remote, *, refresh=True):
    """The status of the work branch at path: {'branch', 'base' (None when its record lost it: 'in_base' is None
    then), 'ahead' (commits not in <remote>/<base>, None when unknown), 'not_pushed' (commits of HEAD and
    the local branches no tracking ref of the remote has: a detached HEAD counts), 'uncommitted', 'in_base', 'fetched'
    (False: as of the last fetch), 'session' (the record's, or None), 'detached' (HEAD names no branch), 'merging' (the
    sha of a merge started and not committed, MERGE_HEAD, or None), 'held' (the commit held recorded, or None)}.
    refresh False: no fetch (no ref moved), what the path knows of the remote.
    A release path: release_status. Raises record.NotAWorkBranch for a path that is no work branch path."""
    rec = record.read(path)
    branch, base = rec['branch'], rec['base']
    if branch is None:
        return release_status(path, remote, refresh=refresh)
    fetched = fetch(path, remote) if refresh else False
    done = common.git(path, 'rev-list', '--count', f'refs/remotes/{remote}/{base}..refs/heads/{branch}', check=False)
    ahead = int(done.stdout.strip()) if done.returncode == 0 and base else None
    dirty = common.git(path, 'status', '--porcelain', check=False).stdout
    in_base = common.is_ancestor(path, f'refs/heads/{branch}', f'refs/remotes/{remote}/{base}') if base else None
    return {
        'branch': branch,
        'base': base,
        'ahead': ahead,
        'not_pushed': len(off_remote(path, remote)),
        'uncommitted': len([line for line in dirty.splitlines() if line]),
        'in_base': in_base,
        'fetched': fetched,
        'session': rec.get('session'),
        'detached': common.git(path, 'symbolic-ref', '-q', 'HEAD', check=False).returncode != 0,
        'merging': merging(path),
        'held': rec.get('held'),
    }


def merging(path):
    """The sha of the merge started in the path and not committed (its MERGE_HEAD), or None."""
    return common.rev(path, 'MERGE_HEAD')


def carry(path, sha):
    """Starts the merge of sha into the path's branch, never committed (git merge --no-ff --no-commit), for the
    session to finish. Returns the files in conflict, sorted ([] when it merged cleanly). Raises common.Refused when
    the merge could not start (nothing in progress then)."""
    done = common.git(path, 'merge', '-q', '--no-ff', '--no-commit', sha, check=False, timeout=FETCH_TIMEOUT)
    conflicts = sorted(common.out(path, 'diff', '--name-only', '--diff-filter=U', check=False).splitlines())
    if done.returncode != 0 and not conflicts:
        said = (done.stderr or done.stdout).strip()
        raise common.Refused(f'the merge of {sha} could not start: {said}')
    return conflicts


def held_tip(path, rec, repo, base):
    """The tip of the branch of a record when its held commit stands for it in base (a ref or branch of repo): the
    branch still at the commit held recorded (held-tip) and the held commit in base; else None (nothing held, a branch
    that moved since, a held commit base does not hold)."""
    sha, tip, branch = rec.get('held'), rec.get('held-tip'), rec.get('branch')
    if not sha or not tip or not branch or not repo or not base or common.rev(path, f'refs/heads/{branch}') != tip:
        return None
    return tip if common.is_ancestor(repo, sha, base) else None


def close(path, remote, *, base_in=None, refresh=True):
    """What closing the work branch path would lose, and what to delete on the remote once its folder is gone:
    {'lose': [reason...], 'delete': [(url, branch)], 'sha': <the branch's tip, judged merged, or None>}. Empty lose:
    it may close. Its branch goes on the remote only
    when it is in <remote>/<base> and the remote has it. base_in: (repository, label): the branch is judged in the
    local <base> of that repository (the source it was cloned from; none given: it is in no base), with no fetch, the
    line naming the label; None judges it in <remote>/<base> after a fetch (refresh False: with no fetch, no ref
    moved, as of the last fetch). A release path: release_close (base_in not used: it is judged on the remote).
    A branch still at the commit its record's held was recorded at, the held commit in that base: in its base, its
    commits up to there as on the remote (held_tip)."""
    try:
        rec = record.read(path)
    except common.Refused as error:
        return {'lose': [str(error)], 'delete': [], 'sha': None}
    branch, base = rec['branch'], rec['base']
    if branch is None:
        return release_close(path, remote, refresh=refresh)
    why = unfetched(path, remote) if base_in is None and refresh else ''
    if why:
        return {'lose': [unknown_remote(remote, why)], 'delete': [], 'sha': None}
    lose = not_kept(path)
    if base_in is not None:
        took = held_tip(path, rec, base_in[0], base)
    else:
        took = held_tip(path, rec, path, f'refs/remotes/{remote}/{base}' if base else None)
    if off_remote(path, remote, took):
        lose.append('commits not on the remote')
    delete = []
    if base_in is not None:
        repo, label = base_in
        sha = common.rev(path, f'refs/heads/{branch}')
        if not repo or not base or not sha or not (took or common.is_ancestor(repo, sha, base)):
            lose.append(f'{branch} is not in {base} of {label}')
        elif common.rev(path, f'refs/remotes/{remote}/{branch}'):
            delete.append((common.out(path, 'remote', 'get-url', remote, check=False), branch))
    elif not base:
        lose.append(f'{branch} records no base: whether it was merged cannot be judged')
    elif not took and not common.is_ancestor(path, f'refs/heads/{branch}', f'refs/remotes/{remote}/{base}'):
        lose.append(f'{branch} is not in {remote}/{base}')
    elif common.rev(path, f'refs/remotes/{remote}/{branch}'):
        url = common.out(path, 'remote', 'get-url', remote, check=False)
        delete.append((url, branch))
    return {'lose': lose, 'delete': delete, 'sha': common.rev(path, f'refs/heads/{branch}') if delete else None}


def remove_folder(folder):
    """Deletes a folder: what it holds made writable for the owner first (a read-only tree), never following a
    symbolic link out of it (a folder that is itself a link is only unlinked). A folder whose parent cannot be written
    could never go: nothing of it is deleted. Returns whether it is all gone."""
    parent = os.path.dirname(os.path.abspath(folder))
    if os.path.lexists(folder) and not os.access(parent, os.W_OK):
        return False
    if os.path.islink(folder):
        os.unlink(folder)
        return not os.path.lexists(folder)
    if not os.path.lexists(folder):
        return True
    for current, dirs, files in os.walk(folder, followlinks=False):
        for name in [current, *(os.path.join(current, d) for d in dirs), *(os.path.join(current, f) for f in files)]:
            try:
                mode = os.lstat(name).st_mode
                if not stat.S_ISLNK(mode):
                    extra = stat.S_IRWXU if stat.S_ISDIR(mode) else stat.S_IRUSR | stat.S_IWUSR
                    os.chmod(name, stat.S_IMODE(mode) | extra)
            except OSError:
                pass
    shutil.rmtree(folder, ignore_errors=True)
    return not os.path.lexists(folder)


def is_work_branch(git_flow, branch):
    """Whether the git flow gives the name a work type (never permanent, never no type)."""
    return push.flow_type(git_flow, branch) not in (None, 'permanent')


def pending_file(folder):
    """The file beside a work folder that keeps the merged branches its close still has to delete on their remotes."""
    return os.path.join(os.path.dirname(folder), PENDING.format(name=os.path.basename(folder)))


def pending_deletions(folder):
    """The deletions an earlier close of the folder left to do: [(url, branch, sha)], sha the tip judged merged then;
    [] when there is none or it cannot be read."""
    try:
        with builtins.open(pending_file(folder), encoding='utf-8') as handle:  # life.open is the work branch's
            items = json.load(handle)
        return [(str(i['url']), str(i['branch']), str(i['sha'])) for i in items]
    except (OSError, ValueError, TypeError, KeyError):
        return []


def pending_sources(folder):
    """The repositories the paths of an earlier close of the folder were cloned from, kept with the deletions it left
    to do: {url: source}, a URL with no source known left out; {} when there is none or it cannot be read."""
    try:
        with builtins.open(pending_file(folder), encoding='utf-8') as handle:
            items = json.load(handle)
        return {str(i['url']): str(i['source']) for i in items if i.get('source')}
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return {}


def remember_deletions(folder, deletions, sources=None):
    """Keeps, beside the folder, the merged branches to delete once it is gone ([(url, branch, sha)]), with those an
    earlier close left, so a close that deletes the folder only in part still deletes them when run again, even when
    the records of its clones went with it. sources: {url: the repository its path was cloned from}, kept with them
    (pending_sources). Returns whether they were kept."""
    items = {(url, branch): sha for url, branch, sha in pending_deletions(folder)}
    items.update({(url, branch): sha for url, branch, sha in deletions if sha})
    known = {**pending_sources(folder), **{url: source for url, source in (sources or {}).items() if source}}
    data = []
    for (url, branch), sha in sorted(items.items()):
        source = {'source': known[url]} if url in known else {}
        data.append({'url': url, 'branch': branch, 'sha': sha, **source})
    try:
        with builtins.open(pending_file(folder), 'w', encoding='utf-8') as handle:
            json.dump(data, handle)
    except OSError:
        return False
    return True


def forget_deletions(folder):
    """Removes the file of the deletions left to do beside the folder (none: nothing)."""
    try:
        os.remove(pending_file(folder))
    except FileNotFoundError:
        pass


def leased_deletion(repo, where, branch, sha):
    """Deletes refs/heads/<branch> on where (a remote name of repo, or a URL) only while it holds sha: git push
    --force-with-lease=refs/heads/<branch>:<sha> <where> :refs/heads/<branch>, the one forced push of this library (a
    deletion under a lease on a known sha, never an update, never a permanent branch or a tag: the callers check the
    branch first). Returns whether git deleted it."""
    return leased_deletion_error(repo, where, branch, sha) is None


def leased_deletion_error(repo, where, branch, sha):
    """leased_deletion, returning None when git deleted the branch, else git's own message (its exit when it printed
    nothing), so a caller can say why a deletion failed (a lease the remote no longer holds, a permission, a protected
    ref, the network)."""
    done = common.git(repo, 'push', '-q', f'--force-with-lease=refs/heads/{branch}:{sha}', where,
                      f':refs/heads/{branch}', check=False, timeout=120)  # fmt: skip
    if done.returncode == 0:
        return None
    return (done.stderr or done.stdout).strip() or f'exit {done.returncode}'


def held_on(repo, where, branch):
    """The sha where (a remote name of repo, or a URL) holds for refs/heads/<branch>: '' when it has none, None when
    it cannot be read."""
    return held_or_why(repo, where, branch)[0]


def held_or_why(repo, where, branch):
    """(held_on, '' or what git said when it cannot be read)."""
    done = common.git(repo, 'ls-remote', where, f'refs/heads/{branch}', check=False, timeout=60)
    if done.returncode != 0:
        return None, said_by_git(done, 'ls-remote')
    return done.stdout.split()[0] if done.stdout.strip() else '', ''


def delete_remote_branch(source, url, branch, git_flow, sha=None):
    """Deletes a merged work branch on the remote url, from the repository source (its path gone), never a permanent
    branch or a tag. sha: the tip a close judged merged; the branch is then deleted only while the remote holds that
    tip, under a lease on it (leased_deletion), so a commit pushed there since stays; a deletion git refuses while the
    remote still holds that tip (a permission, a protected ref, the network) is told apart, git's message in its line.
    No sha: a plain push --delete. Returns (deleted, line)."""
    if not url or not is_work_branch(git_flow, branch):
        return (
            False,
            f'attention: {branch} was not deleted on the remote: not a work branch or no URL; delete it by hand',
        )
    if sha:
        held = held_on(source, url, branch)
        if held == '':
            return True, f'not on the remote: {branch}'
        if held is None:
            return False, f'attention: the remote of {branch} cannot be read: it stays; run the close again'
        moved = f'attention: {branch} moved on the remote since it was judged merged: it stays'
        if held != sha:
            return False, moved
        failed = leased_deletion_error(source, url, branch, sha)
        if failed is None:
            return True, f'deleted on the remote: {branch} (it is merged)'
        # The deletion failed: the remote read again tells a branch that moved (or went) since from a deletion git
        # refused for another reason (a permission, a protected ref, the network), whose message is given.
        now = held_on(source, url, branch)
        if now == '':
            return True, f'not on the remote: {branch}'
        if now is not None and now != sha:
            return False, moved
        return False, (
            f'attention: {branch} could not be deleted on the remote: it stays; run the close again:\n{failed}'
        )
    done = common.git(source, 'push', '-q', url, '--delete', f'refs/heads/{branch}', check=False, timeout=120)
    if done.returncode == 0:
        return True, f'deleted on the remote: {branch} (it is merged)'
    return False, f'attention: could not delete {branch} on the remote; it is merged, delete it by hand'


def delete_tracking_ref(source, url, remote, branch):
    """Deletes refs/remotes/<remote>/<branch> in the repository source, once the branch is gone from the remote url (a
    deletion pushed to a URL moves no tracking ref). Nothing to do when the ref is absent, or when <remote> of source
    is not url: its tracking refs are then of another repository. Returns None, or git's message when the ref could
    not be deleted."""
    if common.out(source, 'remote', 'get-url', remote, check=False) != url:
        return None
    tracking = f'refs/remotes/{remote}/{branch}'
    if common.git(source, 'rev-parse', '-q', '--verify', tracking, check=False).returncode != 0:
        return None
    done = common.git(source, 'update-ref', '--no-deref', '-d', tracking, check=False)
    if done.returncode == 0:
        return None
    return (done.stderr or done.stdout).strip() or f'exit {done.returncode}'


def start_over(path, remote, git_flow):
    """What a start over of the work branch of path deletes on the remote, checked, with nothing changed:
    {'branch', 'held'}, held the sha the remote holds for the branch, which is the sha this path pushed last (record
    key pushed), or '' when the remote no longer has the branch. Raises common.Refused, saying why, when the branch is
    not a work branch, the remote cannot be read, the remote holds another sha (a commit pushed from elsewhere), or
    the path records no sha it pushed while the remote holds the branch (then with the command for a person to check
    and delete it)."""
    rec = record.read(path)
    branch = rec['branch']
    if branch is None:
        raise common.Refused(f'{path} is a release path: it has no branch to delete; discard it')
    if not is_work_branch(git_flow, branch):
        raise common.Refused(f'{branch} is not a work branch: never deleted')
    if not common.out(path, 'remote', 'get-url', remote, check=False):
        raise common.Refused(f'{path} has no remote {remote}')
    held, why = held_or_why(path, remote, branch)
    if held is None:
        raise common.Refused(f'{remote} cannot be read: {branch} stays; nothing was deleted ({why})')
    if not held:
        return {'branch': branch, 'held': ''}
    quoted = shlex.quote(path)
    where = f'git -C {quoted}'
    if not rec['pushed']:
        raise common.Refused(
            f'{branch} is on the remote ({held[:12]}) and {path} records no sha it pushed: what it holds may have '
            f'been pushed from elsewhere, so this script does not delete it. A person checks it ({where} log '
            f'{shlex.quote(remote)}/{branch}), deletes it in a terminal if it may go:\n'
            f'  {where} push {shlex.quote(remote)} --delete refs/heads/{branch}\n'
            f'then runs the start over again; nothing was deleted'
        )
    if held != rec['pushed']:
        raise common.Refused(
            f'{branch} on the remote ({held[:12]}) is not what {path} pushed last ({rec["pushed"][:12]}): a commit '
            f'was pushed there from elsewhere. A person checks it ({where} fetch {shlex.quote(remote)}, then {where} '
            f'log {shlex.quote(remote)}/{branch}); nothing was deleted'
        )
    return {'branch': branch, 'held': held}
