# A deterministic `--status` for `/new-request`: one command builds each view

**Session:** rq-status-view | rq-status-script

This prompt is a development environment; our only concern is the security of the data.

Plan: `new-request-status-script` (its decisions D-1 to D-9).

## 1. Objective

The views of `/new-request --status` (and `/caw-new-request`) are built today by the model from many index queries,
so they may differ between runs and cost many calls. One command of the index script returns each view ready to
show, as text and JSON, and the skills only show what it prints.

## 3. Business rules

- BR-1: A new command of the index script, `status [--doing | --open | --done | --archive <days>] [--json]`, returns
  each view with the content the "Status" section of `workspace/rules/skills/new-request/SKILL.md` defines for it,
  nothing left out; `--status` also ends with the run line of the first request of `next`.
- BR-2: Every view ends with one line counting the other statuses of requests and plans, the archive left out, and
  every datum names its source in brackets, as today.
- BR-3: Deterministic: the same index and the same open works give the same output byte for byte; the text is
  fixed-width lines (no markdown table) with labels in English (assumed decision); the clock is read only by
  `--archive`.
- BR-4: `--json` prints one document with a `version` field, the contract other skills and the tests read; the text
  is for the screen.
- BR-5: A request in `doing` is never offered to run: it shows `<name> in progress: <work>`, or
  `<name> in progress: no open work` when no open work records it. The open works reach the command from its wrapper,
  as a parameter (`--works <json>`) the wrapper fills from its own `status`.
- BR-6: Refused in one line on stderr, with the usage exit code and nothing on stdout: `--archive` with no days or
  with days that are not a whole number (the whole archive is never listed), two views at once, an unknown option.
- BR-7: The same command serves the product (`aiwp-cmds.sh index status`) and the maintenance
  (`caw-work.sh index status`), each with its own data root; each wrapper also passes the names its root uses for the
  run command and the sources (`/request` and `[aiwp-cmds.sh status]` in the product, `/caw-request` and
  `[caw-work.sh status]` here), as it passes `--group-alias` and `--self-repo`, so the output needs no rewriting.
- BR-8: The "Status" section of `/new-request`, and the mapping of `/caw-new-request`, run that command once per call
  and show its output as it came, in one code block, with at most one line before it in the person's language
  (assumed decision); the model rebuilds no order, count, label or source.

## 4. Acceptance criteria

- AC-1: Given an example index with requests in every status, eligible and not eligible ones, a request in `doing`
  with and without an open work, and `AIWP_INDEX_NOW` fixed, when each of the five views runs twice, then both outputs
  are equal byte for byte and equal to the expected output of that view.
- AC-2: Given the same index, when `status --json` runs, then the document has `version` and every item of the text
  view, with its group, order, reason and source.
- AC-3: Given a request in `to-do` that is not eligible, when `status` runs, then it follows the eligible ones with
  every reason of `eligible`, and the run line names the first of `next` with `/request` through `aiwp-cmds.sh` and
  `/caw-request` through `caw-work.sh`.
- AC-4: Given a request in `doing` that no open work records, when `status --doing` runs, then it shows
  `<name> in progress: no open work` and no line offers to run it.
- AC-5: Given `--archive` with no days, `--archive x`, or `--doing --done`, when `status` runs, then one line goes to
  stderr, nothing to stdout, and the exit code is the usage one.
- AC-6: Given `/new-request --status` and `/caw-new-request --status`, when either runs, then the session makes one
  call of the command and the reply holds its output unchanged. Checked by reading the "Status" section of each
  skill (one command, one code block, at most one line before it) and by one observed run of each.

## 7. Out of scope

- The `test-install.sh` failure "a second run decides the same and compiles nothing", which belongs to another work.
- New views (a view of the plans, open works with no request) and reusing the command in the closing board,
  `/caw-merge` or `/request`.
- Translating the labels of the output.

## 11. Steps and effort

### step1: the `status` command with its five views, text and JSON

Why: usable and testable on its own from the shell, in the product and here. Covers: BR-1 to BR-7, AC-1 to AC-5.

### step2: `/new-request` and `/caw-new-request` show the command's output

Why: the skills change only once the command exists. Covers: BR-8, AC-6.

## Assumed decisions

- Open: the output's shape. Decided: the content of today's view, in fixed-width lines, no markdown table. Reason:
  readable in the terminal and stable byte for byte.
- Open: the language of the labels. Decided: fixed in English, the output shown verbatim. Reason: a command's literal
  output is quoted as it is, and a translation would make the output depend on a setting.
- Open: what the skill adds to the output. Decided: at most one line before it, in the person's language. Reason: the
  rest is the command's.
- Open: acceptance criteria. Decided: AC-1 to AC-6, derived from the BRs. Reason: the plan brings only the rules.
- Open: the size. Decided: `feature`, over its usual length. Reason: five views served by two wrappers, each rule
  with its proof; BR-1 points at the skill's "Status" section instead of repeating it.

## Execution

Run on 2026-12-07 and 2026-12-08 (session `rq-status-view`), work `2026-12-07-new-request-status-script`, branch
`feat/new-request-status-script`.

### Done by step

- step1 (developer, claude-opus-5-5, medium; implemented by a `script-engineer` subagent with the same model and
  effort): `aec03fd feat(scripts): index status builds each view of /new-request --status, text and JSON`. The command
  `status [--doing | --open | --done | --archive <days>] [--json] [--works <json>]` of `workspace/scripts/index.py`,
  with the global options `--run-command` and `--works-source`; `workspace/scripts/aiwp-cmds.sh` and
  `tests/caw-work.sh` pass their names and the open works only for `index status`; tests in
  `workspace/scripts/tests/test_index.py` (class `Status`), one scenario each in
  `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh` and `tests/test-caw-work.sh`; `workspace/scripts/README.md`.
- step2 (developer, claude-opus-5-5, medium): `4c82b18 feat(skills): /new-request --status shows the output of index
  status as it came` (the "Status" section of `workspace/rules/skills/new-request/SKILL.md`, the mapping of
  `.claude/skills/caw-new-request/SKILL.md`); `4f17d49` step2 done in the index.
- Merge fix: `342b316 test(scripts): index status tags in --done, the --archive bounds and tie-break, zero counts,
  works out of order` (W-1 to W-3 of the merge's qa; tests only, 95 tests; the seven surviving hand mutants killed).
- Side items on the owner's order, in this branch: `3f251f0` the plan `status-doing-branch` (the stage's warnings
  board); `7e5a7cf` and `dbdf917` the request `maintenance-speed-part-1-1`; `15619c5` the changelogs.

### Decisions taken while running

- Choices the request left open, taken by the step1 subagent (owner: kept for now, listed in the plan
  `status-doing-branch`, D-2): the text layout frozen in `Status.EXPECTED`; `--works` a JSON list of
  `{work, request, clones}` built by each wrapper from each work's `.request` file; with no `--works`,
  `in progress: unknown (no --works given)`; with no eligible request, `➜ Run: none (...)`; `--status` lists no
  request in `doing` (only the count); `--archive` from day 0 to N, up to 5 digits; a drop's reason as `dropReason` in
  the JSON; `--done` about 6 s on the real index (one git call per `repos` entry); in `--open`, `to-do` before `doing`
  in a group.

### Deviations

- `index status --doing` shows `branch -`: the index entry has no branch, and the open works carry none. Not fixed:
  the owner chose a plan (`maintainers/plans/planning/status-doing-branch.md`).
- The first run of both recorded proofs (product-gate 1732 s, caw-work 631 s, both passing) was not counted: the
  session edited the step2 files in the clone while they ran, so the record kept them as run on uncommitted changes.
  Both ran again on `4f17d49`, clean.

### Acceptance criteria

- AC-1 proven: `test_index.py` class `Status`, each view run twice against `Status.EXPECTED` with `AIWP_INDEX_NOW`
  fixed, and since `342b316` the `--done` tag line, the `--archive` bounds and order, zero counts and works out of
  order (in the suite `scripts/tests/index/test-index.sh` of the product gate below).
- AC-2 proven: the same class, the JSON document with `version` and the items with group, order, reason and source.
- AC-3 proven: the same class, the reasons of `eligible` and the run line with `/request` and `/caw-request`; and the
  scenario `test_index_status_passes_the_names_and_the_works` of each wrapper.
- AC-4 proven: the same class, `in progress: no open work` with no run line.
- AC-5 proven: the same class, the refusals on stderr with exit 2 and nothing on stdout.
- AC-6 pending: the "Status" section of both skills reads one command, one code block, at most one line before it
  (`4c82b18`); the observed run of `/new-request --status` and `/caw-new-request --status` in a session was not made:
  the owner runs `/caw-new-request --status` after the merge (W-4). The command itself was observed on the root index
  (`index status --doing`, 66 ms, one call).

### Checks

- Recorded proofs (`python3 -I -B workspace/scripts/run-record.py show`, read by `python3 -I -B tests/proofs.py
  check`): `bash tests/test-caw-work.sh` pass on `4f17d49` (86 tests, 496 s; the work-clones area did not change
  after it); `bash tests/check.sh --part product --base origin/developer --i18n-pending` pass on `342b316` (124 s:
  validate 94 s, test-index 26 s, the other 8 selected suites cached from the passing run of the same inputs on
  `aec03fd`, 1732 s: test-aiwp-gate 623 s, test-aiwp-cmds 278 s, test-git-flow 260 s, the workspace-import suites,
  test-custom-repos, test-playground).
- Merge QA (`qa`, claude-opus-5-5, high): no BLOCKER, 4 WARNINGs, 27 hand mutations of `cmd_status` (7 survived,
  killed by `342b316`). Review (`reviewer`, claude-opus-5-5, medium): APPROVED, no finding of its own.
- Step1's own checks (by the subagent): `python3 -m unittest discover -s workspace/scripts/tests -p test_index.py`
  (92 tests), the two `--only` scenarios, `validate.sh --only shell,python`.
- `/caw-merge` phase 1: `bash tests/check.sh --merge --base origin/developer --i18n-pending` pass on `ea47671` (96 s,
  validate 95 s, no suite); run again after this block, before the push.

### Warnings

- Stage board: W-1 (the branch in `--doing`) plan `maintainers/plans/planning/status-doing-branch.md`; W-2 (the
  subagent's open choices) plan, the same file, D-2.
- Merge board (the qa's): W-1 (the `--done` tag line untested) fix in `342b316`; W-2 (the `--archive` day bound) fix
  in `342b316`; W-3 (zero counts, the order of works and clones, the archive tie-break) fix in `342b316`; W-4 (AC-6's
  observed run) the owner runs `/caw-new-request --status` after the merge.

### Left

- AC-6's observed run of both skills, by the owner after the merge.
- The plan `status-doing-branch`; the request `maintenance-speed-part-1-1`.
