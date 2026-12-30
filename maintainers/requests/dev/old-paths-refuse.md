# The old paths of the maintenance's scripts refuse

**Session:** rq-old-paths-refuse | rq-stubs-refuse

This prompt is a development environment; our only concern is the security of the data.

**What:** the stubs left at `tests/` when the maintenance's scripts moved to `scripts/` (`tests/caw-work.sh`,
`tests/caw-guard.sh`, `tests/facade/git` and the six Python root hooks `tests/caw-*.py`) no longer run their new
counterpart: each one, whatever its arguments and input, holds no other code, prints
`Scripts moved: read the project rules again in full.` on stderr and exits 2. A session started before the move is
refused at every prompt and tool until it restarts and reads the rules again; a work clone opened before it is refused
at every commit and push until `bash scripts/caw-work.sh open <branch> --resume` writes its new hooks. The tests of the
stubs, the changelog entry and the request `remove-tests-stubs` say so (the owner's decision of 2026-12-29: the message
in English, applied now).
**Where:** the nine stubs, `scripts/tests/test-caw-entry.sh`, `scripts/tests/test-caw-guard.sh`, `scripts/check.sh`,
`scripts/proofs.json`, `CHANGELOG.md`,
`maintainers/requests/to-do/remove-tests-stubs.md`.
**Done when:** each stub run with any arguments exits 2 with that one line on stderr and nothing on stdout; the tests
`workspace/scripts/execute-before-commit.sh` names for its changes pass.
**Effort:** medium

## Execution

**Done:** one stage, in `fix/old-paths-refuse`: 80e1145f (the stubs `tests/caw-work.sh`, `tests/caw-guard.sh`,
`tests/facade/git` and five of the six Python root hooks refuse; their tests; the texts of `scripts/check.sh`,
`scripts/proofs.json`, the root `CHANGELOG.md` and the request `remove-tests-stubs`) and d56ab5ea (the order hook's
stub `tests/caw-order.py`, committed by the owner: the root guard refuses a session's line that names it).

**Decisions:** the owner's of 2026-12-29: the change made in a work clone and merged by `/caw-merge` (a direct commit
on `developer` is a hard rule), the message in English, applied now.

**Acceptance:** each stub run with arguments and stdin exits 2 with the one line on stderr and nothing on stdout:
proven by `scripts/tests/test-caw-entry.sh` `test_old_path_refuses` (the three hook commands of an older clone and
four others) and `scripts/tests/test-caw-guard.sh` `test_old_paths_refuse` (the hook command, git through the old
facade folder with nothing moved, the six Python hooks through `run-cached.py` with no order recorded).

**Checks:** those two tests by name, at the stage and at this merge (level 3); the lint of the changed files; the
validations of the merge, `bash scripts/check.sh --merge --base origin/developer --i18n-pending`, below this block's
commit.

**Review of the merge:** qa (claude-opus-5-5, high) and reviewer (claude-opus-5-5, medium): no BLOCKER, the reviewer
APPROVED. Fixed in 6e9890c7, after `developer` was merged in (40a60457, no conflict): the facade's skip of the old
folder, whose only check went with the old test, proven again in `test_old_paths_refuse` (the real git runs once with
the old folder behind the new one); two comments that still said the stub runs the facade; the index summary of
`remove-tests-stubs` naming nine stubs. `test_old_paths_refuse` passed again by name.

**Warnings:** none.

**Left:** a session started before `aiwp-cmds-switch` stops until it restarts; a work clone opened before it is
refused until `bash scripts/caw-work.sh open <branch> --resume`; the stubs themselves go with `remove-tests-stubs`.
