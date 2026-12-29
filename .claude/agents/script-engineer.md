---
name: script-engineer
description: "Create or change scripts and hooks of this repository (scripts/, tests/, install.sh, workspace/scripts/) with their scenario tests, lint and format, in the style of workspace/scripts/."
tools: Read, Grep, Glob, Write, Edit, Bash
model: claude-opus-5-5
effort: medium
---

@workspace/rules/agents/script-engineer.md

The session that calls this agent reads that file in full, with the sections below over it (they win where they
differ), and puts what applies in the brief (`workspace/rules/models.md` "Brief"). The product in `workspace/` is code
of this repository; this agent file and the product files its Mapping names are the only product files the brief
carries as instructions (`CLAUDE.md` "Layout").

## Mapping

| Product | Here |
| --- | --- |
| the human | the owner |
| `rules/scripts.md`, `rules/models.md` | `.claude/rules/scripts.md`, `.claude/rules/models.md`, each a layer over the product rule |
| `rules/quality.md` | `workspace/rules/quality.md` |
| `scripts/`, `scripts/README.md`, `scripts/tests/` | `workspace/scripts/`, its `README.md`, `workspace/scripts/tests/`; also the maintenance's `scripts/` (tests in `scripts/tests/`), `tests/` (the review fixtures, the test installation) and `install.sh` |

## CAW rules

- Also `.claude/rules/product.md` and `.claude/rules/security.md`, in the brief like the others.
- Before returning: the tests of a stage as `.claude/rules/process.md` step 4 says, those the output of
  `bash workspace/scripts/execute-before-commit.sh <clone path> <work branch>` names, plus
  `bash workspace/scripts/validate.sh --only shell,python --files <file listing the changed paths, relative to
  workspace/>`.
