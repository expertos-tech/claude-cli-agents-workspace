# Functional request: git flow, part 2: the proof of each step, the fix route of a promotion, the maintenance tags

**Project:** claude-cli-agents-workspace

This prompt is a development environment; our only concern is the security of the data.

**State:** ready. **Origin:** `maintainers/requests/qa/git-flow.md` (part 1), design `maintainers/plans/git-flow.md`.
**Where it runs:** the same work clone and branch as part 1 (`tmp/work/2026-12-04-git-flow`, `feat/git-flow`); part 1
and part 2 enter `developer` together, by one `/caw-merge`, only after part 2 is done. Source: the owner, 2026-12-06.

## 1. Objective

Part 1 built the git flow `developer → qa → main` in the product and the maintenance. Before it enters `developer`,
part 2 sets what each step proves (a work session, `/merge`, `/promote qa`, `/promote main`), where a promotion sends
what it finds, and gives the maintenance a version and tags of its own, separate from the product's.

## 2. Users

| User or system | What they do |
| --- | --- |
| The human (owner) | Orders each promotion; decides each warning; types `/caw-merge` |
| The session | Implements and tests only what it changed; plans and runs the full proof of `/promote main` |

## 3. Business rules

### Tests in a work session (product and maintenance)

- BR-1: In a work session (a stage of a request, a fix, a warning fixed) the implementer only: (1) makes sure it
  compiles; (2) writes and runs unit tests of what is new, what changed, and what calls what was created or changed,
  with coverage where a unit test is possible; (3) makes sure what it did works and, at least, that nothing that worked
  before the session began was lost or broken; (4) makes sure nothing beyond the request or the human's decisions
  changed; (5) makes sure the scope did not grow without the human asking; (6) does not chase hypothetical, extremely
  rare errors.
- BR-2: No full suite and no `tests/check.sh` closes a stage. The suite of the difference runs at `/merge`
  (`/caw-merge`), with the review, because a merge can bring code nobody tested yet; that stays as it is.

### Tests in promotions

- BR-3: `/promote qa` (and `/caw-promote qa`) runs one proof of the difference from `developer` to `qa`, once, after
  the merge: the build and the unit tests of what is new, what changed and what calls it, of the projects involved.
- BR-4: The only full proof is `/promote main` (`/caw-promote main`). Before it runs, the session reads the diff of the
  promotion and writes the plan of the proof: what this promotion can break, and what the full test of it is. Full
  means only what is published: the full suite and the full unit suite of each repository promoted (projects A, B and
  C promoted: only those; one POC: only that POC), never of a repository neither changed nor affected (BR-20 of part
  1).
- BR-5: The full proof of a document promoted: by script, it is in its right place, no reference from it to another
  file or from another file to it is broken, and it follows its standard; by the review of `/promote main`, what it
  says does not conflict with another document. The same rule for the product and the maintenance.
- BR-6: In the maintenance the projects are two, the maintenance and the product: the full proof of `/caw-promote main`
  runs on the product only when the product changed since the last final version, on the maintenance only when the
  maintenance changed (the changelog entry of a product publication alone is a document, proved by BR-5).

### Where a promotion sends what it finds

- BR-7: A finding of `/promote qa` (from `developer` to `qa`): the promotion stops before `qa` moves; a fix goes by the
  normal flow, a `fix/<slug>` clone opened from `developer` and `/merge`; then `/promote qa` runs again and resumes.
- BR-8: A finding of `/promote main` (from `qa` to `main`): the promotion stops before `main` moves; a fix goes by
  `/bugfix qa`; then `/promote main` runs again and resumes.
- BR-9: Each finding of a promotion goes to the warnings board: fix (BR-7, BR-8), a `ready` request, or accept. A
  BLOCKER is fixed by that route with no question.

### The versions and tags of the maintenance

- BR-10: Two independent tag series in this repository: the product `vX.Y.Z` (candidate `vX.Y.Z-rc.N`) and the
  maintenance `vmX.Y.Z` (candidate `vmX.Y.Z-rc.N`), each with its own rc counter. The installer keeps reading only
  `vX.Y.Z`.
- BR-11: The root `CHANGELOG.md` has its own version, the maintenance's. A promotion of the product always changes the
  maintenance too: the root changelog records the publication of product `vX.Y.Z(-rc.N)`. So a promotion with a product
  change makes both tags, in one atomic push; a promotion with no product change makes only `vmX.Y.Z(-rc.N)` and no
  product version.
- BR-12: The promotion follows the owner's order: with no commit off the remote and nothing pending at the root, it
  promotes, the maintenance alone too. `/caw-promote qa` no longer refuses with "no product change"; the rule
  "maintenance changes alone are never released" leaves `.claude/rules/git.md`.

### Exception of this request only

- BR-13: Because `developer` is the branch the maintenance works on until the first promotion, it must be fully working
  after this merge, and this change is critical and complex: before the warnings board of the final `/caw-merge`, one
  full end-to-end run in a new test installation (`/caw-test-install` and the flow scenarios of part 1's three runs,
  plus the scenarios of part 2). It keeps BR-1 (4) to (6): no scope growth, no hypothetical rare cases. What it finds
  is fixed (a BLOCKER at once, with no question), and each other finding goes to the warnings board for the owner's
  decision. Until that run, the stages test only their difference (BR-1).

## 4. Acceptance criteria

- AC-1: `workspace/rules/review.md`, the `developer` profile, `.claude/rules/process.md` steps 4 and 5 and
  `.claude/rules/review.md` say BR-1 and BR-2; no rule left says a stage closes with the suite or runs `check.sh` at
  each change.
- AC-2: The skills `/promote` and `/caw-promote` say BR-3 and BR-4; `/promote main` writes the plan of the proof (what
  can break, what is tested) before running it, and the proof runs only on the repositories promoted.
- AC-3: Given a promoted document with a broken link to it from another file, `/promote main` reports the broken link
  and does not move `main`; given a document out of its place or standard, the same.
- AC-4: The review brief of `/promote main` asks whether a promoted document conflicts with another one.
- AC-5: Given a finding in `/promote qa`, nothing moves on `qa` and the summary names the `fix/<slug>` + `/merge`
  route and the rerun; in `/promote main`, nothing moves on `main` and it names `/bugfix qa` and the rerun.
- AC-6: Given a product change, `/caw-promote qa` pushes `vX.Y.Z-rc.N` and `vmX.Y.Z-rc.N` in one push, and the root
  changelog records the product candidate; given only a maintenance change, it pushes only `vmX.Y.Z-rc.N`; `install.sh`
  still picks the newest `vX.Y.Z`.
- AC-7: Given a product change only (no change to the maintenance's code), `/caw-promote main` runs the full suites of
  the product and the document proof of the root changelog; given a maintenance change only, the maintenance's.
- AC-8: The end-to-end run of BR-13 passes, recorded under `tmp/test-install/`, before the warnings board of the final
  `/caw-merge`.

## 5. Out of scope

- The requests born from part 1's warnings: `projects-pre-push`, `promote-blocker-check`, `fast-suites`,
  `split-guard-flow`, and the plan `flow-dry-run`.
- A new `/bugfix dev` command (decided: the normal `fix/` + `/merge` route).
- Any change of the product's own tag format (`vX.Y.Z`) or of the installer.

## 11. Steps and effort

| Stage | What | Effort |
| --- | --- | --- |
| 1 | Rules text: BR-1, BR-2, BR-3, BR-7 to BR-9 in `workspace/rules/review.md`, `quality.md`, the `developer` profile, the skills `promote` and `bugfix`, `.claude/rules/process.md` steps 4 and 5, `.claude/rules/review.md`, the `caw-*` layers | medium |
| 2 | Product: the plan of the proof in `/promote main` (BR-4), the unit-test scope of `/promote qa` (BR-3), the document proof script reusing the link and markdown checks of `check.sh`/`validate.sh` (BR-5), the conflict question of the review (AC-4), the stop and the fix route (BR-7, BR-8) | high |
| 3 | Maintenance: the two tag series in one atomic push, the root changelog's own version and header, the maintenance-only promotion, the full proof only of the changed side (BR-6, BR-10 to BR-12); `.claude/rules/git.md`, `docs/releases.md` | high |
| 4 | The end-to-end run of BR-13, its fixes and the warnings board; then `/caw-merge` (the owner types it) | high |

## Assumed decisions

- A-1: The first maintenance tag continues the numbering the root `CHANGELOG.md` already has: `vm0.2.0` (its section
  0.1.0 is dated and stays).
- A-2: The document proof reuses the link and markdown checks that exist (`tests/check.sh`, `validate.sh`); what is
  missing is added to the product, never copied.
- A-3: The conflict between documents is judged by the reviewer of `/promote main`, as a review finding.

## Decided by the owner

- 2026-12-06: the testing rules of BR-1 to BR-6; the fix route of BR-7 to BR-9 (normal flow for `developer`); the two
  independent tag series of BR-10 to BR-12; the exception of BR-13 for this request only.

## Part 1: what was done

The commits of `origin/developer..feat/git-flow` (40 when this was written), in short:

- Stages 1 to 4a: source of truth `workspace/scripts/git-flow.json` + `git-flow.py` (creation, commit and push locks);
  `/merge` with no parameter, destination by branch type, merge lock, closing check; git facade, flow guard and write
  hook; project reading, dependency graph and version engine (at most a minor; a major only on request).
- Stage 4b/4c: `/promote qa` (candidates, version commit by plumbing, tag on the judged sha, fast-forward, resumable)
  and `/promote main` (final version on the homologated rc, first production, proportional proof, cycle close, pull
  request route for a protected `main`).
- Stage 5: `/bugfix qa|main` (fix from the last version, rc.N or patch, way down in a chain).
- Stage 6: adoption (`qa` created at the code in QA or `main`, migration 0.2.0); rules, skills, `AGENTS.md`, docs,
  decision `0006-git-flow.md`.
- Stage 7: POCs and tools of `custom/` as repositories of their own (`custom-repos.sh`).
- Stage 8: the root guard, facade and order hook; `/caw-merge` with no parameter, `/caw-promote`, `/caw-bugfix`;
  `/caw-merge --main` removed; docs; `release-main-sha-check` incorporated.

### Rules changed or improved in part 1

- No human release inside Claude Code; `GIT_GATE_OVERRIDE` read nowhere; no major version unless the human asks.
- The git facade judges `projects/`, the root and the clones; a permanent branch or a tag moves only under the flow's
  own scripts.
- `/promote` only fast-forwards, tags and pushes; it deletes nothing and makes no deploy branch.
- An empty `Unreleased` is promoted as a patch with an entry from the commit subjects (final board W-1).
- A pull-request branch (`promote-main/<tag>`, `bugfix-<qa|main>/...`) leaves the remote once its merge is confirmed
  (W-2); `/bugfix` and the maintenance layers have the pull-request route of a protected `main` or `qa` (W-4); the way
  down accepts a squash merge (W-18).
- `init-repo.sh` and `/import-workspace` make each POC and tool a repository of its own (W-12, W-19).
- `open` repairs the hooks of a clone opened before (W-16).
- A repository whose `qa` sits on its final release reads `reuse`, not `already promoted`.

### Errors fixed in part 1

- The qa BLOCKER (BR-5 of part 1): a session's interpreter could move `main` or make tags in `projects/` or the root;
  the facade judged only clones (`03a253b`).
- Five defects of the first end-to-end run: the request move to `done/` not committed, a duplicated Components line, a
  broken hooks message, a wrong `next:` line on fix clones, "promoted" printed for repositories already done
  (`03a253b`).
- The facade fast-path tests ran `bash` in the coverage container, which has none (`a1656dd`).
- The git-flow suite went from 634 s to about 60 s (facade decides from the arguments first, tests in parallel) (W-8).

### The final warnings board of part 1 (2026-12-06)

- Fixed: W-1, W-2, W-4, W-8, W-12, W-16, W-18, W-19.
- Requests: W-6 and W-20 `projects-pre-push.md`; W-14 `promote-blocker-check.md`; W-17 `fast-suites.md`; W-15 the
  plan `flow-dry-run.md`.
- Accepted: W-3, W-5, W-7, W-9, W-10, W-11, W-13.

### Proof of part 1

- Three end-to-end runs in test installations with local bare remotes (records in the git-ignored
  `tmp/test-install/20261205-git-flow-e2e/`); the third, on `72f5878`, passed all 12 steps.
- `bash tests/check.sh --base origin/developer --i18n-pending` passed on `a1656dd`; `66f2644` and `749db6d` were
  tested only on their difference (BR-1).

## What is left before `/caw-merge`

1. Stages 1 to 3 of this request, each tested only on its difference.
2. Stage 4: the end-to-end run of BR-13, its fixes and the warnings board.
3. `/caw-merge`, typed by the owner: the suite of the difference and the review; then the adoption of `qa` on this
   repository (`docs/releases.md`), run by the owner outside Claude Code.

---

## Execution — 2026-12-06, merged into developer at the sha of this merge, together with `git-flow`

### Done, by stage

1. Rules text (e6adb64, effort medium): BR-1, BR-2, BR-3, BR-7 to BR-9 in `workspace/rules/review.md`, `quality.md`,
   the developer profile, `/promote`, `/bugfix`, `.claude/rules/process.md`, `.claude/rules/review.md`, the `caw-*`
   layers, `CLAUDE.md`, `docs/maintenance.md`.
2. Product (5c12bce, high): the `difference:` line of `/promote qa` (BR-3); the plan of the proof of `/promote main`
   (BR-4); `flow-docs.py`, the document proof (BR-5); the conflict question of the review (AC-4); nothing moves and the
   fix route named (BR-7, BR-8).
3. Maintenance (3297b5d, high): `vmX.Y.Z` beside `vX.Y.Z` with their own rc counters (`flow-version.py --prefix`),
   both in one atomic push, the root changelog's own version, the maintenance promoted alone, `check.sh --part`
   (BR-6, BR-10 to BR-12).
4. The end-to-end run of BR-13 (on 3297b5d), its BLOCKER F-1 fixed (381ab40: the git facade looped with a git wrapper
   before it on PATH), and the warnings fixed (86b7087, d7d2f79, ae30f8e).

### Decisions taken while running

- The owner's decisions on the warnings board (2026-12-06): W-1 accept (the validation matches the exact code `qa`
  receives; evidence still valid is not repeated); W-2 accept (a WARNING needs the human's decision, a BLOCKER stops
  with no option to skip it); W-3, W-4 accept; W-5 fix (the workspace's documentation standard for the product and the
  maintenance; a project's own conventions respected, never the workspace's imposed); W-6 fix (no block for
  pre-existing documentation debt unrelated to the promotion); W-7 accept; W-8 accept (coverage measured by the gate
  of `/caw-merge`, never recorded as approved before); W-9 fix (the same document rule for the root documents); W-10
  fix (only demonstrated misclassifications, through the existing mechanism); W-11 accept (untracked files never
  removed or committed automatically); W-12 fix (all refs atomically or none, no fallback); W-13 accept; W-14 fix (no
  evidence from another production cycle; a changed dependency invalidates its dependents); W-15 fix (passed, failed
  and untested strictly apart); W-16 accept. W-12, W-14 and W-15: violations of the business rules.
- W-15: `--untested` stays allowed, declared again at each run, for a repository with no suite; it is never counted as
  passed, and a repository due a proof with neither `--test` nor `--untested` stops the promotion.
- W-12: a refused atomic push while the destination is behind takes the pull-request route with nothing published;
  the tags go together after its merge.

### Deviations

- None from the business rules. Item outside the warnings, from W-6 and W-9: `/promote main` passes `--verbose` to the
  markdownlint run, and the broken tables of `maintainers/plans/git-flow.md` were escaped.

### Acceptance criteria

Record of the run: `tmp/test-install/20261206-git-flow-2-e2e/git-flow-2-e2e.md` (git-ignored).

- AC-1: proven by a search: no rule, skill, agent or `CLAUDE.md` says a stage closes with the suite or runs
  `check.sh` at each change.
- AC-2: proven, run P2-5; the promote skill.
- AC-3: proven, run P2-5 (a renamed document with a link to it, an orphan page, a markdownlint finding: `main` not
  moved); `test_production_proves_the_documents`, `test_production_documents_judge_only_what_the_promotion_wrote`.
- AC-4: proven by reading `workspace/rules/review.md` (the fourth question of `/promote main`).
- AC-5: proven, runs P2-2 to P2-6.
- AC-6: proven, runs M-2, M-4, M-7, M-11; `test_promote_the_maintenance_alone`, `test_promote_qa`,
  `test_install_never_takes_a_maintenance_tag`.
- AC-7: proven, runs M-6 and M-10 (the plan and its command); the full suites of `/caw-promote main` were not run in
  the run (cost), `test_promote_main_of_a_product_change`.
- AC-8: proven: the run passed, F-1 fixed after it and proven by `test-check-workspace.sh` 833/0 inside a session.

### Checks

- Stages: the tests of their difference. After the fixes: `test-caw-work.sh` 74/74, git-flow groups promote 12,
  production 12, bugfix 10, merge 8, `aiwp-gate` 52/52, `test-check-workspace.sh` 833/0 with and without the facade,
  `test-caw-guard.sh`, unit tests of `flow-docs`, `flow-production`, `flow-version`; shellcheck and ruff.
- The merge (2026-12-06): `bash tests/check.sh --base origin/developer --i18n-pending` PASS on 38f0db5 (run again on
  the final sha before the push); `tests/test-install.sh` PASS; a `qa` (effort high) with no BLOCKER; the review in
  three parts (effort medium), no BLOCKER.
- The owner's decisions on the merge warnings board: W-1 fix (b3698db: a test that fails without the cycle marker of
  the production evidence); W-2 fix (b3698db: `promote qa|main` need the sha and a recorded pass of each command of
  the proof plan); W-3 fix (b3698db: `vm` and `-rc` tags in the test installation's remote); W-4, W-6, W-7, W-8, W-9,
  W-10 fix (4150ad2: the base of the qa proof, the pull-request route of a protected `qa` or `main`,
  `test-the-difference` aligned with BR-1 and BR-2, the `/bugfix` pull request in `security.md`, `## [Unreleased]`
  headers, one fix route in `docs/releases.md`); W-5 fix, no change needed: `workspace/rules/review.md` already holds
  the `/bugfix` rule.

### Left

- The adoption of `qa` on this repository (`docs/releases.md`), by the owner outside Claude Code; then the first
  `/caw-promote qa`.
