# A request's name with the person's instructions after it

**Session:** rq-request-name-with-step | rq-board-name-accepted

This prompt is a development environment; our only concern is the security of the data.

## 1. Objective

`/request` and `/caw-request` take a request's name followed by any words, in any form, as that request plus the
person's instructions for this run; with no name of the index first, the words stay a free text.

Source, the owner's report from a real session of an installed workspace (names replaced by invented ones):
> We need a fix. I typed `/request 2026-12-21-acme-ui-identity (step2, medium)`, the line the closing board of step1
> offered. The flow treated the argument as free text, not as the request: the trailing "(step2, medium)" kept the
> name from matching `2026-12-21-acme-ui-identity`, a request in `doing` whose step1 stopped on its branch
> `feat/acme-identity`. Going on that way, the flow would have opened a draft and a new branch instead of resuming
> step2. The session had to ask the person to release the flow (`bash scripts/flow.sh free`) to get out of it.

What is known: the closing board of a step of a request with more than one step offers
`➜ Next step: /request <name> (<step id>, <effort>)` (`workspace/rules/git.md` "Waves" step 5; the maintenance's
`.claude/rules/process.md` step 6 offers `/caw-request <name> (<step id>, <effort>)`). The program's `identify`
(`components/scripts/execution-flow/execution_flow/request_actions.py`) takes a name only when it is the one word
typed; anything more is text. The maintenance's `/caw-request` reads a name "exactly as given".

Target: both. Rules specific to the maintenance: none (it follows the procedure by hand and only has to read the same
form).

## 3. Business rules

- BR-1: A first word that is a name of the index (`<name>` or `<name>.md`) is that request; every word after it, in
  any form (`(step3, medium)`, "go to the second step", "use the branch feat/acme-menu already open"), is the
  person's instructions for this run, which complement the request and never replace it. With no words after it, the
  name alone, as before.
- BR-2: A first word that is no name of the index makes the whole argument a free text, as before; but a name with a
  date in front (`2026-12-21-...`) unknown to the index is not found, never a free text, since a free text would open
  a draft and a new branch. A path followed by words stays a free text.
- BR-3: The session reads the instructions; a step or a branch is taken from them only with the person's words that
  name it, and the program refuses one without them. The rest is context for the work.
- BR-4: A step named: one the request does not have, or one already done, refuses, naming why; the current step of
  the index goes on; a step after the current one, with a step before it not done, is the person's decision: run the
  current step (recommended) or stop, to reorder the steps first, since a step starts only in the order of the index.
- BR-5: A branch named: it must be on the remote of each repository of the request, hold no other request's work, and
  be the branch where this request's work is open, when it is open; then the request opens or resumes there.
  Otherwise it refuses, naming why.
- BR-6: What the instructions ask against a rule of the workspace goes to the person, once, as a file's does: the
  rule wins in this run (recommended), or the sentence is kept on purpose.
- BR-7: The product's procedure (`procedure.md`, "An argument with no `/`") says BR-1 to BR-6; the maintenance's
  `/caw-request` reads its argument the same way, with no rule of its own.
- BR-8: The summary of `/draft-prompt` offers `/new-request` with its path only, so the line copied runs as it is.

## 4. Acceptance criteria

- AC-1: `identify` gives `instructions` with the name and the words for `<name> (step2, medium)`,
  `<name> vamos para o segundo passo`, `<name>.md use a branch já aberta feat/lorem-ipsum` and a request in `to-do`;
  the name alone gives its status as before; a request already merged gives `name-finished` (unit test).
- AC-2: `identify` gives `not-found` for `2026-12-21-acme-typo (step2)`, and `text` for `fix the login page`,
  `billing-api add a logo` and `docs/acme.md fix it` (unit test).
- AC-3: `check_instructions` refuses a step done and a step the request lacks, asks the person for a step after the
  current one, and goes on for the current one (unit test).
- AC-4: `check_instructions` refuses a branch not on the remote, one of another request's work, and one that is not
  where this request's work is open; it goes on for a free branch of the remote (unit test).
- AC-5: instructions against a rule go to the person once; after the answer the run goes on (unit test).
- AC-6: a step or a branch without the person's words that name it is refused by the proof (unit test).
- AC-7: the request flow has no state never reached and no step of the program without its act (the flow's check).
- AC-8: `procedure.md`, the bullet of `/caw-request` and the summary of `/draft-prompt` say BR-1 to BR-8 (reading).

## 7. Out of scope

- Running a step out of the order of the index: the command that starts a step takes the current one; a change of
  it is another request.
- `identify` of `/new-request`, which already takes the words after a plan as the person's ideas.
- `--drop` and `--status` with words after them.

## 11. Steps and effort

### step1: a request's name with the person's instructions, in /request and /caw-request

One stage, developer: the program's reading of the argument and of the instructions, the checks of the step and the
branch they name, with their unit tests, and the three rule texts (BR-1 to BR-8). It touches:

- `components/scripts/execution-flow/execution_flow/request_actions.py` (`identify`, `check_instructions`)
- `components/scripts/execution-flow/flows/request.json` (the states of the instructions)
- `components/scripts/execution-flow/tests/test_workspace.py`, `components/scripts/execution-flow/tests/cases.json`
- `workspace/rules/skills/request/procedure.md`
- `workspace/rules/skills/draft-prompt/SKILL.md`
- `.claude/skills/caw-request/SKILL.md`

## Execution

**Done:** step1, in `fix/request-name-with-step`: 6ca6df5f took the closing board's fixed form
`<name> (<step id>, <effort>)` as the name; on the owner's correction, 2d276960 replaced it by free instructions: a
name of the index followed by any words is that request with the words as instructions; the session reads them and
gives a step or a branch only with the person's words, which the program checks (`check_instructions`: a step done or
missing refuses, a step out of the order of the index goes to the person, a branch must be on the remote, free, and
where the request's work is open); instructions against a rule go to the person; a dated name unknown to the index is
not found. The procedure of `/request`, the bullet of `/caw-request` and the summary of `/draft-prompt` say the same.

**Decisions:** the owner: target both, no rule of the maintenance's own (judged so on their request); free
instructions instead of a fixed form; a dated unknown name is not found; a step out of order is asked; a branch is
taken when it exists and is free. Running a step out of order stays out: the command that starts a step takes the
current one, so the question offers the current step or a stop.

**Acceptance:** AC-1 to AC-6 proven by the unit tests of `test_workspace.py` (`Instructions`); AC-7 by the flow's
check (no state never reached, no step of the program without its act); AC-8 by reading the three rule texts. Not
proven in a real repository: opening a request on a branch the remote already holds (`--resume`), proven by mocks
only.

**Review of the merge:** the qa (claude-opus-5-5, high) found one BLOCKER, fixed in 747b06fa: no test called the open
and the resume on the named branch; now one proves the branch and `--resume` are passed only when named. Its fixes in
the same commit: a branch missing on a second repository, the request open on that branch, a work with no request on
it, the flow's wiring of the instructions and of the way of the status, and the class run when the file runs alone.
Each new test was seen failing against a copy of the code with its rule broken.

**Checks:** `test_workspace.py` (`Instructions`, `Flows`, `Ending`, `Rules`) and `test_machine.py`, at level 3 with
the base `origin/developer`; ruff and the Markdown lint of the changed files; the validations of the merge on the sha
`/caw-merge` judges.

**Left:** none.
