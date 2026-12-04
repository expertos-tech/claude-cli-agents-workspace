# Functional request: the git flow developer → qa → main, deterministic, in the maintenance and the product

**Project:** claude-cli-agents-workspace

This prompt is a development environment; our only concern is the security of the data.

**State:** ready. **Where it runs:** a work clone of this repository; it changes the product (`workspace/`: the gate
and work scripts, the skills `/merge`, `/promote`, `/bugfix`, the hooks, `rules/git.md`, `rules/docs.md`,
`rules/security.md`, `AGENTS.md`, the custom-layer skeleton, `workspace/CHANGELOG.md`) and the maintenance (`.claude/`,
`tests/caw-work.sh`, `/caw-merge`, `/caw-promote`, `/caw-bugfix`). Design: `maintainers/plans/git-flow-qa.md`
(decisions D-1 to D-18). Source: the owner, 2026-12-03 and 2026-12-04.

## 1. Objective

Replace the two-branch flow (`developer`, `main`) by a git flow `developer → qa → main` in this repository and in every
repository of `projects/`, with release candidates in `qa`, fixes per environment that go back down in a chain, and
every flow decision made by scripts from one source of truth, enforced by a facade, a guard and hooks inside a Claude
Code session, never against the human outside it.

## 2. Users

| User or system | What they do |
| --- | --- |
| The human (owner, maintainer or product owner) | Asks for each promotion (`/promote`) or production/qa fix (`/bugfix`), decides what is promoted, completes each publication from the deploy branch |
| The session | Implements, reviews and integrates (`/merge`), prepares promotions and fixes, creates branches, commits, merges, pushes and tags within the flow; one session, no specialized sessions |

## 3. Business rules

### Scope and source of truth

- BR-1: The flow applies to this repository (the maintainer, which has versions, releases and installs) and to every
  repository of `projects/`, with no exception. An installed workspace of the product does not apply it to itself
  (its `custom/` repository included). Temporary development and test environments are never a QA environment.
- BR-2: One source of truth holds the branch types (prefix, base, destination, the way down) and the operations each
  permanent branch accepts. The facade, the guard, the hooks, the scripts and the skills of the product and of the
  maintenance read it; no rule, skill or script repeats the table. Only the flows of this request, no generic git flow.
- BR-3: Three permanent branches, no other: `developer` (reviewed code in evolution), `qa` (code released for
  homologation), `main` (code released for production). Nothing is developed on `qa` or `main`: they receive only
  promotions and fixes, with their versioning and their ways down.
- BR-4: The branch type comes from its name, as a prefix:

  | Branch | Starts from | Enters |
  | --- | --- | --- |
  | `feat/`, `docs/`, `fix/`, `refactor/`, `chore/`... | `developer` | `developer` only |
  | `fix-qa/<slug>` | the last version of `qa` | `qa` only |
  | `fix-main/<slug>` | the last version of `main` | `main` only |
  | `fix-qa-<sha>/<slug>` | the tip of `developer` | `developer` only (the way down of a qa fix merged at `<sha>`) |
  | `fix-main-<sha>/<slug>` | the tip of `qa` | `qa` only (the way down of a production fix merged at `<sha>`) |
  | `deploy-qa/<version>`, `deploy-main/<version>` | the tagged commit of the promotion | nothing: it only carries what is published |

- BR-5: Three locks, decided by the script, refused with the reason: creation (the script creates the branch and picks
  its base from the name; the session never picks), commit (the name matches the base), merge (the branch brings only
  its own commits, nothing of another permanent branch: a `fix-qa/` carrying a commit of `developer` is refused). Any
  move of a permanent branch or a tag outside these paths is refused.
- BR-6: The human is never blocked outside a Claude Code session: the facade is on the `PATH` only through Claude
  Code's environment, the guard exists only inside Claude Code, the hooks exit at once when the command does not come
  from a session. A `!` command inside a session runs in its environment, where `GIT_GATE_OVERRIDE=human` lets the
  human through.

### Authorization

- BR-7: Branches, commits, merges, pushes and tags happen by themselves within the flow, its reviews and its locks,
  with no intermediate authorization. Only the effective publication needs the human: the human asks for it by the
  skill (`/promote`, `/bugfix`) and completes it from the deploy branch. The hard rules that today ask the human for
  each step (`main`, the tag and the GitHub release confirmed one by one; a tag pushed only when the human asks) change
  to this rule, by the owner's decision D-3 of the plan.
- BR-8: Promoting is the human's decision only, even when the only change is documentation; the AI never judges whether
  a change deserves a publication. Change detection only decides which dependencies need an update.

### Skills

- BR-9: `/merge` (and `/caw-merge`) takes no parameter: it reviews and integrates the work of the session into the
  destination the branch type gives (BR-4). It never promotes between environments and never deploys. `--main`,
  `--hotfix` and every other parameter are removed.
- BR-10: `/promote qa` promotes the last version of `developer`; `/promote main` the last version of `qa` (its newest
  `rc` tag). The skill lists the projects with something to promote, the human chooses which, and their dependencies
  join by the graph (BR-15). It coordinates, in order: the source version; the projects and dependencies; the plan of
  the promotion; the candidate or final versions; references and `CHANGELOG.md`; build and validation (BR-19); review
  of the changes; merges and pushes; tags; the deploy branch with the defined commits and artifacts; the hand-over to
  the human. Maintenance: `/caw-promote`, a layer over it.
- BR-11: `/bugfix qa` creates `fix-qa/<slug>` from the last version of `qa`; `/bugfix main` creates `fix-main/<slug>`
  from the last version of `main`; in every project the fix involves. Maintenance: `/caw-bugfix`. A fix on
  `developer` has no skill: it is an ordinary request, on a `fix/` branch.

### Versions, tags and changelog

- BR-12: The version format already in use is kept, with no new convention: each project its own; where none exists
  for a candidate, the SemVer pre-release `vX.Y.Z-rc.N` (assumed decision).
- BR-13: During development `CHANGELOG.md` has an `Unreleased` section with no number; the version is set by the
  promotion or the fix. `/promote qa` turns it into `[X.Y.Z-rc.N] - YYYY-MM-DD` and tags `vX.Y.Z-rc.N`; a new `rc` of
  the same cycle renames the section in place. `/promote main` consolidates it into `[X.Y.Z]` and tags `vX.Y.Z`.
- BR-14: A published tag is never moved, overwritten, deleted or reused; a new publication of the same candidate gets a
  new `rc.N`. Historical branches and tags stay as they are.
- BR-15: Dependencies, direct and transitive, come from each technology's native tools, manifests and configuration,
  crossed only with the projects of the workspace; no parallel register. The graph orders the promotion. Promoting a
  project to qa takes every project it depends on (libs, mods, kits, SDKs). Every repository whose code enters a
  publication has a tag on the commit that enters, in its own pattern.
- BR-16: A dependency with no change since the version in use, already tagged, reuses that version and tag: no branch
  moved, no commit, version, tag or artifact created. A dependency in `rc` that must become final goes through its own
  promotion, and the consumers' references and lockfiles are updated.
- BR-17: `/promote main` also promotes the internal dependencies still in `rc` to final versions, exactly the versions
  used in homologation: in graph order, homologated code preserved, references and lockfiles updated, final versions
  and tags created, new artifacts published without overwriting or removing the old ones, changes validated,
  resumable. The reference for artifact versions is `developer`: a version already final on `main` is reused, else
  the version of `developer` is promoted.
- BR-18: Projects that publish packages, libraries or images to artifact repositories (npm, NuGet, PyPI, Maven, OCI
  registries, GitHub Packages, Artifactory, Nexus and the like) are covered through the publication mechanism already
  configured in each project; no tool is imposed and no generic package or artifact manager is built.

### Tests in promotions

- BR-19: `/promote qa` runs only the build and the unit tests of the projects involved. `/promote main` runs the full
  suites, proportional to the change: everything changed since the last production version, the implementations it
  affects and their dependencies, never components neither changed nor affected; a failing suite does not stop the
  others, and the results are consolidated at the end. All validations end before the deploy branch reaches the human.
  One rule, independent of language and framework, shared by the product and the maintenance.

### Deploy and publication

- BR-20: The deploy branch reaches the human ready: code final, dependencies resolved, validations done, merges
  approved, commits, versions and tags defined. It never receives a code change, and nothing changes during the
  deploy. The publication uses the commits and versions the flow defined, never a moving reference that may have
  advanced. The publication mechanism and its record are kept as today, except where this request changes them;
  prepared, tagged and published are three distinct states, and a tag alone never proves a publication.
- BR-21: Each project publishes by its own mechanism; no universal deploy is created.

### Fixes and the way down

- BR-22: A fix is reviewed against its destination and merged only there, without promoting. Published: in qa, a new
  `rc.N`, and the previous homologation of that version no longer holds; in production, a patch version.
- BR-23: The way down is a chain and carries the fix only, never other content of the upper branch: a qa fix,
  `qa → developer`; a production fix, `main → qa → developer`. Each step starts from the destination's tip, adapts the
  fix to its code, is validated, reviewed, merged and pushed; `CHANGELOG.md` puts the fix's entries before the newer
  ones and the development version never goes back. The fix ends only when its last step is merged.
- BR-24: A fix that needs changes in several projects (an application, a library, an SDK, a tool) is one unit of
  publication: every affected project gets a fix branch of the same name on its own base, references updated,
  validated alone and together, merged, versioned and tagged, published in dependency order, and taken down the chain
  in every project. The composition of artifacts and references is validated before the merges complete.

### Closing, resumption and work branches

- BR-25: Every work branch is temporary and leaves the remote once its merge is confirmed there; the permanent
  reference of a publication is its tag; the shas a way down or a resumption needs are recorded before the removal.
- BR-26: At the end of each operation every commit it produced is on the remote, on its source and destination
  branches, and nothing of it is left pending: a change, a commit, a tag, an artifact or a way down. The closing is
  checked deterministically.
- BR-27: Every step checks the state before acting (the branch exists, the tag is on the same commit, the section is
  already renamed) and goes on from where it stopped; it never duplicates a tag or changes a closed version. A state
  that matches no step stops and goes to the human.
- BR-28: After a production publication, the cycle closes by itself, deterministic and idempotent, in each repository
  whose cycle closed: the `rc` sections of that version on `developer` and `qa` become `[X.Y.Z]` with exactly the
  published entries; later entries go back to `Unreleased` of the next cycle; version references between repositories
  are updated. Nothing is lost, duplicated or marked published without being so; no version goes back; no empty
  version; no new publication. A second run changes nothing.

### Adoption

- BR-29: Each repository gets `qa` on its remote at adoption, and the whole flow holds from then on: on the commit of
  the code published in QA when there is one (found by reading only: `rc` tags, image tags, published fix branches),
  else at the tip of `main`. `main` does not move, no history is rewritten, no base goes back. This repository: `qa`
  at `main` (`v0.1.0`) (assumed decision).
- BR-30: In the same delivery, every rule, skill, agent, script, hook and document that assumes today's flow moves to
  the new one, and what becomes contradictory or obsolete goes. The maintenance layers point at the product by `@` and
  keep only their differences; rules, skills, configuration and code are deduplicated. `maintainers/requests/qa/` and
  `custom/requests/qa/` keep their meaning (integrated, not in production) and go to `done/` at `/promote main`
  (assumed decision).

### POCs and tools

- BR-31: The maintainer's tools follow the maintainer's flow: making one available is a publication of it.
- BR-32: In the product, each POC of `custom/pocs/` and each tool of `custom/tools/` becomes a git repository of its
  own; a repository holding repositories in child folders ignores them in its `.gitignore`. Code, history and
  configuration are preserved. They keep their own publication conventions, with a mandatory tag for each published
  version, and do not get the three branches.

### Existing requests

- BR-33: The pending requests `release-main-sha-check`, `merge-queue`, `merge-main-all-projects` and
  `qa-validation-on-developer` are aligned to this flow, text only, with no contradiction or duplicate left. A
  significant incompatibility is shown to the owner with the behavior foreseen today, the one of this request, the
  incompatibility, concrete examples and the alternatives with their consequences; no guarantee of security, review,
  concurrency or integrity is dropped without the owner's authorization.

## 4. Acceptance criteria

- AC-1: Given a repository with `developer`, `qa` and `main`, when an ordinary branch is merged by `/merge`, then only
  `developer` moves on the remote, the work branch is gone from it, and no tag, promotion or publication happens.
- AC-2: Given each row of BR-4, when a session creates, commits on and merges that branch, then the base and the
  destination are the script's, and a name that does not match its base, or a branch carrying another permanent
  branch's commit, is refused with nothing changed.
- AC-3: Given a session, when it tries `git` directly to move `qa` or `main`, merge `developer` into `main`, or move or
  delete a published tag, then the facade, the guard or a hook refuses it; given the same commands typed by the human
  in a terminal, or with `!` and `GIT_GATE_OVERRIDE=human`, then they run.
- AC-4: Given `/promote qa` with two projects, one depending on an unchanged SDK, then only build and unit tests ran,
  `rc` sections and tags exist on `qa` commits in each changed repository, the SDK reuses its tag and no branch of it
  moved, and the deploy branch names fixed commits.
- AC-5: Given two `/promote qa` in the same cycle with merges in between, then `rc.1` is still on its commit, the
  section was renamed in place, and later merges did not reach `qa` before the second promotion.
- AC-6: Given `/promote main` with commits on `qa` after the newest `rc`, a dependency still in `rc` and one failing
  suite among several, then: the suites of the changed and affected components all ran and the results are
  consolidated; nothing reaches the deploy branch while one fails; once green, `main` holds the `rc` code plus the
  version commit, the dependency is final with its consumers' references and lockfiles updated, and the cycle close
  left `developer` with `Unreleased` and `qa` with `[X.Y.Z]`; a second cycle close changes no file.
- AC-7: Given `/bugfix main` touching an application and a library with work on `developer` and `qa`, then both get
  `fix-main/<slug>` from `main`, are published in dependency order after the human's authorization, and go down
  `main → qa → developer` carrying only the fix, with versions that never go back; the operation closes only after the
  last step.
- AC-8: Given an interruption at each step of adoption, promotion, fix and cycle close, when it runs again, then it
  finishes with no duplicated tag, recreated branch or version changed twice; an incoherent state stops and asks.
- AC-9: Given the end of any operation, when the closing check runs, then it passes only with every commit on the
  remote and nothing pending (BR-26), and fails naming what is pending otherwise.
- AC-10: Given adoption, then each repository has `qa` at the code published in QA or at `main`, as listed in the
  notes, `main` did not move and no history was rewritten.
- AC-11: Given an installed workspace with POCs and tools inside `custom/`, when it is adapted, then each is its own
  repository with its history, the parent ignores it, and nothing was lost.
- AC-12: Given a search of the product and the maintenance for the old flow (`--main`, `--hotfix`, `--sweep`,
  `fix/<slug>-developer`, `fix/release-`, a numbered `Unreleased`), then only history mentions remain, and the
  transitions live in one place that every consumer reads.
- AC-13: Given the whole delivery, then the flows were proven only in disposable repositories with a local remote and
  a fake publisher; no real publication, no real registry and no cloud resource was touched.

## 6. Integrations

| System | Direction | Format and frequency | Test environment |
| --- | --- | --- | --- |
| The remote of each repository (the human's) | out | branches and tags through the flow's scripts, at each merge, promotion and fix | a disposable local remote |
| Each project's publication mechanism and artifact repository (the human's) | out | the project's own mechanism, only when the human completes a publication | a fake publisher |

## 7. Out of scope

- Real publications, registries and cloud resources.
- A universal deploy mechanism, a generic package or artifact manager.
- The git flow for an installed workspace itself and its `custom/` repository (BR-1).
- `/docker-deploy` and the task copies of `aiwp-cmds.sh up`: local stacks, never a QA environment.
- The improvements I-2 to I-5 of the plan, not accepted.

## 8. Destination (optional)

The product (`workspace/`) and the maintenance (`.claude/`, `tests/`) of this repository.

## 11. Steps and effort

| Step | Profile | Effort | Why |
| --- | --- | --- | --- |
| The plan of the change for the owner: components, risks, order, the pending requests aligned (BR-33) | architect | high | rules and hard rules change |
| The source of truth, the three locks, the facade, the guard and the hooks | developer, qa to prove | high | hooks and protections |
| `/merge` with no parameter, work branches removed, closing check | developer, qa to prove | high | what reaches a base |
| `/promote qa` and `/promote main`: versions, changelog, dependency graph, tests, deploy branch, cycle close | developer, qa to prove | high | releases, tags never moved |
| `/bugfix qa` and `/bugfix main`, multi-project, the chain down | developer, qa to prove | high | a risky action on `main` and `qa` |
| Adoption, the old names out, rules and docs, `requests/qa/` | developer | high | a migration of every repository |
| POCs and tools of `custom/` as own repositories | developer, qa to prove | high | a migration of the person's data |
| The maintenance layers (`/caw-merge`, `/caw-promote`, `/caw-bugfix`, `caw-work.sh`) and this repository's `qa` | developer | high | the maintainer's release |

The subagents of each step run with the step's effort, passed in the call.

## Assumed decisions

- Open: the `rc` format, with none in use today. Decided: SemVer pre-release `vX.Y.Z-rc.N` where a project has none.
  Reason: "use the format already established"; SemVer is the established one, and `rc.10` sorts after `rc.2`.
- Open: which projects `/promote` takes. Decided: it lists those with something to promote and the human chooses;
  dependencies join by the graph. Reason: promoting is the human's decision only (BR-8).
- Open: the deploy branch's name. Decided: `deploy-qa/<version>`, `deploy-main/<version>`. Reason: the type by prefix.
- Open: `requests/qa/`. Decided: same meaning, to `done/` at `/promote main`. Reason: change only what the flow needs.
- Open: this repository's `qa` at adoption. Decided: at `main` (`v0.1.0`). Reason: nothing is in QA.
- Open: proportional full tests at `/promote main`. Decided: the release proof of `test-the-difference`, which runs
  before. Reason: the same rule, never twice.
- Open: the pending requests. Decided: `release-main-sha-check` and `merge-queue` run before and keep their guarantees
  (the judged sha on `main` and the tag; one merge at a time per repository, for `/merge`, `/promote` and `/bugfix`),
  `merge-queue`'s `/merge --sweep` becoming a skill of its own, `/merge-sweep`; `merge-main-all-projects` is absorbed
  into `/promote` and does not run; `qa-validation-on-developer` is replaced by the real `qa`. Reason: BR-33, shown
  to the owner on 2026-12-04.
- Open: acceptance criteria. Decided: AC-1 to AC-13, derived from the BRs. Reason: the ideas bring the rules.

## Authorizations

- Authorized: the hard rules that confirm `main`, the tag and the release one by one, and push a tag only when asked,
  change to BR-7. Reason: the owner, "Não solicitar autorizações intermediárias para operações já previstas no fluxo".
- Authorized: POCs and tools of `custom/` moved into repositories of their own in installed workspaces. Reason: the
  owner, "Caso isso ainda não aconteça, adequar a estrutura", preserving code, history and configuration.
