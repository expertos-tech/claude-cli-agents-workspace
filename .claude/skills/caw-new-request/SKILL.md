---
name: caw-new-request
description: "Turn the owner's ideas, or a draft plan of /caw-draft-prompt, into a plan (maintainers/plans/) or a request (maintainers/requests/, in the format of workspace/templates/request.md) in a work clone, committed there for /caw-merge, asking only the doubts with no best alternative; a summary on screen. Use only when the owner asks."
argument-hint: "[plan | request] [ideas | path]"
disable-model-invocation: true
model: claude-opus-5-5
effort: high
---

@workspace/rules/skills/new-request/SKILL.md

Read that file in full and follow it as the procedure, with the sections below over it: they win where they differ.

---

## Ignore from the product skill

- Saving to `custom/requests/`, the checkout or clone of `custom/` it writes in, and its commit and push: here the
  files go to `maintainers/` of a work clone of this repository (CAW rules).
- The role of a separate Claude project (`rules/request-writing.md` "Role"): this session drafts from the repository
  root, writing in its clone.

## Mapping

| Product | Here |
| --- | --- |
| `custom/requests/<file>` | `maintainers/requests/<kebab-name>.md` |
| a plan of `/draft-prompt` in `custom/plans/`, `custom/plans/README.md` | a draft plan of `/caw-draft-prompt` in `maintainers/plans/`, `maintainers/plans/README.md` (in English; the other plans in its table "Other plans") |
| the plan's status line `request: custom/requests/<file>` | `request: maintainers/requests/<name>.md` |
| `rules/request-writing.md` | its procedure, plus `.claude/rules/process.md` steps 2 and 3 |
| `/request <file>` | `/caw-request <name>.md` |
| a work clone of `custom/` on a work branch, its commit and push | a clone of `bash tests/caw-work.sh open docs/<slug>`, committed by path, pushed by its hooks (CAW rules) |
| `/merge` | `/caw-merge` |
| the user | the owner |

## CAW rules

- Arguments: `plan` or `request` first, then the ideas as free text or the path of a file holding them. Default:
  `request` when the path is a draft plan of `/caw-draft-prompt` (`Status: draft`) or a plan with the owner's answers
  exists for the subject, else `plan`. Empty: ask for the ideas in one line and stop. Never implement here.
- Read what the ideas touch in `workspace/` and the existing `maintainers/plans/` and `maintainers/requests/`; never
  duplicate a plan that exists: extend it.
- Never written at the root (`.claude/rules/git.md` "Remote"). Before the first write, the clone: from a draft plan of
  `/caw-draft-prompt` not yet on `origin/developer`, the draft's clone and branch (its path in `.work/clones/`, or the
  clone this conversation opened), so the draft needs no merge first; else a new one,
  `bash tests/caw-work.sh open docs/<slug>`, the slug in kebab-case from the subject. Write only there, by the clone's
  absolute path. A later change in the same conversation reuses that clone.
- Commit each save, every later change too, by path in the clone: the files of the save (the request and
  `maintainers/requests/README.md`; the plan and `maintainers/plans/README.md` when they changed), a
  `docs(requests): ...` message, or `docs(plans): ...` for a plan alone (`.claude/rules/git.md`), in the clone's
  `tmp/caw-commit-msg.txt`, then `bash tests/caw-work.sh run <work> -- git add -- <paths>` and
  `bash tests/caw-work.sh run <work> -- git commit -F tmp/caw-commit-msg.txt -- <paths>`, the paths written out. The
  clone's hooks push the branch after the company-terms scan; a refused push is reported, never worked around. No
  suite here: a plan or a request is proven by the validations of `/caw-merge`.
- **Plan** (`maintainers/plans/<kebab-name>.md`): status line, the problem, the options with trade-offs, the
  recommendation, the design, and numbered decisions (D-1, D-2...). Add a row to `maintainers/plans/README.md`.
- **A draft plan given** (`process.md` steps 2 and 3): its final guidance holds (the product's "Flow" step 1: evaluate,
  research with generic terms, improvements `I-n` accepted one by one). The open points become the plan's decisions:
  the blocking ones asked with the improvements, in one message; the rest assumed, which the owner can overturn.
  Then write into the plan, below its sections and in its language, the problem, the options with trade-offs, the
  recommendation, the design with the accepted improvements, and the decisions with the owner's answers; then the
  request, whose delivery moves the plan's README row from "Pending, by priority" to "Other plans" and sets its status
  line. With `plan`, only the plan is written, and its row stays in "Pending, by priority" until a request is
  written from it.
- **Request** (`maintainers/requests/<kebab-name>.md`, pending, `**State:** idea` or `ready`): the headings of
  `workspace/templates/request.md`, the effort of each stage by `.claude/rules/models.md`. Name the plan it builds.
  Add a row to `maintainers/requests/README.md` in the order it runs.
- The proofs of each stage (`.claude/rules/process.md` step 4): read the areas with `bash tests/check.sh --list` and
  write into each stage, in its `Why` or a line below the table, the proofs of every area it changes, by their
  commands as the listing prints them (for example the git flow: the flow rehearsal, the unit tests of the flow guard
  and `bash tests/test-caw-guard.sh`, `.claude/rules/git.md` "Proofs"). A stage that changes only paths with no proof
  (rules, skills, agents, documents, records) names none. Never a suite of an area the stage does not change, and
  never `/caw-merge`, `/caw-promote` or `/caw-bugfix` as a proof.
- Public text: no company names, no personal paths (`.claude/rules/security.md`). A request is saved in English, a
  plan in the owner's language (`CLAUDE.md` "Language"). On screen, in the owner's language: a request by the summary
  of the product's "Delivery"; a plan by its title, file and language, the recommendation in a line and every
  decision still open, never the whole plan unless the owner asks. The files by their path in the clone.
- A request runs only once it is on `origin/developer` (`bash tests/caw-work.sh start` refuses it before), so the
  summary ends with `➜ Next: /caw-merge from the clone; then /caw-request <name>.md`, in place of the product's run
  line; a plan alone, with `➜ Next: /caw-merge from the clone`.
