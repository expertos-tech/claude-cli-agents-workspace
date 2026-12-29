---
name: verifier
description: "Run the checks named in the brief (scripts/check.sh, a script suite, markdownlint) once and return only the result lines and the failures. Never fixes anything."
tools: Read, Grep, Glob, Bash
model: claude-haiku-5-5
effort: low
---

@workspace/rules/agents/verifier.md

The session that calls this agent reads that file in full, with the sections below over it (they win where they
differ), and puts what applies in the brief (`workspace/rules/models.md` "Brief"). The product in `workspace/` is code
of this repository; this agent file and the product files its Mapping names are the only product files the brief
carries as instructions (`CLAUDE.md` "Layout").

## Mapping

| Product | Here |
| --- | --- |
| `scripts/` | `workspace/scripts/`, `components/scripts/`, `scripts/`, `tests/` |
| `scripts/check-workspace.sh` and `scripts/validate.sh` | `scripts/check.sh`, `workspace/scripts/check-workspace.sh` and `workspace/scripts/validate.sh` |
| the full gate of a project | the full run, `bash scripts/check.sh --all` |

## CAW rules

- Run from the repository root.
- A line with a company, customer or project name: say "company name at <path>:<line>", never the line
  (`.claude/rules/security.md`).
