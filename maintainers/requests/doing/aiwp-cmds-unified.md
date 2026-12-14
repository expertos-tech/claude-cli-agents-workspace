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

The scripts that control the flow became a product of their own, the standalone scripts (`scripts/`, a repository of
its own: work branch, flow, flow verdict, index, run record, shell-line reader, publication, session environment,
change control). Today the product and the maintenance each keep their own copy of that logic:
`workspace/scripts/aiwp-cmds.sh` with `workspace/scripts/aiwp-flow.sh` and `workspace/scripts/lib/`, and
`tests/caw-work.sh` with `tests/lib/flow.sh`. After this request there is one command, `workspace/scripts/aiwp-cmds.sh`,
that calls those components and takes its layout from a profile; the maintenance runs that same command with its own
profile, so a fix made once reaches both sides, and nothing either side does today is lost.

## 3. Business rules

- BR-1: For what a component of `scripts/` covers, `aiwp-cmds.sh` calls it by its path with arguments; no copy of its
  logic stays in `workspace/` or `tests/`. What a side needs and a component lacks is added in `scripts/` first, by the
  agent that maintains that folder, briefed with the task alone (one brief per gap); this request never edits
  `scripts/` itself.
- BR-2: Every location comes from the side's profile, one rule for the product, the maintenance and the components of
  `scripts/`: the repository, the path, the base, the data root, the settings, the remote and the folder of the
  components (the field `scripts`). No script derives a location from its own folder, a fixed name or an environment
  variable.
- BR-3: One command, `workspace/scripts/aiwp-cmds.sh`, for both sides: the product runs it with its profile, the
  maintenance with `tests/caw-workbranch.json`. A behavior that differs follows a fact of the layout the profile gives
  (the data root inside the work repository or in a repository of its own, the repository cloned being the root
  itself), never the name of a side. What is no work branch's (Docker copies, deploy, playground, the maintenance's
  `publish`) stays out of the components: a program the profile names, called at a fixed point (gap 7), or a script of
  its own side that takes the work as input.
- BR-4: Nothing that worked is lost: for the same input each side gives the same result as before, but each difference
  a decision of "Decisions" names. A regression is losing anything that worked and was not asked. `tests/caw-work.sh`,
  `tests/lib/flow.sh` and the parts of `workspace/scripts/` replaced are deleted only when the owner asks, after the
  parity of BR-6 passes.
- BR-5: The migration runs in four agents with no context of this work, each `claude-opus-5-5` with effort `high`, each
  brief holding only its inputs:
  - agent 1, the comparison: the two sides in full (`workspace/scripts/aiwp-cmds.sh`, `aiwp-flow.sh` and `lib/`;
    `tests/caw-work.sh` and `tests/lib/flow.sh`) and their scenario suites; it writes the inventory of behaviors: each
    command, option, check, message and exit code, what the product does, what the maintenance does, and whether they
    are equal or how they differ;
  - agent 2, the check: the same files and the inventory; it writes what the inventory missed, adversarially, and each
    finding enters the inventory;
  - agent 3, the plan: the checked inventory, the guides of the components (`scripts/docs/guide/`) and "Decisions"; it
    writes the migration plan: each row of the inventory with its destination (a component, `aiwp-cmds.sh`, a point of
    the profile, or out by a named decision), the briefs of the gaps for the agent of `scripts/`, and the parity
    matrix (BR-6);
  - agent 4, the build: the plan the owner validated; it builds `aiwp-cmds.sh` on the components, the two profiles and
    the parity tests, and runs them.
- BR-6: The proof is parity. Each row of the inventory is one scenario of the matrix, taken from the suites that exist
  (`workspace/scripts/tests/` of `aiwp-cmds.sh`, `tests/test-caw-work.sh`); each scenario runs twice in the one
  temporary repository of the flow lab, once with the old command (as the base commit of the work holds it) and once
  with the new `aiwp-cmds.sh` and the side's profile, and their output and git state are compared. A difference passes
  only with the decision that names it; a row with no scenario fails the matrix. Partial runs count, step by step.
- BR-7: The inventory and the migration plan are committed in one plan, `aiwp-cmds-unified-inventory` of
  `maintainers/plans/planning/`, recorded in the index, so a new session finds them through the index
  (`index show plan:aiwp-cmds-unified-inventory`).
- BR-8: A work branch's record is `branch.<name>.*` of its path's own git configuration, for both sides, the data of
  one side included; no `aiwp.` or `caw.` prefix. A work opened by the old commands and still open when the maintenance
  switches is resumed by the new command with nothing lost.
- BR-9: The company-terms validation leaves both sides entirely, with no replacement scan: the new `aiwp-cmds.sh` is
  born without it, and the old ones lose it in this request: the product's `custom-terms` check of the gate,
  `custom/core-terms.txt` and `AIWP_TERMS_FILE`, the removal of terms by `/bug-report` (secrets are still removed); the
  maintenance's scan of what leaves a work clone at push, `push --accept-terms` and its accepted list, `repo-terms` of
  `tests/check.sh` and the list it passes to the product gate, `tests/lib/terms.sh`.
- BR-10: In its place, one rule of the product (`workspace/rules/security.md`) says what that validation checked, that
  nothing going to a public repository or into a report holds a company, customer or project name, and that the
  session checks it by reading that text before the commit, the push or the report, with no script; a name found stays
  case 1 of a warning, asked once. The maintenance's layer refers to it, with no copy.
- BR-11: The copies inside the maintenance go: the test of the main root of a work clone (six times), the read of the
  language (three), the clone's name (six) and the opening of a clone (two), each replaced by the component or by one
  shared function; and the rest of the plan's inventory: the session environment (`tests/caw-guard.py` with its own
  copy of it) on `scripts/session-env`, the flow verdict (`tests/caw-guard.py` repeating the body of `flow_verdict`)
  on `scripts/flow-verdict`, and every other script of either side that infers a location.
- BR-12: Every rule, skill, agent, hook, document and setting of both sides that names a command, script or check this
  request replaces or removes says what holds after it, in the same step.

## 4. Acceptance criteria

- AC-1: Given the inventory, when agent 3 has written the plan, then every row has a destination and a scenario of the
  matrix, and every finding of agent 2 is a row.
- AC-2: Given the parity matrix, when it runs with each side's profile, then each scenario gives the old command's
  result, but each difference named with its decision.
- AC-3: Given a script changed by this request, when it runs from another folder with its profile given, then it works
  on what the profile gives.
- AC-4: Given a work of the product, when `open` names three repositories and the second cannot be opened, then
  nothing is created for any of them.
- AC-5: Given two repositories `acme/billing-api` and `globex/billing-api` of `projects/`, when both open in one work,
  then their paths are `acme--billing-api` and `globex--billing-api`.
- AC-6: Given a work whose branch received a commit pushed from elsewhere, when it starts over or closes, then the
  remote branch is not deleted and the command says why.
- AC-7: Given a work branch of either side, when a commit carrying `config/.env` is pushed, or a push names another
  work branch, then the push is refused.
- AC-8: Given a work branch of either side, when a commit is pushed and the gate and the validations run, then no
  company-terms scan runs and no line about it prints, and `/bug-report` keeps a term of the old list while removing a
  secret.
- AC-9: Given `workspace/rules/security.md`, when read, then one rule says what to check about company names and that
  it is checked by reading, with no script, and `.claude/rules/security.md` refers to it.
- AC-10: Given a publication of the flow on the component, when a fix is published while an earlier way down is
  pending, then it is refused.
- AC-11: Given a search of `workspace/` and `tests/` for the logic a component provides, or for `core-terms`,
  `accept-terms`, `repo-terms`, `terms.sh` and `AIWP_TERMS_FILE`, outside released changelogs, closed requests, plans
  and the old commands BR-4 keeps until the owner asks, then nothing is found.

## 7. Out of scope

- How the installer brings `scripts/` into an installation (as `flow-scripts/`, Decisions).
- Changing the code of `scripts/` here: its own agent does it (BR-1).
- The secret scan: a secret stays a hard rule, with its checks.
- The step closings of the cancelled request `scripts-given-repo-and-path` (the plan's section 5, item 5).

## 11. Steps and effort

### step1: the inventory of behaviors, compared and checked

Why: nothing can be lost that was not seen first. Agents 1 and 2 (BR-5). Covers: BR-4, BR-5, BR-7, AC-1.

### step2: the migration plan and the parity matrix, validated with the owner

Why: the destination of every behavior is decided before anything is built. Agent 3 (BR-5). Covers: BR-1, BR-3, BR-5,
BR-6, BR-7, AC-1.

### step3: the gaps in the components, by the agent of scripts/

Why: `aiwp-cmds.sh` can only call what the components do. One brief per gap, gaps 1 to 8 of "Decisions" and those the
plan found. Covers: BR-1, BR-8, AC-4, AC-5, AC-6.

### step4: aiwp-cmds.sh on the components, both profiles, the maintenance using it

Why: the work branch on one command, proven by parity. Agent 4 (BR-5). Covers: BR-1, BR-2, BR-3, BR-4, BR-6, BR-8,
BR-12, AC-2, AC-3, AC-7.

### step5: the flow's publications on the component

Why: promotions, fixes, ways down and their tags, the hard rules of the flow, on `scripts/publication`, with the same
parity. Covers: BR-1, BR-2, BR-4, BR-6, BR-12, AC-2, AC-10.

### step6: the company-terms validation out of both sides, the textual rule in

Why: it lives in the push and the gate the earlier steps moved. Covers: BR-9, BR-10, BR-12, AC-8, AC-9.

### step7: the rest of the inventory and the copies of the maintenance

Why: the rule end to end: the session environment, the flow verdict and every other script that infers a location.
Covers: BR-1, BR-2, BR-11, BR-12, AC-3, AC-11.

## Decisions

Taken with the owner; each difference of the parity names one of these or D-1 to D-11 of the plan.

- One command: everything moves into `workspace/scripts/aiwp-cmds.sh`, and the maintenance uses it with its profile;
  no thin entry of its own (BR-3).
- The folder of the components is the profile's field `scripts`: `scripts` at the maintenance's root, `flow-scripts`
  in an installed workspace (where `scripts/` is the product's own folder), the copy under `./tmp/` in the tests of
  `scripts/` (BR-2).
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
- The company terms: the new `aiwp-cmds.sh` is born without them; the old scripts lose them here (BR-9).

## Assumed decisions

- Open: where the inventory and the plan live. Decided: the plan `aiwp-cmds-unified-inventory`, in the owner's
  language, recorded in the index. Reason: a new session finds it through the index.
- Open: what the textual rule names. Decided: the names the terms list held (company, customer, project). Reason: it
  checks what the script checked, no more.
- Open: the git-ignored lists already on disk (`custom/core-terms.txt`, the accepted list). Decided: left where they
  are, read by nothing. Reason: a person's file is not deleted unasked.
- Open: running beside `bugfix-flow`. Decided: not at the same time (`notWith`). Reason: both change the
  flow's scripts.

## Authorizations

- Authorized: removing the company-terms checks of the product gate, of `/bug-report` and of the push of a work clone,
  protections of the product and of the maintenance, with `workspace/rules/rules.md` of the mandatory core changed to
  match. Reason: the owner's decision on the plan `scripts-given-repo-and-path-legacy`, "this terms validation will be
  completely excluded", on both sides.
- Authorized: replacing `workspace/scripts/aiwp-cmds.sh`, part of the mandatory core, by the same command on the
  components, with nothing it does lost (BR-4).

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
  with a self-contained English brief for the agent of `scripts/` (G-1 to G-8 the request's decisions, G-9 to G-44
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
- Next: step3, the gaps G-1 to G-45 in `scripts/`, one brief per gap, by the agent that maintains that folder.

## Stopped — step3 — 2026-12-14

- Done: the gaps G-1 to G-45 of section 3.3 of the plan `aiwp-cmds-unified-inventory` built in the standalone scripts
  repository `scripts/`, each by an agent that reads only that folder, briefed with its gap's brief alone (BR-1), in
  waves of five (`claude-opus-5-5`, effort `high` for pushes, locks and security, else `medium`); plus G-46, the
  isolation of the test runners (a killed runner let a test commit into a worktree), and the fixes of three
  regressions found between waves (a drop's references moved to the substitute, `index status` taking the works list,
  `merged` refusing a step not done only for a request with more than one step). `scripts/` developer went from
  `4c68cc9` to `e1b64ca`: 75 commits, 73 files.
- Proof: in each agent, what `scripts/change-control/change-control.py` named, before testing, before each commit and
  with `--base developer`; the last runs: publication 1150 checks, workbranch 365 tests, index 125, flow 135,
  flow-verdict 104, change-control 85, run-record 57, session-env 51, all passed. ruff, shellcheck and markdownlint are
  not installed there: not run.
- Review: one `reviewer` (`claude-opus-5-5`, effort `high`) on `4c68cc9..80231b6`: REJECTED, four BLOCKERs (a pull
  request run completed by another run's merged side branch; a promotion merged with a merge commit left with no way
  down; a close conflict refusing the whole production instead of leaving the close pending, as the brief of `--close`
  says; transition commits left unpushed and pushed first with no secret scan) and five FIXes. Fixed, then two return
  reviews: the first REJECTED one new BLOCKER (a way down into a protected branch below opened a pull request the resume
  never tracked), fixed with three FIXes; the scan of what a stopped run left unpushed became one rule, every pending
  commit scanned, none pushed with no scanner. The second, on `c01d617..7d250ac`: APPROVED; its one FIX (the command
  that completes an earlier promotion named this run's `--to`) applied in `e1b64ca`.
- Incidents: two pushes of `scripts/` by agents before the step's end: `main` and `qa` of its remote to `236f334` (kept
  by the owner's decision) and `developer` fast-forwarded to `036a5d4`; no tag, nothing forced. The briefs after the
  first carried a strict git rule (`git -C`, no push, no network remote in a test).
- Deviations the agents took, each keeping today's behavior where the brief left a choice, for step4 to know: G-6 the
  lease delete named in `docs/architecture.md`; G-13 squash merges; G-14 `prove` with no `--from`; G-15 `open
  --release` with no `--work` refused under a pattern; G-18 `flow/flow.py` does not know the way-down branches; G-20 an
  `add` commit pushed even when the start is refused; G-27 a `merge_refused` field; G-28 `x.md.txt` refused; G-35 the
  order check after the fetch; G-44 the release kind kept in its section, its `<sha>` not checked to be the tip; G-45
  `at_push` runs beside the push.
- Next: the push of `scripts/` developer to its remote (a fast-forward, never forced), then step4: `aiwp-cmds.sh` on
  the components, both profiles, the maintenance using it.
