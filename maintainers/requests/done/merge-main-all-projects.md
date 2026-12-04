# Functional request: /merge --main for every project at once

**Project:** claude-cli-agents-workspace

This prompt is a development environment; our only concern is the security of the data.

**State:** ready. **Where it runs:** a work clone of this repository; it changes the product
(`workspace/rules/skills/merge/SKILL.md` "Which work" and "Release", `workspace/rules/git.md` "Requests", a script of
`workspace/scripts/` with its tests, `workspace/CHANGELOG.md`) and the maintenance (`.claude/skills/caw-merge/SKILL.md`
"Release"). Source: the owner, 2026-12-01, testing a workspace of a platform, where releasing every project together
is mandatory; a bug fix found in tests. It incorporates two small requests, now in `maintainers/requests/done/` with
a note: `merge-project-name` (BR-5) and `release-per-project-proof` (AC-8). Round 0, in its own session, after
`release-main-sha-check` is on `developer`.

## 1. Objective

`/merge --main` with no project asks whether to release every project of the workspace, and `/merge --main --all`
releases them all with no question. Only what is on `developer` reaches `main`, and a single selected project with
pending work stops the whole release. Each project is versioned by its own rules, as today.

## 3. Business rules

- BR-1: `/merge --main` with no argument lists the projects of `projects/` that have an `Unreleased` section (each repo
  and its version) and asks: 1. All, 2. Choose one, 3. Cancel. `/merge --main --all` is 1 with no question.
  `/merge --main <project>` stays as today.
- BR-2: A project with nothing unreleased stays out and is named in the plan of the release.
- BR-3: Only what is on `developer` reaches `main`, as today. A selected project with pending work on `developer` (a
  change not committed, or local commits not on the remote `developer`) stops the whole release before anything
  changes, naming the project and what is pending. A BLOCKER in any selected project also stops the whole release.
- BR-4: Each project is versioned by its own rules, as today: a project with a root repo gets its project version and
  its "Components" table; a plain folder of repos gets only the version of each repo. No version of the whole
  workspace.
- BR-5: A script reads `projects/` deterministically, with no model in the loop: the projects, their repos, which have
  a root repo, the versions and `Unreleased` sections, and the pending work of BR-3; `/merge --main` works from its
  output. It defines `<project>` once, the top folder of `projects/` holding the source (as `prompt-log.py` does),
  used for `qa/`, `done/` and `--main`, so a merge from a plain folder of repos (`projects/acme/billing-api`) files
  its request under `qa/acme/`; a release work name turns `/` into `-`.
- BR-6: The plan of the release (step 1) also names the conflicts between projects (an API, a contract or a shared
  configuration one project ships and another already uses), as it does today between the repos of one project. The
  final review runs once per project, in parallel, each with effort `high`.
- BR-7: `/caw-merge --main` releases the one product of this repository: no question; `--all` is accepted with the
  same effect. Every `--main` there gives a new version, as today.
- BR-8: The pending requests that touch `/merge` or `/caw-merge` are adjusted to these rules, their text only and
  never run, after the merge review of this request and before its merge into `developer`: `merge-queue`,
  `final-review`, `session-names`, `import-from-fork`, and the ideas that name the merge (`gate-audit-gaps`,
  `qa-validation-on-developer`, `repo-terms-skip-stops-merge`). The suite runs again.

## 4. Acceptance criteria

- AC-1: Given two projects with `Unreleased` sections and one without, when `/merge --main` runs with no argument,
  then it lists the two with their versions and asks 1, 2 or 3; the third is named as left out.
- AC-2: Given the same, when `/merge --main --all` runs, then both are released with no question.
- AC-3: Given one selected project with a change not committed on `developer`, when the release starts, then no
  `main` moves, no tag is made, and the message names the project and the change.
- AC-4: Given a project with a root repo and nested repos and a plain folder of repos, when both are released, then
  the first gets its project version and "Components" table and the second only the versions of its repos.
- AC-5: Given a merge from `projects/acme/billing-api` (a plain folder of repos), when its request goes to `qa/` and
  `/merge --main acme` runs, then the release finds it under `qa/acme/`; a project at depth gives a release work name
  with no `/`.
- AC-6: Given the script, when it runs twice on the same `projects/`, then it prints the same output, with no model
  call.
- AC-7: Given `/caw-merge --main --all`, when it runs, then it behaves as `/caw-merge --main`.
- AC-8: Given a test installation with a root repo holding two nested repos, a plain folder of repos and bare remotes,
  when one recorded run releases them with `--all`, then it proves AC-1 to AC-5 above and AC-1 to AC-4 of
  `qa/request-lifecycle.md` (the dated changelogs, the root "Components" table and the production versions table, the
  qa move, the findings question, an instruction conflict), and the result goes to the Execution block of
  `qa/request-lifecycle.md`.

## 7. Out of scope

- A version of the whole workspace or platform.
- Releasing only part of `developer`.

## 11. Steps and effort

| Step | Effort | Why |
| --- | --- | --- |
| The script that reads `projects/` and the `<project>` rule (from `merge-project-name`) | medium | clear scope, deterministic |
| `--main` with no argument, `--all`, the stop on pending work or a BLOCKER | high | a risky action: several `main` branches |
| Conflicts between projects and the review per project | medium | clear scope |
| The recorded run in a test installation (from `release-per-project-proof`) | medium | a proof with bare remotes |
| `/caw-merge --main --all` and the pending requests aligned, never run (BR-8) | low | text only |

The subagents of each step run with the step's effort, passed in the call.

## Assumed decisions

- Open: a BLOCKER in one selected project. Decided: the whole release stops. Reason: the owner's "it does not go
  on" for pending work in one project, and releasing together is mandatory.
- Open: the review of several projects. Decided: one final review per project, in parallel, effort `high`. Reason:
  one context per project.
- Open: acceptance criteria. Decided: AC-1 to AC-8, derived from the BRs and the incorporated proof. Reason: the
  ideas bring the rules.

---

Incorporated on 2026-12-04 into `maintainers/requests/git-flow-qa.md` (BR-36 to BR-38), where `/promote` replaces
`/merge --main`; not run on its own.
