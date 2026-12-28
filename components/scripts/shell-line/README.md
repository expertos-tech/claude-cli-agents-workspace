# shell-line

The command-line reader: it reads a shell line, the way a shell would split it, and says each command it runs, the
folder each one runs in, each path it touches and whether it reaches anything remote. It never runs the line, never
reads a file the line names and never looks at the disk: the line, the folder it runs from and the home folder are its
whole input.

- Quotes and substitutions: single, double, `$'...'` and backslashes; the commands of `$(...)`, backticks, `<(...)`
  and `>(...)` are read as commands of their own.
- Redirections, here-documents (their body read; a delimiter not quoted runs the substitutions of the body) and
  here-strings, whose text is no path.
- Assignments before a command (its environment) or alone (the line's variables).
- Wrapped commands: `env`, `sudo`, `timeout`, `xargs`, `uv run`... are removed, so the command they run is the one
  read; `env -C` and `sudo -D` move its folder.
- Text read again as a command: `bash -c`, `eval`, `su -c`, `watch`, a shell fed a here-document, and a file the line
  writes by a here-document and then runs. A text it cannot read, or one piped into a shell, is reported as not read.
- `cd`, `pushd` and `popd` move the folder of the commands after them; a `cd` inside `( )` or a pipeline stays there.
- Remote: a command that runs on another machine or in a container (`ssh`, `docker exec`), or that reaches a remote
  system or acts outside its folder by what it is (`git push`, `git send-pack`, `git archive --remote`, `curl`, `npm
  publish`, a global install), git's own programs run by their file (`git-send-pack`) among them.

The judge of place of `./workbranch/` (`place.py`) loads this same file as a module, its command-line parser
(`guard_bash`): `walk(line, cwd, shared)` and the helpers and constants it lists. Given this file in place of the
stand-in `./workbranch/tests/standins/bash_guard.py`, every scenario of `./workbranch/` passes
(`bash ./workbranch/tests/test-real-components.sh`).

How to run it: [./docs/guide/shell-line.md](../docs/guide/shell-line.md).

## What it holds

Its entry, `./shell-line/shell-line.py`, the command line a caller runs by its path and the module the judge of place
loads, and behind it a Python package, `shell_line`, one module per responsibility ("Libraries"). Standard library
only. The package has a folder of its own beside the entry, `./shell-line/shell_line/`: the component's folder name
holds a hyphen, which no package name takes, so the entry puts its own folder on `sys.path` and imports `shell_line`
from there.

| File | What it is |
| --- | --- |
| `./shell-line/shell-line.py` | The entry: its usage (`--help`), the reading of its arguments, the report printed as text or JSON, the exit codes; loaded as a module, it answers with every public name it held as one file, each from the module that holds it now |
| `./shell-line/shell_line/` | The libraries, a Python package, each module usable alone ("Libraries") |
| `./shell-line/test-shell-line.sh` | Its tests: the command line and the module's contract, on invented lines (`/srv/billing-api`) |

## Libraries

Each module takes what it works on as parameters (a line, the folder it runs from, the home folder `~` stands for, the
`shared` dict of a reading) and imports only the modules above it in this table, never the entry. Its docstring says
what it does and how to use it alone, with an example.

| Module | What it does | Main functions |
| --- | --- | --- |
| `contract` | The constants the judge of place reuses: what makes a word a text, a URL, the characters of a pattern, the budget of texts read again, the targets that are no place, the wrappers it cannot follow, the commands that delete a whole folder, a local secret file | `TOKEN_SEPARATORS`, `URL`, `WILDCARDS`, `MAX_TEXTS`, `SAFE_TARGETS`, `UNCLEAR_WRAPPERS`, `WHOLE_CLONE`, `SECRET` |
| `grammar` | The grammar read: the separators and pipes, the redirections, the assignments, the reserved words that open and close a command, the shells, the escapes of `$'...'` | `SEPARATORS`, `PIPES`, `REDIRECT`, `ASSIGNMENT`, `OPENERS`, `CLOSERS`, `SHELLS`, `WRITES`, `ANSI_C` |
| `operands` | The words of a command that are no option, and the first of them | `first_operand`, `plain_words` |
| `lexer` | The tokens of a text, as a shell splits it: words with their quotes removed and their substitutions read, separators, redirections, here-documents with their bodies, here-strings, the patterns of a `case` | `tokens`, `Word` |
| `commands` | The simple commands of a token list, in order, with the subshells around them; a function definition keeps its body | `split` |
| `wrappers` | The wrappers and runners removed before a command (`env`, `sudo`, `timeout`, `xargs`, `uv run`...): their options that take a value, move the folder or open a file; the reading of leading options | `WRAPPERS`, `RUNNERS`, `_options` |
| `remote` | Whether a command runs on another machine or in a container, or reaches a remote system or acts outside its folder by what it is, and why | `reach_reason`, `reaches_out`, `runs_elsewhere`, `git_reaches` |
| `walker` | One reading of a line: one entry per command, in the order they run, with its folder, redirections, environment, variables and wrappers; the texts read again as commands; the files the line writes | `walk`, `shell_call`, `environment_home` |
| `stays` | Whether a word, a path or the folder a `cd` leads to stays in a place, out of its `.git` (in any case) and of a local secret file; whether a command removes that `.git` | `word_stays`, `path_stays`, `resolve_folder`, `removes_git`, `in_git`, `inside` |
| `report` | The report of a line as data (the JSON of the command line) and as the text it prints; the words of a command that may name a path | `report`, `render`, `paths_of`, `describe` |

To use one alone, put `./shell-line/` on `sys.path` and import the module: only the modules it needs load and nothing
runs on import. No module runs a command or reads a file; `stays` alone looks at the disk, to resolve links
(`os.path.realpath`), as the judge of place needs:

```python
import sys

sys.path.insert(0, '/opt/scripts/shell-line')  # the folder that holds ./shell_line/
from shell_line.remote import reach_reason
from shell_line.report import render, report
from shell_line.stays import word_stays
from shell_line.walker import walk

shared = {'home': '/home/acme'}  # the folder ~ stands for; None: unknown
for entry in walk('cd src && git push origin HEAD > /tmp/out.txt', '/srv/billing-api', shared):
    print(entry['argv'], entry['folder'], reach_reason(entry['argv']))
print(word_stays('../secrets/.env', '/srv/billing-api/src', '/srv/billing-api', home=None))  # False
print(render(report('cat ~/.netrc', '/srv/billing-api', None)))
```

A line it cannot read raises `ValueError` in `walk`; `report` turns it into `LINE: NOT READ`. Copied elsewhere, the
component is its folder: the entry and `./shell_line/` together.

## Not met yet

What the rules of [./docs/architecture.md](../docs/architecture.md) and
[./docs/components.md](../docs/components.md) ask and this component does not do yet:

- Loaded as a module with no `home` in `shared` (or no `home` argument to `word_stays` and `resolve_folder`), `~`
  stands for the `HOME` of the environment. `./workbranch/place.py` always gives it (its profile's `home`, `None` when
  unknown); the command line takes the home only from `--home`.
- The judge of place loads it as a module, where the rules ask a component to use another by its entry with
  arguments: the contract of `guard_bash` in `./workbranch/` is that of a module. The command line answers the same
  reading with arguments, for when `./workbranch/` calls it so.
- What it does not read: a script on disk that the line runs (only one the line itself writes by a here-document);
  text a command builds when it runs (`$(...)` in a path, a variable); a function's body run later by its name (its
  commands are read where it is defined); a file the line rewrites by a command other than `cat` or `tee` loses its
  text only when a later command names it by the same word, not through a pattern or a variable.
