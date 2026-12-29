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
