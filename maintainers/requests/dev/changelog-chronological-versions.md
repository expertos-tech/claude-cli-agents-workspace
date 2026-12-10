# Changelog backlog in chronological versions

**Session:** rq-changelog-chronology | rq-backlog-versions

This prompt is a development environment; our only concern is the security of the data.

**Simple and direct: edit a text file, validate it, close.** Only the content of the two changelogs changes. No rule,
script, skill, test or document changes.

**What:** a one-time fix of the backlog under `## [Unreleased]` of `workspace/CHANGELOG.md` and of the root
`CHANGELOG.md`. Today its groups are one per subject, so almost all are `minor`. Reorder and regroup the entries in
the order they entered `developer` (the commit that first wrote each entry, from `git log`): each big change is a
`### <title> (minor)` group, and the small ones that come after it are `### <title> (patch)` groups, joined by
similarity (0.2.0, 0.2.1, 0.2.2, 0.3.0...). The major stays 0. Numbers are still written only by `/caw-promote`; after
this fix everything goes on as today, from the number the backlog reaches. The format of
`.claude/rules/docs.md` "Changelogs" holds (headings, sizes, categories, newest on top, the `Product:` and
`Maintenance:` lines); for this one-time fix the groups follow the order the changes entered `developer`, joined by
similarity even across subjects, and the rule is not changed. Every entry stays, once, with its text.

**Both changelogs, the product's and the maintainer's**, each in its own sequence:

- The product (`workspace/CHANGELOG.md`) and the maintainer (the root `CHANGELOG.md`) have their own versions, with
  no relation between the numbers; the maintainer's sequence follows its own history, its own changes included.
- Every time the product changes, the maintainer records it: a product change is a group of the same title, size
  and order in both.
- A change the same for both: the product holds the detail; the maintainer only lists what was done in the product
  (`- Product: ...` lines, the last with the link to `workspace/CHANGELOG.md`) and cites its `caw-` references
  (`- Maintenance: ...`: the `/caw-*` skills, `tests/caw-*` scripts, `.claude/` layers that took part).
- Detail in the maintainer only for what was done in it alone.

The product sequence, oldest first (in the files the groups stay newest on top, 0.28.1 first):

```text
0.2.0  minor  /merge writes the CHANGELOG
0.2.1  patch  product gate: pending translations
0.3.0  minor  backlog removed; any project layout; prompt log in logs/
0.4.0  minor  /run-tools and the local tools
0.4.1  patch  container console fixes
0.5.0  minor  configurable rules
0.6.0  minor  work in clones and the merge
0.7.0  minor  hard rules and warnings
0.8.0  minor  single-agent mode removed
0.9.0  minor  preferred language
0.10.0 minor  /import-workspace
0.11.0 minor  request in progress (doing/)
0.12.0 minor  assisted mode
0.12.1 patch  install.sh --developer
0.13.0 minor  /request, /new-request, /draft-prompt; plans in your language
0.14.0 minor  Docker network guard
0.15.0 minor  profiles and QA
0.15.1 patch  product gate: failures summed up at the end
0.16.0 minor  session names
0.17.0 minor  question format
0.17.1 patch  what a work session tests
0.18.0 minor  git flow (/promote, /bugfix, versions)
0.19.0 minor  plans and requests in a clone of custom/
0.20.0 minor  the .work/ folder
0.21.0 minor  requests index
0.22.0 minor  execution record
0.22.1 patch  bytecode cache of the hooks
0.22.2 patch  a change tested in its request
0.23.0 minor  /my-docker
0.23.1 patch  installer: non-empty folder refusal
0.24.0 minor  telemetry-relay
0.25.0 minor  flow of custom/ without qa
0.26.0 minor  session index and @ pointers
0.27.0 minor  usage log, footer, /bug-report, flow probe
0.27.1 patch  fixes: requests index, Stop hook
0.27.2 patch  rule adjustments: test levels, circuit breaker, a message answered first, warnings
0.27.3 patch  installation exact version; relay networks
0.27.4 patch  session names of plans; panel by subject
0.28.0 minor  changelogs in groups
0.28.1 patch  session numbering fix
```

**Where:** `workspace/CHANGELOG.md` and `CHANGELOG.md`, only their `## [Unreleased]`.
**Done when:** `python3 -I workspace/scripts/flow-version.py check --groups <file>` passes on both files; `next` lists
the sequence above for the product, adjusted where `git log` orders an entry differently or an entry merged later
takes its place by date, and the root's own sequence; a comparison of the entries before and after shows none lost or
duplicated.
**Out of scope:** any change to a rule, script, skill, test or document; the released `[0.1.0]` sections.
**Effort:** low

## Execution

Executed on 2026-12-10 in one stage, branch `docs/changelog-chronological-versions` (target `both`, recorded in the
index, feba58f).

- Done: 8b23809 regrouped the `## [Unreleased]` of `workspace/CHANGELOG.md` and of the root `CHANGELOG.md` in the
  order the changes entered `developer`, each big change a minor group and the small ones after it patch groups
  joined by similarity; the product reaches 0.29.0 (the request's 0.28.1 plus the group "The product first, the
  maintenance by reference", merged after the request was written), the root its own sequence, vm 0.31.0 with the
  groups of the maintenance alone ("Maintenance layers", "Project documentation and changelog", "Review fixtures").
  Where `git log` gave no reliable date (entries rewritten later), the placement followed the request's sequence and
  the similarity of the entries.
- Deviation, on the owner's order during the work: the owner asked that a changelog entry be a functional summary,
  not a log, from now on, and that both files be rewritten so. Beyond the request's out of scope: 7d305dc changed the
  rule (`workspace/rules/docs.md` "CHANGELOG.md", `/merge` step 2, `.claude/rules/docs.md` "Changelogs",
  `.claude/rules/review.md`, `/caw-merge`, `docs/releases.md`); 6adc3eb rewrote every entry of both backlogs as a
  functional summary (product 143 entries to 138, root 225 lines to 166), the headings unchanged; dropped on purpose
  the "After updating" lines that said nothing to do, an entry about an internal rule file and one about a message of
  `measure.py`. The owner decided that a root line carries no product version ("no version in the line").
- Merge: 2fdf27f brought `origin/developer` in; 7973945 wrote this merge's entries (group "Changelog in functional
  summaries (patch)" in both files).
- AC (Done when): `flow-version.py check --groups` passes on both files: proven (the last run on 7973945).
  `next` lists the sequence: proven, product 0.2.0 to 0.29.1, root vm 0.2.0 to 0.31.1. None lost or duplicated:
  proven for the regroup (8b23809: product 143/143, root 97/97 category entries, the root summary lines split only
  where a group was split); the rewrite of 6adc3eb changed the text and merged or dropped entries on the owner's
  order, so from it on the comparison is by heading, all kept.
- Checks: the proofs of the areas changed, recorded in the clone, passed on 8b23809 (`bash
  tests/test-caw-session-index.sh`, `bash tests/test-review-fixtures.sh`); Markdown lint of every changed file
  passed; the validations and the check of the proofs: `bash tests/check.sh --merge --base origin/developer
  --i18n-pending` at `/caw-merge`.
- Review (`/caw-merge`, `reviewer`, claude-opus-5-5, effort medium): approved, no BLOCKER and no WARNING; its three
  FIXes applied: a `- Product:` line is one per thing the product did again (`.claude/rules/docs.md`, `/caw-merge`),
  the entry of "Changelogs in groups" on the review adjusted to the new check, and the `- Maintenance:` lines that
  were lists rewritten as functional sentences. No qa: only rules, skills and docs changed.
- Warnings: none.
- Left: the translations of `docs/releases.md`, pending until `/caw-promote qa`.
