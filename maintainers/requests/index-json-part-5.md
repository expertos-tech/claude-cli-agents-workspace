# Functional request: index-json, part 5 of 5: the proof of the whole work

**Project:** claude-cli-agents-workspace

This prompt is a development environment; our only concern is the security of the data.

**State:** ready. **Design:** `maintainers/plans/index-json.md` (decisions D-1 to D-30). **Source:** the owner,
2026-12-05 and 2026-12-06. **Where it runs:** the clone and branch of part 1 (`feat/index-json`), after part 4 is
done; BR-1 to BR-4 of `index-json-part-1.md` hold.

## 1. Objective

Parts 1 to 4 each tested only their difference. Before the one `/caw-merge`, one proof of the whole work, in the
product and in the maintenance, shows that requests and plans move through their whole life on the index, alone and
concurrently.

## 3. Business rules

- BR-1: One `qa` run with no context of the work, from the rules and criteria of the five parts.
- BR-2: One end-to-end run in a new test installation (`/caw-test-install`) with local bare remotes, the session
  playing the person: `/draft-prompt`, `/new-request` (the step proposals), `/request` (the steps, `--status`),
  `/merge`, `/promote qa`, `/promote main`, `/archive`; a `--drop` with `--by`; two sessions starting the same request
  (the second refused); two works that changed the index merged (the driver), and a clone with no driver refused;
  `/new-request --status` and its views.
- BR-3: One rehearsal of the maintenance on a copy of this repository under `tmp/` with a local bare remote: the
  migration, `start`, `close --discard`, `/caw-promote qa` and `/caw-promote main` with the moves in their version
  commit, the two tag series.
- BR-4: `bash tests/check.sh --base origin/developer --i18n-pending` on the final state, after the last sync of
  part 1 BR-2 and the last migration of part 4 BR-2.
- BR-5: A BLOCKER found is fixed at once, with no question; every other finding waits for the warnings board. First
  the highlighted board of part 1 BR-3 (no `/caw-merge` until the git flow is on `developer`); when the owner says to
  go on, the new merge of `origin/developer`, its conflicts resolved and the difference tested, then the warnings
  board for the owner's decision, then `/caw-merge`, typed by the owner.

## 4. Acceptance criteria

- AC-1: The runs of BR-2 and BR-3 pass, recorded under the git-ignored `tmp/test-install/`, before the warnings board.
- AC-2: The `qa` run of BR-1 and the suite of BR-4 pass, or each failure is fixed or decided on the board.

## 7. Out of scope

- New behavior: this part only proves and fixes what parts 1 to 4 built.

## 11. Steps and effort

| Step | Profile | Effort | Why |
| --- | --- | --- | --- |
| 1. The end-to-end run, the rehearsal, the `qa`, the suite, the fixes and the warnings board | developer, qa to prove | high | The state of every request, product and maintenance, end to end |

The subagents of each step run with the step's effort, passed in the call.

## Assumed decisions

- Open: how the whole work is proven. Decided: one end-to-end run at the end, as for the git flow, and no full suite
  per part (`git-flow-2.md` BR-1, BR-2). Reason: the parts share one branch and reach `developer` only together.
