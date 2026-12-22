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

The measured request changed the maintenance's own scripts. What a person's project pays is still unmeasured: the
validations the product runs on agent-written code of a real stack. A small throwaway application, written by the
agent in a test installation, gives that case: the validations run on it, are timed per tool, the agent fixes what
they find and runs them again, and a review reads the same code, so what each one found and what each one cost can be
compared. The application is deleted when the request ends; only the numbers stay.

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
- BR-6: A throwaway sample, never committed: a test installation of the product (`/caw-test-install`, under the
  git-ignored `tmp/`) with one project in `projects/sample-catalog/`, its own git repository with a local bare
  origin (no push to any real server). The agent writes it from scratch, small and real: an API with one endpoint
  that lists the content of a JSON file (Python, standard library or one framework), a one-page React front end that
  calls it, a `Dockerfile` per part and a `compose.yaml`, a README and one architecture document with a Mermaid
  diagram. No dependency is installed and nothing is built or started: the validations read the source.
- BR-7: On the sample, in a work clone of the installation (`bash scripts/aiwp-cmds.sh open`), the executor runs the
  product's validations of a project as `/merge` phase 1 runs them (`bash scripts/aiwp-cmds.sh gate <work>/<clone>`),
  and records, per tool (lint of each language, format, Dockerfile, Markdown, Mermaid, secrets, the company-terms
  scan, any other the gate runs), its wall time, its findings by rule and file, and whether it ran, skipped or was
  cached. Then one `reviewer` subagent (claude-opus-5-5, effort medium, clean context) reviews the same diff with the
  product's review rule. Then the agent fixes every finding it accepts and runs the validations again, timed the
  same way. The second run is also the check of the cache: what did not change is not run again.
- BR-8: The result is one table in the Execution block of this request, from the runs only: per tool and for the
  review, the time of run 1 and run 2, the findings of each (count and kinds), the findings only one of them saw, the
  fixes made, and the share of the gate's time each tool took. It names the three costliest tools and any finding
  class no validator caught that the review did, as candidates for part 2 or a later part. The sample, its
  installation and its clones are deleted at the end of the request (`rm` of its folder under `tmp/`), and the
  Execution block says so.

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

- AC-7: Given the sample written by the agent, when the validations run twice (before and after the fixes) and the
  review runs once, then the Execution block holds the table of BR-8 with a time per tool for both runs, and the
  findings of run 2 are only those the agent chose not to fix, each with why.
- AC-8: Given the end of the request, then no file of the sample is in the repository (`git ls-files` holds none of
  it), its folder under `tmp/` is gone, and no push left this machine but the work branch of this request.

## 7. Out of scope

- Splitting or rewriting the suites themselves, or narrowing `suite_inputs` (a suite that calls a script keeps it as
  an input).
- The measurement of the targets of part 1 (AC-2, AC-9, AC-14): `maintenance-speed-part-2`.
- The branch missing from `index status --doing` (plan `status-doing-branch`).
- Changing the validators or the gate because of what the sample shows: its findings become candidates in the
  Execution block, for part 2 or a later part, unless a fix is a defect of a step of this request.
- Building, starting or deploying the sample, installing its dependencies, a front-end test suite.

## 11. Steps and effort

### step1: a throwaway sample project, the validations timed, fixed, timed again

Why: it measures the cost and the yield of the validations on agent-written code of a real stack before the other
steps change the runners, and its findings point at where else to improve. Covers: BR-6 to BR-8 (its first part),
AC-7. Tests: none (nothing of the repository changes); the test installation is the tool, not a proof.

### step2: the product gate runs its selected suites in parallel

Why: the dominant cost of the measured request. Covers: BR-1, BR-2, AC-1 to AC-3. Tests:
what `workspace/scripts/execute-before-commit.sh` names for its changes.

### step3: `tests/test-caw-work.sh` runs its scenarios in parallel

Why: the second cost, paid by every change of `tests/caw-work.sh` or `index.py`. Covers: BR-3, AC-4. Tests:
what `workspace/scripts/execute-before-commit.sh` names for its changes.

### step4: a proof the clone changed under, said at once, and the rule

Why: a whole run of both proofs was lost this way. Covers: BR-4, AC-5. Tests: what
`workspace/scripts/execute-before-commit.sh` names
for its changes.

### step5: `request-time.py` measures one request inside a session

Why: the measurement could not separate this request from part 1 in the same session. Covers: BR-5, AC-6. Tests:
what `workspace/scripts/execute-before-commit.sh` names for its changes.

### step6: the sample again on the delivered stack, the comparison, the sample deleted

Why: the same validations on the same sample after steps 2 to 5, so the table shows what this request changed for a
person's project, then nothing of the sample is left. Covers: BR-8, AC-7, AC-8. Tests: none.

## Assumed decisions

- Open: the default number of jobs. Decided: the processors of the machine, capped by the number of suites. Reason:
  no setting to forget, and `--jobs 1` gives back the serial run.
- Open: the order of the output. Decided: the order of the suite list, not the order they finish. Reason: the gate's
  output stays comparable between runs.
- Open: where this runs. Decided: before `maintenance-speed-part-2`, so part 2 measures the stack with it. Reason:
  part 2 measures part 1 as delivered; this is its complement.
- Open: the stack of the sample. Decided: a Python API with one endpoint over a JSON file, a one-page React front
  end, a Dockerfile per part, compose, a README and an architecture document with Mermaid. Reason: it touches every
  kind of validator the gate has for a project (two languages, Dockerfile, compose, Markdown, Mermaid, secrets) with
  the least code.
- Open: where the sample lives. Decided: a test installation under `tmp/`, deleted at the end. Reason: it runs the
  product's real path (`open`, the gate) as a person's project does, and nothing of it reaches the repository.
- Open: the second finder. Decided: one `reviewer` subagent on the same diff. Reason: the comparison the owner asked
  for, validators against a model review, on the same code.
- Open: the size. Decided: `feature`, six steps. Reason: a measurement on a sample before and after, two runners, one
  guard of the record and one measurement option, each with its own proof.

---

## Stopped — step1 — 2026-12-22

Built: nothing of the repository. A test installation of the product at `af8975e3`
(`tmp/test-install/20261222-003407/` of the clone, git-ignored), with the throwaway project
`projects/sample-catalog` (its own repository, a local bare origin in the installation's `tmp/`): a Python API of
the standard library (`GET /api/items` over `api/data/items.json`), a one-page React front end in TSX, a Dockerfile
per part, `compose.yaml`, a README and `docs/architecture.md` with a Mermaid diagram. Worked in the installation's
clone `.work/clones/2026-12-22-sample-catalog/sample-catalog`, branch `feat/sample-catalog`: `8c0ee66` the sample,
`5581039` the fixes. Gate phase 1 only (`bash scripts/aiwp-cmds.sh gate <work>/<clone> --test "python3 -m py_compile
api/app.py"`): nothing merged, built, installed or started; no push left the machine.

Table of BR-8, first part (wall time in seconds, from timestamped gate output; run 1 on `8c0ee66`, run 2 on
`5581039`; the gate's whole run 9.5 and 8.4):

| Tool | Run 1 | Run 2 | Share of run 1 | Findings run 1 | Findings run 2 |
| --- | --- | --- | --- | --- | --- |
| base, merge lock, merge of the base, push (gate 1/6, 2/6) | 2.5 | 1.9 | 26 % | none | none |
| tests (`py_compile`) | 0.1 | 0.1 | 1 % | none | none |
| secrets (gitleaks, trivy secret) | 1.1 | 0.9 | 12 % | none | none |
| vuln (trivy) | 0.7 | 0.5 | 7 % | none | none |
| iac (trivy) | 1.1 | 1.2 | 12 % | 2: DS-0002 (no non-root `USER`), each Dockerfile | none |
| shell (shellcheck) | 0.0 | 0.0 | 0 % | no target | no target |
| dockerfile (hadolint) | 0.4 | 0.4 | 4 % | 1: DL3025 (`CMD` not JSON), `api/Dockerfile` | none |
| markdown (markdownlint) | 0.7 | 0.7 | 7 % | 7, `README.md`: MD022 ×2, MD031 ×2, MD032, MD040, MD034 | none |
| mermaid (mermaid-cli) | 1.7 | 1.8 | 18 % | none | none |
| terraform | 0.1 | 0.1 | 1 % | no target | no target |
| python, typescript, coverage | 0.1 | 0.1 | 1 % | SKIP: no target | SKIP: no target |
| env files and secrets of the commits (gate 5/6) | 0.4 | 0.4 | 4 % | none | none |
| audit (gate 6/6) | 0.3 | 0.2 | 3 % | none | none |
| review (`reviewer`, claude-opus-5-5, medium, clean context) | 21.1 | not run | (outside the gate) | APPROVED; 1 FIX: no `web/.dockerignore` | not run |

- Costliest: the base and merge steps of the gate (2.5, not a validator), then mermaid (1.7), secrets (1.1) and iac
  (1.1). The whole gate on agent-written code of a real stack costs about 9 s once the images are local; the review
  costs twice that.
- Seen only by the validators: all 10 (non-root containers, `CMD` form, Markdown layout). Seen only by the review:
  1, the Docker build context of `web/` (a host `node_modules` overwriting the image's), a class no validator has.
- Fixes made (`5581039`): a non-root `USER` in both Dockerfiles, `CMD` in JSON form, `web/.dockerignore`, the README
  layout. Run 2 holds no finding, so none was left unfixed.
- Candidates for a later part (findings of the sample, not changed here, as section 7 says):
  - C-1: `python`, `typescript` and `coverage` never judge a project's clone: `only_owned`
    (`workspace/scripts/validate.sh`, the clones of `.work/clones/` "configure their own lint") drops it, so the
    gate lints none of the Python and TSX an agent writes in a project with no linter of its own.
  - C-2: the cache did not help run 2: with no `--files`, every check's ledger key is the state of the whole target
    (`check_key`), so a README fix runs vuln, shell and terraform again. The gate could pass `--files` of the
    branch's difference, or key each check on its own inputs.
  - C-3: the review is the costliest finder and the only one that saw the build context; nothing to change, a
    measured fact for the comparison.

Commits: none on `perf/proof-parallel` for this step but this section; the sample's are in the installation only.

Decisions: the gate's `--untested` is only for a normalization, so the test command is `python3 -m py_compile
api/app.py`, the only build with no dependency (BR-6). The facade of a Claude Code session refuses the tag of
`tests/test-install.sh` and the first commit on `developer` of the sample's repository: the owner ran both in a
terminal (`bash tests/caw-work.sh run 2026-12-21-proof-parallel --level 2 -- bash tests/test-install.sh`, and a
script of the first commit and the bare origin). `maintenance-speed-part-2` is already in `dev`: these candidates go
to a later part, not to part 2.

Pending: the deletion of the sample, its installation and clones (step6, BR-8, AC-8).

Warnings: none.

Review: none: `bash tests/caw-work.sh step range 2026-12-21-proof-parallel` gives nothing to review (step1 changes
no code of the repository; its commits are step records), so neither the `qa` nor the step's `reviewer` ran. The
`reviewer` of the table reviewed the sample, not this step.

Tests: none (step1 changes nothing of the repository); the test installation is the tool, its record a pass at
`af8975e3`.

Next step must know: the sample's gate runs no suite: `check-workspace.sh` (step2) and `test-caw-work.sh` (step3)
change nothing of a project's gate, so step6 should expect run times like these unless a candidate above is taken.
For step6 on the delivered stack, a new test installation of the clone's tree is needed (the owner's terminal, as
above), with the sample brought over (`git bundle` of `projects/sample-catalog` and of the branch
`feat/sample-catalog`, or the same files written again) and its first commit made by the owner's terminal again;
`tmp/` may be deleted at any time, so step6 checks the installation still exists before relying on it.
