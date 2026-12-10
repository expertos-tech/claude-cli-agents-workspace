"""The life of a work branch path: open (new, or resumed from the remote), status, what closing would lose, the
deletion of its folder, of its merged branch on the remote, and the start over.

Everything it works on is given: the source repository, the remote URL and name, the branch, the path, the kind of
the repository in the git flow, the path of git-flow.py, the hook command, the folder of the env files, the index
merge driver. The type, base and start of a branch are the git flow's (git-flow.py check-create and start); the
naming of the work folder, the request and the transition commits are not here.
"""

import os
import shutil
import stat
import subprocess

from . import common, hooks, leave, push, record

FETCH_TIMEOUT = 120
ENV_NAMES = ('.env', 'local.settings.json')
ENV_PRUNE = ('.git', 'node_modules', '.terraform')


def fetch(path, remote):
    """Fetches the remote into the path, pruning the tracking refs of branches it no longer has, so "on the remote"
    means what it has now. Returns whether it worked."""
    return common.git(path, 'fetch', '-q', '--prune', remote, check=False, timeout=FETCH_TIMEOUT).returncode == 0


def off_remote(path, remote):
    """The commits of HEAD and of the local branches that no tracking ref of the remote has."""
    done = common.git(path, 'rev-list', 'HEAD', '--branches', '--not', f'--remotes={remote}', check=False)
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
    """Configures the merge driver of the index in the path's own configuration through the product's shell function
    index_driver_configure of lib (lib/index-driver.sh, given), with index_py the path of index.py. Raises
    common.Refused when it fails."""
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
    remote='origin',
    session=None,
    resume=False,
    checks=leave.CHECKS,
    scanner=None,
    env_files_from=None,
    index_driver=None,
    local_start=False,
):
    """Opens the work branch branch at path, a local clone of the repository source whose remote is url (named
    remote), as the git flow decides (git-flow.py check-create --by open and start --kind kind). resume: a branch the
    remote has already is gone on from there (without it, refused). Records base, session, kind, the checks of what
    leaves and the scanner; installs the hooks (hook_command, an argv); copies the env files of env_files_from (a
    folder) and configures the index merge driver (index_driver: (lib/index-driver.sh, index.py)) when given; then
    pushes the branch (a failed first push is an attention line). local_start: when the remote cannot be fetched, the
    branch starts from the local base of source (git-flow.py start --repo source with no remote), with an attention
    line, instead of a refusal; the caller gives it only for a branch that may start from a local branch, never one
    that starts from a version of the remote. Any failure before that push removes what it created and raises
    common.Refused. Returns {'branch', 'base', 'start', 'from', 'resumed', 'pushed', 'lines'}."""
    if os.path.lexists(path):
        raise common.Refused(f'{path} exists already: a work branch is opened in a new path')
    code, _, why = common.flow(git_flow, 'check-create', '--by', 'open', '--kind', kind, branch)
    if code != 0:
        raise (common.Usage if code == common.EXIT_USAGE else common.Refused)(why)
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
    result['lines'] += first_push(path, remote, git_flow, branch, result['resumed'])
    result['pushed'] = record.read(path)['pushed'] is not None
    return result


def create(source, url, branch, path, kind, git_flow, hook_command, remote, session, resume, checks, scanner,
           env_files_from, index_driver, *, local_start=False):  # fmt: skip
    """The steps of open before the first push (open removes the path when one fails); local_start: as open's."""
    lines = []
    common.git(os.path.dirname(os.path.abspath(path)), 'clone', '-q', '--local', '-o', remote,
               '-c', f'core.hooksPath={os.path.join(path, ".git", "hooks")}', source, path)  # fmt: skip
    common.git(path, 'remote', 'set-url', remote, url)
    # The tracking refs and tags of a local clone are the source's, not the remote's: dropped, so "on the remote"
    # means what the remote has, and the last version of a permanent branch is read from the remote's tags.
    refs = common.out(path, 'for-each-ref', '--format=%(refname)', f'refs/remotes/{remote}', 'refs/tags')
    if refs:
        common.git(
            path, 'update-ref', '--no-deref', '--stdin', stdin=''.join(f'delete {ref}\n' for ref in refs.splitlines())
        )
    fetched = fetch(path, remote) and common.git(path, 'fetch', '-q', '--tags', remote, check=False,
                                                 timeout=FETCH_TIMEOUT).returncode == 0  # fmt: skip
    if not fetched and not local_start:
        raise common.Refused(f'could not fetch {remote} ({url})')
    held = ''
    if fetched:
        done = common.git(path, 'ls-remote', remote, f'refs/tags/{branch}', f'refs/heads/{branch}', check=False,
                          timeout=60)  # fmt: skip
        if done.returncode != 0:
            raise common.Refused(f'could not read {remote}')
        held = done.stdout
    start_repo, start_remote = (path, remote) if fetched else (source, '')
    code, said, why = common.flow(git_flow, 'start', '--repo', start_repo, '--remote', start_remote, '--kind', kind,
                                  branch)  # fmt: skip
    if code != 0:
        raise common.Refused(why)
    base, start, origin = (said.split() + ['', '', ''])[:3]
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
    record.write(path, base=base, session=session, kind=kind, leave=list(checks), scanner=scanner, pushed=None)
    hooks.install(path, hook_command)
    if env_files_from:
        lines += [f'copied: {rel}' for rel in copy_env_files(env_files_from, path)]
    if index_driver:
        configure_index_driver(path, *index_driver)
    return {'branch': branch, 'base': base, 'start': start, 'from': origin, 'resumed': resumed, 'pushed': False,
            'lines': lines}  # fmt: skip


def first_push(path, remote, git_flow, branch, resumed):
    """After open: a resumed branch tracks the remote and records its sha as pushed; a new one is pushed. Returns the
    lines to show; a failed push is an attention line, never a failure."""
    if resumed:
        common.git(path, 'branch', '-q', f'--set-upstream-to={remote}/{branch}')
        sha = common.rev(path, 'HEAD')
        record.write(path, pushed=sha)
        return [f'resumed: {branch} from {remote} ({sha[:12]})']
    try:
        push.push(path, remote, git_flow)
    except common.Refused as error:
        return [str(error), f'attention: the first push of {branch} failed (above); the next commit pushes it again']
    if common.rev(path, f'refs/remotes/{remote}/{branch}'):
        common.git(path, 'branch', '-q', f'--set-upstream-to={remote}/{branch}', check=False)
    return [f'pushed: {branch}']


def status(path, remote):
    """The status of the work branch at path: {'branch', 'base', 'ahead' (commits not in <remote>/<base>, None when
    unknown), 'not_pushed', 'uncommitted', 'in_base', 'fetched' (False: as of the last fetch)}."""
    rec = record.read(path)
    branch, base = rec['branch'], rec['base']
    fetched = fetch(path, remote)
    done = common.git(path, 'rev-list', '--count', f'refs/remotes/{remote}/{base}..refs/heads/{branch}', check=False)
    ahead = int(done.stdout.strip()) if done.returncode == 0 and base else None
    dirty = common.git(path, 'status', '--porcelain', check=False).stdout
    in_base = bool(base) and common.is_ancestor(path, f'refs/heads/{branch}', f'refs/remotes/{remote}/{base}')
    return {
        'branch': branch,
        'base': base,
        'ahead': ahead,
        'not_pushed': len(off_remote(path, remote)),
        'uncommitted': len([line for line in dirty.splitlines() if line]),
        'in_base': in_base,
        'fetched': fetched,
    }


def close(path, remote, *, base_in=None):
    """What closing the work branch path would lose, and what to delete on the remote once its folder is gone:
    {'lose': [reason...], 'delete': [(url, branch)]}. Empty lose: it may close. Its branch goes on the remote only
    when it is in <remote>/<base> and the remote has it. base_in: (repository, label): the branch is judged in the
    local <base> of that repository (the source it was cloned from; none given: it is in no base), with no fetch, the
    line naming the label; None judges it in <remote>/<base> after a fetch."""
    try:
        rec = record.read(path)
    except common.Refused as error:
        return {'lose': [str(error)], 'delete': []}
    branch, base = rec['branch'], rec['base']
    if base_in is None and not fetch(path, remote):
        return {'lose': [f'{remote} could not be fetched: what the remote has is unknown'], 'delete': []}
    lose = []
    if common.out(path, 'status', '--porcelain', check=False):
        lose.append('files changed and not committed')
    if common.out(path, 'stash', 'list', check=False):
        lose.append('a stash')
    if off_remote(path, remote):
        lose.append('commits not on the remote')
    delete = []
    if base_in is not None:
        repo, label = base_in
        sha = common.rev(path, f'refs/heads/{branch}')
        if not repo or not base or not sha or not common.is_ancestor(repo, sha, base):
            lose.append(f'{branch} is not in {base} of {label}')
        elif common.rev(path, f'refs/remotes/{remote}/{branch}'):
            delete.append((common.out(path, 'remote', 'get-url', remote, check=False), branch))
    elif not base or not common.is_ancestor(path, f'refs/heads/{branch}', f'refs/remotes/{remote}/{base}'):
        lose.append(f'{branch} is not in {remote}/{base}')
    elif common.rev(path, f'refs/remotes/{remote}/{branch}'):
        url = common.out(path, 'remote', 'get-url', remote, check=False)
        delete.append((url, branch))
    return {'lose': lose, 'delete': delete}


def remove_folder(folder):
    """Deletes a folder: what it holds made writable for the owner first (a read-only tree), never following a
    symbolic link out of it (a folder that is itself a link is only unlinked). Returns whether it is all gone."""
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


def delete_remote_branch(source, url, branch, git_flow):
    """Deletes a merged work branch on the remote url, from the repository source (its path gone): a plain push
    --delete of refs/heads/<branch>, never forced, never a permanent branch or a tag. Returns (deleted, line)."""
    if not url or not is_work_branch(git_flow, branch):
        return (
            False,
            f'attention: {branch} was not deleted on the remote: not a work branch or no URL; delete it by hand',
        )
    done = common.git(source, 'push', '-q', url, '--delete', f'refs/heads/{branch}', check=False, timeout=120)
    if done.returncode == 0:
        return True, f'deleted on the remote: {branch} (it is merged)'
    return False, f'attention: could not delete {branch} on the remote; it is merged, delete it by hand'


def start_over(path, remote, git_flow):
    """Deletes the work branch of path on the remote for a start over, with a lease on the sha this path pushed last
    (the record's pushed, only that: a commit pushed there from elsewhere is never deleted). Returns the line of what
    happened; raises common.Refused when the branch stays."""
    rec = record.read(path)
    branch = rec['branch']
    if not is_work_branch(git_flow, branch):
        raise common.Refused(f'{branch} is not a work branch: never deleted')
    url = common.out(path, 'remote', 'get-url', remote, check=False)
    if not url:
        raise common.Refused(f'{path} has no remote {remote}')
    done = common.git(path, 'ls-remote', url, f'refs/heads/{branch}', check=False, timeout=60)
    if done.returncode != 0:
        raise common.Refused(f'the remote cannot be read: {branch} stays')
    if not done.stdout.strip():
        return f'not on the remote: {branch}'
    if not rec['pushed']:
        raise common.Refused(
            f'{path} records no sha it pushed: {branch} stays on the remote, since what it holds may have been pushed '
            f'from elsewhere; a person checks it (git log {remote}/{branch}) and deletes it by hand (git push {remote} '
            f'--delete {branch}), then closes again; or the work goes on in this path'
        )
    lease = f'--force-with-lease=refs/heads/{branch}:{rec["pushed"]}'
    done = common.git(path, 'push', '-q', lease, url, f':refs/heads/{branch}', check=False, timeout=120)
    if done.returncode != 0:
        raise common.Refused(
            f'{branch} could not be deleted on the remote (a commit pushed there from elsewhere, or the remote '
            f'refused): it stays'
        )
    return f'deleted on the remote: {branch} (start over)'
