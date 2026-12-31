# Mutation during development, kept per file

**Session:** rq-mutacao-na-etapa | rq-mutacao-por-arquivo

This prompt is a development environment; our only concern is the security of the data.

## 1. Objective

Mutation testing (small errors put in the changed lines, to see whether the tests fail) runs today only at `/merge`,
as one result for all the changed files of a project. A merge with 81 changed lines and 16 test files per error took
about 15 minutes, and its earlier result was lost because a test changed. Move the mutation to the end of each step of
`/request`, where who wrote the test still has the context to fix it, keep its result per file, and leave to `/merge`
only what has no valid result.

## 3. Business rules

- BR-1: At the end of each step of `/request`, after its tests pass and before its review, the program puts errors in
  the lines the step changed, never by the session's choice. Each survivor is answered there, as at `/merge`: a better
  test, or why it changes nothing anyone can see.
- BR-2: A mutation result is kept per source file, with that file's tests, and holds only for the lines it covered,
  while the file and its tests keep their content. A change to one file runs only that file again.
- BR-3: `/merge` mutates only the files with no valid result for every line changed since its base, a file changed in
  more than one step included, and on all those lines; the gate still requires that result for each file.
- BR-4: Each error stops at the first test that fails with it, and runs only the tests that reach its line; where the
  tool cannot tell which tests reach a line, all the tests of the file run, still stopping at the first failure.
- BR-5: The mutation does not count toward the 15 minutes after which `/request` asks the person, and runs in the
  background, without holding the session.
- BR-6: `/merge` never offers to run only some tests: the gate requires all of them. Over 15 minutes, it says what is
  left and how long it takes, and runs it or stops, as the person answers.
- BR-7: `/promote main` runs no mutation again where a valid result exists. The qa's mutation of the most important
  business rules of the release stays, as an independent check.

## 4. Acceptance criteria

- AC-1: Given a step that changed a source file and its test, when the step's tests pass, then errors are put in its
  changed lines, and each survivor is answered before the review.
- AC-2: Given a step whose mutation passed for files A and B, when only A changes afterwards, then `/merge` mutates
  only A.
- AC-3: Given a work whose files all hold a valid result, when `/merge` runs, then no mutation runs and the gate
  accepts it.
- AC-4: Given an error a test fails with, when it runs, then no other test runs for it; on a case with 16 test files
  per error, the time before and after is written in the request.
- AC-5: Given `/merge` with a list over 15 minutes, when it asks the person, then there is no option to choose tests.
- AC-6: Given a step whose tests take under 15 minutes and whose tests with the mutation take more, when the list is
  made, then `/request` does not ask the person.
- AC-7: Given a file changed in step1 and, on other lines, in step2, each with its mutation passed, when `/merge` runs,
  then the file is mutated on all its lines changed since the base.

## 7. Out of scope

- Mutation for languages with no tool today (Python, Go).
- Sharing the results between machines: they stay on the workspace that ran them.

## 11. Steps and effort

### step1: /merge without the choice of tests

Why: a bug that stops every merge that skips a test. Covers: BR-6, AC-5.

### step2: each error stops at the first test that sees it

Why: the cost of every later step; measured first. Covers: BR-4, AC-4.

### step3: the result kept per file

Why: without it, running the mutation earlier saves nothing. Covers: BR-2, BR-3, BR-7, AC-2, AC-3, AC-7.

### step4: the mutation at the end of each step of /request

Why: the change of when the mutation runs. Covers: BR-1, BR-5, AC-1, AC-6.

## Assumed decisions

- Open: rules specific to the maintenance. Decided: none. Reason: its code is Python and shell, which no mutation tool
  covers, and it gets the step's mutation when it runs the product's flows (`maintenance-flow-side`).
- Open: acceptance criteria. Decided: AC-1 to AC-7, derived from the BRs. Reason: the ideas bring only the rules.

---

## Stopped — step1 — 2026-12-31

- Built: in the flow of `/merge` (`components/scripts/execution-flow/flows/merge.json`), the question of a list over
  15 minutes (`ask-tests`) names the tests left and their time and takes two answers: `run`, all of them, or `stop`,
  which goes to the new state `say-stopped` and ends the flow with this work not entered. The guide of the component
  (`components/scripts/docs/guide/execution-flow.md`) says so.
- Criteria: AC-5: proven, `test_workspace.Flows.test_what_each_flow_never_does` (the only answers are `run` and `stop`)
  and `test_workspace.Flows.test_a_long_list_runs_whole_or_stops` (where each leads, and what the question names).
- Commits: on `feat/mutation-during-development`: 7d9472b9 fix(scripts): the merge never offers to run only some tests;
  7366a77e test(scripts): a long list of a merge runs whole or stops; fc0d4210 fix(scripts): a stopped merge says which
  work did not enter.
- Decisions: the question of `/request` keeps its choice of tests: BR-6 is only of `/merge`. Rules specific to the
  maintenance: none, as "Assumed decisions" says.
- Pending: nothing of this step.
- Warnings: none.
- Review: on 125f4ab4..7366a77e. The qa approved on 7d9472b9 and found no test of where each answer leads, added in
  7366a77e. The reviewer approved with one small fix, the text of `say-stopped` when another work had entered before,
  made in fc0d4210, which the review of step2 covers.
- Tests: from the root, `bash scripts/caw-work.sh run <work> --level 1 -- bash
  components/scripts/execution-flow/test-execution-flow.sh --tmp <clone>/tmp/eflow test_workspace.Flows`: passed.
- Next step must know: `--tmp` takes an existing folder inside the clone, outside `components/scripts/` (its `tmp/` is
  git-ignored). The errors are listed and run by `flow-tests.py` with `execution_flow/mutation.py`, only for who is in
  `mutation.by` of `config.json`; their time counts in the `seconds` of the list, and so in the 15 minutes, which step4
  changes for `/request` (BR-5).

## Stopped — step2 — 2026-12-31

- Built: each line of test of `components/scripts/execution-flow/tests-config.json` says how an error stops
  (`mutation`). vitest and jest: Stryker's own runner of that tool, on the test files of the source, only the tests
  that reach the line. .NET: the same, already the default of Stryker.NET, now said in its options. The runner of Node
  (`mutation-node.mjs`) and `ng test` (the reporter `mutation-stop.mjs`): all the tests of the file, up to the first
  that fails. A vitest or jest test that starts the code in another process, itself or through a file it imports
  (`apart`): the command, with `--bail`. `ng test` with Karma: the command as it was.
- Criteria: AC-4: proven for vitest, the runner of Node, `ng test` and a test in another process, by real runs of
  Stryker 10.3.0 and by `test_tests.KindsOfProject`; not met by jest, which runs every test that reaches the line, nor
  by Karma, which runs every test of the file. Stryker.NET 5.2.0 ran with the options on a small project, not timed.
- Time, on invented projects with 16 test files per error, on a busy machine; the same errors seen before and after:

  | Tool | Errors | Before | After |
  | --- | --- | --- | --- |
  | vitest 3 | 16 | 28.2 s, 30.5 s | 19.3 s, 16.0 s |
  | vitest 5 | 16 | 12.9 s, 16.5 s, 15.8 s | 12.3 s, 18.6 s, 13.2 s: no gain |
  | jest 30 | 15 | 29.9 s | 11.6 s |
  | the runner of Node 24 | 16 | 4.0 s | 3.8 s |
  | `ng test`, Angular 22, two errors at a time | 8 | 40.3 s | 38.2 s |

  Before, `ng test` ran four errors at a time and ended all 8 by time on that machine, the 3 survivors among them.
- Commits: on `feat/mutation-during-development`: 58d1f993 perf(scripts): each error stops at the first test that sees
  it; 6ec63d4c fix(scripts): an error stops at the first failure in every tool that can; 473ea2b7 fix(scripts): no error
  seen before is lost with the new runners; 77c82b17 fix(scripts): a command and the file that starts it may change
  together; 4e2680cb docs(scripts): the limit of a file that starts itself in another process.
- Decisions: the errors of `ng test` run two at a time. Under it a cancelled run sometimes never ended (2 of 6), so the
  reporter ends the process. The test files one after the other were tried for the runner of Node and dropped: 28 s
  instead of 1.8 s for an error that survives.
- Warnings: W-1, jest and Karma do not stop at the first test that fails: accept, by the owner. AC-4 stays not met by
  these two, a limit of the tools.
- Review: on fc0d4210, the resolution of 0022f7ea and 58d1f993..4e2680cb. The qa, in four rounds, found no stop in
  `ng test` and three cases seen before the step and lost by the new runners, each fixed; nothing left open. The
  reviewer approved with no finding.
- Tests: from the root, `bash scripts/caw-work.sh run <work> --level 1 -- bash
  components/scripts/execution-flow/test-execution-flow.sh --tmp tmp/eflow test_tests.KindsOfProject`: passed.
  In the owner's terminal, since the git facade of a session refuses their commits on a `developer` of their own, with
  `AIWP_COMPONENTS` set: `test_tests.List`, its
  `test_an_error_no_test_sees_needs_an_answer`, `test_a_better_test_sees_the_error` and
  `test_a_tool_that_breaks_holds_no_work`: passed on 62118e16.
- Next step must know: an error ended by time counts as seen by a test (`put` of `config.json`), so a busy machine can
  hide a survivor of a command; not changed here. A test that starts the code further than one import away leaves
  errors with no coverage, which count as survivors. The message of 58d1f993 describes the first form, replaced by the
  commits after it.

## Stopped — step3 — 2026-12-31

- Built: the result of the errors put in the code is kept per file, in `<data>/tests/mutation.jsonl` of the component
  `components/scripts/execution-flow/` (`results` of `execution_flow/mutation.py`, `seen` of
  `execution_flow/ledger.py`): the content of the file and of its tests, the lines that got errors, those over the limit
  and the survivors. It holds while they keep their content, for those lines only, once each survivor has its answer.
  The list of a merge asks it for each file before it groups the files of a project in one run: a file whose result
  holds gets no error, and the others run with their own tests only. The gate reads the same list.
- Built too, found by the first real run of Stryker of this step, a defect of step2: with the own runner of vitest and
  jest, an error could look unseen when a test sees it, or hide. Now an error in code that runs as its file loads
  (`const price = () => ...`) is on before that (`mutation-run.mjs`); jest runs only the test files given, by their
  paths (`mutation-jest.mjs`, a plugin of Stryker); a path with brackets (`app/[id]/page.js`) gets its errors; and when
  that runner gives no report, or a jest has `projects`, the same call puts the errors again by the command of the tests
  (`by_command` of `execution_flow/mutation.py`).
- Criteria: AC-2 and AC-3: proven, `test_tests.List.test_only_the_file_that_changed_gets_its_errors_again` and
  `test_tests.Results.test_a_file_whose_result_holds_gets_no_error_again`, and by real Stryker with vitest 3 and jest
  30. AC-7: proven, `test_tests.List.test_a_file_changed_in_two_steps_gets_errors_on_all_its_lines`. BR-2: also the
  other tests of `test_tests.Results` on what a result keeps and when it holds. BR-7: nothing to change, no promotion
  asks the program for errors (`mutation.by` of `config.json` is only `merge`), and the mutation of the qa at the
  production stays: `test_tests.Results.test_a_promotion_puts_no_error_again`.
- Commits: on `feat/mutation-during-development`: 6309de4f perf(scripts): keep the result of the errors put in each
  file; 46b134de fix(scripts): the result of a file knows only its own tests; 4711073a fix(scripts): a file over the
  limit of errors holds no work; 648cfd7c test(scripts): a session runs the tests of the list; e9198d12 fix(scripts): an
  error in code that runs as its file loads is seen again; 45e0eeab fix(scripts): each error runs the test files given,
  whatever their names; 9ed00372 fix(scripts): a runner of errors that breaks gives way to the command of the tests;
  367a87d3 fix(scripts): the errors of a jest with projects run in the environment of each.
- Decisions: the tests of a result are those the list gives the file, as BR-2 says, and not all those of its run; so an
  error that only the test of another file saw stays seen when that test changes, which the README says. The lines over
  the limit of a run count as covered and are said again each time, else such a file would get errors at every merge;
  one over the limit whole gets its errors once a run has room for it. A run whose files changed while it ran keeps no
  result. The tests of `test_tests.List` use a work branch and come back by `reset` and `clean`: the git facade of a
  session refused their `developer` and the `update-ref --stdin` of `repo-marks`, and the owner wants them run by the
  session.
  The owner decided, after the third return review: a jest with `projects` goes by the command of before step2, and the
  other projects of jest keep the faster runner.
- Pending: nothing of this step.
- Warnings: none.
- Review: on 4e2680cb..367a87d3. The qa found the result of a file tied to the tests of the others of its run, and AC-3
  not proven across runs: both in 46b134de. The reviewer found a file over the limit whole, which left the gate asking
  for its errors after the run that passed: 4711073a, approved by its return review. The review of the two commits after
  it, and its return reviews, found the cases of vitest and jest above, each reproduced with real Stryker before its
  fix: 45e0eeab, 9ed00372, 367a87d3. The last review approved with no finding.
- Tests: from the root, `bash scripts/caw-work.sh run <work> --level 1 -- bash
  components/scripts/execution-flow/test-execution-flow.sh --tmp tmp/eflow <names>`, all in a session: the 32 of
  `test_tests.List` and the 6 of `test_tests.Results` passed on 9ed00372, the 9 of `test_tests.KindsOfProject` on
  367a87d3. Real Stryker 10.3.0 on invented projects, with vitest 3.2.4 and 5.1.2 and jest 30.2.0: each case above, and
  the errors no test checks still survive.
- Next step must know: the results are of the data folder, shared by every clone, whatever the base: with `request` in
  `mutation.by` and the base of the step, a merge finds the result of each file that only one step changed. An error
  ended by time still counts as seen by a test (step2). The tests of `test_workspace` still use `repo-marks`, so the git
  facade of a session refuses them.

## Stopped — step4 — 2026-12-31

- Built: each step of `/request` puts errors in the lines it changed, from the base of the step, after its tests
  (`mutation.by` of `config.json` of `components/scripts/execution-flow/`). In its flow (`flows/request.json`) the
  state of the tests has the result `survived`: `survivors` takes an answer for each one, `save-answers` keeps each
  why, and the list is made again, where the errors are put again if a test changed. The commit and the review come
  after it. Their time is out of the 15 minutes after which `/request` asks (`mutation.outOfTheTime`), said apart in
  the list, and the state of the tests tells the session to run `prove` in the background when there are errors.
- Built too, so that no answer or missing error is lost on the way to `/merge`: the reviewer of a step gets every why
  that holds, and the one of the merge does for a request with no steps, which has no review of its own
  (`answers_of_now` of `execution_flow/tests_of.py`); a tool that broke in a step is said again at the merge, which
  then has the tests of those files read; a test a protection barred and the person went on without is out of the list
  and of the errors (`--without` of `flow-tests.py`).
- Criteria: AC-1: proven, `test_tests.List.test_a_step_of_a_request_puts_errors_in_its_own_lines_out_of_its_time` and
  the first two tests of `test_workspace.Survivors`, in parts and not as one run of the whole flow. AC-6: proven, the
  same test of the list and `test_workspace.Barred.test_the_time_of_the_errors_is_said_apart`. BR-5: the background is
  an instruction to the session in the state of the tests; no test can prove that it is followed.
- Commits: on `feat/mutation-during-development`: 4a4ff001 feat(scripts): the errors are put in the code at the end of
  each step of a request; 47e67445 fix(scripts): a request goes on past a barred test with its errors still put;
  918eef2b fix(scripts): a merge says the files whose errors a step could not put.
- Decisions: a better test made for a survivor is not committed at that state: it goes back to the list and is
  committed with the step. When the person chooses only some tests over 15 minutes, no error is put, since the errors
  wait for every test: the merge puts them. The maintenance has no mutation of a step: `/caw-request` runs no flow,
  and its code is Python and shell.
- Pending: nothing of this step.
- Warnings: none.
- Review: the qa approved 4a4ff001, with one gap in the answers that reach the merge and two small defects; all in
  47e67445, with a question that came back with no end after a barred test, found by the developer. The reviewer
  approved 4a4ff001 and 47e67445 with five small fixes, made in 918eef2b with one more defect found by the developer,
  the tool that broke in a step and was not said at the merge. 918eef2b is after the review of the step: the one of
  the merge covers it.
- Tests: from the root, `bash scripts/caw-work.sh run <work> --level 1 -- bash
  components/scripts/execution-flow/test-execution-flow.sh --tmp tmp/eflow-<x> <names>`, all in a session, in four
  parts at the same time: `test_tests.List`, `Results` and `KindsOfProject`; `test_workspace.Survivors`, `Flows`,
  `Ending`, `Barred` and `Prove`; `test_asks.Words` and `Delivery`; `test_machine.FreeText`, `Program` and `Token`:
  the 101 passed on 918eef2b. No real Stryker ran in this step: the tests use the invented tool of
  `tests/fake-mutation.py`.
- Next step must know: no step is left; the merge comes next, with both changelogs. The translations of the README of
  the component, when there are any, wait for the promotion.

---

## Execution

**Done:** four steps in `feat/mutation-during-development`, in the component `components/scripts/execution-flow/`.
step1 (7d9472b9, 7366a77e, fc0d4210): the question of `/merge` over 15 minutes takes only `run` or `stop`. step2
(58d1f993 to 4e2680cb): each line of test of `tests-config.json` says how an error stops: Stryker's own runner of
vitest and jest, only the tests that reach the line; the runner of Node and `ng test`, all the tests of the file up to
the first that fails; a test in another process, the command with `--bail`. step3 (6309de4f to 367a87d3): the result
of the errors kept per file in `<data>/tests/mutation.jsonl`, which holds for its lines while the file and its tests
keep their content, so a merge puts errors only in the files with no result that holds; the fixes of vitest and jest
that its real runs of Stryker found. step4 (4a4ff001, 47e67445, 918eef2b): each step of `/request` puts errors in the
lines it changed after its tests, with the states `survivors` and `save-answers`, their time out of the 15 minutes; the
answers reach the reviewer of the step, and of the merge for a request with no steps; a tool that broke in a step is
said at the merge; a test the person went on without is out of the errors. At the merge, 69790055 brings `developer`
in (the work of `flow-no-dead-ends` on the same files): the tests that wait for a barred one leave the list with it,
but the errors, which wait for it no more; a preparation of the errors that breaks reads no output of a run that never
was. 7bc3289c: both changelogs. 7724da31, what the qa of the merge found: the question on a barred test says that
the errors still run with the tests left, and the test of the errors without it checks the whole answer.
6258aacd, what the review of the merge found: the README says the same. The review approved the merge.

**Decisions:** the owner accepted W-1 of step2 (jest and Karma do not stop at the first test that fails) and decided in
step3 that a jest with `projects` goes by the command of the tests. Assumed: no rules specific to the maintenance
(`/caw-request` runs no flow); the errors of `ng test` two at a time; a better test for a survivor committed with the
step; when the person chooses only some tests of a request, the merge puts the errors.

**Acceptance:** AC-1 by `test_tests.List.test_a_step_of_a_request_puts_errors_in_its_own_lines_out_of_its_time` and
`test_workspace.Survivors`; AC-2 and AC-3 by `test_tests.List.test_only_the_file_that_changed_gets_its_errors_again`
and `test_tests.Results.test_a_file_whose_result_holds_gets_no_error_again`, and by real Stryker with vitest 3 and jest
30; AC-4 by real runs of Stryker 10.3.0 and `test_tests.KindsOfProject`, its times in step2, not met by jest and Karma
(W-1); AC-5 by `test_workspace.Flows`; AC-6 by the test of AC-1 and
`test_workspace.Barred.test_the_time_of_the_errors_is_said_apart`; AC-7 by
`test_tests.List.test_a_file_changed_in_two_steps_gets_errors_on_all_its_lines`. BR-5's background is an instruction
to the session, proven by no test. Not run as one whole flow; no real Stryker in step4.

**Checks:** the tests named by `execute-before-commit.sh` with the base `origin/developer`, at level 3, all by the
session, in four parts at the same time: `test_tests.py` whole, `test_workspace.py` (every class), `test_asks.py` and
`test_machine.py`, 167 passed on 7bc3289c, and the 17 of what 7724da31 changed, on it; ruff and the Markdown lint of
the changed files; the validations of the merge.

**Left:** an error ended by time counts as seen by a test (step2); a test that starts the code further than one import
away leaves errors with no coverage; the results stay on the machine that ran them (out of scope).
