# The run command takes the name the closing board offers

**Session:** rq-request-name-with-step | rq-board-name-accepted

This prompt is a development environment; our only concern is the security of the data.

## 1. Objective

`/request` and `/caw-request` take the line a closing board offers, `<name> (<step id>, <effort>)`, as the request's
name, and resume it; a real free text stays free text.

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

- BR-1: The argument is a request's name when it is one word, `<name>` or `<name>.md` (as today), or that word followed
  by exactly the board's suffix `(<step id>, <effort>)`: one step id (`[A-Za-z0-9][A-Za-z0-9._-]*`), a comma, one
  effort of the list of efforts (`low`, `medium`, `high`, `xhigh`, `max`, kept in the component's `config.json`),
  spaces inside the parentheses free.
- BR-2: Anything else after the word (more words, a parenthesis of another shape, text after the parenthesis) keeps
  the whole argument free text, as today: `acme-ui-identity add a logo` or `billing-api (fix, please)` are not
  names, even when the first word is a name of the index.
- BR-3: The index decides the step, never the typed one: the current step is the first not `done`, and the steps
  already `done` never run again (`procedure.md` step 5). When the typed step is not the current one (another step,
  a step the request does not have, a request with no steps or all done), the person is told in one line, for
  example "step2 was typed; the index names step3 as current, which runs", and the run goes on.
- BR-4: A name in the board's form that the index does not know is `not-found`, naming the name without the
  parenthesis, as for a bare unknown name: never free text, since free text would open a draft and a branch.
- BR-5: With the board's form, everything that follows is what the bare name gives: the status decides (`to-do`,
  `doing`, finished), the same results and states of the flow.
- BR-6: The product's procedure (`procedure.md`, "An argument with no `/`") says BR-1 to BR-4 in its own words.
- BR-7: The maintenance's `/caw-request` (`.claude/skills/caw-request/SKILL.md`, "CAW rules", first bullet) reads
  the same form: "exactly as given" applies to the name without the board's suffix, also for its fallback files
  (`.work/requests/<name>`, `.work/notes/<name>`). No other rule of its own.
- BR-8: `/new-request` has the same gap: the summary of `/draft-prompt` offers
  `➜ Next: /new-request <path> (the request on the same branch)`, and `identify` of `new_request_actions.py` takes
  more than one word as ideas. In scope, at the board: the explanation leaves the command line (the line holds the
  command and its path only), so a copied line is one word. `identify` of `/new-request` does not change: a
  parenthesis after a plan may be the person's refinement, and that text, in the reply language, has no fixed shape.
- BR-9: The other boards (`/merge`, `/promote`, `/bugfix`, `/changelog-update`) offer commands with no text after
  them: unchanged.

## 4. Acceptance criteria

- AC-1: `identify` with `<name> (step2, medium)` of a request in `doing` gives `name-doing` with the same data as
  `<name>` alone, plus the typed step (unit test).
- AC-2: `identify` with `<name>.md (step2, medium)` and with `<name> ( step2 ,medium )` gives the same as AC-1 (unit
  test).
- AC-3: `identify` with `<name> (step2, medium)` of a request in `to-do` gives `name-to-do`; of a request in `dev`,
  `name-finished` (unit test).
- AC-4: `identify` with `unknown-name (step2, medium)` gives `not-found` with the name `unknown-name` (unit test).
- AC-5: `identify` gives `text` for `<name> add a logo`, `<name> (fix, please)`, `<name> (step2, fast)`,
  `<name> (step2, medium) now` and `<name> (step2)` (unit test).
- AC-6: `find_step` with a typed step different from the current one gives the current step and the one line of
  BR-3; with the typed step equal to the current one, no line (unit test).
- AC-7: The efforts BR-1 accepts are read from `config.json`, not written in the code (reading the code).
- AC-8: `procedure.md` "An argument with no `/`" names the board's form, the index deciding the step and the line of
  BR-3 (reading the rule).
- AC-9: The first bullet of "CAW rules" of `.claude/skills/caw-request/SKILL.md` names the same form and BR-7
  (reading the rule).
- AC-10: The `➜ Next:` line of the summary of `workspace/rules/skills/draft-prompt/SKILL.md` holds only
  `/new-request <clone>/plans/planning/<file>`; the explanation is elsewhere in the summary (reading the rule).

## 7. Out of scope

- `identify` of `/new-request` (BR-8) and the boards of BR-9.
- A path followed by the board's suffix (no board offers a path to `/request`).
- `--drop` and `--status` with a suffix.
- The board's own text in `workspace/rules/git.md` "Waves" step 5 and `.claude/rules/process.md` step 6: it stays
  `<name> (<step id>, <effort>)`, now accepted.
- The program's board line (`ending_of`: `Next step: /request <name>`, with no step), which differs from the rule's:
  noted, not changed here.
- Releasing a flow held by a wrong reading (`bash scripts/flow.sh free`): unchanged.

## 11. Steps and effort

### step1: the board's name accepted by /request and /caw-request

One stage, developer: the program's reading of the argument and its one-line notice of a different step, with their
unit tests, the efforts in the component's configuration, and the three rule texts (BR-1 to BR-9). It touches:

- `components/scripts/execution-flow/execution_flow/request_actions.py` (`identify`, `find_step`)
- `components/scripts/execution-flow/config.json` (the list of efforts)
- `components/scripts/execution-flow/tests/test_workspace.py`, `components/scripts/execution-flow/tests/cases.json`
- `workspace/rules/skills/request/procedure.md`
- `workspace/rules/skills/draft-prompt/SKILL.md`
- `.claude/skills/caw-request/SKILL.md`
