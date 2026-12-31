# 0006 The git flow developer → qa → main

Status: accepted

## Context

Every repository of `projects/` had two permanent branches. `developer` took the work through the gate (`/merge`);
`main` moved by `/merge --main <project>`, a release that dated the `CHANGELOG.md` and tagged `vX.Y.Z`, and by
`/merge --hotfix`, a patch fixed from `main` and merged down into `developer`. There was no branch for what a QA
environment runs: a candidate was homologated from `developer`, which kept moving, or from a release branch made by
hand, so production was not always the code that had been homologated. `/merge` carried three modes in its
parameters, a fix of homologation had no way at all, and the session decided the base of a branch, the order of a
way down and the version of a release, with confirmations at each step that the person answered without new
information.

## Options

1. Keep two branches and homologate from `developer` or a tag of it: no new branch, but homologation never has a
   stable branch to fix, and production is not proven to be the homologated code.
2. A full git-flow with `release/*` and `hotfix/*` branches per version: known, but one branch per version to keep,
   with merges in several directions and the session choosing among them.
3. Three permanent branches, `developer` → `qa` → `main`, with release candidates on `qa`, a fix per environment that
   goes back down in a chain, and every decision of the flow made by scripts from one table.

## Decision

Option 3.

- The permanent branches are `developer`, `qa` and `main`. One table (`scripts/git-flow.json`, read through
  `python3 -I scripts/git-flow.py table`) gives, for each branch type, its base and its one destination: an ordinary
  branch from and into `developer`; `fix-qa/` from and into `qa`; `fix-main/` from and into `main`; the steps of a
  way down, `fix-main-<sha>/` into `qa` and `fix-qa-<sha>/` into `developer`. No rule or skill copies the table.
- `/merge` takes no parameter and goes only into the destination of its branch. `/promote qa` takes `developer` to
  `qa` as a candidate `vX.Y.Z-rc.N`; `/promote main` takes the homologated candidate to `main` as `vX.Y.Z`, by a
  fast-forward, then closes the cycle on `qa` and `developer`. `/bugfix qa` and `/bugfix main` open and work a fix
  from the last version of their branch, publishing nothing; `/bugfix --merge` publishes it as a candidate or a patch
  in every repository of the fix or in none, after one review of all of them, and takes it down `main` → `qa` →
  `developer` with no review on the way, then closes its works; a way down left pending blocks nothing. The version of a fix, of each lower branch on its
  way down and the descent tag of the lowest one are computed by the scripts (`rules/skills/bugfix/SKILL.md`).
- `CHANGELOG.md` keeps `## [Unreleased]` with no number during development; the promotion or the fix sets the version
  (a candidate renamed in place, then consolidated in the final). An older `## [X.Y.Z] - Unreleased` is read as
  `Unreleased`.
- Three locks hold the flow inside a Claude Code session: the branch base, the merge lock (a branch brings only its
  own commits) and the lock of the protected branches (no session moves `developer`, `qa`, `main` or a tag outside the
  flow's scripts), enforced by a git facade, `guard-bash`, `guard-write` and the hooks of the clones. There is no
  release of the locks inside a session; an exceptional operation runs in a terminal outside Claude Code.
- `/merge`, `/promote` and `/bugfix` are the human's orders. Under one, its branches, merges, pushes and tags run with
  no question in between. The flow deploys nothing: a deploy from the tag it returns is done by the human, or by the
  session when they ask (`rules/git.md` "Publications and deploys").
- An installed workspace adopts the flow through `/normalize-projects` (`migrations/0.2.0.md`): `qa` created on the
  remote of each repository, on the code published in QA when reading finds it, else on the tip of `main`, after the
  person confirms; `main` never moves and no history is rewritten. A fix on `main` that never reached `developer` is
  recorded for the person's `/bugfix --merge <work>`.

## Reason

Production becomes exactly the candidate that was homologated, homologation gets a branch that can be fixed, and the
session stops deciding what a table can decide. The orders stay with the human, and the confirmations that carried no
information go away: the locks, not the questions, keep a mistake from moving a base.

## Consequences

- `--main`, `--hotfix` and `--sweep` of `/merge`, `aiwp-cmds.sh release` and `hotfix*` are gone; a clone of the old
  flow is refused by the gate with the way out (close it and open it again).
- A protected `main` gets a pull request at `/promote main`; a protected `qa` makes `/promote qa` stop with nothing
  moved. The protection is read on the server, never tested with a push.
- Within one operating-system user, the locks guard against the mistakes of a session, not against a determined
  process outside it; the remote's protection is the last line.
- The listing of stalled operations, `/merge-sweep`, comes with a later version.

## Change history

2026-12-30 — the deploy from the tag is no longer only the human's: the session does the publication or the deploy a request or the person asks for — a request that asked for one could not be finished — the owner
