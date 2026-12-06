# Functional request: plans and requests on a work branch

**Project:** claude-cli-agents-workspace

This prompt is a development environment; our only concern is the security of the data.

**State:** ready. **Where it runs:** a work clone of this repository; it changes the maintenance (`.claude/skills/`,
`.claude/rules/`, `CLAUDE.md`) and the product (`workspace/rules/skills/`, `workspace/rules/`). Design:
`maintainers/plans/plans-and-requests-branch.md` (decisions D-1 to D-6). Source: the owner, 2026-12-04.

## 1. Objective

Writing a plan or a request follows the same flow as any task: a work branch named from its context, commits there,
and the merge by the review. No action of the maintenance or of the product leaves a file uncommitted or off the
remote at a root on `developer` or `main` (and `qa`, once `git-flow` exists).

## 3. Business rules

- BR-1: `/caw-draft-prompt` and `/caw-new-request` open a work clone (`docs/<slug>`, the slug from the subject)
  before their first write, write only there and commit each save by path; the clone's hooks push it. A later change
  in the same conversation reuses that clone.
- BR-2: a `/caw-new-request` from a draft plan of `/caw-draft-prompt` works on the draft's branch: the draft needs no
  merge before the request (D-3).
- BR-3: a request runs (`/caw-request`) only once it is on `origin/developer`, through `/caw-merge` of its clone
  (D-2). The summaries of both skills end with `/caw-merge` from the clone.
- BR-4: `/caw-merge` and `/caw-commit` no longer commit at the root: with no clone they refuse, saying why and
  pointing to the clone flow. The root keeps only the start and put-back commits of `bash tests/caw-work.sh`.
- BR-5: in the product, `/draft-prompt` and `/new-request` write in a work clone of `custom/` on a work branch and
  reach `custom/` through `/merge`, never committing in the checkout of `custom/` (D-4).
- BR-6: no hook or check warns about loose files; what escapes the flow is left to the human (D-5, D-6).

## 4. Acceptance criteria

- AC-1: Given a clean root on `developer`, when `/caw-draft-prompt` then `/caw-new-request` run on one subject, then
  the root stays clean, both files are committed on one work branch pushed to the remote, and nothing reached
  `developer`.
- AC-2: Given that branch, when `/caw-merge` runs from its clone, then the plan and the request are on
  `origin/developer` and `/caw-request <name>` accepts the request.
- AC-3: Given no clone, when `/caw-merge` or `/caw-commit` runs at the root, then it refuses and commits nothing.
- AC-4: Given an installed workspace, when `/new-request` saves a request, then the checkout of `custom/` has no new
  commit and no loose file, and the request is on a work branch of a `custom/` clone.

## 7. Out of scope

- The flow `developer → qa → main` (`maintainers/plans/git-flow.md`).
- Any hook or warning about loose files.

## 11. Steps and effort

| Step | Profile | Effort | Why |
| --- | --- | --- | --- |
| Maintenance: the two skills on a clone, `/caw-merge` and `/caw-commit` without the root mode, `git.md`, `process.md`, `CLAUDE.md` | developer | medium | clear scope |
| Product: `/draft-prompt` and `/new-request` on a clone of `custom/`, merged by `/merge` | developer | high | changes how the custom layer receives commits |

The subagents of each step run with the step's effort, passed in the call.

## Execution — 2026-12-06, merged into developer

- **Done:** the clone opened from `developer` with `feat/git-flow` merged in, by the owner's exception (plan D-7):
  4d723df, 25cdf42; then `developer` once `git-flow` reached it, 50277d0. Step 1, the maintenance (dda7a39):
  `/caw-draft-prompt` and `/caw-new-request` open or reuse a `docs/<slug>` clone before their first write and commit
  each save by path; a `/caw-new-request` from a draft plan works on the draft's branch; `/caw-request` runs a request
  only once it is on `origin/developer`; `/caw-merge` and `/caw-commit` refuse at the root with no clone;
  `.claude/rules/git.md`, `.claude/rules/process.md` and `CLAUDE.md` say so. Step 2, the product (257aabc):
  `/draft-prompt` and `/new-request` write in a clone of `custom/` on `docs/<slug>` and reach `custom/` only through
  `/merge`; `/merge` gains "Plans and requests"; `/request` reports a request still in a clone as not merged;
  `rules/git.md`, `AGENTS.md` and three docs. The exception recorded (406e537), the open warnings as an idea
  (905cfe4), changelogs (95f080e).
- **Decisions:** the owner's exception of 2026-12-06 (plan D-7): the request ran on `feat/git-flow` before it was on
  `developer`, and this merge waited for it. The message of a commit in a clone moved from `.git/CAW_COMMIT_MSG`,
  which `caw-work.sh run` refuses, to the clone's `tmp/caw-commit-msg.txt`. `/merge` of a plans-and-requests clone of
  `custom/` runs with `--docs-only`, no qa, no CHANGELOG entry and no request moved (the developer's call, W-2 of the
  stage). `open --request` still commits a hand-written request in the checkout of `custom/` (BR-5 names only the two
  skills).
- **The merge's review:** one BLOCKER, fixed: `/caw-merge` had no rule for a `docs/<slug>` clone of plans and
  requests, so it would have moved the request just written to `qa/` and AC-2 would fail; `/caw-merge` "Where the
  session is" now follows the product's "Plans and requests" for it (no request moved, no Execution block, no qa, one
  line in the root `CHANGELOG.md`). `developer` brought in again before phase 1 (3bac5c8).
- **Deviations:** none beyond the decisions above.
- **Done when:** AC-4 proven by a rehearsal with the real `aiwp-cmds.sh` and `aiwp-gate.sh` in a throwaway workspace,
  with and without a remote of `custom/`, on the code of `feat/git-flow` (`failed: 0`, run twice): `custom/` with no
  new commit and no loose file, the branch pushed by the clone's hooks, the request invisible to `/request` before
  the merge, in `custom/` after it; no lasting scenario (W-5). AC-1, AC-2 and AC-3 are skill text, read and not run
  in a real session: pending.
- **Checks:** `bash tests/check.sh --base origin/developer --i18n-pending` on the sha merged: pass (repo-terms
  skipped: no terms list; translations pending). No script, hook or installer changed: no qa, no
  `bash tests/test-install.sh`.
- **Warnings:** the stage's board, W-1 to W-6, left open by the owner as the idea
  `maintainers/requests/plans-and-requests-branch-warnings.md`, for `/caw-new-request`. The merge's board: W-1 (`/caw-profile` and
  `docs/maintenance.md` still on `developer` at the root) fix in the commit after 5858049, which also settles W-1 of
  the idea; W-2 (the refusal messages of `start`) request: W-7 of the idea; W-3 (the idea's row in round 0) fix,
  same commit; W-4 (the product changelog entry) fix in 5858049.
- **Left:** AC-1 to AC-3 in a real session; the open warnings of the idea (W-2 to W-7).
