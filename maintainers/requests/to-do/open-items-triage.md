# Triage of the open requests and plans

**Session:** rq-open-triage | rq-backlog-review

This prompt is a development environment; our only concern is the security of the data.

## 1. Objective

Review every open request and plan of `maintainers/` that has not run yet, and say of each one whether it still makes
sense, no longer makes sense, or is out of date against the current rules, its index entry included, so the owner
decides from one table what to keep, update, discard or merge, and the backlog is left consistent with that decision
and with complete index entries.

## 3. Business rules

- BR-1: The items reviewed are every request in `to-do` (ready or not) and every plan in `planning`, as the index
  lists them when the review starts; a request in `doing`, a delivered or archived item and this request are left out.
- BR-2: Each item gets exactly one status: `KEEP` (still makes sense and agrees with the current rules and code),
  `UPDATE` (still makes sense, but its text contradicts a current rule or skill, or names something that changed),
  `DISCARD` (no longer makes sense: delivered by another request, made obsolete by a rule, or its problem is gone),
  `MERGE` (overlaps another open item, which it names, and that item is kept or updated).
- BR-3: Every reason cites its evidence: a rule or skill and its section, a request already delivered, a file or a
  commit; a reason with no evidence is not given.
- BR-4: The index entry is part of the review: for each item kept, updated or receiving a merge, the fields its kind
  needs and lacks (a request: `keywords`, `subject`, `criticality`, `priority`, `type`, `steps`, `target`; a plan:
  `keywords`, `subject`, `criticality`, `priority`, `target`) are filled from the analysis of its content, a
  criticality the owner did not give marked as inferred. A request out of the current request format is converted to
  it, so the request format check passes for it.
- BR-5: `target` (`both`, `product` or `maintenance`) is decided in the same table: the review proposes it when the
  item's content shows it, else shows `?`, never a guess; the owner's answer confirms, changes or gives it. One still
  `?` after the answer stays blank: the plan's is asked by the session that turns it into a request, the request's by
  the session that runs it.
- BR-6: The result is shown on screen, in the owner's language, as two Markdown tables that render as tables (never
  inside a code block), requests first and plans second, each under its title with the count per status. Columns, at
  least: `| # | Name | Summary | Status | Target | Reason | Index |`. `#` is a short id unique on the screen (`R1`,
  `R2`... and `P1`, `P2`...), by which the owner answers. Status carries a marker that tells the four apart at a
  glance (🟢 `KEEP`, 🟡 `UPDATE`, 🔴 `DISCARD`, 🔵 `MERGE → <id of the target>`), and the rows are sorted by status in
  that order, then by name. Target: the proposal of BR-5 (`both`, `product`, `maintenance` or `?`); `—` for an item
  discarded or merged. Index: the other fields it fills, with their values. More
  columns or lines may be added when they help; none of these is left out. Then the work stops until the owner
  answers, in one reply, per id or for the whole table; no question per item, and nothing of `maintainers/` changes
  before that answer.
- BR-7: After the answer: `KEEP` gets only BR-4; `UPDATE` rewrites the item to the current rules, keeping its
  objective and the decisions the owner already took (a request in the request format, a plan in its own language),
  then BR-4; `DISCARD` drops the item with its reason; `MERGE` brings into the target what the merged item holds and
  the target lacks, then drops the merged item with its reason and the target as its substitute, every `after` and
  `notWith` that named the merged item then naming the target.
- BR-8: An item whose status changed between the table and the answer (started, dropped elsewhere) is left as it is
  and named in the closing report.

## 4. Acceptance criteria

- AC-1: Given the index at the start, when the review ends, then the screen shows two rendered tables with one row
  per request in `to-do` and one per plan in `planning`, each with its id, one of the four statuses with its marker,
  its target or `?`, a reason with evidence and its index fields, and `maintainers/` is unchanged.
- AC-2: Given the decisions applied, then every request kept, updated or receiving a merge passes the request format
  check, the index has every field of BR-4 for each item kept, updated or receiving a merge, its `target` the one the
  owner's answer settled (blank only where it stayed `?`), and the index check passes.
- AC-3: Given an item the owner discards, when the decisions are applied, then it is in the archive as dropped, with
  its reason.
- AC-4: Given item A merged into B, when the decisions are applied, then B holds the rules, criteria and decisions of
  A it lacked, A is dropped with B as its substitute, and every `after` and `notWith` that named A names B.
- AC-5: Given an item started after the table was shown, when the decisions are applied, then it is unchanged and
  named in the closing report.

## 7. Out of scope

- Running any of the items reviewed.
- Changing a rule, skill, script or document: an outdated rule found on the way is reported in the closing report,
  never fixed here.
- Reordering the backlog (criticality, priority, round) beyond filling what is missing and what an update or a merge
  makes wrong.

## Depends on

- product-first-maintenance-rule: the field `target` of the index.

## 11. Steps and effort

### step1: the review and the two tables

Why: the owner decides before anything changes. Covers: BR-1 to BR-6, AC-1. No proof: it changes no file.

### step2: the owner's decisions applied, the index completed

Why: the changes follow the answer. Covers: BR-4, BR-5, BR-7, BR-8, AC-2 to AC-5. No proof: it changes only records
of `maintainers/`.

## Assumed decisions

- Open: requests with open decisions (`ready` false). Decided: reviewed like the rest; their open decisions are not
  answered here. Reason: they are open and have not run.
- Open: the layout of the tables beyond the owner's columns. Decided: the id column, the status markers and the
  order of BR-6. Reason: the owner answers by id and finds each status at a glance.
- Open: criticality and priority of this request. Decided: `medium`, inferred. Reason: an outdated backlog costs runs,
  it breaks nothing.
- Open: acceptance criteria. Decided: AC-1 to AC-5, derived from the BRs. Reason: the ideas bring only the rules.
