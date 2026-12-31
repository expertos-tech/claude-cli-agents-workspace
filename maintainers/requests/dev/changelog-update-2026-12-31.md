# Changelog update 2026-12-31

**Session:** rq-changelog-update | rq-changelog-versions

This prompt is a development environment; our only concern is the security of the data.

**What:** the `Unreleased` groups of both changelogs numbered into dated versions by `/caw-changelog-update`:

`workspace/CHANGELOG.md`:

- 0.48.0 — Ways back in the flow of /request and /merge: a wrong answer to a step of `/request` or `/merge` is
  corrected in the flow itself, a barred test no longer holds those waiting for it, and several lines go in one value.
- 0.47.0 — The GitHub release of a production: `/promote main` creates the GitHub release of the tags it published,
  and `/request` delivers and reads back what it was asked to publish.
- 0.46.0 — Fixes inside a promotion: a defect a promotion finds before publishing is fixed inside it, in the same
  version.

`CHANGELOG.md`:

- 0.50.0 — Ways back in the flow of /request and /merge: the product's flows give every wrong answer a way back.
- 0.49.0 — The GitHub release of a production: the product's GitHub release and deliveries, and `/caw-promote main`
  releasing only the product version.
- 0.48.0 — Fixes inside a promotion: a defect a promotion finds is fixed inside it, in the product and in
  `/caw-promote`.

**Where:** `workspace/CHANGELOG.md`, `CHANGELOG.md`
**Done when:** `workspace/scripts/changelog-update.py check` and the Markdown lint pass on each file.
**Effort:** low

## Execution

**Done:** f08b8995 numbered the `Unreleased` of both changelogs with `workspace/scripts/changelog-update.py number`:
`workspace/CHANGELOG.md` from 0.45.7 to 0.46.0, 0.47.0 and 0.48.0; the root `CHANGELOG.md` from 0.47.8 to 0.48.0,
0.49.0 and 0.50.0, each dated 2026-12-31, each `Unreleased` left with the script's mark (`Changelog update`). Nothing
promoted, tagged or published.

**Decisions:** the owner chose both changelogs.

**Acceptance:** `changelog-update.py check` passed on both files (the versions in sequence from the base, the dates,
no entry lost or duplicated, the older sections unchanged, the mark), in the clone before the commit and at the merge against `origin/developer`; the
Markdown lint by the validations of the merge.

**Checks:** `changelog-update.py check --ref origin/developer` on each file, recorded at level 3 by `/caw-merge` (run
first without `--ref`, after the commit, it compared the file with its own commit and found nothing numbered); the validations of the
merge (`scripts/check.sh --merge --base origin/developer --i18n-pending`) on the sha `/caw-merge` judges.

**Left:** nothing.
