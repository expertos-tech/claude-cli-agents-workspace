# aiwp-cmds

The work-branch command: one command line over the components of this folder, the same for every layout. It opens,
runs, pushes, closes and records work branches, starts and drops requests, and asks the index of requests and plans.

- It reads the command line and dispatches. What a component covers is the component's, called by its path: the work
  branch, its record, its hooks and its transition commits are [workbranch](../workbranch/README.md)'s.
- What differs between two callers is a fact of the profile given (`--profile`): where the works are, whether the
  repository is the root or given, where the requests live, which programs answer. Nothing asks who the caller is.
- A command only one side has (its Docker copies, its gate, its publish) is a program the profile names.
- Every place comes from the profile, and each script of one side gets its places as options the profile gives: run
  from any folder, it works on what the profile gives. From its own folder a file finds only its own code. Of the
  session's environment it reads only the variables the profile names (`caller.session_env`, `agent_env`, `locks`).
- The session of a call comes from [session-env](../session-env/README.md), by its path in the profile's components
  folder (`caller.scripts`): its `query --id-env` reads the id in the variable `caller.session_env` names
  (`aiwp-cmds.sh`, `lib/order_bridge.py`, `lib/release.py`), and its `query --env --program` says whether a session
  runs, with the variable and the program of the profile's `locks` (`lib/order_bridge.py`). The command holds no rule
  of a session of its own.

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
| `./aiwp-cmds/lib/direct.py` | The promotion straight from `developer` to `main` of the repositories of one kind (the product's `custom/`), in one call: its dispatch, its plan, its version commits and their publication (`promote main <target>...`) |
| `./aiwp-cmds/lib/fix_record.py` | The record of a fix with no path, the way down an adoption of `qa` leaves pending, which `bugfix down <work>` takes down |
| `./aiwp-cmds/aiwp-version.sh`, `caw-version.sh`, `caw-plan-qa.sh`, `caw-plan-main.sh`, `caw-plan-fix-qa.sh`, `caw-plan-fix-main.sh`, `caw-plan-down-fix.sh`, `caw-plan-down-main.sh` | The version commit of each side (of `qa` and of `main`, the join of a first production, the tree of a cycle close, a fix) and the maintenance's plans of the proof, a step of a way down resolved in its path among them (of a fix: the validations; of a production's close: with the proofs of the areas of the files adapted) |
| `./aiwp-cmds/lib/down_version.py` | The version of each step of a fix's way down and the merge driver of a changelog, for both sides, by the side's `flow-bugfix.py` |
| `./aiwp-cmds/aiwp-migration.sh` | The migration records of a fix, for both sides, by the side's `flow-migration.py` and its library: at its open, at its version, once published, at each step of its way down and at its end, and `bugfix migration` |
| `./aiwp-cmds/aiwp-documents.sh` | The document proof of a production, for both sides: the place and references of the documents, then their standard |
| `./aiwp-cmds/profiles/<name>.json` | The two profiles: `product` and `maintenance` |
| `./aiwp-cmds/tests/` | The unit tests, the parity runner and its scenarios |

## Not done here

- `down`, `migration` and `regularize` are forms of `bugfix` now (`bugfix down`, `bugfix migration`,
  `bugfix regularize`): each says so, exit `2`.
- `--dry-run` of the scripts of one side (`aiwp-stack.sh`, `aiwp-notes.sh`, `caw-publish.sh`): the entry refuses it for
  the commands that call them.
- The merge driver of the migration records in a new path (`merge.aiwp-migration`), which comes with those publications.
- The index is the one each side has today (`caller.programs.index`), behind `index_bridge.py`: the component
  [index](../index/README.md) does not read the data of those indexes.
- `caw-publish.sh` takes the installed workspace from the variable its `--installed-env` names when it is set, else
  from `--installed` (`~/` the home folder), and the program of a test installation from the variable of
  `--test-install-env`: places given by a variable, as the maintenance's command of today does.
- The plans of the proof of the maintenance (`caw-plan-*.sh`) run `tests/check.sh` and `tests/proofs.py` of the
  worktree they are given, and `caw-plan-main.sh` names the series `vm` and `v`: a plan is one executable
  (`caller.publication.plans`), which takes no options.
- The names of the flow's chain (`developer`, `qa`, `main`) are the grammar of the publications (`promote qa|main`,
  `bugfix`, `deploy developer|main`, the lower branches of a fix of `main`), the chain of `caller.publication.flow`.
