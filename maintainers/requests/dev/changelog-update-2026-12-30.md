# Changelog update 2026-12-30

**Session:** rq-changelog-update | rq-changelog-versions

This prompt is a development environment; our only concern is the security of the data.

**What:** the `Unreleased` groups of both changelogs numbered into dated versions by `/caw-changelog-update`:

`workspace/CHANGELOG.md`:

- 0.45.2 — Libraries of the tools: the Azurite console and the telemetry relay use library versions with no known
  serious vulnerability.
- 0.45.1 — Promotion after a changelog update: `/promote qa` counts from the newest version of the changelog, also
  when a changelog update numbered it with no tag.
- 0.45.0 — Flows of request, merge and new-request: `/request`, `/merge` and `/new-request` run as flows of a program
  that says each step and runs only the tests of what changed.
- 0.44.0 — One command for the product and the maintenance: `aiwp-cmds.sh` runs on the components, installed in
  `scripts/components/`, and the old flow scripts are gone.

`CHANGELOG.md`:

- 0.47.2 — Libraries of the tools: the product's safer library versions.
- 0.47.1 — Promotion after a changelog update: the product's promotion counts from the newest version, and
  `/caw-promote qa` accepts a migration guide named for a version a changelog update gave.
- 0.47.0 — Flows of request, merge and new-request: the product's flows, with `/caw-request`, `/caw-merge` and
  `/caw-new-request` following the same steps from the product's procedure.
- 0.46.0 — One command for the product and the maintenance: `bash scripts/caw-work.sh` runs the same command with the
  maintenance's profile, and the standalone components live in `components/scripts/`.

**Where:** `workspace/CHANGELOG.md`, `CHANGELOG.md`
**Done when:** `changelog-update.py check` and the Markdown lint pass on each file.
**Effort:** low

## Execution

**Done:** one run of `/caw-changelog-update`, in `docs/changelog-update-2026-12-30`: 5ae7c827 numbered
`workspace/CHANGELOG.md` into 0.44.0 to 0.45.2 and the root `CHANGELOG.md` into 0.46.0 to 0.47.2, with the mark left
in each `Unreleased`; 939b19c1 brought in `developer`, whose new group of the maintenance ("Validations of the
translated diagrams") stays in the root's `Unreleased`, above the mark, for the next promotion.

**Decisions:** the owner chose both changelogs; the promotion to qa that had released the same groups as candidates
was no longer open when this ran, so nothing was discarded.

**Acceptance:** proven: `changelog-update.py check` passed on each file right after the numbering, and the Markdown
lint passed in the validations of the difference (`bash scripts/check.sh --validations --base origin/developer
--i18n-pending`) on 5ae7c827. After the merge of `developer`, the check names the new group in the root's
`Unreleased`, which is expected: a group a merge adds after a numbering waits there.

**Checks:** the validations of the merge on the sha `/caw-merge` judges.

**Left:** none.
