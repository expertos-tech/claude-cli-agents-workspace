# workbranch

A work branch: a branch of a git repository checked out at a path given as input, and everything that may happen to
it. What may happen to a branch (its type, its base, its start, whether a commit or a push of it is allowed) is the
answer of a git flow program given as input, never a rule of this package.

How to use it: [./docs/guide/workbranch.md](../docs/guide/workbranch.md).

## What it holds

Its entry, `./workbranch/workbranch.py`, the command line a caller runs by its path with a profile, and behind it a
Python package, `workbranch`, one module per responsibility, each taking what it works on as parameters.

| File | Responsibility |
| --- | --- |
| `./workbranch/workbranch.py` | The entry: the commands, the profile (the layout and the programs), `--help`, `--dry-run`, the exit codes, and the git hooks' handler; where each move of the index is committed ("The moves of the index"), with the temporary clone of a data root of its own |
| `./workbranch/__init__.py` | The package, its modules and the programs a caller gives |
| `./workbranch/common.py` | Git calls, the errors and their exit codes, the argv of a program given as a path or a list, the call of the git flow program |
| `./workbranch/record.py` | The record of a work branch, in its path's own git configuration (`branch.<name>.*`; `release.*` for a release path, which has no branch), with the caller's own keys, the adoption of a record kept under other keys, and a record that lost its base |
| `./workbranch/place.py` | The judge of place: which work branch a folder belongs to, and whether a command line stays in it and leaves its `.git` alone |
| `./workbranch/life.py` | The local clone of a path with the refs of its remote alone; open, resume, status, close (with the tracking ref of a deleted branch in the source repository), discard and start over; the open, status and close of a release path |
| `./workbranch/hooks.py` | The git hooks of a work branch path and what each one does |
| `./workbranch/hook_files.py` | The text of each hook of a path, and whether git runs it there unchanged |
| `./workbranch/leave.py` | What may not leave the machine in a push, or in a range a caller gives |
| `./workbranch/push.py` | The push of a work branch, never forced, its commits scanned for secrets once: by the `pre-push` hook when git runs it as it was written, else here (the one forced push of the component is the deletion of a work branch under a lease on a known sha, in `life.py`) |
| `./workbranch/run.py` | A command run in a work branch path through an execution record; a `git merge` there kept under the index's protection, one that stops completed by the caller's resolution when it was given a message |
| `./workbranch/link.py` | The request a work folder records |
| `./workbranch/inbranch.py` | A move of the index of a data root kept in the work repository, made as a commit of a work branch path: checked by the index program's `shape` before `HEAD` moves, committed by path; and the end of a merge stopped only on the files of indexed items, decided by the index paths, with the lines that say each item kept |
| `./workbranch/transition.py` | The commit of a move of an index of requests, and its push; the copies of a data root its checks read (one that keeps the tracking refs, for the in-progress view); the commit of the steps of a request made from what HEAD holds, with the request's file when its list of steps is set, and so the commit of a release, its moves alone, another session's change to another entry left on disk; the push first of one a stopped run left unpushed; the two commits of a request written by hand and moved, one push; the commits a person made in a data root of its own, which a transition sits on; there, the commit that stays local when its push fails, and what `open --request` sends of those; made in a temporary clone, a push that fails undone and refused |
| `./workbranch/requests.py` | The checks and moves of the requests of a data root (a start, the birth of a request in progress, a put back, a drop, a repair), the README of the archive, the archive of the requests and plans in a final status, the moves of the requests a publication reached (a release), and the record of a merge, with the line naming its work and whether this work delivered a request |
| `./workbranch/steps.py` | The steps of a request with several steps: the checks of a step start, the merge of the base, the record of a step, the index commands that change the steps (their commit), the range of its review |
| `./workbranch/settings.py` | A `language` setting carried from a settings file into a work branch path |
| `./workbranch/points.py` | The programs a profile names at fixed points of a command (`after_open`, `before_close`, `status`): their argv and their run; the shell command lines of the test points of a transition commit (`test_points`) |
| `./workbranch/driver.py` | The merge driver of the index when the index program is given as an argv: its configuration in a path, the check of the indexes a merge changed |
| `./workbranch/tests/` | Its tests ([./workbranch/tests/README.md](tests/README.md)) |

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
