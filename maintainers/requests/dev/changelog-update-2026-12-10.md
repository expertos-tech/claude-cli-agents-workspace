# Changelog update 2026-12-10

**Session:** rq-changelog-update | rq-changelog-versions

This prompt is a development environment; our only concern is the security of the data.

**What:** the `Unreleased` groups numbered into dated versions by `/caw-changelog-update`:

`workspace/CHANGELOG.md`:

- 0.30.0 — Changelog backlog numbered without a promotion: `/changelog-update` turns the groups waiting in a
  changelog's `Unreleased` into dated versions, with no promotion or tag.
- 0.29.2 — Version of an installation from `developer`: an installation from `developer` shows the newest version of
  the changelog instead of the last tag.

`CHANGELOG.md`:

- 0.32.0 — Changelog backlog numbered without a promotion: the product's `/changelog-update` and the maintenance's
  `/caw-changelog-update` number a changelog's backlog into dated versions, each series apart.
- 0.31.2 — Version of an installation from `developer`: an installation from `developer` shows the changelog's newest
  version, and Getting started says how to follow `developer`.

**Where:** `workspace/CHANGELOG.md`, `CHANGELOG.md`
**Done when:** `workspace/scripts/changelog-update.py check` and the Markdown lint pass on each file.
**Effort:** low

## Execution — 2026-12-10, merged into developer

- Done: `07923b7` docs(changelog): `workspace/CHANGELOG.md` numbered from 0.29.2 to 0.30.0 and the root `CHANGELOG.md`
  from 0.31.2 to 0.32.0, by `/caw-changelog-update` with no argument, both files chosen by the owner; the versions
  written are those the read-only preview at `origin/developer` gave.
- Decisions taken while running: none beyond the owner's choice of both files.
- Done when: proven. `changelog-update.py check` passed on both files (`ok`, 2 versions each), and
  `bash tests/check.sh --validations --base origin/developer --i18n-pending` passed in the clone before the commit
  (the Markdown lint included); the validations of the merge in phase 1.
- Warnings: none.
- Left: nothing.
