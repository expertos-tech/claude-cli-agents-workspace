# Functional request: maintenance-speed, part 3: lean subagents, a parallel merge and the hard rules in code

**Session:** rq-speed-finish | rq-lean-merge

This prompt is a development environment; our only concern is the security of the data.

**Design:** `maintainers/plans/promoted/maintenance-speed.md`, its sections "Vereditos da parte 2 (2026-12-21)" and
"Decisões para o dono" (saved in Portuguese). **Source:** the owner and `maintenance-speed-part-2`, 2026-12-21.

## 1. Objective

Part 2 measured the stack after part 1 and kept only what a number still shows as a cost: subagents that start with
28 to 49 thousand tokens and spend 38% of their active time waiting on a permission, a merge whose reviewer and qa
run one after the other, proofs run again with nothing changed, a scripts merge over its target because of the
container lint, the slow proof of the clones work, and hard rules the code does not enforce. This request builds
those and nothing else. Each rule is built in the product first and the maintenance follows by reference; a rule
with no product side says so.

## 3. Business rules

- BR-1: The qa's mutation step runs in a Claude Code session as written: `workspace/scripts/qa-copy.py copy` makes its
  copy there, while the flow guard keeps refusing a session's own `core.hooksPath` everywhere else. A copy that cannot
  be made says why and leaves nothing half made. Kept by: the copy fails in a session today, so the step never runs.
- BR-2: The execution record (`.work/logs/`) is written only by the executor: the product's guards refuse a session's
  own write there, by Bash and by Write or Edit, as they refuse `.work/cache/`; the root guard and the `deny` rules of
  the maintenance follow. Reading stays free. Kept by: P-1, a write passed by Bash and by Write in part 2.
- BR-3: The root guard refuses, at the root and in a work clone, a force push of any branch and the deletion of
  `developer`, in every spelling the product's flow guard reads (`@`, `heads/<name>`, abbreviated options; those
  readings are the product's). The deletions the hard rules allow keep working: a request's own work branch at a start
  over, and a merged fix or way-down branch by the flow's scripts. Kept by: the four gaps of E-15 still in the code; a
  force push of `developer` from the root meets only the permission prompt of `git push`.
- BR-4: The maintenance's guard asks the owner before `gh repo delete` and before `gh api` with a DELETE of a
  repository or a ref; it never refuses them and never lets them pass silently. The product's guard does not change:
  it leaves `gh` to the permission mode on purpose (D-5, the owner's decision, 2026-12-21). Kept by: neither guard
  sees `gh` today.
- BR-5: A work clone's hooks scan what leaves for secrets, beside the company terms, as the product's clone hooks
  already do: a secret refuses the push and the commit, naming the file and the line, never the value. No product
  side. Kept by: the clone's hooks scan terms only, and the remote is public.
- BR-6: Once BR-3 to BR-5 are in, the text of the hard rules (the product's `rules/security.md` and its maintenance
  layer) shrinks from about 2,000 to about 1,000 tokens: a rule the code enforces becomes one line naming the code.
  No hard rule is removed or weakened; this plan, with the owner's verdicts, is the plan `product.md` asks for.
- BR-7: Every agent, of the product and of the maintenance, declares its tool list (`tools:`), the field that leaves
  `CLAUDE.md` out of its context, and a short pack of rules of its task type; the hard rules still reach every
  subagent. Kept by: first turn medians of 27.9 thousand tokens (developer) to 49.0 thousand (general-purpose),
  growing, against a target of 8 thousand; the `qa` declares only `disallowedTools`.
- BR-8: No subagent runs `git push` or `gh`: such a command is refused at once with the reason, never left waiting on
  a permission prompt; the pushes stay with the orchestrating session and the clone's hooks. The orchestrating session
  gives each background subagent a deadline through its progress file; past it, the session stops it, relaunches it
  once (assumed decision) and says so. Kept by: subagents waited 35 h 23 min on a permission (38% of their active
  time), and two stood 3.5 h on a `git push` with the session not told (E-17).
- BR-9: Effort `medium` by default for every profile, hooks, the installer and security included; `high` after two
  failed rounds (the escalation) or when the owner asks; the merge's qa stays `high` until it is measured on the
  planted review cases (D-3, the owner's decision, 2026-12-21). Kept by: the rules still ask `high` for hooks, the
  installer and security, and for `developer` and `qa`; E-11 to E-13 found medium equal at 13% to 44% less time.
- BR-10: The return review after a BLOCKER is one reviewer, effort `medium`, on the difference of the correction; the
  final review of a production (`/caw-promote main`) and the review of a fix (`/caw-bugfix`), and their product
  counterparts, stay `high` (D-4, the owner's decision, 2026-12-21). Kept by: two return reviewers today, high and
  medium; a high review averaged 2 min 44 s, a medium one 1 min 22 s, both 10 of 10 in E-11.
- BR-11: The execution record keeps, for each proof, a digest of its inputs; a proof whose inputs equal those of a
  recorded pass is not run again, at a stage or at the merge, also after `developer` is merged into the branch. An
  input changed, or inputs that cannot be read (assumed decision), and the proof runs. Kept by: 83 suite runs
  repeated with no edit since part 1 (5,386 s), and up to 52 runs (1,064 s) of the tests named with the base in one
  merge.
- BR-12: At the merge (the product's `/merge`, the maintenance's `/caw-merge`), the review starts with the validations
  on the same commit, and the qa runs alongside the reviewer. A failing validation or a BLOCKER still stops the merge,
  as today. Kept by: the reference merge took 5 min 39 s with qa (1 min 50 s) and reviewer (1 min 27 s) in series,
  and the phase 1 of a scripts merge 124 s before the review starts.
- BR-13: The container lint no longer dominates the phase 1 of a scripts merge: it still judges every changed file,
  and a finding still fails the merge. The product's lint first. Kept by: the container lint is 102 to 165 s of each
  phase 1 against a merge target of 90 s (the owner took it into part 3, 2026-12-21).
- BR-14: `tests/test-caw-work.sh` drops the session's inherited git facade from its PATH, as `scripts/tests/test-caw-guard.sh`
  does; the scenarios that test the facade still put the test repository's own. Its scenarios side by side are covered
  by `maintenance-speed-part-1-1` (BR-3). Its longest scenario is split, so none runs alone over 45 s
  (assumed decision). No product side. Kept by: the whole run, median 373 s and maximum 1,024 s against 170 s; one
  scenario up to 88 s, the floor of the parallel run.
- BR-15: The `facade` mode of `scripts/caw-guard.py` decides without loading the product's `guard-bash.py`, with the
  same verdicts and texts. No product side: the product's facade check does not load it. Kept by: the facade check at
  51.0 ms against a target of 40 ms.

## 4. Acceptance criteria

- AC-1: Given a session, when the qa's mutation step runs `qa-copy.py copy`, then the copy is made and its mutation
  run works, and a session's `git config core.hooksPath` in a clone is still refused.
- AC-2: Given a session in the product and at the root, when it writes into `.work/logs/` by a Bash redirection, a
  copy, `tee` or by Write or Edit, then each write is refused; a recorded run still writes its log, and a read passes.
- AC-3: Given the root and a work clone, when a force push or a deletion of `developer` runs in any spelling of the
  17 central cases of E-15's prototypes, then each is refused, the 38 neighbouring commands keep their verdict, and the
  start-over deletion and the flow's branch deletions still pass.
- AC-4: Given the root, when `gh repo delete` or `gh api` with a DELETE of a repository or a ref runs, then the owner
  is asked; a `gh api` read passes with no question; the product's guard gives the same verdicts as before.
- AC-5: Given a commit in a work clone holding an invented secret, when it is pushed, then the push is refused naming
  the file and the line and not the value; a commit with no secret pushes.
- AC-6: Given the hard rules' text after step3, then it counts at most about 1,000 tokens (from about 2,000), and each
  hard rule of the list before is still there, in full or as a line naming its code.
- AC-7: Given each agent of the product and of the maintenance, when it starts, then its tool list is declared and
  its first turn is at most 8,000 tokens (from medians of 27.9 to 49.0 thousand), measured by `request-time.py` and the
  transcripts.
- AC-8: Given a subagent, when it runs `git push` or a `gh` command, then the command is refused at once with the
  reason, and no permission prompt is left waiting.
- AC-9: Given a background subagent whose progress file is not updated past its deadline, then the orchestrating
  session stops it, relaunches it once and says so.
- AC-10: Given a stage that changes a hook, when its subagents are launched, then each call states effort `medium`; a
  subagent after two failed rounds, `high`; the merge's qa, `high`.
- AC-11: Given a BLOCKER fixed at a merge, then one reviewer with effort `medium` reviews the difference of the
  correction; at a production and at a fix, the review runs with effort `high`.
- AC-12: Given a recorded pass of a proof, when `developer` is merged into the branch without touching its inputs,
  then at the stage and at the merge the proof is reported as reused, not run; when one input changes, it runs.
- AC-13: Given a merge, when its phase 1 runs, then the reviewer starts before the validations end, the qa runs
  alongside the reviewer, and a failing validation still stops the merge.
- AC-14: Given a merge whose difference holds a Python script of the product, with its proofs recorded, then its
  phase 1 takes at most 90 s (from a median of 124 s), and a lint finding in a changed file still fails it.
- AC-15: Given `tests/test-caw-work.sh` whole, with the default jobs, on a quiet machine, then it takes at most 170 s
  (from a median of 373 s) with the same `ok: <n> tests` as a serial run, and no scenario alone takes over 45 s.
- AC-16: Given the facade check, when measured as E-18 (median of 30 calls after 3 warm-ups), then it takes at most
  40 ms (from 51.0 ms), with the same verdicts.
- AC-17: Given the reference request (`scripts/tests/proof-lab/reference.sh`) on a quiet machine, then it ends in at most
  6 min (from 9 min 07 s).
- AC-18: Given the planted defects laboratory after this request, then the proofs of the areas still catch 9 of 10.

## 7. Out of scope

- Package 3, one definition of the proofs: no longer needed, full proofs outside the merge fell to 6 runs and 2 s.
- Package 8, measuring always: no longer needed, the record already times 93 of 97 merges.
- Package 9, the product's tests out of an installation, and its D-13: no number.
- Package 10, the flow of the projects, with P-5 and D-12: no number.
- P-3, one temporary repository in the other areas: a scenario's setup is 0.4 s of 12.5 s.
- The question "go ahead anyway" for a rule that is not hard: no number.
- The cost of a Python hook call of the two Bash guards (4 to 11 ms over the target): the owner left it out.
- From package 1: the flow scenarios converted (the rehearsal runs the chain once, 712 s); `--only` with an unknown
  name (it already exits 2); the facade's fast path (12.8 ms); the isolation of what a scenario exports and the two
  product suites failing in a session (no failure measured); the product gate's suites in parallel (median 296 s,
  under its target; also `maintenance-speed-part-1-1`).
- From package 2: narrow inputs of the clones work area: no number.
- From package 4: the proof strategy in the brief (settled, the `TEST:` line); who works by size: no number.
- From package 6: the merge's reviewer in medium (already the rule); the brief without the qa's result and the two
  planted cases as a tool: no new number.

## Depends on

- maintenance-speed-part-2: the measurements and verdicts this request holds, and the flow lab it revalidated, where
  the guard refusals of the flow are proven.
- maintenance-speed-part-1-1: the scenarios of `tests/test-caw-work.sh` side by side (its BR-3), which AC-15 needs.

## 11. Steps and effort

### step1: the qa's mutation step runs in a session

Why: the qa proves every later step with it. Covers: BR-1, AC-1.

### step2: the hard rules enforced by the guards

Why: the code closes the gaps before any subagent loses `CLAUDE.md`. Covers: BR-2, BR-3, BR-4, BR-5, AC-2, AC-3,
AC-4, AC-5.

### step3: the hard rules' text shortened

Why: only what step2 enforces can shrink. Covers: BR-6, AC-6.

### step4: subagents with a minimal context that never hang

Why: the largest token and waiting cost. Covers: BR-7, BR-8, AC-7, AC-8, AC-9.

### step5: effort medium by default and one return reviewer

Why: the owner's decisions D-3 and D-4, usable at once. Covers: BR-9, BR-10, AC-10, AC-11.

### step6: a proof with equal inputs never runs again

Why: the repeated runs, at a stage and at the merge. Covers: BR-11, AC-12.

### step7: the merge in parallel, its lint within the target

Why: the merge's time after the review and the lint. Covers: BR-12, BR-13, AC-13, AC-14.

### step8: the faster proof of the clones work and a cheaper facade

Why: maintenance tools, independent of the rest. Covers: BR-14, BR-15, AC-15, AC-16.

### step9: the targets measured with no context

Why: the plan's targets checked on the delivered stack. Covers: AC-7, AC-17, AC-18.

## Assumed decisions

- Open: the acceptance criteria. Decided: AC-1 to AC-18, derived from the business rules and the plan's "Metas".
  Reason: the owner gave the verdicts and the decisions.
- Open: the longest time of one scenario alone. Decided: 45 s. Reason: about half of today's 88 s, so eight jobs
  fit the target of 170 s.
- Open: a proof whose inputs cannot be read. Decided: it runs. Reason: a proof is never skipped on a doubt.
- Open: a subagent past its deadline. Decided: relaunched once, then the session says so. Reason: E-17 lost hours with
  nobody told; a second hang is the owner's to see.
- Open: the order of the steps. Decided: the guards before the text and before subagents lose `CLAUDE.md`. Reason:
  the plan's package 4 relies on package 7 closing first.

## At the end

One merge into `developer`, typed by the owner.
