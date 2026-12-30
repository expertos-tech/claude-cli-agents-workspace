# The validations read a diagram outside the product

**Session:** rq-validations-copy-readable

This prompt is a development environment; our only concern is the security of the data.

**What:** the owner's `/caw-promote qa` stopped at the proof of its version commit: the validations against `qa`
failed on `mermaid` for the two translations of `workspace/docs/overview.md`, saying each file did not exist. The
lint of the changed files outside `workspace/` (`scripts/check.sh`, "outside") copies them into a folder that `mktemp
-d` closes to its owner, and the image of Mermaid runs as its own user, so it could not open them. The translations
of that cycle were the first diagrams outside the product. The copy must be readable by the image, and the test of
the validations must hold it.
**Where:** `scripts/check.sh`, `scripts/tests/test-check.sh`, the root `CHANGELOG.md`.
**Done when:** `bash scripts/tests/test-check.sh` passes and its `test_validations_call_no_suite` fails without the
fix; the real validations, with no stub, pass on the 100 translations of the promotion in a throwaway copy.
**Effort:** low

## Execution

**Done:** one stage, in `fix/validations-copy-readable`: 8553fcc0 (the copy of the outside lint opened to every
user, `chmod 755` after `mktemp -d`; the stub of `validate.sh` in the test logs whether the copy is open, and
`test_validations_call_no_suite` requires it) and e8868b83 (the changelog entry and this request).

**Decisions:** the owner's `/caw-promote qa`, stopped by this defect, and `/caw-merge`. The copy holds only the
changed files of the repository, under the git-ignored `workspace/tmp/`, removed after the run: opening it to read
exposes nothing a clone does not already hold.

**Acceptance:** the test fails without the fix (`test_validations_call_no_suite`, `failed: 1 checks`) and passes with
it (`ok: 9 tests`); the real validations, with no stub, passed on the 100 translations of the promotion in a throwaway
copy (`PASS mermaid`, `PASS outside (100 file(s))`); with the folder in mode 700 the image of Mermaid failed on both
diagrams, in 755 it read them.

**Checks:** at this merge (level 3): `bash scripts/tests/test-check.sh`; shellcheck of the project's image on both
changed scripts; the validations of the merge, `bash scripts/check.sh --merge --base origin/developer --i18n-pending`,
below this block's commit.

**Warnings:** none.

**Left:** `/caw-promote qa` again, with the translations kept in `.work/notes/`.
