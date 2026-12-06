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
