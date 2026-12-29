# The proof of a branch: one final run of the tests of everything it changed

**Session:** rq-branch-proof | rq-final-proof

This prompt is a development environment; our only concern is the security of the data.

**What:** The proof of an area at the end of a branch is one final run of the tests of everything the branch changed
(the scenarios and tests that exercise each changed command or function, joined across all its commits), recorded
once, instead of the whole suite of the area; while working, the tests of the difference still run alone. The owner,
at the merge of `operation-end-fixes` (pt-BR, verbatim): "suite inteira tá estranho só, o certo seria: todas as
alterações da branch em um teste único final".
**Where:** `workspace/rules/quality.md` "Tests" and "Test levels" (the product first), `scripts/proofs.json`,
`scripts/proofs.py`, `scripts/check.sh`, `.claude/rules/process.md` steps 4 and 5, `.claude/rules/git.md` "Proofs".
**Done when:** each agent still tests what it changed, the tests of its difference, recorded; a branch that changes only the transition commits of `scripts/caw-work.sh` passes the check of its proofs
with one recorded run of the scenarios of the commands it touched, not the 90 of `tests/test-caw-work.sh`; a run that
leaves out a changed command does not count; the rules say the same in the product and the maintenance.
**Effort:** high
