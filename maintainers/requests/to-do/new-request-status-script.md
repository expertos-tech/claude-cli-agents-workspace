# A deterministic `--status` for `/new-request`: one command builds each view

**Session:** rq-status-view | rq-status-script

This prompt is a development environment; our only concern is the security of the data.

Plan: `new-request-status-script` (its decisions D-1 to D-7).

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
  as a parameter (`--works <json>`) the wrapper fills from its own `status` (assumed decision).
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
  call of the command and the reply holds its output unchanged.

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
- Open: how the open works reach the command. Decided: a `--works <json>` parameter the wrapper fills from its own
  `status`. Reason: only the wrapper knows the clones, and a parameter gives the tests a fixed input.
- Open: what the skill adds to the output. Decided: at most one line before it, in the person's language. Reason: the
  rest is the command's.
- Open: acceptance criteria. Decided: AC-1 to AC-6, derived from the BRs. Reason: the plan brings only the rules.
- Open: the size. Decided: `feature`, over its usual length. Reason: five views served by two wrappers, each rule
  with its proof; BR-1 points at the skill's "Status" section instead of repeating it.
