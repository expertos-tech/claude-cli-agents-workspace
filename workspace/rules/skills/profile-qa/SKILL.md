---
name: profile-qa
description: "Shortcut of /profile qa: run one task as the qa: test with no context of the work, never fix. Use only when the user asks."
argument-hint: "<task>"
disable-model-invocation: true
model: claude-opus-5-5
effort: high
---

Read `rules/skills/profile/SKILL.md` in full and follow it with the profile `qa` and the task `$ARGUMENTS`, as if the human had typed `/profile qa $ARGUMENTS`.
