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

The code is in six modules of this package, each usable alone (./README.md, "Libraries"), and this module gives every
name its callers use (transition.commit, transition.Move, transition.index_run...): data_root (where the data root is,
its paths, the index program run on it, its copies), work_tree (the working tree around an operation: its status,
Before, the paths it wrote, the checks of the repository, the rollback), one_commit (one transition commit on a base:
Move, Written, the commit and its shape, its secret scans, its undo, the test seam), upstream (the remote branch: the
fetch and the push, the commits ahead of it, Held, stand and Stand, what a push that fails leaves), commit_move
(commit) and from_head (commit_from_head, advance, follow). "module docstring", in the docstrings of those modules, is
this one.
"""

# The modules shutil and tempfile, which callers reach as transition.shutil and transition.tempfile (inbranch).
import shutil
import tempfile

from .commit_move import CLEAN, ON, commit
from .data_root import (
    NotARepository,
    has_index,
    index_files,
    index_run,
    item_in,
    locate,
    prefix_of,
    remote_copy,
    tree_of,
    under,
    view_copy,
)
from .from_head import FOLLOW_TRIES, advance, commit_from_head, follow, moved_files
from .one_commit import (
    MARKER,
    MOMENTS,
    Move,
    Written,
    _shape,
    edited_shape,
    push_scan_problems,
    refusal,
    shape_problems,
)
from .upstream import (
    Held,
    Stand,
    ahead_commits,
    failed_push,
    fetch,
    held_line,
    kept_line,
    moved_line,
    no_scanner_problems,
    not_here,
    pending_problems,
    pending_scan_problems,
    publish_pending,
    refused_push,
    said_by_remote,
    stand,
    under_lines,
    unreachable,
)
from .work_tree import (
    Before,
    data_folders,
    head_moved,
    left_lines,
    own_paths,
    repo_problems,
    restore,
    rollback,
    status_map,
    written,
)

__all__ = [
    'CLEAN',
    'FOLLOW_TRIES',
    'MARKER',
    'MOMENTS',
    'ON',
    'Before',
    'Held',
    'Move',
    'NotARepository',
    'Stand',
    'Written',
    '_shape',
    'advance',
    'ahead_commits',
    'commit',
    'commit_from_head',
    'data_folders',
    'edited_shape',
    'failed_push',
    'fetch',
    'follow',
    'has_index',
    'head_moved',
    'held_line',
    'index_files',
    'index_run',
    'item_in',
    'kept_line',
    'left_lines',
    'locate',
    'moved_files',
    'moved_line',
    'no_scanner_problems',
    'not_here',
    'own_paths',
    'pending_problems',
    'pending_scan_problems',
    'prefix_of',
    'publish_pending',
    'push_scan_problems',
    'refusal',
    'refused_push',
    'remote_copy',
    'repo_problems',
    'restore',
    'rollback',
    'said_by_remote',
    'shape_problems',
    'shutil',
    'stand',
    'status_map',
    'tempfile',
    'tree_of',
    'under',
    'under_lines',
    'unreachable',
    'view_copy',
    'written',
]
