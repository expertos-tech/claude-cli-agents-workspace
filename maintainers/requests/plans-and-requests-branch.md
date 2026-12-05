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
