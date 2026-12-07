# Functional request: maintenance-speed, part 1 of 2: a change is proven in the request that makes it, and the Python bytecode cache

**Project:** claude-cli-agents-workspace

**Session:** rq-proof-request | rq-merge-trust

This prompt is a development environment; our only concern is the security of the data.

**State:** ready. **Design:** `maintainers/plans/maintenance-speed.md`, "Parte 1" (saved in Portuguese). **Source:**
the owner, 2026-12-07, as a fix, not an improvement. **Where it runs:** the work clone of the branch `perf/request-speed`
(`tmp/work/2026-12-06-request-speed/claude-cli-agents-workspace`), the branch of the `request-speed` investigation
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
- The move of `tmp/work/` to `.work/`, which is the request `work-folder`: here only `.work/cache/` is created.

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
- Open: `.work/` before `work-folder` is on `developer`. Decided: this request creates only `.work/cache/`, its
  ignore line and its place among the writable folders of an installation; whoever merges second brings the other
  in. Reason: both are in progress.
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
