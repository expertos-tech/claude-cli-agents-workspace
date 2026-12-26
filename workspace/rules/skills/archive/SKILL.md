---
name: archive
description: "Move the requests in production (main) and the plans promoted for more than N days (default 7) from custom/requests/ and custom/plans/ to custom/archive/, listed first, in one commit pushed to developer of custom/ from a temporary clone of it. Use only when the user asks."
argument-hint: "[--plans | --requests] [--days N]"
disable-model-invocation: true
model: claude-opus-5-5
effort: medium
---

Arguments: `$ARGUMENTS`. `--plans` or `--requests` (not both): only those; none: both. `--days N`, a whole number: older than N days by the date of their current status (`since`); none: 7. Anything else: say the arguments above in one line and stop.

1. Only when the person asks: never on your own, never as a step of a release, a merge or another command.
2. One call, run from the root checkout, never a clone (`rules/index.md`):

   ```bash
   bash scripts/aiwp-cmds.sh archive [--plans | --requests] [--days N]
   ```

   It takes the requests in `main` and the plans `promoted` (whatever the state of their request) whose status is older than N days, lists each one (`archived: <kind>:<name> <path>`), moves the files and the entries to `custom/archive/requests/` and `custom/archive/plans/`, writes the archive's `README.md` when it is missing (nothing there is read unless the person asks), and commits it all in one commit by path (`chore(archive): archive <n> requests and <m> plans`) in a temporary clone of `custom/` on `developer` of its remote, pushed from it to `developer` of `custom/` at once (another session's push meanwhile: merged with the index merge driver, pushed again); the checkout of `custom/` gets no commit, and only fast-forwards when it has nothing uncommitted (else an `attention:` line names what holds it).
3. Show the list first, then the commit and the push, as printed. `nothing to archive: nothing committed`: say that nothing was old enough, and that nothing was committed.
4. A change not committed in the checkout of `custom/` blocks nothing. Refused, nothing committed or pushed (a refused push, the remote of `custom/` not reachable): show the reason it prints; `/archive` again once it is settled. An `attention:` line of the checkout: show it.
5. Never list or read `custom/archive/` here: what was archived is seen with `/new-request --status --archive <days>`, when the person asks.

Reply in the person's language (the Claude Code setting `language`, else the language of the conversation); the paths and the command's lines as they are.

## The end of the operation

@rules/operation-end.md

The flow probe, at the end of each operation below:

- `archive <kind>:<name>`, one `--op` per item it archived: `--root custom --ref developer` (the move is on `developer` of `custom/`'s remote, and the checkout may not have followed), the sha of the archive commit (its `committed in custom/:` line).
