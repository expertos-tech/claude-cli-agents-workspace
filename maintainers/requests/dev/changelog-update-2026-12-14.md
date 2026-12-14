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

## Execution

- One run of `/caw-changelog-update` (2026-12-14), by this session; no subagent. The owner chose both changelogs.
  Commit: `7843121` docs(changelog): number the Unreleased into versions.
- Built: `workspace/CHANGELOG.md` numbered from 0.37.0 into 0.38.0 (Question models, minor) and 0.38.1 (Hidden git
  asked everywhere, patch); the root `CHANGELOG.md` from 0.39.0 into 0.40.0 and 0.40.1, the same groups; each
  `Unreleased` holding only the mark of its newest version. The versions written equal those read at
  `origin/developer` before the clone opened.
- Deviations: none.
- Done when: `python3 -I workspace/scripts/changelog-update.py check` printed `ok (2 versions, 0.38.0 to 0.38.1)` and
  `ok (2 versions, 0.40.0 to 0.40.1)`; `bash tests/check.sh --validations --base origin/developer --i18n-pending`
  passed before the commit (changelogs, validate, outside, index: PASS; repo-terms SKIP, no terms list).
- Checks: `execute-before-commit.sh` with the base `origin/developer` named only documents, so no test ran; their lint
  is in the validations of `/caw-merge`, in its closing board.
- Warnings: none.
