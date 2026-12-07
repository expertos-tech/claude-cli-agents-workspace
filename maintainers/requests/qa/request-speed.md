# Functional request: a faster request, each proof once and at the right moment

**Project:** claude-cli-agents-workspace

**Session:** rq-request-speed | rq-proof-once

This prompt is a development environment; our only concern is the security of the data.

**State:** ready. **Where it runs:** the work clone of the branch `perf/request-speed`, in the session that wrote it;
it changes the maintenance (`CLAUDE.md`, `.claude/`, `tests/`) and the product (`workspace/`). Design:
`maintainers/plans/request-speed.md` (decisions D-1 to D-9). Source: the owner, 2026-12-06. It replaces the pending
requests `test-the-difference.md` and `fast-suites.md`, which do not run.

## 1. Objective

A request takes far longer than its work asks for. Measured over 22 days: verification is 91% of the time spent in
commands, `check.sh` runs about 3.2 times per merge and grew from 18 seconds to over 7 minutes, 301 runs repeated a
proof with nothing changed since the last one, and every subagent starts with about 10 thousand tokens of rules it
does not read. The growth of `check.sh` has a known cause: the six commits of the git flow took
`tests/test-caw-work.sh` from 2150 to 3134 lines and 74 scenarios, its promotion, fix and way-down calls from 2 to
92, each scenario building real repositories with a remote and hooks (3 to 62 seconds each, one after the other),
and a merge that touches none of it still runs them all. This request is an investigation: each stage tests one hypothesis, measures it against that baseline
and ends with a decision of the owner, and what the owner decides is fixed in this same branch. The target is a
session as close as possible to a simple one, request by request, keeping the autonomy and the deterministic
validations already reached.

## 3. Business rules

- BR-1: every stage states a hypothesis, runs an experiment, measures it against the baseline and stops for a decision
  of the owner (adopt, adjust or drop). Nothing becomes a rule on an opinion: a rule, a skill, an agent or a script
  changes only after that decision, and in this branch.
- BR-2: two instruments judge every experiment. A fixed set of planted defects (a syntax error, a logic error, a
  broken layer pointer, a contradictory rule): a proof is loosened or moved only when the new arrangement still
  catches every defect the old one caught. A reference request, small and fixed, run end to end before and after a
  change, in a temporary repository with a remote of its own when the real flow is needed: time and cost are compared
  on the same input.
- BR-3: the execution record. When a work branch opens, its identity is written to a git-ignored file at the root of
  its clone, removed with the branch. Scripts record each run under `.work/logs/<branch identity>/` at the root, in
  the maintenance and in the product (`.work/` created when missing): one log per script with its steps, and one
  JSON file with the progress, the steps and where each result is. Each step records the commit it ran on. A step
  that passed with nothing changed since is not run again; a step that failed is. Only scripts write the record,
  never the model, and a result is read from the record, never produced by running the step again.
- BR-4: what a request proves, defined once. A stage: what it did works; unit tests only where the language of the
  change has them, only on what was created, changed and what calls it; nothing beyond what was asked; no
  contradiction created between documents, rules and scripts; what worked still works, by the load of the whole
  repository (in a project, its full build) and a dry run of each changed script that has one. `--help` proves
  nothing. The merge: the difference of the work branch against `developer`, nothing beyond the request, the same
  proof of "still works", and the review. The promotion keeps the full proof.
- BR-5: that definition is one data file read by the scripts and the skills, product and maintenance, and a check
  fails on a rule text that orders a proof outside it. Every contradiction and every unbounded wording the analysis
  listed is rewritten or removed.
- BR-6: the merge review runs in reviewer subagents with instructions and no context of the session, on opus at
  effort high unless the owner asks otherwise. Whether the merge keeps its qa and its double return review is decided
  from what they found in past merges.
- BR-7: a subagent never needs to read the rules of the workspace or of the maintenance. Its brief says what to do,
  how, and only the rules of that task, with its hard rules; a file it needs is given by path. It reports its
  progress to the executing session through the execution record, and the executing session works mostly as an
  orchestrator.
- BR-8: what the owner asks has priority over any rule. A request against a rule becomes one question that explains
  the rule and offers two answers: go on anyway, or cancel and follow the rule. The hard rules are a hypothesis too:
  each one is tested for the destructive error it prevents and for a deterministic validator that already covers it,
  and is kept, loosened or removed only by the owner's decision on that evidence, one by one.
- BR-9: the measurement stays after the investigation. The measurement scripts live in the repository with no private
  data; the telemetry records the text of each command; a report gives the verification time per request.

## 4. Acceptance criteria

- AC-1: Given a stage of this request, when it ends, then the request holds its hypothesis, the measure before and
  after, and the owner's decision.
- AC-2: Given the set of planted defects, when the adopted arrangement of proofs runs on each one, then every defect
  the previous arrangement caught is caught, and the time of both is recorded.
- AC-3: Given a work branch with a step that passed, when the same step is asked again with nothing changed, then it
  does not run and its result comes from the record; when a file it reads changed, or it had failed, then it runs.
- AC-4: Given a merge with a documentation commit made after the suite passed, when the merge goes on, then no suite
  whose inputs did not change runs again.
- AC-5: Given a rule, a skill or an agent that orders a proof the definition does not hold, when the check runs, then
  it fails and names the file and the line.
- AC-6: Given a subagent started by the executing session, when it takes its first turn, then its context holds the
  brief, its hard rules and the rules of its task only, and its size is recorded against the baseline.
- AC-7: Given a request of the owner that goes against a rule, when the session reaches it, then it asks once, with
  the rule explained and the two answers, and follows the answer.
- AC-8: Given the reference request, when it runs after the last stage, then its active time, its verification time
  and its number of runs are below the ones measured before the first change, and the closing report gives the three.

## 7. Out of scope

- The requests in progress `work-folder` and `index-json`: nothing they do changes here, and `.work/` is only used.
- A change of a proof of the promotions (`/caw-promote`, `/caw-bugfix`).
- What can wait with no priority: it becomes one new request per item.

## 11. Steps and effort

| Step | Profile | Effort | Why |
| --- | --- | --- | --- |
| The instruments: the baseline, the measurement scripts, the planted defects, the reference request, the execution record as a prototype | developer | high | every later decision rests on them |
| Skipping what passed: `check.sh` per suite, a merge with a documentation commit after it | developer | high | a wrong skip hides a break |
| The duration of `check.sh`: selection by what changed at a merge into `developer`, as the promotion already does; one scenario instead of a whole suite; the scenarios of a suite in parallel, once none shares state with another | developer | medium | clear scope, measured |
| "Still works": the load of the whole repository and the dry run of sample scripts, against the planted defects | developer, qa to prove | high | defines the proof of every stage |
| The merge: reviewer effort on past merges, what qa and the return review found, what is written before the run | developer | high | the gate of what enters `developer` |
| The subagents: the self-contained brief, the rules per task, the hard rules by hook, progress through the record | architect, developer | high | changes agents and hooks |
| The rules: the one definition of the proofs, the contradictions, the question on a request against a rule, the hard rules one by one | architect, developer | high | security rules |
| The close: the continuous measurement, the reference request again, the report with the decisions and the saving | developer, qa to prove | medium | clear scope |

The subagents of each step run with the step's effort, passed in the call.

## Assumed decisions

- Open: how `test-the-difference.md` and `fast-suites.md` leave the queue. Decided: their rows say they are absorbed
  into this request and do not run, their files stay where they are until the migration of `index-json` archives
  them. Reason: the rules on `developer` today have no archive.
- Open: what the identity of a work branch holds. Decided: whatever makes it unique and stable while the branch
  lives. Reason: the workspace decides how.
- Open: the commands the record covers. Decided: every proof of the flow, the suite of the merge included. Reason:
  the merge is where most repetition was measured.
- Open: how long a record is kept. Decided: until the owner deletes it; nothing removes it in this request. Reason:
  it is the data of the measurement.
- Open: the evidence that changes a hard rule. Decided: the owner decides each one at its stage, from the experiment.
  Reason: a hard rule changes only by the owner's decision.
- Open: the order with `merge-queue` and `final-review`, which change `/caw-merge` too. Decided: this request first.
  Reason: it changes what the merge runs.
- Open: who enters `developer` first among this request, `index-json` and `work-folder`. Decided: whoever finishes
  first; the others bring `developer` into their branch before their merge. Reason: they change shared scripts.
- Open: the model time of the subagents, the largest measured block. Decided: the stage of the subagents also
  measures model, effort and the size of a stage. Reason: no other stage reaches it.
- Open: acceptance criteria. Decided: AC-1 to AC-8, derived from the BRs. Reason: the plan brings only the rules.

## Authorizations

- Authorized: this request runs in its own branch before it is on `developer`, moved to `doing/` in that branch and
  never by `start`, with one merge at the end. Reason: "no final apenas um /caw-merge e tudo sobe para developer".
- Authorized: all the subagents of this session run on Fable. Reason: "nessa sessão, todos os subagentes em fable".

## At the end

One merge of the whole branch into `developer`, typed by the owner. Each item left for later is written as a new
pending request before that merge.

## Investigation

### Baseline (2026-12-06, before any change)

Measured from the session transcripts and the local telemetry, read only.

| Measure | Value |
| --- | --- |
| Verification share of the time in commands | 91% (18.7 h of 20.5 h, 22 days) |
| Verification share of the thread time | 27% (API 48.3 h, tools 20.8 h) |
| Active time with a proof running, 16 request sessions | 12h12m of 24h46m (49%) |
| Model time of the subagents, same sessions | 13h50m (60% of their active time) |
| `check.sh` outside a merge, same sessions | 32 runs, 3h38m |
| `check.sh` runs per merge, 66 sessions | about 3.2 |
| Median duration of `check.sh` | 18 s (2026-11-17), 7m29s (2026-12-06) |
| Runs with nothing changed since the same proof | 301 runs, 1h35m |
| Context of a subagent at its first turn | 14 to 36 thousand tokens (median per agent) |
| Rules inherited by every subagent | about 10 thousand tokens |
| Subagents at the merge review on effort medium | 30 of 31 |

### Stage 1: the instruments (effort high)

Hypothesis: without a fixed input and a fixed set of defects, no later stage can tell a faster arrangement from a
weaker one. Experiment: build four instruments and run each once. Measure: each instrument runs and reproduces the
baseline's order of magnitude. Decision of the owner: the format of the execution record, and whether the instruments
are enough to judge the next stages.

- The reference request runs end to end in a throwaway copy of this repository with a local bare remote, by a
  headless session with no prompts inside that copy only (owner's decision, 2026-12-06).

Result (2026-12-06). The four instruments exist and ran:

- The execution record: `workspace/scripts/run-record.py` (`init`, `run`, `show`, `last`), wired into
  `tests/caw-work.sh open` and `run`. The identity is the first 12 characters of the SHA-256 of the branch name and
  its start commit, in `.work-branch-hash` of the clone, kept out of git by the clone's exclude file. A record that
  cannot be written never blocks the command.
- The planted defects: `tests/proof-lab/defects.py`, ten defects. Against the proof of a merge
  (`tests/check.sh --base origin/developer --i18n-pending`, 613 s on a clean copy, four copies in parallel):

  | Defect | The merge proof | A targeted proof |
  | --- | --- | --- |
  | 01 bash syntax | caught, 245 s | `bash -n`, under 1 s |
  | 02 python syntax | caught, 831 s | the script's unit tests, 4 s |
  | 03 logic of `caw-work.sh` | caught, 834 s | one scenario of its suite, 7 s |
  | 04 logic of a product script | caught, 835 s | its unit tests, 1 s |
  | 05 broken layer pointer | caught, 839 s | the layers check, under 1 s |
  | 06 hook registration removed | caught, 838 s | the hook's suite, 24 s |
  | 07 markdown lint | caught, 838 s | markdownlint on the file, 1 s |
  | 08 contradictory rule | missed | none: only a review reads it |
  | 09 guard weakened | caught, 792 s | its unit tests, 3 s |
  | 10 logic of a root hook | caught, 635 s | the hook's suite, 21 s |

  Every defect the merge proof catches is caught by a targeted proof in under 30 seconds; none of them catches the
  contradictory rule.
- The time of a request: `workspace/scripts/performance/request-time.py`. On the 13 sessions of the baseline that had
  ended, its numbers equal the analysis (proof runs 1004 against 1006).
- The reference request: `tests/proof-lab/reference.sh`, with its dry run and a headless smoke; the copy lives
  outside the repository tree, because the root's git facade refuses a `developer` branch under `tmp/work/`. The real
  end-to-end run waits for the owner.

A finding of the stage itself: the new scenario of the execution record passed alone and failed in the whole suite,
twice, because another scenario of `tests/test-caw-work.sh` exports its session id for the rest of the run. Only the
full suite showed it, at about ten minutes a round. A scenario run alone or in parallel is safe only once no scenario
leaks state into another (stage 3).

### Owner's instruction (2026-12-07)

The session takes the decisions the tests need without asking, and ends with one complete plan to make the
maintenance faster, everything in it meant to reach the product too. One rule: nothing is modified before the owner
approves that final plan. So from here the stages are experiments only, in throwaway copies and git-ignored folders:
no rule, skill, agent or script of the flow changes in this branch, and the instruments already committed stay as
they are, not in effect, until the plan says what becomes of them.

Decisions taken under it: the reference request runs for real, headless, in its throwaway copy, with a budget cap; the
format of the execution record stays as built, for the plan to confirm; the groups of tests, the one format of the
proofs and the product's `custom/my-tests/` are designed in the plan, none built now; the comparison of the reviewer's
effort uses the model the merge really uses, the one exception to "all subagents on Fable".

### The experiments and the final plan (2026-12-07)

Nine experiments ran under that instruction, all in throwaway copies: the reference request end to end (38 minutes,
34 of them two full runs of `tests/check.sh` at the merge), the merge proof part by part and scenario by scenario, the
session's git facade on the suite's PATH, the scenarios side by side, the proof after a one-line document commit, the
selection by what changed replayed on the last 60 pushes, a prototype of the three remedies through the planted
defects (the same 9 of 10 caught, a clean copy in 164 seconds instead of 613), the reviewer and the developer at
effort medium against high on the same input (the same findings and the same decisions), the first-turn context of a
subagent, the hard rules against the code, and the past reviews. The comparison of the developer's effort also used
the model the flow really uses, the same exception as the reviewer's.

The results, the design and the decisions for the owner are in `maintainers/plans/maintenance-speed.md`, saved in the
owner's language.

### Closed as an investigation (2026-12-07)

The owner split the plan in two parts and took its building out of this request: the remaining stages listed in
"Steps and effort" do not run here. This branch enters `developer` with the instruments of stage 1, the plan and the
two requests that follow it, and nothing of the flow changed: `maintenance-speed-part-1.md` builds the fix (a change
is proven in the request that makes it, merges, promotions and fixes with no suite, one temporary git repository
for a flow change, the Python bytecode cache), and `maintenance-speed-part-2.md` measures again on that stack and
writes a part 3 only if a correction is still needed. BR-1's decision of the owner for each hypothesis is the plan's
section "Decisões".

## Execution — 2026-12-07, merged into developer

- **Done, by step:** The plan and the request (16f6bb7, docs(plans): add request-speed; c116391, docs(requests): add
  request-speed; 03f865c, docs(requests): request-speed names the cause of the check.sh growth), moved to `doing/` in
  this branch by its authorization (21e0025, chore(requests): start request-speed). Stage 1, the instruments (effort
  high): the baseline and the stage (25e01b9, docs(requests): request-speed baseline and stage 1); the execution
  record `workspace/scripts/run-record.py`, wired into `tests/caw-work.sh open` and `run` (6e1b5e3, feat(scripts):
  run-record keeps the execution record of a work branch); the planted defects `tests/proof-lab/defects.py` and its
  ten defects (0ed9006, test(tests): proof-lab, planted defects that judge an arrangement of proofs);
  `workspace/scripts/performance/request-time.py` (facab41, feat(scripts): request-time says where the time of a
  request goes); the reference request `tests/proof-lab/reference.sh` (1be7056, test(tests): proof-lab, the reference
  request run end to end headless); the execution record scenario of `tests/test-caw-work.sh` freed from the session
  id another scenario exports (7240b6c, test(tests): the execution record scenario takes no session id from another
  scenario; a8bc81b, test(tests): the execution record scenario takes the session id out of the environment); the
  result (3a8ee19, docs(requests): request-speed, the result of stage 1). Then, under the owner's instruction of
  2026-12-07, experiments only (7597953, docs(requests): request-speed, experiments only until the final plan) and the
  final plan `maintainers/plans/maintenance-speed.md` (ceaf36f, docs(plans): maintenance-speed, the final plan of the
  request-speed investigation), revised (d7f5ca4, 1b4c1d5, ac30087, 3f857d2, 18ed318, 5f95dd2,
  33f95f7, f82c7b2: the cost of a facade call, the facade check in Go, the place of the bytecode cache, the suites
  side by side, the flow scenarios, the proof in the request that changes the thing); the plan split in two requests
  (b2a9e3d, docs(requests): maintenance-speed in two parts, the fix first; 308575f, docs(requests):
  maintenance-speed-part-1 runs in the perf/request-speed branch). After `work-folder` entered `developer`:
  `origin/developer` merged in (8e5a604) and the clones named by their new place (6e80f3f, fix(scripts): the work
  clones under .work/clones in what this branch wrote; d6ad7ca, style(scripts): request-time docstring within the
  line limit).
- **Decisions:** the owner's, recorded in "Investigation": the reference request runs in a throwaway copy by a
  headless session; from 2026-12-07 experiments only, nothing of the flow changed before the final plan is approved;
  the format of the execution record kept as built; the comparisons of the reviewer's and the developer's effort on
  the model the flow really uses. The owner then split the plan in two parts and took its building out of this
  request ("Closed as an investigation").
- **Deviations:** the stages after stage 1 did not run as stages: their hypotheses ran as the nine experiments of the
  plan, in throwaway copies, and what they found is built by `maintenance-speed-part-1` (this same branch) and
  measured again by `maintenance-speed-part-2`. The instruments of stage 1 were committed before the instruction that
  froze the flow, and stay.
- **Acceptance criteria:** AC-1 proven for stage 1 (its hypothesis, the baseline, the result and the owner's
  decisions in "Investigation"); the other stages did not run (Deviations). AC-2 proven on a prototype in a throwaway
  copy (the same 9 of 10 caught, a clean copy in 164 s instead of 613 s); for the arrangement adopted, AC-8 of
  `maintenance-speed-part-1`. AC-3 and AC-4 not proven here: the record keeps each step with its commit and result
  (`run-record.py`), and the skip of a recorded pass is built and proven by `maintenance-speed-part-1` (its AC-3).
  AC-5, AC-6 and AC-7 not built: out of the investigation as closed; the plan holds their findings. AC-8 not run: the
  reference request ran once before any change (38 minutes); the run after is part 2's.
- **Checks:** the instruments ran once each in stage 1 ("Investigation", "Result"). The proofs of their areas at
  this merge are those of the whole branch, in `qa/maintenance-speed-part-1.md` "Checks"; the merge's
  `bash tests/check.sh --merge --base origin/developer --i18n-pending`: its result on the sha merged is in the
  merge's summary.
- **Warnings:** the decisions come from the warnings board of the merge (to be filled).
- **Left:** `maintenance-speed-part-2`, which measures again on what part 1 built (the reference request included).
