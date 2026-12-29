---
name: caw-archive
description: "Move the requests in production (main) and the plans promoted for more than N days (default 7) from maintainers/requests/ and maintainers/plans/ to maintainers/archive/, listed first, in one commit of a work clone made and pushed by bash scripts/caw-work.sh archive, entering developer by /caw-merge. Use only when the owner asks."
argument-hint: "[--plans | --requests] [--days N]"
disable-model-invocation: true
model: claude-opus-5-5
effort: medium
---

@workspace/rules/skills/archive/SKILL.md

Read that file in full and follow it as the procedure, with the sections below over it: they win where they differ.

---

## Ignore from the product skill

- The commit pushed to `developer` of `custom/` from a temporary clone: here the archive is a commit of a work clone,
  made and pushed only by the script, entering `developer` by `/caw-merge` (CAW rules).
- Step 4's "a change not committed blocks nothing": here a change not committed in the clone's paths it commits
  refuses, with its reason (CAW rules).

## Mapping

| Product | Here |
| --- | --- |
| `bash scripts/aiwp-cmds.sh archive [--plans \| --requests] [--days N]` | `bash scripts/caw-work.sh archive [--plans \| --requests] [--days N] [--work <work>]`, from the root: in the clone of `chore/archive-<yyyy-mm-dd>`, or the open work `--work` names |
| `custom/requests/`, `custom/plans/`, `custom/archive/` | `maintainers/requests/`, `maintainers/plans/`, `maintainers/archive/` |
| `custom/archive/requests/`, `custom/archive/plans/` | `maintainers/archive/requests/`, `maintainers/archive/plans/` |
| `rules/index.md` | `workspace/rules/index.md`, with `maintainers/` for `custom/` |
| `/new-request --status --archive <days>` | `/caw-new-request --status --archive <days>` |
| a release, a merge | `/caw-promote`, `/caw-merge` |
| the person | the owner |

## CAW rules

The flow probe, temporary, for every operation of its table this skill performs (read in full when the skill runs):

@.claude/flow-probe.md

- The archive is a commit of a work clone (`.claude/rules/git.md` "Remote"): `bash scripts/caw-work.sh archive` makes
  it, checked by `index.py shape --to archived`, and pushes the branch. Refused: show every reason it prints; the
  owner fixes the cause and runs `/caw-archive` again. Never move a file, edit an `index.json`, commit or push by hand.
- Its lines are shown as printed, the clone's path among them, then `➜ Next: /caw-merge from the clone`: `developer`
  holds the archive only after it. `nothing to archive: nothing committed`: the clone opened for it is closed again.
