"""The commit of a move of the index (a transition commit) in the repository that holds the data root, and its push.

A transition commit moves items of the index of a data root (the index program, index_py: a start, a put back, a drop,
an archive...) in one commit of the repository holding it, on <branch>, sitting right on <remote>/<branch> as a fetch
just read it, and pushes it by a plain fast-forward, never forced. The data root is a folder of the repository
(data_root 'data' in it) or the repository itself (data_root '.'). Everything comes as a parameter: the repository,
the data root, the branch, the remote, the title and body, the checks, the operation and the path of the index
program.

The index program (index_py, a Python file run as python3 -I -B <index_py> --root <data root> [<index_args>]
<command>) answers: show <kind>:<name> --json, printing {"item": {..., "path": "<data root name>/<collection>/...",
...}}; and shape <commit> <shape...>, exit 0 when the commit is that move alone (its line printed), else its problems.
The index of a data root is a <collection>/index.json in a folder of it.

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
transition; every one a transition commit alone: each is pushed by its sha, oldest first, a plain fast-forward
("pushed: <title> <sha>"), and the new transition goes on on them. Any other commit ahead: refused as before, each
such commit named, nothing pushed. A commit ahead whose shape lets it carry content the shape does not pin (UNPINNED:
a file written or edited by hand, --add, --edited, --new-file: an add, a start over, an archive's README; a free text
of the index, --set, --repair: a drop's reason, a repair's; a path outside the data root, --root-only) is first
scanned for secrets on its own (<sha> --not <its parent>) by the scanner given: a secret found or a scan that cannot
run (no scanner included) refuses, naming that commit with what the scanner printed, nothing pushed. So is the commit
of a pure move whose move carries free text its shape lets through (free_text: a field of the history entry it
appended besides from and to, such as the accepted of a start by the person's decision; the status of an item no --to
names), naming that text. A pure move with none is not scanned and needs no scanner. Nothing ahead: nothing changes.

With on='head' (a repository that may have no remote, or commits not pushed yet), the commit
sits on the tip of <branch> as the repository holds it, with no fetch, and is not pushed: the caller pushes it
with what it sits on. edited: paths whose changes not committed before the operation belong to the move (a request
file the caller edited, committed with its move), never refused as another session's, and put back as they were on a
refusal. A commit that carries an edited path is scanned for secrets first: every file it carries, as it is on disk
after the operation, by the scanner given (the contract of leave.scan_files); a secret found, a scan that cannot run
(no scanner included), an edited path git ignores, or a blob committed that is not the one scanned: refused, rolled
back, nothing committed or pushed.

Test seam: the parameter hook of commit, a callable hook(moment) run at AFTER_CHECKS, AFTER_OPERATION, BEFORE_COMMIT,
BEFORE_PUSH and AT_PUSH (after the last check of HEAD, before git push), as another operation moving the repository
would; and the parameter at_push, the same kind of callable, run with AT_PUSH while the push of the transition commit
runs (git push started, its result not read yet). Only tests pass them (the entry: the profile's test_points), and
their results and errors are ignored: the checks after them judge.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile

from . import common, leave

MARKER = '[#automatic-agent-commit]'
# The options of index_py shape that let a commit carry content the shape does not pin: a file written or edited by
# hand (--add, --edited, --new-file), a free text of the index (--set, --repair: its reason) or a path outside the
# data root it does not judge (--root-only). A commit left ahead whose shape has one is scanned before it is pushed.
UNPINNED = ('--add', '--edited', '--new-file', '--set', '--repair', '--root-only')
# The options of index_py shape that take a value, and the fields of the history entry of a move its shape pins: from
# (the status the item was in) and to (the status a --to names; with none for the item, free text).
VALUED = ('--to', '--set', '--new-file', '--references')
PINNED = ('from', 'to')
MOMENTS = ('AFTER_CHECKS', 'AFTER_OPERATION', 'BEFORE_COMMIT', 'BEFORE_PUSH', 'AT_PUSH')
CLEAN = ('repo', 'own')
ON = ('remote', 'head')


class Move:
    """What an operation of a transition commit wrote, filled by the operation itself: items (the kind:name of the
    items it moves, set as soon as it knows them, before it writes, so a rollback finds their files), shape (the
    arguments of index_py shape after the commit: the items and options such as --to <status>), title and body (the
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


def repo_problems(repo, rel, branch, remote, base, clean='repo', on='remote', edited=()):
    """Why the repository cannot make a transition commit on base (the sha of <remote>/<branch> read right after the
    fetch; with on='head', the tip of branch itself), one line each: HEAD not on branch, a file not committed (clean
    'repo': any in the repository; 'own': an index.json of the data root, the files of the items being judged after
    the operation; never a path of edited, whose changes belong to the move), an edited path git ignores, branch not
    equal to base, no index at base."""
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
    else:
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
        if behind:
            problems.append(
                f'{branch} is {behind} commit(s) behind {remote}/{branch}: bring them first '
                f'(git merge --ff-only {remote}/{branch})'
            )
    if not has_index(repo, base, rel):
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
                common.git(repo, 'reset', '-q', source or 'HEAD', '--', path, check=False)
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
    """Why the commits ahead of base (ahead_commits) are not one line of transition commits alone, one line per
    commit that is not: a commit whose one parent is not the commit before it (a merge, a side line), a title
    pending(parent, sha, title) names no transition of (None), or a commit index_py shape refuses for that
    transition's shape."""
    return _pending(repo, rel, base, commits, pending, index_py, index_args)[0]


def _pending(repo, rel, base, commits, pending, index_py, index_args=()):
    """pending_problems, with the shape of each commit that passed: (problems, {sha: shape})."""
    problems, shapes, parent = [], {}, base
    for parents, sha, title in commits:
        named = f'{sha[:12]} {title}'
        if parents != [parent]:
            problems.append(f'{named}: not a transition commit (not one commit on the one before it)')
        else:
            shape = pending(parent, sha, title)
            if shape is None:
                problems.append(f'{named}: not a transition commit')
            else:
                found = shape_problems(repo, rel, parent, sha, shape, index_py, index_args)
                if found:
                    problems.append(f'{named}: not that transition commit alone: {"; ".join(found)}')
                else:
                    shapes[sha] = shape
        parent = sha
    return problems, shapes


def shape_items(shape):
    """(the <kind>:<name> items of the arguments of index_py shape, in order, {kind or None (every kind): the status of
    its --to}), the last --to of each winning, as index_py shape reads them."""
    specs, targets, words = [], {}, list(shape)
    while words:
        word = words.pop(0)
        if word in VALUED:
            value = words.pop(0) if words else ''
            if word == '--to':
                kind, equal, status = value.rpartition('=')
                targets[kind if equal else None] = status
        elif not word.startswith('-'):
            specs.append(word)
    return specs, targets


def item_of(index_py, data, spec, index_args=()):
    """The item of index_py show <spec> --json on the data root, or None when it has none or the index cannot show
    it."""
    if not data:
        return None
    try:
        done = index_run(index_py, data, *index_args, 'show', spec, '--json')
        item = json.loads(done.stdout)['item']
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError):
        return None
    return item if done.returncode == 0 and isinstance(item, dict) else None


def free_text(repo, rel, parent, sha, shape, index_py, index_args=()):
    """The free text the move of a commit carries that its shape lets through, one "<kind>:<name> <what>" each, in the
    order of its items: of each item of the shape, read by index_py show on copies of the data root at parent and at
    sha (removed after), each field of the history entries its move appended besides from and to ("history
    <field>": the accepted of a start by the person's decision, any text), and its new status when it moved and no
    --to of the shape names it ("status": any text, also the to of that entry). An item the index cannot show on either side:
    "<kind>:<name> unreadable" (scanned, to be safe). For the commit of a pure move, whose shape has no option of
    UNPINNED: such a commit is scanned only when this finds something."""
    specs, targets = shape_items(shape)
    name = os.path.basename(os.path.join(repo, rel) if rel != '.' else repo)
    copies, found = [], []
    try:
        for commit in (parent, sha):
            copies.append(remote_copy(repo, commit, rel, name))
        for spec in specs:
            old = item_of(index_py, copies[0][1], spec, index_args)
            new = item_of(index_py, copies[1][1], spec, index_args)
            if old is None or new is None:
                found.append(f'{spec} unreadable')
                continue
            before, after = old.get('history') or [], new.get('history') or []
            if not isinstance(before, list) or not isinstance(after, list):
                found.append(f'{spec} unreadable')
                continue
            added = after[len(before) :]
            fields = sorted({key for entry in added if isinstance(entry, dict) for key in entry} - set(PINNED))
            found += [f'{spec} history {field}' for field in fields]
            if any(not isinstance(entry, dict) for entry in added):
                found.append(f'{spec} history')
            kind = spec.partition(':')[0]
            if old.get('status') != new.get('status') and targets.get(kind, targets.get(None)) is None:
                found.append(f'{spec} status')
    finally:
        for tmp, _copy in copies:
            shutil.rmtree(tmp, ignore_errors=True)
    return found


def pending_scan_problems(repo, commits, shapes, scanner, free=None):
    """The secret scan of the commits ahead whose shape lets them carry content it does not pin (an option of
    UNPINNED), and of those free ({sha: the free text of its move, free_text}) names with some, each on its own (git
    rev-list <sha> --not <its parent>), by the scanner given (the contract of leave.scan): one problem per commit with
    a secret found or whose scan cannot run (no scanner included), naming the commit (and the free text of its move),
    with what the scanner printed. The commits of pure moves with no free text are not scanned."""
    problems, free = [], free or {}
    for parents, sha, title in commits:
        texts = free.get(sha) or []
        if not set(shapes.get(sha, ())) & set(UNPINNED) and not texts:
            continue
        problem = leave.scan(repo, [sha, '--not', parents[0]], scanner)
        if problem:
            said = f'free text in its move ({", ".join(texts)}): ' if texts else ''
            problems.append(f'{sha[:12]} {title}: {said}{problem}')
    return problems


def publish_pending(repo, rel, branch, remote, base, pending, index_py, say, index_args=(), scanner=None):
    """Pushes the transition commits a stopped run left on <branch> ahead of <remote>/<branch> (base), one by one, each
    by its sha, a plain fast-forward, one line "pushed: <title> <sha>" each: only when every commit ahead is a
    transition commit alone (pending_problems) and every one that may carry content its shape does not pin (its
    shape with an option of UNPINNED, or a pure move whose move carries free text: free_text) passes the secret scan
    (pending_scan_problems, scanner: the argv of the scan, the one a transition's own scan uses). Returns (the new
    base, the problems naming each commit that is not: then nothing is pushed). Nothing ahead, or a branch the checks
    refuse for another reason: (base, []), unchanged. Raises common.Refused when a push fails, naming what was pushed
    before it."""
    commits = ahead_commits(repo, branch, base)
    if not commits:
        return base, []
    problems, shapes = _pending(repo, rel, base, commits, pending, index_py, index_args)
    if problems:
        return base, problems
    free = {
        sha: free_text(repo, rel, parents[0], sha, shapes[sha], index_py, index_args)
        for parents, sha, _title in commits
        if not set(shapes[sha]) & set(UNPINNED)
    }
    problems = pending_scan_problems(repo, commits, shapes, scanner, free)
    if problems:
        return base, problems
    for parents, sha, title in commits:
        parent = parents[0]
        pushed, why = _push(repo, remote, sha, branch)
        if not pushed:
            raise common.Refused(
                f'the push of {title} {sha[:12]}, a transition commit left unpushed, failed ({why}): nothing more was '
                f'committed or pushed; {remote}/{branch} holds {parent[:12]}'
            )
        say(f'pushed: {title} {sha[:12]}')
    fetch(repo, remote)
    return common.rev(repo, f'refs/remotes/{remote}/{branch}'), []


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
    that carries an edited path, and of a commit left unpushed whose shape has an option of UNPINNED or whose pure
    move carries free text (module docstring);
    with none, such a commit is refused. pending(parent, sha, title): with
    on='remote', the shape of the transition a commit's title names (None for no transition's title); given, the
    commits a stopped run left on <branch> ahead of <remote>/<branch> are pushed first when each is a transition
    commit alone, and any other commit ahead is named in the refusal (publish_pending); not given, any commit ahead
    refuses. tell(line): the line of each commit so pushed, the shape line and the left uncommitted lines (default:
    say). at_push: the test seam run while the push runs (module docstring).

    Returns None when there was nothing to move, else {'sha', 'title', 'items', 'redone'} ('pushed' False with
    on='head'). Raises common.Refused with every reason, the repository rolled back to where it was and nothing
    pushed; common.Usage for a wrong place."""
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
    for attempt in (1, 2):
        if on == 'remote':
            fetch(top, remote)
            base = common.rev(top, tracking)
        else:
            base = common.rev(top, f'refs/heads/{branch}')
        left = []
        if on == 'remote' and pending is not None and base is not None:
            base, left = publish_pending(
                top, rel, branch, remote, base, pending, index_py, tell or say, index_args, scanner
            )
        tmp, copy = remote_copy(top, base, rel, name)
        try:
            problems = repo_problems(top, rel, branch, remote, base, clean, on, edited) + left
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
        before = Before(top, rel)
        move = Move(title, body)
        try:
            operation(move)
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
        made = _commit(top, own, move.message(agent_marker))
        if made is None:
            problem = head_moved(top, branch, base)
            rollback(top, rel, branch, base, before, None, own, say)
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
        if shape_line and said:
            (tell or say)(said)
        if on == 'head':
            left_lines(top, clean, tell or say)
            return {'sha': made, 'title': move.title, 'items': list(move.items), 'redone': False, 'pushed': False}
        _hook(hook, 'BEFORE_PUSH')
        problem = head_moved(top, branch, made)
        if problem:
            rollback(top, rel, branch, base, before, made, own, say)
            raise refusal(f'{move.title}: its commit was undone; nothing was pushed', [problem])
        _hook(hook, 'AT_PUSH')
        during = (lambda: _hook(at_push, 'AT_PUSH')) if at_push is not None else None
        pushed, why = _push(top, remote, made, branch, during)
        if pushed:
            if head_moved(top, branch, made):
                say(
                    f'attention: {branch} moved during the push (another operation): only {made[:12]} was pushed; '
                    f'{branch} stays where that one put it'
                )
            left_lines(top, clean, tell or say)
            return {'sha': made, 'title': move.title, 'items': list(move.items), 'redone': attempt == 2}
        if not rollback(top, rel, branch, base, before, made, own, say):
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
    """Stages the own paths and commits them alone (git commit --only), whatever else the index holds; the new HEAD,
    or None when git refused. A path neither on disk nor in HEAD is left out."""
    paths = [
        p
        for p in own
        if os.path.lexists(os.path.join(repo, p))
        or common.git(repo, 'cat-file', '-e', f'HEAD:{p}', check=False).returncode == 0
    ]
    if not paths or common.git(repo, 'add', '-A', '--', *paths, check=False).returncode != 0:
        return None
    if common.git(repo, 'commit', '-q', '-m', message, '--only', '--', *paths, check=False).returncode != 0:
        return None
    return common.rev(repo, 'HEAD')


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
