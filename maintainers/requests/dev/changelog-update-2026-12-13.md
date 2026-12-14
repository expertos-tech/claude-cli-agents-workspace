# Changelog update 2026-12-13

**Session:** rq-changelog-update | rq-changelog-versions

This prompt is a development environment; our only concern is the security of the data.

**What:** the `Unreleased` groups numbered into dated versions by `/caw-changelog-update`:

`workspace/CHANGELOG.md`:

- 0.35.0 — Requests in steps: a request with several steps reaches `developer` only after its last step, each step
  started from the current `developer`, reviewed on what no review saw and summarized for the next, with new `step`
  commands and the repair of a request merged with steps left.
- 0.34.0 — Migration records of a fix: `/bugfix` records how each correction of a fix applies to the branch below and
  follows that guide on the way down.
- 0.33.0 — Request order: `/request` asks, instead of refusing, to start a request held only by its order or by a
  request it must not run with, and records the decision.
- 0.32.0 — Container stacks folder: the container stacks move to `custom/my-dockers/`, and `aiwp docker-fix` records
  the request that moves them with their data.
- 0.31.1 — Session names: `/request <text>` names the session `rq-<words>` from the words of the text.
- 0.31.0 — Telemetry relay: the relay forwards over plain `http://` to listed local networks and installs on macOS.

`CHANGELOG.md`:

- 0.37.0 — Requests in steps: the product's steps, and `/caw-request` running them through
  `bash tests/caw-work.sh step start|done|range` with the repair as a transition commit.
- 0.36.0 — Migration records of a fix: the product's migration records, and `/caw-bugfix` keeping them in `migration/`
  at the root.
- 0.35.0 — Request order: the product's start anyway, and `/caw-request` asking the same through
  `bash tests/caw-work.sh start <name> --start-anyway`.
- 0.34.0 — Container stacks folder: the product's `custom/my-dockers/`, checked by the test installation.
- 0.33.1 — Session names: `/request <text>` and `/caw-request <text>` name the session from the words of the text.
- 0.33.0 — Telemetry relay: the product's plain `http://` to local networks and macOS installation of the relay.

**Where:** `workspace/CHANGELOG.md`, `CHANGELOG.md`
**Done when:** `workspace/scripts/changelog-update.py check` and the Markdown lint pass on each file.
**Effort:** low

## Execution — 2026-12-13, merged into developer

- Done: `0af8298` docs(changelog): `workspace/CHANGELOG.md` numbered from 0.31.0 to 0.35.0 and the root `CHANGELOG.md`
  from 0.33.0 to 0.37.0, by `/caw-changelog-update` with no argument, both files chosen by the owner; the versions
  written are those the read-only preview at `origin/developer` gave. `dfc8c06` merged `origin/developer`, which had
  taken the group `One merge for every work (minor)` after the numbering.
- Decisions taken while running: the conflict of that merge resolved by keeping the new group in `Unreleased`, on
  top of the mark `Changelog update (patch)`, unnumbered, as `workspace/rules/skills/changelog-update/SKILL.md` says
  of the groups merged after a run; the numbered sections are unchanged and the new group is identical to
  `origin/developer`'s.
- Done when: proven. `changelog-update.py check` passed on both files before the commit (`ok`, 6 versions each), and
  `bash tests/check.sh --validations --base origin/developer --i18n-pending` passed in the clone before the commit
  (the Markdown lint included). After the merge of `origin/developer`, the same check reports that group still in
  `Unreleased`, the expected state; the validations of the merge in phase 1.
- Warnings: none.
- Left: the group `One merge for every work` waits in `Unreleased` for the next promotion or changelog update.
