# maintenance-speed, part 1.1: the first run of a proof, cheaper, and a proof never wasted

**Session:** rq-proof-parallel | rq-speed-complement

This prompt is a development environment; our only concern is the security of the data.

Plan: `maintenance-speed` (its part 1 is `maintenance-speed-part-1`, in `dev`). Source: the measurement of the request
`new-request-status-script` on 2026-12-07, the git-ignored `.work/notes/measure-2026-12-07/report.md`.

## 1. Objective

Part 1 moved the proof to the request that makes the change and removed the suites from the merge. The first real
request measured after it (`new-request-status-script`, two steps) spent most of its 85 minutes in the first run of
its area proofs: the product gate ran 9 suites one after another, about 27 minutes, for one changed line in
`workspace/scripts/aiwp-cmds.sh` and the new command of `workspace/scripts/index.py` (`test-aiwp-gate` alone 623 s),
and the full `tests/test-caw-work.sh` took 8 to 10 minutes. A whole run was also lost because the clone was edited
while the recorded proofs ran. This request makes that first run shorter, keeps a proof from being wasted that way, and
lets the measurement read one request inside a long session, so part 2 measures the stack with these fixes.

## Depends on

- maintenance-speed-part-1: the execution record, the area map (`tests/proofs.json`) and the recorded proofs
  this request makes faster.

## 3. Business rules

- BR-1: The product gate (`workspace/scripts/check-workspace.sh`) runs the suites it selects in parallel, up to a
  number of jobs (`--jobs <n>`; default the processors of the machine, at most the number of selected suites; `1`
  keeps today's serial run). Selection (`suite_inputs`), the cache (`CACHED`) and the result of each suite do not
  change; the output is printed in the order of the suite list whatever order they finish in, each suite's lines
  together, with its own time.
- BR-2: A suite that fails stops nothing that is already running; the gate waits for all of them, prints every
  result, and fails. `--all` keeps its meaning. Two suites never share a temporary folder, a port or a lock; a suite
  that cannot run beside another is marked serial in the suite list and runs alone after the parallel ones.
- BR-3: `tests/test-caw-work.sh` runs its scenarios in parallel, up to `--jobs <n>` (same default and `1` as BR-1);
  each scenario keeps its own throwaway repositories, and the output and the final `ok: <n> tests` are the same as a
  serial run. A whole parallel run is still the proof of the area `work-clones` in `tests/proofs.json`; `--only`
  stays refused as a proof.
- BR-4: A recorded proof (`bash tests/caw-work.sh run <work> -- <proof>`) whose clone changed while it ran (a file
  written, a commit made, between its start and its end) ends with one line saying so and that the pass will not
  count, naming the files that changed; the record keeps it as not a proof, as today. `.claude/rules/process.md`
  step 4 says that the clone stays untouched while a recorded proof runs, and that the next step's edits wait or go
  to another clone.
- BR-5: `workspace/scripts/performance/request-time.py` reads a time window inside one session (`--from` and `--to`,
  UTC), so one request of a long session is measured alone; with no window it reads the whole session as today.

## 4. Acceptance criteria

- AC-1: Given a change that selects the 9 suites of the measurement (`index.py` and `aiwp-cmds.sh`), when the product
  gate runs on a machine with 4 or more processors, then its suites take at most the time of the slowest suite plus
  20 %, measured and written in the Execution block, and every suite passes as in a serial run.
- AC-2: Given two runs of the gate on the same tree, one with `--jobs 1` and one with the default, then the lines of
  each suite are the same, in the same order, but for the times.
- AC-3: Given a suite planted to fail in a throwaway copy, when the gate runs in parallel, then the other suites end,
  every result is printed, and the gate exits non-zero.
- AC-4: Given `tests/test-caw-work.sh` with the default jobs, then it ends with the same `ok: <n> tests` as a serial
  run, in at most half of the serial time, measured and written in the Execution block.
- AC-5: Given a recorded proof during which a file of the clone is written, then its last line names that file and
  says the pass does not count, and `python3 -I -B tests/proofs.py check` still reports the proof missing.
- AC-6: Given a session transcript holding two requests, when `request-time.py --session <id> --from <t1> --to <t2>`
  runs, then only the activity inside the window is counted.

## 7. Out of scope

- Splitting or rewriting the suites themselves, or narrowing `suite_inputs` (a suite that calls a script keeps it as
  an input).
- The measurement of the targets of part 1 (AC-2, AC-9, AC-14): `maintenance-speed-part-2`.
- The branch missing from `index status --doing` (plan `status-doing-branch`).

## 11. Steps and effort

### step1: the product gate runs its selected suites in parallel

Why: the dominant cost of the measured request. Covers: BR-1, BR-2, AC-1 to AC-3. Proofs: the area
`product-scripts` (`bash tests/check.sh --list`), with the suites of `check-workspace.sh`.

### step2: `tests/test-caw-work.sh` runs its scenarios in parallel

Why: the second cost, paid by every change of `tests/caw-work.sh` or `index.py`. Covers: BR-3, AC-4. Proofs: the
area `work-clones`.

### step3: a proof the clone changed under, said at once, and the rule

Why: a whole run of both proofs was lost this way. Covers: BR-4, AC-5. Proofs: the areas of `run-record.py` and
`tests/caw-work.sh` it changes (`bash tests/check.sh --list`).

### step4: `request-time.py` measures one request inside a session

Why: the measurement could not separate this request from part 1 in the same session. Covers: BR-5, AC-6. Proofs:
the area `product-scripts`.

## Assumed decisions

- Open: the default number of jobs. Decided: the processors of the machine, capped by the number of suites. Reason:
  no setting to forget, and `--jobs 1` gives back the serial run.
- Open: the order of the output. Decided: the order of the suite list, not the order they finish. Reason: the gate's
  output stays comparable between runs.
- Open: where this runs. Decided: before `maintenance-speed-part-2`, so part 2 measures the stack with it. Reason:
  part 2 measures part 1 as delivered; this is its complement.
- Open: the size. Decided: `feature`, four steps. Reason: two runners, one guard of the record and one measurement
  option, each with its own proof.
