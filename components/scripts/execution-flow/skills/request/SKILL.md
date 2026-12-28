---
name: request
description: "Run a request by its name, a file, or the text typed: the change done, tested and committed in a work clone. Use only when the person asks."
argument-hint: "[name | path | text] | --status | --drop <name> [reason] [--by <name>]"
disable-model-invocation: true
---

This command runs as a flow: a hook already started it when the person typed it, and its first step is in your context
(`FLOW`). No step there: `bash scripts/flow.sh where`; with no flow open, `bash scripts/flow.sh start request -- $ARGUMENTS`.

- Do the step (`DO`) with what it gives (`DATA`), only by what it authorizes (`MAY`), then make the call of `THEN` with
  the true result. The answer is the next step. Go on to the end without stopping: the turn ends only at a question for
  the person, or at the end.
- The steps the program did (`DONE`) are done: never do them again, nor by another command.
- A question for the person goes through `/question`, with a recommendation; their answer is the result of that step.
- Refused twice for the same reason, or a step that does not fit the work: the answer says what to do. Never go around it.
- Reply in the person's language, plain and short.
