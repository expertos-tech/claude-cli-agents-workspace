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

## The query

```sh
python3 -I ./session-env/session-env.py query [--env <VAR>] [--program <argv>...]  # does a session run?
python3 -I ./session-env/session-env.py query --id-env <VAR>                       # the session id
```

It writes nothing and reads no variable but the ones it is named. The two questions are asked in two calls, never
mixed. A variable name matches `[A-Za-z_][A-Za-z0-9_]*`.

| Option | What it is |
| --- | --- |
| `--env <VAR>` | Set and not empty: a session runs, and the program is not run. Given alone, unset or empty means no session |
| `--program <argv>...` | Run when the variable does not say: every word after `--program` is its argv, so it comes last (a leading `--` is dropped); found on `PATH`, its input, output and errors closed. Its exit `1` alone means no session; any other exit, or a program that cannot run, means a session runs |
| `--id-env <VAR>` | The variable that holds the session id, asked alone |

Does a session run? One line on stdout, `runs: <why>` or `no session: <why>`:

| Code | Meaning |
| --- | --- |
| `0` | A session runs |
| `1` | No session |
| `2` | A usage error: no question, a wrong variable name, `--program` with no argv, `--id-env` mixed with the others |

The session id: the value of the variable on stdout, only when it matches `[A-Za-z0-9][A-Za-z0-9._-]{0,127}`:

| Code | Meaning |
| --- | --- |
| `0` | The id printed |
| `1` | No valid id: the variable unset or empty, or a value that does not match (a `/`, a leading `.` or `-`, more than 128 characters); the reason on stderr as `refused: <reason>` |
| `2` | A usage error |

```sh
python3 -I ./session-env/session-env.py query --env ACME_SESSION --program acme-session --check  # does a session run?
python3 -I ./session-env/session-env.py query --id-env ACME_SESSION_ID                           # the session id
```

## External programs

| Program | Contract |
| --- | --- |
| `python3` | 3.8 or later |
| The session | Sources the environment file before each command it runs, so the line puts the facade first on its `PATH` |
| The facade's `git` | Never run by it: it only checks that the file exists and is executable |
| The program of `--program` | Run by the query only when the variable of `--env` does not say; exit `1` means no session, anything else a session |

## Its tests

```sh
bash ./session-env/test-session-env.sh --tmp <folder>  # <folder>: an existing folder outside this one
```
