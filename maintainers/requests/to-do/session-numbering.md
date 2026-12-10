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
