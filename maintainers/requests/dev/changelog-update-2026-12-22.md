# Changelog update 2026-12-22

**Session:** rq-changelog-update | rq-changelog-versions

This prompt is a development environment; our only concern is the security of the data.

**What:** the `Unreleased` groups numbered into dated versions by `/caw-changelog-update`:

`workspace/CHANGELOG.md`:

- 0.40.0 — Session names: each workspace gets a short tag that starts its session names, and a session started from
  free text is named by a functional summary of the work.
- 0.39.1 — Git flow: the cycle close after a first production keeps on `developer` the code its join holds.
- 0.39.0 — Bugfix flow: one typed `/bugfix --merge` publishes a fix, takes it down to `developer` and closes it, and a
  fix publishes the next patch of its branch.
- 0.38.2 — Tests of a change: every test of a work, a merge and a fix runs only what `execute-before-commit.sh` names.

`CHANGELOG.md`:

- 0.42.0 — Session names: the product's tagged and summarized session names, and the `caw-rq-`, `caw-fix-`,
  `caw-plan-` and `caw-new-rq-` names of the maintenance's sessions.
- 0.41.1 — Git flow: the product's cycle close fix, and the flow rehearsal proving the whole git flow step by step in
  one lab.
- 0.41.0 — Bugfix flow: the product's `/bugfix --merge`, and `/caw-bugfix --merge` running it with both tag series.
- 0.40.2 — Tests of a change: each stage of `/caw-request` and each `/caw-merge` test only what
  `execute-before-commit.sh` names.

**Where:** `workspace/CHANGELOG.md`, `CHANGELOG.md`
**Done when:** `workspace/scripts/changelog-update.py check` and the Markdown lint pass on each file.
**Effort:** low

## Execution — 2026-12-22, merged into developer

- Done: `9c87a0ff` docs(changelog): `workspace/CHANGELOG.md` numbered from 0.38.2 to 0.40.0 and the root
  `CHANGELOG.md` from 0.40.2 to 0.42.0, by `/caw-changelog-update` with no argument, both files chosen by the owner;
  the versions written are those the read-only preview at `origin/developer` gave. `origin/developer` had nothing new
  at the merge.
- Decisions taken while running: none.
- Done when: proven. `changelog-update.py check --ref origin/developer` passed on both files (`ok`, 4 versions each),
  and the Markdown lint of `workspace/CHANGELOG.md` passed (`validate.sh --only markdown`), each recorded at level 3;
  the root files are linted by the validations of `/caw-merge`
  (`bash tests/check.sh --merge --base origin/developer --i18n-pending`), which passed on the numbering commit
  before this block (`--validations`, 66 translations pending, the terms scan skipped with no terms list).
- Warnings: none.
- Left: nothing.
