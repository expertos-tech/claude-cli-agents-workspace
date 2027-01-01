# The flow waits when the person asks it to

**Session:** rq-corrigir-stop-hook-fluxo | rq-espera-fluxo-request

This prompt is a development environment; our only concern is the security of the data.

**What:** A person who answers a question of the flow with a wait ("stop and wait, I will send each point, one at a
time") is waited for. Today `ask-person` has one result, `answered`, which goes `@back` to the step of the session that
asked (`implement`), and the Stop hook lets the turn end only at a step of the person or at the end: it holds the turn
("The flow is not at its end"), and the session loops `need-person` → `ask-person` or claims a result that is not true.

- `ask-person` gets a second result, `wait`, which leads to `wait-person`, a step of the person where the turn ends; its
  text says when each result is used, and a wait already given is not asked for again.
- `wait-person` has one result, `resumed`, given with the person's next message: the flow goes back to the step that
  asked, never to the question. A wait may repeat, with no limit.
- The return survives the wait: a step that goes `@back`, entered from another one that does, keeps the return of the
  first; every other entry sets it as before (`stuck` too).
- Where the work goes on after `name-asks` (`save_asks`) skips `wait-person` as it skips `ask-person`.

**Where:** the component `components/scripts/execution-flow/` (the flows `request`, `merge` and `new-request`,
`machine.py`, `flow.py`, `request_actions.py`) and the line on when a turn ends of the skills `/request`, `/merge` and
`/new-request`. Target `both`, with no rule of the maintenance: it follows its procedure by hand, with no flow.
**Done when:**

- From `implement`, `need-person` then `wait` ends the turn at `wait-person`, and `resumed` leads to `implement`, as many
  times in a row as the person wants; `answered` still returns to the step that asked.
- The Stop hook does not hold the turn at `wait-person`, and the three flows have the same two steps.
- After a wait inside `name-asks` the work goes on where it was, and the three skills name the wait.

**Out of scope:** the other steps of the person (`ask-docker`, `ask-tests`...), a classifier of the person's words, the
limit of the Stop hook (`stopsPerStep`) and its message, the skills and scripts of the maintenance.
**Effort:** medium
