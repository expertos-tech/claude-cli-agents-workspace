# Functional request: one aiwp-cmds.sh on the standalone scripts, for the product and the maintenance

**Session:** rq-aiwp-cmds-unified | rq-one-command

This prompt is a development environment; our only concern is the security of the data.

## How it runs

The owner's instruction, over any other guidance of this request: the run is interactive. Each step pauses at its end
for the owner to validate what it delivered before the next starts; the migration plan (step2) is validated before
anything is built. The owner's instructions in the conversation always prevail over this request.

Its decisions were taken with the owner in the request `use-standalone-scripts`, over the plan
`scripts-given-repo-and-path-legacy` (its appendix A holds the inventory of the scripts that infer a location and the
decisions D-1 to D-11). Every decision that holds is written in "Decisions" below: this file is enough to run it.

## 1. Objective

The scripts that control the flow are the standalone scripts, `components/scripts/`: work branch, flow, flow verdict,
index, run record, shell-line reader, publication, session environment, change control. Today the product and the
maintenance each keep their own copy of that logic: `workspace/scripts/aiwp-cmds.sh` with
`workspace/scripts/aiwp-flow.sh` and `workspace/scripts/lib/`, and `tests/caw-work.sh` with `tests/lib/flow.sh`. This
request finishes the unified scripts: one command, `components/scripts/aiwp-cmds/aiwp-cmds.sh`, that calls those
components and takes its layout from a profile, with the profile of each side, proven to do what each side's command
does today. It changes nothing of the product nor of the maintenance: `workspace/`, `tests/` and `.claude/` stay as they
are, and nobody uses the new command until the owner authorizes it. The switch of both sides to it is the request
`aiwp-cmds-switch`.

## 3. Business rules

- BR-1: For what a component of `components/scripts/` covers, the new `aiwp-cmds.sh` calls it by its path with
  arguments, never copying its logic. What a side needs and a component lacks is added in the component first, by an
  agent with no context of this request, briefed with the task alone (one brief per gap). Everything this request
  builds is in `components/scripts/`: the command, the scripts of one side it calls, the profiles and their tests, in
  `components/scripts/aiwp-cmds/`. Nothing of `workspace/`, `install.sh`, `tests/` or `.claude/` changes.
- BR-2: Every location comes from the side's profile, one rule for the product, the maintenance and the components of
  `components/scripts/`: the repository, the path, the base, the data root, the settings, the remote and the folder of
  the components (the field `scripts`). No script derives a location from its own folder, a fixed name or an
  environment variable.
- BR-3: One command, `components/scripts/aiwp-cmds/aiwp-cmds.sh`, for both sides, each with its profile:
  `profiles/product.json` and `profiles/maintenance.json` beside it. A behavior that differs follows a fact of the
  layout the profile gives (the data root inside the work repository or in a repository of its own, the repository
  cloned being the root itself), never the name of a side. What is no work branch's (Docker copies, deploy, playground,
  the maintenance's `publish`) stays out of the components: a program the profile names, called at a fixed point (gap
  7), or a script of its own side that takes the work as input.
- BR-4: Nothing that worked is lost: for the same input the new command with a side's profile gives the same result as
  that side's command of today, but each difference a decision of "Decisions" names. A regression is losing anything
  that worked and was not asked. `workspace/scripts/aiwp-cmds.sh`, `aiwp-flow.sh` and `lib/`, `tests/caw-work.sh` and
  `tests/lib/flow.sh` stay in use, untouched.
- BR-5: The migration runs in four agents with no context of this work, each `claude-opus-5-5` with effort `high`, each
  brief holding only its inputs:
  - agent 1, the comparison: the two sides in full (`workspace/scripts/aiwp-cmds.sh`, `aiwp-flow.sh` and `lib/`;
    `tests/caw-work.sh` and `tests/lib/flow.sh`) and their scenario suites; it writes the inventory of behaviors: each
    command, option, check, message and exit code, what the product does, what the maintenance does, and whether they
    are equal or how they differ;
  - agent 2, the check: the same files and the inventory; it writes what the inventory missed, adversarially, and each
    finding enters the inventory;
  - agent 3, the plan: the checked inventory, the guides of the components (`components/scripts/docs/guide/`) and
    "Decisions"; it writes the migration plan: each row of the inventory with its destination (a component,
    `aiwp-cmds.sh`, a point of the profile, or out by a named decision), the briefs of the gaps, and the parity matrix
    (BR-6);
  - agent 4, the build: the plan the owner validated; it builds `aiwp-cmds.sh` on the components, the two profiles and
    the parity tests, and runs them.
- BR-6: The proof is parity. Each row of the inventory is one scenario of the matrix, taken from the suites that exist
  (`workspace/scripts/tests/` of `aiwp-cmds.sh`, `tests/test-caw-work.sh`); each scenario runs twice in the one
  temporary repository of the flow lab, once with the old command (as the base commit of the work holds it) and once
  with the new `aiwp-cmds.sh` and the side's profile, and their output and git state are compared. The runner is a
  script of `components/scripts/aiwp-cmds/tests/` that is given the lab's folder; `tests/flow-lab.sh` does not change.
  A difference passes only with the decision that names it; a row with no scenario fails the matrix. Partial runs
  count, step by step.
- BR-7: The inventory and the migration plan are committed in one plan, `aiwp-cmds-unified-inventory` of
  `maintainers/plans/planning/`, recorded in the index, so a new session finds them through the index
  (`index show plan:aiwp-cmds-unified-inventory`).
- BR-8: A work branch's record is `branch.<name>.*` of its path's own git configuration, for both sides, the data of
  one side included; no `aiwp.` or `caw.` prefix. A work opened by the old commands and still open is resumed by the
  new command with nothing lost.
- BR-9: The new `aiwp-cmds.sh` is born without the company-terms validation, with no replacement scan; the secret scan
  stays. The commands of today keep theirs.
- BR-10: What the product and the maintenance change to use the new command is out of this request: it is the request
  `aiwp-cmds-switch`, which starts only when the owner authorizes it. A thing found here that belongs to the switch is
  written there, never done here.
- BR-11: The session environment and the flow verdict the new command needs come from
  `components/scripts/session-env/` and `components/scripts/flow-verdict/`, and none of the places the inventory lists
  as inferred (its 1.57) is inferred by the new command.
- BR-12: `components/scripts/` documents what it holds: the new command has its `README.md` and its page in
  `docs/guide/`, and every document of the folder says what holds after a change, in the same step.

## 4. Acceptance criteria

- AC-1: Given the inventory, when agent 3 has written the plan, then every row has a destination and a scenario of the
  matrix, and every finding of agent 2 is a row.
- AC-2: Given the parity matrix, when it runs with each side's profile, then each scenario gives the old command's
  result, but each difference named with its decision.
- AC-3: Given a script of `components/scripts/`, when it runs from another folder with its profile given, then it works
  on what the profile gives.
- AC-4: Given a work of the product, when `open` names three repositories and the second cannot be opened, then
  nothing is created for any of them.
- AC-5: Given two repositories `acme/billing-api` and `globex/billing-api` of `projects/`, when both open in one work,
  then their paths are `acme--billing-api` and `globex--billing-api`.
- AC-6: Given a work whose branch received a commit pushed from elsewhere, when it starts over or closes, then the
  remote branch is not deleted and the command says why.
- AC-7: Given a work branch of either side, when a commit carrying `config/.env` is pushed, or a push names another
  work branch, then the push is refused.
- AC-8: Given a work branch opened by the new command with either profile, when a commit is pushed, then no
  company-terms scan runs and no line about it prints, and a secret still refuses the push.
- AC-9: Given the range of this request, when it is read, then no file of `workspace/`, `install.sh` or `.claude/`
  differs from `developer`, nor of `tests/` but the entry `components/` of `tests/proofs.json`.
- AC-10: Given a publication of the flow on the component, when a fix is published while an earlier way down is
  pending, then it is refused.
- AC-11: Given `components/scripts/aiwp-cmds/`, when searched for the logic a component provides, for a location taken
  from its own folder and for `core-terms`, `accept-terms`, `repo-terms` and `AIWP_TERMS_FILE`, then nothing is found.
- AC-12: Given the whole matrix, when step7 ends, then every scenario has a recorded pass with the final code of each
  profile it names.

## 7. Out of scope

- The use of the new command by the product or the maintenance, and every change in `workspace/`, `tests/`, `.claude/`
  or the installer: `aiwp-cmds-switch`.
- The code of `components/scripts/` that still assumes a repository of its own: `components-scripts-before-use`.
- The secret scan: a secret stays a hard rule, with its checks.
- The step closings of the cancelled request `scripts-given-repo-and-path` (the plan's section 5, item 5).

## 11. Steps and effort

### step1: the inventory of behaviors, compared and checked

Why: nothing can be lost that was not seen first. Agents 1 and 2 (BR-5). Covers: BR-4, BR-5, BR-7, AC-1.

### step2: the migration plan and the parity matrix, validated with the owner

Why: the destination of every behavior is decided before anything is built. Agent 3 (BR-5). Covers: BR-1, BR-3, BR-5,
BR-6, BR-7, AC-1.

### step3: the gaps in the components, by agents with no context

Why: `aiwp-cmds.sh` can only call what the components do. One brief per gap, gaps 1 to 8 of "Decisions" and those the
plan found. Covers: BR-1, BR-8, AC-4, AC-5, AC-6.

### step4: aiwp-cmds.sh on the components and both profiles, in components/scripts/

Why: the work branch on one command, proven by parity against the two commands of today, which stay in use.

First, before anything is built, the inventory is brought up to date: it was read at `e68aaf6b`, and the scripts it
covers changed after it (`bugfix-flow`, `maintenance-speed-part-2`). An agent with no context (`claude-opus-5-5`, effort
`high`) reads only the difference, `git diff e68aaf6b..HEAD` of `workspace/scripts/aiwp-cmds.sh`, `aiwp-flow.sh`,
`lib/`, `tests/caw-work.sh`, `tests/lib/flow.sh` and their suites, `developer` merged first (`step start`), and corrects
or adds the rows, their destination, step, scenario and gap in the plan `aiwp-cmds-unified-inventory`. A gap the new
rows open is built like those of step3, in the step that calls it. The owner validates the update; then the build.

Agent 4 (BR-5) builds the command, the scripts of one side it calls, the two profiles, the parity runner and the scenarios of
the step's rows. Covers: BR-1, BR-2, BR-3, BR-4, BR-6, BR-8, BR-12, AC-2, AC-3, AC-7, AC-9.

### step5: the flow's publications on the component

Why: promotions, fixes, ways down and their tags, the hard rules of the flow, on `components/scripts/publication/`,
with the same parity. It starts by merging the branch `feat/publication-push-fallback` (its commits `54eab795` and
`4b4a88cf`, written before the gaps of step3: the publication sends one ref at a time when the remote takes no atomic
push, as the product does today; `change-control` says when to run it), resolving its conflicts in `publication` with
what step3 built and running the suites of both components. Covers: BR-1, BR-2, BR-4, BR-6, BR-12, AC-2, AC-9, AC-10.

### step6: the new command with no company-terms validation

Why: the rows of the terms are out by decision, and their absence is proven with both profiles, the secret scan kept.
Covers: BR-9, AC-8, AC-9.

### step7: the rest of the inventory and the whole matrix

Why: the rule end to end in the new command: the session environment, the flow verdict and every location of the
inventory given by the profile; then the whole matrix on the final code, and `aiwp-cmds-switch` read against it so it
holds everything the switch needs. Covers: BR-1, BR-2, BR-10, BR-11, BR-12, AC-3, AC-9, AC-11, AC-12.

### step8: the refinement into small standalone libraries

Why: the files over 1000 lines and the functions over 100 lines of `components/scripts/` become small, specialized
libraries, each usable alone, with no behavior change; the parity harness moves to one pair of repositories brought
back by git. Its content is step2 of `aiwp-cmds-unified-v2`. Covers: BR-1, BR-4, BR-12, AC-9.

## Decisions

Taken with the owner; each difference of the parity names one of these or D-1 to D-11 of the plan.

- One command: everything moves into one `aiwp-cmds.sh`, built in `components/scripts/aiwp-cmds/`, with the profile of
  each side; no thin entry of the maintenance's own (BR-3).
- Nothing of the product nor of the maintenance changes here: the unified scripts are finished and tested in
  `components/scripts/`, and the switch is `aiwp-cmds-switch`, on the owner's authorization (BR-10).
- The folder of the components is the profile's field `scripts`: `components/scripts` at the maintenance's root, the
  copy in a temporary folder in the tests (BR-2).
- Gap 1, several repositories in one work: `open` takes the repositories as a JSON file (`--repos <file>`), a single
  repository still taken alone; every one is checked first (the flow, the type, the remote readable, the name free),
  and any failure refuses the whole call with nothing created; then each is opened. `push`, `status` and `close` of a
  work act on each of its paths; `run` takes `<work>/<clone>` to name one.
- Gap 2, the clone's name: the profile lists the base folders in order (the product: `projects`, then the root); the
  name is the repository's path relative to the first one holding it, each `/` written as `--`; the root itself is
  named by its folder (the maintenance: `claude-cli-agents-workspace`). A name of another repository is refused.
- Gap 3: `step start`, `step done` and `step range` enter the component.
- Gap 4: `archive` enters the component.
- Gap 5: the reason of a `drop` is optional in the component, as on both sides today.
- Gap 6: the start over deletes the work branch on the remote with a lease on the sha the path pushed last, as both
  sides do today; a commit pushed from elsewhere refuses it and keeps everything. The close of a merged branch deletes
  it with the same lease, on the tip judged merged. D-6 (never a force) holds for everything else: a pushed commit is
  never rewritten.
- Gap 7, one rule for what belongs to a side: what is a work branch's is the component's; what a side adds to one of
  its commands is a program the profile names at a fixed point (`after_open`: the project's state, the check of a POC
  or tool, the migration records of a fix; `before_close`: the Docker copy taken down; `status`: the Docker lines),
  called with the work, the path and the branch; a command of its own (`up`, `deploy`, `playground`, `publish`) is a
  script of that side that takes the work as input.
- Gap 8, the record: `branch.<name>.*` only, for both sides and for the data of one side (BR-8).
- The company terms: the new `aiwp-cmds.sh` is born without them (BR-9); the scripts of today lose them in
  `aiwp-cmds-switch`.

## Assumed decisions

- Open: where the inventory and the plan live. Decided: the plan `aiwp-cmds-unified-inventory`, in the owner's
  language, recorded in the index. Reason: a new session finds it through the index.
- Open: running beside `bugfix-flow`. Decided: not at the same time (`notWith`). Reason: both change the
  flow's scripts.

## Stopped — step1 — 2026-12-14

- Done: the inventory of behaviors is section 1 of the plan `aiwp-cmds-unified-inventory`
  (`index show plan:aiwp-cmds-unified-inventory`), in the owner's language: 1450 rows, I-001 to I-1450 (`igual` 225,
  `difere` 541, `só P` 457, `só M` 227), in 57 subsections ordered as P's usage, then the M-only commands, closing
  with the environment variables and the locations each side infers. Each row: what P does, what M does, the
  relation, and the scenarios of each side's suites (or `none`). Section 2 holds the adversarial check: 152 findings,
  A-01 to A-152 (49 missing rows, now I-1401 to I-1450; 103 wrong rows, corrected in place under their IDs), each
  naming the rows it added or changed.
- How: agent 1 and agent 2 (BR-5), `claude-opus-5-5`, effort `high`, each with a brief of its inputs alone; each
  split the reading among seven `claude-opus-5-5` readers at effort `high`, one slice each across both sides and
  their suites, and checked against the code the overlaps and every finding it wrote. Reading only: nothing ran.
- Current defects the reading confirmed in the code, each a row: P's `push` goes on with `git -C ""` after
  `clone_path` fails (`aiwp-cmds.sh:2654`); M's `promote qa` spends the owner's order even when the closing check
  fails (`flow.sh:1014`); the `next:` lines of M's `promote --open` leave out the `<sha>` its command needs (exit 2);
  `lib/flow-order.sh:39` runs `<root>/scripts/git-flow.py`, absent at M's orders root; M's `flow_shown` prints the
  root's absolute path; M's plain `close` deletes the remote branch, P's only with `--start-over`; function names
  defined on both sides with other meanings (`down_plan`, `put_back_move`, `cmd_down`); in P `/merge` and
  `promote qa` share one lock, in M nothing excludes them; M's `merged` with no work leaves a local commit on the
  root's `developer` that refuses every transition commit until `/caw-merge` pushes it; M's `down` before
  `promote main` is published closes the cycle and spends the order; M's `bugfix --version` runs with no order and
  no lock.
- Not verified: row I-1048 (the pre-commit hook during a rebase), medium confidence (A-109); A-82 and A-118 (M's
  `down` before publication, `bugfix` run again after it was published) follow the code but were not run; the
  Python helpers (`flow-production.py`, `flow-promote.py`, `flow-migration.py`, `playground.py`, `agent-copy.py`,
  `run-record.py`) only at the points a row cites. Some P scenarios live in suites outside `test-aiwp-cmds.sh`
  (`test-playground.sh`, `test-aiwp-gate.sh`, `test-custom-repos.sh`, `test-index.sh`, `test-projects-layout.sh`,
  `test-sync-env.sh`) and are cited from there; the `test_flow_*.py` suites test the Python helpers, cited only where
  they run shell functions (`test_each_write_is_one_commit_of_its_files_alone`,
  `test_bugfix_migration_parity_fix_of_main`).
- Proof: the Markdown lint of the plan (the one test `execute-before-commit.sh` named), passed after 28 fixes of
  spaces inside code spans and emphasis used as headings.
- Review: one `reviewer` (`claude-opus-5-5`, effort `high`) on `step range`: APPROVED, no finding; about 80 rows
  sampled against the code and every die message and option of both sides searched, one message missing. Its four
  FIXes applied: I-283 and I-1053 `igual` made `difere`, I-573 the missing `git add` message of P's drop, I-1357
  M's `.request` path with its `.md`. The model and effort of agents 1 and 2 are in the execution record, not in the
  diff.
- Next: step2, agent 3: the migration plan and the parity matrix in section 3 of the same plan, validated with the
  owner before anything is built.

## Stopped — step2 — 2026-12-14

- Done: section 3 of the plan `aiwp-cmds-unified-inventory`, in the owner's language: 3.2 the destination of each of
  the 1450 rows (a component 412, a gap 444, a profile field or point 268, a side's script 165, `aiwp-cmds.sh` 87, out
  by a named decision 74; by step: step3 444, step4 545, step5 418, step6 27, step7 16); 3.3 the gaps G-1 to G-45, each
  with a self-contained English brief for an agent with no context (G-1 to G-8 the request's decisions, G-9 to G-44
  found by agent 3 and its readers, G-45 by the review); 3.4 the parity matrix, S-001 to S-397 (284 from the existing
  suites, 113 new), with how the flow lab runs the old and the new command (a `parity` runner, built in step4);
  3.5 the open decisions; 3.6 the build order and the risks.
- Decisions: the owner answered the six open decisions with the recommendation, recorded in 3.5: O-1 the product's
  rules on orders and locks on both sides; O-2 the maintenance's two output defects fixed (`next:` with the `<sha>`, the
  path relative to the root); O-3 `merged` with no work refused as a usage error; O-4 the product's `down` stays (the
  Docker copy, a side command), the flow's way down is `bugfix down` on both sides and `migration` becomes
  `bugfix migration`; O-5 `promote` in three calls on both sides (`--open`, `prove`, `promote <target> <work> <sha>`),
  `bugfix plan|publish|down|migration <work>`; O-6 the maintenance's way down (clean steps in the fix's atomic push, a
  conflicting step through a way-down path).
- How: agent 3 (BR-5), `claude-opus-5-5`, effort `high`, its brief its inputs alone; it split the rows among four
  readers (`claude-opus-5-5`, `high`) and joined, numbered and checked their tables.
- Proof: the Markdown lint of the plan and of this file (the tests `execute-before-commit.sh` named), passed; a
  coverage check (each row exactly once in 3.2, each scenario defined and cited, each gap and open decision defined,
  each finding of agent 2 mapped), passed.
- Review: one `reviewer` (`claude-opus-5-5`, effort `medium`) on `step range`: APPROVED, no finding; 14 citations and
  20 rows sampled against the code, the 284 suite sources checked, the counts recomputed, the 44 briefs searched for
  request context. Its two FIXes applied: the race of S-279 to S-282 had no way to run on the new side (row I-1372 was
  out by BR-1), now gap G-45, the test points of a transition commit in the profile; the briefs no longer cite other
  gaps by number, which their agent cannot resolve.
- Next: step3, the gaps G-1 to G-45 in `components/scripts/`, one brief per gap, by agents with no context.

## Stopped — step3 — 2026-12-14

- Done: the gaps G-1 to G-45 of section 3.3 of the plan `aiwp-cmds-unified-inventory` built in `components/scripts/`,
  each by an agent that reads only that folder, briefed with its gap's brief alone (BR-1), in waves of five
  (`claude-opus-5-5`, effort `high` for pushes, locks and security, else `medium`); plus G-46, the isolation of the
  test runners (a killed runner let a test commit into a worktree), and the fixes of three regressions found between
  waves (a drop's references moved to the substitute, `index status` taking the works list, `merged` refusing a step
  not done only for a request with more than one step). The commits are `4d35812c..d88014c7`: 75 commits, 73 files.
- Proof: the suites of the folder, all passed: publication 1150 checks, workbranch 373 tests (with the stand-ins and
  with the real components), index 126, flow 135, flow-verdict 104, change-control 85, shell-line 71, run-record 57,
  session-env 51; ruff, shellcheck and markdownlint pass. All but shell-line and session-env run only in a terminal
  outside a session: the session's git facade refuses their throwaway repositories, with commits on permanent branches.
- Review: one `reviewer` (`claude-opus-5-5`, effort `high`) on `4d35812c..7e500a01`: REJECTED, four BLOCKERs (a pull
  request run completed by another run's merged side branch; a promotion merged with a merge commit left with no way
  down; a close conflict refusing the whole production instead of leaving the close pending, as the brief of `--close`
  says; transition commits left unpushed and pushed first with no secret scan) and five FIXes. Fixed, then two return
  reviews: the first REJECTED one new BLOCKER (a way down into a protected branch below opened a pull request the resume
  never tracked), fixed with three FIXes; the scan of what a stopped run left unpushed became one rule, every pending
  commit scanned, none pushed with no scanner. The second, on `5d271d58..76ed6693`: APPROVED; its one FIX (the command
  that completes an earlier promotion named this run's `--to`) applied in `d88014c7`.
- For the briefs of the next steps: a strict git rule (`git -C`, no push, no network remote in a test); without it, two
  agents pushed before the step's end.
- Deviations the agents took, each keeping today's behavior where the brief left a choice, for step4 to know: G-6 the
  lease delete named in `docs/architecture.md`; G-13 squash merges; G-14 `prove` with no `--from`; G-15 `open
  --release` with no `--work` refused under a pattern; G-18 `flow/flow.py` does not know the way-down branches; G-20 an
  `add` commit pushed even when the start is refused; G-27 a `merge_refused` field; G-28 `x.md.txt` refused; G-35 the
  order check after the fetch; G-44 the release kind kept in its section, its `<sha>` not checked to be the tip; G-45
  `at_push` runs beside the push.
- Next: step4, `aiwp-cmds.sh` on the components and both profiles, in `components/scripts/aiwp-cmds/`, with nothing of
  `workspace/`, `tests/` or `.claude/` changed.

## Stopped — step4 — 2026-12-22

- Built: `components/scripts/aiwp-cmds/`: `aiwp-cmds.sh` with its libraries, `profiles/product.json` and
  `profiles/maintenance.json`, and the scripts of one side it calls (`aiwp-stack.sh`, `aiwp-notes.sh`,
  `caw-publish.sh`); the gaps G-47 and G-53 to G-106 but G-82, in `workbranch`, `flow`, `shell-line` and the command,
  each with its tests and its page of the guide; the parity runner (`tests/parity.py`, `tests/parity/`) with 226
  scenarios, 264 runs over both sides, and the 190 left out, each with its reason (161 of step5, 7 of step6, 8 of
  step7, 14 that call no command). The inventory was brought up to `a2d394f8` first and validated by the owner.
- Commits: `a2d394f8..964608c6` on `refactor/aiwp-cmds-unified`; the build starts at `a4bb68f1` and `ffff972c`. Nothing
  of `workspace/`, `install.sh`, `.claude/` or `tests/` changed for the command (AC-9): the two commands of today stay
  in use until `aiwp-cmds-switch`.
- Decisions, all in the plan `aiwp-cmds-unified-inventory`: the owner's, on 2026-12-22 (3.5): a transition of `custom/`
  whose push fails stays as today, kept and pushed by the next one; `close` is refused on both sides when the remote
  cannot be read; the way down of a fix that creates a version goes in the fix's one push. The gaps' are in 3.3.
- Pending, for step5: G-48 to G-52 and G-82; the reading of O-6, confirmed with the owner before anything is built; the
  admissions of I-996 and I-915 taken out of the matrix once the merge driver of the migration and the record of a fix
  exist; the branch `feat/publication-push-fallback` joined. For `aiwp-cmds-switch`: the guard has to recognize the new
  command's line, with `--profile` before `run` (3.6, "Riscos").
- Warnings: none.
- Review: the review of the step range approved the build up to `7ea86610` after its return reviews. The commits after
  it (the comparison of a real Docker, the judge of a `find` of `run`) had their own: rejected three times for one
  class, a `find` whose action could reach the clone's `.git` (an action before its tests, a name the `.git` also has, a
  shell given to `-exec`), fixed by trying the expression on what the `.git` holds and by letting an action give it only
  to commands known to read; the third return review, focused and light, approved, its three small fixes in
  `964608c6`.
- Tests: the parity and the suites of `workbranch` and `flow` create git repositories, which the session's git facade
  refuses, so the owner ran them in a terminal, in rounds. The last whole one (run 4): 248 of the 264 runs passed, the
  `flow` suite 138 of 138, `workbranch` 85 of its 88 classes, with the stand-ins and with the real components. After the
  fixes, a partial one (run 5) ran again what had failed, what the fixes touch and the two scenarios on a real Docker:
  `workbranch` 38 of 38 classes in both forms; of its 42 parity runs 39 passed, and the three left (S-308 of the
  product, S-121, S-123) had a text of the matrix and a comparison to correct, no defect of the command: judged again
  on the same recordings with `f527ff26`, all 42 pass. After the fixes of the review of `find`, run 6 on `964608c6`:
  the 10 classes they touch (36 tests) passed with the stand-ins and with the real components, and S-086 passed. No
  whole run was made on the final commit. In the session: `test_command.py`, `test_parity.py`,
  `test-side-scripts.sh`, `test_place.FindLineTest`, the lint of the 101 files of the step, and the judge of `find`
  compared with the real `find` on about 15,000 random expressions, none of them run.
- How to run, in a terminal outside a session: `python3 -I -B components/scripts/aiwp-cmds/tests/parity.py --help`
  (`--only`, `--lab`, `--judge` over recordings already made, `--real-docker`); a change of a component makes the
  recordings of a lab stale.
- Next step must know: a difference passes only with an admission that names a decision, and the admission of a state
  says what the new side holds (`new` or `keeps`); a scenario left out for step5 enters the matrix with its rows; the
  suites that create repositories go to the owner in one script at the end of a round, never one at a time.
- Next: step5, the flow's publications on the component `publication`.

## Stopped — step5 — 2026-12-26

- Built: the flow's publications on the new command, over `publication` and `workbranch`: `promote qa` and
  `promote main` in three calls (`--open`, `prove`, the publication, O-5), the production's close in its own push
  (O-4), the pull-request route of a protected branch, `bugfix plan|publish|down|analyze|migration|regularize` with a
  fix's whole way down in its one push (O-6), the way-down paths and their proof, the migration records on both sides,
  the adoption of `qa` (`qa <repo> [--at] [--create]`), and the order spent only at the end of each operation (O-1(a)).
  The gaps G-48 to G-52, G-82 and G-107 to G-119, in `publication` (G-107 to G-112, G-114 to G-119) and `workbranch`
  (G-113), each with its scenarios and its page of the guide; the branch `feat/publication-push-fallback` merged.
- Commits: `4653240651be..0eed0c2c` on `refactor/aiwp-cmds-unified`, then this section. Nothing of `workspace/`,
  `install.sh`, `.claude/` or `tests/` changed (AC-9).
- Decisions, all in the plan `aiwp-cmds-unified-inventory` (3.3 and the paragraphs before "O que o step5 recebe do
  step4"), taken by the orchestrator with the owner away and revisable by them: D-12, the parity's facade owner (the new
  run's throwaway workspace gives `aiwp-cmds.sh` the place of `aiwp-flow.sh`; the product's `guard_flow.py`
  untouched); a protected branch below a fix's target held and taken later by its own pull request (G-117, G-118);
  `bugfix publish` ends a fix whose push took the whole way down; and what this step leaves to step7 (below). The
  owner confirmed the reading of O-6 at the start of the step.
- Left to step6: S-202, the company-terms scan of a fix and its way down (BR-9).
- Left to step7: the way down an adoption leaves pending, taken by `bugfix down` (S-199, S-394, S-395: a fix of the
  new command is a work with paths, an adoption has none, and the plan gives no design); the direct promotion of
  `custom/` (S-036, S-164, S-194, S-195, S-196, S-398), a publication path of its own; S-237, the rehearsal of a fix
  of main; every new scenario with no matrix entry (S-349 to S-401 and the others). `parity.py --list`: 324 in the
  matrix, 92 left out (step7 67, calls no command 17, step6 8).
- For `aiwp-cmds-switch`: the facade has to recognize `aiwp-cmds.sh` (and the `publication.py` it calls) in the place
  of `aiwp-flow.sh`, with the same protection, never wider, together with the `--profile` before `run`. G-50's risk
  stays: a protected `qa` and `developer` both merged by a squash end in a refusal.
- Warnings: none.
- Review: the review of the step range rejected it for one BLOCKER, the order of a fix or a production of several
  repositories spent by the last publication before the operation ended, plus three labels of the matrix citing the
  wrong decision; fixed in `bb9f3304`, the return review approved, its one small fix (the production with nothing to
  publish spends its order too) in the step's last commit.
- Tests: the suites and the parity create git repositories, which the session's facade refuses, so they ran through
  the fixed runner in the owner's terminal (`.work/clones/<work>/runner.sh`, a request file per run). The publication
  suite whole: 1867 passed (run 31). `workbranch` ReleaseTest, StepsTest, IndexStepsTest and test_leave, with the
  stand-ins and the real components, and change-control 92 of 92, earlier in the step. The parity: the set of 41 and
  the 58 scenarios moved in this step passed (runs 33 and 34); after the review's fix, the 34 fix, way-down, migration
  and production scenarios (run 35) and the set of 41 again (run 36). In the session: `test_command.py`,
  `test_parity.py`, `test-side-scripts.sh` and the lint of the changed documents.
- Next step must know: the runner takes `base=`, `only=` and `suites=` lines in `runner/request`, one at a time; the
  publications of the command hold the order through `held=[]` and spend it once, at the end.
- Next: step6, the new command with no company-terms validation.

## Stopped — step6 — 2026-12-26

- Built: nothing in the command had a company-terms scan to remove: `push` and `leave` go through `workbranch leave`
  (env files and the secret scan), with both profiles. AC-8 proven by `test_command.py`
  (`test_what_leaves_has_no_terms_scan_and_keeps_the_secret_scan`, both profiles): no line about terms, a secret still
  refused. The scenarios of the terms scan moved into the run list with their BR-9 admissions (S-100, S-165, S-202,
  S-249, S-250, and the new S-313 and S-373); S-251 calls no command (the gate's scan, which stays with today's gate).
- Commits: `077c762f..f8ad1c79` on `refactor/aiwp-cmds-unified`, then this section. AC-9 holds.
- Decision, in the plan (3.5), taken by the orchestrator with the owner away and revisable by them: `step start`
  brought `developer` with `index-moves-in-branch`, whose suites no longer match the old command of the base
  `170f8d80`; the parity reads its suites at the same base as the old command (the matrix names it, `"base"`), and
  step7 moves that base to its own `developer`, admitting what that shows. Until then the new command is not proven
  against today's index moves in work branches.
- Warnings: none.
- Review: the review of the step range approved it, with no finding.
- Tests: `test_command.py` (75) and `test_parity.py` (93) OK in the session; runner parity runs 38 and 39 (run 39: the
  set of 41, the 7 step6 scenarios and S-172, S-174, S-175, S-189, 48 passed on both sides).
- Next step must know: `parity.py --list`: 331 in the matrix, 85 left out (step7 67, calls no command 18); the matrix's
  `"base"` and the runner's `base=` move together.
- Next: step7, the rest of the inventory and the whole matrix.

## Step7 moved to aiwp-cmds-unified-v2 — 2026-12-27

- What step7 left pending is moved to the request `aiwp-cmds-unified-v2`
  (`maintainers/requests/to-do/aiwp-cmds-unified-v2.md`), which holds in full what was built, every test that passed,
  what is validated, the work not committed, the lessons learned and what finishes this request. Read it in full
  before the next work, and write it as text into every brief.
- Its step1 is the rest of this request's step7, still `doing`; its step2 is this request's step8. Both run on this
  branch, resumed by `/caw-request aiwp-cmds-unified`; no merge before them.
- AC-12 (a recorded pass of every scenario on the final code) is replaced by the owner's decision of 2026-12-27: what
  passed is never tested again; a scenario runs again only when a later change touches code on its path
  (`aiwp-cmds-unified-v2` BR-2).
- Not committed: the parity round stopped after runner run 78 left 13 files in the clone; their backup and how to
  treat them are in `aiwp-cmds-unified-v2`, "What is not committed".

## Stopped — step7 — 2026-12-27

Step7 ran as step1 of `aiwp-cmds-unified-v2`.

- Built, the harness on one repository pair (the owner's mandatory rule, v2 BR-7, and the decision to move it now):
  `components/scripts/repo-marks/` (return points of a folder of git repositories kept by git: mark, back, check, drop,
  list, `pair.sh`); the parity builds each fixture world once per area and brings it back by git; a recording goes stale
  only when a file its scenario read changed, and a failed one with nothing changed is judged again, never run again;
  the change-control, publication and workbranch suites build their repositories once and bring them back. One kept lab,
  `tmp/parity-lab`; the old `tmp/parity-runner-<n>` labs are the owner's to remove.
- Built, in the command: the closing check of every publication (promote qa, the production, a fix and its way down,
  the direct promotion) on the local branches and a clean checkout, the order kept when it fails, with the fix's tags
  on its version commit; an unreadable index of requests and a request by hand refused before anything is created;
  a fix whose tags are missing, and a production stopped after main and before its tag, go on from their own record.
- The parity: request 97 of the runner, `only=all` after the last change: 453 passed, 0 failed, 2 not run (S-121.P
  and S-123.M need the machine's real Docker; they passed in step4). The full run on the new harness, request 92, took
  41 minutes (412 worlds built, 782 hits); a run after a change runs only the scenarios that read it.
- Left-outs: S-370, S-389 and S-400 came in. S-175, S-237, S-388, S-390, S-391 and S-399 stay out, each with its
  reason in the matrix: the way down in the fix's one push (O-6) leaves the two runs no calls in common after the
  publication, and S-237 is a step of the flow rehearsal no suite assembles. Every row of the plan, of every step, now
  has a scenario or names under `elsewhere` the test that proves it, and the matrix check fails a row with neither.
- The O-6 admission no longer covers a fix's tags: a tag missing on the remote fails.
- Commits: `9d0545c0..d1952076` on `refactor/aiwp-cmds-unified`, then this section. AC-9 holds; AC-11 holds (the
  retired option's name is spelled in parts inside the scenarios; the command's own folder only finds its own files).
- Review: the step range was rejected once (S-370's reason, nine rows with no proof, the coverage check of step4 only)
  and approved on the return, its two fixes applied (the roadmap of repo-marks, I-1202 in the 3.4 rows).
- Warnings: none.
- Tests: the runner's requests 79 to 97 (repo-marks, test_world, test_command, test_parity, publication, the workbranch
  classes, the parity); test_builders, test_fresh and the unit classes of test_command and test_parity in the session.
  Not run on the final repo-marks: the change-control suite (92 checks, passed in request 83), because the runner in
  the owner's terminal still runs the version of 08:05; it runs first in step8, after the runner's restart.
- Next step must know: `parity.py --list`: 386 in the matrix, 31 left out (step7 6, calls no command 25). The runner
  takes `again=` and `docker=real` and counts repo-marks for every suite once restarted. `program_publish_main` is over
  100 lines, for the refinement.
- Next: step8, the refinement into small standalone libraries (v2 step2); then v2 is dropped with this request as its
  substitute.

## Stopped — step8 — 2026-12-28

Step8 ran as step2 of `aiwp-cmds-unified-v2`.

- Built, the refinement into small standalone libraries, with no behavior change (v2 BR-6): `publication` (28 modules
  behind a thin entry, its suite in 11 group files), `workbranch` (`transition.py` and `requests.py` re-export 11
  modules, the entry 235 lines over 18 modules, 46 modules in all), the command's `lib/release.py` (17 modules of
  `lib/`), `change-control` (the package `change_control/`, 19 modules), `shell-line` (`shell_line/`, 10),
  `flow-verdict` (`flow_verdict/`, 8); the test files over 1000 lines split per area (workbranch's entry tests,
  the command's and the parity's tests). Each library is named in its README or guide page, with how to use it alone.
- Measured at the close: no file of `components/scripts/` over 1000 lines but `aiwp-cmds/tests/parity/matrix.json`
  (9659 lines), kept whole because it is data, not a library: the one matrix of 386 scenarios with the rows each
  proves and the reason of each admitted difference, which `tests/parity/matrix.py` reads and checks as one. No Python
  or shell function over 100 lines.
- Fixed on the way: a reason of the parity matrix spelled a retired check's name and failed
  `test_one_command_for_both`; the command dated versions and release paths by UTC on both sides, while the
  maintenance dates by local time: a promotion after 21:00 at -03 named another day's release path, and 51 maintenance
  scenarios of the parity failed at night. The profile's `caller.publication.date` (`utc`, `local`) now dates the
  release path, the plans, the version and close programs, the way down and `caw-version.sh --date`.
- Commits: `76073089..f0bbb05e` on `refactor/aiwp-cmds-unified`, then this section. AC-9 holds; AC-11 holds.
- Tests: the runner's requests 98 to 106:
  - publication: 1885 passed, the same count as before;
  - workbranch: 634 and 634;
  - change-control: 92;
  - flow-verdict: 104;
  - the workbranch classes that reach shell-line;
  - the parity: 402 of 453 on the split, with the 51 failures from the clock above. After the fix: 70 of 70, then request 106, `only=all`: 453 passed, 0 failed, 2 not run (S-121.P and S-123.M need the machine's real Docker; they passed in step4).

  In the session: test_command (113) and test_command_dates (10, with the clock tests of the program route), test_parity (99), test_fresh (15), test-side-scripts (21) and shell-line (71).
- QA: no BLOCKER; the AST of every function kept but the 9 split, every test name and count kept.
- Review: four reviewers, one per part (publication; change-control, shell-line and flow-verdict; workbranch; the
  command), each APPROVED with no BLOCKER and no WARNING. Their fixes, and the qa's, applied:
  - the names the split moved, in the docs and the plan;
  - the roadmap's count;
  - the architecture's sentence on `lib/direct.py`;
  - the clock tests of the program route;
  - the reason of matrix.json, above.
- Open, for the owner: tests that still build a repository of their own, as before this step, against v2 BR-7:
  - in workbranch: `test_entry_data_root.py`, `test_entry_several.py`, `test_entry_index.py`, `test_entry_life.py`;
  - in the command: `test_command_bridges.py`, `test_command_direct.py`, `test_command_fixes.py`, `test_command_profiles.py`, `test_command_promotions.py`, `test_parity_lab.py`, `test_parity_matrix.py`.

  The adoption record (`fix_record.py`) is still dated by UTC: today's maintenance has no adoption, so no parity case covers it.
- Next step must know: today's commands changed after the parity base `0d740b25` (`pocs-tools-type-repos`), written
  in `aiwp-cmds-switch`.
- Next: `/caw-merge`, after v2 is dropped with this request as its substitute.

## Execution

- Done, by step (from the `## Stopped` sections above; each step between its two step records):
  - step1 (`b06c49ea..b4ff8ae4`): the inventory of behaviors of both sides, 1450 rows, and its adversarial check.
  - step2 (`c3dba526..996164a1`): the migration plan, the gaps G-1 to G-45 and the parity matrix, the six open
    decisions answered by the owner.
  - step3 (`e79d2b17..f43b30d9`): the gaps built in `components/scripts/` by agents with no context.
  - step4 (`a2d394f8..648d8872`): `components/scripts/aiwp-cmds/aiwp-cmds.sh` with both profiles and the parity runner.
  - step5 (`46532406..077c762f`): the flow's publications on the component `publication`.
  - step6 (`e734ad4f..4c4273f5`): the command with no company-terms validation.
  - step7 (`729a4fa9..4de846de`, step1 of `aiwp-cmds-unified-v2`): the rest of the inventory, the whole matrix, the
    harness on one repository pair brought back by git (`repo-marks`).
  - step8 (`30313be1..94b2b91f`, step2 of `aiwp-cmds-unified-v2`): the refinement into small standalone libraries, and
    the dates of versions and release paths by the clock the profile names.
  - The branches `refactor/scripts-into-maintainer` (the standalone scripts as `components/scripts/` of this
    repository, with its note in `CLAUDE.md`) and `feat/publication-push-fallback` were merged into this branch during
    the work and enter with it.
- Decisions taken while running: in the plan `aiwp-cmds-unified-inventory` (3.3, 3.5), each named in the Stopped
  section of its step; the owner's of 2026-12-27 replaced AC-12's whole run by "what passed is never tested again";
  `aiwp-cmds-unified-v2` dropped, delivered within this request as its step7 and step8.
- Deviations: none beyond those the Stopped sections name.
- Acceptance criteria:
  - AC-1: proven by the coverage check of step2 (each row once in 3.2, each scenario defined, each finding mapped).
  - AC-2, AC-12: proven, the parity of runner request 108 on the final code: 453 passed, 0 failed, 2 not run (S-121.P
    and S-123.M need the machine's real Docker; they passed in step4).
  - AC-3: proven (`test_command_profiles.py`, the AC-3 test; `test-side-scripts.sh`).
  - AC-4: proven (`test_entry_several.py`, `test_a_remote_that_cannot_be_read_creates_nothing` and the cases of several
    repositories).
  - AC-5: proven (S-415 of the parity).
  - AC-6: proven (`test_entry_life.py`, `test_start_over_keeps_a_commit_pushed_from_elsewhere`).
  - AC-7: proven (`test_push.py`, `test_an_env_file_is_refused_and_stays_local`,
    `test_a_branch_of_no_work_type_never_leaves`; `test_hooks.py`, `test_the_push_lock_in_a_session`).
  - AC-8: proven (`test_command_profiles.py`, `test_what_leaves_has_no_terms_scan_and_keeps_the_secret_scan`).
  - AC-9: proven, `git diff origin/developer...HEAD -- workspace install.sh .claude tests` shows `tests/proofs.json`
    alone.
  - AC-10: proven (the publication case `way-down-conflict-refuses-the-next-fix-until-resolved`).
  - AC-11: proven (`test_command_profiles.py`, the AC-11 test; the scenarios of the flow).
- Checks, at the merge: `execute-before-commit.sh` with the base `origin/developer`, every test of the branch's code
  once more, on `b235e4af`:
  - in the session, recorded at level 3: `test_command_*` (113), `test_command_dates` (10), `test_parity_*` (99),
    `test_fresh`, `test_builders`, `test-side-scripts.sh` (21), `test_units` of repo-marks, run-record (57),
    session-env (110), shell-line (71);
  - in the owner's runner, request 108, where the session's git facade refuses the throwaway repositories: index 126,
    publication 1885, change-control 92, flow 138, repo-marks 41, workbranch 634 (stand-ins), `test_world` 7, all
    passed; flow-verdict (104) and workbranch with the real components (634) kept, passed on the same files in
    requests 103 and 102; the parity above.
  - The index tests, run once in the session, were refused by the facade (a commit on a throwaway `developer`) before
    they tested anything: no defect, and the runner ran them.
  - The first run of the validations failed on three checks outside `workspace/`, fixed in `5fbbddb5`: the secret
    scan read two invented shas as keys (one marked as invented, one example reworded), an import order, a source
    path for shellcheck; `test_parity_texts`, and in the runner (request 109) `test_moves` of workbranch (34) and
    change-control (92), passed on it. The validations run again after this block.
- Warnings: none.
- Left, for the owner (from the Stopped section of step8): tests that still build a repository of their own, against
  the rule of one repository pair; the adoption record dated by UTC; today's commands changed after the parity base
  `0d740b25`, written in `aiwp-cmds-switch`, which switches both sides to this command.
