# workbranch

A work branch: a branch of a git repository checked out at a path given as input, and everything that may happen to
it. What may happen to a branch (its type, its base, its start, whether a commit or a push of it is allowed) is the
answer of a git flow program given as input, never a rule of this package.

How to use it: [./docs/guide/workbranch.md](../docs/guide/workbranch.md).

## What it holds

A Python package, `workbranch`, one module per responsibility, each taking what it works on as parameters.

| File | Responsibility |
| --- | --- |
| `./workbranch/__init__.py` | The package, its modules and the programs a caller gives |
| `./workbranch/common.py` | Git calls, the errors and their exit codes, the call of the git flow program |
| `./workbranch/record.py` | The record of a work branch, in its path's own git configuration (`branch.<name>.*`) |
| `./workbranch/place.py` | The judge of place: which work branch a folder belongs to, and whether a command line stays in it |
| `./workbranch/life.py` | Open, resume, status, close, discard and start over |
| `./workbranch/hooks.py` | The git hooks of a work branch path and what each one does |
| `./workbranch/leave.py` | What may not leave the machine in a push |
| `./workbranch/push.py` | The push of a work branch, never forced |
| `./workbranch/run.py` | A command run in a work branch path through an execution record |
| `./workbranch/link.py` | The request a work folder records |
| `./workbranch/transition.py` | The commit of a move of an index of requests, and its push |
| `./workbranch/requests.py` | The checks and moves of the requests of a data root, and the record of a merge |
| `./workbranch/settings.py` | A `language` setting carried from a settings file into a work branch path |
| `./workbranch/tests/` | Its tests ([./workbranch/tests/README.md](tests/README.md)) |

## Not met yet

What the rules of [./docs/architecture.md](../docs/architecture.md) and
[./docs/components.md](../docs/components.md) ask and this component does not do yet:

- No command-line entry: no script runs it by its path with arguments, so a caller can only import it, which the
  product does not allow. With no entry there is no `--help`, no `--dry-run` and no exit code a caller reads.
- The deletion of a work branch on the remote (`life.start_over`, and `life.delete_remote_branch` with a sha) is a
  push with `--force-with-lease`: a forced push run by the package, where the rule is to stop, explain and give the
  command for the person to run.
- The judge of place (`place.py`) resolves `~` from the environment's `HOME`, and `run.py` and `place.py` run the
  programs they are given with the `python3` of the `PATH`, while `common.py` uses the running interpreter: a place
  and a program taken from the environment, not from the input.
- `life.open` takes `origin` as the remote's name when none is given: a default, not an input.
- `requests.py` holds the statuses of a request (`to-do`, `doing`, `dev`, `qa`, `main`) and the layout
  `<data root>/requests/<status>/<name>.md`: rules of what may happen to a request that do not come from a program
  given as input.
- `transition.py` extracts the remote's data root into a temporary folder of the system's temporary folder.
- Its tests copy the package and build their repositories in `${TMPDIR:-/tmp}`: they stay inside `./tmp/` only when
  the caller sets `TMPDIR` to a folder there. The runner leaves its copy of the package behind: it ends with `exec`,
  so its `EXIT` trap that removes the copy never runs.
- The tests live in `./workbranch/tests/` with their own runner; `./change-control/` names
  `python3 -m pytest ./workbranch/tests/test_<module>.py` for a changed module, a command that needs pytest and skips
  the runner (listed in [./change-control/README.md](../change-control/README.md)).
