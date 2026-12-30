# Changelog update 2026-12-27

**Session:** rq-changelog-update | rq-changelog-versions

This prompt is a development environment; our only concern is the security of the data.

**What:** the `Unreleased` groups numbered into dated versions by `/caw-changelog-update`.

`workspace/CHANGELOG.md`:

- 0.43.0 — One repository per type for POCs and tools: POCs and tools in one repository per type, a tag per item at
  the promotion, `aiwp update` and `/import-workspace` brought to it.
- 0.42.0 — Index moves in work branches: every move of the index in a clone of `custom/`, requests running on a work
  branch counted as in progress, index conflicts resolved at the merge.
- 0.41.0 — Tests of a change: the product gate runs its suites in parallel, a test whose clone changed is no proof,
  and one request can be measured inside a session.

`CHANGELOG.md`:

- 0.45.0 — One repository per type for POCs and tools: the product's one repository per type, with its promotion,
  update and import.
- 0.44.0 — Index moves in work branches: the product's moves of the index in work branches, and nothing committed at
  the root of the maintenance any more.
- 0.43.0 — Tests of a change: the product's parallel gate, and the scenarios of `tests/test-caw-work.sh` run in
  parallel.

**Where:** `workspace/CHANGELOG.md`, `CHANGELOG.md`
**Done when:** `workspace/scripts/changelog-update.py check` and the Markdown lint pass on each file.
**Effort:** low

## Execution

- Done: `a78fcc89` numbered the `Unreleased` of `workspace/CHANGELOG.md` into 0.41.0 to 0.43.0 and of `CHANGELOG.md`
  into 0.43.0 to 0.45.0, with `workspace/scripts/changelog-update.py number --write`; each `Unreleased` keeps only the
  mark group `Changelog update`.
- Decisions: the owner chose both files.
- Deviations: none.
- Done when: `changelog-update.py check --ref origin/developer` passed on each file, recorded at level 3 on `ef392d3a`.
  Its first run at the merge, with no `--ref`, compared the numbered file with itself and failed, so it proves nothing.
  The Markdown lint passed in the validations of `/caw-merge`, on `ef392d3a`; they run again after this block.
- Warnings: none.
- Left: nothing.
