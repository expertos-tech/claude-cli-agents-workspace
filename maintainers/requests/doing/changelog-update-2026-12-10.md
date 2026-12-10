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
