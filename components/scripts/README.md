# Scripts

A set of scripts that control the flow of any agentic environment: sessions of AI agents working in git
repositories. The scripts say what a change needs, open and close work branches, judge whether a command runs in the
right place, decide what may leave the machine and record what was run.

Whoever uses them calls them by their path with arguments and reads their output; they never import them or copy
their logic. Each script runs on the repository and the paths it is given, copied anywhere.

**In use** by both sides of the repository that holds this folder, through the work-branch command `aiwp-cmds`, each
with `AIWP_COMPONENTS` naming this folder:

| Side | Folder `AIWP_COMPONENTS` names | Entry |
| --- | --- | --- |
| The product, in an installation | `<installation>/scripts/components` | `scripts/aiwp-cmds.sh` |
| The maintenance | `<repository root>/components/scripts` | `bash scripts/caw-work.sh` |

This folder follows the rules of that repository; it has no rules, branches, versions or releases of its own. A change
here is a product change there: it reaches every installation.

## Components

| Component | Folder | What it does | Guide |
| --- | --- | --- | --- |
| change-control | [./change-control/](change-control/README.md) | The central script: what a change in a git repository needs, from its diff alone (checks, tests, dependents, what it broke) | [./docs/guide/change-control.md](docs/guide/change-control.md) |
| execution-flow | [./execution-flow/](execution-flow/README.md) | The state machine of a skill: the next step from the result of the last one, each step with what it authorizes, tried first and never stopping the work, and the closed list of the tests of a change | [./docs/guide/execution-flow.md](docs/guide/execution-flow.md) |
| flow | [./flow/](flow/README.md) | The git flow program: from a table given as input, the type of a branch, whether it may be created, where it starts, whether a commit or a push is accepted | [./docs/guide/flow.md](docs/guide/flow.md) |
| flow-verdict | [./flow-verdict/](flow-verdict/README.md) | The flow's verdict on a git command line: whether it moves a permanent branch or a tag, allowed or refused with the reason, for the repository kinds given | [./docs/guide/flow-verdict.md](docs/guide/flow-verdict.md) |
| workbranch | [./workbranch/](workbranch/README.md) | A work branch: a branch checked out at a path, its open, status, close, hooks, push, what may not leave, where a command runs | [./docs/guide/workbranch.md](docs/guide/workbranch.md) |
| session-env | [./session-env/](session-env/README.md) | The session environment: a git facade put first on a session's `PATH`, through the environment file it is given, once per file, never the shell profile | [./docs/guide/session-env.md](docs/guide/session-env.md) |
| run-record | [./run-record/](run-record/README.md) | The execution record of a path: runs each command given in it, records the command with its result, and marks the path as recorded | [./docs/guide/run-record.md](docs/guide/run-record.md) |
| publication | [./publication/](publication/README.md) | The publication of a git flow: promotions up a chain of branches with their version tags, a fix and its way down, each in one atomic push (one ref at a time, each checked, on a remote that takes none), only a commit whose planned proof passed and was recorded, never forced | [./docs/guide/publication.md](docs/guide/publication.md) |
| shell-line | [./shell-line/](shell-line/README.md) | The command-line reader: each command of a shell line, the folder it runs in, each path it touches and whether it reaches anything remote; the parser of the judge of place of `workbranch` | [./docs/guide/shell-line.md](docs/guide/shell-line.md) |
| index | [./index/](index/README.md) | The index of requests and plans with statuses: add, show, move, set, whether an item may start, the shape check of a transition commit, the merge driver of the index file | [./docs/guide/index.md](docs/guide/index.md) |
| repo-marks | [./repo-marks/](repo-marks/README.md) | Return points of a folder of git repositories, kept by git: mark, back, check, drop, list; a test builds its repositories once and brings them back to the mark after every case | [./docs/guide/repo-marks.md](docs/guide/repo-marks.md) |
| aiwp-cmds | [./aiwp-cmds/](aiwp-cmds/README.md) | The work-branch command: one command line over these components, with one profile per caller, and the programs of one side its profile names | [./docs/guide/aiwp-cmds.md](docs/guide/aiwp-cmds.md) |

## Documentation

- [./docs/README.md](docs/README.md): the index of the documents (architecture, components, testing, roadmap, guide).
- The test runners write only in the folder they are given (`--tmp <folder>`, an existing folder outside this one,
  required, with no fallback; the Python tests of `./aiwp-cmds/`, run by themselves, in `TMPDIR`, required the same
  way): [./docs/testing.md](docs/testing.md).
