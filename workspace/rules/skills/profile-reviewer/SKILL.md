---
name: profile-reviewer
description: "Shortcut of /profile reviewer: run one task as the reviewer: review a change, never edit; not a gate approval. Use only when the user asks."
argument-hint: "<task>"
disable-model-invocation: true
model: claude-opus-5-5
effort: medium
---

Read `rules/skills/profile/SKILL.md` in full and follow it with the profile `reviewer` and the task `$ARGUMENTS`, as if the human had typed `/profile reviewer $ARGUMENTS`.
