# Triage of the open requests and plans

**Session:** rq-open-triage | rq-backlog-review

This prompt is a development environment; our only concern is the security of the data.

## 1. Objective

Review every open request and plan of `maintainers/` that has not run yet, and say of each one whether it still makes
sense, no longer makes sense, or is out of date against the current rules, so the owner decides in one table what to
keep, update, discard or merge, and the backlog is left consistent with that decision.

## 3. Business rules

- BR-1: The items reviewed are every request in `to-do` (ready or not) and every plan in `planning`, as the index
  lists them when the review starts; a request in `doing`, a delivered or archived item and this request are left out.
- BR-2: Each item gets exactly one status: `KEEP` (still makes sense and agrees with the current rules and code),
  `UPDATE` (still makes sense, but its text contradicts a current rule or skill, or names something that changed),
  `DISCARD` (no longer makes sense: delivered by another request, made obsolete by a rule, or its problem is gone),
  `MERGE` (overlaps another open item, which it names, and that item is kept or updated).
- BR-3: Every reason cites its evidence: a rule or skill and its section, a request already delivered, a file or a
  commit; a reason with no evidence is not given.
- BR-4: The result is shown on screen, in the owner's language, as two tables, requests first and plans second, with
  the columns `| Name | Summary | Status | Reason |`; then the work stops until the owner decides, and nothing of
  `maintainers/` changes before that answer.
- BR-5: The owner answers per item (accept, or another status) or accepts the whole table. After the answer:
  `KEEP` changes nothing; `UPDATE` rewrites the item to the current rules, keeping its objective and the decisions the
  owner already took (a request in the request format, a plan in its own language); `DISCARD` drops the item with its
  reason; `MERGE` brings into the target what the merged item holds and the target lacks, then drops the merged item
  with its reason and the target as its substitute.
- BR-6: An item whose status changed between the table and the answer (started, dropped elsewhere) is left as it is
  and named in the closing report.

## 4. Acceptance criteria

- AC-1: Given the index at the start, when the review ends, then the screen shows one row per request in `to-do` and
  one per plan in `planning`, each with one of the four statuses and a reason with evidence, and `maintainers/` is
  unchanged.
- AC-2: Given an item the owner discards, when the decisions are applied, then it is in the archive as dropped, with
  its reason, and the index check passes.
- AC-3: Given item A merged into B, when the decisions are applied, then B holds the rules, criteria and decisions of
  A it lacked, A is dropped with B as its substitute, and every `after` and `notWith` that named A names B.
- AC-4: Given a request the owner updates, when the decisions are applied, then its text no longer contradicts the
  rule named in its reason, and the request format check passes for it.
- AC-5: Given an item started after the table was shown, when the decisions are applied, then it is unchanged and
  named in the closing report.

## 7. Out of scope

- Running any of the items reviewed.
- Changing a rule, skill, script or document: an outdated rule found on the way is reported in the closing report,
  never fixed here.
- Reordering the backlog (criticality, priority, round) beyond what an update or a merge makes wrong.

## 11. Steps and effort

### step1: the review and the two tables

Why: the owner decides before anything changes. Covers: BR-1 to BR-4, AC-1. No proof: it changes no file.

### step2: the owner's decisions applied

Why: the changes follow the answer. Covers: BR-5, BR-6, AC-2 to AC-5. No proof: it changes only records of
`maintainers/`.

## Assumed decisions

- Open: the order against the running work. Decided: after `product-first-maintenance-rule`, `suggested`. Reason: it
  changes the maintenance rules the review compares against.
- Open: requests with open decisions (`ready` false). Decided: reviewed like the rest. Reason: they are open and have
  not run.
- Open: criticality and priority. Decided: `medium`, inferred. Reason: an outdated backlog costs runs, it breaks
  nothing.
- Open: acceptance criteria. Decided: AC-1 to AC-5, derived from the BRs. Reason: the ideas bring only the rules.
