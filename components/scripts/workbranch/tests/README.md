# workbranch tests

The tests of `./workbranch/`: one `test_<module>.py` per module, run by the runner below on throwaway repositories
with a bare origin, invented data only (`billing-api`).

| File | What it is |
| --- | --- |
| `./workbranch/tests/test-workbranch.sh` | The runner: copies the package to a folder of its own in `./tmp/` of this folder and runs the tests from that copy, so a module that finds a place from its own folder fails; every repository goes there too (`TMPDIR`), and the folder is removed at the end. With `--real`, the real components of this folder play the programs instead of the stand-ins |
| `./workbranch/tests/test-real-components.sh` | The proof with the real components: the runner with `--real`, every scenario once with `./flow/`, `./shell-line/`, `./run-record/` and `./index/` |
| `./workbranch/tests/helpers.py` | The fixtures: the package import, the programs given (the stand-ins, or the components with `--real`), the configuration given to the index, the throwaway repositories |
| `./workbranch/tests/fixtures/` | `flow-table.json`, the table the flow's launcher is bound to with `--real` (the flow of the stand-in); `index-config.json`, the configuration of the index, given in both modes |
| `./workbranch/tests/test_*.py` | The tests of one module each (`test_transition.py` for `transition.py`, `test_requests.py` for `requests.py`, `test_push.py` for `push.py` and `hook_files.py`, `test_driver.py` for `driver.py` and the argv of a program), `test_entry.py` for the entry, run by its path with a profile, `test_entry_safe.py` for what the entry must not lose, publish or hide of somebody's work, `test_inbranch.py` for `inbranch.py` (a move as a commit of a work branch, a stopped merge completed by the index paths), `test_moves.py` for where the entry commits each move of the index (a work branch, a temporary clone of a data root's remote) and what the in-progress view refuses there, through an index program of its own that stands for the caller's (`CALLER_INDEX`), `test_helpers.py` for the fixtures, `test_runner.py` for the runner (a stray git command of a run reaches no repository, a runner stopped by a signal ends its tests first), and `test_standins.py`, which checks that the stand-ins answer the package's calls as the real components do |
| `./workbranch/tests/standins/` | The programs the package is given, played for the tests ([./workbranch/tests/standins/README.md](standins/README.md)) |

How to run them: [./docs/guide/workbranch.md](../../docs/guide/workbranch.md).
