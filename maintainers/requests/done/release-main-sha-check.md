# Functional request: main and the release tag only on the sha the checks judged

**Project:** claude-cli-agents-workspace

This prompt is a development environment; our only concern is the security of the data.

**State:** ready. **Where it runs:** a work clone of this repository; it changes the product
(`workspace/scripts/aiwp-gate.sh` `release` and `hotfix`, `workspace/rules/skills/merge/SKILL.md`, their tests,
`workspace/CHANGELOG.md`) and the maintenance (`.claude/skills/caw-merge/SKILL.md`). Source: the review of the release
push fix (2026-11-17), a RECOMMENDED finding; widened by the owner on 2026-12-01 to the product, as a bug fix found in
tests. It incorporates three small requests, now in `maintainers/requests/done/` with a note:
`release-tag-after-pull-request` (BR-3), `execution-block-after-fixes` (BR-4) and `clone-path-findings-loop` (BR-5).
Round 0, in its own session; `git-flow` keeps its guarantees in `/promote main`.

## 1. Objective

A release puts on `main`, and tags, only the commit its checks judged, and the merge flow records only results that
were seen. Today the maintenance pushes `developer:main` and tags `<sha of main>` without comparing either with the
sha its strict suite recorded, and the product's `release` pushes and tags the local `developer` without comparing it
with the sha the gate merged or with the remote `developer`. When a protected `main` turns the release into a pull
request, the merge commit GitHub makes is never tagged.

## 3. Business rules

- BR-1: `main` moves to the judged sha only: the sha the strict suite recorded (maintenance, "Release" step 5) or the
  sha the gate merged into `developer` (product, per repo). Before the push, the remote `developer` must equal it;
  anything else stops the release with `main` unchanged and says which sha differs.
- BR-2: The tag goes on the judged sha only after the remote `main` resolves to it, with the checks that already
  exist (a tag is never moved, a lightweight tag is refused).
- BR-3: A protected `main` (the push refused): the release opens a pull request and creates no tag, as today. Once the
  pull request is merged, a tag-only step tags the release's merge commit on the remote `main`, after the checks run
  again on that commit (or its tree equals the tree of the judged sha); `/merge --main` and `/caw-merge --main` run it
  after the merge. The same for a hotfix into a protected `main`.
- BR-4: The Execution block records only results that were seen: in `/caw-merge`, and in the product's `/merge` step 8
  where the same order applies, it is updated after any fix, before phase 1 runs again, and its checks name the
  commands the passing run confirmed.
- BR-5: In the clone path of `/caw-merge`, a commit that only adds requests made of review findings reruns phase 1
  (the suite), never the review, so it cannot loop or write a duplicate request; the work branch is pushed right
  after the passing phase 1.
- BR-6: The pending requests that touch `/merge` or `/caw-merge` are adjusted to these rules, their text only and
  never run, after the merge review of this request and before its merge into `developer`: `git-flow`,
  `merge-queue`, `final-review`, `session-names`, `import-from-fork`, and the ideas that name the merge
  (`gate-audit-gaps`, `repo-terms-skip-stops-merge`). The suite runs again.

## 4. Acceptance criteria

- AC-1: Given a commit added to `developer` after the judged sha (maintenance: after step 5; product: after the gate),
  when the release reaches the push of `main`, then nothing is pushed or tagged and the message names both shas.
- AC-2: Given the remote `developer` equal to the judged sha, when the release runs, then `main` and the tag are on
  that sha.
- AC-3: Given a protected `main` and the release's pull request merged with a merge commit, or with a squash, when the
  tag-only step runs and the checks pass on that commit, then the tag is on it; with the checks failing, no tag.
- AC-4: Given a fix made after a failed phase 1 or a BLOCKER, when phase 1 runs again, then the Execution block holds
  the fix and names only checks of a passing run.
- AC-5: Given a commit in the clone that only adds requests made of findings, when `/caw-merge` goes on, then the
  suite runs again, the review does not, and phase 2 is reached; the work branch is on the remote after phase 1.
- AC-6: Given this request merged, when the pending requests of BR-6 are read, then none contradicts BR-1 to BR-5 and
  none was run.

## 7. Out of scope

- Releasing several projects at once: `git-flow`.

## 11. Steps and effort

| Step | Effort | Why |
| --- | --- | --- |
| The judged sha on `main` and the tag, product and maintenance | high | a risky action: what reaches `main` |
| The tag-only step after a pull request, release and hotfix (from `release-tag-after-pull-request`) | high | a risky action, a tag is never moved |
| The Execution block after fixes (from `execution-block-after-fixes`) | low | text of the skills |
| The findings commit in the clone path (from `clone-path-findings-loop`) | low | text of the skill |
| The pending requests aligned, never run (BR-6) | low | text only |

The subagents of each step run with the step's effort, passed in the call.

## Assumed decisions

- Open: the tag after a pull request. Decided: a tag-only step after the merge, the checks run again on the merge
  commit. Reason: the incorporated `release-tag-after-pull-request`.
- Open: acceptance criteria. Decided: AC-1 to AC-6, derived from the BRs. Reason: the ideas bring the rules.

---

Incorporated on 2026-12-05 into `git-flow` (decision E-1 of `maintainers/plans/git-flow.md`); not run on its own.
BR-1 and BR-2 are kept by the publication of `/caw-promote main` and `/caw-bugfix` (the branch and the tag pushed only
on the commit the checks judged, with the tag checked first); BR-3 by the flow's refusal of a protected branch, with
nothing moved or tagged; BR-4 and BR-5 by `.claude/skills/caw-merge/SKILL.md` "Fixes and findings after phase 1"; BR-6
by the pending requests aligned in text by `git-flow`.
