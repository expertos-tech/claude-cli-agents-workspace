# Flow probe: the plans and requests flow on the index, proven by real use

**Session:** rq-flow-probe | rq-probe-log

This prompt is a development environment; our only concern is the security of the data.

## 1. Objective

While the flow of plans and requests on the index is not proven end to end by a real operation, the
maintenance skills that run it check the places of each operation, log the result and show it; the revalidation
reads that log in place of re-running the proofs of `index-json`.

## Requested

The owner, 2026-12-07, in the session that merged index-json and migrated `maintainers/` (pt-BR, translated):
"In the new skills, or the ones with new behavior, we put a notice more or less like this: MANDATORY: the flow of
plans and requests has not yet been tested end to end in a real operation; whenever a new request goes through this
flow, validate the places, write a log of the execution and show at the end of the skill's execution a board with a
summary of the result. The request revalidate can read exactly that log and check: did everything go right? If yes,
it removes the message; if not, it makes the fixes specifically to correct what was pointed out, doing nothing else."

Decisions the owner accepted (the recommendations of the proposal):

- D-1: only the maintenance skills (`caw-*`), never the product's, so nothing reaches an installed workspace.
- D-2: the notice leaves once every operation of the flow was seen OK once in the log.
- D-3: one box, `.claude/flow-probe.md`, named by a line `@.claude/flow-probe.md` in each skill it covers; no copy.

The operations covered, with their skills: `/caw-draft-prompt` (a plan in planning), `/caw-new-request` (a request in
to-do, a plan to promoted), `/caw-request` (start, the conversion of a request written before the index, put back,
drop), `/caw-merge` (a request to dev), `/caw-promote qa` and `/caw-promote main` (the moves in the version commit,
the tags, the publication), `/caw-bugfix` (its request), `/caw-archive` (to the archive).
The log: one JSON line per run in `logs/flow-probe.jsonl` (git-ignored, kept on this machine). The probe only reads
and appends to the log; it never moves, commits or pushes anything. Its board comes right before the closing board.
`maintainers/requests/to-do/index-json-revalidate.md` is rewritten to read the log: full coverage and no open
failure, remove the box and its pointers and nothing else; a failure, fix only what it names, with its test;
coverage incomplete, name what is missing and stop, changing nothing. It is converted to the format of the
index in the same change.
Tests, by the owner's mandatory rule of this session: each check once per state of its inputs; the merge runs every
blocking step of `/caw-merge`, only on what changed.

## 3. Business rules

- BR-1: The probe covers only the maintenance skills `/caw-draft-prompt`, `/caw-new-request`, `/caw-request`,
  `/caw-merge`, `/caw-promote`, `/caw-bugfix` and `/caw-archive`, for the operations of "Requested"; no file of
  `workspace/` changes or names it, so nothing reaches an installed workspace.
- BR-2: One box, `.claude/flow-probe.md`, holds the MANDATORY notice (the flow of plans and requests is not yet tested
  end to end in a real operation; at every run, validate the places, write the log line, show the board) and how to do
  it. Each covered skill names it by a line holding only `@.claude/flow-probe.md`; no skill copies its text.
- BR-3: At each run of a covered skill, the probe validates the places of each operation the run made: where the plan
  or request file and its index entry are after it, and for a publication its version commit, tags and push.
- BR-4: The log: one JSON line per run appended to `logs/flow-probe.jsonl` (git-ignored, kept on this machine), naming
  the date, the skill, each operation run and, for each, `ok` or `fail` with the place that failed, what was expected
  and what was found (assumed decision: the least the revalidation needs to judge coverage and failures).
- BR-5: The probe only reads and appends to the log: it never moves, commits or pushes anything, and never fixes what
  it finds; the only other change is the root's remote-tracking refs, by the fetch of its remote check. A failure goes
  only to the log and the probe's board, never to a warnings board.
- BR-6: The probe's board, a summary of the run (each operation, `ok` or `fail` with what failed, and the log file),
  comes right before the closing board of the skill.
- BR-7: `maintainers/requests/to-do/index-json-revalidate.md` is rewritten, in the format of the index, to read the log:
  every operation of "Requested" seen `ok` at least once and no open failure (a `fail` with no later `ok` of the same
  operation, assumed decision): remove the box and its pointer lines, each with the sentence that introduces it, and
  nothing else; an open failure: fix only what it names, with its test, nothing else; coverage incomplete: name the
  operations missing and put the request back (`bash tests/caw-work.sh close <work> --discard`), changing nothing else;
  its index entry stays `ready` true, since a request `ready` false never starts (`index eligible`) and nothing would
  set it back.

## 4. Acceptance criteria

- AC-1: Given the change merged, when the skills and `workspace/` are searched, then exactly the seven skills of BR-1
  hold the line `@.claude/flow-probe.md`, the notice's text exists only in `.claude/flow-probe.md`, and no file of
  `workspace/` names the probe.
- AC-2: Given a run of a covered skill, when it ends, then `logs/flow-probe.jsonl` has exactly one more line, valid
  JSON with the fields of BR-4, and its earlier lines are unchanged; `git check-ignore logs/flow-probe.jsonl` matches.
- AC-3: Given a run where a place differs from what the operation should leave, when the probe runs, then the log line
  records `fail` with that place, expected and found, and the probe's board shows it right before the closing board.
- AC-4: Given the refs, the index and the working tree before the probe step of a run, when the probe ends, then only
  `logs/flow-probe.jsonl` and the root's remote-tracking refs (its fetch) changed: no move, commit, tag or push came
  from the probe.
- AC-5: Given a log with every operation `ok` at least once and no open failure, when the revalidation runs, then its
  diff removes `.claude/flow-probe.md` and the seven pointer lines, each with the sentence that introduces it, and
  nothing else.
- AC-6: Given a log with an open failure, when the revalidation runs, then its diff fixes only what that failure names,
  with a test that fails before the fix and passes after, and the box stays.
- AC-7: Given a log missing an operation, when the revalidation runs, then it names the missing operations and puts
  the request back by `close <work> --discard` (the put-back commit of its start), and changes nothing else.
- AC-8: Given the rewritten revalidation request, when the format check of the index runs on it, then it passes.

## 7. Out of scope

- The product's skills and any file of `workspace/`.
- A skill or operation not listed in "Requested".
- Any action of the probe beyond reading and appending to the log; fixing a failure belongs to the revalidation.
- The log leaving this machine: it is never committed or pushed.

## 11. Steps and effort

### step1: the box, its pointers and the revalidation read from the log

Why: one small change of the maintenance's text, proven by the layer check, the session index and the format check.
Covers: BR-1 to BR-7, AC-1, AC-8.

---

## Execution — 2026-12-07, merged into developer

- **Done:** the box `.claude/flow-probe.md` (the MANDATORY notice, the twelve operations with where each is read, the
  seven checks, the log `logs/flow-probe.jsonl` by a quoted heredoc, the board) and its pointer in the seven `caw-*`
  skills (d5b7b83); `index-json-revalidate` rewritten to decide by the log, in the format of the index (07dfbc0);
  the changelog (7c938bb); this request from the loose one (73fdf66); the review's fixes (e954760, 6b353c1, aa866ab,
  54863e5).
- **Decisions:** `index-json-revalidate` stays `ready` true: a request `ready` false never starts and nothing would set
  it back, so an incomplete coverage puts it back by `close --discard` (BR-7, AC-7 as written here).
- **Checks:** `bash tests/check.sh --base origin/developer --i18n-pending` exit 0 on 7c938bb; every command of the box
  asserted against the real repository at the root, in the clone and on a published ref (15 of 15); the format check
  of both requests exit 0; `index check` OK. The review: BLOCK (B-1 to B-3), return BLOCK (N-1 to N-3), second return
  APPROVE.
- **Acceptance criteria:** AC-1 (seven pointers, no `workspace/` file names the probe) and AC-8 proven; AC-2 to AC-4
  by the box's text and its commands asserted, their first real run the next skill of the flow; AC-5 to AC-7 at the
  run of `index-json-revalidate`.
