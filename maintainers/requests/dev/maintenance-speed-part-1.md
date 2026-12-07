# Functional request: maintenance-speed, part 1 of 2: a change is proven in the request that makes it, and the Python bytecode cache

**Session:** rq-proof-request | rq-merge-trust

This prompt is a development environment; our only concern is the security of the data.

**Design:** `maintainers/plans/promoted/maintenance-speed.md`, "Parte 1" (saved in Portuguese). **Source:**
the owner, 2026-12-07, as a fix, not an improvement. **Where it runs:** the work clone of the branch `perf/request-speed`
(`.work/clones/2026-12-06-request-speed/claude-cli-agents-workspace`), the branch of the `request-speed` investigation
that wrote it, by its path and before it is on `developer`, before every other pending request; it changes the
maintenance (`CLAUDE.md`, `.claude/`, `tests/`) and the product (`workspace/`). The branch enters `developer` in one
`/caw-merge` at the end, with the investigation, its plan and both requests. Part 2, `maintenance-speed-part-2.md`, starts only after this one is on `developer`: it
measures again on what this one built.

## 1. Objective

Using this repository proves it all over again. Measured by the `request-speed` investigation: the reference request
took 38 minutes, 34 of them two full runs of `tests/check.sh` at its merge, over code it had not touched; 47% of the
last 60 pushes of `developer` needed no suite of the maintenance; a promotion, a fix and each way down run the suites
again over commits their merges had already proven; and each Python hook and each check of the git facade compiles
its source again at every call. This request moves each proof to the request that changes the thing, leaves a merge,
a promotion and a fix with their deterministic validations, and turns the bytecode cache on.

## 3. Business rules

- BR-1: The rule. A fix or an improvement, of the maintenance or of the product, is validated and tested while it is
  implemented, in the request that makes it. Its tests are kept as the tool of the next change to the same thing;
  they never become a mandatory run of a request, a merge, a promotion or a fix that does not change it. Running
  `/caw-merge`, `/caw-promote` or `/caw-bugfix` (in the product, `/merge`, `/promote`, `/bugfix`) is use, not
  development. What refuses is a guard or a deterministic validation, never a test run again.
- BR-2: The rule is written where each one reads it: the product's rule of tests and what `/new-request` and
  `/request` read; here, the maintenance process, `/caw-new-request` and `/caw-request`. It carries the owner's two
  examples: a request that changes the merge runs every test of the scripts involved and delivers them on
  `developer`; a request that changes nothing of the merge runs none of them by running the merge. No rule, skill or
  agent keeps a line that asks for a suite outside the request that changes its area; the ones found today:
  `/caw-commit` (the suite before each commit), `/caw-check`, and the `developer`, `script-engineer` and `qa` agents.
- BR-3: One data file lists the areas of this repository: for each, the paths that form it and the proofs that
  whoever changes it calls, plus the paths that need no proof (documents, records). One command prints it, and the
  rules cite it instead of repeating commands. The git rule of the maintenance writes the git flow row out: every
  request that changes the git flow calls the flow rehearsal in the temporary repository (BR-8, BR-9), the unit tests
  of the flow guard and the suite of the root guard. The starting areas are the table of the plan ("As áreas e as
  suas provas").
- BR-4: `/caw-new-request` writes into each stage the proofs it calls, taken from that file. `/caw-request` runs those
  in the stage, and no other suite, through the execution record (`workspace/scripts/run-record.py`), which keeps the
  command, the commit and the result. A stage does not close with a proof of an area it changed failing or missing.
- BR-5: `/caw-merge` runs the deterministic validations of the difference, the check of the proofs and the review;
  never a suite because it exists. The validations: lint and format of the changed files (Markdown outside
  `workspace/` included), the layers, the company-terms scan, the translations reported as pending, and the checks of
  the product gate other than its suites. The check of the proofs: for each area the difference touches, each proof of
  the area has a recorded pass on a commit that is, or comes after, the last commit of the branch that changed a path
  of the area; one that is missing runs there, alone, and is recorded. A changed path that is in no area and not
  among the paths with no proof fails the merge and is named, so the file never goes incomplete in silence.
- BR-6: `developer` is pushed only after the validations and the check of the proofs passed on that same commit. A
  line written after them (the Execution block, a request made of a finding) runs the validations again, never a
  suite; a fix that changes an area runs the proofs of that area again, and only those.
- BR-7: `/caw-promote qa`, `/caw-promote main` and each way down of `/caw-bugfix` run no suite and no test
  installation: the plan of the proof of a promotion holds the validations of what it promotes and, at the
  production, the document proof and the final review. A fix is proven in its own clone by the proofs of the areas
  it touches; a way down whose conflict was adapted proves the areas the adaptation touches. A publication still
  refuses a commit with no recorded pass of its plan. The full run (`bash tests/check.sh --all`), the review fixtures
  and the test installation stay as tools: they run when the owner asks, or when a request changes their area.
- BR-8: A request that validates git, the flow or its rules does it in one temporary git repository. One command
  opens it once: a root on `developer`, a local remote with `developer`, `qa` and `main`, and a work clone, running
  the flow scripts of the branch under change; it lives in the work's git-ignored temporary folder and is removed
  with the work. Return points use git's own commands: marking a point keeps every ref of the root, the remote and
  the clone; going back restores them and the work trees. Never a copied folder, never a new repository per test.
  Written in the git rule and the scripts rule, product and layers, with this: tests that build repositories exist
  only in the maintenance, when it changes a flow of its own or of the product.
- BR-9: The flow rehearsal runs in that repository, the chain once: a candidate, a second candidate, the production,
  a fix of `qa` and its way down, a fix of `main` and its ways down, each step checked, each refusal tested in the
  state where it holds. A step that fails: the script is fixed, the repository goes back to the previous point and
  the step runs again there. This request proves BR-7 with it. The scenarios of `tests/test-caw-work.sh` stay as they
  are, as a tool.
- BR-10: The Python hooks and the check of the git facade keep their bytecode in `.work/cache/python/` of each
  workspace (here, the root): the first call writes it, the later ones read it, a source that changed is compiled
  again, and `aiwp update` clears the folder. They stay isolated from the environment as today. `.work/cache/` is
  git-ignored, outside the read-only core of an installation and among its writable folders, and open to other
  caches, each in a folder of its own.
- BR-11: A large script a hook calls directly is never cached by Python. `guard-bash.py`, compiled at each Bash
  call, is loaded through a thin entry so the cache holds it.
- BR-12: The cache never changes a decision. With the folder missing, read-only, stale or corrupt, a hook decides as
  it does from the source, and still fails closed when it cannot judge. The folder joins the paths the guards and
  the `deny` rules keep a session from writing.

## 4. Acceptance criteria

- AC-1: Given a branch that changes only a rule and a document, when the proof of `/caw-merge` runs, then no suite
  runs and it takes at most 35 seconds.
- AC-2: Given a branch that changes one command of `tests/caw-work.sh` whose scenarios passed and were recorded in its
  stage, when the proof of `/caw-merge` runs, then it reads the record and runs no suite; given the record does not
  hold them, then only those scenarios run. The validations of a branch that changes scripts take at most 90 seconds
  (58 measured today).
- AC-3: Given a recorded pass of an area, when a later commit of the branch changes a path of that area, then its
  proof is asked again; when the later commit changes only a document, then nothing runs but the validations.
- AC-4: Given a changed path that is in no area and not among the paths with no proof, when the proof of `/caw-merge`
  runs, then it fails and names the path.
- AC-5: Given the flow rehearsal with the product and the maintenance both changed, when a promotion to `qa` and the
  production are opened, then the plan of each proof names no suite and no test installation, and the publication
  refuses a commit with no recorded pass of that plan.
- AC-6: Given a fix of `qa` and a fix of `main` in the rehearsal, when their ways down run, then no suite runs.
- AC-7: Given the temporary repository with a point marked and a promotion to `qa` published after it, when the
  repository goes back to that point, then the root, the remote and the clone hold the refs of the mark with clean
  work trees, the same promotion publishes again, and the work holds one repository folder.
- AC-8: Given the ten planted defects of `tests/proof-lab/`, when each is judged by the validations plus the proofs
  of the area it changes, then the same 9 of 10 are caught as by today's full proof.
- AC-9: Given an empty cache, when a Python hook runs twice, then the first call writes `.work/cache/python/` and the
  second compiles no source; its time is measured as in the plan (E-18: 79 ms today) and is at most 40 ms.
- AC-10: Given the cache folder missing, read-only, or holding a corrupt file, when the scenarios of the root guard
  and of the product's Bash guard run, then every decision is the same as from the source.
- AC-11: Given a session command or a write that names `.work/cache/`, when the guard judges it, then it is refused.
- AC-12: Given a test installation, when its hooks run, then the bytecode is in its own `.work/cache/python/`,
  nothing is written inside the read-only core, and `aiwp update` leaves the folder empty.
- AC-13: Given the rules, skills and agents of the product and the maintenance, when they are searched for the full
  proof, then it appears only as a tool the owner asks for or as the proof of its own area.
- AC-14: Given the reference request of `tests/proof-lab/reference.sh` on a quiet machine, when it runs end to end,
  then it takes at most 6 minutes (about 24 today).

## 7. Out of scope

- The other packages of the plan, which part 2 measures again and keeps only if still needed: the scenarios of
  `tests/test-caw-work.sh` and the product's suites moved to the one temporary repository, run side by side or made
  faster; what `/merge`, `/promote` and `/bugfix` run for a project of an installed workspace; the product's suites
  leaving `workspace/`; subagents, effort, the review and the gaps of the root guard.
- Deleting an existing test.
- The rest of `.work/`, already built by the request `work-folder`: here only `.work/cache/` is created.

## 11. Steps and effort

| Step | Profile | Effort | Why |
| --- | --- | --- | --- |
| The rule in the product and the maintenance; the areas file and its listing; the proofs of each stage written by `/caw-new-request` and run by `/caw-request` | developer | medium | texts and one data file |
| The temporary repository with its return points, and the flow rehearsal in it | developer | high | the tool that proves the git flow |
| The merge: the validations, the check of the proofs, the push of `developer` | developer | high | the gate of what enters `developer` |
| Promotions, fixes and ways down with no suite, proven by the rehearsal | developer | high | the git flow |
| The bytecode cache: the hooks, the facade, the thin entry, the protected folder, the test installation | developer | high | hooks and guards |
| The whole: the planted defects, the reference request, the times against the plan | developer, qa to prove | medium | measures what was built |

The subagents of each step run with the step's effort, passed in the call.

## Assumed decisions

- Open: how the merge of this request is judged. Decided: by the rule it builds, not by today's full proof one last
  time (plan D-14). Reason: its stages call the proofs of every area they change.
- Open: what a project's `/merge`, `/promote` and `/bugfix` run in the product. Decided: unchanged here. Reason: it
  changes the projects of whoever uses the workspace, and the problem fixed now is this repository's.
- Open: the effort of the steps on the gate, the flow and the hooks. Decided: high, by today's rule. Reason: a
  change of that rule is a candidate of the plan, not decided.
- Open: the acceptance criteria. Decided: AC-1 to AC-14, derived from the BRs and the plan's targets. Reason: the
  owner gave the rules.

## Authorizations

- Authorized: this request runs in the branch `perf/request-speed`, by its path in that clone, before it is on
  `developer`, with no start commit and no merge of the investigation first; one `/caw-merge` of the whole branch at
  the end. Before the first test of a stage, `origin/developer` is fetched and merged into the branch (with `-m`),
  since other sessions move it. Reason: "vamos sem o merge para não demorar horas, altere a parte1 para reaproveitar
  esse branch".
- Authorized: a merge into `developer`, a promotion, a fix and a way down stop running the suites and the test
  installation, which changes the push rule of `developer` and the strict proof of the production. Reason: "é insano
  fazer testes em todo merge, promote, bug fix para garantir que um fluxo que já foi testado funciona"; "quem
  bloqueia são os guards implementados e não os testes".
- Authorized: the bytecode the hooks run is kept in `.work/cache/python/`, a folder a session can reach, protected
  by the guards and the `deny` rules. Reason: "cada workspace guarda o seu cache, demora na primeira chamada, mas
  depois já usa o que tem ali".
- Authorized: this request runs before every other pending request. Reason: "devem rodar antes de qualquer outra
  coisa e subir para developer para resolver um problema latente e imediato".

## At the end

One merge of the branch `perf/request-speed` into `developer`, typed by the owner, judged by the rule this request
builds (plan D-14). Then part 2, in a new clone, which measures the result.

## Execution — 2026-12-07, merged into developer

- **Done, by step:** Step 1 (effort medium): the rule "a change is tested in the request that makes it" in the
  product (`workspace/rules/quality.md`, `request-writing.md`, `git.md` "Testing git", `scripts.md`, `/new-request`,
  `/request`) (929bd4d, docs(ai): a change is tested in the request that makes it, the one temporary repository for
  git); the areas file `tests/proofs.json`, `tests/proofs.py` and `bash tests/check.sh --list`, with
  `tests/test-proofs.py` (6b86df7, feat(tests): the areas of the repository and their proofs, tests/proofs.json and
  check.sh --list); the maintenance's rules, skills and agents (`process.md`, `git.md` "Proofs", `scripts.md`,
  `/caw-new-request`, `/caw-request`, `/caw-commit`, `/caw-check`, the `developer`, `qa` and `script-engineer` agents)
  (1ea66be, docs(maintenance): the proofs of a stage are the ones of its areas; merge, promotion and fix run the
  validations). Step 2 (effort high): `tests/flow-lab.sh` (`open`, `mark`, `back`, `close`, `rehearse`) (81471b9,
  feat(tests): flow-lab, the one temporary repository with return points and the flow rehearsal). Step 3 (effort
  high): `bash tests/check.sh --validations` and `--merge`, the check of the recorded proofs in `tests/proofs.py`
  (1893905, feat(tests): check.sh --validations and --merge, the merge checks the recorded proofs of each area);
  `/caw-merge` and its docs (fa160d5, docs(maintenance): /caw-merge runs the validations and the check of the proofs,
  never a suite because it exists). Step 4 (effort high): the plans of the proof of `promote`, `bugfix` and `down` in
  `tests/lib/flow.sh` and `tests/caw-work.sh`, with no suite and no test installation, and their scenarios
  (be0b735, feat(tests): promotions, fixes and ways down prove by the validations, no suite and no test
  installation); `/caw-promote`, `/caw-bugfix` and `docs/releases.md` (963e5a9, docs(maintenance): /caw-promote,
  /caw-bugfix and the releases guide with no suite; lint leftovers). Step 5 (effort high): `run-cached.py`, the
  product hooks and the facade check through it, `.work/cache/` protected by `guard-bash`, `guard-write.sh`,
  `guard_flow.py` and the `deny` rules, emptied by `aiwp update`, `rollback` and `repair` (fcef2b3, feat(scripts): the
  hooks and the facade check keep their bytecode in .work/cache/python/); the root hooks, the root guard and the
  facade on the cache, the new checks of `tests/test-install.sh` (376f96c, feat(maintenance): the root hooks and the
  facade use the bytecode cache, .work/cache/ protected). Step 6 (effort medium): the planted defects (in step 3) and
  the times of the acceptance criteria below; the reference request not run (AC-14). The request of part 2 by the
  owner's decisions while this one ran (63a4fa9, docs(requests): maintenance-speed-part-2 writes git-flow-revalidation
  before any measurement; d7076a3, docs(requests): git-flow-revalidation reads the session transcripts, what was done
  counts; 41a5259, docs(requests): git-flow-revalidation, the behaviours the part 1 rehearsal does not cover yet).
  `origin/developer` merged into the branch (764c5c1, Merge origin/developer into perf/request-speed). The fixes of
  the merge review (b44392b, 5d44c2e, a0a4afe, 433f3e7) and of the merge with developer (dba9054, the index model of
  developer combined with these proofs; bbe2981, 3eacaba, 212f6f4), under Warnings.
- **Decisions:** the proof of this merge, by the owner's decision of 2026-12-07 in this session ("Baratas + evidência
  dos estágios"): the cheap proofs recorded on the final tree pass, and the costly ones are accepted with the
  evidence of their stages (Checks). The scenarios of `tests/test-caw-work.sh`: no new scenario that builds a
  repository of its own (the owner's order); the flow is proven by the rehearsal. The git-flow behaviours the
  rehearsal does not cover go into BR-0 of part 2 (`git-flow-revalidation`).
- **Deviations:** `bash tests/caw-work.sh run` records through the root's `workspace/scripts/run-record.py`, which
  arrives on the root only with this merge (bootstrap); the proofs were recorded through the clone's `run-record.py`.
  BR-11's thin entry is `run-cached.py` itself, which caches the script it runs (`guard-bash.py` included).
- **Acceptance criteria:** AC-1 proven: a throwaway copy whose difference is one rule and one document, `--merge`
  2.8 s, no area, nothing ran. AC-2 failed: `--validations` on the real diff of this branch took 137 s (the product
  gate's validate 135 s, the containers' lint) against at most 90 s; the 58 s of E-21 was measured on a smaller diff;
  the reading of the record and the run of a missing proof alone are proven by AC-3. AC-3 and AC-4 proven by the
  scenarios of `tests/test-proofs.py` (35 tests: a later commit in the area asks again, a document-only commit asks
  nothing, an unmapped path fails and is named). AC-5 and AC-6 proven by `bash tests/flow-lab.sh rehearse` (215
  checks at step 4: the plans name no suite and no test installation, the publications refuse with no recorded pass,
  no suite stub called in the promotions and the ways down); its whole pass is recorded on dba9054. AC-7 proven by
  hand in step 2 (mark, publish `qa`, back, the same promotion published again, one lab folder) and by
  `rehearse --from`. AC-8 proven: the ten planted defects judged by the validations plus the proofs of each defect's
  area (`defects.py run --name merge --defect-alone ...`): 9 of 10 caught, 08 missed (the control), as today's full
  proof, 806 s, run in step 3 on an uncommitted tree. AC-9 partly met: the cache works (the first call writes about 40
  files, the second compiles nothing); warm medians: the facade check 81.6 to 40.9 ms (met, quiet machine), the root
  Bash guard 138 to 69 ms and the product's `guard-bash.sh` 114 to 63 ms (not met: about 21 ms are the module-level
  `re.compile` of `guard-bash.py`, the rest the imports of the standard library). AC-10 and AC-11 proven by the new
  scenarios of `tests/test-caw-guard.sh` (pass, recorded on dba9054), the product's `guard-bash` suite (492, step 5)
  and the unit tests. AC-12 proven by the owner in a terminal (`tests/test-install.sh` is refused inside a session by
  the root facade: a tag on the throwaway remote looks like a tag made in a work clone): 37/37 PASS on 433f3e7; its
  first run found a defect of the test itself (the session-title hook names a session only on its first prompt),
  fixed in 433f3e7; `aiwp update` emptying the cache is also proven by the `aiwp-update` suite (12, step 5).
  AC-13 proven: the texts swept in steps 1 and 4; the review found every removal justified.
  AC-14 not run: the reference request costs about US$ 4 and needs a quiet machine; part 2 measures it.
- **Checks:** the proofs are recorded per commit in the execution record and judged by
  `python3 tests/proofs.py check --base origin/developer`. Passes recorded on the final tree (dba9054): the flow
  rehearsal (whole), the unit tests of `guard_flow`, `tests/test-caw-guard.sh`, `tests/test-caw-session-index.sh`,
  `tests/test-review-fixtures.sh`, `tests/test-proofs.py` (35 tests), `tests/test-check.sh`; on 212f6f4 the run and
  merge scenarios of `tests/test-caw-work.sh` (`--only test_run_merges_an_index_only_with_its_driver`,
  `test_open_and_run_keep_the_execution_record`, `test_run_allows_its_list`); on 5d44c2e the language,
  ask-question-format, session-name and layers suites. The test installation: run by the owner in a terminal, 37/37
  PASS on 433f3e7 (AC-12). Accepted without a recorded pass, on the evidence of the stages (the owner's decision): the
  whole `tests/test-caw-work.sh`, the product gate with its suites (`check.sh --part product`), the planted-defects
  lab (step 3, 9 of 10).
- **Warnings:** the removal review (reviewer, effort high): no BLOCKER; W-1 the merge check ignores a merge commit that
  resolves a conflict in an area; W-2 `workspace/rules/security.md` (and `review.md`, the reviewer agents) out of the
  area of the review fixtures; W-3 the sources of the session index out of `hook-session-index`; W-4
  `workspace/scripts/lib/flow-*.sh` and `check-ledger.sh` out of `git-flow` and `work-clones`. The warnings board of
  the merge review, the owner's decisions: W-1 to W-6, W-8, W-9, W-10 fix (b44392b, 5d44c2e); W-7 request, now a
  premise of part 2 (protect `.work/logs/`); W-11 accept, a premise of part 2 (the measurements of AC-2, AC-9,
  AC-14); W-12 and W-13 accept (W-13: the stage proofs were recorded by the clone's `run-record.py`, the root's
  arriving only with this merge); W-14 the test installation run by the owner (Checks). The independent review of the
  fixes: no BLOCKER, two LOW findings fixed in a0a4afe. The merge with developer (dba9054), its resolution reviewed
  independently: no behaviour lost in `tests/caw-work.sh`, `tests/lib/flow.sh`, `tests/check.sh`,
  `tests/caw-guard.py`; B-1 fixed in bbe2981 (`test-the-difference` and `fast-suites` dropped, absorbed into
  `request-speed`: the owner's decision D-1, lost with the README of the old model); W-1 part 2 adapted to the index;
  W-2 fixed in 3eacaba (the reference request enters an indexed tree in the format of the index; proven by
  `tests/proof-lab/reference.sh --smoke`: 1 in the format, 0 to convert); W-3 the run and merge scenarios recorded
  (Checks), which found and fixed in 212f6f4 a defect of a part-1 scenario (it expected a root exclude line where the
  fixture's `.gitignore` already ignores `.work/`); W-4 the stale paths and line numbers of this block.
- **Left:** the two bugs of the flow the rehearsal found are fixed in 5d44c2e (W-9, W-10): in `bugfix_version` of
  `tests/lib/flow.sh` the maintenance's candidate is computed by `maintenance_candidate` before the `### Product`
  entry is written (a fix of `qa` gave `vm0.3.0-rc.1` instead of a patch); `patch_tag` never reuses a number a tag of
  its series holds. AC-2's time, AC-9's guard times and AC-14 for part 2, which runs now and writes
  `git-flow-revalidation` first.
