"""The moves of the requests and plans of a data root that sits inside the repository the work branches are cloned
from: the checks a transition commit reads on a copy of the remote's data root, the operations it runs (an archive of
the requests and plans in a final status among them), and the record of a merge made in the work branch itself.

When the data root is a folder of the work repository (one repository, its branches the shared base and the work
branches), its index moves on the shared branch only by a transition commit that sits right on what the remote holds
(transition.commit with on='remote'): each check below reads the index of that remote copy, never the local one. The
record of a merge (merged_in_branch) is a commit of the work branch path, made before the merge, so the base gets the
move with the work it records.

Everything comes as a parameter: the index program's path (index_py) and its global options, the data root (or its
copy), the repository, the names, and the statuses of a request and of a plan (Statuses, built by the caller from its
own input); nothing here names a folder or a status. Beyond what transition.py says of it, the index program answers
eligible <kind>:<name> (exit 0 eligible, 3 held only by the person's decision with a line "ask: request:<name>:
<reasons>", 1 refused), move <kind>:<name> <status> [--start-anyway] (printing "accepted: <reasons>" for a start by the
person's decision), move <kind>:<name> <status> --repair --reason <text> (its kind's repair move of an item with a step
not done, "repair": true and the reason kept in that history entry), steps-left <kind>:<name> ("<id> <status>" of each
step not done, exit 1 when any, 0 when none), drop <kind>:<name> [--reason <text>] [--by <name>] (to its kind's drop
status, the reason and by kept in that history entry; with --by, every other item whose after or notWith names it names
the substitute instead, one line "moved: <kind>:<name> <after|notWith> <dropped> -> <substitute>" each), set
<kind>:<name> <field>=<value> and [--dry-run] archive [--requests | --plans] [--days <n>] (one line "moved:
<kind>:<name> <from> -> <to> (<path>)" per item, "would be moved: ..." with --dry-run). Its requests are
<data root>/<requests>/<status>/<name>.md, recorded in <data root>/<requests>/index.json (<requests>: the collection
Statuses names).

The titles of those transition commits name their shape: pending_shape gives it for a commit a stopped run left
unpushed, so the next transition pushes it first (transition.publish_pending).

The code is in five modules of this package, each usable alone (./README.md, "Libraries"), and this module gives every
name of theirs (requests.show, requests.Statuses, requests.move_operation...): request_forms (the statuses, the names
and files of the requests, the line of a start over), request_checks (the checks of each move on a copy of the data
root, and the index program's answers they read), request_moves (the operations of the transition commits of a request
and their shapes, the titles, the shape of a commit left unpushed), request_merge (the record of a merge) and
request_batch (the archive and the release).
"""

from .request_batch import (
    MOVED,
    archive_finals,
    archive_moves,
    archive_operation,
    archive_title,
    common_spec,
    reached,
    release_moves,
    release_operation,
    release_title,
    stage_release,
)
from .request_checks import (
    ANYWAY,
    ASK,
    birth_problems,
    drop_problems,
    held_by_decision,
    in_progress_refusal,
    not_on_remote,
    put_back_problems,
    repair_problems,
    show,
    start_problems,
    steps_left,
)
from .request_forms import (
    DISCARDED,
    FIELDS,
    NAME,
    SUFFIX,
    Statuses,
    add_discarded_line,
    awaits_discarded_line,
    collection_of,
    draft_title,
    file_templates,
    in_repo,
    is_path,
    item_form,
    request_at,
)
from .request_merge import (
    item_in_branch,
    merged_by_work,
    merged_in_branch,
    merged_operation,
    recorded_sha,
    repos_with,
    work_line,
    work_place,
)
from .request_moves import (
    ARCHIVED,
    EDITED,
    README,
    README_TEXT,
    REFERENCE,
    SUBSTITUTE,
    TITLES,
    WRITTEN,
    accepted_line,
    archived_shape,
    birth_operation,
    changed_fields,
    drop_dry_run,
    drop_operation,
    drop_shape,
    lines_said,
    move_operation,
    pending_shape,
    readmes_of,
    released_shape,
    repair_operation,
    repair_shape,
    with_line,
    write_readmes,
)

__all__ = [
    'ANYWAY',
    'ARCHIVED',
    'ASK',
    'DISCARDED',
    'EDITED',
    'FIELDS',
    'MOVED',
    'NAME',
    'README',
    'README_TEXT',
    'REFERENCE',
    'SUBSTITUTE',
    'SUFFIX',
    'Statuses',
    'TITLES',
    'WRITTEN',
    'accepted_line',
    'add_discarded_line',
    'archive_finals',
    'archive_moves',
    'archive_operation',
    'archive_title',
    'archived_shape',
    'awaits_discarded_line',
    'birth_operation',
    'birth_problems',
    'changed_fields',
    'collection_of',
    'common_spec',
    'draft_title',
    'drop_dry_run',
    'drop_operation',
    'drop_problems',
    'drop_shape',
    'file_templates',
    'held_by_decision',
    'in_progress_refusal',
    'in_repo',
    'is_path',
    'item_form',
    'item_in_branch',
    'lines_said',
    'merged_by_work',
    'merged_in_branch',
    'merged_operation',
    'move_operation',
    'not_on_remote',
    'pending_shape',
    'put_back_problems',
    'reached',
    'readmes_of',
    'recorded_sha',
    'release_moves',
    'release_operation',
    'release_title',
    'released_shape',
    'repair_operation',
    'repair_problems',
    'repair_shape',
    'repos_with',
    'request_at',
    'show',
    'stage_release',
    'start_problems',
    'steps_left',
    'with_line',
    'work_line',
    'work_place',
    'write_readmes',
]
