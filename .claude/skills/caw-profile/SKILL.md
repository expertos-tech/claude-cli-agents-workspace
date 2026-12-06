---
name: caw-profile
description: "Run one maintenance task in exactly one profile, developer, architect, qa or reviewer (.claude/agents/<profile>.md), in this session, until the task ends; never a merge approval. Use only when the owner asks."
argument-hint: "<developer|architect|qa|reviewer> <task>"
disable-model-invocation: true
model: claude-opus-5-5
effort: medium
---

@workspace/rules/skills/profile/SKILL.md

Read that file in full and follow it as the procedure, with the sections below over it: they win where they differ.

---

## Ignore from the product skill

- Nothing: the procedure holds as it is, with the mapping.

## Mapping

| Product | Here |
| --- | --- |
| `rules/agents/<profile>.md` | `.claude/agents/<profile>.md`, the layer over `workspace/rules/agents/<profile>.md` (read both) |
| `/merge` and its review | `/caw-merge` and its review (`.claude/rules/review.md`) |
| a project or a POC changed only in a clone (`AGENTS.md` "Where work happens") | this repository changed only in a clone of `bash tests/caw-work.sh open` (`/caw-request`); nothing is committed at the root (`.claude/rules/git.md` "Remote") |
| `rules/models.md` | `.claude/rules/models.md` |
| the human | the owner |

## CAW rules

- The developer pushes nothing by hand: a clone's hooks push its branch, and `developer` moves only by `/caw-merge`.
- The architect writes a design as a plan of `maintainers/plans/` (`.claude/rules/process.md` step 2) when the owner
  wants it kept.
