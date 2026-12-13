# workbranch tests

The tests of `./workbranch/`: one `test_<module>.py` per module, run by the runner below on throwaway repositories
with a bare origin, invented data only (`billing-api`).

| File | What it is |
| --- | --- |
| `./workbranch/tests/test-workbranch.sh` | The runner: copies the package to a temporary folder and runs the tests from that copy, so a module that finds a place from its own folder fails |
| `./workbranch/tests/helpers.py` | The fixtures: the package import, the paths of the stand-ins, the throwaway repositories |
| `./workbranch/tests/test_*.py` | The tests of one module each (`test_transition.py` for `transition.py` and its use by `requests.py`) |
| `./workbranch/tests/standins/` | The programs the package is given, played for the tests ([./workbranch/tests/standins/README.md](standins/README.md)) |

How to run them: [./docs/guide/workbranch.md](../../docs/guide/workbranch.md).
