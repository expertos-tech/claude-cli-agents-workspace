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

## Execution

Done in one stage by `/caw-request`, as a loose request born in `doing` on `fix/flow-wait-for-the-person`, from the
output of an installed workspace whose Stop hook held the turn of a person who had asked the flow to wait.

- `bf7fb75d` the request, born in `doing`; `fd653c5e` its short form, with its type, target, keywords, subject and
  criticality in the index.
- `9f6e0c59` the fix: `ask-person` of the three flows gets `wait`, which leads to `wait-person`, a step of the person
  whose one result, `resumed`, goes back to the step that asked; the machine keeps the return of a step that goes back
  when it enters another one that does (`flow.goes_back`); `save_asks` skips `wait-person`; the line of the three
  skills on when a turn ends names the wait; the component's README says it. Tests: a wait repeated three times in
  `test_machine.py`, the two steps of the three flows and the one pair of steps that go back in `test_workspace.py`,
  and `wait-person` in the cases of the Stop hook and of `save_asks` (`cases.json`).
- `2e78a4c3` the changelogs: the group "The flow waits when the person asks it to (patch)" in both.
- `bdb7d5aa` what the `qa` of the merge led to. It found no test that a later question, from another step, takes its own
  way back; written, that test showed a defect: an answer or a wait counted as a visit of the step that asked, so at a
  step with a limit (`fix`, twice) it led to `stuck`, or to the question again in a merge. What the person says is no
  new try now, for `answered` too (the same line of the machine); a failure still counts.

Decisions: target `both`, no rule specific to the maintenance (the owner, through `/caw-question`, asked for an
evaluation: the maintenance runs no flow and no Stop hook of it). From the `architect`: `save_asks` skips the new step
too (a gap of the draft); the return kept for any step that goes back entered from another one that does, the one such
pair of today's flows guarded by a test, instead of a field of its own in the flow files.

Criteria:

- The wait ends the turn and `resumed` goes back to `implement`, three times in a row, and `answered` still goes back
  to the step that asked: proven by `test_machine.FreeText`.
- The Stop hook does not hold the turn at `wait-person`, and the three flows have the same two steps: proven by
  `test_workspace.Hooks.test_the_turn_ends_at_the_person_or_at_the_end` and `test_workspace.Flows`.
- A wait inside `name-asks` leaves the work where it was: proven by `test_asks` (`where_the_work_goes_on`); `stuck`
  and the other steps that go back unchanged: `test_workspace.WrongLine` and `Settle` pass as they were.
- The three skills name the wait: read.

- A question after a wait goes back to its own step, at a step with a limit too: proven by
  `test_machine.FreeText.test_a_question_after_a_wait_goes_back_to_its_own_step`, which fails on a copy with either rule
  of the machine broken.

The `qa` of the merge read the tests against the rules and ran them: no BLOCKER, one gap, closed in `bdb7d5aa`. The review
of the merge comes after this block.

Tests seen, at level 3 through the execution record: `test_machine`, `test_outside`, `test_asks` and the classes `Hooks`,
`Flows`, `WrongLine` and `Settle` of `test_workspace` on the content of `bdb7d5aa` but one line break of a docstring, and
`test_machine.FreeText` on all of it. Lint: ruff and markdownlint on the changed files, by hand (not in the record).
Validations: `scripts/check.sh --merge` passed on the commits before `bdb7d5aa`, and runs again on the merged one.
