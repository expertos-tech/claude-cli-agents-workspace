# Functional request: changelog version groups

**Session:** rq-changelog-version | rq-changelog-groups

This prompt is a development environment; our only concern is the security of the data.

A loose request of the owner, run with `/caw-request` on 2026-12-09 and written here by `/caw-merge`; its business rules
and acceptance criteria were written by an `architect` subagent from the owner's words.

## Requested

The owner's words (pt-BR, verbatim), typed with `/caw-request` on 2026-12-09:

> o change log tanto do produto quanto do workspace tá muito grande na mesma versão unreleased
> vamos primeiro dividir em grupos semelhantes de alteração, coisas grandes aumenta o minor, coisas menores o path.
>
> produto e mantenedor devem convergir, mas as alterações que são as mesmas para protudo e mantenedor devem:
>
> - produto: detalhes
> - mantenedor: apenas listar o que foi feito no produto, e citar as referencias caw-.
>   - detalhes no mantenedor apenas coisas que foram feitas exclusivamente nele
>
> analise e elabore

In English: both changelogs (the product's `workspace/CHANGELOG.md` and the repository's root `CHANGELOG.md`) hold
too much under one `## [Unreleased]`. First split it into groups of similar changes: big things raise the minor,
smaller ones the patch. The product and the maintainer converge; a change that is the same for both is detailed in
the product's changelog only, and the maintainer's lists what was done in the product, citing the `caw-` references;
the maintainer's details only what was done in the maintenance alone. Analyse and elaborate.

## 1. Objective

Both changelogs of this repository read as one huge `## [Unreleased]` (the root's about 560 lines, the product's
about 140 long lines) that the next promotion would publish as a single version. Split the work into groups of
similar changes, each group its own version: a big group raises the minor, a small one the patch. The two changelogs
converge on the same groups: a change made in both is detailed only in the product's `workspace/CHANGELOG.md`; the
root `CHANGELOG.md` lists what the product did and cites the maintenance's `caw-` counterparts, and details only what
the maintenance did alone. `/caw-merge`, `/caw-promote` and `/caw-bugfix` keep that shape from then on.

What the code does today, checked: `/caw-merge` writes both changelogs under one `## [Unreleased]` with Keep a
Changelog categories (`.claude/skills/caw-merge/SKILL.md` "The two changelogs"); the root repeats each product change
as a summary under `### Product`. `/caw-promote qa|main` (`tests/lib/flow.sh`) releases each changelog's whole
`Unreleased` as one version through the product's engine `workspace/scripts/flow-version.py`, whose bump comes from
the categories (anything but `Fixed`, `Security`, `Deprecated` is a minor; `Removed` or `BREAKING` at most a minor; a
major only with `--major`), and tags one `vX.Y.Z` and one `vmX.Y.Z` per publication. The record lines
`Product vX.Y.Z published in qa|released: ...` never raise the maintenance's version (`own_entries`). `aiwp update`
prints every `## [X.Y.Z]` section between the old and the new version (`workspace/scripts/aiwp.sh` `changelog`). The
only tag so far is `v0.1.0`; `workspace/migrations/0.2.0.md` is named for the version that brings the git flow.

## 3. Business rules

### Groups and their size

- BR-1: A group is the changes of one subject a reader looks for as one thing: one capability, flow, command family
  or tool (for example "Git flow", "Requests index", "Docker network guard", "telemetry-relay"). Its title names the
  subject, never a request, a date or a version. Several requests may feed one group; a change that fits a group
  already in `Unreleased` joins it, otherwise it opens a new group on top (newest first). Every entry of `Unreleased`
  belongs to exactly one group.
- BR-2: A group is `minor` (big) when it adds a capability someone uses (a command, skill, tool, hook, flow or script
  run by a person), changes how an existing one is used (a step, an output, a default, a rule to follow), or removes
  one; `patch` (small) otherwise: fixes, hardening with the same use, wording, documentation, tests, performance, an
  option that changes no default. A group with a `Removed` or `BREAKING` entry is at least `minor`, with the engine's
  note; a major only on the owner's explicit request (`--major`), as today, and then it is the first version of the
  publication. A group only grows: a `patch` group that receives a big change becomes `minor`.
- BR-3: The format of `Unreleased` in group mode, read by the engine: `## [Unreleased]`, then per group a heading
  `### <title> (minor)` or `### <title> (patch)`, and under it the Keep a Changelog categories as `#### Added`,
  `#### Changed`, `#### Removed`, `#### Fixed`, `#### Security`, `#### Deprecated` and the product's
  `#### After updating`. A `###` heading under `Unreleased` that does not end in `(minor)` or `(patch)` is a
  category (the current form, still valid for the projects of the product and for a fix clone); an `Unreleased`
  mixing both forms is refused by the engine with the reason.
- BR-4: `/caw-merge` writes each change into its group in both changelogs (BR-1 to BR-3), choosing the group and its
  size; it never writes a version number. A fix of something that entered the same `Unreleased` still adjusts the
  original entry inside its group, never a `Fixed` entry (`workspace/rules/docs.md`).

### Versions from groups

- BR-5: At `/caw-promote qa` each group becomes a version section of its own, in each changelog that is versioned:
  the groups are numbered from the bottom (oldest) up, each one bumped by its size from the version below it, the
  first from the base (the newest version of the open cycle in QA when there is one, else the last final version of
  the series). Example from `0.1.0`: `minor` -> `0.2.0`, `patch` -> `0.2.1`, `minor` -> `0.3.0`. The engine
  (`workspace/scripts/flow-version.py`, product first, no copy in `tests/`) does the numbering; `next` lists the
  version each group would get, so a writer sees it before the promotion.
- BR-6: A released section is standard Keep a Changelog: `## [X.Y.Z-rc.N] - YYYY-MM-DD` (a candidate) or
  `## [X.Y.Z] - YYYY-MM-DD` (a final), the group title in bold on the first line of its body, the categories as
  `### <category>` again. `aiwp update` shows every one of them between the old and the new version, as it does now.
- BR-7: One publication, one tag per series, on its newest version: `/caw-promote qa` tags `vX.Y.Z-rc.N` (and
  `vmX.Y.Z-rc.N`) of the top section; `/caw-promote main` makes every candidate section of the open cycle final and
  tags the top `vX.Y.Z` (and `vmX.Y.Z`). The lower sections get no tag of their own and say so on the line under the
  title: `Published within vX.Y.Z-rc.N.`, rewritten at `main` to `Published within vX.Y.Z.` The installer,
  `aiwp update` and `aiwp rollback` see only tagged versions; `workspace/VERSION` is the top version.
- BR-8: A new candidate in the same cycle (another `/caw-promote qa` before `main`) numbers its new groups above the
  newest candidate section of the cycle; the sections already in QA keep their numbers. `/caw-bugfix qa` keeps its
  rule: its `Fixed` entries join the top candidate section, renamed in place to the next `rc`. `/caw-bugfix main`
  keeps its patch `X.Y.(Z+1)` of the top final version, and the way down keeps its placement. The cycle close gives
  `qa` and `developer` exactly the sections published, the later groups back under `Unreleased`.
- BR-9: Only the flow's scripts write version sections, as today; nothing numbers a group by hand, and a released
  section is never edited by hand.
- BR-10: A file `workspace/migrations/X.Y.Z.md` added since the last final tag must carry the version its group gets:
  `/caw-promote qa --open` refuses, nothing moved, naming the file, its group and the version that group gets.

### The two changelogs converge

- BR-11: The same groups in both changelogs: a change made only in the product, or in the product and the
  maintenance, is a group of the same title, size and order in both; a change made only in the maintenance is a group
  of the root alone. The root's groups, its own included, make the maintenance's versions (`vm`), so the root is the
  history of the whole repository; the record lines of a publication (`Product v... published in qa|released`) still
  never raise them.
- BR-12: The product's `workspace/CHANGELOG.md` holds the detail of every product change, for someone who uses the
  workspace, as today.
- BR-13: In the root `CHANGELOG.md`, the group of a change the product made carries no detail of it: one
  `- Product: ...` line per thing the product did (its name: the command, skill, script, tool or rule, a few words,
  no explanation), ending with a link to the product changelog; then, when the maintenance took part, one
  `- Maintenance: ...` line citing its `caw-` references: the `/caw-*` skills, the `tests/caw-*` scripts and the
  `.claude/` layers through which the maintenance uses that change (for example `/caw-promote`,
  `tests/caw-work.sh promote`, `.claude/rules/git.md`). Detail in the root only for what the maintenance did alone,
  in a maintenance group or as category entries inside the shared group after those lines.
- BR-14: A clone of plans and requests (`docs/<slug>`) writes no changelog entry: the index of `maintainers/` (its
  history and Execution blocks) is their record. The plans and requests the existing `Unreleased` lists leave it.

### The content that exists

- BR-15: This request regroups the whole `## [Unreleased]` of both changelogs as it is on `origin/developer` when its
  stage starts (after `product-urgent-fixes` merged, its entries included): every entry lands in one group with a
  size, nothing lost, nothing duplicated within a changelog; the root's product summaries are rewritten to BR-13, its
  plan and request entries removed (BR-14). The released sections (`[0.1.0]` of both) are not touched.
- BR-16: The groups of the existing content are ordered by the first merge into `developer` of the work they hold,
  oldest at the bottom, with one exception: the group that holds the git flow and its adoption
  (`workspace/migrations/0.2.0.md`) is the bottom `minor` group, so it gets `0.2.0` and the migration's name stays
  true (BR-10).

### Rules, skills and docs that change with it

- BR-17: Every text that describes the changelogs says the new shape in the same request, and none says the old one
  (one summary line under `### Product`, one version per publication, `Unreleased` released whole): the layer
  `.claude/rules/docs.md` ("Ignore from the product rule" for the categories-only format and the one-section release
  of `workspace/rules/docs.md` "CHANGELOG.md", then the CAW rules of BR-1 to BR-16); `.claude/skills/caw-merge/SKILL.md`
  ("The two changelogs", "Where the session is" for BR-14); `.claude/skills/caw-promote/SKILL.md` (several versions
  per series, one tag, the GitHub release notes being every section of the publication); `.claude/skills/caw-bugfix/SKILL.md`
  where it names `### Fixed` under `Unreleased`; `.claude/rules/review.md` (BR-18); `.claude/rules/git.md` "Tags"
  (one tag per series per publication, on its newest version); `docs/releases.md` "The two changelogs";
  `docs/repository.md`; `docs/maintenance.md`; the introduction of the root `CHANGELOG.md`; `tests/lib/flow.sh` and
  `bash tests/caw-work.sh promote --help` (one `version:` line per series naming the tagged version and the versions
  it carries); `workspace/scripts/flow-version.py --help` and `workspace/scripts/README.md`.
- BR-18: The review of `/caw-merge` (question 1) also judges the changelogs' new shape: an entry in a group of
  another subject, a size its content contradicts (a new capability marked `patch`), product detail repeated in the
  root, a missing `caw-` reference where the maintenance took part.
- BR-19: The validations of `/caw-merge` (`bash tests/check.sh --merge ...`) parse both changelogs with the engine, so
  an `Unreleased` out of the group form (a group without a size, a mixed form, an unknown category) is refused at the
  merge with the reason, not at the promotion.
- BR-20: The product's projects keep their current changelog rules: the engine's group mode is used only when an
  `Unreleased` is written in it (BR-3), and `workspace/rules/docs.md`, `/merge` and `/promote` of the product do not
  change their behavior. The engine change is a product change: its entry goes into `workspace/CHANGELOG.md`.

## 4. Acceptance criteria

- AC-1: Given a changelog whose `Unreleased` holds, from the bottom, groups `minor`, `patch`, `minor` and a last final
  `0.1.0`, when `flow-version.py next` runs, then it lists `0.2.0`, `0.2.1`, `0.3.0` per group and the candidate tag
  `v0.3.0-rc.1`; with an open cycle whose top candidate is `0.3.0-rc.1`, a new `patch` group gets `0.3.1`.
- AC-2: Given the same changelog, when `to-rc` and then `to-final` run, then it holds three sections in the BR-6
  format, newest first, an empty `## [Unreleased]` on top, the two lower ones with `Published within v0.3.0-rc.1.`
  and then `Published within v0.3.0.`; a released section has `### <category>` headings again and no size marker.
- AC-3: Given an `Unreleased` mixing a group heading and a bare `### Added`, or a group with no size, when the engine
  parses it, then it refuses naming the line; given an `Unreleased` in the current category form, then every command
  behaves as before (the existing unit tests of `flow-version.py` pass unchanged).
- AC-4: Given a `Removed` entry in a `patch` group, then that group is numbered as a `minor` with the breaking note;
  with `--major`, the first version of the publication is `X+1.0.0`, and never without it.
- AC-5: Given the flow rehearsal (`bash tests/flow-lab.sh rehearse <work>`, whole) with grouped changelogs, when it
  runs the two candidates, the production, a fix of `qa` with its way down and a fix of `main` with its ways down,
  then each publication pushes one tag per series on its newest version, the lower sections carry their
  `Published within` line, the fix of `qa` joins the top candidate as the next `rc`, and the cycle close leaves the
  later groups under `Unreleased`.
- AC-6: Given a `workspace/migrations/X.Y.Z.md` added whose version no group of the publication gets, when
  `bash tests/caw-work.sh promote qa --open` runs in the rehearsal, then it refuses naming the file, its group and the
  version the group gets, and nothing moves.
- AC-7: Given the stage that regroups the content, when it ends, then each entry of both `Unreleased` sections of
  `origin/developer` at its start is found in exactly one group of the result (a list in the Execution block maps old
  entry to group), the root holds no plan or request entry, and the git flow group is the bottom `minor` group of
  both changelogs; `flow-version.py next` on each file lists the versions, the product's first one `0.2.0`.
- AC-8: Given the regrouped root `CHANGELOG.md`, then every group shared with the product has only `- Product:` lines
  with the link and, where the maintenance took part, one `- Maintenance:` line with its `caw-` references; no sentence
  of a product entry is repeated there; maintenance detail appears only for what the maintenance did alone.
- AC-9: Given the group titles of the two changelogs, then the product's groups appear in the root with the same
  title, size and relative order.
- AC-10: Given a work branch whose root `Unreleased` has a group without a size, when
  `bash tests/check.sh --merge --base origin/developer --i18n-pending` runs, then it fails naming the file and line.
- AC-11: Given a clone of plans and requests, when `/caw-merge` writes the changelogs, then neither file changes.
- AC-12: Given the files of BR-17, when searched for the old shape (`one summary line under`, `releases Unreleased
  as`, a single version per publication), then none describes it, and each describes the new one; `tests/check.sh`
  layers check passes.
- AC-13: Given a project changelog of the product in the category form, when `/promote qa` of the product's flow runs
  in its tests, then its version and sections are the same as before this request.

## 7. Out of scope

- Group mode for the projects of the product (`/merge`, `/promote` of `projects/`): a later request may adopt it.
- Retroactive tags on old commits of `developer`, or a tag on a commit the flow did not judge.
- Moving, renaming or deleting `v0.1.0` or any tag; editing the released `[0.1.0]` sections.
- Merging the two tag series into one, or changing the installer's reading of `vX.Y.Z`.
- Translating the changelogs (they are not translated); the translations of the changed `docs/` pages wait for
  `/caw-promote qa`, as always.

## 11. Steps and effort

### step1: the engine reads and releases groups

Why: product code the maintenance and the projects share. `workspace/scripts/flow-version.py` group mode (parse,
`next`, `to-rc`, `to-final`, `entry --group`, `check`) and the cycle close of `flow-production.py`, with unit tests.
Covers: BR-1 to BR-9, BR-20, AC-1 to AC-4, AC-13. Proofs: `product-gate`, and the git-flow proofs at the end of step2.

### step2: the maintenance's flow and the merge's validation

Why: the maintenance releases its two changelogs through `tests/lib/flow.sh`. `promote qa|main` and the fixes with
groups, the migration refusal, `tests/check.sh` validating both changelogs, the rehearsal with grouped changelogs.
Covers: BR-7, BR-8, BR-10, BR-11, BR-19, AC-5, AC-6, AC-10. Proofs: `flow-rehearsal`, `guard-flow-unit`, `root-guard`,
`caw-work`, `proofs-unit`, `check-modes`, `planted-defects`.

### step3: the rules, skills and docs

Why: no text may describe the old shape. Covers: BR-12 to BR-14, BR-17, BR-18, AC-11, AC-12. Proofs:
`caw-session-index`, `review-fixtures-judge`.

### step4: the existing content regrouped

Why: both `Unreleased` sections as they were. Covers: BR-15, BR-16, AC-7 to AC-9. Proofs: none (records); the engine's
`check --groups` and `next`.

The subagents of each step run with the step's effort, passed in the call.

## Assumed decisions

- A-1: Groups are written at `/caw-merge`, numbered only at `/caw-promote` by the engine: versions keep coming only
  from the flow's scripts, so no rule about who writes versions changes.
- A-2: One tag per series per publication, on its newest version; the lower versions are sections without a tag that
  say where they were published: tagging each on the same commit would let `AIWP_REF=v0.2.0` or a rollback install
  code holding later groups, a false version.
- A-3: Kept as asked, several versions per publication. The simpler alternative, one version per publication with
  the groups as subsections and the bump of its largest group, keeps one tag per version but leaves one big version;
  the owner can switch to it.
- A-4: Size by what a person uses (capability added, changed or removed = `minor`; the rest = `patch`), judged at the
  merge and checked by the review: categories alone cannot tell big from small, the owner's own criterion.
- A-5: Numbering bottom-up, each group bumped from the one below: a new group goes on top and never renumbers the
  groups already written, so a writer can rely on `next`.
- A-6: The root's groups (product, shared and its own) make the `vm` versions: the root is the history of the whole
  repository, and today its product summaries already raise it; only the publication records stay out.
- A-7: "Cite the `caw-` references" means the maintenance's counterparts of that change: `/caw-*` skills,
  `tests/caw-*` scripts and `.claude/` layers, not request names (the index keeps those in each Execution block).
- A-8: "Converge" means the same groups, titles, sizes and order, not the same numbers: the two tag series stay
  independent (`CLAUDE.md`, `.claude/rules/git.md`), and maintenance-only groups move only `vm`.
- A-9: Plans and requests leave the changelogs (BR-14): they change no behavior, the index records them with their
  history, and they are a large share of the root's size.
- A-10: The git flow group gets `0.2.0` so `workspace/migrations/0.2.0.md` and the product texts that name `0.2.0`
  stay true with no rename; the other groups follow the merge order. Expected consequence: the next publication
  jumps from `v0.1.0` to about `v0.1x.y` in one step (one minor per big group), every version shown by `aiwp update`.
- A-11: A fix (`/caw-bugfix`) keeps the category form and its current versioning: a fix clone's `Unreleased` holds
  only `Fixed` entries, a patch or the next `rc` by itself.
- A-12: Group mode lives in the product's engine as an opt-in read from the format, product first and no copy in
  `tests/` (`.claude/rules/scripts.md`); the product's projects keep their behavior (BR-20).

## Open decisions

None: each point has a best alternative above, and A-3 records the one the owner may prefer instead.

## Execution

Merged into `developer` by `/caw-merge` on 2026-12-10, from `feat/changelog-version-groups`.

### Done

- step1, 6df11c3 `feat(scripts): the version engine reads Unreleased in groups`: `flow-version.py` parses groups
  (`### <title> (minor|patch)`, `####` categories, summary items under the heading), numbers them bottom-up from the
  base of the series, releases each as a section with its bold title and `Published within <tag>.`, makes the whole
  cycle final; `next` lists the groups, `entry --group/--size`, `check [--groups]`, `--prefix` for `to-rc` and
  `to-final`; `flow-production.py close_text` closes a grouped cycle; new unit tests (`TestGroups`, `TestGroupEntry`,
  two cycle-close tests).
- step3, 31fdef4 `docs(maintenance): the changelogs in groups, each a version of its own`: `.claude/rules/docs.md`
  "Changelogs", `/caw-merge` "The two changelogs" and its plans-and-requests line, `/caw-promote`, `/caw-bugfix`,
  `.claude/rules/review.md`, `.claude/rules/git.md` "Tags", `docs/releases.md`, `docs/maintenance.md`.
- step4, 2fab1a2 `docs(changelog): Unreleased of both changelogs in groups`: 26 product groups, the same 26 plus 3 of
  the maintenance in the root; the product's 133 entries kept word for word; the root's product summary replaced by
  `- Product:` / `- Maintenance:` lines; its 48 plan and request entries removed.
- step2, 606f768 `feat(tests): the maintenance's flow releases the changelogs in groups`: `tests/lib/flow.sh`
  (`to-rc`/`to-final --prefix v|vm`, the product record in the root's newest section, the `version:` lines, the
  migration refusal), `tests/check.sh` (the `changelogs` validation, `--groups` at a merge but on a `fix-*` branch),
  `tests/test-check.sh` (AC-10), `tests/flow-lab.sh` (the rehearsal with grouped changelogs and its new checks),
  `tests/caw-work.sh` help; two engine fixes with their tests (a recorded line goes last in its section; the bold
  title written `**<title>**.`).
- 94a4bd3 and 4d3d5f8, merges of `developer`: the new entries of `session-names-plans` and `status-panel` placed in
  their groups ("Session names", "Requests index"); 8103449 `docs(changelog): unreleased entries`, the group
  "Changelogs in groups".
- e7a5258 `fix(scripts): a sub-heading of a changelog in categories releases as before`, the qa's B-1: a `####` under a
  category of today's form no longer refuses (a problem of the group form only), with its test, and the qa's F-1 (a
  patch group grown to minor by the cycle close); the product changelog's line about refusing it removed.

### Deviations and decisions while running

- The request had no steps; the session set four (engine, maintenance flow, texts, content), ran 1 and 4 in parallel
  on disjoint paths, then 2.
- The bold title of a released group is `**<title>**.`: a bold line alone fails markdownlint MD036 in the document
  proof, which would refuse every grouped `/caw-promote main`.
- `size` in `next` is the size a group was numbered with (a `Removed` makes a patch group a minor); `next --version`
  in group mode is refused unless it equals the computed top; `entry --category` without `--section` is refused on a
  grouped `Unreleased`; parse also refuses an empty group, a title used twice and an entry outside a group.
- The maintenance's cycle close is a git merge: a later group on `developer` still conflicts in `CHANGELOG.md` and is
  adapted by hand, as before; the rehearsal adapts it with the product's `close_text` and checks the result.
- BR-10 accepts a migration named for a version the cycle already published in `qa`.
- The next `/caw-promote qa` publishes `v0.26.0-rc.1` and `vm0.28.0-rc.1` (A-10), by `flow-version.py next` on the
  merged changelogs.

### Acceptance criteria

- AC-1, AC-2, AC-3, AC-4: proven by `TestGroups` and `TestCommandLine` of `test_flow_version.py`.
- AC-5: proven by the whole flow rehearsal (one tag per series, `Published within`, the fix of `qa` as rc.2 of the top
  candidate, the cycle close leaving a later group under `Unreleased`).
- AC-6: proven by the rehearsal's migration refusal and its rename.
- AC-7: proven by the entry-count check of step 4 (product 133 of 133; root 82 kept, 35 summaries replaced, 48 plan and
  request entries removed, none duplicated) and `check --groups`; the git flow is the bottom minor group of both;
  `next` gives the product `0.2.0` first.
- AC-8, AC-9: by the content of step 4 (the same 26 product groups, titles, sizes and order in the root).
- AC-10: proven by `test_changelogs_in_groups` of `tests/test-check.sh`.
- AC-11: by `/caw-merge` "Where the session is" and "The two changelogs".
- AC-12: the files of BR-17 describe the new shape; the layers check runs in phase 1.
- AC-13: proven by the existing unit tests of `test_flow_*.py`, unchanged and passing, and by
  `test_a_sub_heading_of_the_category_form_releases_as_before` after the qa's B-1 (274 tests).

### Warnings

- None in the stages.
- The qa at the merge (claude-opus-5-5, high, read only): B-1, a `####` under a category of today's form refused
  (AC-3, BR-20), fixed in e7a5258; F-1 fixed there; F-2 (the category-form path of the migration check not run by the
  rehearsal, which this repository does not use) accepted. No WARNING.
- The review (reviewer, claude-opus-5-5, medium, on 5f46584): APPROVED, no BLOCKER, no WARNING, nothing lost; its
  FIX-1 (the GitHub release notes of `/caw-promote` and `docs/releases.md`: every section of the publication) and
  FIX-2 (the next versions in this block) applied. No warnings board.

### Checks

- Recorded in the execution record of the clone, on 94a4bd3: `bash tests/flow-lab.sh rehearse
  2026-12-09-changelog-version-groups` (whole), `python3 -m unittest discover -s workspace/scripts/tests -p
  test_guard_flow.py`, `bash tests/test-caw-guard.sh`, `bash tests/test-caw-work.sh`, `python3 tests/test-proofs.py`,
  `bash tests/test-check.sh`, `python3 tests/proof-lab/defects.py run --name merge --defect-alone --expect-caught`,
  `bash tests/check.sh --part product --base origin/developer --i18n-pending`, `python3 tests/test-caw-session-name.py`;
  on 6df11c3 `bash tests/test-caw-session-index.sh` and `bash tests/test-review-fixtures.sh`: all pass.
- After the qa's B-1 (e7a5258): `test_flow_*.py` 274 OK; phase 1, `bash tests/check.sh --merge --base
  origin/developer --i18n-pending`, passed on 5f46584 and ran there again `flow-rehearsal`, `guard-flow-unit`,
  `root-guard` and `product-gate`, all pass. The last phase 1 runs on the commit that holds this block, the one phase
  2 merges.
