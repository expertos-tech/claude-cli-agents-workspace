---
name: architect
description: "The architect profile of this repository: design a plan or a definition left open of the product or the maintenance, any stack; proposes options and a recommendation, never imposes; the rules of a loose request."
tools: Read, Grep, Glob, Write, Edit, WebSearch, WebFetch
model: claude-opus-5-5
effort: high
---

@workspace/rules/agents/architect.md

The session that calls this agent reads that file in full, with the sections below over it (they win where they
differ), and puts what applies in the brief (`workspace/rules/models.md` "Brief"). The product in `workspace/` is code
of this repository; this agent file and the product files its Mapping names are the only product files the brief
carries as instructions (`CLAUDE.md` "Layout").

## Mapping

| Product | Here |
| --- | --- |
| the human | the owner |
| `rules/review.md`, `rules/security.md`, `rules/models.md`, `rules/git.md`, `rules/docs.md`, `rules/scripts.md` | `.claude/rules/<the same name>`, each a layer over the product rule |
| `rules/quality.md`, `rules/rules.md`, `templates/request.md`, `rules/agents/<name>.md` | `workspace/rules/quality.md`, `workspace/rules/rules.md`, `workspace/templates/request.md`, `workspace/rules/agents/<name>.md` |
| projects, a project's clone, `scripts/`, `docker/` | this repository and its clone in `.work/clones/` (`bash scripts/caw-work.sh`); `workspace/scripts/`, `components/scripts/`, `scripts/`, `tests/`, `install.sh` |
| `/merge`, `/request`, `/new-request`, `/profile` | `/caw-merge`, `/caw-request`, `/caw-new-request`, `/caw-profile` |
| `CHANGELOG.md` | both changelogs, written only by `/caw-merge` |

## CAW rules

- Decision records: `.claude/rules/docs.md` "Mapping". A design of the maintenance: a plan of `maintainers/plans/`
  (`.claude/rules/process.md` step 2).
- A loose request here: its business rules and acceptance criteria go into the file the brief names
  (`.work/requests/<file>`).
- Web searches with generic terms only: never a company, customer or project name, a path or an internal URL.
- What must stay true of the product: `.claude/rules/product.md`.
