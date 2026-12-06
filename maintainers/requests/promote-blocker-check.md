# Functional request: a deterministic check of open BLOCKERs before /promote and /bugfix

**Review before running (2026-12-06, mandatory when refining the plan or writing the request again):** the folders
`custom/requests/qa/<project>/` and `maintainers/requests/qa/` are gone: select the requests through the index (`index
list --status dev,qa` and `focus`); check the "/merge (step 8)" reference against the current merge skill.

**Project:** claude-cli-agents-workspace

**Session:** rq-blocker-check | rq-promote-blockers

This prompt is a development environment; our only concern is the security of the data.

**State:** ready. Size: feature. Source: the warnings board of `git-flow` (W-14, the owner's answer `request`,
2026-12-06). Depends on: `git-flow` merged into `developer` (required: it creates `/promote`, `/bugfix`, their scripts
and BR-36).

## 1. Objective

BR-36 of `git-flow` stops a promotion when a request it covers has an open BLOCKER, but today only the text of the
`/promote` skill says so (its step 4): the model reads the "Execution" blocks of `custom/requests/qa/<project>/`, and no
script checks them. A machine-readable record of the BLOCKERs and of the acceptance criteria, written by `/merge`, and
a check in the flow's scripts make that stop deterministic.

## 3. Business rules

- BR-1: The "Execution" block of a request holds a record that a script reads, one line per item, at least:
  `BLOCKER-<n>: open | dispute | fixed <sha> | decided <the person's answer> — <summary>` and
  `AC-<n>: proven | pending | failed — <evidence>`; no BLOCKER: one line `BLOCKERs: none`.
- BR-2: The record is written only through one script, which `/merge` (step 8) and `/bugfix` call and which refuses a
  malformed record; no skill edits those lines by hand.
- BR-3: Open means a BLOCKER `open` or `dispute`, or an acceptance criterion `failed`.
- BR-4: `promote qa` and `promote main` (their `--plan` and the real run) stop before anything changes when a request of
  `custom/requests/qa/<project>/` of a project of the promotion, a project joined by the graph included, has something
  open, naming the project, the request and each item, like the other `stop:` items.
- BR-5: The `/bugfix` script stops in the same way before it publishes, except for the BLOCKERs the fix itself marks
  `fixed` with its commit before the check.
- BR-6: A request with an "Execution" block and no record (one merged before this request) is not a stop: the plan
  names it as `no blocker record`, for the person to see (assumed decision).
- BR-7: The maintenance uses the same script, through its layers (`/caw-merge`, `/caw-promote`, `/caw-bugfix`), on
  `maintainers/requests/qa/`.

## 4. Acceptance criteria

- AC-1: Given a request of `qa/acme/` with a BLOCKER `dispute`, when `/promote qa acme` runs (plan and real run), then
  it stops naming `acme`, the request and the BLOCKER, and no branch, tag or file moved.
- AC-2: Given a criterion `failed` in a request covered by `/promote main`, then the same stop.
- AC-3: Given `billing-api` joined by the graph with an open BLOCKER in its `qa/` request, then the promotion of its
  consumer stops naming it.
- AC-4: Given a `/bugfix qa` whose fix marks the open BLOCKER `fixed <sha>`, then it publishes; given another open one,
  then it stops.
- AC-5: Given a malformed record line, when the script writes it, then it is refused with the line named.
- AC-6: Given a request with no record, then the plan lists it as `no blocker record` and does not stop.
- AC-7: Given `/caw-promote` with an open BLOCKER in `maintainers/requests/qa/`, then it stops the same way.

## 7. Out of scope

- The review itself and how a BLOCKER is found or answered (`rules/review.md`): only its record and the check.
- Rewriting the "Execution" blocks of requests already in `qa/` or `done/`.

## 11. Steps and effort

| Step | Profile | Effort | Why |
| --- | --- | --- | --- |
| The record, its writer script and its use by `/merge`, `/bugfix` and the maintenance layers | developer | high | what decides a promotion |
| The check in `promote` and `bugfix`, plan and real run | developer, qa to prove | high | a stop before a publication |

The subagents of each step run with the step's effort, passed in the call.

## Assumed decisions

- Open: a request with no record. Decided: named, not a stop (BR-6). Reason: the requests merged before this one would
  all stop the first promotion; the person sees them in the plan.
- Open: acceptance criteria. Decided: AC-1 to AC-7, derived from the BRs. Reason: the warning brings the rules.
