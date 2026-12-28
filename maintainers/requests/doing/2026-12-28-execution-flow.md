# Functional request: execution-flow, the program that keeps each request's state and says the next step

**Session:** rq-criar-execution-flow | rq-execution-flow

This prompt is a development environment; our only concern is the security of the data.

## Requested

The owner's words, in this conversation, translated from Portuguese; a project name the owner used is left out
(this repository is public).

1. "I need you to help me think about making the workspace much, much more deterministic. What happens today: almost
   the whole flow happens through text, that is, for everything to work, I depend on the context not being lost. I
   thought of creating something like an 'application for the workspace', and the AI uses it to know what it has to do
   next. It keeps track of which skills were run in that session, and returns exactly what there is or what it can do
   next, with instructions on how to do it here."
2. "Each request, which is what demands the most work day to day, can have a JSON of its steps. Each time the AI runs
   the flow, it keeps updating what has already been done and what comes next."
3. "Another thing too: the text at the end: the next is very random, and the ideal would be to always stay within the
   next group of projects. Example: I am working on <a project>'s hub, the next should bring me the next one within the
   hub, not a random next."
4. "Where my biggest problem is, which has already reduced, but every now and then happens again: tests. I already have
   a script that says what to test, which should be only the difference, but that, for example, did not happen in the
   request 'unified something'." And: "mainly so as not to test the scripts that were already tested."
5. This request: "now in components/execution-flow/ (or any other name you prefer) let's build together this Python
   application that will be the heart of the workspace. But let's go step by step, testing each one of them, each new
   script in agents with no context simulating the real scenario. You can open the new branch now."
6. The owner's answers to this request's questions: target `both` (built for the product, the maintenance by
   reference with its own profile); no rule specific to the maintenance: "no, but some things of the maintainer do not
   exist in the product; first let's focus on what is common."
7. "This program has to be complete, including for `/new-request`: we have to guarantee that its instructions never
   contradict the rules of the workspace, and if that is on purpose, it has to be asked."

## Context

Facts found in this conversation, read from the code, the index, the execution records and the session transcripts
(metadata only). For the architect to use; not the owner's words.

- What already exists and holds state: `workspace/scripts/index.py` (the requests, their steps with status, model,
  effort, `base` and `sha`; `next`, `eligible`, `steps-left`, `progress`); `workspace/scripts/run-record.py` (each
  command run for a work branch, with its result, the commit it ran on and whether the tree was dirty);
  `workspace/scripts/aiwp-gate.sh` (phase 2 of a merge resumes from the state of the destination); the
  `UserPromptSubmit` hook (`session-title.py`) records each `/merge`, `/promote`, `/bugfix` the person types;
  `workspace/scripts/execute-before-commit.sh` prints the test rules and the diff, and names no test: the model picks
  them. Nothing joins these into "you are here, do this".
- The standalone components live in `components/scripts/<name>/` (each with its README, its page in
  `components/scripts/docs/guide/`, tests that take `--tmp` and use one repository pair brought back by git,
  `repo-marks`). Nobody uses them until the owner authorizes it. `aiwp-cmds` there has one profile per side
  (`profiles/product.json`, `profiles/maintenance.json`).
- Compaction: Claude Code re-attaches after a compaction only the first 5,000 tokens of each skill invoked (25,000 in
  all), and a file read with the Read tool is not kept. `/merge`, `/promote`, `/request` and `/bugfix` of the product
  are longer than that, so their last sections (the end of the operation, the session name) are the part cut.
  Over 45 days of this repository's sessions: 86 compactions in 53 of 192 sessions; 74 happened while `/caw-request`
  or `/caw-merge` was running.
- Hooks available: `SessionStart` with source `compact` can add up to 10,000 characters of context; `Stop` can block
  the end of a turn with a reason (Claude Code lets the turn end after 8 blocks in a row); `UserPromptSubmit` and
  `UserPromptExpansion` see a typed `/name`, and `PreToolUse` on `Skill` sees one the model invokes; `PostToolUse`
  can add context; tool hooks also fire for subagents, with their `agent_id`; a skill can run a command before the
  model reads it (`!` injection, with `${CLAUDE_SESSION_ID}`).
- The "next" of the closing boards: the product's rule (`workspace/rules/index.md`) offers the first eligible request
  across every group. In a real installed workspace, 8 of 35 comparable closing boards of a merge offered a request of
  another project than the one just merged. `index next <group>` already exists but the skills call it with no group;
  projects are grouped only by `focus`, and no file declares groups of projects. A project whose requests are all
  ideas with open decisions (`ready` false) has no next at all.
- Tests: in the request `aiwp-cmds-unified`, the 459 parity scenarios ran 4,593 times over 109 rounds of the owner's
  terminal runner (about 18 hours), five rounds of the whole matrix ran after the owner's order of 2026-12-27 "do not
  test what was already tested", and subagent briefs said "the existing suites pass". The request itself asked for
  every scenario on the final code (its AC-12). In the active window of about 48 hours, tests took about 41 % of the
  time, the model's work without a test running 36 %, and waiting 23 % (the session idle, the runner stopped, a
  subagent stuck on one command for hours, most likely a permission prompt nobody answered).
- The sequences of skills seen: `/caw-request` then `/caw-merge` (60 times), `/caw-new-request` then `/caw-merge` (33),
  `/caw-request` then `/caw-request` (23), `/caw-draft-prompt` then `/caw-new-request` (13).

## 1. Objective

A Python program, `execution-flow`, that makes the workspace deterministic where its flow is a sequence: it keeps each
request's state as JSON of its steps, updated as the AI runs the flow, and answers what was done, what comes next and
how to do it, the next always within the group of projects being worked on. It covers, by the end of this request,
every skill that is a sequence, and checks that a request and the briefs written from it never contradict the
workspace's rules unless the person decided it. Its first job is the owner's biggest pain, tests: a test that passed on
content that has not changed since is never run again. Built step by step with the owner, as a component of
`components/scripts/`, for the product and the maintenance alike; nobody uses it until the owner authorizes it.

## 2. Users

| User or system | What it does |
| --- | --- |
| The AI session (later, once wired) | Calls the entry by its path with arguments: asks what to test, records a run, marks a step done, asks the next step and the next request, checks a request or a brief before saving or sending it |
| The person (the owner here) | Reads the state and the next step; orders a test run again (`--again`); answers each contradiction kept on purpose; validates each step of this request before the next |
| A model with no context | Reads a request or a brief against the rules and returns its findings in the fixed form the program demands |
| A hook (later, once wired) | Prints the short "where you are" text after a compaction |
| The `qa` agents with no context | Prove each new or changed script from its `--help` and inputs alone, in a simulated real scenario |

## 3. Business rules

- BR-1: The program is a component of `components/scripts/`, `components/scripts/execution-flow/`, written in Python
  with the standard library only: one entry a caller runs by its path (`execution-flow.py`, with `--help`) and behind
  it a package of small modules, one responsibility each, every module usable alone with its docstring and an example
  (the convention of `components/scripts/docs/components.md`). Files under 1000 lines, functions under 100. It has its
  `README.md` (what it is, what it holds, what it does not meet yet), its page in `components/scripts/docs/guide/`, and
  a row in `components/scripts/README.md`, each updated by the step that changes what they describe.
- BR-2: Nobody uses it until the owner authorizes it. This request changes nothing of `workspace/`, `tests/`,
  `.claude/` or `install.sh`; wiring the skills, rules and hooks to it is a later request.
- BR-3: Every place is an input: the repository, the data root where it keeps what it writes, the profile, the rule
  folders, the path of each other component it uses. Nothing is inferred from where the program lives or from the
  folder it runs in. Another component (`change-control`, `index`, `run-record`) is used by its entry, the path given
  as input, its output and exit code read; never imported, never copied.
- BR-4: Target `both`: one program for the product and the maintenance. A profile per side (`product`,
  `maintenance`, as `aiwp-cmds` has) gives only places and names (folders, command names such as `/request` and
  `/caw-request`); no logic belongs to one side. What only the maintainer has comes in a later request.
- BR-5: The test ledger. A test is its command (the argument list) and the content of the paths it covers (D-1). A run
  that ended with exit 0 is recorded with the fingerprint of that content. A later run of the same command over the
  same content is skipped: the command does not run, the output names the earlier pass (its date, work, commit) and
  the exit is 0. The fingerprint is taken from the content of the files (committed, staged, modified or untracked),
  never from a commit or a branch, so a pass holds across clones, branches and merges: a script tested in one request
  and merged unchanged is not tested again in the next.
- BR-6: A failed run is recorded and never makes a later skip. A pass is recorded only when the covered content is the
  same before and after the run; otherwise the output names the files that changed and records nothing. `--again`
  runs the test and records it whatever the ledger holds (the owner's order).
- BR-7: Sessions running at the same time lose no record of the ledger, of a request's state or of a check, and never
  read a half written file.
- BR-8: The test plan of a change: the tests `change-control` names for the diff given (the working tree, or against a
  base), minus the ones the ledger skips. Each test to run is named with why; each skipped one with its earlier pass;
  nothing else is added: never a whole suite or matrix because it exists or because a request lists it. The plan
  estimates its time from the durations the ledger recorded, names the tests with no recorded duration, and when the
  estimate is over 15 minutes it ends with a line that says to ask the owner first, with an exit code of its own.
- BR-9: A flow's state: a JSON of its steps (each with its id, status, when it changed and what proves it), updated as
  the flow runs; for `/request`, one per request. `status` returns what was done and what comes next; `next` returns
  the next step with how to do it (the command to run, with its arguments). The steps of a flow come from the profile
  (D-4); what a step needs to count as done follows D-3; where the JSON lives follows D-2.
- BR-10: The next request stays within the group of projects being worked on (the group as D-5 decides). With none
  eligible in that group, it says so and names each request of the group that is held, why (an idea with decisions
  open, a predecessor not done, a request it must not run with in progress) and the command that unblocks it; it
  never offers a request of another group unless the caller asks for every group.
- BR-11: Deterministic: the same inputs and the same state give the same output, byte for byte, sorted, with no clock
  in it but the dates recorded. Every command prints text, and JSON with `--json`.
- BR-12: The short "where you are" text of a flow (the request or operation, its step, what was done, the next step and
  its command) fits in 10,000 characters, the most a `SessionStart` hook may add after a compaction.
- BR-13: The process of this request: one step at a time; each step ends paused for the owner to validate it before the
  next one starts. Each new or changed script is proven by agents with no context, who get only its `--help`, its
  inputs and a simulated real scenario (a throwaway workspace or the repository pair), never the code or the
  developer's conclusions; their findings are fixed before the pause.
- BR-14: Tests of this request: what passed and did not change is never run again; only the tests of what a change
  touched run, by name; never a whole suite or matrix because a request lists it; a round over 15 minutes asks the
  owner first. The component's tests take the folder they write in as input (`--tmp`), use one repository pair built
  once and brought back by git (`repo-marks`), never a git repository per test, and use invented data (`acme`,
  `billing-api`).
- BR-15: Complete: by the end of this request every skill of the table "Skill flows" has what the table gives it: a
  flow of its own (a flow file per skill, its state and its next), only its save or close step (the fact it leaves,
  recorded), or nothing. The build stays one step at a time; complete is the end of the request, not its first step.
  A skill of the skills folder given that the table does not classify is named by a check of the program, so a new
  skill is never left out in silence.
- BR-16: The rules check of a request. Before a request is saved by `/new-request`, by `/draft-prompt` when it feeds
  one, at the birth of a loose request, and at a change of a request in `doing`, its instructions are checked against
  the workspace's rules (the rule folders the profile gives: the product's rules and the person's own rules). A
  contradiction is never saved in silence: it is corrected, or, when it is on purpose, the person is asked (through the
  question skill) and the answer is recorded in the request as an exception that names the rule (file and section),
  the reason and its reach (the BR, AC or steps it covers), with the question and the answer and their date. Nobody but
  the person answers it; an agent's answer is no exception.
- BR-17: What is guaranteed and how. Guaranteed by code: the declared patterns of the rules (D-7) are found with
  certainty; an exception lacking its rule, reason, reach or recorded answer is refused; the save does not go on
  without a valid reading of meaning for the current content. A contradiction of meaning is found by a model with no
  context, launched by the session, never by the program, whose result the program demands in a fixed form: for each
  finding, the rule (file and section), the line of the request quoted verbatim and the verdict (`contradicts`,
  `consistent`, `exception`). The program checks the form (the quoted line is in the request, the section exists in
  the rule file, every finding `contradicts` has a correction or an exception) and records the reading with the
  fingerprints of the request and of the rule sections it was made on. That the reading found every contradiction is
  a required, recorded judgement, not a guarantee: no script alone finds every contradiction, and the README says so.
- BR-18: A brief written from a request (to a subagent of a step, a review, a test) is checked the same way and
  carries the request's recorded exceptions; a brief that repeats a line found contradicting with no exception, or
  leaves out a recorded exception, is refused.
- BR-19: The rules change after a request is written: the check runs again when the request starts, when each step
  starts and when a brief is built from it, and only on what changed since its last recorded reading: the lines of the
  request that changed, the rule sections whose content changed. Nothing changed on either side: the last reading
  holds and no new one is asked.

## 4. Acceptance criteria

- AC-1: Given a test command that passed over covered content F, when the same command is asked over the same content
  from another clone or branch, then it is skipped, the command does not run, the output names the earlier pass and
  the exit is 0.
- AC-2: Given that pass, when a covered file is modified (committed or not) or a new untracked file appears in a
  covered folder, then the test runs.
- AC-3: Given the last recorded run of a test failed, when it is asked again over the same content, then it runs.
- AC-4: Given a recorded pass over unchanged content, when it is asked with `--again`, then it runs and is recorded.
- AC-5: Given a test running, when a covered file changes before it ends, then no pass is recorded and the output
  names the file.
- AC-6: Given two processes recording at the same time in the same data root, when both end, then both records are
  kept and each file reads as valid JSON.
- AC-7: Given a diff for which `change-control` names three tests, one of them passed over unchanged content, when the
  test plan is asked, then it lists the other two to run, each with why, and the first as skipped with its earlier
  pass, and no other test.
- AC-8: Given recorded durations whose sum for the tests to run is over 15 minutes, when the plan is asked, then it ends
  with the line to ask the owner first and its own exit code; a test with no recorded duration is named as unknown.
- AC-9: Given a request's flow state with its first two steps done, when `status` and `next` are asked, then `status`
  lists the two steps done and the next one, and `next` returns that step with its command and arguments.
- AC-10: Given the same flow state under the `product` and the `maintenance` profiles, when `next` is asked, then both
  return the same step, differing only in the places and command names the profiles give.
- AC-11: Given eligible requests in two groups, when a request of the first group closes and the next is asked, then
  the next is of the first group; given none eligible in that group and one held as an idea with open decisions, then
  the output names it, why it is held and the command that unblocks it, and offers no request of the other group.
- AC-12: Given a flow's state, when the "where you are" text is asked twice, then both outputs are identical and at
  most 10,000 characters, holding the request or operation, its step, what was done and the next command.
- AC-13: Given each entry command run from an unrelated folder with its inputs given, then it works only on the paths
  given, and `--help` names every input and exit code.
- AC-14: Given the work branch of this request, when its diff from its base is read, then it touches only
  `components/scripts/` and this request's own files.
- AC-15: Given a request whose acceptance criterion asks for every scenario on the final code, and a declared pattern
  of the testing rule that matches it, when the save check runs, then it fails naming the rule (file and section) and
  the quoted line, and the save does not go on.
- AC-16: Given the same request with an exception naming that rule, a reason, a reach and the person's recorded
  question and answer, when the save check runs, then it passes and lists the exception.
- AC-17: Given an exception missing its rule, its reason, its reach or its recorded answer, when the check runs, then it
  refuses naming the missing field.
- AC-18: Given no recorded reading of meaning for the current request and rule sections, when the save check runs, then
  it refuses; given a reading whose quoted line is not in the request verbatim, whose section is not in the rule file,
  or with a finding `contradicts` left with neither correction nor exception, then it refuses naming it.
- AC-19: Given a recorded reading and nothing changed in the request or in the rule sections in scope, when the check
  runs at the request's start or a step's start, then it asks no new reading; given one rule section changed, then it
  asks a reading only of that section; given only request lines changed, only of those lines.
- AC-20: Given a request with a recorded exception, when a brief built from it leaves the exception out, or repeats a
  line found contradicting with no exception, then the brief check refuses it.
- AC-21: Given a declared pattern whose rule section changed since the pattern was written, when the check runs, then it
  reports the pattern as stale, naming the rule and section, and fails until it is reviewed.
- AC-22: Given a skill in the skills folder given that the table "Skill flows" does not classify, when the program's
  check of the flows runs, then it names that skill and fails.
- AC-23: Given the flow file of a skill the table marks `flow`, when `next` is asked on a state of that flow, then it
  returns its next step with its command; proven by the step that builds that flow, on that flow alone.

## 7. Out of scope

- Wiring the program into the skills, rules, hooks or the session index of either side (a later request, once the
  owner authorizes its use); the skill changes that call the rules check are part of that wiring.
- Changing `workspace/scripts/index.py`, `run-record.py`, `execute-before-commit.sh`, any other script of `workspace/`
  or `tests/`, or the text of any rule file; the components it uses are called as they are.
- Replacing the index as the store of a request's status (`to-do`, `doing`, `dev`...): the index keeps it.
- What only the maintainer has (the git flow's publications, the promotion boards, the maintenance's layers as rules
  of their own): a later request.
- The program launching a model: the session launches the reading of meaning; the program only demands and checks its
  result.
- Sharing the ledger between machines; finding by tracing what a test opens which files it depends on; invalidating a
  pass when a tool or interpreter version changes (`--again` covers it).
- Running again, on the final code, the tests of the steps already proven.

## 8. Destination (optional)

A new component of this repository's standalone scripts: `components/scripts/execution-flow/` (the owner offered
`components/execution-flow/` or another name; the folder of the standalone scripts keeps its conventions: D-6).

## 10. Language (optional)

Python 3, standard library only, like `change-control`: the program runs wherever the workspace runs, with nothing to
install.

## 11. Steps and effort

Each step is developed, then proven by `qa` agents with no context (BR-13), then paused for the owner.

### step1: the test ledger: skip what passed and did not change

Why: the owner's biggest pain, alone and checkable on its own: a test command run through the ledger runs only when
its covered content changed or its last run failed. Covers: BR-1, BR-2, BR-3, BR-5, BR-6, BR-7, BR-11, BR-13, BR-14,
AC-1, AC-2, AC-3, AC-4, AC-5, AC-6, AC-13, AC-14.

### step2: the test plan of a change

Why: joins what `change-control` says a diff needs with the ledger, so a session gets only the tests to run, by name,
with the time estimate and the 15-minute stop. Covers: BR-8, BR-11, BR-14, AC-7, AC-8, AC-13.

### step3: the rules check of a request before it is saved

Why: the other half of the tests pain (a request that orders what the rules forbid), checkable alone on a request file:
declared patterns, the fixed form of the reading of meaning, the exceptions answered by the person. Covers: BR-3,
BR-7, BR-11, BR-16, BR-17, AC-15, AC-16, AC-17, AC-18, AC-21.

### step4: the check of a brief and the check again when rules change

Why: the briefs repeated the request in the real case; and a request written before a rule changed must be read again
on what changed only. Covers: BR-18, BR-19, AC-19, AC-20.

### step5: a request's flow state and its next step

Why: the JSON of a request's steps, `status` and `next` with the command to run, and the two profiles that carry the
flow of each side. Covers: BR-4, BR-9, BR-11, AC-9, AC-10, AC-13.

### step6: the next request within the group

Why: ends the random next of the closing boards, on top of the index's eligibility. Covers: BR-3, BR-10, BR-11, AC-11.

### step7: the "where you are" text after a compaction

Why: the short text a hook can add when the context is lost, built from the state of any flow. Covers: BR-11, BR-12,
AC-12.

### step8: the flows of `/merge`, `/promote` and `/bugfix`, and the check of the table

Why: the operations most cut by a compaction, each its own flow file; the check that no skill is left unclassified.
Covers: BR-9, BR-15, AC-22, AC-23.

### step9: the flows of `/new-request`, `/draft-prompt` and `/changelog-update`, and the save steps

Why: the flows that write requests and plans, with the rules check of step 3 as one of their steps; the save or close
step of `/commit`, `/archive` and `/bug-report`. Covers: BR-9, BR-15, BR-16, AC-23.

### step10: the flows of `/normalize-projects`, `/import-workspace` and `/docker-deploy`

Why: the long sequences used less often, last by value. Covers: BR-9, BR-15, AC-23.

## Skill flows

The skills of `workspace/rules/skills/`, and what this request gives each one (BR-15).

| Skill | Gets | Why |
| --- | --- | --- |
| `/request` | flow | the steps of a request: open, step start, work, tests, commit, step done, close |
| `/merge` | flow | its phases: tests and validations, review, warnings, push, merged |
| `/promote` | flow | qa and main: validations, version commit, publication, review, close |
| `/bugfix` | flow | the fix opened and worked, then its publication and its ways down |
| `/new-request` | flow | target, questions, writing, rules check, index entry, save on a branch |
| `/draft-prompt` | flow | organize, plan, index entry, save; `--drop` |
| `/changelog-update` | flow | clone, request in `doing`, numbering, check, merge |
| `/normalize-projects` | flow | analysis, plan approved, migration by checkpoints, `qa`, test with the person, merge |
| `/import-workspace` | flow | scan, rounds of classification, plan confirmed, copies, requests created |
| `/docker-deploy` | flow | the reference, the images tagged for rollback, the update, the check |
| `/commit` | save step | the commits it leaves are the fact other flows read |
| `/archive` | save step | one listed commit and its push |
| `/bug-report` | save step | the report written (`--gather` included) |
| `/validate` | none | a one-shot check; its runs go through the ledger |
| `/push`, `/local-env`, `/my-docker`, `/run-tools` | none | one-shot actions |
| `/pilot`, `/rules`, `/rename-workspace` | none | a setting or a view, no sequence |
| `/question` | none | the way to ask; the rules check uses it for exceptions |
| `/profile`, `/profile-dev`, `/profile-architect`, `/profile-qa`, `/profile-reviewer` | none | one task in a role, judgement; a flow step may name them |

## Decisions

- D-1: What a test covers, the content whose change makes it run again.
  - (a) Paths given by the caller (`--covers`, required); step 2 fills them: the top folder of the test's file (its
    component or package) and the paths `change-control` names as what the test depends on.
  - (b) The test's top folder by default, `--covers` only to add paths.
  - (c) The whole repository: safe, but any change anywhere runs every test again.
  - Recommendation: (a). Explicit and simple to check; the top folder catches a change of any file of the component,
    and the dependencies outside it come from the program that already finds them. (b) silently misses a dependency
    outside the folder; (c) gives back the pain this request removes.
- D-2: Where the ledger, the flow states and the records of the rules check live.
  - (a) A git-ignored data root given as input (`.work/execution-flow/` on both sides), shared by every clone of the
    machine; a change of status is a file write, never a commit. The exceptions the person answered stay in the request
    file, committed with it.
  - (b) In the index of the requests, committed: each change of a step's status is a commit.
  - (c) In the work branch, committed with the work.
  - Recommendation: (a). The flow changes state many times per step; a commit each time is noise and conflicts. Lost
    data costs only a test run again, a reading asked again or a state read again from the facts, never a wrong skip.
- D-3: What makes a flow step count as done.
  - (a) The AI declares it (`done <step>`), as the owner described (the skills run in the session).
  - (b) The program checks the fact where one exists (a commit made, a pass in the ledger over the current content, the
    request's status in the index, the clone open, a valid rules check) and takes the AI's word only for a step with no
    fact (the owner's validation).
  - Recommendation: (b). The state then survives a compaction or a wrong declaration and is read again from the work
    itself; the JSON keeps only what no fact holds.
- D-4: Where the sequence of a flow's steps is defined.
  - (a) A JSON flow file per skill and side, named by its profile (the steps, their order, the command of each).
  - (b) Written in the program's code.
  - Recommendation: (a). The two sides already differ in names and commands, and a change of the process is then a
    change of data a human reads, not of code.
- D-5: What a group of projects is.
  - (a) The parent folder, in the projects' folder, of the repositories of the request just worked (`projects/acme-hub/
    billing-api` belongs to `acme-hub`); in the maintenance, its one repository is its group.
  - (b) A file in the custom layer that declares the groups.
  - (c) The `focus` of the index.
  - Recommendation: (a). It is a fact of the layout, asks for nothing new, and matches the owner's example; a declared
    file can come later only if a real case needs it. `focus` is set per request, not per project.
- D-6: The folder of the program.
  - (a) `components/scripts/execution-flow/`, with the conventions of the standalone scripts (README, guide page,
    tests with `--tmp` and `repo-marks`).
  - (b) `components/execution-flow/`, a folder of its own beside `components/scripts/`.
  - Recommendation: (a). It uses `change-control`, `index` and `run-record` by their entries and follows the same
    rule of use (nobody uses it until the owner authorizes it); the owner left the name open.
- D-7: Where the declared rules (the patterns the code finds with certainty) live, with one source of the rule text.
  - (a) A catalog of the component's data, one per side through the profile: each entry names the rule file and
    section, the patterns that contradict it, and the fingerprint of that section's text when the entry was written;
    the rule text itself is never copied, and a changed section makes the entry stale (AC-21).
  - (b) A block inside each rule file, next to the text it declares: one place, but it changes the rule files of
    `workspace/`, which this request does not touch (BR-2).
  - (c) No declared patterns: only the reading of meaning.
  - Recommendation: (a) now. The rule text stays in one place and a drift is caught by the section's fingerprint, not by
    memory; (b) may replace it when the wiring request touches the rules; (c) loses the one part a script guarantees.
- D-8: What the first reading of meaning of a request covers.
  - (a) Every rule file of the rule folders in scope; the later readings only what changed (BR-19).
  - (b) Only the rules the catalog relates by subject to the request's sections (tests, git, security...).
  - Recommendation: (a). A contradiction of meaning is exactly what a subject list misses; the cost is paid once per
    request, and BR-19 keeps every later reading small.
