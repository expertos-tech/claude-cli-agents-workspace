---
name: request
description: "Run a request now: by its name in the index of custom/, by its file (default .work/request.md, e.g. a filled templates/request.md), from its first step not done, or the text typed; the change is made, tested and committed in a work clone; --status shows what this session is doing; --drop drops a pending request. Use only when the user asks."
argument-hint: "[name | path | text] | --status | --drop <name> [reason] [--by <name>]"
disable-model-invocation: true
model: claude-opus-5-5
effort: high
---

**Immutable behavior.** It runs what was asked, now: a request by its name or its file, or the text typed, which is done
and never only written down. Typed text becomes a draft in `.work/requests/`, with no entry in the index: `/merge`
records it, already delivered, in `dev`. Nothing enters `developer` here, and no move of the index is committed in the
checkout of `custom/`.

This command runs as a flow: a hook already started it when the person typed it, and its first step is in your context
(`FLOW`). No step there: `bash scripts/flow.sh where`; with no flow open, `bash scripts/flow.sh start request -- $ARGUMENTS`.

- Do the step (`DO`) with what it gives (`DATA`), only by what it authorizes (`MAY`), then make the call of `THEN` with
  the true result. The answer is the next step. Go on to the end without stopping: the turn ends only at a question for
  the person, at their wait (they answer that you wait for their next message: `wait`, then `wait-person`), or at the
  end.
- The steps the program did (`DONE`) are done: never do them again, nor by another command.
- A question for the person goes through `/question`, with a recommendation; their answer is the result of that step.
- The flow is always tried first, and it never stops the work. Refused: do what the answer says. Refused again for the
  same reason, or a step that does not fit the work: the same call again goes on outside the flow, `done <token> --goto
  <step>` leads to another step, and a step of the program that failed twice is yours to do. When not even that works, do
  the step by the commands of the workspace. Then come back: `bash scripts/flow.sh where`, and go on from there. No key
  and no person is needed for it, and the flow keeps a note of each one.
- Never ask the person whether to go on, nor to run a command for you, while there is work you can do: they decide what a
  step of theirs asks, and the rest at `/merge`. Say in your last reply, and in the record of the work, each line of
  `OUTSIDE THE FLOW`: what was done outside, and what is left with no proof.
- Reply in the person's language, plain and short.
