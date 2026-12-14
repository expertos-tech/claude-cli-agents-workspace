# index

The index of the requests and plans of a data root, with statuses: it records an item, shows it, moves it from one
status to another (its file with it), sets its fields and those of its steps, says whether it may start and which one
starts next, lists the items and prints their board, history and repairs, archives and drops them, says which reached
the next status, checks that a commit is the move of given items and nothing else, and merges the index file for git. Which kinds exist, their statuses, where the file of
each status lives and the rules of a start come from a configuration file given as input, never from the code.

It answers the contract `./workbranch/` relies on for the program `index_py` and the library `index_driver_lib`, so
it can be given in place of the stand-ins of `./workbranch/tests/standins/`, with its configuration named by the
profile of `./workbranch/` (`index_config`), which passes it as `--config <file>` before each command; the scenarios of
`./workbranch/` run with it (`bash ./workbranch/tests/test-real-components.sh`).

How to run it: [./docs/guide/index.md](../docs/guide/index.md).

## What it holds

| File | What it is |
| --- | --- |
| `./index/index.py` | The entry: the command line (`add`, `show`, `move`, `set`, `eligible`, `shape`, `check`, `merge-driver`, `status`, `list`, `next`, `history`, `steps-left`, `steps-reset`, `repairs`, `archive`, `drop`, `reached`) |
| `./index/index-driver.sh` | The bash library of the merge driver: configure it, require it before a merge, check the indexes a merge changed |
| `./index/__init__.py` | The library, loaded by the entry from its own folder |
| `./index/common.py` | The errors and their exit codes, item specs, field values, the form of an index file |
| `./index/config.py` | The configuration: kinds, statuses, the layout of their files, the rules of a start |
| `./index/store.py` | The items of a data root: find, add, move, set, check |
| `./index/eligible.py` | Whether an item may start, is held only by the person's decision, or is refused |
| `./index/steps.py` | The steps of an item: set one, those left, reset the done ones, the check of a repair |
| `./index/board.py` | Read only: list, next, history, repairs and the status board |
| `./index/moves.py` | archive and drop |
| `./index/references.py` | The references of a dropped item in the `after` and `notWith` of the others, moved to its substitute |
| `./index/reached.py` | The items whose recorded commits the repositories named hold |
| `./index/shape.py` | Whether a commit is the move of given items and nothing else |
| `./index/merge.py` | The three-way merge of an index file, by item and field |
| `./index/tests/` | Its tests: `test_<module>.py` each, their runner `test-index.sh`, the fixtures in `fixtures/` |

## Not met yet

What the rules of [./docs/architecture.md](../docs/architecture.md) and
[./docs/components.md](../docs/components.md) ask and this component does not do yet:

- The merge driver git runs is `python3 -I -B '<index program>' merge-driver %O %A %B`: the `python3` of the `PATH`
  at merge time, since git runs it, not the component.
- The name of the merge driver, `json-index`, is a constant of `./index/index-driver.sh`, the name the contract of
  `./workbranch/` uses, not an input.
