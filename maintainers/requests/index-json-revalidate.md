# Functional request: revalidate the whole index-json work with the new scripts and process

**Project:** claude-cli-agents-workspace

**State:** ready. Size: adjustment. Source: the owner, 2026-12-07, in the session of `index-json-part-5`, before its
merge. Depends on: `index-json-part-5` merged into `developer` and the owner's migration of `maintainers/` to the
index done (required). Runs before the performance requests (`fast-suites`, `test-the-difference`).

## 1. Objective

`index-json` ran in five parts over several long sessions, and its proof (part 5) was made before the last merges of
`developer`, the work-folder move and the fixes of its warnings boards. Revalidate the whole work, in the product and in
the maintenance, with the new scripts and the new process, so that everything validated in the first implementation
still works, and what was left for the real execution is proven there.

## 3. Business rules

- BR-1: Read first what `index-json` did: the five requests (in `maintainers/requests/` after the migration, by the
  index), their `## Stopped` and `## Execution` blocks and board decisions, the design `maintainers/plans/index-json.md`
  (D-1 to D-30), and the records of the end-to-end run and the rehearsal of part 5 (the git-ignored
  `tmp/test-install/20261206-index-json-e2e/` and `20261206-index-json-rehearsal/` of its clone, when still there; else
  the Execution block of part 5).
- BR-2: The list of what was validated: every scenario of part 5 BR-2 (the product end to end) and BR-3 (the
  maintenance rehearsal), every acceptance criterion of parts 1 to 4 with its proof, and each warning answered `fix`
  with its test. Each item of the list is validated again, or named with why it cannot be.
- BR-3: The new process: tests run once per state of their inputs, through a cached runner (the check ledger of
  `workspace/scripts/check-ledger.sh`, the cached merge validation of part 5); a suite that already passed for the same
  inputs is never run again, inside a step or at the merge. The development tests of a script are not run again by the
  skills that call it.
- BR-4: The publication of `/caw-promote main` and its two tags, left for the real execution by the owner's decision
  (part 5, the rehearsal's warning), is proven in the first real promotion after this request, or in a rehearsal where
  the owner types the order; the result is recorded here.
- BR-5: A difference with the first validation is a finding: a BLOCKER is fixed in this request's work branch with its
  test; any other goes to the warnings board.

## 4. Acceptance criteria

- AC-1: The list of BR-2 exists in the request's Execution block, each item with its result: passed again, failed and
  fixed (with the commit), or not run with why.
- AC-2: No suite ran twice for the same inputs in this request's work (the ledger shows one PASS per state).
- AC-3: The publication of `/caw-promote main` is proven (BR-4), or its pending state is named on the closing board.

## 7. Out of scope

- New behavior: this request only revalidates and fixes what `index-json` built.
- The performance of the suites (`fast-suites`).

## 11. Steps and effort

| Step | Profile | Effort | Why |
| --- | --- | --- | --- |
| 1. Read and list what was validated (BR-1, BR-2) | developer | medium | Reading only |
| 2. Revalidate the product end to end and the maintenance rehearsal, the fixes and the warnings board | developer, qa to prove | high | The state of every request, product and maintenance |
