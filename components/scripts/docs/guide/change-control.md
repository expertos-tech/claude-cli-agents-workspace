# change-control.py

What it is and why: [./change-control/README.md](../../change-control/README.md). Its full usage is its `--help`.

## Run it

```sh
python3 -I ./change-control/change-control.py <repo> [--base <ref> | --commit <rev>] [--config <file>] \
  [--exclude <glob>]... [--wide] [--json]
```

| Input | What it compares |
| --- | --- |
| `<repo>` alone | The working tree (staged, unstaged and untracked files git does not ignore) against `HEAD` |
| `--base <ref>` | The working tree against the merge base of `HEAD` and `<ref>`: all the work of a branch |
| `--commit <rev>` | One commit against its first parent, read from git objects |

| Option | What it does |
| --- | --- |
| `--config <file>` | A JSON file: `checks` (a command per kind, with `{files}`), `tests` (path globs and the command they run), `exclude`, `history` and `instructions` (path globs) |
| `--exclude <glob>` | A path never listed as a dependent; repeatable |
| `--wide` | Lists every other mention of a changed file, not only their count |
| `--json` | The same report as JSON, keys sorted |

## What it prints

The sections `CHANGES`, `CHECKS`, `TESTS`, `DEPENDENTS`, `BROKEN` and `NOTHING ELSE`, always in that order, sorted,
with no clock and no environment in them. What to do with them: [./docs/testing.md](../testing.md).

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Nothing blocks |
| `1` | A check it ran failed, or a reference is `BROKEN` |
| `2` | A usage or git error |

## Examples

```sh
python3 -I ./change-control/change-control.py .                      # before testing or committing
python3 -I ./change-control/change-control.py . --base developer      # before merging a branch
python3 -I ./change-control/change-control.py . --commit 7e61f0e --json  # what one commit needed
```

## External programs

| Program | Contract |
| --- | --- |
| `python3` | 3.8 or later; 3.11 or later to check TOML (`tomllib`), otherwise TOML is not parsed |
| `git` | On the `PATH`; read only on `<repo>`: `rev-parse`, `rev-list`, `merge-base`, `ls-files`, `ls-tree`, `cat-file`, `grep`, `diff`; a temporary index, in a temporary folder of its own, reads the working tree with `read-tree` and `add -A` |
| `bash` | On the `PATH`; `bash -n` checks the syntax of a changed shell script |

The lint and format commands it prints (`ruff`, `shellcheck`, `markdownlint`...) are never run by it.

## Its tests

```sh
TMPDIR="$PWD/tmp" bash ./change-control/test-change-control.sh  # from the root of the folder or of a worktree
```
