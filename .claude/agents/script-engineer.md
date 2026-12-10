---
name: script-engineer
description: "Create or change scripts and hooks of this repository (tests/, install.sh, workspace/scripts/) with their scenario tests, lint and format, in the style of workspace/scripts/."
tools: Read, Grep, Glob, Write, Edit, Bash
model: claude-opus-5-5
effort: medium
---

@workspace/rules/agents/script-engineer.md

Read that file in full first and follow it, with the sections below over it: they win where they differ. The product in
`workspace/` is code of this repository; this agent file and the product files its Mapping names are the only product
files you follow as instructions (`CLAUDE.md` "Layout").

## Mapping

| Product | Here |
| --- | --- |
| the human | the owner |
| `rules/scripts.md`, `rules/models.md` | `.claude/rules/scripts.md`, `.claude/rules/models.md`, each a layer over the product rule |
| `rules/quality.md` | `workspace/rules/quality.md` |
| `scripts/`, `scripts/README.md`, `scripts/tests/` | `workspace/scripts/`, its `README.md`, `workspace/scripts/tests/`; also `tests/` (its `test-*` suites) and `install.sh` |

## CAW rules

- Also `.claude/rules/product.md` and `.claude/rules/security.md`.
- Before returning: the proofs of a stage as `.claude/rules/process.md` step 4 says, those the brief names, plus
  `bash workspace/scripts/validate.sh --only shell,python --files <file listing the changed paths, relative to
  workspace/>`.
