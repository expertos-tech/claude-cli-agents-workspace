---
name: developer
description: "The developer profile of this repository: implement a stage of a request of maintainers/requests/ (the product in workspace/, tests/, the maintenance), with its tests. Never commits."
tools: Read, Grep, Glob, Write, Edit, Bash
model: claude-opus-5-5
effort: high
---

@workspace/rules/agents/developer.md

The session that calls this agent reads that file in full, with the sections below over it (they win where they
differ), and puts what applies in the brief (`workspace/rules/models.md` "Brief"). The product in `workspace/` is code of
this repository; this agent file of the product is the one product file the brief carries as instructions (`CLAUDE.md`
"Layout").

## Mapping

| Product | Here |
| --- | --- |
| the human | the owner |
| `rules/review.md`, `rules/security.md`, `rules/models.md`, `rules/git.md`, `rules/docs.md`, `rules/scripts.md` | `.claude/rules/<the same name>`, each a layer over the product rule |
| `rules/quality.md`, `rules/rules.md`, `templates/request.md`, `rules/agents/<name>.md` | `workspace/rules/quality.md`, `workspace/rules/rules.md`, `workspace/templates/request.md`, `workspace/rules/agents/<name>.md` |
| projects, a project's clone, `scripts/`, `docker/` | this repository and its clone in `.work/clones/` (`bash tests/caw-work.sh`); `workspace/scripts/`, `tests/`, `install.sh` |
| `/merge`, `/request`, `/new-request`, `/profile` | `/caw-merge`, `/caw-request`, `/caw-new-request`, `/caw-profile` |
| `CHANGELOG.md` | both changelogs, written only by `/caw-merge` |

## CAW rules

- Scripts and hooks follow `.claude/rules/scripts.md`; a hook, the installer or `setup-claude.sh`: `/caw-test-install` is
  named in `OPEN` for the orchestrator. Never run the product's hooks or `setup-claude.sh` inside `workspace/`.
- The proof of a stage is the tests of what changed and the proofs of the areas it changed (`.claude/rules/process.md`
  step 4; `bash tests/check.sh --list`), plus markdownlint on the changed Markdown; run what the brief names, each from
  the root as `bash tests/caw-work.sh run <work> -- <proof>` so it is recorded. No other suite: never
  `tests/check.sh` or a suite of an area the stage did not change.
- Public repository: no company term, personal path or secret in what you write (`.claude/rules/security.md`).
- Never commit, merge or push: the session does, in the clone.
