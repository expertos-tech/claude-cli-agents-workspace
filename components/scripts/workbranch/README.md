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
| `./workbranch/workbranch.py` | The entry: the commands, the profile (the layout and the programs), `--help`, `--dry-run`, the exit codes, and the git hooks' handler |
| `./workbranch/__init__.py` | The package, its modules and the programs a caller gives |
| `./workbranch/common.py` | Git calls, the errors and their exit codes, the call of the git flow program |
| `./workbranch/record.py` | The record of a work branch, in its path's own git configuration (`branch.<name>.*`; `release.*` for a release path, which has no branch), with the caller's own keys and the adoption of a record kept under other keys |
| `./workbranch/place.py` | The judge of place: which work branch a folder belongs to, and whether a command line stays in it |
| `./workbranch/life.py` | Open, resume, status, close, discard and start over; the open, status and close of a release path |
| `./workbranch/hooks.py` | The git hooks of a work branch path and what each one does |
| `./workbranch/leave.py` | What may not leave the machine in a push, or in a range a caller gives |
| `./workbranch/push.py` | The push of a work branch, never forced (the one forced push of the component is the deletion of a work branch under a lease on a known sha, in `life.py`) |
| `./workbranch/run.py` | A command run in a work branch path through an execution record |
| `./workbranch/link.py` | The request a work folder records |
| `./workbranch/transition.py` | The commit of a move of an index of requests, and its push; the push first of one a stopped run left unpushed |
| `./workbranch/requests.py` | The checks and moves of the requests of a data root (a start, a put back, a drop, a repair), the archive of the requests and plans in a final status, the moves of the requests a publication reached (a release), and the record of a merge |
| `./workbranch/steps.py` | The steps of a request with several steps: the checks of a step start, the merge of the base, the record of a step, the range of its review |
| `./workbranch/settings.py` | A `language` setting carried from a settings file into a work branch path |
| `./workbranch/points.py` | The programs a profile names at fixed points of a command (`after_open`, `before_close`, `status`): their argv and their run; the shell command lines of the test points of a transition commit (`test_points`) |
| `./workbranch/tests/` | Its tests ([./workbranch/tests/README.md](tests/README.md)) |

## Not met yet

What the rules of [./docs/architecture.md](../docs/architecture.md) and
[./docs/components.md](../docs/components.md) ask and this component does not do yet: nothing.
