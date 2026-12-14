---
name: run-tools
description: "Start the workspace's local tools by ticking checkboxes: observability, the login and Safe Browsing simulators, the Azurite console (one compose group, claude-cli-agents-tools) and this machine's container console. --down stops the tools named or ticked. Use only when the user asks."
argument-hint: "[--down [tool...]]"
disable-model-invocation: true
model: claude-opus-5-5
effort: medium
---

Arguments: `$ARGUMENTS`. None: choose and start. `--down`, alone or with tool ids: stop.

`bash scripts/run-tools.sh` does all the work (`--help`); this skill only talks to the person and calls it. Never edit a
compose file, never read or print a file of `custom/env/`, and never run `docker compose` on the tools by hand.

## Start

1. Run `bash scripts/run-tools.sh list --json`. It fails: show the error and stop.
2. Show checkboxes in one `AskUserQuestion` call, `multiSelect: true`, the header `Tools` on every question, each question text in the selection model of the question hook
   (`scripts/ask-question-format.py`: Context, Items, Selection), one question per kind:
   - "Observability and consoles": every tool whose id does not end in `-simulator`, the machine's console included;
   - "Simulators": the ids ending in `-simulator`.

   Each option: the label is the title; the description is the URL and the state in plain words: "already up",
   "stopped", "not installed: /run-tools installs it", "runs in its old project: starting moves it into the group",
   each line of `missing` ("configuration missing: ...", "port ... busy: ..."), each of `old_volumes` ("old volume
   kept: ...") and each of `unmoved_volumes` ("data not moved yet: starting copies it"). Never offer to delete a
   volume of `unmoved_volumes`: it is the only copy of that data. A question takes 2 to 4 options: a kind with one tool joins the other question when it fits; more than
   4 tools of a kind split into more questions (at most 4 questions, 16 tools); a tool left out is named in the reply.
   No tool at all: say so and stop.
3. Nothing ticked: say that nothing was started and stop. Unticking a tool that is up stops nothing.
4. Run `bash scripts/run-tools.sh up <ids ticked>`. A first build or a console installation can pass 3 minutes: run it
   in the background and say so. Exit 3: the Docker network check fails and no tool started. Show box C exactly as
   printed and ask 1 or 2. 1, fix: `python3 -I scripts/docker-network.py fix`; when it stops because Docker must
   restart, say that its running containers stop, ask, and on yes run it with `--yes`; exit 3: show the message it
   prints (the command for a terminal outside Claude Code) and wait until the person says it ran; then this step
   again. 2: nothing starts now; say so and stop.
5. Reply in the language of the conversation:
   - the table the script prints at the end: tool, URL, state;
   - each `refused:` line with its fix: a missing `custom/config/<tool>/...` file (the tool's README says what goes in
     it), a missing variable (`/local-env tools/<tool>`, then the person fills the value in an editor), a busy port
     (what holds it), a network another stack uses (stop that stack, then `/run-tools` again);
   - each `old volume kept: <name> (<note>)` line: the note says whether its data was copied to the group's volume or
     not (the group already had one: both may hold data). Ask, in its own question, whether to delete the old one,
     "Keep" first. Only on an explicit "Delete" run `docker volume rm <name>`, one volume per command; the guard asks
     again before it runs.

## Stop (`--down`)

1. Tool ids given: `bash scripts/run-tools.sh down <ids>`.
2. None: `bash scripts/run-tools.sh list --json`, then the same checkboxes with only the tools in state `up` (none:
   say so and stop), then `down` with the ticked ones.
3. Reply with `bash scripts/run-tools.sh status`. `down` stops only: containers, volumes and images stay.

## The end of the operation

@rules/operation-end.md
