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

---

## Execution — 2026-12-06, merged into developer

- **Done, by step:** Step 1 (effort high, the product): the criterion in `workspace/rules/rules.md` "Workspace
  layout" and `workspace/rules/git.md` "Work area"; `tmp/work`, `tmp/worktrees`, `tmp/request.md`, `tmp/normalize`
  and `tmp/custom-repos/undone` become `.work/<same name>` in the scripts, guards, facade, skills, rules and docs;
  `.work` in `AIWP_WRITABLE_ROOT`, the `.gitignore`, `claudeMdExcludes`, the `validate.sh` skips and
  `gitleaks-root.toml`; the new `workspace/scripts/work-folder.py` (the move at `aiwp update`, with its tests) (2cb7136).
  Step 2 (effort high, the maintenance): `tests/caw-work.sh` opens clones in `.work/work/`; the root guard, the git
  facade, the session index, the session names, the question-format hook and the flow's `order_root` find the main
  root from `.work/work`; `/caw-request` reads `.work/request.md`, `.work/requests/` and `.work/`; `CLAUDE.md`, the
  layers, agents, skills, `docs/`, `.gitignore`, `.claude/settings.json` (`claudeMdExcludes`, `Edit(/.work/work/**)`)
  and the pending requests follow (df731e3); `origin/developer` merged in, its new lines of `session-title.py`
  replaced (26d84b6) and the maintenance-profile fixture of `test_session_title.py` (e7db06e), BR-7. W-2 of the
  stage's board: `tmp/deploy`, `tmp/playground`, `tmp/flow` and the root's `tmp/deploy-main` also go to `.work/`,
  moved at update with an `attention:` line for a deploy or a playground in use (d5f933b). Step 3 (effort high): the
  temporary root migration script `tmp/migrate-work-folder.sh` (outside the repository: a thin wrapper of
  `work-folder.py` with the root's list `work`, `request.md`, `requests`, `analyses`, `pending-requests`, `*.md`), its
  rehearsal on a copy of the root, and the owner's AC-4 run of a test installation. Changelogs (5e4f231). At the merge:
  `origin/developer` merged in again with `session-rename-now` (898e9e7), the README's QA table conflict resolved
  keeping both rows; no old path in the lines it brought (BR-7). Then, by the owner's decision at the merge's
  board, each folder of `.work/` is named by what it holds (d8d4c1c): `.work/clones/` (was `.work/work/`), `.work/merges/`
  (out of the clones' folder), `.work/undone-repos/`, `.work/playgrounds/`, `.work/release-tests/` (was `.work/flow/`),
  and the root's loose notes in `.work/notes/`; `work-folder.py` takes `--path <old>[=<new>]`; the root migration
  script maps `work/merges=merges`, `work=clones`, `*.md=notes`. Below, a `.work/work` or `.work/flow` written before
  that commit reads as its new name. `origin/developer` merged in a third time, with `aiwp-remove-v2`
  (documents only, already on the new names) (7c945a3).
- **Decisions:** the product's list, case by case: `tmp/qa/`, `tmp/run-tools/`, `tmp/custom-repos.<random>/` and
  `tmp/import-*` stay in `tmp/` (regenerated); at the root `tmp/test-install/`, `tmp/import-*`, `tmp/iw-*`, `tmp/nr-*`,
  `tmp/proof/`, `tmp/baselines/`, `tmp/review-fixtures/`, the logs and the clone's `tmp/caw-commit-msg.txt` stay.
  A plain folder whose target exists is merged entry by entry (reruns); any other existing target is refused. No dual
  support: the root's hooks and `caw-work.sh` recognize clones only in `.work/work/`, so the root migration runs right
  after this merge. `aiwp remove` does not exist yet: nothing to change for BR-6. The settings keep `Edit(/.work/work/**)`
  only, no rule for all of `.work/**`.
- **Deviations:** the root migration script is not committed (BR-4: it does not stay); W-2 widened the list beyond
  the plan's candidates; BR-2's "same subfolder name" replaced by names by purpose (the owner, at the merge).
- **Acceptance criteria:** AC-1 proven: `grep` of the moved paths in the product and the maintenance finds them only
  in the move script and its tests, the reading of an older workspace (`/import-workspace`, `measure.py`), the update
  help and `docs/usage.md`'s migration sentence, and the history the owner kept (W-3). AC-2 proven on a copy of the
  root (every remote a local bare repository): the open clones moved to `.work/clones/` (rehearsed again after d8d4c1c with the four open clones: `core.hooksPath` rewritten, loose notes to `.work/notes/`, `request.md` kept, no refusal) with their absolute
  `core.hooksPath` rewritten, their uncommitted changes kept (23 in one), a commit in a moved clone ran its hooks and
  pushed, `bash tests/caw-work.sh status` listed them; nothing deleted. AC-3 proven on the same copy: after
  `rm -rf tmp`, `status` and `open` worked; `/caw-merge` itself not run there. AC-4 proven: the owner's
  `bash tmp/ac4-work-folder.sh` in a terminal: `tests/test-install.sh` PASS (with `writable folder .work`), then
  `aiwp update` 0.1.0 -> 0.1.1 moved the clone, the worktree and `request.md`, no `attention:` line, and with `tmp/`
  emptied: the unpushed commit kept, the hooks path followed, a commit ran the hook, the worktree listed at
  `.work/worktrees` with its change, also after `git worktree prune` (13 checks, 0 failed); run again by the owner on
  6a2f5fd, after the names by purpose: the clone to `.work/clones/`, the same 13 checks, 0 failed. AC-5 proven by the
  `/import-workspace` scenario of `test_workspace_import.py`.
- **Checks:** the suites of the difference: product 14 shell suites and 10 Python test files, `test_work_folder.py`,
  `aiwp-update`, `playground`, `aiwp-cmds`, git-flow `promote`, `bugfix` and `production` (the last failed once across
  midnight UTC on a date comparison, then passed alone); maintenance `test-caw-work.sh` (74), `test-caw-guard.sh` (12),
  `test-caw-session-index.sh` (21), `test-caw-session-name.py` (10), `test-caw-ask-question-format.py` (21),
  `test-caw-layers.sh` (35); `validate.sh --only shell,python,markdown` on the changed files. Known and not of this
  change: `aiwp`'s `test_install_warns_about_docker_and_claude` fails with rc 127 on `developer` too, inside a
  session only (its restricted `PATH` has no `bash`, and the session's git facade, a bash script, comes first): the
  owner's `bash workspace/scripts/tests/aiwp/test-aiwp.sh` in a terminal on 6a2f5fd: 57 run, 0 failed checks; inside a session
  the git facade refuses the tag of `tests/test-install.sh` (run by the owner in a terminal). The merge's
  `bash tests/check.sh --base origin/developer --i18n-pending`: its result on the sha merged is in the merge's summary.
- **Warnings:** the stage's board: W-1 (`aiwp rollback` does not move `.work/` back) accept: the owner runs the
  migration's dry run first, the script is deterministic, a follow-up script if anything is missing, and it is
  deleted after the run; W-2 (`tmp/deploy`, `tmp/playground`, `tmp/flow` in use) fix in d5f933b; W-3 (the old paths
  in the history: plans, `qa/`, `done/`, decision records, changelogs, `i18n/`) accept: history stays history. The
  merge's board (qa: no BLOCKER, five warnings; review: APPROVED_WITH_WARNINGS, four warnings, merged into four): W-1
  (a refused move keeps `aiwp update` at exit 0, untested) accept; W-2 (no negative test that `tmp/work` is no clone)
  fix in d8d4c1c; W-3 (AC-3 partly proven: `/caw-merge` after deleting `tmp/` and `order_root` from a clone) accept: the
  first real use after the migration proves it, a failure fails closed; W-4 (no check of the root `.gitignore`,
  `claudeMdExcludes` and the clone edit rule) fix in d8d4c1c (`check_work_folder` of `tests/lib/layers.sh`), with the
  names by purpose.
- **Left:** the owner, right after this merge, with every other session stopped and in a terminal:
  `bash tmp/migrate-work-folder.sh --dry-run`, then `bash tmp/migrate-work-folder.sh`, then delete it and
  `tmp/ac4-work-folder.sh`.
