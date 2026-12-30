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
