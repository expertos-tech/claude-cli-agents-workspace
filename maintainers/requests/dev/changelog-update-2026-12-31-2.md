# Changelog update 2026-12-31 (2)

**Session:** rq-changelog-update | rq-changelog-versions

This prompt is a development environment; our only concern is the security of the data.

**What:** the `Unreleased` groups of both changelogs numbered into dated versions by `/caw-changelog-update`:

`workspace/CHANGELOG.md`:

- 0.49.1 — A file left loose no longer holds a flow: a file not committed no longer holds a step of `/request` or the
  start of `/merge`, and a request resumed with a file open in `custom/` takes the right step.
- 0.49.0 — The errors put in the code during development: each step of `/request` puts small errors in the code it
  changed and asks for an answer to each one no test saw, kept per file for `/merge`.

`CHANGELOG.md`:

- 0.51.1 — A file left loose no longer holds a flow: the product's flows go on past a file left not committed.
- 0.51.0 — The errors put in the code during development: the product's errors put in the code at each step, and
  `/caw-request` reading the tests instead.

**Where:** `workspace/CHANGELOG.md`, `CHANGELOG.md`
**Done when:** `workspace/scripts/changelog-update.py check` and the Markdown lint pass on each file.
**Effort:** low

## Execution

**Done:** 3f73f823 numbered the `Unreleased` of both changelogs with `workspace/scripts/changelog-update.py number`:
`workspace/CHANGELOG.md` from 0.48.0 to 0.49.0 and 0.49.1; the root `CHANGELOG.md` from 0.50.0 to 0.51.0 and 0.51.1,
each dated 2026-12-31, each `Unreleased` left with the script's mark (`Changelog update`). Nothing promoted, tagged or
published.

**Decisions:** the owner chose both changelogs; asked to promote to `qa` before this merge, the owner chose to merge
the numbering first.

**Acceptance:** `changelog-update.py check` passed on both files (the versions in sequence from the base, the dates, no
entry lost or duplicated, the older sections unchanged, the mark), in the clone before the commit and at the merge
against `origin/developer`; the Markdown lint by the validations of the merge.

**Checks:** `changelog-update.py check --ref origin/developer` on each file, recorded at level 3 by `/caw-merge`; the
validations of the merge (`scripts/check.sh --merge --base origin/developer --i18n-pending`) on the sha `/caw-merge`
judges.

**Left:** nothing.
