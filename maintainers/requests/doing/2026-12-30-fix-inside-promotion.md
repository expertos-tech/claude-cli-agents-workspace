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
