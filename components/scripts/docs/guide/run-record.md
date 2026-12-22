# run-record.py

What it is and why: [./run-record/README.md](../../run-record/README.md). Its full usage is its `--help`.

## Run it

```sh
python3 -I ./run-record/run-record.py init --root <root> --clone <path> [--base <base>] [--dry-run]
python3 -I ./run-record/run-record.py run --root <root> --clone <path> [--script <s>] [--level <n>] [--class <k>] \
  [--dry-run] -- <command...>
```

| Command | What it does |
| --- | --- |
| `init` | Marks the path as recorded: writes `<path>/.work-branch-hash` (`base: <base>` and `record: <file name>`), keeps it out of git (the `info/exclude` of the repository the path is in, anchored to the path, when nothing ignores it yet), and starts its record with the base. Run again, it writes the marker and the base again and keeps the steps |
| `run` | Runs the command in the path, its output and input passed through, then appends one step to the record of the path. The path needs no `init` first |

| Option | What it is |
| --- | --- |
| `--root <root>` | The folder that holds the records: an existing folder |
| `--clone <path>` | The path the command runs in and that is recorded: an existing folder |
| `--base <base>` | `init`: the base of the path, kept in the marker and the record; empty when not given |
| `--script <s>`, `--level <n>`, `--class <k>` | `run`: the script, the level (an integer) and the class of the step, as the caller names them |
| `--dry-run` | Writes nothing and runs nothing: prints what it would do |

## What it writes

The record of a path is `<root>/run-record/<the path's folder name>-<12 hex of the sha256 of its real path>.json`:
two paths with the same folder name keep two records. It is one JSON object, keys sorted, with no clock and no
environment in it:

```json
{
  "base": "developer",
  "clone": "/abs/acme/.work/clones/billing-api",
  "steps": [
    {
      "class": "unit",
      "command": ["bash", "tests/test-api.sh"],
      "commit": "<the sha of HEAD before the command ran>",
      "dirty": false,
      "exit_code": 0,
      "level": 1,
      "script": "tests/test-api.sh"
    }
  ]
}
```

- `base`: the base `init` was given; `null` when only `run` was used.
- `steps`: in the order the commands ran; runs at the same time all land, appended under a lock.
- `commit` and `dirty`: the path's state before the command ran, read with git; `null` outside a git repository
  (`commit` `null` too in a repository with no commit).
- `level`, `class`, `script`: `null` when not given.

## Exit codes

| Command | Code | Meaning |
| --- | --- | --- |
| `init` | `0` | Done |
| `init` | `2` | A usage error, or a file that cannot be written |
| `run` | the command's | Its exit code, passed through: `126` it cannot be executed, `127` not found, `128+N` killed by signal `N` |
| `run` | `2` | A usage error, nothing run; or the command passed and its step could not be recorded (a failed command keeps its own code) |

## Examples

```sh
python3 -I ./run-record/run-record.py init --root ~/acme --clone ~/acme/.work/clones/billing-api --base developer
python3 -I ./run-record/run-record.py run --root ~/acme --clone ~/acme/.work/clones/billing-api --level 1 \
  -- bash tests/test-api.sh
python3 -I ./run-record/run-record.py run --root ~/acme --clone ~/acme/.work/clones/billing-api --dry-run -- make test
```

## External programs

| Program | Contract |
| --- | --- |
| `python3` | 3.8 or later, on Linux or macOS (`fcntl`) |
| `git` | On the `PATH`; on the path only: `rev-parse`, `status --porcelain`, `check-ignore`; it writes only one line to the repository's `info/exclude`. Missing, the steps record `null` for `commit` and `dirty` |
| The command | Run by its argv in the path, with no shell |

## Its tests

```sh
TMPDIR="$PWD/tmp" bash ./run-record/test-run-record.sh  # from the root of the folder or of a worktree
```
