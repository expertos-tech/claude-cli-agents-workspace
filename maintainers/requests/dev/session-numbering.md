# Functional request: the numbered session name counts only the numbered sessions open

**Session:** rq-session-numbering | rq-numbered-names

This prompt is a development environment; our only concern is the security of the data.

A fix of the numbered session names (`caw-NN` in the maintenance, `ai-workspace-NN` in an installed workspace),
item 1 of the draft plan `product-use-fixes`. The owner, 2026-12-09: "agora não tem nenhuma caw-xx então ao abrir uma
nova deveria ser 01"; "mudou de nome, muda o registro". Seen that day: the running sessions of the machine showed no
`caw-` name in Claude Code's registry, one of them shown as `claude-cli-agents-workspace-4f` while the store of
session names still held `caw-08` for it, so a new session would get `caw-09`.

## 1. Objective

A new session takes the number right after the numbered sessions really open, as the person sees them, and `01` when
none is open: a name the session no longer has never keeps the count going.

## 3. Business rules

- BR-1: A new numbered name (`startup`, `fork`, and the first prompt after `/clear`) is one more than the highest
  number among the running sessions whose name is numbered; none: `01`. It is never the name of another running
  session. After `/clear` it stays higher than the name the session had, as today.
- BR-2: In the count of the numbered names, for a running session that Claude Code's registry shows with a name, the
  registry's name is the one that counts; the name the store keeps for it counts only while the registry does not show
  it yet (the grace after it was written). With no registry at all: as today. The names held against the other names
  (`rq-`, `fix-`, `plan-`, `new-rq-`, the release names) stay as today.
- BR-3: When the hook fires in a session whose current title differs from the name the store applied for it (changed
  by `/rename` or by Claude Code), the store follows that title and keeps no older name for it; the title is left as
  it is.
- BR-4: One implementation in the product; the maintenance gets it through its profile, with no logic of its own.

## 4. Acceptance criteria

- AC-1: Given running sessions whose registry names are `rq-a-b`, `fix-c-d` and `claude-cli-agents-workspace-4f`, the
  store holding `caw-08` applied for the last one, when a new session starts, then it is named `caw-01`
  (`ai-workspace-01` with the product's profile).
- AC-2: Given running sessions named `caw-03` and `caw-05`, when a new session starts, then it is named `caw-06`.
- AC-3: Given a session the registry does not show yet whose store name `caw-02` was written within the grace, when a
  new session starts, then it is named `caw-03`.
- AC-4: Given a session whose store applied `caw-08` and whose prompt carries the title
  `claude-cli-agents-workspace-4f`, when the hook fires, then the store no longer holds `caw-08` for it and no title is
  set.

## 7. Out of scope

- The names `rq-`, `fix-`, `plan-`, `new-rq-`, the release names and the rename trigger.
- The other items of the plan `product-use-fixes`.

## 11. Steps and effort

### step1: the count of the numbered names and the store that follows a changed title

Why: the hook of the mandatory core and a bug in code that exists. Covers: BR-1 to BR-4, AC-1 to AC-4. Proofs:
`python3 tests/test-caw-session-name.py`, `bash tests/check.sh --part product --base origin/developer
--i18n-pending`, and `bash tests/test-install.sh` (its area holds `workspace/scripts/session-title.py`; it runs in
the owner's terminal, since the git facade of a session refuses its tag).

## Assumed decisions

- Open: the size. Decided: feature, one step. Reason: two behaviors to prove and the proofs of the step.
- Open: the rule of the number. Decided: the highest open plus one, `01` with none (BR-1). Reason: the owner's words;
  the plan's "lowest free number" proposal is left out.
- Open: which name counts for a running session. Decided: the registry's (BR-2). Reason: the owner's example; this
  overturns the plan's "use the name the store applied".
- Open: the criticality. Decided: low, priority low. Reason: naming, by the scale of `/draft-prompt`.
- Open: acceptance criteria. Decided: AC-1 to AC-4, from the BRs and the owner's example. Reason: the ideas bring the
  rules and one case.

## Execution

Merged into `developer` by `/caw-merge` on 2026-12-10, from `fix/session-numbering`.

### Done

- step1, 2d10e10 `fix(scripts): number a new session after the numbered sessions open`: `session-rename.py` gains
  `numbered_names` (the names that count for the number: the registry's name of each other running session, and a
  store name only within the grace or for a session the registry shows with no name; no registry: as before) and
  `store_names`; `numbered_name` takes those names, gives `01` with none, and skips a number another running session
  still holds (`running_names`). `session-title.py` counts with them and follows a title changed outside the hook
  (`follow_title`: the store keeps that title, a title the workspace could not give keeps no name, the life stays, not
  while a wanted name waits). The docstrings, `workspace/scripts/README.md` and `workspace/docs/usage.md` say the new
  rule. Tests: AC-1 to AC-4 and the skip and the `/clear` cases in `test_session_title.py`, `numbered_name` in
  `test_session_rename.py`, `caw-01` and the followed title through the wrapper in `tests/test-caw-session-name.py`.
- 12d5237 `chore(requests): session-numbering step1 done`; 42d740e and 655e6fd, merges of `developer`; the
  changelogs: a patch group "Session names: fixes and adjustments" right above the group "Session names" in both (the
  owner's form of 33cc362 for a fix that keeps the same use), in place of the first adjustment of the original entries
  in f578609, which the second merge of `developer` had doubled in `workspace/CHANGELOG.md`.

### Deviations and decisions while running

- `test_a_name_the_registry_does_not_show_yet_counts_for_a_while` asserted the old rule (s2 shown as `02` in the
  registry, an old `09` in its store gave `10`); by BR-2 it now gives `04`.
- BR-1 "never the name of another running session": the count follows BR-2, then the number moves up while a name the
  running sessions hold (the registry plus the store, as before) has it, so a session whose title changed and has not
  fired the hook since never gets its old number given again.
- BR-3 holds at any firing of the hook with a state and no wanted name: a wanted name is applied by that same firing,
  so following the title there would only be undone.

### Acceptance criteria

- AC-1: proven by `test_only_the_numbered_sessions_open_count_and_none_gives_01` (`ai-workspace-01`) and
  `test_only_the_caw_sessions_open_count_and_the_store_follows_a_changed_title` of `tests/test-caw-session-name.py`
  (`caw-01`).
- AC-2: proven by `test_the_highest_numbered_session_open_gives_the_next`.
- AC-3: proven by `test_a_store_name_within_the_grace_counts_until_the_registry_shows_it`.
- AC-4: proven by `test_the_store_follows_a_title_changed_outside_the_hook` and the wrapper test above.

### Warnings

- None in the stage.
- The qa at the merge (claude-opus-5-5, high, read only): APPROVED, no finding; AC-1 to AC-4 each traced to a test that
  fails when its rule breaks, and the regressions of `resume`, `compact`, `fork`, a wanted name and the other names
  pass.
- The review (reviewer, claude-opus-5-5, medium, on 13ff5da): APPROVED, no BLOCKER, no WARNING, no FIX; every change
  of the range a consequence of BR-1 to BR-3 or of the merge, nothing lost. No warnings board.

### Checks

- Recorded in the execution record of the clone: during the stage, on the changes before 2d10e10 was committed,
  `python3 -m unittest discover -s workspace/scripts/tests -p test_session_*.py` (115 OK), `python3
  tests/test-caw-session-name.py` (13 OK) and `bash tests/check.sh --part product --base origin/developer
  --i18n-pending` (pass); on 2d10e10, `bash tests/test-install.sh` (pass, run by the owner in a terminal through `bash
  tests/caw-work.sh run`).
- Phase 1, `bash tests/check.sh --merge --base origin/developer --i18n-pending`, passed on bd65dd2 and ran there again
  `caw-session-name` and `product-gate` (both pass), since their earlier passes were recorded before the commit; it
  passed again on 13ff5da, after the second merge of `developer`, reading those passes. The last phase 1 runs on the
  commit that holds this block, the one phase 2 merges.
