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
