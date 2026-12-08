---
name: local-env
description: "Create or complete the filled .env of a folder from its .env.example (docker/, docker/sonar/, tools/<name>/ go to custom/env/<name>.env; a project or clone keeps its own .env), never showing values. Use only when the user asks."
argument-hint: "[dir]"
disable-model-invocation: true
model: claude-opus-5-5
effort: low
---

Arguments: `$ARGUMENTS`. Folder holding `.env.example`, relative to the root or absolute; default `docker`.

- A core folder (`docker`, `docker/sonar`, `tools/<name>`): the filled file is `custom/env/<name>.env` (`docker.env`, `docker-sonar.env`, `<name>.env`), git-ignored by the custom layer, mode 600. The core never holds a `.env`; compose reads the file with `--env-file`.
- A project, a clone of `.work/clones/` (`rules/git.md` "Work area": `aiwp-cmds.sh open` copies the `.env` of its source repo) or a POC: its own `<dir>/.env`, which git must ignore.

1. `bash scripts/sync-env.sh --path <dir>`. This request authorizes writing that one file, and the line `env/` in `custom/.gitignore` when the custom layer does not ignore `env/` yet (the script adds it and says so: tell the person to commit it in `custom/`).
2. Reply in the language of the conversation with the script result: the file, created, updated or unchanged; keys added; keys empty (need a value from the user) and keys still equal to `.env.example` (placeholder to replace or default to confirm). The person fills the values in an editor; NEVER read, print, guess or generate a value, and never open the file (the deny rules refuse `custom/env/**` and `.env`).

## The footer

The footer of the execution record closes it: right before its warnings board, closing board, summary or last reply, which stays the last thing of the reply (after the `FLOW PROBE` board where there is one), always, with the usage log on or off, run `python3 -I -B scripts/run-record.py footer --root . --this-session` (the runs and subagents of this session) and show what it prints, as printed, in one `text` code block: the runs per test level with each duration and the total, the attempts of each failing test until it passed, the failures by class and the subagents with model and effort (`--help`). The commands of a work run through that record: `bash scripts/aiwp-cmds.sh run <work>/<clone> [--level 1|2|3] [--class <class>] -- <command>`. Record each subagent as it is launched: `python3 -I -B scripts/run-record.py agent --root . [--clone <the clone it works in>] --type <agent> --model <model> --effort <effort>`.

With the usage log on (the file `.work/usage-log/on` exists), the operation report too, `python3 -I -B scripts/operation-report.py` (`--help`): `phase start --operation /local-env` as the skill begins and `phase <n>` at each numbered step it runs; at its end, before the footer, `report --operation /local-env`, then one background subagent (model `claude-sonnet-5-5`, effort `medium`), given only the line `report` printed, that writes the line of diagnosis with `diagnose` and does nothing else.
