# shell-line.py

What it is and why: [./shell-line/README.md](../../shell-line/README.md). Its full usage is its `--help`.

## Run it

```sh
python3 -I ./shell-line/shell-line.py --cwd <folder> [--home <folder>] [--json] [--dry-run] (<line> | --file <file>)
```

| Input | What it is |
| --- | --- |
| `<line>` | The shell line, one argument; it may hold line breaks (here-documents, several commands) |
| `--file <file>` | The line read from a file instead; `-` reads it from stdin |
| `--cwd <folder>` | The folder the line runs from; an absolute path, never the current folder |
| `--home <folder>` | The folder `~` stands for; an absolute path. Without it, a path under `~` is unknown |
| `--json` | The same report as JSON, keys sorted |
| `--dry-run` | Accepted: it is read-only and runs as usual |

## What it prints

`LINE:`, then one `COMMAND <n>:` block per command, in the order they run, the commands inside a substitution before
the command that holds them, the commands of a text read again right after the command that reads it:

```text
LINE: read in full
COMMAND 1: cd src
  from: the line
  folder: /srv/billing-api
  wrappers: none
  assignments: none
  remote: no
  paths:
    folder src -> /srv/billing-api/src
COMMAND 2: git push origin HEAD
  from: the line
  folder: /srv/billing-api/src
  ...
  remote: yes, git push reaches a remote system or changes how git reaches one
```

| Line | Meaning |
| --- | --- |
| `LINE: read in full` | Every command of the line, and every text in it read again as a command, was read |
| `LINE: read, but for a text read again as a command` | A text read again (a pipe into a shell, a `bash -c` it cannot read, more than 8 texts) was not read; a `NOT READ:` line ends the report |
| `LINE: NOT READ: <why>` | The line itself cannot be read (an open quote, an open `$(`, a redirection with no target, a `)` that closes nothing); no command is listed |
| `from:` | Where the command was read: `the line`, `$(...)` (any substitution), `bash -c`, `eval`, `su -c`, `watch`, `bash <<EOF`, `bash <<<`, a file run (`bash run.sh`) |
| `folder:` | The folder it runs in, or `unknown` (after `cd "$X"`, `popd`, `cd -`) |
| `wrappers:` | The wrappers removed before the command (`sudo`, `timeout`, `uv run`...) |
| `assignments:` | Its environment: `NAME=value` before it, or the assignments alone of a line with no command |
| `remote:` | `no`, or `yes, <why>`: it runs on another machine or in a container, or reaches a remote system or acts outside its folder by what it is |
| `paths:` | One line per word that may name a path: `<how> <word> -> <absolute path>`, or `-> unknown (<why>)` for a variable, a substitution, a pattern, a text, a URL, an unknown folder or home |

The `<how>` of a path: `operand`, `option <name>` (the value of `--name=value`), `option` (a value joined to its
letter, `-o/x`), `command` (a command named by its path), `folder` (the target of `cd`), `assignment <NAME>`,
`redirect <operator>`, or the wrapper option that opens it (`xargs -a`, `time -o`, `flock`). Paths are normalized,
never resolved on the disk: links are not followed.

With `--json`: `{"line": "read" | "not read", "why", "unread", "commands": [...]}`, each command with `argv`,
`folder`, `from`, `bare`, `wrappers`, `env`, `vars`, `redirects`, `remote`, `reaches` and `paths` (`how`, `word`,
`path`, `why`).

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | The line was read in full |
| `1` | The line, or a text in it read again as a command, could not be read |
| `2` | A usage error: `--cwd` or `--home` missing or relative, no line or both a line and `--file`, a file that cannot be read |

## Examples

```sh
python3 -I ./shell-line/shell-line.py --cwd /srv/billing-api 'cd src && pytest ../tests > /tmp/out.txt'
python3 -I ./shell-line/shell-line.py --cwd /srv/billing-api --home /home/acme --json 'git push; cat ~/.netrc'
python3 -I ./shell-line/shell-line.py --cwd /srv/billing-api --file - < line.txt
```

## Its libraries

`shell-line.py` is a thin entry: its usage, the reading of its arguments, the report printed as text or JSON and the
exit codes, with the same command line, help, output and exit codes as when it was one file. The reading itself is in
the package beside it, `./shell-line/shell_line/`, one module per responsibility (the constants of the contract, the
grammar, the tokens, the simple commands, the wrappers, what reaches a remote, the reading of a line, what stays in a
place, the report); the folder name `shell-line` holds a hyphen, which no package name takes, so the package has a
folder of its own and the entry puts its own folder on `sys.path`. A caller runs the entry by its path, as above, or
loads it as a module, as the judge of place does (below). One that builds a flow of its own may import a module alone,
with `./shell-line/` on `sys.path`: its functions take the same inputs, run nothing and read no file
([./shell-line/README.md](../../shell-line/README.md) "Libraries"). Copied elsewhere, the component is its folder: the
entry and the package together.

## Loaded as a module: the command-line parser of the judge of place

`./workbranch/place.py` is given the path of a command-line parser (`guard_bash`) and loads it as a module. This file
answers that contract: loaded so, the entry holds every public name it held as one file, each taken from the module
of `./shell-line/shell_line/` that holds it now. `./workbranch/` gives the home folder of its profile in `shared` and to
`word_stays` and `resolve_folder`, so the `HOME` of the environment is never read there:

| Name | What it is |
| --- | --- |
| `walk(line, cwd, shared=None)` | Yields one entry per command: `argv`, `folder`, `redirects`, `env`, `vars`, `bare`, `wrappers`, `remote`, and also `redirections`, `opened` and `from`. Raises `ValueError` for a line it cannot read |
| `shared` | `texts`: the budget of texts read again (`MAX_TEXTS`); `home`: the folder `~` stands for (`None` unknown; missing, the `HOME` of the environment); it sets `unread` and keeps the files the line writes in `written` |
| `word_stays(word, folder, place, home)` | Whether every path a word may name stays in the place, out of its `.git` (in any case, `.GIT` too) and of a local secret file; `home` as in `shared` |
| `reaches_out(argv)` | Whether a command reaches a remote system or acts outside its folder by what it is |
| `removes_git(entry, place)` | Whether the command deletes or moves the `.git` of the place |
| `plain_words`, `first_operand`, `resolve_folder(folder, target, variables, home)` | The words that are no option, the first of them, the folder a `cd` leads to (`home` as in `shared`) |
| `TOKEN_SEPARATORS`, `URL`, `UNCLEAR_WRAPPERS`, `WHOLE_CLONE`, `SAFE_TARGETS`, `MAX_TEXTS` | The constants the judge reuses |

## External programs

| Program | Contract |
| --- | --- |
| `python3` | 3.8 or later |

It runs nothing else: it reads the line it is given.

## Its tests

```sh
TMPDIR="$PWD/tmp" bash ./shell-line/test-shell-line.sh  # from the top of this folder
```

They read lines only: no file is written and no repository is built.
