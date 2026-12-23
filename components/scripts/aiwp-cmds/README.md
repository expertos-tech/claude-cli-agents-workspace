# aiwp-cmds

The work-branch command: one command line over the components of this folder, the same for every layout. It opens,
runs, pushes, closes and records work branches, starts and drops requests, and asks the index of requests and plans.

- It reads the command line and dispatches. What a component covers is the component's, called by its path: the work
  branch, its record, its hooks and its transition commits are [workbranch](../workbranch/README.md)'s.
- What differs between two callers is a fact of the profile given (`--profile`): where the works are, whether the
  repository is the root or given, where the requests live, which programs answer. Nothing asks who the caller is.
- A command only one side has (its Docker copies, its gate, its publish) is a program the profile names.

Nobody uses it until the owner authorizes it: the commands of today stay in use, unchanged.

How to run it: [./docs/guide/aiwp-cmds.md](../docs/guide/aiwp-cmds.md).

## What it holds

| File | What it is |
| --- | --- |
| `./aiwp-cmds/aiwp-cmds.sh` | The entry |
| `./aiwp-cmds/usage.txt` | The usage, with the blocks a fact of the profile turns on |
| `./aiwp-cmds/lib/caller.py` | Reads the profile's `caller` fields: places, repositories, commands of one side, usage |
| `./aiwp-cmds/lib/flow_bridge.py` | The git flow program of a side, `check-push` answered by [flow](../flow/README.md) |
| `./aiwp-cmds/lib/index_bridge.py` | The index program of a side, in the terms `workbranch` asks it |
| `./aiwp-cmds/lib/names_bridge.py`, `scan_bridge.py`, `points.py` | The session names, the secret scan and the points of a side |
| `./aiwp-cmds/lib/side-common.sh`, `side_facts.py` | What the three scripts below share: messages, limits of time, the places of the profile |
| `./aiwp-cmds/aiwp-stack.sh`, `lib/stack-*.sh` | Docker copies, playgrounds, the deploy and rollback of a final stack |
| `./aiwp-cmds/aiwp-notes.sh` | The state lines after an open |
| `./aiwp-cmds/caw-publish.sh`, `lib/publish-parts.sh` | What a change of a repository of tools publishes on this machine |
| `./aiwp-cmds/lib/release.py`, `order_bridge.py`, `pr_bridge.py` | The publications, through [publication](../publication/README.md), the person's orders of a session given to it, and the pull request of a protected branch |
| `./aiwp-cmds/aiwp-version.sh`, `caw-version.sh`, `caw-plan-qa.sh`, `caw-plan-main.sh`, `caw-plan-fix-qa.sh`, `caw-plan-fix-main.sh`, `caw-plan-down-fix.sh`, `caw-plan-down-main.sh` | The version commit of each side (of `qa` and of `main`, the join of a first production, the tree of a cycle close, a fix) and the maintenance's plans of the proof, a step of a way down resolved in its path among them (of a fix: the validations; of a production's close: with the proofs of the areas of the files adapted) |
| `./aiwp-cmds/lib/down_version.py` | The version of each step of a fix's way down and the merge driver of a changelog, for both sides, by the side's `flow-bugfix.py` |
| `./aiwp-cmds/aiwp-migration.sh` | The migration records of a fix, for both sides, by the side's `flow-migration.py` and its library: at its open, at its version, once published, at each step of its way down and at its end, and `bugfix migration` |
| `./aiwp-cmds/aiwp-documents.sh` | The document proof of a production, for both sides: the place and references of the documents, then their standard |
| `./aiwp-cmds/profiles/<name>.json` | The two profiles: `product` and `maintenance` |
| `./aiwp-cmds/tests/` | The unit tests, the parity runner and its scenarios |

## Not done here

- The publications of a git flow but the promotions and the fixes of `qa` and `main` (`qa`, and `down` where it is no
  fix's): they answer `not available yet`, exit `2`; `migration` and `regularize` are forms of `bugfix` now, and say
  so, exit `2`.
- `--dry-run` of the scripts of one side (`aiwp-stack.sh`, `aiwp-notes.sh`, `caw-publish.sh`): the entry refuses it for
  the commands that call them.
- The merge driver of the migration records in a new path (`merge.aiwp-migration`), which comes with those publications.
- The index is the one each side has today (`caller.programs.index`), behind `index_bridge.py`: the component
  [index](../index/README.md) does not read the data of those indexes.
