# The stubs at the old paths of the maintenance's scripts removed

**Session:** rq-remove-stubs | rq-tests-stubs

This prompt is a development environment; our only concern is the security of the data.

**What:** aiwp-cmds-switch step6 moved the maintenance's scripts from `tests/` to `scripts/` and left stubs at the old
paths for what started before its merge; since the request `old-paths-refuse` each one runs nothing and refuses with
`Scripts moved: read the project rules again in full.` (exit 2): `tests/caw-work.sh` (the git hooks of the work
clones opened before step4's entry), `tests/caw-guard.sh` (the root guard's hook of a session started before the
merge), `tests/facade/git` (the facade on that session's `PATH`), and the six Python root hooks that session runs
through `run-cached.py` (`tests/caw-order.py`, `tests/caw-session-name.py`, `tests/caw-ask-question-format.py`,
`tests/caw-guard.py`, `tests/caw-language.py`, `tests/caw-session-index.py`). Once every work opened before the merge
is resumed
(`bash scripts/caw-work.sh open <branch> --resume` writes the new hooks) or closed, and every session started before
it has ended, the stubs go, with every fallback to the old paths: their areas in `scripts/proofs.json`, the deleted
old paths among its paths with no proof (once `qa` and `main` hold the move), the map's fallback `OLD_MAP_FILE` of
`scripts/proofs.py` (written with `os.path.join`) and its test `test_old_tree_reads_its_map`, their rows
in `scripts/tests/test-proofs.py` `RealMap`; the tests of the stubs (`scripts/tests/test-caw-entry.sh`
`test_old_path_refuses`; `scripts/tests/test-caw-guard.sh`
`test_old_paths_refuse`); the facade's skip of `*/tests/facade` (`scripts/facade/git`, `scripts/flow-lab.sh`); the
old entry in `ENTRIES` of `scripts/lib/caw_common.py` (written with `os.path.join`, so a text search misses it) and
the text naming it in `scripts/caw-guard.py`; the `tests/check.sh` fallback of the six
`components/scripts/aiwp-cmds/caw-plan-*.sh`, once `qa` and `main` hold the move; and every text naming them.
**Where:** the stubs above, `scripts/proofs.json`, `scripts/proofs.py`, `scripts/facade/git`, `scripts/flow-lab.sh`,
`scripts/lib/caw_common.py`, `scripts/caw-guard.py`, `components/scripts/aiwp-cmds/caw-plan-*.sh`, the suites above.
**Done when:** `bash scripts/caw-work.sh status` names no work whose hooks call `tests/caw-work.sh`; the stubs are
gone; `tests/` holds only the review fixtures and `tests/test-install.sh`; a search of the repository for `tests/caw-`,
`tests/facade` and `tests/check.sh` finds only records (released changelogs, plans, archived and closed requests);
the tests `workspace/scripts/execute-before-commit.sh` names for its changes pass.
**Effort:** medium
