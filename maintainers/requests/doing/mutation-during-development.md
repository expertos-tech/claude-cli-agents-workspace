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
