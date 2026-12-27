"""The commit of a move of the index (a transition commit) in the repository that holds the data root, and its push.

A transition commit moves items of the index of a data root (the index program, index_py: a start, a put back, a drop,
an archive...) in one commit of the repository holding it, on <branch>, sitting right on <remote>/<branch> as a fetch
just read it, and pushes it by a plain fast-forward, never forced. The data root is a folder of the repository
(data_root 'data' in it) or the repository itself (data_root '.'). Everything comes as a parameter: the repository,
the data root, the branch, the remote, the title and body, the checks, the operation and the path of the index
program.

The index program (index_py, a Python file run as python3 -I -B <index_py> --root <data root> [<index_args>]
<command>, or a list, the argv it is started with) answers: show <kind>:<name> --json, printing {"item": {...,
"path": "<data root name>/<collection>/...", ...}}; and shape <commit> <shape...>, exit 0 when the commit is that move
alone (its line printed), else its problems. The index of a data root is a <collection>/index.json in a folder of it.

The order (commit): fetch; the checks of the repository (on <branch>, equal to <remote>/<branch>, an index there,
and nothing uncommitted: in the whole repository with clean='repo', in what the move writes with clean='own') and the
caller's checks, on a copy of the remote's data root; then the operation writes the move, and only the paths it wrote
(its own paths) are committed, HEAD checked before the commit, after it (one commit on the base) and before the push;
the commit checked by index_py shape (that move and nothing else); then the push of that commit by its sha. Anything
wrong: rolled back (only its own paths put back, never a commit it did not make, never git reset --hard) and refused.
<remote>/<branch> moved during the push and still holding the base: <branch> is fast-forwarded to it and everything is
made again, once. A file the person left uncommitted outside the own paths is never staged, committed or touched;
with clean='own' each one is named once the commit is made ("left uncommitted: <path>").

A stopped run (its push failed or never ran) leaves its transition commit on <branch> ahead of <remote>/<branch>.
Given pending (the shape of the transition a title names, the caller's), right after the fetch the commits ahead,
one line of plain commits on <remote>/<branch>, are each judged by their title and by index_py shape of that title's
transition; any other commit ahead: refused as before, each such commit named, nothing pushed. Every one a transition
commit alone: each is then scanned for secrets on its own (<sha> --not <its parent>) by the scanner given, the one the
transition's own scan uses, whatever its shape (shape says what a commit is, never what its text holds: a history
entry, a path, the raw text of an index); a secret found or a scan that cannot run refuses, naming that commit with
what the scanner printed, nothing pushed. With no scanner, none is pushed: refused as before pending commits were
pushed first, with one line saying a commit left unpushed is pushed first only with a scanner and one line naming
each commit. All scanned clean: each is pushed by its sha, oldest first, a plain fast-forward ("pushed: <title>
<sha>"), and the new transition goes on on them. Nothing ahead: nothing changes, no scanner needed.

With hand (a data root in a repository of its own, where a person commits too), a commit ahead that is no transition is
no refusal: the checks, the item and the index are read on the tip of <branch> as it is here, the transition is made on
it, every commit ahead is scanned as above, and all go in one push, one line each (under_lines): "with a commit it sits
on, not a transition of the index: <sha> <title>" for each that is none. Nothing to move: nothing is scanned or pushed,
one line naming them (held_line). None of them is ever undone or rewritten.

There too a push that fails refuses nothing (stand, failed_push), unless stays is False: the transition stays on
<branch>, one line saying why and how it goes (kept_line), and the next transition sends it as above. So it is when the
remote cannot be fetched: the checks are then made on the branch as it is here; when the remote declines the push; and
when <remote>/<branch> has commits <branch> does not hold and <branch> has some of its own. A <branch> with none of its
own is fast-forwarded to <remote>/<branch>, once the checks passed on what that one holds, and the transition is made on
it; <remote>/<branch> moved during the push: the transition is undone and made again on top of it, once. What is not
going to be pushed is not scanned; what is and holds a secret, or cannot be scanned, still refuses, the transition
undone.

With stays False (a repository that is a temporary clone of the remote, thrown away after: nothing may stay in it), the
same but for what would stay: a remote that cannot be fetched, or that has commits <branch> does not hold while <branch>
has some of its own, refuses before anything is made; a push that fails is undone and refused, "the push of <title> was
refused (<why>): rolled back; nothing was pushed" (refused_push); <remote>/<branch> moved during the push still
holding the base is made again on top of it, once, as above, and moved again there refuses.

With first, another transition commit (a request written by hand, new in the index) is made right before, on the same
base; the checks and the operation read what it left, both are pushed together, and a refusal undoes both.

With on='head' (a repository that may have no remote, or commits not pushed yet), the commit
sits on the tip of <branch> as the repository holds it, with no fetch, and is not pushed: the caller pushes it
with what it sits on. edited: paths whose changes not committed before the operation belong to the move (a request
file the caller edited, committed with its move), never refused as another session's, and put back as they were on a
refusal. A commit that carries an edited path is scanned for secrets first: every file it carries, as it is on disk
after the operation, by the scanner given (the contract of leave.scan_files); a secret found, a scan that cannot run
(no scanner included), an edited path git ignores, or a blob committed that is not the one scanned: refused, rolled
back, nothing committed or pushed.

commit_from_head makes a transition commit of the index file of one item alone (the steps of a request) from what HEAD
holds, never from the working tree, so no change waiting there holds it up: the index program runs on a copy of the
data root at HEAD, the commit is built from the index file of that copy and checked by shape, HEAD moves to it only
from the sha that was read, then that one file follows on disk (advance, follow): the change of another session in it
stays, not committed, on top of the new HEAD, merged by the index program's merge-driver <base> <ours> <theirs> (the
merge written to <ours>, exit 0; else <ours> left as it was and the conflicts printed). It is always of a data root in a
repository of its own: a push that fails is as with hand. With with_file, the file of the item goes with
its entry when it has changes not committed: scanned for secrets first (leave.scan_files), put as it is on disk in the
copy the index program runs on, and in the commit, judged by shape with --edited; refused at any point, it stays on
disk as the person left it. With no item (spec None), the commit is of moves (a release): the items are those the
operation names (move.items, Move.base the commit its copy holds), and the commit holds each one's file at its path
before and after the move and the index.json of their collections, as the copy holds them, and nothing else (built in
a temporary index file, GIT_INDEX_FILE, leave.file_commit); a change not committed to the file of one of those items
(another session's) refuses, nothing committed; another session's change to an index.json, to the entry of an item it
moves too, never enters the commit and stays on disk, on top of the moves (advance, follow). Pushed (a remote, no
reason to stay here), the commit is scanned for secrets first with the scanner given (leave.scan), as every transition
commit pushed is (push_scan_problems).

The copies of a data root the checks read: remote_copy extracts it inside the repository's git folder, with no work
tree; view_copy makes a temporary repository of its own outside any git folder, sharing the repository's objects, with
its tracking refs of the remote and the data root checked out, so an index program's in-progress view (a request a work
branch of the remote holds in progress) reads there as in a clone. view_copy serves only a check that decides before
anything is created.

Test seam: the parameter hook of commit, a callable hook(moment) run at AFTER_CHECKS, AFTER_OPERATION, BEFORE_COMMIT,
BEFORE_PUSH and AT_PUSH (after the last check of HEAD, before git push), as another operation moving the repository
would; and the parameter at_push, the same kind of callable, run with AT_PUSH while the push of the transition commit
runs (git push started, its result not read yet). Only tests pass them (the entry: the profile's test_points), and
their results and errors are ignored: the checks after them judge.
"""

import dataclasses
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile

from . import common, leave

MARKER = '[#automatic-agent-commit]'
MOMENTS = ('AFTER_CHECKS', 'AFTER_OPERATION', 'BEFORE_COMMIT', 'BEFORE_PUSH', 'AT_PUSH')
CLEAN = ('repo', 'own')
ON = ('remote', 'head')


class Move:
    """What an operation of a transition commit wrote, filled by the operation itself: items (the kind:name of the
    items it moves, set as soon as it knows them, before it writes, so a rollback finds their files), shape (the
    arguments of index_py shape after the commit: the items and options such as --to <status>), title and body (the
    caller's, which the operation may replace), nothing (True when there is nothing to move: nothing is
    committed), and base (the commit the data root the operation runs on holds, set by commit_from_head; else
    None)."""

    def __init__(self, title, body='', base=None):
        """A move with the caller's title and body, no items yet."""
        self.title = title
        self.body = body
        self.items = []
        self.shape = []
        self.nothing = False
        self.base = base

    def message(self, agent_marker):
        """The commit message: the title, the body when there is one, and MARKER last when agent_marker."""
        msg = self.title
        if self.body:
            msg += '\n\n' + self.body
        if agent_marker:
            msg += '\n\n' + MARKER
        return msg


def index_run(index_py, data, *args):
    """Runs the index program (index_py: a path or an argv, common.program_argv) with --root <data> <args> and returns
    its CompletedProcess (text, captured)."""
    return subprocess.run(
        common.program_argv(index_py, '--root', data, *args),
        capture_output=True,
        text=True,
        check=False,
        timeout=300,
    )


class NotARepository(common.Usage):
    """A repo given to locate that is not the top of a git work tree."""


def locate(repo, data_root):
    """(the repository's physical top, the data root's path relative to it, '.' for the top itself). data_root is
    absolute or relative to repo. Raises NotARepository for a repo that is not the top of a git work tree,
    common.Usage for a data root outside it or missing."""
    top = common.physical(repo)
    if top is None:
        raise common.Usage(f'not a folder: {repo}')
    done = common.git(top, 'rev-parse', '--show-toplevel', check=False)
    if done.returncode != 0 or os.path.realpath(done.stdout.strip()) != top:
        raise NotARepository(f'not the top of a git work tree: {repo}')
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
    """Extracts the data root at the commit base into a new temporary folder inside the repository's own git folder
    (never the system's temporary folder): returns (the folder, the copy's data root <folder>/<name>, or None when
    base is None or holds no data root there). The caller removes the folder. Raises common.Refused when git cannot
    extract it (the folder removed)."""
    gitdir = common.out(repo, 'rev-parse', '--absolute-git-dir')
    tmp = tempfile.mkdtemp(prefix='workbranch-index.', dir=gitdir)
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


def view_copy(repo, tip, rel, remote, leave=()):
    """A copy of the data root at the commit tip that keeps the in-progress view: a temporary repository of its own
    (a new folder of the system's temporary folder, never inside a git folder) named as repo's top, sharing repo's
    objects (no object copied), with repo's tracking refs of remote as repo holds them (refs/remotes/<remote>/*, never
    fetched from the remote; those of the branches in leave left out) and HEAD detached at tip, the data root alone
    checked out. An index program run there sees a work tree and those refs, so it counts the work branches of the
    remote as a clone of repo would (a detached HEAD skips none of them). For a check that decides before anything
    is created; remote_copy stays for everything else. Returns (the folder, the copy's data root, or None when tip is
    None or holds no data root there); the caller removes the folder. Raises common.Refused when git cannot make it
    (the folder removed)."""
    top = common.out(repo, 'rev-parse', '--show-toplevel')
    tmp = tempfile.mkdtemp(prefix='workbranch-view.')
    if tip is None or common.out(repo, 'cat-file', '-t', tree_of(tip, rel), check=False) != 'tree':
        return tmp, None
    copy = os.path.join(tmp, os.path.basename(top))
    try:
        common.git(tmp, 'init', '-q', copy)
        objects = common.out(repo, 'rev-parse', '--path-format=absolute', '--git-path', 'objects')
        alternates = common.out(copy, 'rev-parse', '--path-format=absolute', '--git-path', 'objects/info/alternates')
        os.makedirs(os.path.dirname(alternates), exist_ok=True)
        with open(alternates, 'w', encoding='utf-8') as handle:
            handle.write(objects + '\n')
        tracking = f'refs/remotes/{remote}/'
        if common.out(repo, 'for-each-ref', '--count=1', '--format=%(refname)', tracking):
            common.git(copy, 'fetch', '-q', '--no-tags', top, f'+{tracking}*:{tracking}*')
        for branch in leave:
            common.git(copy, 'update-ref', '-d', f'{tracking}{branch}', check=False)
        common.git(copy, 'update-ref', '--no-deref', 'HEAD', tip)
        common.git(copy, 'checkout', '-q', tip, '--', rel)
    except (common.Refused, OSError) as error:
        shutil.rmtree(tmp, ignore_errors=True)
        raise common.Refused(f'the copy of the data root at {tip[:12]} could not be made ({error})') from error
    return tmp, os.path.normpath(os.path.join(copy, rel))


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


def repo_problems(repo, rel, branch, remote, base, clean='repo', on='remote', edited=(), bring=False):
    """Why the repository cannot make a transition commit on base (the sha of <remote>/<branch> read right after the
    fetch; with on='head', the tip of branch itself), one line each: HEAD not on branch, a file not committed (clean
    'repo': any in the repository; 'own': an index.json of the data root, the files of the items being judged after
    the operation; never a path of edited, whose changes belong to the move; 'any': none is judged, commit_from_head),
    an edited path git ignores, branch not equal to base (bring: behind it is no problem, the caller fast-forwards it
    next), no index at base (but for a commit whose edited paths hold an index.json of the data root: it brings the
    first index of the branch)."""
    problems = []
    head = common.out(repo, 'symbolic-ref', '-q', '--short', 'HEAD', check=False) or 'a detached HEAD'
    if head != branch:
        problems.append(f'the repository is on {head}, not {branch}')
    for path in sorted(edited):
        if common.git(repo, 'check-ignore', '-q', '--', path, check=False).returncode == 0:
            problems.append(f'{path} is ignored by git: a transition commit never carries it; nothing changed')
    if clean == 'repo':
        if edited:
            dirty = [path for path in status_map(repo) if path not in edited]
        else:
            dirty = [line for line in common.git(repo, 'status', '--porcelain').stdout.splitlines() if line]
        if dirty:
            problems.append(
                f'{len(dirty)} file(s) not committed in the repository (git status): commit or remove them first'
            )
    elif clean == 'own':
        for path in index_files(status_map(repo), rel):
            if path in edited:
                continue
            problems.append(f"{path} has changes not committed (another session's?): commit it by path first")
    where = f'{remote}/{branch}' if on == 'remote' else branch
    if base is None:
        problems.append(f'{remote} has no {branch}' if on == 'remote' else f'the repository has no commit on {branch}')
        return problems
    if common.rev(repo, f'refs/heads/{branch}') is None:
        problems.append(f'the repository has no {branch} branch')
    else:
        ahead = int(common.out(repo, 'rev-list', '--count', f'{base}..refs/heads/{branch}'))
        behind = int(common.out(repo, 'rev-list', '--count', f'refs/heads/{branch}..{base}'))
        if ahead:
            problems.append(f'{branch} has {ahead} commit(s) not on {remote}/{branch}: they are published first')
        if behind and not bring:
            problems.append(
                f'{branch} is {behind} commit(s) behind {remote}/{branch}: bring them first '
                f'(git merge --ff-only {remote}/{branch})'
            )
    if not has_index(repo, base, rel) and not index_files(edited, rel):
        place = 'the repository root' if rel == '.' else f'{rel}/'
        problems.append(
            f'{where} has no index at {place} (no <collection>/index.json): its items move only through the index'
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


def own_paths(repo, rel, items, index_py, copy, index_args=()):
    """The files under the data root the operation wrote, relative to the repository, sorted: of each item, its file
    in the index of the copy of the remote (copy, may be None) and in the repository's, and the index.json of the
    collections of those files. index_args: the global options of the index program."""
    data = os.path.join(repo, rel) if rel != '.' else repo
    prefix = prefix_of(rel)
    paths = set()
    for spec in items:
        for root in (copy, data):
            if not root or not os.path.isdir(root):
                continue
            try:
                done = index_run(index_py, root, *index_args, 'show', spec, '--json')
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


def status_map(repo):
    """{path: its two status letters} of every path git status shows (untracked files one by one, no renames: both
    paths of a rename), relative to the repository."""
    raw = common.git(repo, 'status', '--porcelain', '-z', '-uall', '--no-renames').stdout
    return {entry[3:]: entry[:2] for entry in raw.split('\0') if len(entry) > 3}


def under(path, rel):
    """Whether a path relative to the repository lies under the data root rel."""
    return rel == '.' or path.startswith(prefix_of(rel))


def index_files(status, rel):
    """The index.json files of the data root (<data root>/<collection>/index.json) among the paths of a status_map."""
    prefix = prefix_of(rel)
    return sorted(
        p for p in status if p.startswith(prefix) and p.endswith('/index.json') and '/' not in p[len(prefix) : -11]
    )


class Before:
    """The repository right before the operation: folders (data_folders), status (status_map) and saved (the bytes and
    mode of each file under the data root the status shows, None for one it shows deleted), so a rollback puts back
    exactly what the person had."""

    def __init__(self, repo, rel):
        """Reads the folders, the status and the files of the data root it shows."""
        self.folders = data_folders(os.path.join(repo, rel) if rel != '.' else repo)
        self.status = status_map(repo)
        self.saved = {}
        for path in self.status:
            if not under(path, rel):
                continue
            full = os.path.join(repo, path)
            if os.path.isfile(full) and not os.path.islink(full):
                with open(full, 'rb') as handle:
                    self.saved[path] = (handle.read(), os.stat(full).st_mode)
            elif not os.path.lexists(full):
                self.saved[path] = None

    def put_back(self, repo, path):
        """Writes the file at path as it was before the operation (removed when it was absent); False when it was
        neither a file nor absent (left as it is)."""
        if path not in self.saved:
            return False
        full = os.path.join(repo, path)
        kept = self.saved[path]
        if kept is None:
            if os.path.isfile(full) or os.path.islink(full):
                os.remove(full)
            return True
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, 'wb') as handle:
            handle.write(kept[0])
        os.chmod(full, kept[1] & 0o7777)
        return True


def written(repo, rel, before, items, index_py, base, name, index_args=()):
    """The own paths of the operation, relative to the repository, sorted: the files of its items and the index.json of
    their collections (own_paths, read on the remote's copy and in the repository), and every path under the data root
    whose status changed since before (a file the operation added, an archive README...)."""
    now = status_map(repo)
    changed = {p for p in set(now) | set(before.status) if under(p, rel) and now.get(p) != before.status.get(p)}
    return sorted(set(_own(repo, rel, base, name, items, index_py, index_args)) | changed)


def restore(repo, source, path):
    """Puts a path back, in the index and the working tree, as the commit source holds it: removed when it holds none
    (or source is None)."""
    if source and common.git(repo, 'cat-file', '-e', f'{source}:{path}', check=False).returncode == 0:
        common.git(repo, 'checkout', '-q', source, '--', path, check=False)
        return
    # Forced: the path is the operation's own, and a git hook may have staged other bytes of it during the commit.
    common.git(repo, 'rm', '-q', '-f', '--cached', '--ignore-unmatch', '--', path, check=False)
    full = os.path.join(repo, path)
    if os.path.isfile(full) or os.path.islink(full):
        os.remove(full)


def rollback(repo, rel, branch, base, before, made, own, say):
    """Takes the repository back to before the operation, undoing only what it wrote, never with git reset --hard.
    HEAD at made (the commit it made): branch goes back to its parent; nothing committed and HEAD still base: it stays
    on base (both a compare-and-swap of HEAD). Then each own path (and each path of made) is put back as that commit
    holds it, but a path the person had changed before the operation (before), which gets the person's bytes back.
    HEAD anywhere else (another operation moved branch): branch stays where that one put it; the own paths are put back
    as HEAD holds them, anything else changed under the data root since before is named through say, and it returns
    False. A folder under the data root not in before and left empty goes. Nothing outside those paths is touched.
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
    source = target if moved else head
    paths = set(own)
    if moved and made:
        names = common.git(repo, 'diff', '--name-only', '-z', '--no-renames', target, made, check=False).stdout
        paths |= {p for p in names.split('\0') if p}
    for path in sorted(paths):
        if path in before.status:
            if made:
                common.git(repo, 'reset', '-q', '--', path, check=False)
            before.put_back(repo, path)
        else:
            restore(repo, source, path)
    if not moved:
        where = 'the repository' if rel == '.' else f'{rel}/'
        say(
            f'attention: {branch} was moved by another operation: it stays where that one put it; only the files of '
            f'this operation under {where} were undone'
        )
        now = status_map(repo)
        left = sorted(p for p in now if under(p, rel) and p not in paths and now.get(p) != before.status.get(p))
        if left:
            say(
                f'attention: these files under {where} were not written by this operation and stay as they are '
                '(something else wrote them):'
            )
            for path in left:
                say(f'  {path}')
    for folder in sorted(data_folders(data) - before.folders, key=lambda p: p.count(os.sep), reverse=True):
        try:
            os.rmdir(folder)
        except OSError:
            pass
    return moved


def refusal(title, problems):
    """A common.Refused of a title and its problems, one indented line each."""
    lines = [line for problem in problems for line in str(problem).splitlines() if line.strip()]
    return common.Refused('\n'.join([f'{title}:', *(f'  {line}' for line in lines)]))


def shape_problems(repo, rel, base, made, shape, index_py, index_args=()):
    """Why made is not exactly the move on base, one line each: one commit on base, and index_py shape made <shape>."""
    return _shape(repo, rel, base, made, shape, index_py, index_args)[0]


def _shape(repo, rel, base, made, shape, index_py, index_args=()):
    """shape_problems, with the line index_py shape printed when it passed: (problems, that line)."""
    problems = []
    if common.out(repo, 'rev-list', '--parents', '-n', '1', made) != f'{made} {base}':
        problems.append('the commit is not one commit on the remote branch')
    data = os.path.join(repo, rel) if rel != '.' else repo
    done = index_run(index_py, data, *index_args, 'shape', made, *shape)
    if done.returncode != 0:
        problems.extend((done.stdout + done.stderr).strip().splitlines() or [f'index shape: exit {done.returncode}'])
    return problems, done.stdout.strip()


def ahead_commits(repo, branch, base):
    """The commits of <branch> not on base, oldest first, as (parents, sha, title); None when HEAD is not on branch,
    branch is not ahead of base or does not hold base: repo_problems judges those as before."""
    if common.out(repo, 'symbolic-ref', '-q', '--short', 'HEAD', check=False) != branch:
        return None
    tip = common.rev(repo, f'refs/heads/{branch}')
    if tip is None or tip == base or not common.is_ancestor(repo, base, tip):
        return None
    found = []
    for line in common.out(repo, 'rev-list', '--reverse', '--topo-order', '--parents', f'{base}..{tip}').splitlines():
        words = line.split()
        found.append((words[1:], words[0], common.out(repo, 'log', '-1', '--format=%s', words[0])))
    return found


def pending_problems(repo, rel, base, commits, pending, index_py, index_args=()):
    """Why the commits ahead of base (ahead_commits) are not one line of transition commits alone: {sha: one line}
    of each commit that is not: a commit whose one parent is not the commit before it (a merge, a side line), a title
    pending(parent, sha, title) names no transition of (None), or a commit index_py shape refuses for that
    transition's shape."""
    problems, parent = {}, base
    for parents, sha, title in commits:
        named = f'{sha[:12]} {title}'
        if parents != [parent]:
            problems[sha] = f'{named}: not a transition commit (not one commit on the one before it)'
        else:
            shape = pending(parent, sha, title)
            if shape is None:
                problems[sha] = f'{named}: not a transition commit'
            else:
                found = shape_problems(repo, rel, parent, sha, shape, index_py, index_args)
                if found:
                    problems[sha] = f'{named}: not that transition commit alone: {"; ".join(found)}'
        parent = sha
    return problems


@dataclasses.dataclass(frozen=True)
class Held:
    """A commit of the branch the remote does not have, that a transition sits on (commit's hand): its parents, sha and
    title, and whether it is a transition commit alone."""

    parents: tuple
    sha: str
    title: str
    transition: bool


def under_lines(held):
    """The line of each commit a pushed transition sat on, oldest first."""
    return [
        f'pushed: {one.title} {one.sha[:12]}'
        if one.transition
        else f'with a commit it sits on, not a transition of the index: {one.sha[:12]} {one.title}'
        for one in held
    ]


def held_line(repo, branch, remote, held):
    """The attention line of a transition with nothing of its own to commit, on commits the remote does not have."""
    named = ', '.join(f'{one.sha[:12]} {one.title}' for one in held)
    return (
        f'attention: {branch} holds {len(held)} commit(s) not on {remote}/{branch}, and nothing was pushed: {named}; '
        f'to push them: git -C {shlex.quote(repo)} push {remote} {branch}'
    )


def not_here(remote, branch):
    """Why a transition stays here when the remote has commits the branch does not hold."""
    return f'{remote}/{branch} has commits that are not here'


def kept_line(data, branch, remote, why, missing=False, stops=False):
    """The attention line of a transition commit that stays on the branch, not pushed (why, on one line), of the data
    root at data; missing: the remote has commits the branch does not hold, so they come in first; stops: why refuses
    the next transition too (a secret, a scan that cannot run, another branch checked out)."""
    at = f'git -C {shlex.quote(data)}'
    said = f'attention: the push of {os.path.basename(data)} failed ({why}): the commit stays local; '
    if stops:
        return f'{said}the next command that writes there is refused until that is fixed'
    if missing:
        return (
            f'{said}bring in what {remote}/{branch} has first ({at} merge {remote}/{branch}), then the next command '
            'that writes there sends it'
        )
    return f'{said}the next command that writes there sends it, or: {at} push {remote} {branch}'


def refused_push(title, where, why, again=False):
    """The refusal of a transition whose push failed, with stays False (nothing stays): why on one line; again: the
    remote branch (where) moved again during the push made once more on it."""
    if again:
        return common.Refused(f'{where} moved again during the push: rolled back; nothing was pushed; run it again')
    return common.Refused(f'the push of {title} was refused ({why}): rolled back; nothing was pushed')


def said_by_remote(why):
    """The line of git's message of a push that failed that says why: the first one the remote printed, else the one of
    the ref git did not push, else the first."""
    lines = [line.strip() for line in why.splitlines() if line.strip()]
    for mark in ('remote: ', '! ['):
        for line in lines:
            if line.startswith(mark):
                return line.removeprefix('remote: ').strip()
    return lines[0] if lines else 'git said nothing'


def failed_push(repo, branch, remote, base, made, why):
    """What a push of made, commits on base, that failed (why, git's message) leaves, read after a fetch: (why they
    stay here, on one line; whether the remote has commits made does not hold; the tip of those, when they are on base,
    so the transition can be made again on top of them, else None)."""
    away = unreachable(repo, remote)
    now = common.rev(repo, f'refs/remotes/{remote}/{branch}')
    if away or now is None or common.is_ancestor(repo, now, made):
        return away or said_by_remote(why), False, None
    return not_here(remote, branch), True, now if common.is_ancestor(repo, base, now) else None


@dataclasses.dataclass(frozen=True)
class Stand:
    """Where a transition is made: on the commit base, unless problems says why not. held: the commits of the branch
    the remote does not have that it sits on; behind: the tip of the branch, to be fast-forwarded to base first, or
    None; why: why it stays here, not pushed, on one line, or None; missing: the remote has commits the branch does not
    hold; failed: git's message of the push of a commit of held that failed."""

    base: str
    problems: tuple = ()
    held: tuple = ()
    behind: str = None
    why: str = None
    missing: bool = False
    failed: str = ''


def stand(repo, rel, branch, remote, pending, index_py, tell, index_args, scanner, stuck):
    """The Stand of a transition of a data root in a repository of its own, after a fetch (module docstring, "There
    too"): <remote>/<branch>, the transitions left ahead of it pushed first, or the tip of branch, on the commits ahead
    (publish_pending, with hand); a branch behind it with nothing of its own is to be fast-forwarded (stuck: that was
    refused already, so the transition goes on the tip as it is). The remote cannot be fetched: the same on
    <remote>/<branch> as of the last fetch, nothing pushed."""
    away = unreachable(repo, remote)
    known = common.rev(repo, f'refs/remotes/{remote}/{branch}')
    tip = common.rev(repo, f'refs/heads/{branch}')
    if known is None or tip is None:
        return Stand(tip if away else known, why=away)
    if tip != known and not stuck and common.is_ancestor(repo, tip, known):
        return Stand(known, behind=tip, why=away)
    if not common.is_ancestor(repo, known, tip):
        lacking = not_here(remote, branch)
        return Stand(tip, why=f'{away}; {lacking}' if away else lacking, missing=True)
    if away:
        commits = ahead_commits(repo, branch, known) or []
        problems = pending_problems(repo, rel, known, commits, pending, index_py, index_args)
        return Stand(tip, held=_held(commits, problems), why=away)
    base, problems, held, failed = publish_pending(
        repo, rel, branch, remote, known, pending, index_py, tell, index_args, scanner, hand=True
    )
    return Stand(base, tuple(problems), tuple(held), failed=failed)


def _held(commits, problems):
    """Each commit ahead (ahead_commits) as a Held, given the problems of those that are no transition
    (pending_problems)."""
    return tuple(Held(tuple(parents), sha, title, sha not in problems) for parents, sha, title in commits)


def moved_line(branch, where):
    """The line of a remote branch (where) that moved during the push, the branch brought to it."""
    return f'{where} moved during the push: {branch} fast-forwarded to it; checking and committing again, once'


def _bring(repo, base):
    """Fast-forwards the branch checked out to base; False when git refuses (a file not committed is in the way)."""
    return common.git(repo, 'merge', '-q', '--ff-only', base, check=False).returncode == 0


def pending_scan_problems(repo, commits, scanner):
    """The secret scan of every commit ahead (each a Held), on its own (git rev-list <sha> --not <its parents>), by
    the scanner given (the contract of leave.scan): one problem per commit with a secret found or whose scan cannot run
    (no scanner included), naming the commit, with what the scanner printed."""
    problems = []
    for one in commits:
        problem = leave.scan(repo, [one.sha, *(['--not', *one.parents] if one.parents else [])], scanner)
        if problem:
            problems.append(f'{one.sha[:12]} {one.title}: {problem}')
    return problems


def no_scanner_problems(commits):
    """The refusal of commits ahead with no scanner given: one line saying a commit left unpushed is pushed first
    only with a scanner, then one line naming each commit."""
    return [
        'a transition commit left unpushed is pushed first only with a scanner (its secret scan), and none is given: '
        'nothing was pushed',
        *(f'{sha[:12]} {title}: not scanned, not pushed' for _parents, sha, title in commits),
    ]


def publish_pending(repo, rel, branch, remote, base, pending, index_py, say, index_args=(), scanner=None, hand=False):
    """Pushes the transition commits a stopped run left on <branch> ahead of <remote>/<branch> (base), one by one, each
    by its sha, a plain fast-forward, one line "pushed: <title> <sha>" each: only when every commit ahead is a
    transition commit alone (pending_problems) and then every one passes the secret scan (pending_scan_problems,
    scanner: the argv of the scan, the one a transition's own scan uses). With no scanner, none is pushed
    (no_scanner_problems). Returns (the new base, the problems naming each commit that is not: then nothing is pushed,
    [], ''). With hand, a commit that is no transition is no problem: nothing is pushed here, and it returns (the tip of
    branch, [], every commit ahead as a Held, oldest first, ''), for the transition to sit on them; and so it returns,
    with those not pushed and git's message, when a push fails. Nothing ahead, or a branch the checks refuse for another
    reason: (base, [], [], ''), unchanged. Raises common.Refused when a push fails without hand, naming what was pushed
    before it."""
    commits = ahead_commits(repo, branch, base)
    if not commits:
        return base, [], [], ''
    problems = pending_problems(repo, rel, base, commits, pending, index_py, index_args)
    ahead = _held(commits, problems)
    if problems and hand:
        return ahead[-1].sha, [], ahead, ''
    if problems:
        return base, list(problems.values()), [], ''
    if not scanner:
        return base, no_scanner_problems(commits), [], ''
    problems = pending_scan_problems(repo, ahead, scanner)
    if problems:
        return base, problems, [], ''
    for at, (parents, sha, title) in enumerate(commits):
        parent = parents[0]
        pushed, why = _push(repo, remote, sha, branch)
        if not pushed and hand:
            return ahead[-1].sha, [], ahead[at:], why
        if not pushed:
            raise common.Refused(
                f'the push of {title} {sha[:12]}, a transition commit left unpushed, failed ({why}): nothing more was '
                f'committed or pushed; {remote}/{branch} holds {parent[:12]}'
            )
        say(f'pushed: {title} {sha[:12]}')
    if hand:
        unreachable(repo, remote)  # Each push moved the tracking ref: a remote lost since is no refusal.
    else:
        fetch(repo, remote)
    return common.rev(repo, f'refs/remotes/{remote}/{branch}'), [], [], ''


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
    clean='repo',
    on='remote',
    edited=(),
    shape_line=False,
    index_args=(),
    scanner=None,
    pending=None,
    tell=None,
    at_push=None,
    first=None,
    hand=False,
    stays=True,
):
    """Makes one transition commit of the data root on branch of repo, on <remote>/<branch>, and pushes it (on='head':
    on the tip of branch, not pushed).

    repo: the top of the repository; data_root: the data root, relative to repo ('.' for the repository itself) or
    absolute; title, body: the commit message, ending with MARKER when agent_marker (the caller says whether a Claude
    Code session runs it); checks(data copy): the problems (strings) of the operation read on a copy of the remote's
    data root (removed after), called only when the remote has one; operation(move): writes the move and fills the
    Move given (items first, then shape; nothing=True for nothing to move), raising common.Refused when the index
    script refused; index_py: the path of the index program (shape and show); say(line): the attention and progress
    lines
    (default: stderr); hook: the test seam (module docstring); clean: 'repo' (nothing uncommitted in the whole
    repository) or 'own' (nothing uncommitted in what the move writes: the index.json files before the operation, the
    files of its items after it, a refusal then putting the person's version back). on: 'remote' (fetched, on
    <remote>/<branch>, pushed) or 'head' (on the tip of branch, no fetch, no push: the caller pushes; module
    docstring). edited: paths relative to repo whose changes not committed before the operation belong to the move;
    a commit that carries one is judged by index_py shape with --edited (added unless the shape has it or --add).
    shape_line: tell the line index_py shape prints when the commit passed it. With clean='own', each path git status
    still shows once the commit is made is told, one line "left uncommitted: <path>" each. index_args: the global
    options of the index program, given before each of its commands. scanner: the argv of the secret scan of a commit
    that carries an edited path, and of every commit left unpushed (module docstring); with none, such a commit is
    refused. pending(parent, sha, title): with on='remote', the shape of the transition a commit's title names (None
    for no transition's title); given, the commits a stopped run left on <branch> ahead of <remote>/<branch> are
    pushed first when each is a transition commit alone and passes the secret scan, and any other commit ahead is
    named in the refusal (publish_pending); not given, any commit ahead refuses. tell(line): the line of each commit
    so pushed, the shape line and the left uncommitted lines (default: say). at_push: the test seam run while the push
    runs (module docstring). first: a Written, the commit made right before this one (a request written by hand, new in
    the index), checked as it is; the checks and the operation then read the data root with it, both commits go in one
    push, and a refusal of either undoes both. hand: a branch ahead with commits that are no transition is no refusal:
    the commit sits on them and all are pushed together, each scanned for secrets first, and a push that fails leaves
    the commit on branch (module docstring); it takes pending. stays False, with hand: nothing stays on branch (module
    docstring, "With stays False").

    Returns None when there was nothing to move, else {'sha', 'title', 'items', 'redone'} ('pushed' False with
    on='head', and with 'kept' True for a commit whose push failed; 'first' {'sha', 'title'} of the commit made before
    it; 'sha' None when only that one was made; 'under' the lines of the commits it sat on, pushed with it). Raises
    common.Refused with every reason, the repository rolled back to where it was and nothing pushed; common.Usage for a
    wrong place."""
    say = say or (lambda line: print(line, file=sys.stderr))
    if clean not in CLEAN:
        raise common.Usage(f'clean is one of {", ".join(CLEAN)}: {clean}')
    if on not in ON:
        raise common.Usage(f'on is one of {", ".join(ON)}: {on}')
    edited = {str(path).replace(os.sep, '/') for path in edited}
    top, rel = locate(repo, data_root)
    data = os.path.join(top, rel) if rel != '.' else top
    name = os.path.basename(data)
    tracking = f'refs/remotes/{remote}/{branch}'
    where = f'{remote}/{branch}'
    options = {'index_py': index_py, 'index_args': index_args, 'scanner': scanner, 'say': say,
               'agent_marker': agent_marker}  # fmt: skip
    keeps = hand and on == 'remote'
    redone = stuck = False
    while True:
        if keeps:
            place = stand(top, rel, branch, remote, pending, index_py, tell or say, index_args, scanner, stuck)
        elif on == 'remote':
            fetch(top, remote)
            base, left = common.rev(top, tracking), []
            if pending is not None and base is not None:
                base, left, *_ = publish_pending(
                    top, rel, branch, remote, base, pending, index_py, tell or say, index_args, scanner
                )
            place = Stand(base, tuple(left))
        else:
            place = Stand(common.rev(top, f'refs/heads/{branch}'))
        base, left, held, behind = place.base, list(place.problems), place.held, place.behind
        if place.why and not stays:
            raise refusal(f'{title}: nothing was committed or pushed', [place.why])
        read = 'head' if place.why else on
        made = []
        try:
            if first is not None:
                carried = edited | {str(path).replace(os.sep, '/') for path in first.edited}
                problems = repo_problems(top, rel, branch, remote, base, clean, read, carried, bool(behind))
                problems += left
                if problems:
                    raise refusal(f'{first.title}: nothing was committed or pushed', problems)
                if behind and not _bring(top, base):
                    stuck = True
                    continue
                behind = None
                one = _make(top, rel, branch, where, base, first, None, options)
                made += [one] if one else []
            at = made[-1].sha if made else base
            tmp, copy = remote_copy(top, at, rel, name)
            try:
                problems = repo_problems(top, rel, branch, remote, at, clean, read, edited, bool(behind)) + left
                if copy is not None and checks is not None:
                    problems += list(checks(copy) or [])
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
            if problems:
                raise refusal(f'{title}: nothing was committed or pushed', problems)
            _hook(hook, 'AFTER_CHECKS')
            problem = head_moved(top, branch, behind or at)
            if problem:
                raise refusal(f'{title}: nothing was committed or pushed', [problem])
            if behind and not _bring(top, base):
                stuck = True
                continue
            moved = _make(top, rel, branch, where, at, Written(title, operation, body, edited), hook, options)
            made += [moved] if moved else []
            if not made:
                if held:
                    say(held_line(top, branch, remote, held))
                return None
            problems = [] if place.why else pending_scan_problems(top, held, scanner)
            if problems:
                raise refusal(f'{title}: rolled back; nothing was committed or pushed', problems)
        except (common.Refused, common.Usage, OSError, subprocess.SubprocessError):
            _undo(made, say)
            raise
        for one in made:
            if shape_line and one.said:
                (tell or say)(one.said)
        tip = made[-1].sha
        done = {'sha': moved.sha if moved else None, 'title': moved.title if moved else title,
                'items': moved.items if moved else [], 'redone': redone}  # fmt: skip
        if first is not None and made[0] is not moved:
            done['first'] = {'sha': made[0].sha, 'title': made[0].title}
        if on == 'head':
            left_lines(top, clean, tell or say)
            return {**done, 'redone': False, 'pushed': False}
        kept, missing, again = place.why, place.missing, None
        if not kept:
            problems = push_scan_problems(top, made, scanner)
            if problems:
                _undo(made, say)
                raise refusal(f'{done["title"]}: rolled back; nothing was committed or pushed', problems)
            _hook(hook, 'BEFORE_PUSH')
            problem = head_moved(top, branch, tip)
            if problem:
                _undo(made, say)
                raise refusal(f'{done["title"]}: its commit was undone; nothing was pushed', [problem])
            _hook(hook, 'AT_PUSH')
            during = (lambda: _hook(at_push, 'AT_PUSH')) if at_push is not None else None
            pushed, why = _push(top, remote, tip, branch, during)
            if pushed:
                if head_moved(top, branch, tip):
                    say(
                        f'attention: {branch} moved during the push (another operation): only {tip[:12]} was pushed; '
                        f'{branch} stays where that one put it'
                    )
                left_lines(top, clean, tell or say)
                return {**done, 'under': under_lines(held)} if held else done
            if keeps:
                kept, missing, again = failed_push(top, branch, remote, base, tip, why)
                if held or redone or head_moved(top, branch, tip):
                    again = None
                if not stays and not again:
                    _undo(made, say)
                    raise refused_push(done['title'], where, kept, redone and missing)
        if kept and not again:
            say(kept_line(data, branch, remote, kept, missing))
            left_lines(top, clean, tell or say)
            return {**done, 'pushed': False, 'kept': True}
        if not _undo(made, say):
            raise common.Refused(
                f'the push of {branch} failed and {branch} moved meanwhile: another operation is moving the '
                'repository; nothing was pushed; run it again once it ends'
            )
        if again:
            stuck, redone = not _bring(top, again), True
            if not stuck:
                say(moved_line(branch, where))
            continue
        try:
            fetch(top, remote)
        except common.Refused as exc:
            raise common.Refused(f'the push of {branch} failed and {remote} cannot be fetched: rolled back') from exc
        now = common.rev(top, tracking)
        if now == base:
            raise common.Refused(f'the push of {branch} was refused ({why}): rolled back; nothing was pushed')
        if redone:
            raise common.Refused(
                f'{remote}/{branch} moved again during the push: rolled back; nothing was pushed; run it again'
            )
        if now is None or not common.is_ancestor(top, base, now):
            raise common.Refused(
                f'{remote}/{branch} moved and no longer holds {branch}: rolled back; nothing was pushed'
            )
        if not _bring(top, tracking):
            raise common.Refused(
                f'{remote}/{branch} moved and {branch} could not be fast-forwarded to it: rolled back; nothing was '
                'pushed'
            )
        say(moved_line(branch, where))
        redone = True


@dataclasses.dataclass(frozen=True)
class Written:
    """A transition commit to make (_make): its title, its operation, its body and the paths the caller edited that it
    carries, each as commit's."""

    title: str
    operation: object
    body: str = ''
    edited: tuple = ()


class _Made:
    """A commit _make made on a base: its sha, title, items, the line index_py shape printed (said), whether every
    file it carries was scanned for secrets when it was made (scanned), and what its rollback needs."""

    def __init__(self, place, sha, move, own, before, said, scanned=False):
        """place: (repo, rel, branch, base), as rollback takes them."""
        self.place, self.sha, self.own, self.before, self.said = place, sha, own, before, said
        self.title, self.items, self.scanned = move.title, list(move.items), scanned

    def undo(self, say):
        """Undoes the commit (rollback); whether the repository is back on its base."""
        return rollback(*self.place, self.before, self.sha, self.own, say)


def push_scan_problems(repo, made, scanner):
    """The secret scan of the commits a transition made (each a _Made, the first on its base), before their push: one
    scan of them all (<tip> --not <base>) by the scanner given (the contract of leave.scan), but when every one was
    scanned whole when it was made (it carried a file the caller edited) or no scanner is given (a transition alone,
    the index program's own writing). [] when it passes, else one problem naming the commits, with what the scanner
    printed."""
    if not scanner or not made or all(one.scanned for one in made):
        return []
    base, tip = made[0].place[3], made[-1].sha
    problem = leave.scan(repo, [tip, '--not', base], scanner)
    return [f'{", ".join(f"{one.sha[:12]} {one.title}" for one in made)}: {problem}'] if problem else []


def _undo(made, say):
    """Undoes the commits of a run, the last one first; whether the repository is back where it was. Once one finds
    the branch moved by another operation, and says it, the ones under it only put the person's files back."""
    back = True
    for one in reversed(made):
        back = one.undo(say if back else lambda line: None) and back
    return back


def _make(top, rel, branch, where, base, what, hook, options):
    """Makes one commit (what: a Written) on base, HEAD of branch, not pushed: its operation, the secret scan of what
    it carries edited, the commit and its shape. where: the remote branch, for the messages; options: index_py,
    index_args, scanner, say and agent_marker, as commit's. Returns a _Made, or None when there is nothing to move.
    Raises common.Refused with every reason, rolled back to base."""
    index_py, index_args = options['index_py'], options['index_args']
    scanner, say = options['scanner'], options['say']
    title, edited = what.title, set(what.edited)
    name = os.path.basename(os.path.join(top, rel) if rel != '.' else top)
    before = Before(top, rel)
    move = Move(title, what.body)
    try:
        what.operation(move)
    except common.Refused as exc:
        own = written(top, rel, before, move.items, index_py, base, name, index_args)
        rollback(top, rel, branch, base, before, None, own, say)
        raise refusal(
            f'{title} was refused by the operation: rolled back; nothing was committed or pushed', [exc]
        ) from exc
    if move.nothing:
        return None
    own = written(top, rel, before, move.items, index_py, base, name, index_args)
    if not move.shape:
        rollback(top, rel, branch, base, before, None, own, say)
        raise common.Refused(f'{move.title}: the operation named no shape: rolled back; nothing was committed')
    move.shape = edited_shape(move.shape, own, edited)
    dirty = [p for p in own if p in before.status and p not in edited]
    if dirty:
        rollback(top, rel, branch, base, before, None, own, say)
        raise refusal(
            f"{move.title}: files of this move had changes not committed (another session's?), kept as they "
            'were; commit them by path first; nothing was committed or pushed',
            dirty,
        )
    # A commit that carries a file the caller edited: every file it carries is scanned, as the operation left
    # it (an edited file the operation moved is scanned at its new path).
    carried = own if any(p in edited for p in own) else []
    scanned, problems = leave.scan_files(top, base, carried, scanner, say)
    if problems:
        rollback(top, rel, branch, base, before, None, own, say)
        raise refusal(f'{move.title}: nothing was committed or pushed', problems)
    _hook(hook, 'AFTER_OPERATION')
    problem = head_moved(top, branch, base)
    if problem:
        rollback(top, rel, branch, base, before, None, own, say)
        raise refusal(f'{move.title}: rolled back; nothing was committed or pushed', [problem])
    _hook(hook, 'BEFORE_COMMIT')
    made, why = _commit(top, own, move.message(options['agent_marker']))
    if made is None:
        problem = head_moved(top, branch, base)
        rollback(top, rel, branch, base, before, None, own, say)
        if problem:
            raise refusal(f'{move.title}: the commit failed; rolled back; nothing was committed or pushed', [problem])
        raise refusal(f'the commit of {move.title} failed: rolled back; nothing was pushed', [why])
    if common.out(top, 'rev-list', '--parents', '-n', '1', made) != f'{made} {base}':
        parent = common.rev(top, f'{made}^')
        problem = (
            f'the commit was made on {parent[:12] if parent else "no parent"}, not on {where} '
            f'{base[:12]}: {branch} moved during this operation; another operation is moving the repository; '
            'run it again once it ends'
        )
        rollback(top, rel, branch, base, before, made, own, say)
        raise refusal(f'{move.title}: its commit was undone; nothing was pushed', [problem])
    problems = [
        f'{path} changed between the secret scan and the commit; nothing changed'
        for path, blob in sorted(scanned.items())
        if common.out(top, 'rev-parse', '-q', '--verify', f'{made}:{path}', check=False) != blob
    ]
    if problems:
        rollback(top, rel, branch, base, before, made, own, say)
        raise refusal(f'{move.title}: its commit was undone; nothing was pushed', problems)
    problems, said = _shape(top, rel, base, made, move.shape, index_py, index_args)
    if problems:
        rollback(top, rel, branch, base, before, made, own, say)
        if status_map(top) != before.status:
            say(
                'attention: the repository holds files that were not there before (git status): something else '
                'wrote them during the commit (a git hook?); nothing deletes them'
            )
        raise refusal(f'the commit is not only {move.title}: rolled back, nothing was pushed', problems)
    return _Made((top, rel, branch, base), made, move, own, before, said, scanned=bool(carried))


def commit_from_head(
    repo,
    data_root,
    branch,
    remote,
    title,
    spec,
    operation_on,
    index_py,
    body='',
    agent_marker=False,
    say=None,
    hook=None,
    index_args=(),
    scanner=None,
    pending=None,
    tell=None,
    at_push=None,
    with_file=False,
    stays=True,
):
    """Makes one transition commit of the index file of the item spec, from what HEAD holds (module docstring), and
    pushes it when remote is given ('' or None: it stays on branch). operation_on(data): the operation (as commit's) on
    the data root at data, the copy it is run on; its Move's base is the commit that copy holds. with_file: the item's
    file goes with it as it is on disk, when it has changes not committed. spec None: a commit of the moves of the
    items the operation names in move.items (module docstring, moved_files); nothing to move: move.nothing. stays: as
    commit's with hand. The other parameters: as commit's.

    The data root is in a repository of its own: the commits ahead, a branch behind and a push that fails are as commit
    has them with hand (stand, failed_push), and the branch is judged as commit judges it, but for what is not
    committed. HEAD moved by another operation, or the remote moved during the push: made again, once.

    Returns None when the item, and its file with with_file, stay as HEAD holds them, else {'sha', 'title', 'items',
    'redone', 'pushed'} ('kept' and 'under': as commit's). Raises common.Refused with every reason, nothing committed or
    pushed."""
    say = say or (lambda line: print(line, file=sys.stderr))
    tell = tell or say
    top, rel = locate(repo, data_root)
    data = os.path.join(top, rel) if rel != '.' else top
    name = os.path.basename(data)
    where = f'{remote}/{branch}'
    redone = stuck = False
    while True:
        if remote:
            place = stand(top, rel, branch, remote, pending, index_py, tell, index_args, scanner, stuck)
        else:
            place = Stand(common.rev(top, f'refs/heads/{branch}'))
        base, held, behind = place.base, place.held, place.behind
        if place.why and not stays:
            raise refusal(f'{title}: nothing was committed or pushed', [place.why])
        read = 'remote' if remote and not place.why else 'head'
        problems = repo_problems(top, rel, branch, remote, base, 'any', read, bring=bool(behind))
        problems += place.problems
        if problems:
            raise refusal(f'{title}: nothing was committed or pushed', problems)
        _hook(hook, 'AFTER_CHECKS')
        move = Move(title, body, base)
        tmp, copy = remote_copy(top, base, rel, name)
        kept_tmp, at_base = remote_copy(top, base, rel, name) if spec is None else (None, None)
        try:
            was = item_in(index_py, copy, spec, index_args) if spec else None
            scanned = {}
            if with_file and was:
                own = '/'.join(str(was['path']).split('/')[1:])
                edited = [prefix_of(rel) + own] if prefix_of(rel) + own in status_map(top) else []
                scanned, problems = leave.scan_files(top, base, edited, scanner, say)
                if problems:
                    raise refusal(f'{title}: nothing was committed or pushed', problems)
                for path in scanned:
                    shutil.copy(os.path.join(top, path), os.path.join(copy, own))
            try:
                operation_on(copy)(move)
            except common.Refused as exc:
                raise refusal(f'{title} was refused by the operation: nothing was committed or pushed', [exc]) from exc
            now = item_in(index_py, copy, spec, index_args) if spec else None
            if move.nothing if spec is None else (now is None or (now == was and not scanned)):
                if held:
                    say(held_line(top, branch, remote, held))
                return None
            if spec is None:
                specs = list(move.items)
                files, problems = moved_files(top, rel, base, index_py, at_base, copy, specs, index_args)
                if problems:
                    raise refusal(f'{move.title}: nothing was committed or pushed', problems)
            else:
                specs = [spec]
                index = f'{prefix_of(rel)}{str(now["path"]).split("/")[1]}/index.json'
                files = {path: os.path.join(copy, path[len(prefix_of(rel)) :]) for path in (index, *scanned)}
            _hook(hook, 'AFTER_OPERATION')
            made, blobs = leave.file_commit(top, base, files, message=move.message(agent_marker))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
            if kept_tmp:
                shutil.rmtree(kept_tmp, ignore_errors=True)
        problems = [
            f'{path} changed between the secret scan and the commit; nothing changed'
            for path, blob in sorted(scanned.items())
            if blobs[path] != blob
        ]
        if problems:
            raise refusal(f'{title}: nothing was committed or pushed', problems)
        shape = edited_shape(move.shape, scanned, scanned)
        problems, said = _shape(top, rel, base, made, shape, index_py, index_args)
        if problems:
            raise refusal(f'the commit is not only {title}: nothing was committed or pushed', problems)
        problems = [] if place.why else pending_scan_problems(top, held, scanner)
        if remote and not place.why and scanner and not problems:
            problem = leave.scan(top, [made, '--not', base], scanner)
            problems = [f'{made[:12]} {move.title}: {problem}'] if problem else []
        if problems:
            raise refusal(f'{title}: nothing was committed or pushed', problems)
        _hook(hook, 'BEFORE_COMMIT')
        problem = advance(top, rel, branch, behind, base, where, index_py, say) if behind else None
        if problem and head_moved(top, branch, behind) is None:
            stuck = True
            continue
        problem = problem or advance(top, rel, branch, base, made, title, index_py, say, scanned)
        if problem:
            if redone:
                raise refusal(f'{title}: nothing was committed or pushed', [problem])
            say(f'{branch} moved during this operation: checking and committing again, once')
            redone = True
            continue
        done = {'sha': made, 'title': move.title, 'items': specs, 'redone': redone, 'pushed': False}
        kept, missing = place.why, place.missing
        if remote and not kept:
            _hook(hook, 'BEFORE_PUSH')
            _hook(hook, 'AT_PUSH')
            during = (lambda: _hook(at_push, 'AT_PUSH')) if at_push is not None else None
            done['pushed'], why = _push(top, remote, made, branch, during)
            if not done['pushed']:
                kept, missing, again = failed_push(top, branch, remote, base, made, why)
                undo = again and not held and not redone
                if undo and advance(top, rel, branch, made, base, f'undo {title}', index_py, say, scanned) is None:
                    stuck, redone = advance(top, rel, branch, base, again, where, index_py, say) is not None, True
                    if not stuck:
                        say(moved_line(branch, where))
                    continue
                if not stays:
                    if not undo:
                        advance(top, rel, branch, made, base, f'undo {title}', index_py, say, scanned)
                    raise refused_push(title, where, kept, redone and missing)
        if said:
            tell(said)
        if kept:
            say(kept_line(data, branch, remote, kept, missing))
            done['kept'] = True
        left_lines(top, 'own', tell)
        return {**done, 'under': under_lines(held)} if held and done['pushed'] else done


def unreachable(repo, remote):
    """Fetches the remote: None, or why it cannot be read, on one line."""
    try:
        fetch(repo, remote)
    except common.Refused as exc:
        return ' '.join(str(exc.__cause__ or exc).split())
    return None


def item_in(index_py, data, spec, index_args=()):
    """The item of the index of the data root for spec, or None."""
    try:
        return json.loads(index_run(index_py, data, *index_args, 'show', spec, '--json').stdout)['item']
    except (ValueError, KeyError, TypeError):
        return None


def moved_files(repo, rel, base, index_py, before, after, specs, index_args=()):
    """The files of a commit of the moves of specs made on a copy (commit_from_head with no spec), and its problems:
    ({path relative to repo: the file in after, None for one after no longer holds}, [one line each]). The files: of
    each item, its file at its path in before (the copy of the data root at base) and in after (the copy the
    operation moved), and the index.json of their collections. The problems: an item one of the copies does not have,
    and a change not committed in the repository (another session's) to the file of an item: the commit holds the
    moves alone, and such a change would be lost under them. A change not committed to an index.json, the entry of an
    item included, is no problem: it never enters the commit and follows on top of it (advance, follow)."""
    prefix = prefix_of(rel)
    status = status_map(repo)
    files, problems = {}, []
    for spec in specs:
        was, now = item_in(index_py, before, spec, index_args), item_in(index_py, after, spec, index_args)
        if was is None or now is None:
            where = f'at {base[:12]}' if was is None else 'after the move'
            problems.append(f'{spec}: the index {where} does not have it')
            continue
        for item in (was, now):
            parts = str(item['path']).split('/')
            path = prefix + '/'.join(parts[1:])
            index = f'{prefix}{parts[1]}/index.json'
            for one in (path, index):
                full = os.path.join(after, one[len(prefix) :])
                files[one] = full if os.path.isfile(full) else None
            if path in status:
                problems.append(f"{path} has changes not committed (another session's?): commit it by path first")
    return files, sorted(set(problems), key=problems.index)


def advance(repo, rel, branch, old, new, what, index_py, say, carried=()):
    """Moves <branch>, checked out at old, to new (a compare-and-swap of HEAD), then each file that differs between
    them, in git's index and on disk: an index.json of the data root follows (follow), what is not committed in it kept;
    any other is put as new holds it, but for those of carried, the person's edits the commit holds, which stay on disk
    as they are. what: what the move brings, for the messages. Returns None, or why nothing was moved: HEAD is not
    branch at old, or one of those other files has changes not committed."""
    names = common.git(repo, 'diff', '--name-only', '-z', '--no-renames', old, new).stdout
    names = [path for path in names.split('\0') if path]
    copies = []
    try:
        for commit_sha in (old, new):
            copies.append(remote_copy(repo, commit_sha, rel, 'data'))

        def sides(path):
            """The file at path in the copies of old and new."""
            return [os.path.join(copy or os.devnull, path[len(prefix_of(rel)) :]) for _, copy in copies]

        indexes = [path for path in index_files(names, rel) if all(os.path.isfile(side) for side in sides(path))]
        kept = {*indexes, *carried}
        held = sorted(path for path in status_map(repo) if path in names and path not in kept)
        if held:
            return f'not committed here, and changed by {what}: {", ".join(held)}'
        problem = head_moved(repo, branch, old)
        if problem:
            return problem
        done = common.git(repo, 'update-ref', '-m', f'workbranch: {what}', 'HEAD', new, old, check=False)
        if done.returncode != 0:
            return head_moved(repo, branch, old) or f'{branch} could not be moved: {done.stderr.strip()}'
        for path in names:
            if path not in kept:
                restore(repo, new, path)
                continue
            why = follow(os.path.join(repo, path), *sides(path), index_py) if path in indexes else None
            if why:
                say(
                    f'attention: {path} on disk stays as it was: its change not committed cannot be merged with {what} '
                    f'({why})'
                )
            common.git(repo, 'reset', '-q', '--', path, check=False)
            if common.git(repo, 'diff', '--cached', '--quiet', 'HEAD', '--', path, check=False).returncode != 0:
                say(f"attention: git's index still holds the old {path}: run git reset -q -- {path} in {repo}")
    finally:
        for tmp, _ in copies:
            shutil.rmtree(tmp, ignore_errors=True)
    return None


# How many times follow reads a file again when another session writes it meanwhile.
FOLLOW_TRIES = 3


def follow(file, old, new, index_py):
    """Brings the change of an index file from old to new (two files, in folders of the caller's own) into file, the one
    on disk, whatever else changed there kept: file as old holds it becomes new; else the three-way merge of the index
    program (merge-driver <old> <a copy of file> <new>). Returns None, or why file was left as it was, on one line."""

    def read(path):
        """The bytes of a file."""
        with open(path, 'rb') as handle:
            return handle.read()

    mine = f'{old}.ours'
    for _ in range(FOLLOW_TRIES):
        try:
            ours = read(file)
            text = read(new)
            if ours != read(old):
                with open(mine, 'wb') as handle:
                    handle.write(ours)
                root = os.path.dirname(os.path.dirname(old))
                done = index_run(index_py, root, 'merge-driver', old, mine, new)
                if done.returncode != 0:
                    lines = [line for line in (done.stdout + done.stderr).splitlines() if line.startswith('conflict: ')]
                    return '; '.join(line.removeprefix('conflict: ') for line in lines) or f'exit {done.returncode}'
                text = read(mine)
            if read(file) != ours:
                continue
            if text != ours:
                with open(file, 'wb') as handle:
                    handle.write(text)
            return None
        except OSError as error:
            return str(error)
    return 'another session keeps writing it'


def edited_shape(shape, own, edited):
    """The shape of a move whose commit carries a path the caller edited (edited, among own): with --edited added
    when it has neither --edited nor --add (a new item, checked whole); else the shape as it is."""
    if not any(path in edited for path in own) or '--edited' in shape or '--add' in shape:
        return list(shape)
    return [*shape, '--edited']


def left_lines(repo, clean, tell):
    """With clean='own': one line "left uncommitted: <path>" per path git status still shows after the commit (a
    file of another kind the person left, never staged or committed by the move), sorted."""
    if clean != 'own':
        return
    for path in sorted(status_map(repo)):
        tell(f'left uncommitted: {path}')


def _hook(hook, moment):
    """Runs the test seam at a moment (module docstring); its result and errors are ignored."""
    if hook is None:
        return
    try:
        hook(moment)
    except Exception:  # noqa: BLE001 - a seam of the tests never stops the operation: the checks after it judge
        pass


def _own(repo, rel, base, name, items, index_py, index_args=()):
    """own_paths of the items, read on a copy of the data root at base (removed after) and in the repository."""
    if not items:
        return []
    try:
        tmp, copy = remote_copy(repo, base, rel, name)
    except common.Refused:
        tmp, copy = None, None
    try:
        return own_paths(repo, rel, items, index_py, copy, index_args)
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)


def _commit(repo, own, message):
    """Stages the own paths and commits them alone (git commit --only), whatever else the index holds: (the new HEAD,
    ''), or (None, what git and its hooks said) when git refused. A path neither on disk nor in HEAD is left out."""
    paths = [
        p
        for p in own
        if os.path.lexists(os.path.join(repo, p))
        or common.git(repo, 'cat-file', '-e', f'HEAD:{p}', check=False).returncode == 0
    ]
    if not paths:
        return None, 'nothing of the move is on disk or in HEAD'
    for words in (('add', '-A', '--', *paths), ('commit', '-q', '-m', message, '--only', '--', *paths)):
        done = common.git(repo, *words, check=False)
        if done.returncode != 0:
            return None, (done.stdout + done.stderr).strip() or f'git {words[0]}: exit {done.returncode}'
    return common.rev(repo, 'HEAD'), ''


def _push(repo, remote, made, branch, during=None):
    """Pushes the commit made, by its sha, to refs/heads/<branch> of the remote, never forced: (True, '') or (False,
    git's message). during: run once git push has started, before its result is read (common.git)."""
    try:
        done = common.git(repo, 'push', '-q', remote, f'{made}:refs/heads/{branch}', check=False, during=during)
    except common.Refused as exc:
        return False, str(exc)
    if done.returncode == 0:
        return True, ''
    return False, (done.stderr or done.stdout).strip() or f'exit {done.returncode}'
