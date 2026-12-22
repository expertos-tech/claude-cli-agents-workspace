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

| File | What it is |
| --- | --- |
| `./shell-line/shell-line.py` | The entry: one file, standard library only, also loaded as a module by the judge of place |
| `./shell-line/test-shell-line.sh` | Its tests: the command line and the module's contract, on invented lines (`/srv/billing-api`) |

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
