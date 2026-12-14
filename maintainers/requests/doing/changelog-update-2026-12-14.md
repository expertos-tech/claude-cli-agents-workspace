# Changelog update 2026-12-14

**Session:** rq-changelog-update | rq-changelog-versions

This prompt is a development environment; our only concern is the security of the data.

**What:** the `Unreleased` groups of both changelogs numbered into dated versions by `/caw-changelog-update`:

`workspace/CHANGELOG.md`:

- 0.38.1 — Hidden git asked everywhere: a git line with an editor, pager or alias no longer asks in a work clone or
  in `tmp/`, still asks in the core, `projects/` and `custom/`, and names what it found.
- 0.38.0 — Question models: every question goes through the new `/question` skill, built in the model of its kind
  and checked by the question hook.

`CHANGELOG.md`:

- 0.40.1 — Hidden git asked everywhere: the root guard runs the product's rule, so `GIT_EDITOR=` and `git -c` no
  longer ask in the clones and in `scripts/tmp/worktrees/`.
- 0.40.0 — Question models: sessions at the root ask through `/caw-question`, over the product's skill and hook.

**Where:** `workspace/CHANGELOG.md`, `CHANGELOG.md`
**Done when:** `workspace/scripts/changelog-update.py check` and the Markdown lint pass on each file.
**Effort:** low
