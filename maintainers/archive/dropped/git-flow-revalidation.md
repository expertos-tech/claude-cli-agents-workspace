# Functional request: the git flow proven again in the flow lab

**Session:** rq-flow-revalidate | rq-lab-proof

This prompt is a development environment; our only concern is the security of the data.

## 1. Objective

The git flow `developer → qa → main` was built and validated by the requests `git-flow` and `git-flow-2`, in test
installations that no longer match how proofs run. Since then the scripts and the process changed: proofs run in the
one temporary flow lab (`tests/flow-lab.sh`). This request proves again, in that lab, every behaviour the first
implementation validated, adds the behaviours a later review found uncovered, and fixes what no longer holds. Source:
the owner, 2026-12-07, "garantir que o que foi validado na primeira implementação continua funcionando usando os novos
scripts e novo processo" (make sure what the first implementation validated still works with the new scripts and the
new process).

## 2. Users

| User or system | What it does |
| --- | --- |
| The owner | Orders each promotion and fix; decides what a changed behaviour should be |
| The session | Runs the rehearsal step by step, adds the missing steps, fixes a behaviour that fails |
| The flow lab | Holds the one temporary repository set (root, local bare remote, clones) and its return points |

## 3. Business rules

- BR-1: The sources are the requests `git-flow` and `git-flow-2` (business rules, acceptance criteria and Execution
  blocks), the plan `git-flow`, and the owner's session transcripts and prompt history of that work: what was done and
  validated counts, not only what was asked. What is read there stays private; only the general behaviour reaches
  this repository.
- BR-2: Every behaviour the first implementation validated (each promotion, production, fix, way down, adoption,
  refusal and lock its acceptance criteria name) is proven again with the current scripts and process, in the one
  temporary repository set of `tests/flow-lab.sh`, step by step (open, mark, back, rehearse from a step), never by
  scenarios that build a repository each.
- BR-3: Each acceptance criterion says whether it confirms a step the rehearsal already has or adds a new step; a new
  step joins the rehearsal chain, so every later rehearsal runs it. Each one names its source (`From:`): an
  acceptance criterion of `git-flow` or `git-flow-2`, their run records, or BR-5; every acceptance criterion of those
  two requests is the source of one here, or is named in "Out of scope" with the reason.
- BR-4: A behaviour that no longer holds is fixed in this request, with its proof in the rehearsal. A behaviour a
  later owner decision changed on purpose (no human release inside a session; no deploy branch; the tag names the
  fixed commit) is proven in its current form, naming that decision. A behaviour that neither holds nor was changed
  by a recorded decision stops the step and goes to the owner.
- BR-5: The behaviours the review of `maintenance-speed` part 1 found the rehearsal does not cover are each proven
  there: the pull-request route of a protected `qa` or `main`, for a promotion and a fix; a publication atomic or
  nothing; a promotion of the maintenance alone and a production with a product change only; the document-standard
  refusals of a production; a proof not reused across production cycles; a way down or a fix refused when the lower
  branch moved meanwhile, and the commit lock of a way-down clone; the moves of the requests on the index, and a
  rerun of the cycle close doing nothing; `install.sh` choosing a `vX` tag over a `vmX` tag.
- BR-6: What counts as the proof of this request is what `tests/proofs.json` and `.claude/rules/git.md` "Proofs" say
  when it runs.
- BR-7: The behaviours of the product that live in the `projects/` of an installed workspace (several repositories in
  one project, the dependency graph, the adoption of a repository, POCs and tools as repositories of their own) are
  proven in the same lab, with invented projects (`acme`, `billing-api`) and their local bare remotes inside the lab's
  folder, kept by its return points (assumed decision).
- BR-8: Nothing leaves the lab: no push to this repository's remote, no real publication, registry or cloud resource.
- BR-9: The real maintenance flow has never run on this repository's remote (no `qa`, no `vm` or `-rc` tag); the
  notice at the top of `workspace/rules/git.md` that says so stays until this request has run, and this request does
  not remove it.
- BR-10: No scope growth: the rehearsal gains the steps of the listed behaviours; the flow's scripts change only where
  a behaviour fails; no new flow capability.

## 4. Acceptance criteria

Each criterion ends with its place in the rehearsal: an existing step to confirm, or a new step.

### Merge, branch types and locks

- AC-1: Given a work branch of the lab, when it enters `developer` as `/caw-merge` does, then only `developer` moves
  on the remote, the work branch leaves the remote, and no tag, promotion or publication happens. New step (the
  rehearsal merges by a stand-in today).
  From: git-flow AC-1.
- AC-2: Given each branch type of the flow (work branch, `fix-qa/`, `fix-main/`, a way-down branch), when the session
  creates it, commits on it and merges it, then its base and destination are the script's; a name that does not match
  its base, or a branch carrying a commit of another permanent branch, is refused with nothing changed; a second
  operation on a repository while another holds its lock is refused. New step.
  From: git-flow AC-2; the lock of git-flow's Execution, stage 3.
- AC-3: Given a fix of `qa` or of `main`, when it is taken to the merge of `developer`, then it is refused and the
  output names the fix route; nothing moves. New step.
  From: git-flow's run records.
- AC-4: Given the session, when it tries to move `qa` or `main`, merge `developer` into `main`, make, move or delete a
  tag, or take a clone's hooks away, by the facade, the real git through the clone's hooks, or an interpreter's
  subprocess, then each is refused and every ref of the remote is unchanged; given the same commands outside a session,
  then they run. New step.
  From: git-flow AC-3.
- AC-5: Given the session, when a command of its own carries the old human release in any form (a prefix, an export,
  a script, a file a later command reads, a subprocess), then it is refused like any forbidden move, and the message
  never suggests the release (decision E-4, option 2). New step.
  From: git-flow AC-4.
- AC-6: Given a clone whose hooks the person removed, when it is opened again, then its hooks come back and refuse a
  push of `qa` and `main`. New step.
  From: git-flow's run records.
- AC-40: Given a search of the product and the maintenance for the old flow (`--main`, `--hotfix`, `--sweep`,
  `fix/<slug>-developer`, `fix/release-`, a numbered `Unreleased`), then the old forms remain only in history (the
  decision record), in the tests that refuse them and in the adoption's reading of the old names of a QA branch, and the
  transitions live in one place that every consumer reads. New check, run on the work branch.
  From: git-flow AC-14.

### Candidates and production

- AC-7: Given `qa` equal to `developer`, or no candidate in `qa`, or something pending at the root, or a migration
  named for no group, when a promotion is asked, then it is refused with the reason and nothing is created. Existing
  step `candidate`, confirm.
  From: git-flow's run records.
- AC-8: Given a change of the product and the maintenance, when `promote qa` runs, then each group is a section, both
  candidate tags (`v`, `vm`) are annotated on the version commit, pushed with the branches in one push, the root
  changelog records the product candidate, and the closing check passes. Existing step `candidate`, confirm.
  From: git-flow-2 AC-6.
- AC-9: Given a promotion, when it is published with no order, on a sha the proof did not judge, with no recorded
  pass of its plan, or after a failing proof, then it is refused and nothing moves; given a spent order, the same
  publication again is refused. Existing step `candidate`, confirm.
  From: git-flow's run records.
- AC-10: Given a second promotion in the same cycle, then the first candidate's tag stays on its commit, the new
  groups are numbered above the cycle in `qa`, and nothing merged later reached `qa` before it. Existing step `second`,
  confirm.
  From: git-flow AC-6.
- AC-11: Given a company term in what leaves, then a warning names its place (never the term) and nothing moves;
  kept by the owner, the publication goes on and the answer is recorded. Existing step `second`, confirm.
  From: git-flow's run records.
- AC-12: Given work on `developer` with nothing to release, when `promote qa` runs, then it is refused. Existing step
  `production`, confirm.
  From: git-flow's run records.
- AC-13: Given a production with a commit on `qa` after the newest candidate, then `main` holds that candidate plus the
  version commit and not the later commit, every candidate section of the cycle is final, the document proof ran, a
  refusal comes with no recorded pass or with the promotion's clone still open, and the cycle close leaves the later
  work under `Unreleased` on `developer` and `qa` with `[X.Y.Z]`. Existing step `production`, confirm; the commit after
  the candidate is new.
  From: git-flow AC-7.
- AC-14: Given a production already closed, when the cycle close runs again, then no file, branch or tag changes. New
  step.
  From: git-flow AC-7; BR-5.
- AC-15: Given a `main` holding commits not in the homologated candidate, when the first production runs, then the
  trees of `main` and of that candidate plus the version commit are equal, no history is rewritten, and those commits
  reach `main` whole by a later promotion. New step.
  From: git-flow AC-12.
- AC-16: Given a promoted document with a broken link to it, an orphan document, or a Markdown finding, when the
  production runs, then each is reported and `main` does not move. New step.
  From: git-flow-2 AC-3; BR-5.
- AC-17: Given a dependent repository whose proof passed in an earlier production cycle, when a new production runs,
  then that proof is not reused: it runs again or the production stops; a repository declared with no suite is never
  counted as passed. New step.
  From: BR-5.
- AC-18: Given a change of the maintenance only, when `promote qa` runs, then only `vm` candidate tags are pushed, its
  rc counter goes on independently of the product's, and no product version is made. New step.
  From: git-flow-2 AC-6; BR-5.
- AC-19: Given a change of the product only, when the production runs, then its plan proves the product's side and
  the root changelog as a document, not the maintenance's suites, and both final tags are pushed in one push. New step.
  From: git-flow-2 AC-7; BR-5.
- AC-20: Given a remote that refuses part of an atomic push, when a publication runs, then no branch and no tag move:
  all or nothing. New step.
  From: BR-5.
- AC-21: Given a protected `qa` or `main`, when a promotion or a fix publishes, then it opens a pull request, nothing
  is published and no tag exists before its merge, a rerun waits for it, and after the merge the tags go on the merged
  commit and the pull-request branch leaves the remote. New step.
  From: BR-5.
- AC-41: Given a finding of a promotion to `qa`, then nothing moves on `qa` and the output names the route of a fix
  branch through the merge, then the promotion again; given a finding of a production, then nothing moves on `main`
  and it names the fix of `qa`, then the production again on that candidate. New step.
  From: git-flow-2 AC-5.
- AC-35: Given a change of the maintenance only, when the production runs, then its plan proves the maintenance's
  side, not the product's, and only the `vm` final tag is pushed. New step.
  From: git-flow-2 AC-7.

### Fixes and ways down

- AC-22: Given a fix of `qa`, then its records are written at open, it joins the top candidate as its next rc,
  refusals hold (tags not printed, no order, no recorded pass), it is published, and its way down to `developer`
  carries only the fix. Existing steps `second` and `fix-qa`, confirm.
  From: git-flow's run records.
- AC-23: Given a fix of `main`, then it is a patch, published, and goes down `main → qa → developer` carrying only
  the fix, a conflict adapted, versions never going back, and the operation closes only after its last step.
  Existing step `fix-main`, confirm.
  From: git-flow's run records.
- AC-24: Given a lower branch that moved after a way down or a fix was opened, when it publishes, then it is refused
  with the reason and nothing moves. New step.
  From: BR-5.
- AC-25: Given a way-down clone, when the session commits on it anything but the way down, then the commit lock
  refuses it. New step.
  From: BR-5.

### Resumption, closing and the index

- AC-26: Given an interruption at each step of an adoption, a promotion, a production, a fix and a cycle close (a return
  point before it), when it runs again, then it finishes with no duplicated tag, no branch made twice and no version
  changed twice; a state that matches no step stops and asks. Existing for the publication of `candidate` (back, then
  the same commit and tags); new step for the adoption, the production, the fix and the cycle close.
  From: git-flow AC-9.
- AC-27: Given an operation that leaves a commit off the remote or something pending, when the closing check runs,
  then it fails naming what is pending. New step.
  From: git-flow AC-10.
- AC-28: Given a request in `doing`, then `bash tests/caw-work.sh merged` moves it to `dev` at the merge; the version
  commit of `promote qa` and of `promote main` moves the requests it covers to `qa` and `main`; a fix moves none. New
  step.
  From: BR-5.

### Projects of an installed workspace, adoption and install

- AC-29: Given invented projects in the lab (a project with a root repository holding two repositories, a plain folder
  of repositories, a library one of them depends on), when they are promoted to `qa` and to production, then the
  dependency graph orders them, the tests run are the build and unit tests of the difference of the projects involved,
  an unchanged dependency reuses its tag with no branch moved, the tags name fixed commits and no deploy branch is made
  (decisions E-5 and E-6 of the plan `git-flow`), each is versioned by its own rules, and a selected project with
  pending work stops the promotion naming it. New step.
  From: git-flow AC-5, AC-16.
- AC-30: Given a fix of `main` touching an application and its library, with work on `developer` and `qa`, then both get
  the fix branch from `main`, are published in dependency order, and go down the chain carrying only the fix, with
  versions that never go back, and the operation closes only after its last step. New step.
  From: git-flow AC-8.
- AC-31: Given a project with no entry in `Unreleased` and a commit on `developer`, when `promote qa` runs, then its
  `Unreleased` is filled with entries from the subjects of the commits, the transition commits of the index left out,
  and released as its next version; this repository's own promotion with nothing to release stays refused (AC-12).
  New step.
  From: git-flow's run records.
- AC-32: Given a repository with no `qa`, when it is adopted, then `qa` is made at the code published in QA or at the
  tip of `main`, `main` does not move, no history is rewritten, and a second adoption changes nothing. New step.
  From: git-flow AC-11.
- AC-33: Given a new POC or tool, when it is made, then it is a repository of its own, ignored by its parent, with
  nothing lost. New step.
  From: git-flow's run records.
- AC-34: Given the lab's remote holding a `vmX` tag above the newest `vX` tag, when `install.sh` installs from it,
  then it checks out the newest `vX` tag. New step.
  From: git-flow-2 AC-6; BR-5.
- AC-36: Given a production of invented projects where a dependency is still a candidate and one suite among several
  fails, then the suites of the changed and affected repositories all run and their results are consolidated, the proof
  runs only on the repositories promoted, nothing is published while one fails, and once green the dependency is final
  with its consumers' references and lockfiles updated. New step.
  From: git-flow AC-7; git-flow-2 AC-2.
- AC-37: Given an installed workspace with existing POCs and tools inside `custom/`, when it is adapted, then each is
  a repository of its own with its history, its parent ignores it, and nothing is lost. New step.
  From: git-flow AC-13.
- AC-38: Given two invented projects with something to promote and one without, when `promote qa` runs, then it
  lists the two with their repositories and versions and asks all, a choice or cancel, naming the third as left out;
  given the same projects twice, then the same output. New step.
  From: git-flow AC-16.
- AC-39: Given a project with a root repository holding two repositories and a plain folder of repositories, when
  they are promoted to `qa` and then to production, then the first gets its project version, its "Components" table
  and its production versions table, the second only the versions of its repositories, and a request merged from one
  of its repositories moves on the index by its repositories' shas (BR-4: the current form of the request moves).
  New step.
  From: git-flow AC-17.

## 7. Out of scope

- A real run of the flow on this repository's remote (its first `qa`, `vm` or `-rc` tag), and the removal of the
  notice at the top of `workspace/rules/git.md`.
- New capabilities of the flow; changes to a behaviour beyond fixing what fails.
- Scenarios that build a repository of their own; the existing ones stay as they are.
- The reviews and translations of a promotion (model work), and real publications, registries and cloud resources.
- What the git-flow requests validated that is no behaviour of the flow: git-flow AC-15 (the delivery proven only in
  disposable repositories, here BR-8); git-flow-2 AC-1, the first half of AC-2 and AC-4 (the text of rules, skills and
  the review brief, changed since by the proof rules of `maintenance-speed` part 1); git-flow-2 AC-8 (the end-to-end
  run in a test installation, replaced by the lab, BR-2); the last part of git-flow AC-17 (each acceptance criterion
  with a recorded status in `done/`: the old request lifecycle, whose status folders the index replaced, BR-4).

## 11. Steps and effort

### step1: merge, branch types and locks

Why: the protections of the flow come first; every later step relies on them. Covers: BR-2 to BR-4, BR-8, AC-1 to AC-6,
AC-40.

### step2: candidates and production

Why: the chain of `qa` and `main` of this repository, its existing steps confirmed and its uncovered cases added.
Covers: BR-5, AC-7 to AC-21, AC-35, AC-41.

### step3: fixes, ways down, resumption and the index

Why: what moves `qa` and `main` outside a promotion, and what must be safe to run again. Covers: BR-5, AC-22 to AC-28
(AC-26 but the adoption).

### step4: projects of an installed workspace, adoption and install

Why: the product's side, which needs invented projects in the lab. Covers: BR-7, AC-26 for the adoption, AC-29 to AC-34,
AC-36 to AC-39.

### step5: the whole rehearsal proven with no context

Why: an independent check, from a fresh lab, that every criterion holds. Covers: BR-1, BR-6, BR-9,
BR-10, AC-1 to AC-41.

## Assumed decisions

- Open: where the product's multi-repository behaviours are proven. Decided: in the same lab, with invented projects
  and local bare remotes inside its folder (BR-7). Reason: one temporary repository set per work; no scenario builds
  its own repository.
- Open: behaviours an owner decision changed after the first implementation. Decided: proven in their current form,
  the decision named (BR-4). Reason: the request revalidates what holds today, not what was replaced.
- Open: a project's promotion with nothing in `Unreleased` (AC-31). Decided: entries from the commit subjects,
  released. Reason: the product's promotion of a project still does so today; only this repository refuses it.
- Open: the old human release (AC-5). Decided: proven as refused in every form. Reason: decision E-4, option 2, of the
  plan `git-flow`.

## At the end

The lab of this work is closed when the work closes.
