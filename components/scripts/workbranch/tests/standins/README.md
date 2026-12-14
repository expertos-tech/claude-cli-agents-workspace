# Stand-ins

The programs `./workbranch/` is given by their paths, written for its tests: each answers what the package asks of it,
as the docstring of the module that calls it says. None is part of the package.

| File | Plays |
| --- | --- |
| `./workbranch/tests/standins/git_flow.py` | The git flow program (`git_flow`); the real one: `./flow/flow.py` through a bound launcher |
| `./workbranch/tests/standins/bash_guard.py` | The command-line parser (`guard_bash`), the home folder taken from its input; the real one: `./shell-line/shell-line.py` |
| `./workbranch/tests/standins/run_record.py` | The execution record (`run_record`); the real one: `./run-record/run-record.py` |
| `./workbranch/tests/standins/index_store.py` | The index program of a data root (`index_py`), which needs `--config` to add, move, judge a start and archive, as the real one does: `./index/index.py` |
| `./workbranch/tests/standins/index_driver.sh` | The bash library of the index merge driver (`index_driver_lib`); the real one: `./index/index-driver.sh` |

`./workbranch/tests/test_standins.py` checks that the index and parser stand-ins answer the package's calls as the real
components do; `./workbranch/tests/test-real-components.sh` runs every scenario with the real components.
