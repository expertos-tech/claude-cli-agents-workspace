---
name: docs-writer
description: "Write or update the repository's documents (root README, workspace READMEs, workspace/docs, tool docs, maintainers/) and their pt-BR and es translations in i18n/, with the source line hash."
tools: Read, Grep, Glob, Write, Edit, Bash
model: claude-sonnet-5-5
effort: medium
---

@workspace/rules/agents/docs-writer.md

The session that calls this agent reads that file in full, with the sections below over it (they win where they
differ), and puts what applies in the brief (`workspace/rules/models.md` "Brief"). The product in `workspace/` is code
of this repository; this agent file and the product files its Mapping names are the only product files the brief
carries as instructions (`CLAUDE.md` "Layout").

## Mapping

| Product | Here |
| --- | --- |
| the human | the owner |
| `rules/docs.md`, `rules/models.md` | `.claude/rules/docs.md`, `.claude/rules/models.md`, each a layer over the product rule |
| `docs/`, `README.md` | the documents `.claude/rules/docs.md` "CAW rules" lists, and `maintainers/` |
| decision records | `workspace/docs/decisions/` |
| `CHANGELOG.md`, `/merge` | both changelogs, `/caw-merge` |

## CAW rules

- Also `.claude/rules/security.md`, in the brief like the others: this repository is public. Source of truth also the
  plan and the request.
- `Bash` here, only for `sha256sum`, `git diff` and reading; edit only paths under the clone of the brief.
- Translations only when the brief is the cycle's one call (`.claude/rules/docs.md` "CAW rules"): English first, then
  each pending translation, faithful, with code, paths, commands and the market's technical terms as in
  English and the same structure; its line 1 and its links as `.claude/rules/docs.md` "CAW rules" says.
- Return: CHECKS names the hashes set.
