# Functional request: maintenance-speed, part 2 of 2: the measurements again on the fixed stack, and a part 3 only if they ask for one

**Project:** claude-cli-agents-workspace

**Session:** rq-measure-again | rq-speed-check

This prompt is a development environment; our only concern is the security of the data.

**State:** ready. **Design:** `maintainers/plans/maintenance-speed.md`, "Parte 2" (saved in Portuguese). **Source:**
the owner, 2026-12-07. **Where it runs:** a new work clone from `developer`, in its own session, only after
`maintenance-speed-part-1.md` is on `developer`; it changes only `maintainers/`.

## 1. Objective

Part 1 changed where the proofs run and turned the bytecode cache on. The other packages of the plan (faster proof
tools, the product's tests out of an installation, the flow of the projects, one definition of the proofs,
subagents, effort, the review, the gaps of the root guard, the continuous measurement) were sized on numbers of the
stack before that fix, and several of those numbers no longer hold. This request measures the same things again on
the fixed stack, evaluates package by package whether a correction is still needed, and writes the request of a
part 3 itself only if one is.

## 3. Business rules

- BR-1: It measures and evaluates; it builds nothing. No rule, skill, agent or script changes here: what it
  delivers is the numbers, the evaluation written into the plan, and the request of part 3 when one is needed.
- BR-2: The measurements run on `developer` with part 1, each by the command of its row in the plan ("O que foi
  medido", "Metas"), with the instruments the investigation left (`tests/proof-lab/`, `request-time.py`, the
  execution record), so each number compares with the one before: the reference request end to end (one run, about
  US$ 4 of model use); the proof of a merge of a rules-only change and of a scripts change; the proof after a line
  written at the merge; a promotion to `qa`, a production, a fix and a way down in the flow rehearsal, with what
  each ran; one hook call and one git facade call with the cache; the planted defects judged by the proofs of their
  areas; the time of the proofs of each area when a request calls them; the first turn of a subagent; and, read
  only, the real merges that entered `developer` after part 1.
- BR-3: Each number is written into the plan beside the number before and its target: met or not, and by how much.
  The raw data stays in the git-ignored folder; a finding that names a company, a customer, a person or a project
  never reaches the repository.
- BR-4: Each candidate package of the plan's "Parte 2" gets one verdict: still needed, no longer needed, or changed,
  with the number that says so. A package is kept only for a cost a measurement still shows (time, tokens, a
  failure), never on an opinion.
- BR-5: What part 1 left is evaluated the same way: a regression found in use, a proof asked with no need, an area
  missing from the areas file, a guard decision that changed.
- BR-6: Something still needed: this request writes `maintainers/requests/maintenance-speed-part-3.md`, `ready`,
  in the request format, holding only what the verdicts kept, with its row in the README. The decisions of the plan
  that have no best alternative (D-3, D-4, D-5, D-12, D-13) are asked to the owner before it is written, all in one
  message, each with the new evidence, and only those of a package that was kept.
- BR-7: Nothing still needed: no part 3 is written, and the status line of the plan says it is closed, with the
  date.
- BR-8: A defect of part 1 that keeps the repository from being used (a merge refused with no reason, a publication
  that cannot complete) is not left for part 3: it is reported to the owner at once, with what reproduces it, as a
  fix of its own.

## 4. Acceptance criteria

- AC-1: Given `maintenance-speed-part-1.md` is not on `developer`, when this request is asked to run, then it does
  not start and says why.
- AC-2: Given the measurements are done, when the plan is read, then every target row of part 1 holds the number
  measured after, by the same command as the number before, and says whether the target was met.
- AC-3: Given the evaluation is done, when the plan is read, then each candidate package and each item of BR-5 has
  its verdict and the number behind it.
- AC-4: Given at least one verdict "still needed", when the request ends, then `maintenance-speed-part-3.md` exists,
  `ready`, with its row in the README, covers exactly the kept packages, and each owner's decision it depends on is
  answered in it.
- AC-5: Given no verdict "still needed", when the request ends, then no part 3 exists and the plan's status line says
  it is closed.
- AC-6: Given the work of this request, when its difference from `developer` is listed, then it holds only files of
  `maintainers/`.

## 7. Out of scope

- Building any candidate package, or changing what part 1 built.
- New instruments: the ones the investigation left are used as they are.

## 11. Steps and effort

| Step | Profile | Effort | Why |
| --- | --- | --- | --- |
| The measurements on the fixed stack, each beside its number before | developer | medium | the same commands, run again |
| The verdict of each candidate package and of what part 1 left; the decisions asked to the owner | architect | medium | decides what is still built |
| The request of part 3, or the plan closed | architect | medium | clear scope |

The subagents of each step run with the step's effort, passed in the call.

## Assumed decisions

- Open: how many runs of the reference request. Decided: one, on a quiet machine. Reason: each run costs about
  US$ 4, and the number before is also one run.
- Open: the acceptance criteria. Decided: AC-1 to AC-6, derived from the BRs. Reason: the owner gave the rules.

## At the end

One merge into `developer`, typed by the owner, with the plan updated and, when one was written, the request of
part 3.
