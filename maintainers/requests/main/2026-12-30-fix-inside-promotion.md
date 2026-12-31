# A defect a promotion finds is fixed inside the promotion

**Session:** rq-permitir-fix-promote | rq-corrigir-na-promocao

## Requested

The owner's words, translated: "We need to fix a problem of the skill `/(caw-)promote`: when it finds errors, the fixes
must be made inside the promotion's branch; the scripts and rules must allow these fixes and adjustments, authorized by
the human. Maybe a question: (1) Fix in the promotion, recommended, (2) Cancel the promotion."

Target: both. Rules specific to the maintenance: none, only its names and commands. The owner's decisions:

- D-1: the fix inside the promotion holds for `qa` and for `main`. In `main` the final version then differs from the
  candidate tested in `qa`; the fix gets a new proof and a return review, and the cycle close brings it down.

## Objective

When `/promote qa|main` finds a defect before anything is published, the person chooses, in one question, to fix it in
the promotion's own release path or to cancel the promotion. The scripts take the fix commits, prove them and publish
them with the version commit, and `qa`, `main` and the tags still move only under the person's order.

## Business rules

- BR-1: A defect found before the publication (a failing `prove`, documents with findings, a BLOCKER of the final
  review of `main`) is asked in one question, every finding named: "Fix in the promotion" (recommended) or "Cancel the
  promotion". A warning answered `fix` on the warnings board takes the first route with no other question.
- BR-2: "Fix in the promotion" authorizes the fix commits of that release path only. It is no new order: nothing is
  pushed before the publication, which runs under the same `/promote`.
- BR-3: The fix commits are ordinary commits, made in the release path after the version commit, which is never
  amended. Every fix has its entry in the changelog, in the section of the version being published, the same rule for
  the product and the maintenance (the owner: "these fixes must go into the changelog"); the scripts refuse fixes with
  no entry there. A fix commit is no merge and changes nothing of the requests' data root. In the maintenance, a fix of
  a product path is refused when the promotion gives the product no version.
- BR-4: The publication takes the version commit, built as today, followed by any number of fix commits in one line,
  and refuses any other shape as today. The branches and the tags go to the last commit.
- BR-5: Only a pass of the plan recorded on the last commit counts. The tests of a fix are those
  `execute-before-commit.sh` names, which accepts a release path.
- BR-6: In `main`, a fix gets the return review (effort `high`) on the commits after the version commit. In `qa`, the
  review of the integration on the published candidate covers them.
- BR-7: In the product, whose version commits are made with no checkout, a command opens the release path of the
  repository that needs the fix; the other repositories keep their version commits and proofs.
- BR-8: "Cancel the promotion" discards the release path; nothing moved.
- BR-9: Unchanged: a defect found after the publication of `qa` goes by `/bugfix qa`; a failed acceptance criterion or
  a dispute not decided stops `main`; no forced push, no rewrite of pushed history.
- BR-10: (Asked by the owner during the work: "one more fix, specific to promote main: no release was generated on git".)
  `/promote main` makes the GitHub release of each final tag it published, in the product and in the maintenance (there
  only the product's `vX.Y.Z`), its notes the changelog's sections of that publication. A repository not on GitHub, or a
  failure, is a line with the command to make it: the promotion stands.

## Acceptance criteria

- AC-1: Given a version commit and two fix commits, proven on the last, when `qa` is published, then `developer`, `qa`
  and the tag are on the last commit, in one push.
- AC-2: Given the same chain on a candidate, when `main` is published with the close, then `main` and its tag are on
  the last commit, and `qa` and `developer` hold it.
- AC-3: Refused, nothing moved: a merge among the fix commits; a chain whose first commit is no version commit of the
  tags; a chain not built on the branch below; a pass recorded only on the version commit; a fix commit that changes
  the requests' data root; a fix with no entry in the section published of the changelog of what it changes; in the
  maintenance, a fix of a product path in a promotion with no product tag.
- AC-4: The product: after a failing proof, the release path of that repository opens at its version commit, a fix is
  committed there, proven and published, and the other repositories publish theirs unchanged.
- AC-5: `execute-before-commit.sh` prints the rules and the diff of a release path, and still refuses a wrong branch.
- AC-6: `/promote` and `/caw-promote` carry the question of BR-1, and no rule, skill, document or message still sends a
  defect found before the publication out of the promotion as the only route.
- AC-7: `/promote main` leaves the release of its tag on GitHub with the notes of the version; with `gh` failing, the
  promotion ends as done and names the command.

## Out of scope

- Defects found after the publication of `qa`, and how `/bugfix` works.
- The deploy, and `/promote main` of `custom`, the POCs and the tools.
- A pull-request route for `qa`.

**Effort:** high

## Execution — 2026-12-30, merged into developer

- **Done:** the publication's `promote.py` publishes a version commit followed by fix commits in one line, the branches
  and the tags on the last one, and refuses any other shape (`version_commit.py`, new); the work-branch command opens
  the release path of one repository of a product promotion (`promote qa|main --fix <repo>`), proves a fix (`prove <fix
  work> <sha>`), resumes it and refuses a fix with no changelog entry in the published section, a fix that changes the
  requests' data root, and, in the maintenance, a fix of a product path with no product tag (`release_fix.py`, new,
  `release_log.py`, `promote_program.py`, `promote_main.py`, `promote_session.py`, `release.py`, `caw-version.sh` mode
  `fixes`); `flow-production.py` and `execute-before-commit.sh` accept a release path with fixes (a78ed03e). The
  product's `/promote` asks "Fix in the promotion" or "Cancel the promotion", with the rules, the review, the docs and
  the maintenance's layers following (1c3d0275); the changelog rule of BR-3 (8cca40ec); `origin/developer` merged in,
  the conflict of `docs/releases.md` step 5 resolved keeping both texts (0355bb08); the publication suite runs one group
  with `--only` (3f9bd206). BR-10: `/promote main` creates the GitHub release of each final tag it published, by the
  profile key `github_release` (`github_release.py`, new), the notes the changelog sections of that publication with the
  wrapped lines joined (65ed5c26, f7501b73). Changelogs (a006d191). At the merge, from the qa: a release path left open
  by a version published already no longer stops the next promotion of its repository, and AC-3, AC-4 and AC-7 got the
  cases they lacked (b35134cb). From the review (cfd52147): the product's cycle close, whose program builds its tree
  from the branch below, now merges the code of a production's fix into a `qa` or `developer` that went on after the
  candidate (it kept only the changelog before); a conflict there leaves that branch to a person, with the production,
  its requests and its release done; a release path on an earlier version commit is refused naming the command that
  discards it. From the return review, approved by both parts: one published by a squash merge into a protected `main`
  counts as published (e0879540).
- **Decisions:** the owner's, by `/caw-question`: the fix inside the promotion in `qa` and `main` (D-1); no rule
  specific to the maintenance; during the work, "these fixes must go into the changelog, the same rule for the product
  and the maintenance" (BR-3), and the GitHub release made by `promote main` in the product and the maintenance (BR-10).
  The missing release of `v0.45.5`, left to the session's judgment, was found already published, with the same notes,
  when the session went to make it: nothing was changed there.
- **Deviations:** the script requires at least one new entry in the published section for the fixes of a release path
  together; that each fix has its own entry is the skill's rule and the review's. In the maintenance only the product
  tag `vX.Y.Z` gets a release, so the latest release stays the installer's version. The flow lab was not used for the
  root's qa-then-main case: its push to the lab's `developer` is refused by the root guard; proven instead by
  `RootPromotionFixes`.
- **Acceptance criteria:** AC-2 with the lower branches ahead proven by the `close-commit-*` cases of the publication
  suite, `PromotionFixes.test_a_fix_of_the_production_reaches_a_developer_ahead` and `TestCloseWithFixes` of
  `test_flow_production.py`, which runs the product's real close program. AC-1, AC-2 proven by
  `test_command_promotion_fixes.py` (`PromotionFixes`, `RootPromotionFixes`) and the `ref` group of the publication
  suite; AC-3 proven by the `ref` group and `PromotionFixes`/`RootFixes` (each refusal, nothing moved); AC-4 proven by
  `PromotionFixes.test_the_other_repository_and_the_next_promotion` (one repository fixed, the other published as it
  was); AC-5 proven by `test-execute-before-commit.sh`; AC-6 proven by reading: the product's `promote/SKILL.md` "What a
  promotion finds", `.claude/skills/caw-promote/SKILL.md` "A fix in the promotion", the rules and `docs/releases.md`;
  AC-7 proven by `PromotionFixes` with a `gh` stand-in (a release made with the version's notes; with `gh` failing,
  `promotion done` and the command named) and `ReleaseNotes`; the first real release will be the next `promote main`.
- **Checks:** at a006d191, the tests `execute-before-commit.sh` named with the base `origin/developer`: recorded at
  level 3, `test_flow_production.py` and `test-execute-before-commit.sh`, passed; run directly, outside the record,
  since the recorder refuses a temporary folder outside the clone, which the component suites require: the publication
  suite in five parallel groups (1916 passed, 0 failed), `test_command_promotion_fixes`, `promotions`, `major`, `fixes`,
  `direct`, `profiles`, `test-side-scripts.sh --only test_version_programs` and `test_aiwp_legacy.py`, all passed. Run
  again, all of them, at cfd52147, after the fixes of the qa and of the review: all passed (the publication suite 1940
  passed, 0 failed), and at e0879540 the tests of `PromotionFixes` and `SpentPaths` again. The review found one blocker,
  fixed; the return review approved. The last validations are in the closing board of the merge.
- **Warnings:** none in the stage.
- **Left:** nothing.
