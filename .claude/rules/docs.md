---
paths:
  - "README.md"
  - "**/README.md"
  - "docs/**"
  - "workspace/docs/**"
  - "workspace/tools/*/docs/**"
  - "i18n/**"
  - "maintainers/**"
---

@workspace/rules/docs.md

The sections below win where they differ; its `paths:` do not limit it here.

---

## Ignore from the product rule

- Placement and language, "a change to an English document updates its translations in the same commit": here,
  "CAW rules".
- The rules of a project, a POC, an SDK and a project root repo (Placement and language, its project bullet;
  "README.md"; "CHANGELOG.md", its project root repo bullet; "docs/ of a project"; a project's `docs/decisions.md`):
  this repository is none of them.
- CHANGELOG.md, the `Unreleased` in categories alone and its release as one version by `/promote qa`: here both
  changelogs keep `Unreleased` in groups, each released as a version of its own ("Changelogs" below). The rest of
  "CHANGELOG.md" holds: Keep a Changelog, the categories, a fix of the same `Unreleased` adjusting its entry, the
  versions written only by the flow's scripts, a released section never edited by hand.

## Mapping

| Product | Here |
| --- | --- |
| `/merge`, `/promote`, `/bugfix` | `/caw-merge`, `/caw-promote`, `/caw-bugfix` |
| the root `CHANGELOG.md`, the version of the repository | two independent series (`.claude/rules/git.md` "Remote"): the root `CHANGELOG.md` for every change, the maintenance's version (`vmX.Y.Z`); `workspace/CHANGELOG.md` for a product change (`workspace/`, `install.sh`, `components/`: `docs/releases.md` "Versions"), the product's version (`vX.Y.Z`) |
| Decision records of the workspace (`docs/decisions/`) | `workspace/docs/decisions/` |

## CAW rules

- Translations: `i18n/pt-BR/<path>` and `i18n/es/<path>` for every `README.md` of the repository (the root one,
  `maintainers/` and the product's), every page of the root `docs/` and of `workspace/docs/` except decision records,
  and every page of `workspace/tools/*/docs/`. Nothing else is translated (`CLAUDE.md`, `.claude/`, the other files of
  `maintainers/`, rules, skills, agents, scripts, changelogs).
- A translated document outside the product carries, right under its H1, the language links line:
  `English · [Português (Brasil)](<path to i18n/pt-BR/...>) · [Español](<path to i18n/es/...>)`; each translation
  carries the same line with its own language unlinked.
- Translations are brought up to date once per cycle, at `/caw-promote qa`, by one `docs-writer` call (`models.md`),
  for every pending one; between promotions the validations report them as pending (`--i18n-pending`). The one
  exception: a fix (`/caw-bugfix`) translates a doc it changes in the fix, since the strict validations of
  `/caw-promote main` judge a candidate that holds a `qa` fix. The strict validations fail on a missing, stale or
  orphan translation.
- The `<path>` of line 1 of a translation (`workspace/rules/docs.md` "Placement and language") is from the repository
  root; recompute its sha256 after the last edit (`sha256sum <path>`).
- Links in a translation point to the same-locale translation when it exists, else to the English original, with a
  path relative to the translation (`../../LICENSE`). Check every link you add resolves.
- The root `docs/` documents the project: how to install and use it, contribute, maintain and promote it; the
  product's own guide stays in `workspace/docs/`. The root `README.md` stays short and links to `docs/`.

### Changelogs

- Groups: `## [Unreleased]` holds groups of similar changes, newest on top, each `### <title> (minor)` or
  `### <title> (patch)` with its categories as `####` (`Added`, `Changed`, `Deprecated`, `Removed`, `Fixed`,
  `Security`, the product's `After updating`). The title names one subject a reader looks for as one thing (a
  capability, a flow, a command family, a tool), never a request, a date or a version; several requests may feed one
  group, and every entry belongs to exactly one.
- Size: `minor` when the group adds a capability someone uses (a command, skill, tool, hook, flow or script run by a
  person), changes how one is used (a step, an output, a default, a rule to follow) or removes one; `patch` otherwise
  (fixes, hardening with the same use, wording, documentation, tests, performance, an option that changes no
  default). A `Removed` or `BREAKING` entry makes it at least a minor; a major only on the owner's explicit request. A
  group only grows: a patch group that takes a big change becomes minor.
- Versions: `/caw-promote qa` numbers the groups from the oldest up, each bumped by its size from the version below it
  (from `0.1.0`: minor `0.2.0`, patch `0.2.1`, minor `0.3.0`), each a released section of its own with the group title
  in bold; one tag per series per publication, on its newest version, the lower sections saying
  `Published within <tag>.`. A new candidate of the same cycle numbers its groups above the candidates already in
  `qa`; `/caw-promote main` makes every candidate section of the cycle final. The engine does it
  (`python3 -I workspace/scripts/flow-version.py --help`); `next` shows the version each group would get.
- The two converge: a change made only in the product, or in the product and the maintenance, is a group of the same
  title, size and order in both; one made only in the maintenance is a group of the root alone. Every entry of both is
  a functional summary (`workspace/rules/docs.md` "CHANGELOG.md"), with no version number: the released section of
  its group carries it. The root's group of a product change has one `- Product: ...` line per thing the product did
  (several entries of one subject in one line), in a few words (`- Product: new branch flow, developer, qa and main.`), the last one ending
  with the link to `workspace/CHANGELOG.md`; when the maintenance took part, one `- Maintenance: ...` line saying in
  the same way what changed for whoever maintains it, naming the `/caw-*` command used, never a list of files,
  scripts or layers; its categories hold only what the maintenance did alone, summed up the same way. The root's groups make the maintenance's versions; the lines of a publication
  (`Product v... published in qa`, `released`) never raise them.
- The one exception to the versions only a promotion numbers: `/caw-changelog-update [product|maintainer]`, when the
  owner runs it, numbers the groups of `Unreleased` into dated versions in the normal flow, with no promotion or tag
  (`workspace/rules/docs.md` "CHANGELOG.md"); each file keeps its own series.
- Plans and requests write no entry: the index of `maintainers/` is their record.
- A file `workspace/migrations/X.Y.Z.md` added since the last final carries the version its group gets, or the
  one `/caw-changelog-update` gave it: the promotion refuses it otherwise.
