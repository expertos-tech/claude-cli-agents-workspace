# workbranch

A work branch: a branch of a git repository checked out at a path given as input, and everything that may happen to
it. What may happen to a branch (its type, its base, its start, whether a commit or a push of it is allowed) is the
answer of a git flow program given as input, never a rule of this package.

How to use it: [./docs/guide/workbranch.md](../docs/guide/workbranch.md).

## What it holds

Its entry, `./workbranch/workbranch.py`, the command line a caller runs by its path with a profile, and behind it a
Python package, `workbranch`, one module per responsibility, each taking what it works on as parameters. The entry
only reads the command line: each command is a method of `Entry` (`./workbranch/entry.py`), from the `entry_*`
modules.

| File | Responsibility |
| --- | --- |
| `./workbranch/workbranch.py` | The entry, the command line alone: the global options and the arguments of each command read, the command run on an `Entry` with the profile, `--help`, the exit codes |
| `./workbranch/usage.py` | The usage the entry's `--help` prints, byte for byte |
| `./workbranch/profile.py` | The profile: the layout and the programs of a profile file, read and checked, every path resolved |
| `./workbranch/entry_shared.py` | The names the parts of the entry share: the path of the entry script (the command of the hooks), the pattern of a work name, the work types `merged` refuses, the text of a refusal |
| `./workbranch/entry.py` | `Entry`, one run of the command line: the profile, the session, `--dry-run` and where its lines go; its commands are its methods, from the fourteen mixins below |
| `./workbranch/entry_works.py` | The works and their paths (`<works>/<work>/<repository name>`), the names of a path and of a work, the request a work records, the name of a request a command is given |
| `./workbranch/entry_data.py` | The data root of the profile and the transition commits made on it, a commit made from what `HEAD` holds with another session's change put back on top |
| `./workbranch/entry_own_clone.py` | A data root of its own with a remote: every transition in a temporary clone of that remote, a request written by hand carried into it, the checkout brought to what was pushed |
| `./workbranch/entry_open.py` | `open`, of one repository or of several (`--repos`, in named steps), the points of a command, and what an open checks, installs and records; a path that exists reopened |
| `./workbranch/entry_start.py` | `start`, and the start or the birth of the request of `open --request`, checked before any path opens |
| `./workbranch/entry_moves.py` | `repair`, `drop` and `archive`, and the work branch path a move of a data root kept in the work repository is committed in |
| `./workbranch/entry_flow_paths.py` | The paths only the git flow opens: the path of a way down (`open --by flow`) and a release path (`open --release`) |
| `./workbranch/entry_status.py` | `status` and `stop-check` |
| `./workbranch/entry_paths.py` | `run`, `push`, `leave`, `record`, `language` and `hook`, on the paths of a work |
| `./workbranch/entry_close.py` | `close`, `held`, `discard` (its request put back) and `start-over` |
| `./workbranch/entry_merged.py` | `merged`, and the checks of a request before its merge is recorded |
| `./workbranch/entry_index.py` | `index`, the index program run on the data root, the commands that change the steps of a request committed |
| `./workbranch/entry_release.py` | `release`: the moves of the requests a publication reached, committed, staged or checked |
| `./workbranch/entry_steps.py` | `step start`, `step done` and `step range` |
| `./workbranch/__init__.py` | The package, its modules and the programs a caller gives |
| `./workbranch/common.py` | Git calls, the errors and their exit codes, the argv of a program given as a path or a list, the call of the git flow program |
| `./workbranch/record.py` | The record of a work branch, in its path's own git configuration (`branch.<name>.*`; `release.*` for a release path, which has no branch), with the caller's own keys, the adoption of a record kept under other keys, and a record that lost its base |
| `./workbranch/place.py` | The judge of place: which work branch a folder belongs to, and whether a command line stays in it and leaves its `.git` alone |
| `./workbranch/containers.py` | The judge of docker, for the judge of place: a container, a build or a compose service that reaches only the path and what the work made runs; what the work made is kept in a file of the path's `.git`, so it may be changed and removed; anything else asks, with its reason |
| `./workbranch/containers.json` | What that judge knows: the subcommands, their options and what each one reaches, the keys of a compose service, the commands that publish. One it does not list asks |
| `./workbranch/kept_git.py` | The hooks and the configuration of a path's `.git`, taken before a container that may write there and put back after it, with what had changed |
| `./workbranch/life.py` | The local clone of a path with the refs of its remote alone; open, resume, status, close (with the tracking ref of a deleted branch in the source repository), discard and start over; the open, status and close of a release path |
| `./workbranch/hooks.py` | The git hooks of a work branch path and what each one does |
| `./workbranch/hook_files.py` | The text of each hook of a path, and whether git runs it there unchanged |
| `./workbranch/leave.py` | What may not leave the machine in a push, or in a range a caller gives |
| `./workbranch/push.py` | The push of a work branch, never forced, its commits scanned for secrets once: by the `pre-push` hook when git runs it as it was written, else here (the one forced push of the component is the deletion of a work branch under a lease on a known sha, in `life.py`) |
| `./workbranch/run.py` | A command run in a work branch path through an execution record; a `git merge` there kept under the index's protection, one that stops completed by the caller's resolution when it was given a message; a line of docker run with what it makes kept and the `.git` put back if a container changed it |
| `./workbranch/link.py` | The request a work folder records |
| `./workbranch/inbranch.py` | A move of the index of a data root kept in the work repository, made as a commit of a work branch path: checked by the index program's `shape` before `HEAD` moves, committed by path; and the end of a merge stopped only on the files of indexed items, decided by the index paths, with the lines that say each item kept |
| `./workbranch/transition.py` | The transition commit: its contract (the docstring) and every name its callers use, from the six modules below ("Libraries"). The commit of a move of an index of requests, and its push; the copies of a data root its checks read (one that keeps the tracking refs, for the in-progress view); the commit of the steps of a request made from what HEAD holds, with the request's file when its list of steps is set, and so the commit of a release, its moves alone, another session's change to another entry left on disk; the push first of one a stopped run left unpushed; the two commits of a request written by hand and moved, one push; the commits a person made in a data root of its own, which a transition sits on; there, the commit that stays local when its push fails, and what `open --request` sends of those; made in a temporary clone, a push that fails undone and refused |
| `./workbranch/data_root.py` | Where a data root is in its repository, the paths under it, the index program run on it, and the copies of it a check reads (`remote_copy`; `view_copy`, which keeps the tracking refs, for the in-progress view) |
| `./workbranch/work_tree.py` | The working tree around an operation: what git status shows, the state right before it, the paths it wrote, the checks of the repository before a commit, and the rollback of those paths alone, never with `git reset --hard` |
| `./workbranch/one_commit.py` | One transition commit made on a base and not pushed: the `Move` an operation fills, the commit of the paths it wrote alone, checked by the index program's `shape`, the secret scans of what it carries, its undo, the test seam |
| `./workbranch/upstream.py` | The remote branch of a transition: the fetch, the push of a commit by its sha, never forced; the commits ahead of it, pushed first or sat on; where a transition of a data root of its own is made; what a push that fails leaves |
| `./workbranch/commit_move.py` | `commit`: a transition commit made on the remote branch as a fetch read it and pushed, or on the tip of a branch and left to the caller (`on='head'`), in named steps |
| `./workbranch/from_head.py` | `commit_from_head`: a transition commit built from what `HEAD` holds, of the steps of a request or of the moves of a release, and the working tree that follows the new `HEAD`, another session's change kept on top |
| `./workbranch/requests.py` | The moves of the requests: the index program's contract for them (the docstring) and every name of the five modules below ("Libraries"). The checks and moves of the requests of a data root (a start, the birth of a request in progress, a put back, a drop, a repair), the README of the archive, the archive of the requests and plans in a final status, the moves of the requests a publication reached (a release), and the record of a merge, with the line naming its work and whether this work delivered a request |
| `./workbranch/request_forms.py` | The statuses of the requests, the name and the file of an item, the paths of its file and collection from the index's paths, the title of a draft, the line a start over writes in a request's file |
| `./workbranch/request_checks.py` | The checks of each move of a request, read on a copy of the remote's data root (a start, with the in-progress view, a put back, a drop, a repair, the birth of a request in progress), and the index program's answers they read |
| `./workbranch/request_moves.py` | The operations of the transition commits of a request and their shapes, the README of the archive, the titles that name a transition and the shape of a commit left unpushed |
| `./workbranch/request_merge.py` | The record of a merge, as a transition or as a commit of the work branch itself, the line naming its work, and whether this work delivered a request |
| `./workbranch/request_batch.py` | The archive of the requests and plans in a final status, and the release: the moves of the requests a publication reached, committed, or staged in a release path |
| `./workbranch/steps.py` | The steps of a request with several steps: the checks of a step start, the merge of the base, the record of a step, the index commands that change the steps (their commit), the range of its review |
| `./workbranch/settings.py` | A `language` setting carried from a settings file into a work branch path |
| `./workbranch/points.py` | The programs a profile names at fixed points of a command (`after_open`, `before_close`, `status`): their argv and their run; the shell command lines of the test points of a transition commit (`test_points`) |
| `./workbranch/driver.py` | The merge driver of the index when the index program is given as an argv: its configuration in a path, the check of the indexes a merge changed |
| `./workbranch/tests/` | Its tests ([./workbranch/tests/README.md](tests/README.md)) |

## Libraries

The transition commit and the moves of the requests are each a set of small modules behind one module that keeps every
name its callers use: `transition` and `requests`, whose docstrings are the contracts. Each module takes what it works
on as parameters, imports only the modules below it, never the entry, and its docstring says what it does and how to use
it alone, with an example.

| Module | What it does | Main functions |
| --- | --- | --- |
| `data_root` | Where a data root is in its repository, the paths under it, the index program run on it, the copies of it a check reads | `locate`, `prefix_of`, `under`, `index_files`, `has_index`, `index_run`, `item_in`, `remote_copy`, `view_copy` |
| `work_tree` | The working tree around an operation: its status, the state before it, the paths it wrote, the checks of the repository, the rollback | `status_map`, `Before`, `written`, `own_paths`, `repo_problems`, `head_moved`, `rollback`, `restore`, `left_lines` |
| `one_commit` | One transition commit on a base, not pushed: the move an operation fills, the commit checked by `shape`, its secret scans, its undo, the test seam | `Move`, `Written`, `refusal`, `shape_problems`, `edited_shape`, `push_scan_problems`, `MARKER`, `MOMENTS` |
| `upstream` | The remote branch: the fetch and the push by sha, the commits ahead of it, where a transition is made, what a push that fails leaves | `fetch`, `unreachable`, `ahead_commits`, `pending_problems`, `publish_pending`, `Held`, `stand`, `Stand`, `failed_push`, `kept_line`, `refused_push` |
| `commit_move` | A transition commit made on the remote branch and pushed, or on the tip of a branch (`on='head'`) | `commit` |
| `from_head` | A transition commit built from what `HEAD` holds, and the working tree that follows it | `commit_from_head`, `moved_files`, `advance`, `follow` |
| `transition` | The contract of a transition commit, and the names of the six modules above | all of the above |
| `request_forms` | The statuses of the requests, the names, files and paths of an item, the title of a draft, the line of a start over | `Statuses`, `item_form`, `is_path`, `file_templates`, `request_at`, `in_repo`, `collection_of`, `draft_title`, `awaits_discarded_line`, `add_discarded_line` |
| `request_checks` | The checks of each move of a request on a copy of the remote's data root, and the index program's answers they read | `show`, `steps_left`, `start_problems`, `in_progress_refusal`, `put_back_problems`, `drop_problems`, `repair_problems`, `birth_problems` |
| `request_moves` | The operations of the transition commits of a request and their shapes; the titles and the shape of a commit left unpushed | `move_operation`, `repair_operation`, `birth_operation`, `drop_operation`, `drop_dry_run`, `write_readmes`, `pending_shape`, `TITLES` |
| `request_merge` | The record of a merge, as a transition or as a commit of the work branch | `merged_operation`, `merged_in_branch`, `merged_by_work`, `work_line` |
| `request_batch` | The archive, and the moves of the requests a publication reached, committed or staged | `archive_operation`, `reached`, `release_operation`, `stage_release` |
| `requests` | The index program's contract for the requests, and the names of the five modules above | all of the above |

To use one alone, put the folder above `./workbranch/` on `sys.path` and import the module: only the modules it needs
load, and nothing runs on import. A function calls git and the programs it is given as it does under the entry:

```python
import shutil
import sys

sys.path.insert(0, '/opt/scripts')  # the folder that holds ./workbranch/
from workbranch.data_root import locate, remote_copy
from workbranch.request_checks import start_problems
from workbranch.request_forms import Statuses

statuses = Statuses.of({'requests': 'requests', 'to_do': 'to-do', 'doing': 'doing', 'delivered': 'dev'})
top, rel = locate('/srv/acme', 'data')
where = 'origin/developer'
options = {'repo': top, 'data_rel': rel, 'where': where, 'run_command': 'workbranch.py open', 'statuses': statuses}
tmp, copy = remote_copy(top, where, rel, 'data')
try:
    if copy is None:
        print(f'{where} has no data root')
    else:
        for line in start_problems('/opt/index.py', copy, 'billing-api', **options):
            print('refused:', line)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
```

A module raises `common.Refused` and `common.Usage` where the entry exits `1` and `2`.

### The libraries of the entry

The commands of the entry are the methods of `entry.Entry`, built from a `profile.Profile`, the session (`None`: a
terminal) and `--dry-run`. Its methods share the state of one run (the lines it says, the last line `open` holds back,
the temporary clone of a data root of its own while one stands for it), so each responsibility is a mixin class in a
module of its own, its methods moved there as they were, and `Entry` composes them; `usage`, `profile` and
`entry_shared` stand alone. A mixin imports only `entry_shared` and the modules of the tables above, never `entry` or
another mixin: it calls the methods of the others through `self`.

| Module | What it does | Main names |
| --- | --- | --- |
| `usage` | The usage `--help` prints, byte for byte | `HELP` |
| `profile` | The profile file read and checked, every path resolved | `Profile` (`program`, `requests_layout`, `readme_text`, `locked`), `PROFILE_KEYS`, `PROGRAMS` |
| `entry_shared` | The names the parts of the entry share: the entry script, the pattern of a work name, the work types `merged` refuses, the text of a refusal | `ENTRY`, `NAME`, `MERGE_REFUSED`, `RELEASE_HEAD`, `shown` |
| `entry` | One run of the command line, composed of the mixins below | `Entry` (`say`, `warn`, `say_lines`, `saying`) |
| `entry_works` | The works, their paths and names, the request a work records, the name of a request a command is given | `Works`: `work_folder`, `work_paths`, `work_path`, `works`, `path_in`, `path_name`, `request_of`, `request_name`, `given_request` |
| `entry_data` | The data root and the transition commits made on it | `DataRoot`: `data_top`, `branch_copy`, `data_branch`, `data_remote`, `transition`, `transition_from_head`, `committed`, `show` |
| `entry_own_clone` | The temporary clone of the remote of a data root of its own, and a request written by hand carried into it | `OwnClone`: `own_clone`, `by_hand`, `carry`, `follow_checkout`, `next_open` |
| `entry_open` | `open` (one repository, or `--repos` in named steps), the points, and what an open checks, installs and records | `Open`: `open`, `open_several`, `check_repo`, `check_branch`, `reopen`, `point`, `hook_command`, `send` |
| `entry_start` | `start`, and the start or the birth of the request of `open --request` | `Start`: `start`, `start_request`, `own_open_move`, `start_checked`, `start_first`, `start_own`, `born_own` |
| `entry_moves` | `repair`, `drop`, `archive`, and the work branch path a move is committed in | `Moves`: `repair`, `drop`, `archive`, `operation_path`, `move_in_path`, `branch_move`; `item_slug` |
| `entry_flow_paths` | The path of a way down and a release path | `FlowPaths`: `open_way_down`, `open_release`, `way_down`, `carry_merge` |
| `entry_status` | `status` and `stop-check` | `Status`: `status`, `survey`, `path_states`, `release_line`, `stop_check` |
| `entry_paths` | `run`, `push`, `leave`, `record`, `language` and `hook` | `PathCommands`: `run`, `push`, `push_path`, `leave`, `record`, `language`, `hook` |
| `entry_close` | `close`, `held`, `discard` and `start-over` | `Close`: `close`, `held`, `discard`, `put_back`, `start_over` |
| `entry_merged` | `merged`, and the checks of a request before its merge is recorded | `Merged`: `merged`, `judged_sha`, `steps_refused`, `delivered_status`, `path_index` |
| `entry_index` | `index`, the index program run on the data root | `Index`: `index`, `fetch_view`, `index_steps`, `index_works`, `session_names`; `index_command_at` |
| `entry_release` | `release`: the moves of the requests a publication reached | `Release`: `release`, `release_commit`, `release_stage`, `release_check` |
| `entry_steps` | `step start`, `step done` and `step range` | `Steps`: `step`, `step_start`, `step_done`, `step_range`, `reset_steps` |

To use them alone, build the profile and the entry, then call a method; a command takes the fields `workbranch.py`
gives it, as an `argparse.Namespace`, and returns the exit code. `repair`, `merged`, `drop`, `archive`, and `release`
with no `--stage` or `--check`, run inside `entry.own_clone()`, as the entry runs them:

```python
import argparse
import sys

sys.path.insert(0, '/opt/scripts')  # the folder that holds ./workbranch/
from workbranch import common
from workbranch.entry import Entry
from workbranch.profile import Profile

entry = Entry(Profile('/srv/acme/flow.json'), session=None, dry_run=True)
try:
    for work, path in entry.works():
        print(work, entry.relative(path))
    code = entry.close(argparse.Namespace(work='invoice-total'))
    with entry.own_clone():
        code = entry.drop(argparse.Namespace(name='invoice-total', reason='superseded', substitute=None, work=None))
except common.Refused as error:
    print(error)
    code = common.EXIT_REFUSED
```

## The moves of the index

A move of the index of requests and plans (a start, the birth of a request in progress, a put back, a drop, an
archive, a repair, a merge recorded, a step record, the steps set, a start over, the moves of a release) is never a
commit on the base branch of a checkout a person or another session works in:

- a data root kept in the work repository (`in: work`): the move is a commit of a work branch, checked by the index
  program's `shape` before `HEAD` moves and pushed after its secret scan. The start and the birth (`open --request`,
  `open --request --new`) are the first commit of the new branch, their checks made on the remote's base before
  anything is created, on a copy that keeps the root's tracking refs, so the index program's in-progress view
  refuses a request another work branch holds in progress (the refusal of the move there, which names the branch); the
  put back (`discard`) is committed in the work's branch before the folder goes, with an attention line when the base
  holds the request in progress; drop, archive and repair go in the work given (`--work`) or in one opened for them;
  `merged` in the work's branch, its body naming the work, nothing committed when the base holds the request delivered
  by another work. The root and its base branch never move. A file of the move with changes not committed in that path
  refuses, naming it as `the clone <path>` and the command to run again. A merge of the base that stops only on the
  files of indexed items (`step start`, or a `git merge -m <message>` given to `run`) is completed by the index paths,
  each item kept where the merged index names it, one `resolved:` line each.
- a data root in a repository of its own (`in: own`) with a remote: the move is made in a temporary clone of that
  remote, on its branch as the remote holds it, scanned for secrets and pushed from there. Nothing of the checkout
  goes with it: neither a commit its remote lacks, never pushed by a move, nor a change not committed (another
  session's, an `index.json` included), which never stops a move. The one exception is a request a person wrote by
  hand: its file and its entry alone go first, in a commit of their own, `chore(requests): add <name>`. Then the
  checkout is fast-forwarded when nothing in it is uncommitted; otherwise it stays as it was, `HEAD` and files, with
  one attention line (`holds commits its remote lacks`, or `could not fast-forward to the pushed commit (changes not
  committed in <files>)`). A remote that cannot be fetched, a secret, or a push it refuses refuses the command and
  changes nothing. A request the checkout holds only in a commit its remote lacks is refused, naming the push.
  `open --request` checks the start, with the in-progress view, and scans a `--new` draft for secrets before any path
  opens; `merged` says when another work delivered the request, and commits a file edited by hand in to do alone
  first; a `release` takes the checkout's commits on the files of the requests it moves; `index next`, `eligible` and
  `status` fetch the remote first, an attention line when they cannot. With no remote, the move is a commit of the
  checkout's branch made from what `HEAD` holds; another session's change not
  committed never stops it and stays on top of it (an `index.json` merged and named, the file of a moved item moved
  with its edit). `open --request` on a data root that is no git repository refuses before any path opens.
- the draft of `open --request <name> --new <draft>`, whatever the data root: a file under the `requests/` folder
  beside the works folder; any other path is refused before anything is created.

The detail: [./docs/guide/workbranch.md](../docs/guide/workbranch.md), "The moves of the index".

## Not met yet

What the rules of [./docs/architecture.md](../docs/architecture.md) and
[./docs/components.md](../docs/components.md) ask and this component does not do yet: nothing.
