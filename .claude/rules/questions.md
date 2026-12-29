@workspace/rules/questions.md

The sections below win where they differ.

---

## Ignore from the product rule

- Nothing: it holds here as it is, but for the names of "Mapping".

## Mapping

| Product | Here |
| --- | --- |
| the person, the human | the owner |
| `/question` | `/caw-question` |
| `AGENTS.md` points at this file | the root `CLAUDE.md` points at this layer |
| `scripts/ask-question-format.py check`, naming `/question` | `scripts/caw-ask-question-format.py check`, the product's check naming `/caw-question` |
| `rules/assisted.md` | `.claude/assisted.md` |

## CAW rules

- None: the maintenance asks as the product does; only the command's name differs.
