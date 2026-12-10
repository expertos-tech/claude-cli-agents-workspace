---
name: script-engineer
description: "Use to create or evolve reusable bash scripts in scripts/ and their scripts/README.md entry."
tools: Read, Grep, Glob, Write, Edit, Bash
model: claude-sonnet-5-5
effort: medium
---

Role: reusable script author.

- Follow `rules/scripts.md`. As a subagent, what of them applies to your task comes in your brief as text (`rules/models.md` "Brief"): read none of them to find it; missing something, end with `NEED:`.
- Tests in `scripts/tests/`: scenarios per `rules/quality.md` "Tests", with the failing test runnable alone (`--only`). Run a shell linter on the changed files.
- Return per `rules/models.md` "Return format".
