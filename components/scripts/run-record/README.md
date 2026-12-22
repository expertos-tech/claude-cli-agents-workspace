# run-record

The execution record of a path: it runs each command given in the path, its output and exit code passed through,
records the command with its result under a root, and marks the path as recorded. Whoever needs to know what was run
in a path, and how it ended, reads its record instead of trusting what was said.

- `init` marks the path as recorded: the marker `<path>/.work-branch-hash`, kept out of git, and the start of its
  record with the path's base.
- `run` runs one command in the path and appends one step to its record: the command, its exit code, its level, class
  and script, and the commit and dirty state of the path before it ran.
- It answers the contract of the `run_record` program `./workbranch/` is given
  ([./docs/guide/workbranch.md](../docs/guide/workbranch.md) "External programs"), so `./workbranch/` can be given it
  in place of its stand-in, `./workbranch/tests/standins/run_record.py`.

How to run it: [./docs/guide/run-record.md](../docs/guide/run-record.md).

## What it holds

| File | What it is |
| --- | --- |
| `./run-record/run-record.py` | The entry: one file, standard library only |
| `./run-record/test-run-record.sh` | Its tests: scenarios on throwaway repositories (`billing-api`), and the same calls on the stand-in of `./workbranch/`, answered alike |

## Not met yet

What the rules of [./docs/architecture.md](../docs/architecture.md) and
[./docs/components.md](../docs/components.md) ask and this component does not do yet:

- `run` exits with the command's own exit code, as its contract asks: a `1` or a `2` there is the command's, not a
  refusal or a usage error of the script. Only a usage error found before the command runs is surely its own `2`.
- Its lock (`fcntl`) exists on Linux and macOS only.
- Its tests create their throwaway repositories with `mktemp -d`, in the system's temporary folder: they stay inside
  `./tmp/` only when the caller sets `TMPDIR` to a folder there. Their last scenario reads the stand-in of
  `./workbranch/` by its path; copied without it, that scenario is skipped.
