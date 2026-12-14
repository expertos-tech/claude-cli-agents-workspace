---
name: caw-question
description: "Ask the owner one or more questions, each built in the model of its type (decision, confirmation, choice, selection, information) by the product's workspace/scripts/ask-question-format.py build, then asked with AskUserQuestion. The only way to ask a question here (.claude/rules/questions.md). With no text, it works on the last reply of the session."
argument-hint: "[text]"
---

@workspace/rules/skills/question/SKILL.md

Read that file in full and follow it as the procedure, with the sections below over it: they win where they differ.

---

## Ignore from the product skill

- Nothing: it holds here as it is, but for the names of "Mapping".

## Mapping

| Product | Here |
| --- | --- |
| the person | the owner |
| `rules/questions.md` | `.claude/rules/questions.md` |
| `python3 -I -B scripts/ask-question-format.py build` | `python3 -I -B workspace/scripts/ask-question-format.py build`, from the root: the product's script, so the same input gives the same text |

## CAW rules

- None: the maintenance builds and asks as the product does.
