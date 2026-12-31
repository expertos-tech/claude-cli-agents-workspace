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
