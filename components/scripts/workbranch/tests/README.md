# workbranch tests

The tests of `./workbranch/`: one `test_<module>.py` per module, run by the runner below on throwaway repositories
with a bare origin, invented data only (`billing-api`).

| File | What it is |
| --- | --- |
| `./workbranch/tests/test-workbranch.sh` | The runner: copies the package to a folder of its own in `./tmp/` of the product and runs the tests from that copy, so a module that finds a place from its own folder fails; every repository goes there too (`TMPDIR`), and the folder is removed at the end |
| `./workbranch/tests/helpers.py` | The fixtures: the package import, the paths of the stand-ins, the throwaway repositories |
| `./workbranch/tests/test_*.py` | The tests of one module each (`test_transition.py` for `transition.py`, `test_requests.py` for `requests.py`), and `test_entry.py` for the entry, run by its path with a profile |
| `./workbranch/tests/standins/` | The programs the package is given, played for the tests ([./workbranch/tests/standins/README.md](standins/README.md)) |

How to run them: [./docs/guide/workbranch.md](../../docs/guide/workbranch.md).
