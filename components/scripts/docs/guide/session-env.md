# session-env.py

What it is and why: [./session-env/README.md](../../session-env/README.md). Its full usage is its `--help`.

## Run it

```sh
python3 -I ./session-env/session-env.py --facade <folder> --env-file <file> [--dry-run]
```

| Option | What it is |
| --- | --- |
| `--facade <folder>` | The git facade: a folder holding an executable named `git`; an absolute path |
| `--env-file <file>` | The session's environment file, sourced before each command; an absolute path, created when missing, its folder must exist |
| `--dry-run` | Says what it would write, writes nothing |

It appends `export PATH=<facade>:"$PATH"` to the environment file, the facade quoted for the shell, once per file. It
never writes anything else: a file named as a shell profile (`.bashrc`, `.bash_profile`, `.profile`, `.zshrc`,
`.zshenv`, `.zprofile`, the full list in its `--help`), after links are followed, is refused.

## What it prints

One line on stdout:

| Line | Meaning |
| --- | --- |
| `written: <file>: <line>` | The line was appended |
| `already: <file>: <line>` | The file already held the line: nothing written |
| `would write: <file>: <line>` | `--dry-run`: the line is not in the file yet |

A refusal goes to stderr as `refused: <reason>`, an error as `session-env: <reason>` followed by the usage.

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | The line is in the file: written or already there; with `--dry-run`, it would be |
| `1` | Refused, nothing written: the facade missing (no folder, or no executable `git` in it), or a shell profile as the file |
| `2` | A usage or environment error: a missing, empty or relative path, a line break in a path, a folder that does not exist, a file that cannot be read or written |

## Examples

```sh
python3 -I ./session-env/session-env.py --facade /opt/acme/facade --env-file "$CLAUDE_ENV_FILE"     # a session start
python3 -I ./session-env/session-env.py --facade /opt/acme/facade --env-file /tmp/s/env --dry-run  # what it would write
```

## External programs

| Program | Contract |
| --- | --- |
| `python3` | 3.8 or later |
| The session | Sources the environment file before each command it runs, so the line puts the facade first on its `PATH` |
| The facade's `git` | Never run by it: it only checks that the file exists and is executable |

## Its tests

```sh
TMPDIR="$PWD/tmp" bash ./session-env/test-session-env.sh  # from the root of the folder or of a worktree
```
