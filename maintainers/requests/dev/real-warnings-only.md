# Functional request: real warnings only

**Session:** rq-real-warnings | rq-warnings-filter

This prompt is a development environment; our only concern is the security of the data.

Built from the plan `real-warnings-only` (`maintainers/plans/`).

## 1. Objective

End the loop of warnings and repeated confirmations in simple changes: today a warning is "everything else a validator
finds" (`workspace/rules/security.md` "Warnings", `workspace/rules/review.md` "Findings"), with its limits spread over
other files. A warning becomes only what really needs the person, defined once in the product and followed by the
maintenance through its layers.

## 3. Business rules

- BR-1: A warning, or a question asking for confirmation, is only one of three cases: (1) something the session cannot
  resolve on its own; (2) something that would break a hard rule; (3) a request that, as asked, breaks a defined flow
  of the product or the maintenance (assumed decision). Nothing else is shown or asked.
- BR-2: Not a warning: the obvious consequence of what was asked (a new `index.json` field the validator does not know
  yet); what the person asked or already answered at any step; a rare or highly hypothetical case; a gap an existing
  protection already covers. A small, obvious defect within the scope is fixed by the session and named in the report;
  outside the scope it is dropped (assumed decision). The `qa` and the `reviewer` report such a defect as a fix, apart
  from their warnings.
- BR-3: No warning is the normal result of a change; with none, there is no warnings board.
- BR-4: Before any question or warnings board, the session reads the original request and the answers already given
  again, asks only what can really cause an error, and otherwise follows the rule asked for, unless that rule breaks
  the product or the maintenance.
- BR-5: Each warning names its case; the levels `HIGH`, `MEDIUM` and `LOW` leave the warning format (assumed
  decision). A one-line `WARNING:` of a hook, a script or the gate reaches the board only in the three cases (assumed
  decision).
- BR-6: A company term in what goes to a public repository is case 1, asked once (assumed decision).
- BR-7: The definition lives once, in the product's rules; every other rule, skill and agent of the product and every
  layer of `.claude/` points to it, never restates or widens it.

## 4. Acceptance criteria

- AC-1: Given the product's definition of a warning, when it is read, then it holds the three cases and names as not
  a warning the obvious consequence of what was asked, what was asked or already answered, the rare or hypothetical
  case and the gap an existing protection covers.
- AC-2: Given `workspace/rules/git.md` "Waves" and the closing of `/merge`, when read, then with no warning there is no
  warnings board and the closing board says `Warnings: none`, the small fixes named in `Done`.
- AC-3: Given the warning format of `workspace/rules/security.md` and of `workspace/rules/review.md`, when searched,
  then each has the case and no `HIGH`, `MEDIUM` or `LOW` level.
- AC-4: Given `workspace/` and `.claude/`, when searched for what a warning is, then the definition is found in one
  place and every other mention points to it, with no text that widens or contradicts it.
- AC-5: Given the product's rules, when read, then before any question or warnings board the session reads the
  original request and the answers already given again, and the report format of the `qa` and the `reviewer` has a
  list of fixes apart from its warnings.

## 7. Out of scope

- The hard rules and what a BLOCKER is.
- Whether the boards appear in an installed workspace (plan `product-use-fixes`).

## Assumed decisions

- Open: a finding outside the three cases. Decided: fixed when small and in scope, named in `Done`; else dropped.
  Reason: what the session can resolve, it resolves.
- Open: which flows count in case 3. Decided: any defined flow of the product or the maintenance. Reason: the plan
  names no single flow.
- Open: the risk levels and a script's one-line `WARNING:`. Decided: the case replaces the level; a script's line
  reaches the board only in the three cases. Reason: one definition for every source.
- Open: a company term in a public repository. Decided: case 1, asked once. Reason: only the owner knows whether a
  name may be public.
- Open: acceptance criteria. Decided: AC-1 to AC-5, derived from the BRs. Reason: the plan brings only the rules.

## 11. Steps and effort

### step1: the definition once, in the product

Why: the rule lives in the product; it touches `workspace/rules/security.md` and the WARNING side of the line between
BLOCKER and WARNING, and `tests/review-fixtures/` when its judge reads the levels. Covers: BR-1 to BR-7, AC-1 to AC-5.
Proofs: `bash tests/test-review-fixtures.sh` and `bash tests/test-caw-session-index.sh` (`workspace/AGENTS.md`).

### step2: the maintenance layers point to it

Why: the layers of `.claude/` follow the product by reference, so they change after it. Covers: BR-6, BR-7, AC-4.
Proofs: `bash tests/test-review-fixtures.sh` (`.claude/rules/security.md`, `.claude/rules/review.md`,
`.claude/agents/reviewer.md`) and `bash tests/test-caw-session-index.sh` (`.claude/rules/*.md`).

---

## Execution — 2026-12-09, merged into developer

- **Done, by step:** By the owner's order the request ran alongside `product-urgent-fixes`, without `start`: its
  `notWith` left the index (a2e5e11), and it moves `to-do -> dev` here. Step 1 (effort high, the product):
  `workspace/rules/security.md` "Warnings" becomes the one definition (the three cases, what is not a warning, no
  warning as the normal result, reading the request and the answers again before any question, the `Case:` line in
  place of the risk level, a script's `WARNING:` line taken to the board only in the three cases); `review.md` gains
  the `FIX` level and a `FIXES:` list in its report format, and a theoretical possibility is no finding; `AGENTS.md`,
  `git.md` "Waves" (the board's `Case:` line, `Warnings: none`, the small fixes in `Done`), `models.md`,
  `quality.md`, `request-writing.md` step 9 (what was asked goes to "Authorizations" with no question), the `qa`,
  `reviewer` and `architect` agents, `/merge` steps 5 and 6, `docs/usage.md`, `docs/overview.md` and decision record
  0005 point to it; the review fixtures' notes read WARNING as "no BLOCKER" (64d65d0). Step 2 (effort medium, the
  maintenance): `.claude/rules/process.md`, `.claude/rules/security.md` (a company term is case 1, asked once),
  `.claude/rules/review.md`, `.claude/agents/reviewer.md` (a personal path is a `FIX`) and `CLAUDE.md` (255853c); a
  leftover sentence of `docs/usage.md` and the step records (80e1ddb). `origin/developer` merged in (e9d6c95).
  Changelogs (9b4630a). The FIX of the merge review: `docs/maintenance.md` "Findings" and "Company terms" point to
  the one definition (36cdd19).
- **Decisions:** the assumed decisions of the request hold as written; the owner's order to run it now, with the
  overlap with `product-urgent-fixes` resolved by whichever of the two merges second.
- **Deviations:** no `start`, so the request never went through `doing`.
- **Acceptance criteria:** AC-1 proven by reading `workspace/rules/security.md` "Warnings" (three cases and the four
  not-a-warning items). AC-2 proven by reading `workspace/rules/git.md` "Waves" step 2 and the closing board's `Done`,
  and `/merge` step 6. AC-3 proven: `grep` finds no `HIGH | MEDIUM | LOW` risk in the warning formats of
  `security.md` and `review.md`, and both carry the case. AC-4 proven by a `grep` of `workspace/rules`,
  `workspace/AGENTS.md`, `workspace/docs`, `.claude` and `CLAUDE.md` for what a warning is: the other mentions route a
  warning or point to `security.md` "Warnings". AC-5 proven by reading `security.md` "Warnings" (reading again before
  a question) and `review.md` "Report format" with `qa.md` (the `FIXES` list).
- **Checks:** `bash tests/test-review-fixtures.sh` passed (55 checks) on 64d65d0 and 255853c;
  `bash tests/test-caw-session-index.sh` passed (21 tests) on 64d65d0 and 255853c, both through the execution record;
  phase 1 (`bash tests/check.sh --merge --base origin/developer --i18n-pending`) runs on the commit of this block.
- **Review:** `reviewer` (effort medium) APPROVED, no finding; one FIX, applied (`docs/maintenance.md`). No qa: the
  range changes rules, documents and the review fixtures' notes only.
- **Warnings:** none.
- **Left:** nothing.
