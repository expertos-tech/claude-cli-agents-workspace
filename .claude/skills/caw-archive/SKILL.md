---
name: caw-archive
description: "Move the requests in production (main) and the plans promoted for more than N days (default 7) from maintainers/requests/ and maintainers/plans/ to maintainers/archive/, listed first, in one transition commit on developer made and pushed by bash tests/caw-work.sh archive. Use only when the owner asks."
argument-hint: "[--plans | --requests] [--days N]"
disable-model-invocation: true
model: claude-opus-5-5
effort: medium
---

@workspace/rules/skills/archive/SKILL.md

Read that file in full and follow it as the procedure, with the sections below over it: they win where they differ.

---

## Ignore from the product skill

- The commit of `custom/` and its push: here the archive is a transition commit on `developer`, made and pushed only
  by the script (CAW rules).
- Step 4's refusal for changes not committed in the indexes or folders it moves: here the script's checks refuse more,
  each with its reason (CAW rules).

## Mapping

| Product | Here |
| --- | --- |
| `bash scripts/aiwp-cmds.sh archive [--plans \| --requests] [--days N]` | `bash tests/caw-work.sh archive [--plans \| --requests] [--days N]`, at the root on `developer` |
| `custom/requests/`, `custom/plans/`, `custom/archive/` | `maintainers/requests/`, `maintainers/plans/`, `maintainers/archive/` |
| `custom/archive/requests/`, `custom/archive/plans/` | `maintainers/archive/requests/`, `maintainers/archive/plans/` |
| `rules/index.md` | `workspace/rules/index.md`, with `maintainers/` for `custom/` |
| `/new-request --status --archive <days>` | `/caw-new-request --status --archive <days>` |
| a release, a merge | `/caw-promote`, `/caw-merge` |
| the person | the owner |

## CAW rules

The flow probe, temporary, for every operation of its table this skill performs (read in full when the skill runs):

@.claude/flow-probe.md

- The archive is one of the closed list of transition commits on `developer` (`.claude/rules/git.md` "Remote",
  `.claude/rules/security.md`): `bash tests/caw-work.sh archive` makes it and pushes it, only within its checks (the
  root on `developer`, nothing uncommitted, equal to `origin/developer` after a fetch; the commit of the move alone).
  Refused: show every reason it prints; the owner fixes the cause and runs `/caw-archive` again. Never move a file,
  edit an `index.json`, commit or push by hand.
- Its `pushed: developer <sha> <title>` line is shown as printed; a push refused twice rolls the commit back: say
  that nothing was archived.
