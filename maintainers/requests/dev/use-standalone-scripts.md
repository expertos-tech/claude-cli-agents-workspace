# Functional request: the map onto the standalone scripts, decided, and the request that executes it

**Session:** rq-standalone-scripts | rq-scripts-switch

This prompt is a development environment; our only concern is the security of the data.

## How it runs

The owner's instruction, over any other guidance of this request: the run is interactive. Each item is validated with
the owner in the conversation before the next, and the owner's instructions in the conversation always prevail.

Built from the plan `scripts-given-repo-and-path-legacy`, section 5, items 1 to 4, which continues the cancelled
request `scripts-given-repo-and-path` (the plan's appendix A: its rule, its inventory and the owner's decisions D-1 to
D-11).

## 1. Objective

Decide, with the owner, how the product (`workspace/`) and the maintenance (`tests/`) move onto the components of the
standalone scripts (`scripts/`: work branch, flow, flow verdict, index, run record, shell-line reader, publication,
session environment, change control), and write the request that executes it, `aiwp-cmds-unified`. This request
changes no code: the execution, its tests and the switch of both sides are that request's.

## 3. Business rules

- BR-1: This request changes nothing of `workspace/`, `tests/` or `scripts/`: `workspace/scripts/aiwp-cmds.sh`,
  `tests/caw-work.sh` and every rule, skill and document that names them stay as they are. It writes only requests of
  `maintainers/` and their entries in the index.
- BR-2: Every decision taken with the owner in this run is written in `aiwp-cmds-unified` ("Decisions" there), so a
  new session runs it with no need of this conversation.
- BR-3: `aiwp-cmds-unified` holds what this request held and still holds: the components called by their path with
  no copy, every location given, both sides differing only by what they pass, nothing lost, the company-terms
  validation out with a textual rule in, and the copies inside the maintenance gone.

## 4. Acceptance criteria

- AC-1: Given the index, when `aiwp-cmds-unified` is shown, then it is in `to-do`, `ready`, with its steps, held by
  nothing but its `notWith` of a request in `doing`, and its file holds the decisions of this run.
- AC-2: Given the range of this request, when it is read, then it changes only `maintainers/requests/`.

## 7. Out of scope

- Any change of code, test, rule, skill or document of `workspace/`, `tests/` or `scripts/`: `aiwp-cmds-unified`.

## 11. Steps and effort

### step1: the map onto the components, decided with the owner, and the request that executes it

Why: every change stands on it, and the owner decided the execution goes in a request of its own. Covers: BR-1, BR-2,
BR-3, AC-1, AC-2.

## Stopped — step1 — 2026-12-14

- Done: the map onto the components decided with the owner, item by item; the request reduced to this step, its old
  steps 2 to 6 out of it; the request `aiwp-cmds-unified` written and recorded in `to-do` (`ready`, seven steps,
  `notWith` `bugfix-flow`), with every decision of this run in its "Decisions".
- The owner's decisions: one `aiwp-cmds.sh` for both sides, the maintenance on its profile; a migration by four
  agents with no context (compare, check, plan, build) and a parity proof; every location from the profile, the
  components' folder its field `scripts`; gaps 1 to 8 for the agent of `scripts/`, the start over with a lease as
  today; the company terms by option (a), the new command born without them and the old ones cleaned in
  `aiwp-cmds-unified`.
- Review: one `reviewer` (`claude-opus-5-5`, effort `medium`) on `15a0bd3..4e988ae`: APPROVED, no finding; one FIX
  applied (step3 of `aiwp-cmds-unified` names gaps 1 to 8 and covers BR-8).
- Tests: the Markdown lint of both request files and `index.py check`, passed; no code changed.
- Next: `/caw-merge` from the clone; then `aiwp-cmds-unified`, once `bugfix-flow` leaves `doing` or by the owner's
  decision.

## Execution — 2026-12-14, merged into developer

- Done, step1 (built from its `## Stopped — step1 — 2026-12-14`): `5c2af7f` step1 started; `090c3b8` the request
  reduced to step1 and rewritten, its old steps 2 to 6 out; `4e988ae` the request `aiwp-cmds-unified` written and
  recorded in `to-do` (`ready`, seven steps, `notWith` `bugfix-flow`); `4bb0b1d` the step's `## Stopped` and the
  reviewer's FIX; `fbd1746` step1 done. `origin/developer` had nothing new at the merge.
- Decisions taken while running, all written in "Decisions" of `aiwp-cmds-unified`: the execution goes in a request of
  its own and this one changes no code; one `aiwp-cmds.sh` for both sides, the maintenance on its profile; a migration
  by four agents with no context (compare, check, plan, build) proven by parity; every location from the profile, the
  components' folder its field `scripts` (`scripts` here, `flow-scripts` installed); gaps 1 to 8 for the agent of
  `scripts/`, among them the start over deleting the remote branch with a lease as today; the company terms by option
  (a), the new command born without them and the old ones cleaned in `aiwp-cmds-unified`.
- Deviations: none from the owner's instructions; the run reduced the request's scope by the owner's decision.
- AC-1: proven. `index.py show` gives `aiwp-cmds-unified` in `to-do`, `ready`, seven steps; `index.py eligible` exits 3
  only for its `notWith` `bugfix-flow`, in `doing`; its file holds "Decisions".
- AC-2: proven. `git diff --stat origin/developer...HEAD` changes only `maintainers/requests/`.
- Checks: the Markdown lint of both request files (`validate.sh --only markdown`) and `index.py check`, passed; the
  review of step1, one `reviewer` (`claude-opus-5-5`, effort `medium`): APPROVED, no finding, one FIX applied. The
  validations of this merge (`bash tests/check.sh --merge --base origin/developer --i18n-pending`) and its review:
  in the closing board.
- Warnings: none.
- Left: nothing here; the execution is `aiwp-cmds-unified`.
