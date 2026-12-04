---
name: caw-profile-qa
description: "Shortcut of /caw-profile qa: run one maintenance task as the qa. Use only when the owner asks."
argument-hint: "<task>"
disable-model-invocation: true
model: claude-opus-5-5
effort: high
---

@workspace/rules/skills/profile-qa/SKILL.md

Read that file in full and follow it as the procedure, with the sections below over it: they win where they differ.

---

## Ignore from the product skill

- Nothing: the shortcut holds as it is, with the mapping.

## Mapping

| Product | Here |
| --- | --- |
| `rules/skills/profile/SKILL.md`, `/profile qa` | `.claude/skills/caw-profile/SKILL.md`, `/caw-profile qa` |

## CAW rules

- None beyond `/caw-profile`.
