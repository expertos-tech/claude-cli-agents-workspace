# Functional request: a request with several steps enters developer only after its last step

**Session:** rq-steps-merge | rq-step-review

This prompt is a development environment; our only concern is the security of the data.

Builds the plan `multi-step-requests` (`maintainers/plans/`), with its improvements I-1 to I-5 accepted by the owner.
Source: a real case of the product, a seven-step request of an installed workspace: a `/merge` after step2
took the code into `developer`, deleted the work branch, destroyed the Docker copy and moved the request to `dev`, so
`/request` refused step3; the same merge's review found two BLOCKERs of step1.

## 1. Objective

A request split in steps runs one step per session and reaches `developer`, and `dev`, only after its last step. Each
step starts from the current `developer`, is tested on what it changed and reviewed on what no review saw, and leaves
a short summary
the next steps read. A request with one step or none works as today.

## 3. Business rules

- BR-1: While a request with more than one step has a step not `done`, `/merge`, the gate's phase 2 and `merged`
  refuse it, change nothing and name the next step. The closing board of a step offers the next step
  (`/request <name>`, with its id and effort), never `/merge`.
- BR-2: In a request with more than one step, each step record keeps the commit the step started from (`base`, written when it goes to `doing`) and the
  commit its review approved (`sha`, required when it goes to `done`). The next step is the first one not `done`,
  computed by the index script and shown by `index show` and `index progress`, never stored.
- BR-3: Before its first change, a step brings `developer` into the work branch (a merge commit; none when `developer`
  has nothing new), pushes it and records that commit as its `base`. A conflict is resolved in the clone before the
  step's work.
- BR-4: A step closes with its tests on `base..HEAD`, what the step changed (level 2 of `workspace/rules/quality.md`
  "Test levels", narrowed to what the step changed and what calls it), and its review on what no review saw yet
  (BR-11): the `qa` when that changes code with business rules or their tests, then one `reviewer`, given the step's
  BR, AC and `## Stopped`, and the resolution of the merge of BR-3 when it had a conflict. A BLOCKER is fixed in the step, with the return review; a WARNING goes to the warnings
  board; a FIX is applied. Only an approved review makes the step `done`; nothing moves on `developer` and the work
  branch stays.
- BR-5: Every step that ends, or whose wave stops inside it, writes in the request's file
  `## Stopped — <step id> — <yyyy-mm-dd>`, in one fixed format: what it built (modules, routes, tables, screens), the
  commits and the branch, the decisions and their reason (and where they are recorded), what it left pending or
  deferred, the warnings and their decisions, its review result, the test command and how to run the app, and what the
  next step must know or must not redo. Short and factual: the one summary of the step. In a request with more than
  one step, a step with no such section cannot be set `done`. The resume and the start-over of a request in progress
  read its last `## Stopped` section, of this form or of the forms written before it (`## Stopped` and
  `## Stopped — <yyyy-mm-dd>`, the `Discarded on <yyyy-mm-dd>: started over.` line included), as today.
- BR-6: `/request` reads the `## Stopped` of every earlier step, in order, before the step's first change, and writes
  them as text into the brief of each subagent of the step; it never rebuilds them from the git history.
- BR-7: With every step `done`, `/merge` runs phase 1 as today on the whole work branch. Its review covers only what
  no review saw yet (BR-11: phase 1's merge of `developer` and its resolution, the CHANGELOG commit, fixes, anything
  committed after the last step; with no step holding a `sha`, the whole work branch, as today); with nothing there
  but what BR-11 leaves out, no review. The `## Execution` block is built from the steps' `## Stopped`, in order, plus the
  final merge's own checks and review. Phase 2 works as today.
- BR-8: Steps may be added, split or reordered while the request runs (a request with no steps gains them; a step
  becomes two), in a commit of their own (`chore(requests): steps of <name>`) checked by the index: only the steps and
  their history change, and a step `done` never changes. A step `done` whose `sha` is not in the work branch (not an
  ancestor of its `HEAD`) does not count as `done`: when `open --request` opens the request on a new work branch, after
  `close --discard` with or without `--start-over`, those steps go back to `pending` in one commit of step records; in
  the maintenance the step records lived on the old branch and `developer` holds them as added, so nothing is
  committed.
- BR-9: The task's Docker copy is kept between steps: closing a step does not destroy it, and the next step updates it
  in place, with the same group and ports, also when the work folder was recreated by `--resume`. Only the final phase
  2 or `close --discard` destroys it. Each step's closing board gives its addresses.
- BR-10: `index move <name> doing --repair --reason "<text>"` brings back from `dev` to `doing` a request with a step
  not `done`, in one commit made and checked by the script (`chore(requests): repair <name>`), the reason in its
  history; refused when every step is `done`.
- BR-11: No work reaches `developer` unreviewed. The review of a step, and the final `/merge`'s, covers everything the
  work branch gained since the last reviewed point, read when the review runs and never stored on a step: the `sha` of
  the step done last, when it is still in the work branch (an ancestor of `HEAD`); with no such `sha`, or a step
  closing with no `base`, `developer` itself
  (`developer...HEAD`, as the merge review does today). What `developer` brought by a merge is left out, its conflict
  resolution kept; the step records (the index entry and the `## Stopped` sections) are left out. So a fix from a
  warnings board or a plan committed between two steps, the steps of a request that ran before this flow (kept as
  they are) and work committed before a request gained its steps (BR-8) are all reviewed by the next review. A
  migration, once, only lists each request in `dev` with steps not `done`, with them, for the person to decide on the
  repair, request by request.
- BR-12: The product first. The maintenance does the same through its layers and the product's scripts, with no rule
  of its own; since its index and its code share the work branch, an intermediate `/caw-merge` only refuses (BR-1), and
  the step records, the `## Stopped` sections and a plan or request written during the work enter `developer` at the
  final merge.

## 4. Acceptance criteria

- AC-1: Given a request with steps `step1 done, step2 done, step3 pending`, when `/merge` runs, then nothing moves on
  `developer`, the work branch stays on the remote, the request stays in `doing` with `step3` as its next step, and the
  closing board's `➜ Next:` is `/request <name>`.
- AC-2: Given the same request, when `merged` or the gate's phase 2 is called for its clone, then each refuses, names
  `step3` and changes nothing.
- AC-3: Given `developer` with new commits, when a step starts, then `developer` is merged into the work branch, it is
  pushed, its `base` is that merge commit, and `base..HEAD` holds none of the commits `developer` brought; given
  `developer` with nothing new, then no merge commit is made.
- AC-4: Given that merge with a conflict, when the step closes, then its review covers the resolution as well as the
  step's difference; with no conflict, what BR-11 covers, with nothing of the merge.
- AC-5: Given `step2` ending, when its tests and review run, then its tests cover `base..HEAD` and its review what the
  work branch gained since `step1`'s `sha`, less what `developer` brought and the step records; approved, `step2` is
  `done` with its `sha`; with a BLOCKER open, it stays `doing`.
- AC-6: Given a step set `done`, then `index show` and `index progress` name the next step not `done`; given a step of
  a request with more than one step with no `## Stopped` in the file, then setting it `done` is refused.
- AC-7: Given `step1` and `step2` done, each with its `## Stopped`, when `/request <name>` starts `step3` in a new
  session, then the session reads both before its first change, and each subagent brief of `step3` carries them as
  text.
- AC-8: Given the last step approved, when `/merge` runs, then the code enters `developer`, the work branch is deleted
  from the remote, the request moves to `dev` with its `## Execution` built from the steps' `## Stopped`, and the
  review covered only what came after the last step's `sha`.
- AC-9: Given a request with one step or none, then everything behaves as today.
- AC-10: Given a running request with no steps, when the session adds steps, then the index records them in one checked
  commit; given a change to a step already `done`, then it is refused; given a request with `step1` done that was
  discarded, when `open --request` opens it on a new work branch from the base, then `step1` is `pending` again.
- AC-11: Given the Docker copy of `step1`, when `step2` starts and publishes, also after `--resume`, then the same group
  and ports are updated, not a new group; when the final phase 2 runs, then the copy is destroyed.
- AC-12: Given a request in `dev` with `step3` pending, when the repair runs, then it is in `doing` after one checked
  commit with the reason in its history; given every step `done`, then the repair is refused.
- AC-13: Given a request in `doing` with `step1` and `step2` done before this flow and `step3` pending, when `step3`
  closes, then its review covers `developer...HEAD`, and `step4` after it what the work branch gained since `step3`'s
  `sha`; given a request with
  every step done before this flow, when `/merge` runs, then its review covers the whole work branch; given a request
  with no steps that committed work and then gained `step1` and `step2`, when `step1` closes, then its review covers
  `developer...HEAD`; given a commit other than a step record between `step1`'s `sha` and `step2`'s start (a fix from
  the warnings board, a side plan), when `step2` closes, then its review covers it; given the migration, then each request in `dev` with steps pending is listed in its report.
- AC-14: Given the inputs of AC-1, AC-2 and AC-12 in the maintenance (`/caw-merge`, `bash tests/caw-work.sh merged`),
  then the results are the same as in the product.

## 7. Out of scope

- A second branch marking where a step started (`<type>/<slug>-steps-root`), a stored next-step field and a file per
  step in a folder beside the request: replaced by BR-2 and BR-5 (plan, I-1 to I-3).
- Steps running in parallel.

## 11. Steps and effort

### step1: the index: where a step started and what was approved, the next step, steps changed while running, repair, migration

Why: every other step reads and writes these records. Covers: BR-2, BR-5 (the refusal), BR-8, BR-10, BR-11 (the
migration's list), AC-6, AC-10, AC-12, AC-13 (the migration's list).
Proofs: `bash tests/check.sh --part product --base origin/developer --i18n-pending`; `bash tests/test-caw-work.sh`.

### step2: a step's start and close in /request: developer brought in, the step's review, its summary, the copy kept

Why: the new life of a step, usable with the merge still refusing. Covers: BR-3, BR-4, BR-5, BR-6, BR-9, BR-11 (the
review of a closing step), AC-3, AC-4, AC-5, AC-7, AC-11, AC-13 (the review of a closing step).
Proofs: `bash tests/check.sh --part product --base origin/developer --i18n-pending`; `bash tests/flow-lab.sh rehearse
<work>`, `python3 -m unittest discover -s workspace/scripts/tests -p test_guard_flow.py` and
`bash tests/test-caw-guard.sh` when the git flow's paths change.

### step3: /merge, the gate and merged: refused with steps pending, the final review after the last step

Why: closes every path into `developer` and `dev`. Covers: BR-1, BR-7, BR-11 (the final review), AC-1,
AC-2, AC-8, AC-9, AC-13 (the final review).
Proofs: `bash tests/check.sh --part product --base origin/developer --i18n-pending`; `bash tests/test-caw-work.sh`
when `workspace/scripts/index.py` or `workspace/scripts/lib/flow-*.sh` changes.

### step4: the maintenance by its layers: /caw-request, /caw-merge, tests/caw-work.sh

Why: the maintenance runs the product's behavior, proven apart. Covers: BR-12, AC-14.
Proofs: `bash tests/test-caw-work.sh`.

## Assumed decisions

- Open: the order with `scripts-given-repo-and-path`. Decided: `required` (plan, D-2), then `suggested` by the
  owner on 2026-12-12, to run it while that request is still in `doing`. Reason: both change `open`, `close`, `merged`
  and the publications of both sides, so the steps that touch them bring `developer` in once that request is merged
  and resolve its conflicts there.
- Open: the efforts of the step's review. Decided: `qa` `high`, `reviewer` `medium`, as the merge's today. Reason: the
  same review on a smaller range.
- Open: the `base` of a step. Decided: the work branch's `HEAD` when the step starts, after BR-3's merge; it bounds the
  step's tests, while its review starts at the last reviewed point (BR-11). Reason: the tests read what the step
  changed, and the review everything no review saw.
- Open: the steps of a request discarded or started over. Decided: back to `pending` when it opens on a new work
  branch without their code. Reason: a step whose code is not in the branch would let the request reach `developer`
  without it.
- Open: acceptance criteria. Decided: AC-1 to AC-14, from the owner's text, with the plan's improvements. Reason: the
  owner's criteria, rewritten for BR-2 and BR-5.

## Stopped — step1 — 2026-12-13

- Built: in `workspace/scripts/index.py` and its schema, a step's `base` and `sha` (lists of `{name, sha}`, one per
  repository, the shape of `repos`), required at `doing` and `done` in a request with more than one step, and `done`
  refused without this section; the next step computed and shown by `index show` (`next`, also in `--json`) and
  `index progress`; `set steps=` that never changes a step's status nor a `done` step, with a `steps` history entry
  while the request runs; `steps-reset --at <repo>=<path>` (a `done` step whose `sha` is not an ancestor of `HEAD`
  goes back to `pending`); `move <name> doing --repair --reason`; the read-only `repairs` list (with
  `--index-command`); `shape --steps`, `--reset`, `--repair` and `--step` with `base` and `sha`. In
  `workspace/scripts/aiwp-cmds.sh`, the repair, the steps change and the reset committed at once in `custom/` and
  pushed (`chore(requests): repair <name>`, `steps of <name>`, `steps of <name> reset`), and `open --request` running
  the reset on every clone; `workspace/scripts/lib/index-driver.sh` knows those three titles. `set <name> --step`
  resolves a name a plan shares to the request.
- Commits: `74a13ac` (feat), `166596c` (fix of the qa's findings), branch `feat/multi-step-requests`.
- Decisions: the migration of BR-11 is `index repairs`, run once by the person after updating, the instruction in the
  product CHANGELOG's "After updating" at the final merge, so the installer (`aiwp.sh`) and its test installation stay
  out; the guard of `steps=` holds for a request not in `to-do` with more than one step (AC-9); a `done` step's `base`
  and `sha` never change, only `steps-reset` reopens it; the maintenance passes
  `--index-command "bash tests/caw-work.sh index"` to `repairs` (step4).
- Pending for later steps: step2 writes `base` at a step's start and `sha` at its close from `/request`; step4 maps the
  maintenance (`tests/caw-work.sh` has no transition commit for the repair yet). Not covered by a test: `close
  --discard --start-over` before the reset (same `open` path, tested after a plain discard) and a request with no
  steps gaining them through the `aiwp-cmds.sh` wrapper (covered at index level).
- Warnings: none. Real data: `index repairs` lists `my-docker` in `dev` with `step4` pending, for the owner to decide.
- Review: the step review of BR-4 applied by hand (step2 builds it): `qa` (high) found a BLOCKER (`steps=` made a step
  `done` with no `sha` nor this section) and a WARNING (`sha=null` on a `done` step), both fixed in `166596c`;
  `reviewer` (medium) on `origin/developer...166596c`: APPROVED, no findings.
- Tests: `python3 -m unittest workspace/scripts/tests/test_index.py`; `bash
  workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh --only <scenario>`; the step's proofs `bash tests/check.sh
  --part product --base origin/developer --i18n-pending` and `bash tests/test-caw-work.sh`, both passed on `166596c`.
- Next step must know: from this commit on, `index set --step` on this request needs `base=` at `doing` and `sha=` plus
  its `## Stopped — <id> — <date>` section at `done` (the clone runs its own `index.py`); step1 has no `base` (it
  started before the field existed), so step2's review covers what the branch gained since step1's `sha`.

## Stopped — step2 — 2026-12-13

- Built: `workspace/scripts/aiwp-cmds.sh` `step start <work>` (the base fetched and merged into each work branch with
  `--no-ff` when it has something new, pushed by the clone's hook; exit 3 at a conflict, nothing recorded; `HEAD`
  recorded as the step's `base` with status `doing`), `step done <work> [--at <repo>=<sha>,...]` (the `sha` the review
  approved, an ancestor of `HEAD`) and `step range <work>/<clone>` (what the step's review covers); the new
  `workspace/scripts/step-range.py` (BR-11's range: from the `sha` of the step done last while the branch holds it,
  else `<base>...HEAD`; each commit `review`, `resolution` or `skip`; `--exclude` for step records that share the work
  branch); `agent-copy.py` takes the ports of the running group when the ports file is gone (BR-9); `open --resume`
  under another work than the start commit names prints an `attention:` line. Rules: `workspace/rules/git.md`
  "Waves" (step start, the step's review, this fixed format, step done, the copy kept), `review.md` (the review of a
  step and its qa), `quality.md` (a step's level 2 on `base..HEAD`), `/request` step 5 and its resume.
- Commits: `e6102f8` (feat), `0c0d813` (docs), `f752b62` (test: step-range measured without git), `e384aa7` (fix of
  the qa's FIXes), branch `feat/multi-step-requests`.
- Decisions: the start and the end of a step are script commands over `index set --step`, so `base` and `sha` are
  never typed by hand; the review range is a reusable script the maintenance calls with its own `--exclude`
  (step4); a resume under another work name opens with an `attention:` line, not a refusal; this step ran its own
  start by hand (`index set --step step2 status=doing base=...`), since `step start` did not exist yet.
- Pending for later steps: step3, the refusal of `/merge`, the gate's phase 2 and `merged` with steps pending, and
  the closing board offering the next step instead of `➜ Approved: /merge` (`git.md` "Waves"); step4, the
  maintenance's mapping of `step start|done|range` in `/caw-request` and `tests/caw-work.sh` (the excludes
  `maintainers/requests/index.json` and the request's file).
- Warnings: none.
- Review: `qa` (high): no BLOCKER or WARNING, three FIXes applied in `e384aa7` (the `--at` error naming another
  repository's sha, the `--at` tests, the circular order of the review and this summary); `reviewer` (medium) on
  `166596c..e384aa7` (`a84a400` skipped as a step record): APPROVED, no findings.
- Tests: `python3 -m unittest workspace/scripts/tests/test_step_range.py workspace/scripts/tests/test_agent_copy.py`;
  `bash workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh --only <scenario>`. The proof `bash tests/check.sh --part
  product --base origin/developer --i18n-pending`: its validations passed, and its 9 selected suites each passed
  alone (aiwp-cmds, check-workspace, custom-repos, playground, the three of workspace-import, aiwp-gate, git-flow), but
  the whole command stopped twice at the 15 minutes (the suites take about 28 minutes in all, aiwp-gate 589 s alone),
  so its recorded pass is left to `/caw-merge`, which runs a missing proof. `bash tests/test-review-fixtures.sh`
  passed.
- Next step must know: from this commit on a step of this request starts with `step start` and ends with `step done`
  in the product; in the maintenance they are not mapped yet (step4), so step3 records its own start by hand as this
  one did, with `base=` the clone's `HEAD` after merging `origin/developer`; step3's review starts at step2's `sha`
  (`e384aa7`), and the commit of this section is a step record.

## Stopped — step3 — 2026-12-13

- Built: `workspace/scripts/index.py steps-left <name> [--json]` (read only: a request with more than one step and a
  step not done exits 1 naming the steps left and the next one; every step done, one step or none, exit 0);
  `workspace/scripts/lib/index-driver.sh` `index_steps_done` (the refusal line: the steps left, `<command> <name> runs
  <next> next`, "nothing changed"; an index that cannot answer refuses too), called before anything changes by
  `aiwp-gate.sh` phase 1 (before the base is synced) and phase 2 (before the person's order is read), for an ordinary
  branch whose work records a request (`.work/clones/<work>/.request`), and by `aiwp-cmds.sh merged` (before the
  record of phase 1, so it names the step). Rules: `git.md` "Waves" (a step with steps left offers `➜ Next step:
  /request <name> (<id>, <effort>)`, never `/merge`) and "Requests", `/merge` "Which work" (refused before step 1,
  `➜ Next: /request <name>`), its step 5 (the final review and its qa on `step range` after phase 1; nothing to review:
  no review) and step 8 (the Execution block from the steps' `## Stopped`), `review.md` "When", `/request`, the usage
  guide, `scripts/README.md`.
- Commits: `342e85b` (merge of `origin/developer`, the start of the step, its conflicts resolved: the start by the
  person's decision of `2026-12-12-order-is-a-question` kept beside the repair and the steps: history `reason` and
  `accepted`, `move --repair` and `--start-anyway`, never together, `commit_move` taking the shape argument and then
  those of `index move`; the index merged by the merge driver run with this branch's `index.py`, since the driver
  configured in the clone runs the root's, which knows no `base` or `sha`), `f9e9e3e` (feat), `1f44a2b` (docs), `07c89da` (test: the qa's FIX), branch
  `feat/multi-step-requests`.
- Decisions: the decision of "steps left" lives in `index.py`, reused by the gate, `merged` and the maintenance (step4),
  and the refusal line in `index-driver.sh`, its `/request` passed by the caller (`/caw-request` in the maintenance);
  the final review range needs no code: `step-range.py` already starts at the `sha` of the step done last when every
  step is done (its tests cover it), so BR-7 is in the rules of `/merge` and `review.md`; a fix branch of `qa` or
  `main` and a work with no request are never checked.
- Pending for later steps: step4 maps the maintenance: `/caw-merge` and `tests/caw-work.sh merged` call
  `index_steps_done` with `/caw-request`, and `/caw-request` maps `step start|done|range` with the excludes
  `maintainers/requests/index.json` and the request's file. The proofs `bash tests/check.sh --part product --base
  origin/developer --i18n-pending` and `bash tests/test-caw-work.sh` were not run whole: the hard rule of
  `execute-before-commit.sh` forbids a whole suite; their recorded pass is left to `/caw-merge`, which runs a missing
  proof.
- Warnings: none.
- Review: `qa` (high): PASS, no BLOCKER or WARNING, one FIX applied in `07c89da` (phase 2's refusal proven in a session
  with no `/merge` typed, so before the person's order is read); `reviewer` (medium) on `e384aa7..07c89da` (the
  resolution of `342e85b` included, `b51fab4` skipped as a step record): APPROVED, no findings.
- Tests: `python3 -m unittest workspace/scripts/tests/test_index.py` (156, after the merge) and `-k test_steps_left`;
  `bash workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh --only <scenario>` (the merged refusal, merged, open
  --request, start-anyway, refusals, close --discard, repair, steps reset); `bash
  workspace/scripts/tests/aiwp-gate/test-aiwp-gate.sh --only <scenario>` (steps left refused by both phases, one step as
  before, the happy path); `bash workspace/scripts/tests/index/test-index.sh`; `bash tests/test-caw-work.sh --only
  <scenario>` (start, start-anyway, eligibility, merged in the branch).
- Next step must know: step4 starts from `developer` merged again (the maintenance has no `step start` yet: record
  `base=` by hand as steps 2 and 3 did); its review starts at step3's `sha`; this section's commit and the index entry
  are step records.

## Stopped — step4 — 2026-12-13

- Built: `tests/caw-work.sh` `step start|done|range <work> [--request <name>]`, the product's step life with the
  step records in the index of the work branch: each record one commit of the clone made from its `HEAD` by the
  product's `index_head_set` (`chore(requests): step <id> of <name>`, checked by `index.py shape --step` before `HEAD`
  moves), then pushed after the terms scan; `step start` merges `origin/developer` into the work branch when it has
  something new (exit 3 at a conflict, nothing recorded); `step done [--at <sha>]` needs the step's `## Stopped`
  committed; `step range` runs this root's `step-range.py` excluding `maintainers/requests/index.json` and the
  request's file. `merged` refuses a request with a step not done (the product's `index_steps_done`, with
  `/caw-request`), after the entry is read and before anything changes. `index move <name> doing --repair --reason`
  is a transition commit on `developer` (`chore(requests): repair <name>`, `shape --to doing --repair`), and
  `index repairs` names it (`--index-command "bash tests/caw-work.sh index"`). In the product,
  `index_step_state` moved to `workspace/scripts/lib/index-driver.sh`, so `aiwp-cmds.sh` and `caw-work.sh` read the
  current step with the same code. Rules: `.claude/rules/git.md` (the step life of the product's "Waves" kept by
  reference, the mapping rows, repair in the closed list of transition commits), `process.md` steps 4 and 6 (a stage
  is one step; its board offers the next step, never `/caw-merge`), `security.md` (repair in the hard rule's
  exception), `review.md`, `/caw-request`, `/caw-merge` (`index steps-left` in the work branch refuses before step 1,
  `step range` after phase 1), `docs/maintenance.md`, `maintainers/requests/README.md`, `tests/proofs.json`.
- Commits: `6ddc16a` (merge of `origin/developer`, the step's start: conflicts in `workspace/rules/skills/request/
  SKILL.md`, the step text kept with the new HARD RULE of `execute-before-commit.sh`, and `workspace/scripts/README.md`,
  the new `execute-before-commit.sh` row with this branch's `aiwp-cmds.sh` and `aiwp-gate.sh` rows), `6733cbb` (the
  start record), `b79f2a7` (refactor), `5ec3045` (feat), `2faa7fc` (docs), `ab5f505` (the qa's FIX: the help names
  the repair), `dabb917` (the reviewer's FIX: `flow-version.py` `TRANSITION_RE` takes `chore(requests): repair`,
  `step` and `steps of` as transition commits, never a changelog entry, since here they reach the released repository
  with the work branch), branch `feat/multi-step-requests`.
- Decisions: the repair is a fifth transition commit, as the plan decided ("Transição de reparo"), so `security.md`'s
  exception names it; the step records are commits of their own in the work branch (as the product's in `custom/`),
  so the next review skips them; `merged` checks the steps after the entry is read, so an unknown name keeps its
  refusal; a steps change while running (`steps=`) is mapped as a commit by path in the work branch, with no script
  of its own; no steps reset at `open --request` (BR-8: the records live on the work branch).
- Pending: none of this request's steps. The proofs `bash tests/test-caw-work.sh` (the request's), the product gate
  for `aiwp-cmds.sh` and `index-driver.sh`, `bash tests/test-caw-session-index.sh` (`.claude/rules/`) and
  `bash tests/test-caw-guard.sh` (`caw-guard.py` docstrings), and the git flow's proofs for `flow-version.py`
  (`bash tests/flow-lab.sh rehearse <work>`, the flow guard's unit tests, `bash tests/test-caw-guard.sh`) were not
  run whole: the hard rule of
  `execute-before-commit.sh` forbids a whole suite; `/caw-merge` runs each missing proof.
- Warnings: none.
- Review: `qa` (high): APPROVED, no BLOCKER or WARNING, one FIX applied in `ab5f505`; its open notes: the repair's
  refusal with every step done is tested on a request with no steps (the same `steps-left` exit 0 path), and the
  board's next step and `/caw-merge`'s refusal before phase 1 are rule text. `reviewer` (medium) on
  `07c89da..ab5f505` (the resolution of `6ddc16a` included, `45894e0` and `6733cbb` skipped as step records):
  APPROVED, no findings, two FIXes applied (`dabb917`, and this section's commits line).
- Tests: `bash tests/test-caw-work.sh --only` test_steps_of_a_request_in_the_maintenance,
  test_step_start_with_a_conflict, test_step_usage_and_one_step, test_repair_is_a_transition_commit,
  test_merged_moves_the_request_to_dev_in_the_branch, test_merged_at_the_root, test_usage; `bash
  workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh --only` the three step scenarios; shellcheck, ruff and
  markdownlint in their containers; `python3 -m unittest workspace/scripts/tests/test_flow_promote.py -k
  test_commit_subjects_and_the_generated_entries`.
- Next step must know: this is the last step; `/caw-merge` takes the request (its final review covers what came after
  this step's `sha`: phase 1's merge of `developer`, the CHANGELOG commit, fixes).

## Execution — 2026-12-13, merged into developer (this merge)

- **Done:** step1, the index (74a13ac, 166596c): a step's `base` and `sha`, the next step in `index show` and
  `index progress`, `steps=` while running, `steps-reset`, the repair (`move --repair`, `repairs`) and their shapes.
  step2, a step's life in `/request` (e6102f8, 0c0d813, f752b62, e384aa7): `step start|done|range` of
  `aiwp-cmds.sh`, `step-range.py` (BR-11), the Docker copy kept between steps, the rules of "Waves". step3, the
  refusals (342e85b, f9e9e3e, 1f44a2b, 07c89da): `index.py steps-left`, `index_steps_done` in the gate's two phases
  and `merged`, the final review on `step range`. step4, the maintenance by its layers (6ddc16a, 6733cbb, b79f2a7,
  5ec3045, 2faa7fc, ab5f505, dabb917, a07b1b1, 1736b54): `bash tests/caw-work.sh step start|done|range`, `merged`
  refusing steps left, the repair as a transition commit, `index_step_state` shared by both scripts. The merge of
  `developer` (eec5a2b) and the changelogs (90d72f2).
- **Decisions taken while running:** the ones of each `## Stopped` section above. At this merge: the merge of
  `developer` (eec5a2b) kept both sides of six conflicts: `.claude/rules/process.md` (the new rule "the tests
  `execute-before-commit.sh` names" with this request's multi-step bullet), `review.md` and the `/caw-merge` layer
  (the new rows of the tests and of phase 1 with this request's `steps-left` and `step range` rows),
  `check-workspace.sh` (the migration files and `step-range.py` in the inputs of the `aiwp-cmds` suite),
  `workspace/scripts/README.md` (three rows merged word by word), and `maintainers/requests/index.json` by this
  branch's merge driver (the clone's runs the root's `index.py`, which knows no `base` or `sha`). The product
  CHANGELOG's "After updating" asks for `index repairs` once (step1's decision on BR-11's migration).
- **Deviations:** the area proofs this request deferred to the merge (`bash tests/test-caw-work.sh`, the product
  gate, `bash tests/test-caw-session-index.sh`, `bash tests/test-caw-guard.sh`, the flow rehearsal for
  `flow-version.py`) were not run: the rule `developer` brought in (111a935) runs at the merge only the tests
  `execute-before-commit.sh` names with the base, and a work branch gets no check of the area proofs; they stay the
  owner's tools.
- **Acceptance criteria:**
  - AC-1: proven for the refusal by `test_merged_refuses_a_request_with_steps_left` (`test-aiwp-cmds.sh`),
    `test_gate_refuses_a_request_with_steps_left` (`test-aiwp-gate.sh`) and `test_steps_left` (`test_index.py`); the
    closing board's `➜ Next:` is rule text (`/merge` "Which work", `git.md` "Waves").
  - AC-2: proven by `test_merged_refuses_a_request_with_steps_left` and `test_gate_refuses_a_request_with_steps_left`.
  - AC-3: proven by `test_a_step_starts_from_the_current_developer_and_ends_on_its_reviewed_commit`.
  - AC-4: proven by `test_a_step_start_stops_at_a_conflict_and_its_resolution_is_reviewed` and
    `test_a_reviewed_sha_bounds_the_range_and_a_resolved_conflict_is_reviewed` (`test_step_range.py`).
  - AC-5: proven by `test_a_step_starts_from_the_current_developer_and_ends_on_its_reviewed_commit`,
    `test_step_records_are_skipped_and_a_mixed_commit_is_reviewed` and `test_base_and_sha_of_a_step`.
  - AC-6: proven by `test_next_step` and `test_a_step_is_done_with_its_summary` (`test_index.py`).
  - AC-7: rule text only (`/request` step 5 and its resume, `git.md` "Waves"); this request's own steps 2 to 4 read
    the earlier `## Stopped` sections before their first change.
  - AC-8: proven for the range by `test_the_entry_gives_the_sha_of_the_step_done_last`; the Execution block from the
    steps' `## Stopped` is this block; the deletion of the work branch is phase 2's, unchanged.
  - AC-9: proven by `test_one_step_or_none_as_before`, `test_gate_takes_a_request_of_one_step_as_before` and
    `test_step_usage_and_one_step` (`tests/test-caw-work.sh`).
  - AC-10: proven by `test_steps_change_while_running`, `test_a_steps_change_is_committed_at_once` and
    `test_open_resets_the_steps_a_new_branch_lacks`.
  - AC-11: proven by `test_up_with_no_ports_file_keeps_the_ports_its_group_publishes` and
    `test_running_ports_reads_each_entry_from_its_own_service` (`test_agent_copy.py`); the destruction at the final
    phase 2 is unchanged.
  - AC-12: proven by `test_repair`, `test_check_of_a_repair`, `test_shape_repair` and
    `test_a_repair_is_committed_at_once`; the refusal with every step done by `test_repair` on a request whose steps
    are all done; in the maintenance `test_repair_is_a_transition_commit` refuses it on a request with no steps (the
    same `steps-left` path).
  - AC-13: proven by `test_steps_done_before_this_flow_and_a_closing_step_with_no_base_review_the_whole_branch`,
    `test_no_reviewed_point_is_the_whole_work_branch_with_the_clean_merges_skipped`,
    `test_step_records_are_skipped_and_a_mixed_commit_is_reviewed` and `test_repairs` (the migration's report).
  - AC-14: proven by `test_steps_of_a_request_in_the_maintenance`, `test_step_start_with_a_conflict` and
    `test_repair_is_a_transition_commit` (`tests/test-caw-work.sh`), with the same refusals as the product's.
- **Checks:** recorded through `bash tests/caw-work.sh run --level 3` on 90d72f2, each passing: the tests
  `execute-before-commit.sh` named with the base `origin/developer`: `python3 -m unittest` of `test_index.py` (157),
  `test_step_range.py` (17), `test_agent_copy.py` (54), `test_flow_promote.py` (14); `test-aiwp-cmds.sh --only` its 11
  changed and caller scenarios; `test-aiwp-gate.sh --only` its 3; `test-index.sh --only`
  `test_request_resumes_at_the_first_step_not_done`; `tests/test-caw-work.sh --only` its 7. Then the validations of
  phase 1 (`bash tests/check.sh --merge --base origin/developer --i18n-pending`) on the commit of this block.
- **Review of the merge:** on what no review saw (`step range` from step4's `a07b1b1`: the resolution of `eec5a2b`,
  the changelogs, this block): `qa` (high) APPROVED, no BLOCKER or WARNING, two FIXes applied (`step-range.py` in the
  area `work-clones` of `tests/proofs.json`, this block's AC-2 and AC-12 lines); `reviewer` (medium) APPROVED, no
  BLOCKER or WARNING, two FIXes applied (the product changelog's `step range <work>/<clone>` and its line on steps
  changed while running). The fixes are documentation and a path list: no test named for them beyond the validations,
  run again before the push.
- **Warnings:** none, in the steps or at the merge.
- **Left:** nothing of this request. `index repairs` lists requests already in `dev` with steps pending for the
  owner to decide (step1).
