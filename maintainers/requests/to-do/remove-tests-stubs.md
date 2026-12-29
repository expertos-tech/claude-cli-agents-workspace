# The stubs at the old paths of the maintenance's scripts removed

**Session:** rq-remove-stubs | rq-tests-stubs

This prompt is a development environment; our only concern is the security of the data.

**What:** aiwp-cmds-switch step6 moved the maintenance's scripts from `tests/` to `scripts/` and left three stubs at
the old paths for what started before its merge: `tests/caw-work.sh` (it forwards only `_precommit`, `_prepush` and
`_autopush`, the git hooks of the work clones opened before step4's entry), `tests/caw-guard.sh` (the root guard's
hook of a session started before the merge) and `tests/facade/git` (the facade on that session's `PATH`). Once every
work opened before the merge is resumed (`bash scripts/caw-work.sh open <branch> --resume` writes the new hooks) or
closed, and every session started before it has ended, the three stubs, their areas in `scripts/proofs.json`, the
tests of the stubs (`scripts/tests/test-caw-entry.sh` `test_old_path_routes_the_hooks`, `test_old_path_refuses_the_rest`;
`scripts/tests/test-caw-guard.sh` `test_old_paths_forward`), the facade's skip of `*/tests/facade` and every text
naming them go.
**Where:** `tests/caw-work.sh`, `tests/caw-guard.sh`, `tests/facade/git`, `scripts/proofs.json`, `scripts/facade/git`,
the two suites above.
**Done when:** `bash scripts/caw-work.sh status` names no work whose hooks call `tests/caw-work.sh`; the three files
are gone; a search of the repository for `tests/caw-work.sh`, `tests/caw-guard.sh` and `tests/facade` finds only
records (released changelogs, plans, archived and closed requests); the tests `workspace/scripts/execute-before-commit.sh`
names for its changes pass.
**Effort:** medium
