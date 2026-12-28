# Architecture

The rules every script of this folder follows. How scripts are split into components:
[./docs/components.md](components.md).

## Inputs, never places

- Everything a script uses comes as input: the repository, a path, a branch, a base, a data root, an external
  program. A script never infers a place from where it is stored, from the current folder or from the environment.
- Copied anywhere, it runs: it finds only its own code from its own folder, nothing else.
- Standard library only: no package to install, no dependency on any tool outside this folder.
- A component larger than one file is a Python package behind its entry (`./workbranch/`, `./publication/`): one module
  per responsibility, each taking what it works on as parameters and importing only the modules below it, never the
  entry, so a module runs alone too, imported with the folder above the component on `sys.path`. A component whose
  folder name is no package name (a hyphen: `./change-control/`, `./shell-line/`, `./flow-verdict/`) keeps its package
  in a folder of its own beside the entry, the same name with underscores (`./change-control/change_control/`),
  imported with the component's folder on `sys.path`. Its entry keeps the
  command line: the reading of its arguments, the dispatch and the exit codes, and prints its usage, kept in the entry
  or in a module of its own when it is long (`./workbranch/usage.py`). An entry another program loads as a module
  (`./shell-line/shell-line.py`, the command-line parser of the judge of place of `./workbranch/`) also holds every
  name of its contract, each imported from the module that defines it. Methods that share the state of one run may be
  mixin classes, one module per responsibility, composed by one class (`./workbranch/entry.py`). The command
  `./aiwp-cmds/` keeps its libraries as modules of its `lib/`, imported by their names with that folder on `sys.path`,
  under the same rule: the entry of its publications, `lib/release.py`, keeps their command line, and the modules of
  its publications (`release_basics` to `adoption`) never import it; `lib/direct.py` still takes a few names from it.

## Work branches and the flow

- A work branch is a branch with a path: a branch of a git repository checked out at a path given as input.
- The rules of what may happen to it (its type, its base, where it starts, whether a commit or a push is allowed) come
  from a flow program given as input. A script never holds the names or rules of a flow itself.

## External programs

- An external program is called by its path or name with arguments, and its output is read. Its contract is
  documented: the commands and arguments it takes, what it prints, its exit codes. The contracts of each script's
  programs are on its page of [./docs/guide/](guide/README.md).

## History is never rewritten

- A script never rewrites pushed history and never forces a push (no `--force`, no `--force-with-lease`, no amend,
  rebase or reset of a pushed commit).
- The one exception: `./workbranch/` deletes a work branch on its remote (never a permanent branch or a tag) with
  `--force-with-lease=refs/heads/<branch>:<sha>` on a sha it knows (the sha its path pushed last, at a start over; the
  tip judged merged, at a close), so a commit pushed there from elsewhere is never deleted.
- When that would be needed, the script stops, explains why, and prints the exact command for the person to run.

## Output

- Deterministic: the same input gives the same output, sorted, with no clock and no environment in it.
- No regression: with the same input, a change keeps the same output, but for what the change was asked to alter.
- Exit codes: `0` success, `1` a failed check or a refusal, `2` a usage or environment error.
- `--help` prints the usage, what the script does, its exit codes and examples.
- English in code, messages and documents.

## `--dry-run`

- Every script has `--dry-run`: it runs as far as it can without changing anything (no file written, no commit, no
  push, no ref moved) and prints what it would do. A read-only script accepts it and runs as usual.

## What a script writes

- On a repository it only analyses, nothing: no checkout, no commit, no write outside a temporary folder of its own,
  removed before it ends.
