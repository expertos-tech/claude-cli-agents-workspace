# The flow waits when the person asks it to

## Requested

The owner's words (pt-BR): "fix, veja se isso é um erro, se sim, vamos arrumar", with the output of an installed
workspace: a `/request` typed as text ("vamos refinar a pesquisa, abra a branch de trabalho") opened its clone, then at
`implement` the session asked the person twice (`need-person` → `ask-person`), and the person answered "Stop and wait:
the person will send each point to check, one at a time". The flow went back to `implement` (a step of the AI) and the
Stop hook held the end of the turn ("Stop hook reported a problem ... The flow is not at its end").

## Finding

It is a defect of the component `execution-flow` (`components/scripts/execution-flow/`):

- `ask-person` of `flows/request.json`, `flows/merge.json` and `flows/new-request.json` has one result, `answered`,
  which goes `@back` to the step that asked.
- The Stop hook (`execution_flow/hooks.py` `stop`) lets the turn end only at a step of the person or at the end.
- So an answer that asks the flow to wait for the person's next message has no result: the session is sent back to a
  step of its own, the Stop hook blocks the turn, and the session either loops `need-person` → `ask-person` or claims a
  result that is not true.

## What changes

- `ask-person` gets a second result, `wait`, for an answer that asks the flow to stop and wait for the person's next
  message; it leads to a new step of the person, `wait-person`, where the turn ends.
- `wait-person`: the person's next message is the work of the step that asked; its result `resumed` goes back to that
  step (the one `ask-person` would have gone back to).
- `execution_flow/machine.py`: a step with a `@back` result reached from another step with a `@back` result keeps the
  return of that step, so `wait-person` goes back to the step that asked, never to `ask-person`.
- The three flows (request, merge, new-request) the same; the skills' line on when a turn ends names the wait too.

## Target

`both`, with no rule specific to the maintenance (it follows `/caw-request` by hand, with no flow).

## Business rules

- **BR-1** `ask-person` of `flows/request.json`, `flows/merge.json` and `flows/new-request.json` has two results:
  `answered` (`@back`, as today) and `wait`, for an answer that asks the flow to stop and wait for the person's next
  message (for example "wait, I will send the points one at a time"). `wait` leads to `wait-person`; its `do` names
  when to use each result.
- **BR-2** `wait-person` is a step of the person (`who: person`) in the three flows, so the turn may end there: the
  Stop hook does not hold it and `mayEndTurn` is true. Its one result, `resumed` (`@back`), is given with the person's
  next message, which is the input of the step that asked.
- **BR-3** The return survives the wait: leaving `wait-person` by `resumed` enters the step that entered `ask-person`
  (for example `implement`, `name-asks`, `fix`), never `ask-person` itself. `execution_flow/machine.py` `_enter` keeps
  `run['back']` when it enters a step with a `@back` result coming from another step with a `@back` result; every
  other entry sets it as today.
- **BR-4** A wait may repeat: `ask-person` → `wait-person` → back to the asker → `need-person` → `ask-person` →
  `wait` again works each time, with the same return rule; `wait-person` has no `maxVisits`.
- **BR-5** What looks back past the person's steps skips `wait-person` as it skips `ask-person`:
  `request_actions.py` `save_asks` (where the work goes on after `name-asks`), so a wait never changes where the work
  goes on.
- **BR-6** The skills that run these flows (`/request`, `/merge`, `/new-request`) name the wait in their line on when a
  turn ends: at a step of the person (`ask-person`, `wait-person`) or at the end.
- **BR-7** Maintenance: no rule of its own (evaluated: `/caw-request`, `/caw-merge` and `/caw-new-request` run no flow
  and no Stop hook of it, `.claude/rules/review.md` "Ignore from the product rule"); it changes nothing there.

## Acceptance criteria

- **AC-1** `tests/test_machine.py`: from `implement`, `need-person` → `ask-person`, `wait` → `wait-person` with
  `mayEndTurn` true; `resumed` → `implement`.
- **AC-2** `tests/test_machine.py`: two waits in a row (`ask-person` → `wait-person` → `implement` → `need-person` →
  `ask-person` → `wait-person` → `resumed`) end at `implement`; `answered` from `ask-person` with no wait still
  returns to the asker (the existing test passes unchanged).
- **AC-3** `tests/cases.json` `the_turn_ends_at_the_person_or_at_the_end` gains `["wait-person", false]`: the Stop hook
  does not block at `wait-person`.
- **AC-4** `tests/test_workspace.py`: in each of the three flows, `ask-person` results are exactly `answered` and
  `wait`, `wait` leads to `wait-person`, and `wait-person` is `who: person` with the one result `resumed: @back`.
- **AC-5** `tests/cases.json` `where_the_work_goes_on` gains
  `[["find-asks", "name-asks", "ask-person", "wait-person", "name-asks"], ["x => test: npm test"], "implement"]`.
- **AC-6** `tests/test_machine.py`: a `@back` step entered from a step with no `@back` result still returns to the
  step that entered it (the existing case of `stuck`, reached from `fix` over its limit, `another` back to `fix`,
  passes unchanged).
- **AC-7** Reading the skills of `/request`, `/merge` and `/new-request`: the line on when a turn ends names
  `wait-person`.

## Out of scope

- Any other step of the person (`ask-docker`, `ask-name`, `ask-tests`...) or a generic wait result for them.
- How the session tells a wait from an answer beyond the `do` text of `ask-person` (no classifier of the person's
  words).
- The Stop hook's limit (`stopsPerStep`) and its message.
- The maintenance's skills and scripts (BR-7).
