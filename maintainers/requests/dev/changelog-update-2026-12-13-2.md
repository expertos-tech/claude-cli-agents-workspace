# Changelog update 2026-12-13

**Session:** rq-changelog-update | rq-changelog-versions

This prompt is a development environment; our only concern is the security of the data.

**What:** the `Unreleased` groups numbered into dated versions by `/caw-changelog-update`:

`workspace/CHANGELOG.md`:

- 0.37.0 — Tests of what changed: `scripts/execute-before-commit.sh` says what to test before every test run and
  commit, only what the diff holds, and `/request` and `/merge` test only what it names.
- 0.36.0 — One merge for every work: one `/merge` takes every ready work of the session, each brought to green by its
  own subagent, and `/normalize-projects` takes several projects in one run.

`CHANGELOG.md`:

- 0.39.0 — Tests of what changed: the product's tests of what changed, and `/caw-request` and `/caw-merge` running the
  same script, with the area proofs as tools the owner asks for.
- 0.38.1 — Standalone scripts: `scripts/`, a separate product of standalone scripts the maintenance runs by path.
- 0.38.0 — One merge for every work: the product's one `/merge`, and `/caw-merge` taking every ready clone of the
  session and pushing `developer` once, at the end.

**Where:** `workspace/CHANGELOG.md`, `CHANGELOG.md`
**Done when:** `workspace/scripts/changelog-update.py check` and the Markdown lint pass on each file.
**Effort:** low

## Execution — 2026-12-13, merged into developer

- Done: `7f18e3e` docs(changelog): `workspace/CHANGELOG.md` numbered from 0.36.0 to 0.37.0 and the root `CHANGELOG.md`
  from 0.38.0 to 0.39.0, by `/caw-changelog-update` with no argument, both files chosen by the owner; the versions
  written are those the read-only preview at `origin/developer` gave. `origin/developer` had nothing new at the merge.
- Decisions taken while running: the request took the suffix `-2`, since `changelog-update-2026-12-13` was in the
  index already.
- Done when: proven. `changelog-update.py check --ref origin/developer` passed on both files (`ok`, 2 and 3 versions),
  and the Markdown lint of `workspace/CHANGELOG.md` passed (`validate.sh --only markdown`); the root files are linted
  by the validations of `/caw-merge` (`bash tests/check.sh --merge --base origin/developer --i18n-pending`).
- Warnings: none.
- Left: nothing.
