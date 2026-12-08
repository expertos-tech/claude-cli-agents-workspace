---
name: push
description: "Push the custom/ repo, or push again a clone of .work/clones/ whose automatic push failed. Use only when the user asks to push."
argument-hint: "[--repo custom | <work>/<clone>]"
disable-model-invocation: true
model: claude-opus-5-5
effort: low
---

Arguments: `$ARGUMENTS`. `--repo custom`: the custom layer repo; `<work>/<clone>`: a clone of `.work/clones/`. Default: the clones and `custom/` this session changed. `projects/` and the core are never pushed here: the gate pushes the base (`rules/git.md` "Gate").

1. A clone: `bash scripts/aiwp-cmds.sh push <work>/<clone>`. It runs the clone's pre-push checks; a refusal (env file, secret, remote unreadable) is reported, never worked around.
2. `custom/`: `git -C custom status --short`; uncommitted changes do not go in a push, list them. Then `git -C custom push origin <branch checked out>`. Never `--force`, never `--no-verify`.
3. Rejected (non fast-forward, protected branch): report the git message and stop.
4. Reply in the language of the conversation: repo, branch, remote and the real result.

## The footer

The footer of the execution record closes it: right before its warnings board, closing board, summary or last reply, which stays the last thing of the reply (after the `FLOW PROBE` board where there is one), always, with the usage log on or off, run `python3 -I -B scripts/run-record.py footer --root . --this-session` (the runs and subagents of this session) and show what it prints, as printed, in one `text` code block: the runs per test level with each duration and the total, the attempts of each failing test until it passed, the failures by class and the subagents with model and effort (`--help`). The commands of a work run through that record: `bash scripts/aiwp-cmds.sh run <work>/<clone> [--level 1|2|3] [--class <class>] -- <command>`. Record each subagent as it is launched: `python3 -I -B scripts/run-record.py agent --root . [--clone <the clone it works in>] --type <agent> --model <model> --effort <effort>`.

With the usage log on (the file `.work/usage-log/on` exists), the operation report too, `python3 -I -B scripts/operation-report.py` (`--help`): `phase start --operation /push` as the skill begins and `phase <n>` at each numbered step it runs; at its end, before the footer, `report --operation /push`, then one background subagent (model `claude-sonnet-5-5`, effort `medium`), given only the line `report` printed, that writes the line of diagnosis with `diagnose` and does nothing else.
