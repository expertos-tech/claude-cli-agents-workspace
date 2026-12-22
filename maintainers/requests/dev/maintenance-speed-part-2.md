# Functional request: maintenance-speed, part 2 of 2: the measurements again on the fixed stack, and a part 3 only if they ask for one

**Session:** rq-measure-again | rq-speed-check

This prompt is a development environment; our only concern is the security of the data.

**Design:** `maintainers/plans/promoted/maintenance-speed.md`, "Parte 2" (saved in Portuguese). **Source:**
the owner, 2026-12-07. **Where it runs:** a new work clone from `developer`, in its own session, only after
`maintenance-speed-part-1.md` is on `developer`; it changes `maintainers/`, and `workspace/` and `tests/` only where
the git-flow revalidation of its steps 2 to 6 needs it (the owner, 2026-12-14).

## 1. Objective

Part 1 changed where the proofs run and turned the bytecode cache on. The other packages of the plan (faster proof
tools, the product's tests out of an installation, the flow of the projects, one definition of the proofs,
subagents, effort, the review, the gaps of the root guard, the continuous measurement) were sized on numbers of the
stack before that fix, and several of those numbers no longer hold. This request measures the same things again on
the fixed stack, evaluates package by package whether a correction is still needed, and writes the request of a
part 3 itself only if one is.

## 3. Business rules

- BR-0: Before any measurement, it writes the request `maintainers/requests/to-do/git-flow-revalidation.md`, `ready`, in
  the request format, recorded in the index in `to-do` (`bash tests/caw-work.sh index add request git-flow-revalidation
  ready=true ...`) ahead of every other pending request by the index's order (round, priority, `after`: first in `index
  next --all`), with the request of part 3 recorded `after` it, `required`; its steps run in this request, step2 to
  step6, in this work branch (the owner, 2026-12-14), and the measurements wait until they are done. That request reads
  what the git flow built (the requests `maintainers/requests/dev/git-flow.md` and
  `maintainers/requests/dev/git-flow-2.md` with their business rules, acceptance criteria and Execution blocks,
  `maintainers/plans/promoted/git-flow.md`, and the owner's Claude Code session transcripts of that work in the user's
  Claude Code projects folder, with the repository's prompt history: what was done and validated counts, not only what
  was asked; what it reads there stays in `.work/`, only the general behaviour reaches the request) and revalidates the
  whole git flow with the scripts and the process of part 1: every behaviour the first implementation validated (each
  promotion, production, fix, way down, adoption, refusal and lock its acceptance criteria name) proven again in the one
  temporary repository of `tests/flow-lab.sh`, step by step, never by scenarios that build a repository each. A
  behaviour that no longer holds is fixed in that request, with its proof in the rehearsal. Source: the owner,
  2026-12-07 ("garantir que o que foi validado na primeira implementação continua funcionando usando os novos scripts e
  novo processo"). The review of part 1 found these behaviours, proven before by scenarios or by hand, that its
  rehearsal does not cover yet, each to be proven there: a protected `qa` or `main` taking the pull-request route, for a
  promotion and a fix; a publication that is atomic or nothing; a promotion of the maintenance alone (only `vm` tags,
  independent rc counters) and a production with a product change only; the document-standard refusals of a production
  (a broken link, an orphan document, a Markdown finding: `main` not moved); a proof not reused across production
  cycles; a way down or a fix refused when the lower branch moved meanwhile, and the commit lock of a way-down clone;
  the moves of the requests on the index (to `dev` at `/caw-merge` by `bash tests/caw-work.sh merged`, to `qa` and
  `main` inside the version commit of `/caw-promote`, none by `/caw-bugfix`), and a rerun of the cycle close doing
  nothing; `install.sh` choosing a `vX` tag over a `vmX` tag. The real maintenance flow has never run on this
  repository's remote (no `qa`, no `vm` or rc tag): the note of `git.md` that says so stays until this request has run.
- BR-1: It measures and evaluates; it builds nothing. No rule, skill, agent or script changes here: what it
  delivers is the request of BR-0, the numbers, the evaluation written into the plan, and the request of part 3 when
  one is needed. The one exception is the revalidation of step2 to step6, which adds its steps to the flow rehearsal
  and fixes what no longer holds, as `git-flow-revalidation.md` says (the owner, 2026-12-14).
- BR-2: The measurements run on `developer` with part 1, each by the command of its row in the plan ("O que foi
  medido", "Metas"), with the instruments the investigation left (`tests/proof-lab/`, `request-time.py`, the
  execution record), so each number compares with the one before: the reference request end to end (one run, about
  US$ 4 of model use); the proof of a merge of a rules-only change and of a scripts change; the proof after a line
  written at the merge; a promotion to `qa`, a production, a fix and a way down in the flow rehearsal, with what
  each ran; one hook call and one git facade call with the cache; the planted defects judged by the proofs of their
  areas; the time of the proofs of each area when a request calls them; the first turn of a subagent; and, read
  only, the real merges that entered `developer` after part 1.
- BR-3: Each number is written into the plan beside the number before and its target: met or not, and by how much.
  The raw data stays in the git-ignored folder; a finding that names a company, a customer, a person or a project
  never reaches the repository.
- BR-4: Each candidate package of the plan's "Parte 2" gets one verdict: still needed, no longer needed, or changed,
  with the number that says so. A package is kept only for a cost a measurement still shows (time, tokens, a
  failure), never on an opinion.
- BR-5: What part 1 left is evaluated the same way: a regression found in use, a proof asked with no need, an area
  missing from the areas file, a guard decision that changed.
- BR-6: Something still needed: this request writes `maintainers/requests/to-do/maintenance-speed-part-3.md`,
  `ready`, in the request format, holding only what the verdicts kept, recorded in the index in `to-do`
  (`bash tests/caw-work.sh index add request maintenance-speed-part-3 ready=true ...`). The decisions of the plan
  that have no best alternative (D-3, D-4, D-5, D-12, D-13) are asked to the owner before it is written, all in one
  message, each with the new evidence, and only those of a package that was kept.
- BR-7: Nothing still needed: no part 3 is written, and the plan is archived in the index (`/caw-archive`), the
  date in its history.
- BR-8: A defect of part 1 that keeps the repository from being used (a merge refused with no reason, a publication
  that cannot complete) is not left for part 3: it is reported to the owner at once, with what reproduces it, as a
  fix of its own.

## 4. Acceptance criteria

- AC-1: Given `maintenance-speed-part-1.md` is not on `developer`, when this request is asked to run, then it does
  not start and says why.
- AC-1a: Given this request starts, when its first step ends, then `git-flow-revalidation.md` exists, `ready`, first
  among the pending requests of the index (`index next --all`), with one acceptance criterion per behaviour the git-flow
  requests validated, each proven in the flow rehearsal; and no measurement runs before step2 to step6 are done.
- AC-2: Given the measurements are done, when the plan is read, then every target row of part 1 holds the number
  measured after, by the same command as the number before, and says whether the target was met.
- AC-3: Given the evaluation is done, when the plan is read, then each candidate package and each item of BR-5 has
  its verdict and the number behind it.
- AC-4: Given at least one verdict "still needed", when the request ends, then `maintenance-speed-part-3.md` exists,
  `ready`, recorded in the index in `to-do`, covers exactly the kept packages, and each owner's decision it depends
  on is answered in it.
- AC-5: Given no verdict "still needed", when the request ends, then no part 3 exists and the plan is
  archived in the index (`/caw-archive`: from `plans/promoted/` to `archive/plans/`).
- AC-6: Given the work of this request, when its difference from `developer` is listed, then it holds only files of
  `maintainers/`, and of `workspace/` and `tests/` changed by step2 to step6.

## Premises of the measurement

- P-1: The execution record in `.work/logs/` is not yet protected from the session's own writes (the guards, the
  `deny` rules); it is settled before a measurement relies on it (W-7 of part 1).
- P-2: The measurements of part 1's AC-2, AC-9 and AC-14 were not taken in part 1; they are taken here (W-11).
- P-3: The proof strategy "one temporary repository, step by step, no repository per scenario" is written only for
  git and the flow (`.claude/rules/git.md` "Proofs", `workspace/rules/git.md` "Testing git"); a measurement decides
  whether it extends to the other areas.
- P-4: The subagent brief template does not carry the proof strategy of a session (the tests of its difference, the
  lab, no full suites); until it does, each brief states it.
- P-5: The product's own per-project proof mechanism (plan decision D-12, a person's own tests in `custom/`) is not
  built; part 1 built only the maintenance's areas map (`tests/proofs.json`).
- P-6: `tests/proofs.py` needs git 2.31 or later (`git log --diff-merges=off`); before 2.38
  (`git merge-tree --write-tree`) it judges a merge commit by every path that differs from its first parent.
- P-7: The `Product` summary lines that `/caw-merge` writes are still counted as a minor by `/caw-promote qa`.

## 7. Out of scope

- Building any candidate package, or changing what part 1 built.
- New instruments: the ones the investigation left are used as they are.

## Depends on

- maintenance-speed-part-1: the fixed stack it measures (the proofs where the change is made, the bytecode cache, the
  instruments and the areas map `tests/proofs.json`), and the numbers before of its plan.

## 11. Steps and effort

### step1: the request git-flow-revalidation.md

Why: what the first implementation of the git flow validated must be read in full. Covers BR-0 and AC-1a: the request
`git-flow-revalidation.md` (BR-0), from the git-flow requests and plan; its steps run in this request, step2 to step6
(the owner, 2026-12-14).

### step2: the revalidation, merge, branch types and locks

Why: the protections of the flow come first; every later step relies on them. Covers BR-0: the step1 of
`git-flow-revalidation.md` (its AC-1 to AC-6 and AC-40), run in this work branch. The specification of step2 to
step6 is `maintainers/archive/dropped/git-flow-revalidation.md`: dropped from the queue because it runs here.

### step3: the revalidation, candidates and production

Why: the chain of `qa` and `main` of this repository. Covers BR-0: the step2 of `git-flow-revalidation.md` (its AC-7
to AC-21, AC-35 and AC-41), run in this work branch.

### step4: the revalidation, fixes, ways down, resumption and the index

Why: what moves `qa` and `main` outside a promotion, and what must be safe to run again. Covers BR-0: the step3 of
`git-flow-revalidation.md` (its AC-22 to AC-28, AC-26 but the adoption), run in this work branch.

### step5: the revalidation, projects of an installed workspace, adoption and install

Why: the product's side, with invented projects in the lab. Covers BR-0: the step4 of `git-flow-revalidation.md` (its
AC-26 for the adoption, AC-29 to AC-34 and AC-36 to AC-39), run in this work branch.

### step6: the revalidation proven with no context

Why: an independent check that every criterion of `git-flow-revalidation.md` holds. Covers BR-0: its step5 (its AC-1
to AC-41), run in this work branch.

### step7: the measurements on the fixed stack

Why: the same commands, run again. Covers BR-2, BR-3, BR-8, the premises and AC-2: each measurement beside its number
before. The git flow was revalidated in this work branch, in step2 to step6, as `git-flow-revalidation.md` says:
measure on it here; nothing waits for `developer`.

### step8: the verdicts and the owner's decisions

Why: it decides what is still built. Covers BR-4, BR-5, the questions of BR-6 and AC-3: the verdict of each candidate
package and of what part 1 left; the decisions asked to the owner.

### step9: the request of part 3, or the plan closed

Why: a clear scope. Covers BR-6, BR-7, AC-4, AC-5 and AC-6: the request of part 3, or the plan closed.

The subagents of each step run with the step's effort, passed in the call.

## Assumed decisions

- Open: how many runs of the reference request. Decided: one, on a quiet machine. Reason: each run costs about
  US$ 4, and the number before is also one run.
- Open: the acceptance criteria. Decided: AC-1 to AC-6, derived from the BRs. Reason: the owner gave the rules.

## At the end

One merge into `developer`, typed by the owner, with the plan updated and, when one was written, the request of
part 3.

---

## Stopped — step1 — 2026-12-14

- Built: the request `git-flow-revalidation` (`maintainers/requests/to-do/git-flow-revalidation.md`, system size: 10
  business rules, 41 acceptance criteria, each naming its source in a `From:` line, every acceptance criterion of
  `git-flow` and `git-flow-2` carried or named out of scope; 5 steps), recorded in the index `ready`, round 0,
  criticality and priority high, target `both`, first of `index next --all`; this request `after` it, `required`,
  with its "Depends on" line; this request converted to the format of the index (steps, type, target, keywords).
- Commits: fe3d5f6 docs(requests): maintenance-speed-part-2 in the format of the index; d26b595 docs(requests):
  git-flow-revalidation, the git flow proven again in the flow lab, first of the index; deb6453 and a50c00c, the
  fixes of the review's findings; 2cc25fb, the fixes of the return review; branch docs/maintenance-speed-part-2.
- Decisions: the owner chose to write `git-flow-revalidation` in this work branch, not in a clone of its own, knowing
  it reaches `developer` only with this request's merge after its last step; the target of both requests is `both`,
  with no rules specific to the maintenance (the owner); the open question of its AC-31 answered from the current
  code (`workspace/scripts/flow-promote.py` fills an empty `Unreleased` of a project from the commit subjects).
- Pending: step2 measures only once `git-flow-revalidation` is on `developer` and delivered (its `required` after);
  with the owner's choice above, that needs a way for it to reach `developer` before this request's last step, the
  owner's to decide when step2 starts. The request of part 3, when step4 writes it, is recorded `after`
  `git-flow-revalidation`, `required` (BR-0).
- Warnings: none.
- Review: REJECTED (one BLOCKER: validated behaviours with no criterion), fixed in deb6453; the focused return
  review REJECTED again (four BLOCKERs of the same class), fixed in a50c00c by changing approach (a source per
  criterion, the coverage checked by a script); the second return review APPROVED, focused and light, with six FIX
  applied in 2cc25fb.
- Tests: the Markdown lint of both request files (`workspace/scripts/validate.sh --only markdown`), `index.py check`
  and `request-format.py`, all passing.
- Next step must know: no measurement ran; the instruments and the commands are those of the plan
  `maintenance-speed` ("O que foi medido", "Metas"); premises P-1 to P-7 of this request hold before measuring.

## Stopped — step2 — 2026-12-14

- Built: the first step of the flow rehearsal, `locks` (`tests/flow-lab.sh`), proving `git-flow-revalidation` AC-1
  to AC-6 in the one lab: the merge as `/caw-merge` phase 2 does it (now the form of every merge of the chain: the
  work branch leaves the remote by `tests/caw-work.sh close`, only `developer` moves); each branch type with its base
  and destination from `git-flow.py`; the open, commit, repository and merge locks; the fix route of `merged`; the
  moves refused in a session (facade, the real git through the hooks, a subprocess, the root guard) and run outside
  one; the old human release refused in every form, no message suggesting it (E-4, option 2); the hooks back at a
  reopen. The step ends back at its own point, so the rest of the chain starts as before.
- AC-40: the old flow forms remain only in the decision records, the tests that refuse them and the adoption's
  reading of old QA names. The owner decided to fix in this step the consumers that copied the table: `git-flow.py`
  gained the read-only `destination` command and `destination`, `fix_destinations`, `chain`; `tests/lib/flow.sh`,
  `workspace/scripts/lib/flow-bugfix.sh`, `flow-bugfix.py`, `flow-migration.py` and `flow-production.py` read them,
  with the same results. Left as they are, with the reason: `aiwp-cmds.sh` `protected_re` (the floor that holds with
  no python), `aiwp-project-state.sh` (a read-only shell report), `tests/proof-lab/defects.py` `BASES` (comparison
  bases), the `qa`/`main` of `index.py` and `session-title.py` (statuses and order arguments).
- Commits: a4a5e63 refactor(scripts): the fix destinations and the permanent chain read from git-flow.json; f5d2ece
  test(tests): the flow lab proves the merge, the branch types and the locks; 66815cd test(tests): the flow lab checks
  each branch type's destination too; branch docs/maintenance-speed-part-2.
- Decisions: the owner, AC-40: "fix in step2" (over BR-10, no behaviour had failed).
- Pending: none. The translations in `i18n/` that describe the old flow are pending translations, refreshed at
  `/caw-promote qa`.
- Warnings: none.
- Review: the qa (no context, effort high) proved AC-1 to AC-6 and AC-40, one FIX applied in 66815cd; the reviewer
  APPROVED with no finding.
- Tests: unittest test_git_flow, test_flow_bugfix, test_flow_migration, test_flow_production, test_guard_flow;
  test-git-flow.sh `--group bugfix` and `--group production`; `flow-lab.sh rehearse --from locks` (656 checks, all
  six steps, no suite); shellcheck of the changed shell files: all passing.
- Next step must know: `locks` is the first step of `STEPS`; `merge_work` closes the work clone and opens the next
  at each merge (the clone path changes: always ask `work_clone`); `rehearse --from <step>` reuses the lab of this
  work (`bash tests/flow-lab.sh close 2026-12-14-maintenance-speed-part-2` removes it). step3 adds the candidates and
  production behaviours (AC-7 to AC-21, AC-35, AC-41) to the existing steps `candidate`, `second`, `production`.

## Stopped — step3 — 2026-12-14

- Built: the steps `candidate`, `second` and `production` of the flow rehearsal (`tests/flow-lab.sh`) prove
  `git-flow-revalidation` AC-7 to AC-14, AC-16, AC-18 to AC-21, AC-35 and AC-41, and AC-15 in the maintenance's form.
  Each case that would change the chain's later state runs from a point of its own (`mark`) and goes back to it
  (`back_to`), so `fix-qa` and `fix-main` run as before. Helpers of the lab: a pre-receive hook of its remote
  (`remote_hook record|protect|off`, `pushes`), a gh stand-in (`gh_stub`), `merge_on_server`, `server_commit`,
  `protected_publish`, `one_cycle` (a whole cycle of the maintenance alone, then of the product alone),
  `close_way_down`. One change of the flow: `proof_run` (`tests/lib/flow.sh`) names the route of a finding of a
  promotion (AC-41), the only criterion the scripts did not meet.
- Commits: 494829f fix(tests): a failing proof of a promotion names the route of its finding; d1eec1d test(tests): the
  flow lab proves the candidates and the production again; 96a95e2 test(tests): the flow lab asserts each document
  finding, the later merge and the protected fix of main; branch docs/maintenance-speed-part-2.
- Decisions: the owner, AC-15 and AC-17: here AC-15 is the maintenance's refusal of a main ahead of the candidate
  (git-flow BR-31, its last sentence); the join by trees of the product's projects and all of AC-17 (a dependent
  repository's proof across production cycles, `--untested`) go to step5, with its invented projects. AC-21 covers the
  production into main and the fixes of qa and main: the maintenance's and the product's promote qa push developer and
  qa together and have no pull-request route (BR-10: no new flow capability).
- Pending: step5 proves the join of AC-15 and AC-17. A protected way down into qa is left for step4 (fixes and ways
  down).
- Warnings: none.
- Review: the qa (no context, effort medium) found one BLOCKER (the orphan document of AC-16 not asserted) and three
  FIX (AC-15 "nothing moves" checked after `back`; a protected fix of main; AC-10 proven only weakly), all applied in
  96a95e2 (the deleted linked page of "a broken link to it" added too); the reviewer APPROVED with no finding.
- Tests: `flow-lab.sh rehearse --from candidate` (candidate and second), then `--from second` and `--from production`
  after the fixes (the last: production, fix-qa, fix-main, 497 checks, no suite); `test-caw-work.sh --only
  test_promote_main_and_the_cycle_close`; shellcheck of both files: all passing.
- Next step must know: `STEPS` is unchanged (`locks candidate second production fix-qa fix-main`); the off-chain points
  of production are `production-nothing`, `production-maintenance-qa`, `production-main-ahead`, `production-qa-later`,
  `production-documents`, `production-publish`, `production-closed`; `publish_fix <dest> "" protected` runs the
  pull-request route of a fix; back never restores the remote's hooks, so a case turns `remote_hook off` and
  `AIWP_GH=false` before going back. step4 adds AC-22 to AC-28 (AC-26 but the adoption) to `second`, `fix-qa`,
  `fix-main`.

## Stopped — step4 — 2026-12-14

- Built: the steps `second`, `production`, `fix-qa` and `fix-main` of the flow rehearsal (`tests/flow-lab.sh`) prove
  `git-flow-revalidation` AC-22 to AC-28 (AC-26 but the adoption). AC-28: a request of the lab, `flow-lab-request`,
  recorded in a work, started at the root (its transition commit, `doing`), moved to `dev` by `merged` at its merge,
  to `qa` and `main` inside the version commits (the rename and the index checked in each), none by the fixes.
  AC-24: the fix of qa refused when qa moved after it opened; the way down into developer of the fix of main refused
  when developer moved; nothing moved. AC-25: the commit lock of that way-down clone refuses a commit on another branch
  and on a detached HEAD (read as the lock of its own branch and base: an adaptation committed on its own branch is the
  way down itself). AC-22, AC-23: each way down carries only the fix (every commit but a merge in the fix's range or a
  `chore(migration)` record), no version of the changelogs or `workspace/VERSION` goes back, the fix is done only after
  its last step. AC-26: a state no step matches (a product candidate tagged outside the newest candidate) stops
  `promote main`; the production and the fix of qa published again from their point (the same commit and tags) and run
  once more after they ended (nothing changed); the cycle close run again from its point (the same tags, branches,
  trees and number of commits). AC-27: the closing check of the cycle close names a file not committed at the root and
  a commit the root's developer lacks; the product's `flow_close_check` names a commit left off the remote. No flow
  script changed: every behaviour held.
- Commits: 6b8c22b test(tests): the flow lab proves the fixes, the ways down, the resumption and the moves of the
  index again; 5c95aae test(tests): the flow lab proves a commit off the remote, the move inside the version commit
  and a rerun once ended; branch docs/maintenance-speed-part-2.
- Decisions: none of the owner in this step.
- Pending: none.
- Warnings: none. The review's one warning (case 1, a fix run again once it ended is refused naming `push <work>`,
  whose route the lab does not follow) was resolved from the code: the refusal comes before anything moves, and the
  route, followed, pushes the fix branch back and publishes the same refs and tags again, so nothing is made twice.
- Review: the qa (no context, effort medium) found one BLOCKER (AC-27, a commit off the remote, not proven) and three
  FIX (the way-down probe must have run; a rerun once ended; the request's move inside the version commit), all
  applied in 5c95aae; the reviewer (effort medium) APPROVED_WITH_WARNINGS, the warning resolved above.
- Tests: `flow-lab.sh rehearse --from second` (second, production, fix-qa, fix-main: 787 checks, no suite); the
  shellcheck of `tests/flow-lab.sh` (`validate.sh --only shell` on a copy under `workspace/tmp/`): all passing.
- Next step must know: `STEPS` is unchanged; new points `second` adds none on the chain, `production` adds
  `production-no-step`, `production-close`, `production-pending`, and the way down of the fix of main marks
  `fix-main-down`. `REQ` (`flow-lab-request`) is in `main` on every branch after `production`; `lab_request`,
  `req_is`, `req_moved` and `DOWN_PROBE` are there for step5. step5 adds the projects of an installed workspace, the
  adoption and its AC-26, the install (AC-26 for the adoption, AC-29 to AC-34, AC-36 to AC-39), and AC-15 and AC-17 left
  by step3.

## Stopped — step5 — 2026-12-14

- Built: the rehearsal step `projects` (`tests/flow-lab.sh`, last of `STEPS`), the product's side of
  `git-flow-revalidation` AC-15 (the join), AC-17, AC-26 for the adoption, AC-29 to AC-34 and AC-36 to AC-39: an
  installed workspace in the lab (`ws/`: a copy of the lab root's `workspace/` with stand-ins for `validate.sh`, docker
  and the secret scan; `custom/` and the invented repositories `billing-sdk` (a library), `acme` (a root repository
  holding `acme/billing-api` and `acme/billing-web`), `acme-tools/billing-cli` (a plain folder) and `billing-reports`,
  each with a bare remote in `ws-remotes/`), kept by `mark` and `back` (a point marked before it existed removes it).
  It proves the listing, the promotion and the production of the projects by the graph, the suites of the difference,
  a failing suite among three, a proof not reused across production cycles, the fix of main in an application and its
  library with its ways down, the adoption (qa at the candidate published and at the tip of main, an interruption run
  again, a state no step matches), the POCs and tools as repositories of their own, and `install.sh` choosing `v0.3.2`
  over a `vm0.9.0` above it (HOME, the data folder and the link inside the lab).
- One product fix (BR-4): a first production's join of a main holding commits never homologated, with developer exactly
  at the old main and no later work, made the cycle close fast-forward developer, and those commits silently left its
  tree. Now the cycle close fast-forwards developer only when its tip is also in qa as it was; otherwise the close
  commit keeps its code, and a later promotion brings it to main whole (`workspace/scripts/lib/flow-cycle.sh`).
  The product's `workspace/CHANGELOG.md` gets its entry at `/caw-merge`.
- Commits: 0ee33f0 test(tests): the flow lab proves the projects of an installed workspace, their promotion, production
  and fix; fa97c76 fix(scripts): the cycle close keeps on developer the commits a first production's join holds without
  their code; 7a77d5b test(tests): the flow lab proves the join alone, the adoption, the POCs and tools, and the
  install's tag; branch docs/maintenance-speed-part-2.
- Decisions: the owner, 2026-12-14: the whole product side now in `tests/flow-lab.sh`, one step `projects` ("Tudo agora
  no lab"; the plan `flow-test-lab` may move it to a product lab later); the failing join fixed in this step
  ("Corrigir neste step").
- Pending: none.
- Warnings: none.
- Review: the qa (no context, effort medium; the product's table asks high for a step's qa) APPROVED with no finding,
  noting two weak proofs: AC-26, one interruption of the adoption exercised; AC-33, through `custom-repos.sh apply`; the
  reviewer (effort medium) APPROVED with no finding and showed both hold (the adoption has two steps, each covered;
  `init-repo.sh --type poc|tool` calls the same apply).
- Tests: `flow-lab.sh rehearse --from projects` (282 checks, no suite, no test installation), with a negative control
  (the join case fails with `flow-cycle.sh` as before); `test-git-flow.sh --group production` (13 tests, the callers of
  the cycle close); shellcheck of both shell files: all passing.
- Next step must know: `STEPS` is `locks candidate second production fix-qa fix-main projects`; the points of
  `projects` are `projects`, `projects-ws`, `projects-adopt` (off the chain), `projects-qa`, `projects-production`,
  `projects-bugfix`. step6 proves the whole of `git-flow-revalidation` (AC-1 to AC-41) with no context, from a fresh
  lab (`bash tests/flow-lab.sh close 2026-12-14-maintenance-speed-part-2` removes this one).

## Stopped — step6 — 2026-12-14

- Built: the independent check of `git-flow-revalidation` AC-1 to AC-41 by a qa with no context, by reading (the
  output of `execute-before-commit.sh` named nothing to test): every criterion traced to an assertion of
  `tests/flow-lab.sh` that a step of the chain runs (AC-40 by a search of the product and the maintenance); BR-1, BR-8,
  BR-9 and BR-10 hold; BR-6 holds once the proof of the flow area counts a run from a step (below). The two weak
  proofs it found made strong: AC-38, each listed repository with its versions; AC-17, the repository declared with no
  suite named on the line "never counted passed"; two shellcheck warnings (SC2319) of step5's code rewritten with the
  same assertions. `tests/proofs.json` and `.claude/rules/git.md` "Proofs": a run of the flow rehearsal from a step
  counts as the proof of the steps it runs, no stage needs a whole run; `--allow-suites` is still no proof.
- Commits: 4357c18 test(tests): the flow lab asserts the versions of the listing and the untested repo by name, with
  no shellcheck warning; a867d30 fix(tests): a flow rehearsal from a step counts as the proof of the steps it runs;
  86311d0 style(tests): the docstring of the real map's rows within 120 columns; branch docs/maintenance-speed-part-2.
- Decisions: the owner, 2026-12-14: the qa's BLOCKER (five rehearsal steps, `locks` to `fix-qa`, with their last
  recorded pass before the merge of developer 7b51913 and the lab's `mark`/`back` of 0ee33f0) closed with the evidence,
  no new run ("Fechar com a evidência": `mark_ws` returns at once with no `ws/` and `back_ws` on a point with no `ws`
  only removes and returns 0, the one path those steps take, run and passed in the recorded runs of `projects`; the
  guard code proven in its own request, and `fix-main` passed after that merge); the contradiction between the proof
  of the flow area and the rule that a partial run counts fixed in this work ("Corrigir nesta obra"), outside BR-1.
- Pending: the stages of `maintainers/requests/doing/bugfix-flow.md` (another work in `doing`) still say "the flow
  rehearsal, once whole"; that work aligns its own text.
- Warnings: W-1 (the proof of the flow area contradicting the rule of partial runs): fixed in a867d30.
- Review: the qa (no context, effort medium) traced AC-1 to AC-41, one BLOCKER (disputed, the owner's decision above),
  one WARNING (W-1), two FIX applied in 4357c18; the reviewer (effort medium) APPROVED, one FIX (a docstring over 120
  columns) applied in 86311d0.
- Tests: `flow-lab.sh rehearse --from projects` (281 checks, no suite); shellcheck of `tests/flow-lab.sh`;
  `test-proofs.py RealMap.test_real_map_rows`; the Markdown lint of `.claude/rules/git.md`; ruff of
  `tests/test-proofs.py`: all passing.
- Next step must know: step7 measures on this work branch with the instruments of the plan `maintenance-speed` ("O que
  foi medido", "Metas") and the premises P-1 to P-7 of this request; the lab of this work is still open
  (`bash tests/flow-lab.sh close 2026-12-14-maintenance-speed-part-2` removes it) and its partial runs now count as
  the proof of the flow area.

## Stopped — step7 — 2026-12-21

- Built: the measurements of BR-2 on the work branch, each written in the plan `maintenance-speed` beside its number
  before and its target ("Medições da parte 2 (2026-12-21)"), the raw data in the git-ignored
  `.work/notes/measure-2026-12-21/`. Part 1's targets met: a rules or docs merge (2.9 s median in real use), the proof
  after a line written at the merge (only the validations), no suite in a promotion, a fix or a way down, the planted
  defects (9 of 10). Not met: a scripts merge (124 s median in real use, the product's container lint 102 to 165 s of
  it; root scripts 4 to 9 s), a Python hook call from the second on (43.8 to 51.0 ms, over by 4 to 11 ms), the
  reference request (9 min 07 s, US$ 4.69, over by 3 min 07 s, 2.6 times faster than before). The candidate
  packages' targets where measurable; not measured: the test files of an installation, the review's planted problems.
- The merge of `developer` at the step start (1f0880b, bugfix-flow): five conflicts; `.claude/rules/git.md`,
  `tests/proofs.json` and the `--target` of `flow-bugfix.py` take developer's text alone (its newer proof rule
  covers step6's wording; its `version_kind` still refuses a bad target), `git-flow.py` and `tests/flow-lab.sh` keep
  both sides. The flow lab follows bugfix-flow (BR-2, BR-5 to BR-7, BR-10, BR-13, BR-14). A product defect the lab
  found (BR-8): after a fix of qa, `/promote main` left candidate sections of the cycle in main's changelog; fixed
  in `flow-version.py` `to_final` for both changelog forms (1f0880b, 2097263), with `workspace/rules/docs.md` aligned.
- Commits: 1f0880b Merge origin/developer into docs/maintenance-speed-part-2; 92118d0 docs(plans): the measurements
  of part 2; c715bd5 test(scripts): two fixes of qa above a grouped cycle (it also holds a plan wording, the qa's
  FIX 1); 2097263 fix(scripts): the cycle made final in the category form too; 4aa9fa3 refactor(scripts): drop
  fix_destinations; d6831bc docs(plans): the defect named in both forms; branch docs/maintenance-speed-part-2.
- Decisions: the owner, 2026-12-21: the flow lab adapted to bugfix-flow in this step, and the `to_final` defect fixed
  in this step ("Corrigir neste step", both), outside BR-1.
- Pending: the `workspace/CHANGELOG.md` and root `CHANGELOG.md` entries of the `to_final` fix, at `/caw-merge`.
- Warnings: none.
- Review: the qa (no context, effort medium) APPROVED, two mutants of `to_final` killed, two FIX applied in c715bd5;
  the reviewer (effort medium) REJECTED with one BLOCKER (the category form still kept a candidate heading, a test
  pinning it) and five FIX, fixed in 2097263, 4aa9fa3 and d6831bc; the return review APPROVED.
- Tests: unit tests `test_flow_version.py` (84), `test_flow_production.py` (24), `test_flow_bugfix.py` (36),
  `test_git_flow.py` (72); `test-caw-work.sh --only test_promote_main_names_the_candidates_a_fix_replaced`; the
  flow rehearsal by steps (locks, candidate, then from second, then from production with the last code: 884 checks,
  no suite); ruff, shellcheck and the Markdown lint of the changed files: all passing.
- Next step must know: step8 gives the verdicts from the plan's numbers. Premises: P-1 open (the root guard lets the
  session write `.work/logs/`), P-2 measured here, P-3 the numbers for step8 (the flow chain 712 s by steps; the
  caw-work scenarios 1452 s for one defect of their area), P-4 settled (the brief's `TEST:` line), P-5 open (not
  built), P-6 no effect (git 2.43), P-7 settled. Found in use: `qa-copy.py copy` fails in a session (it cannot set
  `core.hooksPath` in the copy's `.git`), so the qa's mutation step cannot run as written; 428 suite runs repeated
  with no edit since part 1; a scripts merge's time is the product lint in containers; the subagents' first turn
  (median 28k to 49k tokens) grew since part 1. The lab of this work is still open.

## Stopped — step8 — 2026-12-21

- Built: the section "Vereditos da parte 2 (2026-12-21)" of the plan `maintenance-speed`, by an architect (effort
  medium): one verdict per candidate package and per item part 1 left, each with its number from "Medições da parte 2"
  or the raw data of `.work/notes/measure-2026-12-21/`, and the code facts cited `path:line`. Kept, whole or in part:
  package 1 (the facade out of the `caw-work` scenarios' PATH, `--jobs`, the longest scenario split, the facade mode of
  `caw-guard.py` without `guard-bash.py`), 2 (the record by inputs; the review alongside the validations), 4 (`tools:`,
  no `CLAUDE.md`, a short rules pack, no subagent typing `git push` or `gh`, a deadline), 5 (all of it), 6 (the merge's
  qa in parallel with the reviewer; one return reviewer) and 7 (the root guard refusing a force push and the deletion
  of `developer`, the `gh` confirmation, the secret scan of a clone's hooks, then the hard rules' text shortened); P-1
  (`.work/logs/` refused to the session's writes); `qa-copy.py copy` in a session (the qa's mutation step); and, by the
  owner's answer, the container lint of a scripts merge. Not kept: packages 3, 8, 9 and 10 (9 and 10 with no number,
  so D-12 and D-13 were not asked), the regression and missing-area items, P-3 and P-5. No BR-8 defect.
- Commits: c4953f4 docs(plans): maintenance-speed, the verdicts of part 2; eca459f docs(plans): maintenance-speed, the
  owner's answers to D-3, D-4, D-5 and the targets with no package; branch docs/maintenance-speed-part-2.
- Decisions: the owner, 2026-12-21, all four by the recommendation: D-3 medium by default for hooks, the installer and
  security too, high by the escalation or on request, the merge's qa high until measured; D-4 the return review one
  medium reviewer on the fix's difference, `/caw-promote main` and `/caw-bugfix` still high; D-5 the `gh` confirmation
  only in the maintenance's guard; the targets with no package: part 3 takes the container lint, not the hook call cost.
- Pending: none.
- Warnings: none. The architect's divergence (the `qa-copy.py` finding as a fix of its own) was corrected to BR-6: a
  kept item goes into part 3.
- Review: no qa (no code with business rules); the reviewer (effort medium) APPROVED with no finding, every number
  checked against its source and the citations sampled.
- Tests: the Markdown lint of the plan (`validate.sh --only markdown` on a copy under `workspace/tmp/`), passing.
- Next step must know: step9 writes `maintainers/requests/to-do/maintenance-speed-part-3.md`, `ready`, recorded in the
  index (`index add request maintenance-speed-part-3 ready=true ...`, `after` `git-flow-revalidation` `required`,
  BR-0 of this request), holding exactly what the plan's "Vereditos da parte 2" keeps, with the owner's answers above
  written in it (AC-4); the plan stays in `promoted` (no BR-7 archive). The lab of this work is still open.

## Stopped — step9 — 2026-12-21

- Built: the request `maintenance-speed-part-3` (`maintainers/requests/to-do/maintenance-speed-part-3.md`, by an
  architect, effort medium): 15 business rules and 18 acceptance criteria holding exactly what the plan's "Vereditos da
  parte 2" kept (packages 1, 2, 4, 5, 6 and 7 whole or in part, P-1, `qa-copy.py copy` in a session, the container lint
  of a scripts merge), each rule with the number that kept it, the owner's D-3, D-4 and D-5 written as decided, what
  the verdicts left out in "Out of scope"; 9 steps. Recorded in the index in `to-do`, `ready`, target `both`, type
  `perf`, criticality and priority high, plan `maintenance-speed`; `after` `maintenance-speed-part-2` `required` (BR-0:
  the substitute of the dropped `git-flow-revalidation`), `maintenance-speed-part-1-1` `required` (its BR-3, the
  scenarios side by side, which part 3's AC-15 needs; part 3 names it instead of restating it), `split-guard-flow`
  `suggested`; `notWith` `guard-merge-driver-config`, `branch-final-proof`, `rules-size-budget` (the same files).
  The plan stays in `promoted` (BR-7 does not apply).
- Commits: 829632f docs(requests): maintenance-speed-part-3, what the verdicts of part 2 kept; branch
  docs/maintenance-speed-part-2.
- Decisions: none of the owner in this step; the steps of part 3 all `medium` by D-3.
- Pending: at `/caw-merge`, the changelog entries of the product fixes of step5 (`flow-cycle.sh`) and step7
  (`flow-version.py` `to_final`). The lab of this work is still open
  (`bash tests/flow-lab.sh close 2026-12-14-maintenance-speed-part-2` removes it).
- Warnings: none.
- Review: no qa (no code with business rules); the reviewer (effort medium) APPROVED with no finding, every number
  checked against the plan and the "covered by" line against `maintenance-speed-part-1-1` BR-3.
- Tests: the Markdown lint of the new request (`validate.sh --only markdown` on a copy under `workspace/tmp/`),
  `index.py check`, `request-format.py maintenance-speed-part-3`: all passing.
- Next step must know: this was the last step; the request goes to `/caw-merge`.

## Execution — 2026-12-21, merged into developer

- **Done, by step:** step1 (architect): the request `git-flow-revalidation` (10 business rules, 41 acceptance
  criteria, each with its source), first of the index, and this request converted to the format of the index
  (fe3d5f6, d26b595, deb6453, a50c00c, 2cc25fb); by the owner's decision it ran here as step2 to step6 and was dropped
  with this request as its substitute. step2: the rehearsal step `locks` (`tests/flow-lab.sh`): the merge, each branch
  type with its base and destination, the open, commit, repository and merge locks, the moves refused in a session;
  the fix destinations and the permanent chain read from `git-flow.json` by every consumer (a4a5e63, f5d2ece,
  66815cd). step3: the steps `candidate`, `second` and `production`: the candidates, the protected pull-request route,
  the atomic publication, a promotion of the maintenance alone, the document refusals of a production; a failing proof
  of a promotion names the route of its finding (494829f, d1eec1d, 96a95e2). step4: the fixes, the ways down, a lower
  branch that moved, the commit lock of a way-down clone, the resumption and the moves of a request on the index
  (6b8c22b, 5c95aae). step5: the step `projects`, the product's side in an installed workspace of invented projects
  (promotion, production, fix, adoption, POCs and tools, the install's tag); the product fix of the cycle close after
  a first production's join (0ee33f0, fa97c76, 7a77d5b). step6: the revalidation proven by a qa with no context, two
  weak proofs made strong; a rehearsal from a step counts as the proof of the steps it runs (4357c18, a867d30,
  86311d0). step7: the measurements of BR-2 in the plan, beside their numbers before; `developer` merged in with
  bugfix-flow and the lab adapted to it; the product fix of `to_final` after a fix of qa (1f0880b, 92118d0, c715bd5,
  2097263, 4aa9fa3, d6831bc). step8: the verdicts of every candidate package and of what part 1 left, and the owner's
  answers to D-3, D-4 and D-5 (c4953f4, eca459f). step9: the request `maintenance-speed-part-3`, recorded in `to-do`,
  `ready` (829632f). At the merge: the changelog entries (3ef56b5); `origin/developer` already in the branch;
  the lab's date of a project's production read in UTC (ddc7609).
- **Decisions:** the owner, 2026-12-14: `git-flow-revalidation` written and run in this work branch; AC-40 fixed in
  step2; AC-15 and AC-17 moved to step5; the whole product side in `tests/flow-lab.sh`; the join defect fixed in step5;
  the qa's BLOCKER of step6 closed with the evidence; the contradiction of the flow area's proof fixed here. The owner,
  2026-12-21: the lab adapted to bugfix-flow and the `to_final` defect fixed in step7; D-3, D-4, D-5 by the
  recommendation; part 3 takes the container lint of a scripts merge and leaves the hook-call cost out.
- **Deviations:** BR-1 (it builds nothing): the owner widened it on 2026-12-14 to the revalidation of step2 to step6,
  and on 2026-12-21 to the `to_final` fix of step7; so the difference holds `workspace/` and `tests/` beyond
  `maintainers/` (AC-6), plus both changelogs written at the merge. The `after` of part 3 on `git-flow-revalidation`
  (BR-0) is recorded on its substitute, this request.
- **Acceptance criteria:** AC-1 not exercised: part 1 was on `developer` when this request started; the `required`
  `after` of the index enforces it. AC-1a proven (step1; `index next --all`, `request-format.py`). AC-2 proven (step7:
  every target row of part 1 with its number after and whether it was met, plan "Medições da parte 2"). AC-3 proven
  (step8: plan "Vereditos da parte 2", every package and every BR-5 item). AC-4 proven (step9: the file, `ready`, in
  `to-do`, exactly the kept packages, D-3 to D-5 answered; the reviewer checked it). AC-5 not applicable: verdicts
  kept packages. AC-6 proven with the deviation above.
- **Warnings:** step6 W-1 (the proof of the flow area against the rule of partial runs): fixed in a867d30. No other
  warning in any step.
- **Reviews:** each step closed with its review: step1 approved at the second return review; step2 to step7 the qa
  with no context and the reviewer, every BLOCKER fixed (step3 96a95e2, step4 5c95aae, step7 2097263) or decided by
  the owner (step6); step8 and step9 the reviewer, approved with no finding.
- **Checks at the merge:** the tests `execute-before-commit.sh` named with the base `origin/developer`, all passing
  at level 3: the unit tests `test_flow_version`, `test_git_flow`, `test_flow_bugfix`, `test_flow_migration`,
  `test_flow_production`;
  `test-proofs.py RealMap`; `test-caw-work.sh --only test_promote_main_names_the_candidates_a_fix_replaced`;
  `test-git-flow.sh --group production` (13) and `--group bugfix` (33); the whole flow rehearsal, `locks` to `fix-main`
  passed and `projects` failed once on a test defect (its date read in local time, the product's in UTC: fixed in
  ddc7609), then `rehearse --from projects` passed; shellcheck of `tests/flow-lab.sh`; the Markdown lint of both
  changelogs. The validations (`tests/check.sh --merge`) run on the commit holding this block: their result is in
  the merge's closing board.
- **Left:** the lab of this work (`bash tests/flow-lab.sh close 2026-12-14-maintenance-speed-part-2`); part 3, in
  `to-do`, after `maintenance-speed-part-1-1`.
