# Functional request: session names in the maintenance sessions too

**Project:** claude-cli-agents-workspace

This prompt is a development environment; our only concern is the security of the data.

**State:** ready. Size: feature. Design: `maintainers/plans/session-names.md`, whose exclusion of the maintenance
sessions this request lifts. Source: the owner, 2026-12-06: a maintenance session starts with no numbered name and
keeps its name when a request starts. Runs before `index-json` by the owner's decision (2026-12-06): `index-json`
moves the session hooks onto the index in its own migration, at its end.

## 1. Objective

The session names of `requests/qa/session-names.md` work the same way in an installed workspace and in the maintenance
of this repository (its root and its work clones), from one implementation in the product: a session that runs no
request has a numbered name, and the life of a request, a promotion and a fix rename it.

## 3. Business rules

- BR-1: One implementation, in `workspace/`, keeps the rules BR-1 to BR-9 of `requests/qa/session-names.md`; the
  maintenance maps its names, commands and folders onto it and never copies its logic.
- BR-2: A new maintenance session, at the root or in a clone of `tmp/work/`, is named `caw-NN` (assumed decision);
  `/clear`, resume and compact behave as the product's BR-1.
- BR-3: `/caw-request <name>` names the session `rq-<words>`, its closing board `rq-done-<words>`, and `/caw-merge`
  `rq-closed-<words>`, the request found in `maintainers/requests/`, `doing/` or `qa/`.
- BR-4: `/caw-promote qa|main` names the session `caw-release-<environment>` while it runs and
  `caw-closed-release-<environment>` at its end (assumed decision); `/caw-bugfix qa|main` names it as the product's
  BR-4b (`fix-`, `fix-done-`, `fix-closed-`).
- BR-5: `/caw-new-request` writes the `**Session:**` line with two suggestions, as `/new-request` does.
- BR-6: A name given is never the name of another running session on the machine: root, clone or installed workspace.
- BR-7: In an installed workspace nothing a user sees changes: the same names at the same moments (assumed decision).
- BR-8: In the maintenance only the names run: the other jobs of the product hook (the orders of `/merge`, `/promote`
  and `/bugfix`, the project warnings) do not, since `tests/caw-order.py` already records the owner's orders.

## 4. Acceptance criteria

- AC-1: Given a new session at the root and another in a clone, when they start, then both are `caw-NN`, with
  different numbers.
- AC-2: Given `/caw-request <name>`, then the session is `rq-<words>`, `rq-done-<words>` at its closing board, and
  `rq-closed-<words>` after `/caw-merge`, also from a session that did not run the request.
- AC-3: Given `/caw-promote qa`, then the session is `caw-release-qa` while it runs and `caw-closed-release-qa` at
  its end; given `/caw-bugfix main` with a description, then it is `fix-<words>`.
- AC-4: Given `/caw-new-request`, then the request it writes carries the `**Session:**` line with two different
  suggestions.
- AC-5: Given a test installation, then the acceptance criteria of `requests/qa/session-names.md` still hold, AC-1
  and AC-4 in real sessions.
- AC-6: Given a maintenance session, when the owner types a command, then the product hook records no order and shows
  no project warning.

## 7. Out of scope

- Moving `requests/qa/session-names.md`: it follows its lifecycle to `done/`.
- A `caw-` counterpart of `/rename-workspace`.
- The parent session name in subagent labels (`workflow-agent-session-name.md`).

## 11. Steps and effort

| Step | Profile | Effort | Why |
| --- | --- | --- | --- |
| 1. The product's naming serves both sides, unchanged in an installed workspace | developer | high | a hook of the mandatory core |
| 2. The maintenance names: root, clones and the `caw-` skills | developer | high | a hook of the root |

The subagents of each step run with the step's effort, passed in the call.

## Assumed decisions

- Open: the numbered and release names in the maintenance. Decided: `caw-NN`, `caw-release-<environment>`,
  `caw-closed-release-<environment>`. Reason: the session list tells a maintenance session from a workspace's.
- Open: the effect on the product. Decided: none a user sees; its logic becomes the one both sides use, proved again
  in a test installation. Reason: the product already names its sessions (`session-names`, in qa).
- Open: `/rename-workspace` in the maintenance. Decided: no counterpart. Reason: the ideas do not ask for it.
- Open: acceptance criteria. Decided: AC-1 to AC-6, derived from the BRs. Reason: the ideas bring only the goal.

---

## Execution — 2026-12-06, merged into developer

- **Done:** step 1 (effort high): `workspace/scripts/session-rename.py` gains a `Profile` (the numbered, release and
  closed-release names, the commands that name a session, the request folders, the rename command, the store), its
  defaults an installed workspace's; `session-title.py` reads it; the running sessions are every live session of
  Claude Code's registry, whatever its folder (BR-6) (63be8b4). Step 2 (effort high): `tests/caw-session-name.py`,
  the thin wrapper that gives the maintenance's profile (`caw-NN`, `/caw-request`, `caw-release-<environment>`,
  `/caw-bugfix`, `maintainers/requests/`, one store at the main root) and runs the product's `title_for` alone and its
  rename; registered in `.claude/settings.json` at every SessionStart source and each prompt, with allow rules for
  `done`, `closed` and `text`; its suite `tests/test-caw-session-name.py` in `tests/check.sh` (67a385f). The layers of
  `/caw-request`, `/caw-merge`, `/caw-promote`, `/caw-bugfix` and `/caw-new-request` follow the product's session
  name, mapped; `CLAUDE.md` and `docs/maintenance.md` (5f3a00d). `/bugfix` of the product gives `fix-done-<words>`
  right before its publication, and `/caw-bugfix` maps it (823bbbf, W-2 of the stage's board). Changelogs (a8f366f).
  At the merge: `origin/developer` merged in (01747ed); the check tree of `tests/test-caw-work.sh` stubs the new suite
  (b5d2e0d); the tests of the request lookups, of `/caw-bugfix <file>.md` and of the kept `caw-NN`, the scripts README
  and a docstring (b744e29, W-2 of the merge's board).
- **Decisions:** the profile lives in `session-rename.py` (the store), so `session-title.py` loads it as before; the
  maintenance finds the main root through `main_root_of_clone` of `tests/caw-session-index.py`, not a copy; a
  `/caw-promote` takes no project, so its release words are the environment.
- **Deviations:** `tests/caw-session-name.py` holds both the hook and the rename (one wrapper), where the product has
  two scripts.
- **Acceptance criteria:** AC-1 proven: by the scenarios of `tests/test-caw-session-name.py` (root and clone, one
  store) and in real headless sessions in the work clone (`caw-01`, then `caw-02` and `caw-03` for two sessions
  started together, in the main root's store); a real session at the root pending: the root's settings get the hook
  with this merge. AC-2, AC-3 and AC-6 proven by the scenarios of `tests/test-caw-session-name.py`, their real
  sessions not run. AC-4 by the text of `/caw-new-request` (the product's step), not run. AC-5 proven in part: the
  owner's `bash tests/test-install.sh` in a terminal (the git facade refuses it inside a session) passed every check
  on the snapshot of this branch, and in that installation two headless sessions started together got
  `ai-workspace-01` and `ai-workspace-02` (AC-1 of `session-names`); AC-4 of `session-names` there only by its
  scenarios (W-3 of the merge's board).
- **Checks:** `python3 workspace/scripts/tests/test_session_title.py` (62 OK), `test_session_rename.py` (17 OK),
  `python3 tests/test-caw-session-name.py` (10 OK), ruff and shellcheck clean; the merge's
  `bash tests/check.sh --base origin/developer --i18n-pending`: its result on the sha merged is in the summary of the
  merge (a first run failed: the stub missing in the check tree of `test-caw-work.sh`, fixed in b5d2e0d, and the
  facade test of `test-caw-guard.sh`, fixed on `developer` by 88ced5a and 6047818, merged in 01747ed);
  `bash tests/test-install.sh`: result PASS, run by the owner in a terminal (above); `origin/developer` merged in
  again (6d0e102) before the last run.
- **Warnings:** the stage's board: W-1 (names unique across the machine, also in an installed workspace) accept;
  W-2 (`fix-done-` never applied by `/bugfix`) fix in 823bbbf. The merge's board (qa and review, no BLOCKER): W-1
  (the project warning of `/request` lost when `session-rename.py` fails to load, in an installed workspace only)
  accept; W-2 (untested lookups and kept number, a stale README row and docstring) fix in b744e29; W-3 (AC-5 and the
  test installation of a changed hook) fix: the owner ran `bash tests/test-install.sh` in a terminal, PASS.
- **Left:** nothing.
