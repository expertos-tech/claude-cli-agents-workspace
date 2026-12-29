# The flow's remote by parameter: no library of the git flow names `origin`

**Session:** rq-flow-remote | rq-remote-parameter

This prompt is a development environment; our only concern is the security of the data.

## 1. Objective

Every library of the git flow (the product's `workspace/scripts/lib/flow-*.sh`, `flow-*.py`, `aiwp-flow.sh`, and the
maintenance's `scripts/lib/flow.sh`) names the remote `origin` in its fetches, pushes, reads and pull requests. A
repository whose remote has another name cannot run the flow, and the rule that no library holds a branch, a place or
a remote by name is not met. After this request the remote enters by one parameter, read from the flow's table or the
entry's profile, and the flow behaves as today when that parameter is `origin`. Source: the bugfix flow's step4 left
the remote out of its scope (owner, 2026-12-14), as its steps 2 and 3 had recorded it pending.

## 3. Business rules

- BR-1: The flow reads the name of the remote from one parameter, the entry's profile first, else the flow's table
  (`workspace/scripts/git-flow.json`), else `origin`; no library of the flow writes the name itself. One place holds
  that default.
- BR-2: With the remote `origin` and no parameter, every command of the flow (promotions, the production, the cycle
  close, a fix, its way down, the regularization, the adoption, the closing check, the project state and the session
  title) gives the same refs, tags and output as today.
- BR-3: The maintenance takes the product's parameter and its reading; it never copies them.

## 4. Acceptance criteria

- AC-1: Given a test repository whose only remote is named `upstream` and a parameter naming it, when `promote qa`,
  a fix's publication and its way down run, then every fetch, push and read goes to `upstream` and the run succeeds.
- AC-2: Given the remote `origin` and no parameter, when the same commands run, then their refs, tags and output are
  those of today.
- AC-3: Given the libraries of the flow, when the check of names runs, then the literal `origin` appears only in the
  one default of BR-1.

## 7. Out of scope

- The standalone scripts project (`scripts/`): its own flow.
- Renaming the remote of an installed workspace or of this repository.

## Depends on

- `bugfix-flow`: the push one ref at a time, the records of a fix's end and the single order it builds, the code this
  request parameterizes.

## 11. Steps and effort

### step1: the product's flow reads its remote from one parameter

Why: the libraries are the product's; the maintenance runs them. Covers: BR-1, BR-2, AC-1 to AC-3 in `workspace/`.
Tests: what `execute-before-commit.sh` names.

### step2: the maintenance takes the product's remote

Why: `scripts/lib/flow.sh` names `origin` on its own. Covers: BR-3, and AC-2 and AC-3 in `tests/`. Tests: what
`execute-before-commit.sh` names.
