---
name: caw-draft-prompt
description: "Organize a loose text of the owner into a draft plan in maintainers/plans/ of a work clone (docs/<slug>), committed there, in the owner's language, placed in the priority order of its README with a criticality, or printed with screen; /caw-new-request turns it into a request. Use only when the owner asks."
argument-hint: "[screen] [text | path]"
disable-model-invocation: true
model: claude-opus-5-5
effort: medium
---

@workspace/rules/skills/draft-prompt/SKILL.md

Read that file in full and follow it as the procedure, with the sections below over it: they win where they differ.

---

## Ignore from the product skill

- Saving to `custom/plans/`, the checkout or clone of `custom/` it writes in, and its commit and push: here the files
  go to `maintainers/plans/` of a work clone of this repository (CAW rules).
- The README of the plans in the person's language: `maintainers/plans/README.md` is in English, a translated
  document of this public repository (its translations follow at the release, `.claude/rules/docs.md`).

## Mapping

| Product | Here |
| --- | --- |
| `custom/plans/<yyyy-mm-dd>-<kebab-slug>.md` | `maintainers/plans/<kebab-name>.md` |
| `custom/plans/README.md`, its section "Pending, by priority" | `maintainers/plans/README.md`, its section "Pending, by priority"; the other plans in "Other plans" |
| `rules/request-writing.md` | `workspace/rules/request-writing.md` |
| `/new-request <file>` | `/caw-new-request <file>` |
| a work clone of `custom/` on a work branch, its commit and push | a clone of `bash tests/caw-work.sh open docs/<slug>`, committed by path, pushed by its hooks (CAW rules) |
| `/merge` | `/caw-merge` |
| the person | the owner |

## CAW rules

- Read the existing `maintainers/plans/` and `maintainers/requests/` to place the row: a pending plan or request
  this one depends on, or one of the same subject, is named among the gaps.
- The plan is saved in the owner's language (`CLAUDE.md` "Language"); its README row in English.
- Public text: no company names, no customer or project names, no personal paths, no internal URLs
  (`.claude/rules/security.md`).
- Never written at the root (`.claude/rules/git.md` "Remote"). Before the first write, `screen` aside, open a work
  clone: `bash tests/caw-work.sh open docs/<slug>`, the slug in kebab-case from the subject, and write only there, by
  the clone's absolute path. A later change in the same conversation reuses that clone.
- Commit each save, every later change too, by path in the clone: the plan and `maintainers/plans/README.md`, a
  `docs(plans): ...` message (`.claude/rules/git.md`) in the clone's `tmp/caw-commit-msg.txt`, then
  `bash tests/caw-work.sh run <work> -- git add -- <paths>` and
  `bash tests/caw-work.sh run <work> -- git commit -F tmp/caw-commit-msg.txt -- <paths>`, the paths written out. The
  clone's hooks push the branch after the company-terms scan; a refused push is reported, never worked around. No
  suite here: it runs at `/caw-merge`.
- The summary's `File:` line is the plan's path in the clone, and it ends with
  `➜ Next: /caw-new-request <the plan's path in the clone>, on the same branch; then /caw-merge from the clone`. A
  request runs (`/caw-request`) only once `/caw-merge` took it into `developer`.
