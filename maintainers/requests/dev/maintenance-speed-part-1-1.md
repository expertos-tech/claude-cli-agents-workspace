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

## Stopped — step2 — 2026-12-22

Built: `workspace/scripts/check-workspace.sh` runs the suites it selects in parallel (`--jobs <n>`; default the
processors of the machine, capped by the number of selected suites; `1` runs them one after another). Selection
(`suite_inputs`), the ledger (`CACHED`, a pass recorded only by the main shell, in the order of the list) and each
suite's result are unchanged. Each suite writes its own log; the results are printed in the order of the suite list,
each suite's lines together with its own time (`suite ok: <path> (<n>s)`, `suite FAILED: <path> (<n>s)`). A failure
stops none already running; after it no suite starts, unless `--all`, and those print `NOT RUN suite <path> (...)`. A
missing suite now stops the gate before any suite runs (before, the suites listed ahead of it ran first), unless
`--all`. A suite written `serial:<path>` in `SUITES` runs alone after the parallel ones; none is marked: the suites
build their repositories under `mktemp -d`, and only the suite of `guard-bash` uses Docker. Each suite runs in a
process group of its own (job control on for its launch only, its input `/dev/null`), and the EXIT trap stops each
group whole, so a gate that exits (an interrupt, an error) leaves no command of a suite running: a background job of a
script ignores SIGINT. The help, `workspace/scripts/README.md` and `workspace/rules/scripts.md` say it.

Commits: `1f264556` perf(scripts): the product gate runs its selected suites in parallel; `06332876` test(scripts):
the gate's default runs its suites in parallel, a serial suite after the others end; --jobs in its usage line (the
qa's fix and the two weak proofs it named); `96a79272` fix(scripts): each suite of the gate runs in a process group of
its own, stopped whole when the gate exits (the reviewer's fix).

Tests: the scenarios of `test-check-workspace.sh` the diff touches, by name, through the execution record (level 1):
new `test_jobs_option`, `test_suites_run_at_the_same_time` (two stubs that pass only beside each other: pass with
`--jobs 2` and with the default, fail with `--jobs 1`), `test_suites_print_the_same_lines_with_one_job_or_many`
(AC-2 on stubs, the first suite ending last), `test_a_failing_suite_stops_none_already_running` (AC-3),
`test_no_suite_starts_after_a_failure_unless_all`, `test_a_serial_suite_runs_alone_after_the_others` (it sees the
slowest of the others end first), `test_a_gate_that_exits_stops_every_command_of_its_suites`; changed
`test_AC24_scripts_diff_adds_shell_and_suites`; and the existing scenarios of the suite runner
(`suite_failure_and_missing_suite`, `failed_and_missing_suites_repeated_at_the_end`,
`gate_runs_only_the_suite_of_what_changed`, `gate_stops_at_the_first_failure`, `floor_skips_the_suites`,
`ledger_runs_a_suite_once_per_state`, `AC24_usage`, `AC24_verbose_output`, `failure_output_is_capped_at_30_lines`,
`the_suite_list_matches_the_plan`, `nested_changed_paths_are_relative_to_the_product`); shellcheck and markdownlint
of the changed files. All pass.

Review: the `qa` (claude-opus-5-5, high): no BLOCKER or WARNING; it ran the scenarios 4 times each, no instability;
one FIX (the usage line) and two weak proofs (the default with no `--jobs` in parallel; a serial suite after the others
end, not only after they start), all made in `06332876`. The `reviewer` (claude-opus-5-5, high, on
`d8378b37..06332876`): APPROVED; two FIX: suites left running after a Ctrl-C (made in `96a79272`, with its scenario)
and this section's line on a missing suite (corrected here).

Not verified: AC-1 (the time of the 9 real suites in parallel against the slowest) and AC-2 on the real suites: both
need a whole run of the gate, which the output of `execute-before-commit.sh` forbids in a step. AC-2 and AC-3 are
proven on stub suites. Whether two real suites clash when run together is known only from such a run. The `qa` noted
that the suites start in the order of the list, not the longest first: with 4 processors and a slow suite late in the
list, the target of AC-1 (the slowest plus 20 %) may be missed; starting the slowest first is the lever, if the
measurement shows it.

Decisions: the default of `--jobs` and the order of the output, as the request's assumed decisions say. No suite starts
after a failure (unless `--all`), so `--jobs 1` keeps today's stop at the first failure; the not started ones are
named `NOT RUN`, a new line. A failed suite's line now carries its time.

Warnings: none.

Next step must know: step3 (`tests/test-caw-work.sh` in parallel) can follow the same shape: one log per job, a `.end`
file written by a rename as the end marker, a poll every 0.2 s (bash 3.2 has no `wait -n`), output printed in list
order after all end, each job in a process group of its own (`set -m` around the launch, `set +m` first inside it,
input `/dev/null`) so an exit stops it whole.

## Stopped — step3 — 2026-12-22

Built: `tests/test-caw-work.sh` runs its scenarios in parallel (`--jobs <n>`; default the processors of the machine,
capped by the number of scenarios; `1` one after another). Each scenario runs in a subshell and a process group of its
own, with its own `BASE` under the suite's folder (the scenarios write fixed names there: `home`, `pushes.log`,
`gh.log`, `xdg`, the docker stub's log and answers), its lines in its own log, printed together in the order of the
names (the order of `declare -F`, as before); its failed checks go to a `.end` file written by a rename. A failure or
an exit stops none; a scenario that exits early prints a FAIL line and counts one failed check; one killed outright
(no `.end`, its process gone) counts one too and the suite ends. The EXIT trap stops each group whole. `--only` may be
repeated; an `--only` with no name or with a space, an unknown argument and a bad `--jobs` exit 2; `--help`. The new
`tests/test-caw-work-runner.sh` (area `work-clones` of `tests/proofs.json`, proof `caw-work-runner`) proves the
runner on planted scenarios in a throwaway copy: the order, the parallel run, `--jobs 1`, a `BASE` per scenario, a
failure, an exit and a SIGKILL, the usage errors of `--only`, a stopped suite leaving no command running; portable to
one processor and to bash 3.2 (no `BASHPID`, no `timeout`).

Commits: `1cfd545b` perf(tests): tests/test-caw-work.sh runs its scenarios in parallel; `19cccb29` fix(tests): a
scenario of tests/test-caw-work.sh killed outright ends the suite, counted as a failed check (the qa's fix);
`a1b6b662` fix(tests): an --only of tests/test-caw-work.sh with no name exits 2; its runner test portable to one
processor and macOS (the reviewer's fixes).

Tests: through the execution record (level 1): `bash tests/test-caw-work-runner.sh` (pass, after each fix); the
usage errors of the suite (`--jobs 0`, `--jobs x`, an unknown argument, an unknown `--only`, `--help`); eight real
scenarios that write the fixed names of `BASE` (`test_run_refuses_what_is_not_on_its_list`,
`test_run_refuses_abbreviated_and_grouped_options`, `test_promote_qa`, `test_promote_the_maintenance_alone`,
`test_promote_main_of_a_product_change`, `test_accept_terms_keeps_the_hard_refusals`,
`test_open_copies_the_language_only_where_git_ignores_it`, `test_usage`): the same output, `ok: 8 tests`, in 29 s in
parallel and 87 s with `--jobs 1`; shellcheck of both files. All pass.

Review: the `qa` (claude-opus-5-5, high): no BLOCKER or WARNING; it broke the runner by hand five ways in a copy and the
runner test failed each time; five real scenarios, the real Docker one among them, gave `ok: 5 tests` serially (17.4
s) and in parallel (7.6 s); no scenario reads state an earlier one left in the shell. One FIX (a scenario killed
outright made the suite wait forever), made in `19cccb29`. The `reviewer` (claude-opus-5-5, high, on
`8baed7ea..19cccb29`): CHANGES, three FIX (an empty `--only` ran nothing and said ok; the default's check failed on
one processor; `BASHPID` and `timeout` in the runner test), made in `a1b6b662`.

Not verified: AC-4 (the same `ok: <n> tests` as a serial run, in at most half of its time): it needs a whole serial
and a whole parallel run, which the output of `execute-before-commit.sh` forbids in a step. The evidence is partial:
8 scenarios 3.0 times faster, 5 scenarios 2.3 times. The qa started one whole run with 8 jobs by mistake and stopped
it after 180 s: 63 scenarios had ended with no failure, the 8 still running were cut by the stop; it is in the record
as a killed run, not a proof. On one processor the default is one job, so no gain there.

Decisions: BR-3's "`--only` stays refused as a proof" predates the current rule: `tests/proofs.json` already accepts
a partial run (`"accepts": "prefix"`, "a partial run as execute-before-commit.sh asks"), so it stays as it is, and a
repeated `--only` is what lets one run hold the scenarios of a change. A scenario's stderr now goes to its log and is
printed on stdout with its lines. A scenario stopped by TERM says "exited before its end (rc=0)": the rc is not the
signal; left as it is.

Warnings: none.

Next step must know: step4 (a proof the clone changed under) touches `tests/caw-work.sh` `run` or
`workspace/scripts/run-record.py`: their scenarios run in parallel now, so name several with repeated `--only` in one
run. AC-1 and AC-4 (the whole gate and the whole suite, timed) stay for a whole run outside a step: step6 or
`maintenance-speed-part-2`'s measurement, or the owner's call.

## Stopped — step4 — 2026-12-22

Built: `workspace/scripts/run-record.py run` compares the clone from the start of a recorded command to its end: HEAD
and the content of each uncommitted path, untracked files one by one (`git status --porcelain -z
--untracked-files=all`, a SHA-256 of each file). When the clone changed (a file written, changed or removed, a commit
made), the command ends with one more line on stderr, its last: `run-record.py: the clone changed while this command
ran, so its result is no proof: <files>[, and <n> more][; a commit was made]; a test or a proof runs again with the
clone untouched`, at most 10 files named. Every recorded command is watched, with a level or not, but git, whose run
is meant to change the clone. The record is unchanged: its `end_commit` and `end_dirty` already keep such a run from
counting in `tests/proofs.py`. The rule: `workspace/rules/quality.md` "Test levels" (the product) and
`.claude/rules/process.md` step 4 say the clone stays untouched while a test or a proof runs, and the next step's
edits wait for its end or go to another clone; `workspace/scripts/README.md` and `run-record.py --help` say it.

Commits: `8b3fd3e0` feat(scripts): a test whose clone changed while it ran says so last, naming the files;
`2704621c` fix(scripts): a recorded command with no level whose clone changed while it ran says so too (the qa's
BLOCKER); the reviewer's FIX (a line of `process.md` past 120 characters) with this section.

Tests: through the execution record (level 1): `workspace/scripts/tests/test_run_record.py` (69, among them the new
`LevelsAndFooter.test_a_test_whose_clone_changed_says_so_last` on the stand-in for git and
`RealGit.test_a_test_whose_clone_changed_names_the_files` on a real repository: a file changed, a new file, a commit,
more than 10 files, a run with no level, a git run, a run that changed nothing, a clone git cannot read);
`tests/test-proofs.py` (37, among them the new
`Check.test_a_proof_whose_clone_changed_while_it_ran_says_so_and_does_not_count`, AC-5 with the real recorder, with
`--level 1` and with none: the last line names `docs/a.md` and `check` still reports the proof missing); the call
sites of `run`: 13 scenarios of `tests/test-caw-work.sh` in one run with repeated `--only` and 3 of
`workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh`; ruff check and format of the three Python files and
markdownlint of the two product documents (outside the record: `docker` is not on `run`'s list). All pass.

Review: the `qa` (claude-opus-5-5, medium): one BLOCKER, a run with no `--level` printed no line although
`tests/proofs.py` counts a pass with no level and BR-4 names that form; fixed in `2704621c`. Mutation testing did not
run: `workspace/scripts/qa-copy.py copy` failed setting `core.hooksPath` in its copy (environment). The `reviewer`
(claude-opus-5-5, medium, on `9bc88486..2704621c`): APPROVED; one FIX, made here.

Decisions: git is not watched, so a commit through `run` adds no line. A command with no level that writes the clone
on purpose (an `index set` through `run`) gets the line too: it is true, and such runs are rare. The record gains no
field.

Warnings: none.

Next step must know: step5 changes `workspace/scripts/performance/request-time.py` only; the execution record now
names the files of a clone changed under a run, so keep the clone untouched while a recorded test runs (the qa and
the reviewer included). AC-1 and AC-4 (the whole gate and the whole suite, timed) still wait for a whole run outside a
step: step6 or the owner's call.

## Stopped — step5 — 2026-12-22

Built: `workspace/scripts/performance/request-time.py` measures one request inside a session: with `--session`,
`--from <time>` and `--to <time>` (UTC, `YYYY-MM-DD[THH:MM[:SS]][Z]`, so a time of the request's `history` in the
index fits as it is; `--from` before `--to`; either end may stay open) keep only the records of the main thread and of
each subagent inside `[from, to)`. A Bash call counts when it starts inside, its time cut at the end of the window; a
subagent with no record inside is left out; the phase in force still reads the commands typed before the window, the
request and the merges only those typed inside. With no window the session is read as before. The JSON row gains
`window` (`{from, to}`, or null), the text of a `--session` report one line naming it. `--from` or `--to` with no
`--session`, a bad time, a date not of the calendar and `from >= to` exit 2. The docstring's "Method", `--help` and
`workspace/scripts/performance/README.md` say it.

Commits: `4f22a597` feat(scripts): request-time.py measures one request inside a session, a window of --from and --to;
`7958683c` test(scripts): request-time.py leaves out a record and a call exactly at --to (the qa's weak proof).

Tests: through the execution record (level 1): `workspace/scripts/tests/test_request_time.py` (25, among them the new
`WindowTests`: a session holding two requests measured in a window around the second, AC-6, the excluded end; an open
end and no window; a window with no record and the refusals); ruff check and format of the two Python files and
markdownlint of the README (outside the record: `docker` is not on `run`'s list). All pass. Nothing else calls
`request-time.py`.

Review: the `qa` (claude-opus-5-5, medium): APPROVED, no finding; 15 mutants, 14 killed; the survivor, an inclusive
end of the window, was a weak proof, covered in `7958683c`. `qa-copy.py copy` failed again on `core.hooksPath`
(environment), so its mutants ran on a scratchpad copy. The `reviewer` (claude-opus-5-5, medium, on
`cc16c82a..7958683c`): APPROVED, no finding.

Decisions: the window needs `--session` (BR-5: "inside one session"), so it never mixes with `--since` and `--until`,
which pick sessions by their start. The ends accept seconds and a `Z`, unlike `--since`, to take the times of the
index's `history` as they are.

Warnings: none.

Next step must know: step6 (the sample again on the delivered stack, the comparison, the sample deleted) can measure
this request alone with `request-time.py --session <id> --from <the start of a step> --to <its end>`, the times from
`bash tests/caw-work.sh index show request:maintenance-speed-part-1-1 --json` (`history`). AC-1 and AC-4 (the whole
gate and the whole suite, timed) still wait for a whole run outside a step: step6 or the owner's call. The sample's
test installation of step1 lives in the clone's git-ignored `tmp/`, which may be gone: check before relying on it.

## Stopped — step6 — 2026-12-22

Built: the sample of step1 gated a third time on the delivered stack, the measurements of AC-1 and AC-4 (the owner's
decision, below), a fix of step2 the measurement found, then the sample deleted. The project gate's path
(`aiwp-gate.sh`, `validate.sh`, `check-ledger.sh`, `lib/`, `docker/`) is byte for byte the same at the sample's
installation (`af8975e3`) and at the end of step5: steps 2 to 5 changed only what a project's gate never runs, so the
sample ran again in the same installation, as the delivered stack runs it. The one difference a new installation
would make: `check-workspace.sh` is part of the key of every check of the ledger (`ledger_key`), so the first gate of
each project after an update runs with no cache; run 3a is that run (`CHECK_LEDGER_DISABLE=1`), run 3b the next one.

Table of BR-8, second part (wall time in seconds, from timestamped gate output, on `5581039` of the sample; run 1 and
2 from step1):

| Tool | Run 1 | Run 2 | Run 3a, no cache | Run 3b, cache | Share of run 3a | Findings run 3 |
| --- | --- | --- | --- | --- | --- | --- |
| base, merge lock, merge of the base, push (gate 1/6, 2/6) | 2.5 | 1.9 | 2.6 | 3.5 | 25 % | none |
| tests (`py_compile`) | 0.1 | 0.1 | 0.1 | 0.1 | 0 % | none |
| secrets (gitleaks, trivy secret) | 1.1 | 0.9 | 1.1 | CACHED | 10 % | none |
| vuln (trivy) | 0.7 | 0.5 | 0.5 | CACHED | 5 % | none |
| iac (trivy) | 1.1 | 1.2 | 1.4 | CACHED | 13 % | none |
| shell (shellcheck) | 0.0 | 0.0 | 0.0 | CACHED | 0 % | no target |
| dockerfile (hadolint) | 0.4 | 0.4 | 0.5 | CACHED | 4 % | none |
| markdown (markdownlint) | 0.7 | 0.7 | 0.9 | CACHED | 8 % | none |
| mermaid (mermaid-cli) | 1.7 | 1.8 | 2.6 | CACHED | 25 % | none |
| terraform | 0.1 | 0.1 | 0.0 | CACHED | 0 % | no target |
| python, typescript, coverage | 0.1 | 0.1 | 0.0 | SKIP | 0 % | SKIP: no target |
| env files and secrets of the commits (gate 5/6) | 0.4 | 0.4 | 0.5 | 0.6 | 5 % | none |
| audit (gate 6/6) | 0.3 | 0.2 | 0.2 | 0.3 | 2 % | none |
| the whole gate | 9.5 | 8.4 | 10.4 | 5.6 | 100 % | none |
| review (`reviewer`, claude-opus-5-5, medium) | 21.1 | not run | not run | not run | (outside the gate) | (step1: 1 FIX) |

- What this request changed for a person's project: nothing in the time or the findings of its gate (run 3a is run 1
  within noise); the first gate after the update runs uncached once. The cache works on an unchanged tree (run 3b,
  every validator CACHED, 5.6 s); C-2 of step1 holds for a tree with any change.
- Costliest of run 3a: the base and merge steps (2.6, not a validator) and mermaid (2.6), then iac (1.4) and secrets
  (1.1). No finding class new to the review.
- Candidate for a later part, besides C-1 to C-3 of step1: C-4, `check-workspace.sh`, the product's own gate, is in
  the ledger key of every check of a project (`workspace/scripts/check-ledger.sh` `ledger_key`), so any change to it
  invalidates the cache of every project's validations, which never run it.

AC-1 (measured in a throwaway copy, `tmp/ac1-copy`, with a comment appended to `index.py` and `aiwp-cmds.sh`,
`check-workspace.sh --base HEAD --no-cache --i18n-pending`, 28 processors, another session's tests loading the
machine): 10 suites selected (the 9 of the measurement and `test-playground.sh`, which takes `aiwp-cmds.sh` too), all
pass; validate 143 s, suites 1366 s; per suite `aiwp-gate` 1361, `aiwp-cmds` 823, `workspace-import` 581, `git-flow`
537, `workspace-import-folders` 510, `custom-repos` 445, `index` 186, `workspace-import-git` 124, `docker-fix` 103,
`playground` 92. Against the slowest suite of the same run (1361 s) the suites took 0.4 % more: met. Against the
slowest suite alone (623 s in the source measurement, so at most 748 s): not met; in parallel the suites slow each
other, and the suites took about 23 minutes against about 27 serial. W-1 below.

AC-4 (`bash tests/test-caw-work.sh`, the whole suite, through the record at level 2): `ok: 113 tests` in 196 s with
the default jobs and `ok: 113 tests` in 1656 s with `--jobs 1`, 8.4 times faster: met.

A defect of step2 found by the measurement: a first whole run of the gate hung 5.5 hours. The scenario
`test_AC24_settings_parser_fallback` runs the gate with a PATH of `limited_path`, which had no `mv` and no `sleep`;
the runner marks a suite's end by renaming its `.end.tmp` and waits with `sleep 0.2`, so the end never came and the
wait spun. Fixed in `4fd103a4`: with a suite to run and no `mv` or no `sleep` on PATH, the gate says
`suite runner: <tool> not found, so no suite can run` and fails, running none; a suite whose process is gone with no
end marker is a failure (`suite ended with no result ...`, repeated in the last lines), so the gate never waits
forever; `limited_path` holds `mv` and `sleep`. That first run also selected every suite: `--all` selects all of them,
not only "no stop at the first failure", so it was not the measurement; two suites failed one check each in it
(`aiwp-gate`, `workspace-import-folders`) with 28 suites at once and the other session's load, and both passed in the
measured run: an unstable test under load, not a defect.

Commits: `4fd103a4` fix(scripts): a suite of the gate that ends with no result fails, and the runner with no mv or
sleep fails closed, never waiting forever; `d8808f6a` test(scripts): the gate with no suite to run asks for no mv (the
qa's weak proof); `738dde4d` docs(requests): gate-parallel-jobs-tuned, the warning W-1 of step6.

Tests: through the execution record (level 1), the scenarios of `test-check-workspace.sh` the diff adds or touches,
by name: new `test_a_suite_killed_outright_fails_and_ends_the_gate` and
`test_a_suite_runner_without_mv_or_sleep_fails_closed` (each gate run bounded to 30 s, so a regression fails instead
of hanging); the call sites of `limited_path` (`test_AC24_settings_parser_fallback`, now seconds instead of a hang,
`test_AC24_empty_settings_is_invalid_with_every_parser`, `test_AC24_missing_tools_fail_closed`,
`test_secrets_tracked_env_is_skipped_outside_git`) and of the runner (`test_suites_run_at_the_same_time`,
`test_suites_print_the_same_lines_with_one_job_or_many`, `test_a_failing_suite_stops_none_already_running`,
`test_no_suite_starts_after_a_failure_unless_all`, `test_a_serial_suite_runs_alone_after_the_others`,
`test_a_gate_that_exits_stops_every_command_of_its_suites`, `test_AC24_suite_failure_and_missing_suite`,
`test_AC24_failed_and_missing_suites_repeated_at_the_end`, `test_AC24_failure_output_is_capped_at_30_lines`);
shellcheck of both files. All pass. At level 2, the measurements above (the gate, `test-caw-work.sh` twice).

Review: the `qa` (claude-opus-5-5, medium): no BLOCKER; 16 scenarios by name, all pass; 4 mutants planted by hand in a
throwaway copy, 3 killed; the survivor, the condition "only when a suite is to run" on the `mv`/`sleep` check, a weak
proof, covered in `d8808f6a` (the mutant planted again: 3 checks fail). The `reviewer` (claude-opus-5-5, medium, on
`aa80dc76..d8808f6a`): APPROVED, no finding; the fix a defect of step2 that section 7 allows here.

Decisions: the owner chose to measure AC-1 and AC-4 in this step ("Rodar agora nesta sessão"). The sample's third run
reused the installation of step1, since the gate's path did not change. W-1: request (below).

Warnings: W-1 request `maintainers/requests/to-do/gate-parallel-jobs-tuned.md` (AC-1 not met against the slowest suite
alone: the default jobs to be tuned and measured in a part of its own).

Deleted (AC-8): the sample's test installation (`tmp/test-install/20261222-003407/` of the clone, with
`projects/sample-catalog`, its bare origin, its work clone and the throwaway copy `tmp/ac1-copy`), by `rm`; `git
ls-files` holds none of it, `tmp/` of the clone is empty. The sample's pushes went only to its bare origin inside the
installation, deleted with it; no push left this machine but the work branch of this request.

Next step must know: none; this is the last step. `/caw-merge` writes the Execution block from these sections: the
tables of BR-8 (step1 and step6), AC-1 (met in the same run, not met alone, W-1), AC-4 (met), AC-6 (step5), AC-7 and
AC-8 (met).

## Execution

Branch `perf/proof-parallel`, six steps, each with its own review; the details of each are its `## Stopped` section
above.

Done, by step:

- step1: a throwaway sample project (a Python API, a React page, a Dockerfile per part, compose, a README and a Mermaid
  architecture) in a test installation; the project gate run twice around the fixes, the review once. No commit of
  code.
- step2: the product gate runs its selected suites in parallel (`--jobs`): `1f264556`, `06332876`, `96a79272`.
- step3: `tests/test-caw-work.sh` runs its scenarios in parallel (`--jobs`), with `tests/test-caw-work-runner.sh`:
  `1cfd545b`, `19cccb29`, `a1b6b662`.
- step4: a recorded test whose clone changed while it ran says so last, naming the files, and the rule says the clone
  stays untouched: `8b3fd3e0`, `2704621c`.
- step5: `request-time.py --from --to` measures one request inside a session: `4f22a597`, `7958683c`.
- step6: the sample on the delivered stack, AC-1 and AC-4 measured, a defect of step2 fixed (a gate run hung 5.5 hours
  with no `mv` or `sleep` on PATH): `4fd103a4`, `d8808f6a`; the request of W-1: `738dde4d`; the sample deleted.

Decisions: the default jobs (the processors, capped by the suites) and the order of the output (the suite list), as
the assumed decisions say; no suite starts after a failure unless `--all` (`NOT RUN`); a repeated `--only` of
`tests/test-caw-work.sh`, since `tests/proofs.json` already accepts a partial run; git is not watched by the record;
the window of `request-time.py` needs `--session`; AC-1 and AC-4 measured in step6 (the owner's decision); the
sample's third run in the installation of step1, the project gate's path being unchanged.

Deviations: BR-3's "`--only` stays refused as a proof" was left as it is, since the current rule of
`tests/proofs.json` already accepts a partial run; the fix of step6 (`4fd103a4`) changes the gate, which section 7
allows for a defect of a step of this request.

Acceptance criteria:

- AC-1: failed in its strict reading, met in the same run. 10 suites (the 9 of the measurement and
  `test-playground.sh`), all pass: suites 1366 s against the slowest suite of the same run, `aiwp-gate`, 1361 s; that
  suite took 623 s alone in the source measurement, so the strict bound was 748 s. W-1.
- AC-2: proven on stub suites (`test_suites_print_the_same_lines_with_one_job_or_many`); not run on the real suites
  (a whole `--jobs 1` gate).
- AC-3: proven (`test_a_failing_suite_stops_none_already_running`).
- AC-4: proven: `ok: 113 tests` in 196 s with the default jobs and in 1656 s with `--jobs 1`, 8.4 times faster.
- AC-5: proven (`Check.test_a_proof_whose_clone_changed_while_it_ran_says_so_and_does_not_count` of
  `tests/test-proofs.py`).
- AC-6: proven (`WindowTests` of `workspace/scripts/tests/test_request_time.py`).
- AC-7: proven: the tables of BR-8 in the sections of step1 and step6; run 2 and run 3 hold no finding.
- AC-8: proven: the sample's installation, clones and bare origin deleted; `git ls-files` holds none of it; no push
  left this machine but this branch.

Checks of this merge: `bash workspace/scripts/execute-before-commit.sh <clone> perf/proof-parallel origin/developer`
named the tests of the whole branch, all run at level 3 through `bash tests/caw-work.sh run`, all pass: 25 scenarios
of `test-check-workspace.sh` by name, `tests/test-caw-work-runner.sh`, 8 scenarios of `tests/test-caw-work.sh` (the
call sites of `run`), `test_run_record.py` (69), `test_request_time.py` (25) and the AC-5 test of
`tests/test-proofs.py`. The validations of the merge (`bash tests/check.sh --merge --base origin/developer
--i18n-pending`) run on the commit that holds this block; their result is in the closing board.

Warnings: W-1 (step6) request `maintainers/requests/to-do/gate-parallel-jobs-tuned.md`. Steps 1 to 5: none.

Left: `gate-parallel-jobs-tuned` (AC-1 in its strict reading); the candidates C-1 to C-4 of step1 and step6 for a later
part (a project's Python and TSX unlinted in its clone, a gate cache keyed on the whole target, the review as the only
finder of a build context, `check-workspace.sh` in the key of every project check).
