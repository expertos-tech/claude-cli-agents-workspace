# `/changelog-update`: the Unreleased backlog numbered into dated versions

**Session:** rq-changelog-update | rq-backlog-numbered

This prompt is a development environment; our only concern is the security of the data.

## 1. Objective

A skill numbers the groups of `## [Unreleased]` of a changelog into dated version sections, in the normal flow: no
promotion, no tag. It opens a work clone, numbers the backlog, records a request in `doing` with the
versions it included, validates the file and ends offering `/merge`. No flow rule changes: one line in each docs
rule names the skill's exception (BR-12). It does by command what was done by hand on
2026-12-10 (commit `7c34d0d`). Built in the product (`/changelog-update`), with the maintenance's
`/caw-changelog-update [product|maintainer]` as a layer over it. Plan: `changelog-update`.

## 3. Business rules

- BR-1: The first line of the skill's body is this mandatory rule: "**MANDATORY, AUTHORIZED BY THE PERSON:** while it
  runs, this skill writes released version sections by hand: it numbers the groups of `## [Unreleased]` and dates
  them, which `rules/docs.md` "CHANGELOG.md" otherwise leaves to the flow's scripts at a promotion. That exception
  covers only the numbering of the backlog and ends with the skill; every other rule holds, and nothing is promoted,
  tagged or published."
- BR-2: Which changelog. The product: `/changelog-update [<project>... | custom]`; with no argument, one checkbox
  question listing the changelogs whose `Unreleased` holds a group (`custom/` and each repository of `projects/`).
  The maintenance: `product` is `workspace/CHANGELOG.md`, `maintainer` is the root `CHANGELOG.md`; with no argument,
  one `AskUserQuestion` in the decision format with `Both (Recommended)`, `Product` and `Maintainer`.
- BR-3: The skill works in a work clone on the branch `docs/changelog-update-<yyyy-mm-dd>` (`-2`, `-3` when taken),
  never in a checkout; one clone per repository it numbers.
- BR-4: The numbering. The base is the newest numbered section of the file (`## [X.Y.Z] - <date>`). The groups are
  taken from the oldest (the bottom one) to the newest: a `(minor)` group becomes `X.(Y+1).0`, a `(patch)` group
  `X.Y.(Z+1)`. The major never changes (before 1.0 never; after it only on the person's explicit request). Each
  changelog has its own series: the numbers of one never follow the other's.
- BR-5: The section. Each group becomes `## [X.Y.Z] - <yyyy-mm-dd>`, the date the day its first entry entered the base
  branch (`git log --first-parent`, the commit that wrote it), never earlier than the date of the version below it;
  the group's title in bold right below; its categories from `####` to `###`; the text of every entry unchanged.
  `## [Unreleased]` stays on top.
- BR-6: After the numbering, `## [Unreleased]` holds one group, `### Changelog update (patch)` with `#### Changed` and
  the one entry `- Changelog last version updated to: X.Y.Z.`, the newest version the skill wrote, so `/promote qa`
  keeps its work as today. A group of that title left by an earlier run is replaced, never numbered.
- BR-7: The request. The skill writes `changelog-update-<yyyy-mm-dd>` (`-2`, `-3` when taken) in the short form: its
  **What** lists each version it included, one line each, `X.Y.Z — <title>: <one direct sentence of what it brings>`;
  for two changelogs, one list per file. It reaches `doing` through the index's own transitions (`to-do → doing`), with
  no change to `scripts/index.py`. The product: the skill works the numbering out first (`changelog-update.py number`
  on the file as it is, read only), writes the request with that list in `custom/requests/to-do/`, records it ready
  (`index add request <name> ready=true`, no `after` or `notWith`, so `index eligible` passes), then opens the clone
  with `bash scripts/aiwp-cmds.sh open ... --request <name>`, which commits it in `custom/` and moves it to `doing`, as
  `/request` does, and writes the numbered file there. The maintenance: `index add request <name>` then
  `index move request:<name> doing` in the clone, in one commit with the numbered changelogs; `bash tests/caw-work.sh start` and the eligibility of `index next` are
  waived for it, since the skill is its execution. `/merge` takes it to `dev` with its Execution block, like any
  request; the clone records no request, so the merge names it (`merged <work> --request <name>`; the product's
  `merged <work>/<clone> --request <name>`).
- BR-8: `/merge` of a `docs/changelog-update-*` branch writes no changelog entry (its step 2 is skipped): the skill
  wrote the entry of BR-6 itself. The same in the maintenance: `/caw-merge` writes no entry in either changelog for
  that branch. Numbering one changelog never changes the other: with `product` alone, the root's groups stay in its
  `Unreleased`, numbered by its own run or its promotion.
- BR-9: The validation, before the commit: the versions in sequence with no gap or repeat, the major equal to the
  base's, the dates never going back, `Unreleased` holding only the group of BR-6, each section with its title and
  known categories, no entry lost or duplicated (counted before and after), and the Markdown lint. A failure commits
  nothing and names the file and the line.
- BR-10: A small script of the product does the numbering and the check:
  `python3 -I scripts/changelog-update.py number|check --repo <path> <changelog>`, separate from
  `scripts/flow-version.py`. It never promotes, tags or decides the size of a group (the `(minor|patch)` `/merge`
  wrote). The repository and the file are its inputs, never inferred from where it lives. The maintenance runs the
  same script.
- BR-11: The skill ends with its closing lines and `➜ Next: /merge` from the clone (`/caw-merge` in the maintenance).
  An `Unreleased` with no group to number: nothing opened, written or committed, and it says so.
- BR-12: `workspace/rules/docs.md` "CHANGELOG.md" and `.claude/rules/docs.md` "Changelogs" each gain one line naming
  this skill's exception, so no rule contradicts it.

## 4. Acceptance criteria

- AC-1: Given a changelog whose newest section is `0.29.1` and whose `Unreleased` holds, oldest first, a minor, a patch
  and a patch group, when `changelog-update.py number` runs, then the file holds `0.30.0`, `0.30.1` and `0.30.2`, newest
  on top, each with its date and bold title, categories as `###`, entries unchanged, and `Unreleased` holds only
  `Changelog last version updated to: 0.30.2.`
- AC-2: Given that file, when `check` runs, then exit 0; given a gap, a repeated version, a changed major, a date going
  back or a lost entry, then exit 1 with the line.
- AC-3: Given an `Unreleased` that already holds the group of BR-6 and two new groups, when it runs, then only the two
  new groups are numbered and the group of BR-6 names the new newest version.
- AC-4: Given an `Unreleased` with no group, when the skill runs, then no clone is opened and nothing is committed.
- AC-5: Given the maintenance and no argument, when `/caw-changelog-update` runs, then it asks Both, Product or
  Maintainer; with Both, both files are numbered, each in its own series, and one request in `doing` lists the versions
  of each.
- AC-6: Given the clone of the skill, when `/merge` runs, then the request moves from `doing` to `dev` and no changelog
  entry is written.

## 7. Out of scope

- Any change to `/promote`, `/bugfix`, `scripts/flow-version.py` or `scripts/aiwp.sh`.
- The size of a group and the text of its entries.
- Tags and publications.

## 11. Steps and effort

### step1: the product: the script, the skill, the rule

Why: the product first; the maintenance only maps it. Covers: BR-1 to BR-12 (the product's part), AC-1 to AC-4, AC-6.
Proofs: `bash tests/check.sh --part product --base origin/developer --i18n-pending`.

### step2: the maintenance's layer

Why: the maintenance runs the product's skill and script with its two changelogs. Covers: BR-2, BR-7, BR-8, BR-12
(the maintenance's part: `/caw-changelog-update`, the skip in `/caw-merge`, the line in `.claude/rules/docs.md`), AC-5. Proofs: `bash tests/test-caw-session-index.sh`.

## Assumed decisions

- Open: the session of the skill. Decided: it renames nothing; the session keeps its name. Reason: it is a short
  operation that a person runs between requests.
- Open: the tests of the script. Decided: scenario tests in `workspace/scripts/tests/test_changelog_update.py` on
  temporary repositories built by the test. Reason: the dates come from git history.
