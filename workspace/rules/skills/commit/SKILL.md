---
name: commit
description: "Create one Conventional Commit per logical change in the checkout that holds the changes. Use only when the user asks to commit."
argument-hint: "[--all] [--repo <dir>]"
disable-model-invocation: true
model: claude-opus-5-5
effort: medium
---

Arguments: `$ARGUMENTS`. `--repo <dir>`: a clone of `.work/clones/` (`.work/clones/<work>/<clone>`), or `custom`; default: the clones and the custom files changed in this session. `projects/` and the core take no commit here (`rules/git.md` "Authorization"). `--all`: every pending change of that checkout, not only this session's.

Follow `rules/git.md`. This request authorizes commits only: no new branch, no merge. In a clone, the commit is pushed by the clone's own hooks.

1. Per repo, the checkout is the clone itself (or `custom/`).
2. `git -C <checkout> status --short`, `git -C <checkout> diff` and `git -C <checkout> diff --cached`. No changes: say so and stop for that repo. Staged paths that are not this session's changes (any pending change, with `--all`): list them and stop; never commit or unstage them on your own.
3. Select the changes: this session's only, or all with `--all`. Group them into logical changes; one commit each.
4. Never write `CHANGELOG.md`: `/merge` writes it from the commits (`rules/docs.md` "CHANGELOG.md"), so the message must say what changed for the reader.
5. Read the selected diff for keys, tokens, credentials and `.env`. A finding: stop and report.
6. Write the message of `rules/git.md` "Commits" to a temporary file. Stage by path and commit by the same paths, written out (never in a shell variable): `git -C <checkout> add -- <paths>`, then `git -C <checkout> commit -F <file> -- <paths>`. A refusal (the clone's pre-push scan, or the `guard-bash` hook in `custom/`) is reported, never worked around.
7. Reply in the language of the conversation: per repo, `<hash> <title>`, what was left and why.

## The footer

The footer of the execution record closes it: right before its warnings board, closing board, summary or last reply, which stays the last thing of the reply (after the `FLOW PROBE` board where there is one), always, with the usage log on or off, run `python3 -I -B scripts/run-record.py footer --root . --this-session` (the runs and subagents of this session) and show what it prints, as printed, in one `text` code block: the runs per test level with each duration and the total, the attempts of each failing test until it passed, the failures by class and the subagents with model and effort (`--help`). The commands of a work run through that record: `bash scripts/aiwp-cmds.sh run <work>/<clone> [--level 1|2|3] [--class <class>] -- <command>`. Record each subagent as it is launched: `python3 -I -B scripts/run-record.py agent --root . [--clone <the clone it works in>] --type <agent> --model <model> --effort <effort>`.

With the usage log on (the file `.work/usage-log/on` exists), the operation report too, `python3 -I -B scripts/operation-report.py` (`--help`): `phase start --operation /commit` as the skill begins and `phase <n>` at each numbered step it runs; at its end, before the footer, `report --operation /commit`, then one background subagent (model `claude-sonnet-5-5`, effort `medium`), given only the line `report` printed, that writes the line of diagnosis with `diagnose` and does nothing else.
