---
name: archive
description: "Move the requests in production (main) and the plans promoted for more than N days (default 7) from custom/requests/ and custom/plans/ to custom/archive/, listed first, in one commit of custom/. Use only when the user asks."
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

   It takes the requests in `main` and the plans `promoted` (whatever the state of their request) whose status is older than N days, lists each one (`archived: <kind>:<name> <path>`), moves the files and the entries to `custom/archive/requests/` and `custom/archive/plans/`, writes the archive's `README.md` when it is missing (nothing there is read unless the person asks), and commits it all in one commit of `custom/` by path (`chore(archive): archive <n> requests and <m> plans`), then pushes `custom/`.
3. Show the list first, then the commit and the push, as printed. `nothing to archive: nothing committed`: say that nothing was old enough, and that nothing was committed.
4. Refused, nothing changed: changes not committed in the indexes or the folders it moves (another session's): show the paths it names; the person commits them, then runs `/archive` again. An `attention:` line of the push: show it; the commit stays in `custom/`.
5. Never list or read `custom/archive/` here: what was archived is seen with `/new-request --status --archive <days>`, when the person asks.

Reply in the person's language (the Claude Code setting `language`, else the language of the conversation); the paths and the command's lines as they are.

## The flow probe

At the end of each operation below, once its commit is pushed, run `python3 -I -B scripts/flow-probe.py --root <data root> --skill /archive --op <operation> <kind>:<name> --sha <sha> --branch <branch>` (`--help`: the options, the place, the seven checks and the board; several operations of one reply: one run, one `--op` each) and show its `FLOW PROBE` board as printed, in one `text` code block, right before the warnings board, the closing board or the summary, which stay the last thing of the reply; always. It only reads (and fetches): a check that fails never stops this skill nor changes what it does next, and never becomes a warning: it stays in the board, for `/bug-report`.

- `archive <kind>:<name>`, one `--op` per item it archived: `--root custom`, the sha of the archive commit, the branch of `custom/` (`git -C custom branch --show-current`).
