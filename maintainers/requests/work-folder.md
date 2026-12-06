# Functional request: `.work/` for what must not be deleted, `tmp/` only for the disposable

**Project:** claude-cli-agents-workspace

This prompt is a development environment; our only concern is the security of the data.

**State:** ready. **Where it runs:** a work clone of this repository; it changes the product (`workspace/`) and the
maintenance (`CLAUDE.md`, `.claude/`, `tests/`, `docs/`). Design: `maintainers/plans/work-folder.md` (decisions D-1
to D-6). Source: the owner, 2026-12-06.

## 1. Objective

`tmp/` can be deleted at any time with no loss, in the maintenance and in every installed workspace. What exists
nowhere else (work clones, worktrees, a stopped stage's `request.md`, private analyses, draft requests, loose notes)
lives in a new git-ignored `.work/`. The change is a direct replacement of the important paths, and the root moves its
existing content once, by a temporary script the owner runs with the other sessions stopped.

## 3. Business rules

- BR-1: the criterion, written once in the product's rules and inherited by the maintenance's layers: `.work/` holds
  what exists nowhere else (an unpushed commit, an uncommitted text, a work clone); `tmp/` holds only temporary
  actions whose deletion affects neither the maintainer nor an installed product.
- BR-2: every important path `tmp/<x>` becomes `.work/<x>`, with the same subfolder name (`tmp/work/` becomes
  `.work/work/`, `tmp/request.md` becomes `.work/request.md`) (assumed decision). The list of paths that move is
  checked against the real use at implementation and again right before the merge; the candidates are in the plan's
  "Desenho" item 3. Paths of the test scenarios that live inside a temporary root stay as they are.
- BR-3: in the product, `.work` joins the writable folders of an installed workspace (in `workspace/scripts/aiwp.sh`
  and in the list of `.claude/rules/product.md`, which must say the same) and its `.gitignore`; at the root, `.work/`
  joins the `.gitignore`, and the `claudeMdExcludes`, the clone edit permission of `.claude/settings.json` and the
  no-prompt trail of `CLAUDE.md` follow the new path.
- BR-4: the root migration is a temporary script, run once by the owner with every other session stopped: it moves to
  `.work/` what BR-2's list marks, rewrites the hooks path of each moved clone to its new place, moves each linked
  worktree with `git worktree move` (or repairs it right after the move with `git worktree repair`) so its main
  repository still knows it, checks each clone and worktree (status, branch, hooks) and lists what it moved; it
  deletes nothing and refuses to overwrite a path that exists in `.work/`. It does not stay in the repository after
  the migration.
- BR-5: an installed workspace updated to this version gets the same move, the same hooks path rewrite and the same
  worktree move or repair, so its clones and worktrees keep working with their hooks and their main repositories.
- BR-6: `/import-workspace` reads the work clones of an older workspace in both places (`tmp/work/` and `.work/work/`)
  (assumed decision); `aiwp remove` reads `.work/`.
- BR-7: a branch open during this request that is merged after it brings `developer` in before its tests and applies
  the same replacement to its new lines that still name an old path (assumed decision).

## 4. Acceptance criteria

- AC-1: Given the repository after the merge, when the important paths of BR-2's list are searched in the product and
  the maintenance, then none is found outside the test scenarios, the migration note and the reading of an older
  workspace (BR-6).
- AC-2: Given a root with open clones in `tmp/work/`, when the migration script runs, then each clone is in
  `.work/work/`, a commit in it runs its hooks (the push and the terms scan) and `bash tests/caw-work.sh status` lists
  it; nothing was deleted.
- AC-3: Given the root after the migration, when `tmp/` is deleted in full, then `bash tests/caw-work.sh open`,
  `status`, `/caw-merge` and the open clones work, and no work is lost.
- AC-4: Given a test installation with a work clone in `tmp/work/` and a worktree in `tmp/worktrees/` holding an
  uncommitted change, when it is updated to this version, then the clone is in `.work/work/` with working hooks, the
  worktree is in `.work/worktrees/` with its change and listed by `git worktree list` of its repository, and deleting
  `tmp/` loses nothing.
- AC-5: Given an older workspace with clones in `tmp/work/`, when `/import-workspace` reads it, then it finds them.

## 7. Out of scope

- An automatic cleanup of `tmp/`, a guard that protects `.work/`, a check that refuses a new `tmp/work` in the code
  (the owner declined them: the migration runs once).
- Restructuring `.work/` beyond the direct replacement.

## 11. Steps and effort

| Step | Profile | Effort | Why |
| --- | --- | --- | --- |
| Product: the criterion, the replacement (guards, `aiwp-cmds.sh`, `/import-workspace`, skills, rules, docs), the writable list, the `.gitignore`, the move at update | developer | high | hooks, guards and the installer |
| Maintenance: the layers, `.claude/rules/product.md`, `tests/`, `.claude/settings.json`, `CLAUDE.md`, `docs/` | developer | high | the root hooks and the session's permissions |
| The temporary root migration script and its rehearsal on a copy, then the test installation (AC-4) | developer | high | moves clones with unpushed work |

The subagents of each step run with the step's effort, passed in the call.

## Assumed decisions

- Open: the inner structure of `.work/`. Decided: `tmp/<x>` becomes `.work/<x>`, same subfolder names. Reason: a
  direct replacement, read in the diff as one.
- Open: the branches open during the request. Decided: moved by the script; merged later, they bring `developer` and
  get the same replacement. Reason: no dual support to remove later.
- Open: the reading of an older workspace. Decided: `/import-workspace` reads both places. Reason: its source can be
  older than this change.
- Open: acceptance criteria. Decided: AC-1 to AC-5, derived from the BRs. Reason: the plan brings only the rules.

## Authorizations

- Authorized: the temporary script moves the root's open clones and notes from `tmp/` to `.work/`. Reason: the owner
  runs it once, with the other sessions stopped.
