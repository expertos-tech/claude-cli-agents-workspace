# change-control.py

What it is and why: [./change-control/README.md](../../change-control/README.md). Its full usage is its `--help`.

## When to run it

- Before any test of a change: it says which tests that change needs.
- Before the commit, when something changed since the last test: a change that no test ran on.
- Once the tests it named and the build pass, commit that change at once: the next work starts from a committed green
  state.
- With `--base <ref>`, once before a merge, for all the work of the branch; again after a merge conflict is resolved.

Each test it names runs on its own, in any order, as a partial run of the files it returns; nothing it says makes a
whole suite the only valid proof.

## Run it

```sh
python3 -I ./change-control/change-control.py <repo> [--base <ref> | --commit <rev>] [--config <file>] \
  [--exclude <glob>]... [--wide] [--json] [--dry-run]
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
| `--dry-run` | Accepted, and the same report: it changes nothing anyway |

## What it prints

The sections `CHANGES`, `CHECKS`, `TESTS`, `DEPENDENTS`, `BROKEN` and `NOTHING ELSE`, always in that order, sorted,
with no clock and no environment in them; `NOTHING ELSE` ends with when to run it again ("When to run it").

- `TESTS`: a Python test with no `__main__` runs through its package's own runner, the shell test script in its folder
  or the nearest folder above that runs Python tests (`bash ./workbranch/tests/test-workbranch.sh`); when that runner
  runs `unittest` and takes `--only`, only the test's own module (`--only test_life.`). With no runner, it runs with
  `python3 -m unittest`, or `python3 -m pytest` when the test imports pytest or holds no unittest test case.
- `DEPENDENTS`, at its end, the conflicts to read. A new or changed rule (an instructions file: `AGENTS.md`,
  `CLAUDE.md`, `SKILL.md`, `.claude/`, the `instructions` globs of `--config`): the lines of the other rules on the
  same subject as its changed lines (a code span, an option or a file name), marked when one of the two lines negates
  and the other does not. A new or changed script: the other scripts of the same file name (new or renamed) and those
  that define a top-level function it adds. It finds the candidates; whether two of them conflict is for the reader.
  In `--json`, the key `conflicts`.

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Nothing blocks |
| `1` | A check it ran failed, or a reference is `BROKEN` |
| `2` | A usage or git error |

## Examples

```sh
python3 -I ./change-control/change-control.py .                      # before any test; before a commit no test ran on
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

## Its libraries

`change-control.py` is a thin entry: its usage, the reading of its arguments, the report printed as text or JSON and
the exit codes, with the same command line, help, output and exit codes as when it was one file. What the report holds
is decided in the package beside it, `./change-control/change_control/`, one module per responsibility (the trees and
the diff, the kinds, the checks, the tests to run, the dependents of each kind of file, the conflicts, the report as
text); the folder name `change-control` holds a hyphen, which no package name takes, so the package has a folder of its
own and the entry puts its own folder on `sys.path`. A caller runs the entry by its path, as above; one that builds a
flow of its own may import a module alone, with `./change-control/` on `sys.path`: its functions take the same inputs
as the command line, read git the same way, write nothing, and stop with exit `2` on a git failure
([./change-control/README.md](../../change-control/README.md) "Libraries"). Copied elsewhere, the component is its
folder: the entry and the package together.

## Its tests

```sh
bash ./change-control/test-change-control.sh --tmp <folder>  # <folder>: an existing folder outside this one
```

Everything they write stays in a folder of their own made in the folder given by `--tmp`, required, outside this one:
the repository, the store of its mark, the temporary folder (`TMPDIR`) of git and of the script, removed when they end.
