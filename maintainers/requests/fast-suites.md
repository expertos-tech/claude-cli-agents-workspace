# Functional request: the script suites over the 60 s budget brought within it, and the maintenance git facade's fast path shared with the product

**Review before running (2026-12-06, mandatory when refining the plan or writing the request again):** BR-4, AC-4 and
AC-5 (the shared fast path of the facade) are already on `developer` (`tests/facade/git` sources
`workspace/scripts/facade/git`): drop them or make them a check; take the before timings again after `index-json`, whose
parts grow `caw-work.sh`, `aiwp-cmds.sh` and their suites.

**Project:** claude-cli-agents-workspace

**Session:** rq-fast-suites | rq-suite-budget

This prompt is a development environment; our only concern is the security of the data.

**State:** ready. Size: feature. Source: the warnings board of `git-flow` (W-17, the owner's answer `request`,
2026-12-06). Depends on: `git-flow` merged into `developer` (required: it brings the suites and both git facades this
request changes).

## 1. Objective

`workspace/rules/quality.md` gives a script suite at most 60 s. After `git-flow`, five suites are over it, measured
on 2026-12-06: `workspace/scripts/tests/aiwp-gate/test-aiwp-gate.sh` (170 s), `tests/test-caw-work.sh` (272 s),
`workspace/scripts/tests/check-workspace/test-check-workspace.sh` (84 s), `workspace/scripts/tests/aiwp/test-aiwp.sh`
(64 s) and `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh` (63 s). The `git-flow` suite already fits, by running
its scenarios side by side (`workspace/scripts/tests/git-flow/test-git-flow.sh --jobs`). Also, the maintenance git
facade `tests/facade/git` starts Python for every git command, while the product's `workspace/scripts/facade/git`
runs the read-only commands (the list `NEVER_MOVES` of `workspace/scripts/guard_flow.py`) at once, with no Python.

## 3. Business rules

- BR-1: Each of the five suites runs within 60 s on a typical developer machine, or as near as it can, with the
  reason for what is left over it; every time is measured before and after, never estimated.
- BR-2: No scenario is dropped, merged away or weakened: each one keeps what it proves, and a scenario that fails
  still fails the suite with its name.
- BR-3: A suite that runs its scenarios side by side still runs one at a time on request, and one scenario alone, as
  `test-git-flow.sh` does (`--jobs 1`, `--only`); its output stays readable, each scenario's lines together.
- BR-4: `tests/facade/git` gets the fast path of the product's facade by sharing it, never by a copy: one list of
  read-only commands and one reading of the command line, in `workspace/`; what the facade refuses stays the same.
- BR-5: The full gate still runs within its 3 min, and `bash tests/check.sh --base origin/developer` no slower than
  before.

## 4. Acceptance criteria

- AC-1: Given the five suites, when each is run on the same machine before and after, then each time after is at most
  60 s, or above it with its reason written, and the times before and after, with the machine's processor count, are
  in the Execution block.
- AC-2: Given each changed suite, when it is run before and after, then the list of scenario names is the same and
  all pass; given one scenario broken on purpose, then the suite fails and names it.
- AC-3: Given each changed suite, when it is run with one job and with one scenario alone, then it runs and passes.
- AC-4: Given a session in a work clone, when it runs `git status` through `tests/facade/git`, then no Python process
  starts; when it runs a push to `developer`, then the push is refused as before.
- AC-5: Given the repository after the change, when the read-only list or the reading of the command line is looked
  for, then it exists once, in `workspace/`.

## 7. Out of scope

- The other suites, which are within the budget, and the review fixtures, which call the model.
- Any change of what the guard or the facades refuse.
- The 60 s budget itself.

## 11. Steps and effort

| Step | Profile | Effort | Why |
| --- | --- | --- | --- |
| The five suites within the budget, measured, and the shared fast path of the maintenance facade | developer | medium | clear scope, test code and a thin wrapper |

The subagents of each step run with the step's effort, passed in the call.

## Assumed decisions

- Open: what "a typical developer machine" is. Decided: the machine the stage runs on, with its processor count
  written beside the times. Reason: the budget has no reference machine, and a time with no machine cannot be compared.
- Open: acceptance criteria. Decided: AC-1 to AC-5, derived from the BRs. Reason: the warning brings the rules.
