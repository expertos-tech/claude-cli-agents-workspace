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
  this repository is none of them. The rest of "CHANGELOG.md" holds here through "Mapping".

## Mapping

| Product | Here |
| --- | --- |
| `/merge`, `/promote`, `/bugfix` | `/caw-merge`, `/caw-promote`, `/caw-bugfix` |
| the root `CHANGELOG.md`, the version of the repository | two independent series (`.claude/rules/git.md` "Remote"): the root `CHANGELOG.md` for every change, the maintenance's version (`vmX.Y.Z`); `workspace/CHANGELOG.md` for a product change (`workspace/`, `install.sh`), the product's version (`vX.Y.Z`) |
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
