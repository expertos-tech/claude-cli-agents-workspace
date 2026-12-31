# workbranch tests

The tests of `./workbranch/`: one `test_<module>.py` per module, run by the runner below on throwaway repositories
with a bare origin, invented data only (`billing-api`).

| File | What it is |
| --- | --- |
| `./workbranch/tests/test-workbranch.sh` | The runner: copies the package to a folder of its own in the folder it is given (`--tmp <folder>`, required, outside the components' folder) and runs the tests from that copy, so a module that finds a place from its own folder fails; every repository goes there too (`TMPDIR`), and the folder is removed at the end. With `--real`, the real components of this folder play the programs instead of the stand-ins |
| `./workbranch/tests/test-real-components.sh` | The proof with the real components: the runner with `--real`, every scenario once with `./flow/`, `./shell-line/`, `./run-record/` and `./index/` |
| `./workbranch/tests/helpers.py` | The fixtures: the package import, the programs given (the stand-ins, or the components with `--real`), the configuration given to the index, the throwaway repositories |
| `./workbranch/tests/entry_support.py` | What the tests of the entry and `test_moves.py` share: the entry's path, the profile's defaults, the base classes that build a root repository with its data root and a profile for each test from the repositories `helpers.py` lends (`EntryCase`; `OwnRoot`, `SafeCase` and `OwnCase` over it) and the checks several of them make. It holds no test, and its name keeps it out of discovery |
| `./workbranch/tests/fixtures/` | `flow-table.json`, the table the flow's launcher is bound to with `--real` (the flow of the stand-in); `index-config.json`, the configuration of the index, given in both modes; `containers-cases.json`, the lines of docker and compose with the reason each one asks for (none: it runs), and what the docker of the tests says is there |
| `./workbranch/tests/test_*.py` | The tests of one module each (`test_transition.py` for `transition.py`, `test_requests.py` for `requests.py`, `test_push.py` for `push.py` and `hook_files.py`, `test_driver.py` for `driver.py` and the argv of a program, `test_containers.py` for `containers.py`, `kept_git.py` and the docker lines of `run.py`, on a docker that answers from a table), `test_entry_*.py` for the entry, run by its path with a profile, `test_entry_safe_*.py` for what the entry must not lose, publish or hide of somebody's work (both listed below), `test_inbranch.py` for `inbranch.py` (a move as a commit of a work branch, a stopped merge completed by the index paths), `test_moves.py` for where the entry commits each move of the index (a work branch, a temporary clone of a data root's remote) and what the in-progress view refuses there, through an index program of its own that stands for the caller's (`CALLER_INDEX`), `test_helpers.py` for the fixtures, `test_runner.py` for the runner (a stray git command of a run reaches no repository, a runner stopped by a signal ends its tests first), and `test_standins.py`, which checks that the stand-ins answer the package's calls as the real components do |
| `./workbranch/tests/standins/` | The programs the package is given, played for the tests ([./workbranch/tests/standins/README.md](standins/README.md)) |

## The tests of the entry

One module per area, each class named as the runner's `--only` selects it (`-k <class>`):

| File | What it covers | Classes |
| --- | --- | --- |
| `test_entry_life.py` | The life of a work: `--help`, the usage errors and the profile; open, status, the hooks, push, close and their dry runs; held; the checks of leave on a range; status: the owner of each path, `--json`, stop-check | `UsageTest`, `LifeTest`, `HeldTest`, `LeaveRangeTest`, `StatusOwnerTest` |
| `test_entry_open.py` | The opens: a path that exists (reopened or refused), the way down the git flow opens (`open --by flow`), the name of a path under the profile's bases, the profile's `work_name` | `ReopenTest`, `WayDownTest`, `BasesTest`, `WorkNameTest` |
| `test_entry_several.py` | A work of several repositories (`open --repos`): every repository checked before anything is created, the commands acting on each path | `SeveralTest` |
| `test_entry_programs.py` | What the entry runs: record and the profile's `record_keys`, run and `run --level` through the execution record, the profile's `test_points`, `locks` and `points` | `RecordCommandTest`, `RunTest`, `RunLevelTest`, `TestPointsTest`, `LocksTest`, `PointsTest` |
| `test_entry_requests.py` | The moves of the requests: `open --request`, merged, discard, drop and index on a data root inside the work repository; start, repair, drop and archive on a data root of its own | `RequestsTest`, `StartTest`, `RepairTest`, `DropTest`, `ArchiveTest` |
| `test_entry_data_root.py` | A data root in a repository of its own: its transition commits unpushed with no remote, a request written by hand scanned and committed alone before it moves | `OwnDataRootTest`, `HandRequestTest` |
| `test_entry_merged.py` | merged, on a data root inside the work repository and on one of its own | `MergedTest`, `MergedOwnTest` |
| `test_entry_release.py` | release (the requests a publication reached moved to a released status) and `open --release` (a release path) | `ReleaseTest`, `ReleasePathTest` |
| `test_entry_index.py` | The index commands: index status, index next, eligible and status fetching a data root of its own first, the step records (`index set --step`, `set steps=`, `steps-reset`) | `IndexStatusTest`, `ViewFetchTest`, `IndexStepsTest` |
| `test_entry_steps.py` | The steps: step start, done and range, merged waiting for the last step; beside it the two classes whose profiles take its words (`StepsTest.WORDS`): the branch of a data root of its own, the programs given as lists | `StepsTest`, `OwnBranchTest`, `ProgramArgvTest` |
| `test_entry_safe_own.py` | With a data root of its own: a discard whose request cannot go back, the changes of another session, an `open --request` refused before any path opens, the first index of a branch, what a drop prints and the README it writes, a request written by hand and its move in one push | `DiscardRequestTest`, `OtherSessionTest`, `OpenRefusedFirstTest`, `FirstIndexTest`, `DropSaysTest`, `TwoCommitsTest`, `DropReadmeTest` |
| `test_entry_safe_push.py` | What is pushed: every transition commit scanned first, commits a person made and did not push, a remote that cannot be read or declines the push | `PushScanTest`, `HandCommitsTest`, `FailedPushTest` |
| `test_entry_safe_paths.py` | The paths and the answers: the base of an open (one repository or several, a record that lost it), run on lines the place judge took for a way out, a work folder with no path, the agent's line of a commit, the exit codes and what each answer names | `BaseTest`, `ReposBaseTest`, `LostBaseTest`, `RunPlaceTest`, `EmptyWorkTest`, `AgentTest`, `AnswersTest`, `MarkerTest` |

How to run them: [./docs/guide/workbranch.md](../../docs/guide/workbranch.md).
