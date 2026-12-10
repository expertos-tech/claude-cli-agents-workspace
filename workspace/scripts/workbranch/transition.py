"""The commit of a move of the index (a transition commit) in the repository that holds the data root, and its push.

A transition commit moves items of the index of a data root (index.py: start, put back, drop, archive...) in one
commit of the repository holding it, on <branch>, sitting right on <remote>/<branch> as a fetch just read it, and
pushes it by a plain fast-forward, never forced. The data root is a folder of the repository (data_root 'maintainers'
in it) or the repository itself (data_root '.'). Everything comes as a parameter: the repository, the data root, the
branch, the remote, the title and body, the checks, the operation and the path of index.py.

The order (commit): fetch; the checks of the repository (on <branch>, nothing uncommitted in it, equal to
<remote>/<branch>, an index there) and the caller's checks, on a copy of the remote's data root; then the operation
writes the move, the data root is committed (only what the operation wrote: the repository was clean), HEAD checked
before the commit, after it (one commit on the base) and before the push; the commit checked by index.py shape (that
move and nothing else); then the push of that commit by its sha. Anything wrong: rolled back (only what the operation
wrote, never a commit it did not make) and refused. <remote>/<branch> moved during the push and still holding the
base: <branch> is fast-forwarded to it and everything is made again, once.

Test seam: the parameter hook of commit, a callable hook(moment) run at AFTER_CHECKS, AFTER_OPERATION, BEFORE_COMMIT,
BEFORE_PUSH and AT_PUSH (after the last check of HEAD, before git push), as another operation moving the repository
would; only tests pass it, and its result is ignored: the checks after it judge.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile

from . import common

MARKER = '[#automatic-agent-commit]'
MOMENTS = ('AFTER_CHECKS', 'AFTER_OPERATION', 'BEFORE_COMMIT', 'BEFORE_PUSH', 'AT_PUSH')


class Move:
    """What an operation of a transition commit wrote, filled by the operation itself: items (the kind:name of the
    items it moves, set as soon as it knows them, before it writes, so a rollback finds their files), shape (the
    arguments of index.py shape after the commit: the items and options such as --to <status>), title and body (the
    caller's, which the operation may replace), and nothing (True when there is nothing to move: nothing is
    committed)."""

    def __init__(self, title, body=''):
        """A move with the caller's title and body, no items yet."""
        self.title = title
        self.body = body
        self.items = []
        self.shape = []
        self.nothing = False

    def message(self, agent_marker):
        """The commit message: the title, the body when there is one, and MARKER last when agent_marker."""
        msg = self.title
        if self.body:
            msg += '\n\n' + self.body
        if agent_marker:
            msg += '\n\n' + MARKER
        return msg


def index_run(index_py, data, *args):
    """Runs python3 -I -B <index_py> --root <data> <args> and returns its CompletedProcess (text, captured)."""
    python = sys.executable or 'python3'
    return subprocess.run(
        [python, '-I', '-B', index_py, '--root', data, *args],
        capture_output=True,
        text=True,
        check=False,
        timeout=300,
    )


def locate(repo, data_root):
    """(the repository's physical top, the data root's path relative to it, '.' for the top itself). data_root is
    absolute or relative to repo. Raises common.Usage for a repo that is not the top of a git work tree, or a data
    root outside it or missing."""
    top = common.physical(repo)
    if top is None:
        raise common.Usage(f'not a folder: {repo}')
    done = common.git(top, 'rev-parse', '--show-toplevel', check=False)
    if done.returncode != 0 or os.path.realpath(done.stdout.strip()) != top:
        raise common.Usage(f'not the top of a git work tree: {repo}')
    data = common.physical(data_root if os.path.isabs(data_root) else os.path.join(top, data_root))
    if data is None or not common.inside(data, top):
        raise common.Usage(f'the data root is no folder of {repo}: {data_root}')
    return top, os.path.relpath(data, top).replace(os.sep, '/')


def prefix_of(rel):
    """The prefix of the paths under a data root, relative to the repository: '' for '.', else '<rel>/'."""
    return '' if rel == '.' else rel + '/'


def tree_of(base, rel):
    """The tree-ish of the data root at the commit base."""
    return f'{base}^{{tree}}' if rel == '.' else f'{base}:{rel}'


def remote_copy(repo, base, rel, name):
    """Extracts the data root at the commit base into a new temporary folder: returns (the folder, the copy's data
    root <folder>/<name>, or None when base is None or holds no data root there). The caller removes the folder.
    Raises common.Refused when git cannot extract it (the folder removed)."""
    tmp = tempfile.mkdtemp(prefix='workbranch-index.')
    if base is None:
        return tmp, None
    tree = tree_of(base, rel)
    if common.out(repo, 'cat-file', '-t', tree, check=False) != 'tree':
        return tmp, None
    dest = os.path.join(tmp, name)
    env = {'GIT_INDEX_FILE': os.path.join(tmp, '.index')}
    try:
        common.git(repo, 'read-tree', tree, env=env)
        common.git(repo, 'checkout-index', '-a', f'--prefix={dest}/', env=env)
    except common.Refused:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    os.remove(env['GIT_INDEX_FILE'])
    os.makedirs(dest, exist_ok=True)
    return tmp, dest


def has_index(repo, base, rel):
    """Whether the data root at the commit base holds an index: a <collection>/index.json in a folder of it."""
    tree = tree_of(base, rel)
    done = common.git(repo, 'ls-tree', '-d', '--name-only', tree, check=False)
    if done.returncode != 0:
        return False
    for name in done.stdout.splitlines():
        if common.git(repo, 'cat-file', '-e', f'{base}:{prefix_of(rel)}{name}/index.json', check=False).returncode == 0:
            return True
    return False


def repo_problems(repo, rel, branch, remote, base):
    """Why the repository cannot make a transition commit on base (the sha of <remote>/<branch> read right after the
    fetch), one line each: HEAD not on branch, a file not committed, branch not equal to base, no index at base."""
    problems = []
    head = common.out(repo, 'symbolic-ref', '-q', '--short', 'HEAD', check=False) or 'a detached HEAD'
    if head != branch:
        problems.append(f'the repository is on {head}, not {branch}')
    dirty = [line for line in common.git(repo, 'status', '--porcelain').stdout.splitlines() if line]
    if dirty:
        problems.append(
            f'{len(dirty)} file(s) not committed in the repository (git status): commit or remove them first'
        )
    if base is None:
        problems.append(f'{remote} has no {branch}')
        return problems
    if common.rev(repo, f'refs/heads/{branch}') is None:
        problems.append(f'the repository has no {branch} branch')
    else:
        ahead = int(common.out(repo, 'rev-list', '--count', f'{base}..refs/heads/{branch}'))
        behind = int(common.out(repo, 'rev-list', '--count', f'refs/heads/{branch}..{base}'))
        if ahead:
            problems.append(f'{branch} has {ahead} commit(s) not on {remote}/{branch}: they are published first')
        if behind:
            problems.append(
                f'{branch} is {behind} commit(s) behind {remote}/{branch}: bring them first '
                f'(git merge --ff-only {remote}/{branch})'
            )
    if not has_index(repo, base, rel):
        where = 'the repository root' if rel == '.' else f'{rel}/'
        problems.append(
            f'{remote}/{branch} has no index at {where} (no <collection>/index.json): its items move only through '
            'the index'
        )
    return problems


def head_moved(repo, branch, want):
    """Why HEAD is not <branch> at want (another operation moved it meanwhile), or None when it is."""
    head = common.rev(repo, 'HEAD') or 'none'
    ref = common.out(repo, 'symbolic-ref', '-q', 'HEAD', check=False) or 'a detached HEAD'
    if head == want and ref == f'refs/heads/{branch}':
        return None
    on = ref[len('refs/heads/') :] if ref.startswith('refs/heads/') else ref
    return (
        f'{branch} moved during this operation (HEAD {head[:12]} on {on}, not {want[:12]} on {branch}): another '
        'operation is moving the repository; run it again once it ends'
    )


def own_paths(repo, rel, items, index_py, copy):
    """The files under the data root the operation wrote, relative to the repository, sorted: of each item, its file
    in the index of the copy of the remote (copy, may be None) and in the repository's, and the index.json of the
    collections of those files."""
    data = os.path.join(repo, rel) if rel != '.' else repo
    prefix = prefix_of(rel)
    paths = set()
    for spec in items:
        for root in (copy, data):
            if not root or not os.path.isdir(root):
                continue
            try:
                done = index_run(index_py, root, 'show', spec, '--json')
                path = json.loads(done.stdout)['item']['path']
            except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError):
                continue
            parts = str(path).split('/')
            if len(parts) < 3:
                continue
            paths.add(prefix + '/'.join(parts[1:]))
            paths.add(f'{prefix}{parts[1]}/index.json')
    return sorted(paths)


def data_folders(data):
    """The folders under the data root (itself included), never inside a .git."""
    found = set()
    for path, dirs, _files in os.walk(data):
        dirs[:] = [d for d in dirs if d != '.git']
        found.add(path)
    return found


def rollback(repo, rel, branch, base, before, every, made, own, say):
    """Takes the repository back to before the operation, undoing only what it wrote. HEAD at made (the commit it
    made): branch goes back to its parent (a compare-and-swap of HEAD, then git reset --hard); nothing committed and
    HEAD still base: back to base. every: what the operation wrote and did not commit goes too (staged first, so the
    reset removes a file it created). HEAD anywhere else (another operation moved branch): branch stays where that one
    put it; only own (own_paths) are put back as HEAD has them, anything else changed under the data root is named
    through say, and it returns False. A folder under the data root not in before (data_folders) and left empty goes.
    Returns True when the repository is back where it was."""
    data = os.path.join(repo, rel) if rel != '.' else repo
    head = common.rev(repo, 'HEAD')
    target = None
    if made and head == made:
        target = common.rev(repo, f'{made}^')
    elif head and head == base:
        target = base
    moved = (
        target is not None
        and common.git(
            repo, 'update-ref', '-m', 'workbranch: roll back a transition commit', 'HEAD', target, head, check=False
        ).returncode
        == 0
    )
    if moved:
        if every:
            common.git(repo, 'add', '-A', '--', rel, check=False)
        common.git(repo, 'reset', '-q', '--hard', 'HEAD', check=False)
    else:
        for path in own:
            common.git(repo, 'reset', '-q', '--', path, check=False)
            if common.git(repo, 'cat-file', '-e', f'HEAD:{path}', check=False).returncode == 0:
                common.git(repo, 'checkout', '-q', 'HEAD', '--', path, check=False)
            else:
                try:
                    os.remove(os.path.join(repo, path))
                except FileNotFoundError:
                    pass
        where = 'the repository' if rel == '.' else f'{rel}/'
        say(
            f'attention: {branch} was moved by another operation: it stays where that one put it; only the files of '
            f'this operation under {where} were undone'
        )
        status = common.git(repo, 'status', '--porcelain', '-uall', '--', rel, check=False).stdout
        left = [line[3:] for line in status.splitlines() if line]
        if left:
            say(
                f'attention: these files under {where} were not written by this operation and stay as they are '
                '(something else wrote them):'
            )
            for line in left:
                say(f'  {line}')
    for folder in sorted(data_folders(data) - before, key=lambda p: p.count(os.sep), reverse=True):
        try:
            os.rmdir(folder)
        except OSError:
            pass
    return moved


def refusal(title, problems):
    """A common.Refused of a title and its problems, one indented line each."""
    lines = [line for problem in problems for line in str(problem).splitlines() if line.strip()]
    return common.Refused('\n'.join([f'{title}:', *(f'  {line}' for line in lines)]))


def shape_problems(repo, rel, base, made, shape, index_py):
    """Why made is not exactly the move on base, one line each: one commit on base, and index.py shape made <shape>."""
    problems = []
    if common.out(repo, 'rev-list', '--parents', '-n', '1', made) != f'{made} {base}':
        problems.append('the commit is not one commit on the remote branch')
    data = os.path.join(repo, rel) if rel != '.' else repo
    done = index_run(index_py, data, 'shape', made, *shape)
    if done.returncode != 0:
        problems.extend((done.stdout + done.stderr).strip().splitlines() or [f'index.py shape: exit {done.returncode}'])
    return problems


def fetch(repo, remote):
    """Fetches the remote in the repository; raises common.Refused when it cannot."""
    try:
        common.git(repo, 'fetch', '-q', remote)
    except common.Refused as exc:
        raise common.Refused(f'could not fetch {remote} ({exc}): nothing was committed or pushed') from exc


def commit(
    repo,
    data_root,
    branch,
    remote,
    title,
    operation,
    index_py,
    body='',
    checks=None,
    agent_marker=False,
    say=None,
    hook=None,
):
    """Makes one transition commit of the data root on branch of repo, on <remote>/<branch>, and pushes it.

    repo: the top of the repository; data_root: the data root, relative to repo ('.' for the repository itself) or
    absolute; title, body: the commit message, ending with MARKER when agent_marker (the caller says whether a Claude
    Code session runs it); checks(data copy): the problems (strings) of the operation read on a copy of the remote's
    data root (removed after), called only when the remote has one; operation(move): writes the move and fills the
    Move given (items first, then shape; nothing=True for nothing to move), raising common.Refused when the index
    script refused; index_py: the path of index.py (shape and show); say(line): the attention and progress lines
    (default: stderr); hook: the test seam (module docstring).

    Returns None when there was nothing to move, else {'sha', 'title', 'items', 'redone'}. Raises common.Refused with
    every reason, the repository rolled back to where it was and nothing pushed; common.Usage for a wrong place."""
    say = say or (lambda line: print(line, file=sys.stderr))
    top, rel = locate(repo, data_root)
    data = os.path.join(top, rel) if rel != '.' else top
    name = os.path.basename(data)
    tracking = f'refs/remotes/{remote}/{branch}'
    for attempt in (1, 2):
        fetch(top, remote)
        base = common.rev(top, tracking)
        tmp, copy = remote_copy(top, base, rel, name)
        try:
            problems = repo_problems(top, rel, branch, remote, base)
            if copy is not None and checks is not None:
                problems += list(checks(copy) or [])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        if problems:
            raise refusal(f'{title}: nothing was committed or pushed', problems)
        _hook(hook, 'AFTER_CHECKS')
        problem = head_moved(top, branch, base)
        if problem:
            raise refusal(f'{title}: nothing was committed or pushed', [problem])
        before = data_folders(data)
        move = Move(title, body)
        try:
            operation(move)
        except common.Refused as exc:
            own = _own(top, rel, base, name, move.items, index_py)
            rollback(top, rel, branch, base, before, True, None, own, say)
            raise refusal(
                f'{title} was refused by the operation: rolled back; nothing was committed or pushed', [exc]
            ) from exc
        if move.nothing:
            return None
        own = _own(top, rel, base, name, move.items, index_py)
        if not move.shape:
            rollback(top, rel, branch, base, before, True, None, own, say)
            raise common.Refused(f'{move.title}: the operation named no shape: rolled back; nothing was committed')
        _hook(hook, 'AFTER_OPERATION')
        problem = head_moved(top, branch, base)
        if problem:
            rollback(top, rel, branch, base, before, True, None, own, say)
            raise refusal(f'{move.title}: rolled back; nothing was committed or pushed', [problem])
        _hook(hook, 'BEFORE_COMMIT')
        made = _commit(top, rel, move.message(agent_marker))
        if made is None:
            problem = head_moved(top, branch, base)
            rollback(top, rel, branch, base, before, True, None, own, say)
            if problem:
                raise refusal(
                    f'{move.title}: the commit failed; rolled back; nothing was committed or pushed', [problem]
                )
            raise common.Refused(f'the commit of {move.title} failed: rolled back; nothing was pushed')
        if common.out(top, 'rev-list', '--parents', '-n', '1', made) != f'{made} {base}':
            parent = common.rev(top, f'{made}^')
            problem = (
                f'the commit was made on {parent[:12] if parent else "no parent"}, not on {remote}/{branch} '
                f'{base[:12]}: {branch} moved during this operation; another operation is moving the repository; '
                'run it again once it ends'
            )
            rollback(top, rel, branch, base, before, False, made, own, say)
            raise refusal(f'{move.title}: its commit was undone; nothing was pushed', [problem])
        problems = shape_problems(top, rel, base, made, move.shape, index_py)
        if problems:
            rollback(top, rel, branch, base, before, False, made, own, say)
            if common.out(top, 'status', '--porcelain', check=False):
                say(
                    'attention: the repository holds files that were not there before (git status): something else '
                    'wrote them during the commit (a git hook?); nothing deletes them'
                )
            raise refusal(f'the commit is not only {move.title}: rolled back, nothing was pushed', problems)
        _hook(hook, 'BEFORE_PUSH')
        problem = head_moved(top, branch, made)
        if problem:
            rollback(top, rel, branch, base, before, False, made, own, say)
            raise refusal(f'{move.title}: its commit was undone; nothing was pushed', [problem])
        _hook(hook, 'AT_PUSH')
        pushed, why = _push(top, remote, made, branch)
        if pushed:
            if head_moved(top, branch, made):
                say(
                    f'attention: {branch} moved during the push (another operation): only {made[:12]} was pushed; '
                    f'{branch} stays where that one put it'
                )
            return {'sha': made, 'title': move.title, 'items': list(move.items), 'redone': attempt == 2}
        if not rollback(top, rel, branch, base, before, False, made, own, say):
            raise common.Refused(
                f'the push of {branch} failed and {branch} moved meanwhile: another operation is moving the '
                'repository; nothing was pushed; run it again once it ends'
            )
        try:
            fetch(top, remote)
        except common.Refused as exc:
            raise common.Refused(f'the push of {branch} failed and {remote} cannot be fetched: rolled back') from exc
        now = common.rev(top, tracking)
        if now == base:
            raise common.Refused(f'the push of {branch} was refused ({why}): rolled back; nothing was pushed')
        if attempt == 2:
            raise common.Refused(
                f'{remote}/{branch} moved again during the push: rolled back; nothing was pushed; run it again'
            )
        if now is None or not common.is_ancestor(top, base, now):
            raise common.Refused(
                f'{remote}/{branch} moved and no longer holds {branch}: rolled back; nothing was pushed'
            )
        if common.git(top, 'merge', '-q', '--ff-only', tracking, check=False).returncode != 0:
            raise common.Refused(
                f'{remote}/{branch} moved and {branch} could not be fast-forwarded to it: rolled back; nothing was '
                'pushed'
            )
        say(
            f'{remote}/{branch} moved during the push: {branch} fast-forwarded to it; checking and committing again, '
            'once'
        )
    return None


def _hook(hook, moment):
    """Runs the test seam at a moment (module docstring); its result and errors are ignored."""
    if hook is None:
        return
    try:
        hook(moment)
    except Exception:  # noqa: BLE001 - a seam of the tests never stops the operation: the checks after it judge
        pass


def _own(repo, rel, base, name, items, index_py):
    """own_paths of the items, read on a copy of the data root at base (removed after) and in the repository."""
    if not items:
        return []
    try:
        tmp, copy = remote_copy(repo, base, rel, name)
    except common.Refused:
        tmp, copy = None, None
    try:
        return own_paths(repo, rel, items, index_py, copy)
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)


def _commit(repo, rel, message):
    """Stages the data root and commits it with the message; the new HEAD, or None when git refused."""
    if common.git(repo, 'add', '-A', '--', rel, check=False).returncode != 0:
        return None
    if common.git(repo, 'commit', '-q', '-m', message, check=False).returncode != 0:
        return None
    return common.rev(repo, 'HEAD')


def _push(repo, remote, made, branch):
    """Pushes the commit made, by its sha, to refs/heads/<branch> of the remote, never forced: (True, '') or (False,
    git's message)."""
    try:
        done = common.git(repo, 'push', '-q', remote, f'{made}:refs/heads/{branch}', check=False)
    except common.Refused as exc:
        return False, str(exc)
    if done.returncode == 0:
        return True, ''
    return False, (done.stderr or done.stdout).strip() or f'exit {done.returncode}'
