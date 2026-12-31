---
paths:
  - "**/README.md"
  - "**/CHANGELOG.md"
  - "**/docs/**/*.md"
---

# docs.md

## Placement and language

- Documentation changes in the same commit as the code it describes.
- The workspace core and its tools: English only. Translations of its documents live in `i18n/<locale>/` of the product repository, each starting with `<!-- source: <path> sha256:<hash of the English file> -->`; a change to an English document updates its translations in the same commit.
- A project or POC: `docs/`, `README.md` and `CHANGELOG.md` in the language its own rules or `custom/my-rules/` choose; none chosen: English. An `sdk/` meant for external use: English.
- Each page has one role: reference, explanation or how-to guide.
- The layout and standard below are the workspace's: its product and its maintenance follow them. A project follows its own documentation conventions when it defines them, and this layout is never imposed on an external or imported project. The document proof of `/promote main` (`scripts/flow-docs.py`) judges the place of a document only by what the repository already follows on `main`: decision records named `NNNN-<kebab-title>.md` where it has a `docs/decisions/` folder whose records are all named so, a page linked from `docs/README.md` where that index links every page; the standard by its own markdownlint config when it has one. It blocks only what the promotion introduced, never pre-existing debt.

## README.md (every project, component and SDK)

- Covers: what it is, how to run, how to test, how to deploy (or how to install and consume, for a component or SDK).
- Short; link to `docs/` for detail.

## CHANGELOG.md

- Projects, components and SDKs: `/merge` writes the entries of what enters, at each merge into `developer`, from `git log` and `git diff`; the flow's scripts write the version sections (`/promote`, `/bugfix`, below; `/changelog-update`, its one exception below), and nothing else edits it. Format: Keep a Changelog, SemVer, newest first; subsections `### Added`, `### Changed`, `### Fixed`, `### Removed`, `### Security`, written for the reader, no duplicates. A change of form only (spelling, formatting, a broken link) needs no entry. A component with its own `CHANGELOG.md` (the nearest one up the tree from the changed files) gets its own entries and version; a changed file no `CHANGELOG.md` covers goes to the root one, created when missing. The root `CHANGELOG.md` is the version of the repository: its version names the tag.
- An entry is a functional summary, not a log of the work: one short sentence that tells the reader what changed for them (what they can now do, what works differently, what was fixed, what they must do after updating), naming the command, skill, tool or flow they use. Never a list of files, scripts or rules, business rules in detail, or how the change was built: the commits, the docs and the rules hold that. One entry per change a reader notices, as short as it can be (one line where possible); several changes of one subject are one entry; no version number in an entry. For example: `- New /merge skill with the full validation flow before the merge in git.`
- During development the entries go under `## [Unreleased]`, with no number: the version is set by the promotion or the fix, never by `/merge`. An older numbered header, `## [X.Y.Z] - Unreleased`, is read as `Unreleased`, and the flow writes `## [Unreleased]` from then on.
- A fix of something that entered the same `Unreleased` is not a fix: no `### Fixed` entry. Adjust the original entry, only when the behavior it describes changed. `### Fixed` is only for what a version already published.
- `/promote qa` turns `Unreleased` into `## [X.Y.Z-rc.N] - YYYY-MM-DD` and tags `vX.Y.Z-rc.N` (the format the project already uses); a new candidate of the same cycle renames that section in place and joins the new entries to it. `/promote main` consolidates the candidate into `## [X.Y.Z] - YYYY-MM-DD` and tags `vX.Y.Z`, every candidate section of the cycle made final (a fix of `qa` leaves its own above the cycle's), the lower ones saying `Published within vX.Y.Z.`, and so do the dated sections a `/changelog-update` numbered since the previous final version (they have no tag of their own); the cycle close then gives `qa` and `developer` the same `[X.Y.Z]` section with exactly the published entries, later ones back under `Unreleased`. X.Y.Z comes from the entries (`python3 -I scripts/flow-version.py --help`): a minor at most, a major only on the human's explicit request.
- A fix made inside a promotion, before its publication (`rules/skills/promote/SKILL.md` "What a promotion finds"), writes its entry in the section being published, the newest version, never under `Unreleased`: the promotion's proof refuses it otherwise.
- `/bugfix qa` publishes its `### Fixed` entries as the next patch's first candidate, `## [X.Y.(Z+1)-rc.1] - YYYY-MM-DD`, a section of its own above the cycle's; `/bugfix main` as the patch `## [X.Y.(Z+1)] - YYYY-MM-DD`. Its way down puts the fix's section below the newer ones of the branch below: `Unreleased` stays on top, and the development version never goes back.
- Never edit a released section (a candidate or a final one) by hand.
- The one exception: `/changelog-update`, when the person runs it, numbers the groups of `Unreleased` into dated version sections in the normal flow, with no promotion or tag (`rules/skills/changelog-update/SKILL.md`); the rest of this section holds.
- A project root repo (a repo that holds the project's repos, `rules/rules.md` "Workspace layout") keeps the project's `CHANGELOG.md`: the version of the whole. `/merge` writes in it the changes of the project as a whole (a repo added or removed, shared docs, compose, CI); `/promote qa` and `/promote main` add to its section the table of the versions of its repos:

  ```markdown
  ### Components

  | Repository | Version | Changes |
  | --- | --- | --- |
  | billing-api | 1.4.0 | [changelog](billing-api/CHANGELOG.md) |
  | billing-web | 2.1.0 | unchanged |
  ```

  The project version bumps by the largest bump of its repos and its own entries. Its `README.md` keeps the production versions table (repository, version, date), updated by `/promote main`. A plain folder of repos gets only the version of each repo; there is no version of the whole workspace.
- The workspace: `CHANGELOG.md` gets its entries from `/merge` of the product repository and its versions from its promotions; a session of an installed workspace never edits it.

## docs/ of a project

- Overview: what, why, users, scope.
- Architecture: components and flows, with a diagram as code.
- Decision records (below).
- Operation and deployment guide: configuration, deploy, rollback, monitoring, common failures.
- Infra costs, when the project has infra (`rules/infra.md`).
- `docs/README.md` as the index of the pages.
- A library with no runtime of its own needs no operation guide and no infra costs.

## Decision records

- A record only for a choice that is hard to reverse or that changes how the project or the workspace works: the stack, the architecture, a mechanism (hook, gate, tool) added or removed, a test or security policy. It holds context, options, decision, reason, consequences.
- Anything smaller edits the record it adjusts and adds one line to its `## Change history`: `YYYY-MM-DD — what changed — why — who asked`.
- Workspace: one file per decision, `docs/decisions/NNNN-<kebab-title>.md`, in English, with a `Status:` line under the title (`accepted`, `partly superseded by NNNN`, `superseded by NNNN`). The number is the next one free. The index is `docs/decisions/README.md`.
- A project keeps one `docs/decisions.md`, with a `## D-n <title>` section per decision. A project that already has another format keeps it.
- A record another one replaces gets its `Status:` line changed and a history line pointing to the new one.

## Writing

- Direct text: no generic intro, no repetition, no theory that does not change a decision.
- A comparison ends with a winner, "tie" or "depends on X".
- A page with 3 or more sections and more than 60 lines gets a table of contents under the title.
