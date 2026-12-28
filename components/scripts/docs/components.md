# Components

This folder is made of small components, each with one responsibility. The rules every script follows:
[./docs/architecture.md](architecture.md).

## A component

- One folder at the top of this folder (`./change-control/`, `./workbranch/`), named after its responsibility, with a
  `README.md` that says what it is, what it holds and what it does not meet yet of the rules.
- Its scripts each have a page in [./docs/guide/](guide/README.md), updated by the change that creates or changes them.

## What a component holds

| Part | What it is | Where |
| --- | --- | --- |
| Entry | The command line: an executable file a caller runs by its path with arguments, the only part a caller touches | `./<component>/<name>.py` or `.sh` |
| Library | The modules the component's entry imports, one responsibility each, every place and program a parameter; each usable alone by a person who builds a flow of their own, never imported by another component | `./<component>/` or `./<component>/<package>/` (a Python package) |
| Test | The scenarios of the component, on throwaway repositories with invented data (`acme`, `example.com`, `billing-api`), never a real repository, written only in the folder its runner is given (`--tmp <folder>`, required, outside this folder) | `./<component>/test-<name>.sh`, or `./<component>/tests/` with its runner `test-<name>.sh` |

- A small component is one file: its entry holds its logic, with its test beside it (`./session-env/`).
- A larger one splits its logic into a library of small modules behind its entry (`./workbranch/`, `./publication/`;
  `./change-control/change_control/`, `./shell-line/shell_line/` and `./flow-verdict/flow_verdict/`, each a package
  folder of its own, since a folder name with a hyphen cannot be imported).

## How one component uses another

- By its entry, as an external program: the path of the other component's entry comes as input, it is run with
  arguments and its output and exit code are read.
- Never by importing its library, and never by copying its logic.
- The contract it relies on (the arguments, the output, the exit codes) is the other script's page of
  [./docs/guide/](guide/README.md).
- One entry sits above the others: `./aiwp-cmds/aiwp-cmds.sh` calls `./workbranch/workbranch.py` by the path its profile
  gives, and adds only the command line and the programs of one side ([./docs/guide/aiwp-cmds.md](guide/aiwp-cmds.md)).
