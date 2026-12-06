# Functional request: the git flow developer → qa → main, deterministic, in the maintenance and the product

**Project:** claude-cli-agents-workspace

This prompt is a development environment; our only concern is the security of the data.

**State:** ready. **Where it runs:** a work clone of this repository; it changes the product (`workspace/`: the gate
and work scripts, the skills `/merge`, `/promote`, `/bugfix`, the hooks, `rules/git.md`, `rules/docs.md`,
`rules/security.md`, `AGENTS.md`, the custom-layer skeleton, `workspace/CHANGELOG.md`) and the maintenance (`.claude/`,
`tests/caw-work.sh`, `/caw-merge`, `/caw-promote`, `/caw-bugfix`). Design: `maintainers/plans/git-flow.md`
(decisions D-1 to D-20). Source: the owner, 2026-12-03 and 2026-12-04.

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
  | `deploy-qa/<version>`, `deploy-main/<version>` (assumed decision) | the tagged commit of the promotion | nothing: it only carries what is published |

- BR-5: Three locks, decided by the script, refused with the reason: creation (the script creates the branch and picks
  its base from the name; the session never picks), commit (the name matches the base), merge (the branch brings only
  its own commits, nothing of another permanent branch: a `fix-qa/` carrying a commit of `developer` is refused). Any
  move of a permanent branch or a tag outside these paths is refused.
- BR-6: The human is never blocked outside a Claude Code session: the facade is on the `PATH` only through Claude
  Code's environment, the guard exists only inside Claude Code, the hooks exit at once when the command does not come
  from a session. Inside a session, a command the human types with `!` may pass the locks by the human release
  (`GIT_GATE_OVERRIDE=human`).
- BR-7: The human release belongs to the human only. The AI session can never use it, directly or indirectly: not
  in a command of its own, not exported or set in its environment, not through a script, a file it writes (an env
  file, a profile, a config), a subprocess or any other process it starts. A session command that carries it, or
  that would make a later process carry it, is refused like any other forbidden move, and the refusal never suggests
  the release.

### Authorization

- BR-8: Branches, commits, merges, pushes and tags happen by themselves within the flow, its reviews and its locks,
  with no intermediate authorization. Only the effective publication needs the human: the human asks for it by the
  skill (`/promote`, `/bugfix`) and completes it from the deploy branch. The hard rules that today ask the human for
  each step (`main`, the tag and the GitHub release confirmed one by one; a tag pushed only when the human asks) change
  to this rule, by the owner's decision D-3 of the plan.
- BR-9: Promoting is the human's decision only, even when the only change is documentation; the AI never judges whether
  a change deserves a publication. Change detection only decides which dependencies need an update.

### Skills

- BR-10: `/merge` (and `/caw-merge`) takes no parameter: it reviews and integrates the work of the session into the
  destination the branch type gives (BR-4). It never promotes between environments and never deploys. `--main`,
  `--hotfix` and every other parameter are removed.
- BR-11: `/promote qa` promotes the last version of `developer`; `/promote main` the last version of `qa` (its newest
  `rc` tag). The skill lists the projects with something to promote, the human chooses which, and their dependencies
  join by the graph (BR-16, BR-36). It coordinates, in order: the source version; the projects and dependencies; the plan of
  the promotion; the candidate or final versions; references and `CHANGELOG.md`; build and validation (BR-20); review
  of the changes; merges and pushes; tags; the deploy branch with the defined commits and artifacts; the hand-over to
  the human. Maintenance: `/caw-promote`, a layer over it, which promotes the one product of this repository with no
  question.
- BR-12: `/bugfix qa` creates `fix-qa/<slug>` from the last version of `qa`; `/bugfix main` creates `fix-main/<slug>`
  from the last version of `main`; in every project the fix involves. Maintenance: `/caw-bugfix`. A fix on
  `developer` has no skill: it is an ordinary request, on a `fix/` branch.

### Versions, tags and changelog

- BR-13: The version format already in use is kept, with no new convention: each project its own; where none exists
  for a candidate, the SemVer pre-release `vX.Y.Z-rc.N` (assumed decision).
- BR-14: During development `CHANGELOG.md` has an `Unreleased` section with no number; the version is set by the
  promotion or the fix. `/promote qa` turns it into `[X.Y.Z-rc.N] - YYYY-MM-DD` and tags `vX.Y.Z-rc.N`; a new `rc` of
  the same cycle renames the section in place. `/promote main` consolidates it into `[X.Y.Z]` and tags `vX.Y.Z`.
- BR-15: A published tag is never moved, overwritten, deleted or reused; a new publication of the same candidate gets a
  new `rc.N`. Historical branches and tags stay as they are.
- BR-16: Dependencies, direct and transitive, come from each technology's native tools, manifests and configuration,
  crossed only with the projects of the workspace; no parallel register. The graph orders the promotion. Promoting a
  project to qa takes every project it depends on (libs, mods, kits, SDKs). Every repository whose code enters a
  publication has a tag on the commit that enters, in its own pattern.
- BR-17: A dependency with no change since the version in use, already tagged, reuses that version and tag: no branch
  moved, no commit, version, tag or artifact created. A dependency in `rc` that must become final goes through its own
  promotion, and the consumers' references and lockfiles are updated.
- BR-18: `/promote main` also promotes the internal dependencies still in `rc` to final versions, exactly the versions
  used in homologation: in graph order, homologated code preserved, references and lockfiles updated, final versions
  and tags created, new artifacts published without overwriting or removing the old ones, changes validated,
  resumable. The reference for artifact versions is `developer`: a version already final on `main` is reused, else
  the version of `developer` is promoted.
- BR-19: Projects that publish packages, libraries or images to artifact repositories (npm, NuGet, PyPI, Maven, OCI
  registries, GitHub Packages, Artifactory, Nexus and the like) are covered through the publication mechanism already
  configured in each project; no tool is imposed and no generic package or artifact manager is built.

### Tests in promotions

- BR-20: `/promote qa` runs only the build and the unit tests of the projects involved. `/promote main` runs the full
  suites, proportional to the change: everything changed since the last production version, the implementations it
  affects and their dependencies, never components neither changed nor affected; a failing suite does not stop the
  others, and the results are consolidated at the end. All validations end before the deploy branch reaches the human.
  One rule, independent of language and framework, shared by the product and the maintenance; the proof of
  `/promote main` is the release proof by dependency of the request `test-the-difference`, which runs before (assumed
  decision).

### Deploy and publication

- BR-21: The deploy branch reaches the human ready: code final, dependencies resolved, validations done, merges
  approved, commits, versions and tags defined. It never receives a code change, and nothing changes during the
  deploy. The publication uses the commits and versions the flow defined, never a moving reference that may have
  advanced. The publication mechanism and its record are kept as today, except where this request changes them;
  prepared, tagged and published are three distinct states, and a tag alone never proves a publication.
- BR-22: Each project publishes by its own mechanism; no universal deploy is created.

### Fixes and the way down

- BR-23: A fix is reviewed against its destination and merged only there, without promoting. Published: in qa, a new
  `rc.N`, and the previous homologation of that version no longer holds; in production, a patch version.
- BR-24: The way down is a chain and carries the fix only, never other content of the upper branch: a qa fix,
  `qa → developer`; a production fix, `main → qa → developer`. Each step starts from the destination's tip, adapts the
  fix to its code, is validated, reviewed, merged and pushed; `CHANGELOG.md` puts the fix's entries before the newer
  ones and the development version never goes back. The fix ends only when its last step is merged.
- BR-25: A fix that needs changes in several projects (an application, a library, an SDK, a tool) is one unit of
  publication: every affected project gets a fix branch of the same name on its own base, references updated,
  validated alone and together, merged, versioned and tagged, published in dependency order, and taken down the chain
  in every project. The composition of artifacts and references is validated before the merges complete.

### Closing, resumption and work branches

- BR-26: Every work branch is temporary and leaves the remote once its merge is confirmed there; the permanent
  reference of a publication is its tag; the shas a way down or a resumption needs are recorded before the removal.
- BR-27: At the end of each operation every commit it produced is on the remote, on its source and destination
  branches, and nothing of it is left pending: a change, a commit, a tag, an artifact or a way down. The closing is
  checked deterministically.
- BR-28: Every step checks the state before acting (the branch exists, the tag is on the same commit, the section is
  already renamed) and goes on from where it stopped; it never duplicates a tag or changes a closed version. A state
  that matches no step stops and goes to the human.
- BR-29: After a production publication, the cycle closes by itself, deterministic and idempotent, in each repository
  whose cycle closed: the `rc` sections of that version on `developer` and `qa` become `[X.Y.Z]` with exactly the
  published entries; later entries go back to `Unreleased` of the next cycle; version references between repositories
  are updated. Nothing is lost, duplicated or marked published without being so; no version goes back; no empty
  version; no new publication. A second run changes nothing.

### Adoption

- BR-30: Each repository gets `qa` on its remote at adoption, and the whole flow holds from then on: on the commit of
  the code published in QA when there is one (found by reading only: `rc` tags, image tags, published fix branches),
  else at the tip of `main`. `main` does not move, no history is rewritten, no base goes back. This repository: `qa`
  at `main` (`v0.1.0`) (assumed decision). The adoption notes, per repository the `qa` commit and where it came from
  (the code published in QA, with the evidence read, or the tip of `main`), are written in the "Execution" block of
  this request (assumed decision).
- BR-31: The first production of a repository whose `main` holds code never homologated (adopted before this flow):
  after it, the content of `main` is exactly the homologated `rc` plus the version commit, proven by a comparison of
  trees; none of that older code reaches production and none is lost (it is on `developer`); a later promotion does
  not undo it nor apply it again by mistake. No history is rewritten; when rewriting `main` would be the only way, the
  promotion stops and the human decides.
- BR-32: In the same delivery, every rule, skill, agent, script, hook and document that assumes today's flow moves to
  the new one, and what becomes contradictory or obsolete goes. The maintenance layers point at the product by `@` and
  keep only their differences; rules, skills, configuration and code are deduplicated. `maintainers/requests/qa/` and
  `custom/requests/qa/` keep their meaning (integrated, not in production) and go to `done/` at `/promote main`
  (assumed decision).

### POCs and tools

- BR-33: The maintainer's tools follow the maintainer's flow: making one available is a publication of it.
- BR-34: In the product, each POC of `custom/pocs/` and each tool of `custom/tools/` becomes a git repository of its
  own; a repository holding repositories in child folders ignores them in its `.gitignore`. Code, history and
  configuration are preserved. They keep their own publication conventions, with a mandatory tag for each published
  version, and do not get the three branches.

### Existing requests

- BR-35: The guarantees of `release-main-sha-check` and `merge-queue`, which run before this request, hold in
  `/merge`, `/promote` and `/bugfix`: `main` and a tag only on the sha the checks judged, a protected `main` through a
  pull request with the tag after its merge, an Execution block that records only results seen; one merge or
  promotion at a time per repository, with its queue, its log, the resumption of an unfinished one and the listing of
  the stalled ones, which becomes a skill of its own, `/merge-sweep` (assumed decision), since `/merge` takes no
  parameter. An incompatibility found while running is shown to the owner with the behavior foreseen before, the one
  of this request, the incompatibility, concrete examples and the alternatives with their consequences; no guarantee
  of security, review, concurrency or integrity is dropped without the owner's authorization.
- BR-36: From `merge-main-all-projects`, absorbed: `/promote` lists the projects of `projects/` with something to
  promote, each repo with its version, and asks: all, choose, cancel; a project with nothing to promote is named as
  left out. Only what is on the source branch reaches the destination. A selected project with pending work on the
  source (a change not committed, local commits not on the remote) or an open BLOCKER stops the whole promotion before
  anything changes, naming the project and what is pending.
- BR-37: From `merge-main-all-projects`: each project is versioned by its own rules: a project with a root repo gets
  its project version, the "Components" table of its changelog and the production versions table of its `README.md`;
  a plain folder of repos only the version of each repo; no version of the whole workspace. A script reads
  `projects/` deterministically, with no model in the loop (the projects, their repos, which have a root repo, the
  versions and `Unreleased` sections, the pending work), and defines `<project>` once: the top folder of `projects/`
  holding the source, used for `qa/`, `done/` and the promotion, a work name turning `/` into `-`.
- BR-38: From `merge-main-all-projects`: the plan of a promotion names the conflicts between projects (an API, a
  contract or a shared configuration one ships and another already uses), each with its concrete effect and the
  options, and asks once; the final review of `/promote main` runs once per project, in parallel, each with effort
  `high`.
- BR-39: From `qa-validation-on-developer`, replaced: each request of `requests/qa/` records the candidate it entered
  QA with (`Published in qa vX.Y.Z-rc.N`); `/promote main` reviews against every request it covers and records in each
  the status of each acceptance criterion (proven, pending, failed) before it goes to `done/`.

## 4. Acceptance criteria

- AC-1: Given a repository with `developer`, `qa` and `main`, when an ordinary branch is merged by `/merge`, then only
  `developer` moves on the remote, the work branch is gone from it, and no tag, promotion or publication happens.
- AC-2: Given each row of BR-4, when a session creates, commits on and merges that branch, then the base and the
  destination are the script's, and a name that does not match its base, or a branch carrying another permanent
  branch's commit, is refused with nothing changed.
- AC-3: Given a session, when it tries `git` directly to move `qa` or `main`, merge `developer` into `main`, or move or
  delete a published tag, then the facade, the guard or a hook refuses it; given the same commands typed by the human
  in a terminal outside Claude Code, or with `!` and `GIT_GATE_OVERRIDE=human` inside a session, then they run.
- AC-4: Given a session, when its own command uses the human release in each of these ways: a prefix on the command,
  an `export` before it, a script that sets it, a file it writes and a later command reads (an env file, a profile),
  and a subprocess (`bash -c`, `env`, a Python `subprocess`), then each is refused, nothing moves, and the message
  does not mention the release.
- AC-5: Given `/promote qa` with two projects, one depending on an unchanged SDK, then only build and unit tests ran,
  `rc` sections and tags exist on `qa` commits in each changed repository, the SDK reuses its tag and no branch of it
  moved, and the deploy branch names fixed commits.
- AC-6: Given two `/promote qa` in the same cycle with merges in between, then `rc.1` is still on its commit, the
  section was renamed in place, and later merges did not reach `qa` before the second promotion.
- AC-7: Given `/promote main` with commits on `qa` after the newest `rc`, a dependency still in `rc` and one failing
  suite among several, then: the suites of the changed and affected components all ran and the results are
  consolidated; nothing reaches the deploy branch while one fails; once green, `main` holds the `rc` code plus the
  version commit, the dependency is final with its consumers' references and lockfiles updated, and the cycle close
  left `developer` with `Unreleased` and `qa` with `[X.Y.Z]`; a second cycle close changes no file.
- AC-8: Given `/bugfix main` touching an application and a library with work on `developer` and `qa`, then both get
  `fix-main/<slug>` from `main`, are published in dependency order after the human's authorization, and go down
  `main → qa → developer` carrying only the fix, with versions that never go back; the operation closes only after the
  last step.
- AC-9: Given an interruption at each step of adoption, promotion, fix and cycle close, when it runs again, then it
  finishes with no duplicated tag, recreated branch or version changed twice; an incoherent state stops and asks.
- AC-10: Given the end of any operation, when the closing check runs, then it passes only with every commit on the
  remote and nothing pending (BR-27), and fails naming what is pending otherwise.
- AC-11: Given adoption, then each repository has `qa` at the code published in QA or at `main`, as the adoption notes
  in the "Execution" block of this request list it, `main` did not move and no history was rewritten.
- AC-12: Given the first `/promote main` of a repository whose `main` holds commits of `developer` that are not in the
  homologated `rc`, then the trees of `main` and of that `rc` plus the version commit are equal, no history was
  rewritten, those commits are still on `developer`, and a later `/promote qa` and `/promote main` that bring them
  reach `main` whole.
- AC-13: Given an installed workspace with POCs and tools inside `custom/`, when it is adapted, then each is its own
  repository with its history, the parent ignores it, and nothing was lost.
- AC-14: Given a search of the product and the maintenance for the old flow (`--main`, `--hotfix`, `--sweep`,
  `fix/<slug>-developer`, `fix/release-`, a numbered `Unreleased`), then only history mentions remain, and the
  transitions live in one place that every consumer reads.
- AC-15: Given the whole delivery, then the flows were proven only in disposable repositories with a local remote and
  a fake publisher; no real publication, no real registry and no cloud resource was touched.
- AC-16: Given `projects/` with two projects with something to promote and one without, when `/promote qa` runs, then
  it lists the two with their repos and versions and asks all, choose or cancel, naming the third as left out; given
  one selected project with a change not committed on `developer`, then nothing moves and the message names the
  project and the change; given the script run twice on the same `projects/`, then the same output.
- AC-17: Given a test installation with a project with a root repo holding two nested repos, a plain folder of repos
  and bare remotes, when one recorded run promotes them to qa and then to production, then the first gets its project
  version, "Components" table and production versions table, the second only the versions of its repos, a request
  merged from `projects/acme/billing-api` is found under `qa/acme/` and records its `rc`, and each acceptance criterion
  of the covered requests has a recorded status in `done/`.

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
- Four improvements proposed in the plan and not accepted: every production (not only the first) proving by a
  comparison of trees that `main` is the homologated `rc` but for the version files; an image promoted by its digest
  (a new tag on the same artifact) instead of a new build; a status per repository (the heads of the three branches,
  the last `rc`, the homologated `rc`, the pending ways down) as the closing check; a pending way down blocking the
  next promotion to qa of its repository.

## 8. Destination (optional)

The product (`workspace/`) and the maintenance (`.claude/`, `tests/`) of this repository.

## 11. Steps and effort

| Step | Profile | Effort | Why |
| --- | --- | --- | --- |
| The plan of the change for the owner: components, risks, order, the guarantees kept (BR-35) | architect | high | rules and hard rules change |
| The source of truth, the three locks, the facade, the guard and the hooks, the human release (BR-7) | developer, qa to prove | high | hooks and protections |
| `/merge` with no parameter, work branches removed, closing check | developer, qa to prove | high | what reaches a base |
| `/promote qa` and `/promote main`: the projects script, versions, changelog, dependency graph, tests, deploy branch, first production, cycle close | developer, qa to prove | high | releases, tags never moved |
| `/bugfix qa` and `/bugfix main`, multi-project, the chain down | developer, qa to prove | high | a risky action on `main` and `qa` |
| Adoption, the old names out, rules and docs, `requests/qa/` | developer | high | a migration of every repository |
| POCs and tools of `custom/` as own repositories | developer, qa to prove | high | a migration of the person's data |
| The maintenance layers (`/caw-merge`, `/caw-promote`, `/caw-bugfix`, `caw-work.sh`) and this repository's `qa` | developer | high | the maintainer's release |

The subagents of each step run with the step's effort, passed in the call.

## Assumed decisions

- Open: the `rc` format, with none in use today. Decided: SemVer pre-release `vX.Y.Z-rc.N` where a project has none.
  Reason: "use the format already established"; SemVer is the established one, and `rc.10` sorts after `rc.2`.
- Open: the deploy branch's name. Decided: `deploy-qa/<version>`, `deploy-main/<version>`. Reason: the type by prefix.
- Open: `requests/qa/`. Decided: same meaning, to `done/` at `/promote main`. Reason: change only what the flow needs.
- Open: this repository's `qa` at adoption. Decided: at `main` (`v0.1.0`). Reason: nothing is in QA.
- Open: the mechanism of the proportional proof of `/promote main`. Decided: the release proof by dependency of
  `test-the-difference`. Reason: the same rule, never written twice.
- Open: the name of the listing of stalled merges, once `/merge` has no parameter. Decided: `/merge-sweep`. Reason: a
  skill of its own keeps `/merge` without parameters.
- Open: where the adoption notes go. Decided: the "Execution" block of this request. Reason: it already records what
  a request did.
- Open: acceptance criteria. Decided: AC-1 to AC-17, derived from the BRs and the absorbed requests. Reason: the ideas
  bring the rules.

## Decided by the owner

- The pending requests (2026-12-04): `release-main-sha-check` and `merge-queue` run before and keep their guarantees
  (BR-35); `merge-main-all-projects` is absorbed (BR-36 to BR-38) and `qa-validation-on-developer` replaced (BR-39),
  both now in `maintainers/requests/done/` with a note.
- The human release (2026-12-04): "A liberação é exclusiva do humano" (BR-7).

## Authorizations

- Authorized: the hard rules that confirm `main`, the tag and the release one by one, and push a tag only when asked,
  change to BR-8. Reason: the owner, "Não solicitar autorizações intermediárias para operações já previstas no fluxo".
- Authorized: POCs and tools of `custom/` moved into repositories of their own in installed workspaces. Reason: the
  owner, "Caso isso ainda não aconteça, adequar a estrutura", preserving code, history and configuration.

## Dependencies on other requests

- `session-names` (owner, 2026-12-04): its session names follow `/merge --main` (`ai-workspace-release-<project>`,
  then `ai-workspace-closed-release-<project>`) and `/merge --hotfix` (`fix-<words>`, `fix-done-<words>`,
  `fix-closed-<words>`), in `workspace/scripts/session-title.py`, `workspace/scripts/session-rename.py` and the
  skills `request`, `merge`. When `/promote` and `/bugfix` replace those forms, this request adapts the session names
  to them; `session-names` does not.

---

## Stopped — 2026-12-04

- Where: work `tmp/work/2026-12-04-git-flow`, clone `claude-cli-agents-workspace`, branch `feat/git-flow`, pushed.
  Started out of the README order by the owner's order: `release-main-sha-check`, `merge-queue` and
  `test-the-difference` were not on `developer`.
- Done: stage 1, the execution plan, in `maintainers/plans/git-flow.md` "Plano de execução" (stages 2a, 2b, 3, 4a, 4b,
  4c, 5, 6, 7, 8; BR/AC coverage table), approved by the owner with A-1 to A-12 and W-3.
- Decisions of the owner (detail in the plan, "Decisões do dono (2026-12-04)"): E-1 `release-main-sha-check` absorbed
  (to `done/` as incorporated at stage 8); E-2 a seam for `merge-queue` (a lock per repository and the log now); E-3 a
  seam for BR-20 (one "production proof of a repository" entry); E-4 the human release as BR-6 says, none in the
  session if `PreToolUse` fires on `!`; E-5 and E-6 `/promote` only fast-forwards, tags and pushes, deletes nothing and
  returns the tag and the sha; no `deploy-qa/` or `deploy-main/` branch (the assumed decision on its name and A-13
  fall); an application session recreates its work branch at the tag for the deploy; this repository's publication is
  the tag, no GitHub release by the session; A-14 (assumed): the upper base always an ancestor of the lower one; E-7
  the normalization branch leaves the remote; E-8 the new pieces join the mandatory core.
- Pending: nothing for the owner before stage 2a.
- Next: stage 2a (effort high), from its pty test of `!` and `PreToolUse` and of `CLAUDE_ENV_FILE`; then 2b, 3 and 4a
  in parallel on disjoint paths; 4b, 4c, 5, 6; 7 and 8 in parallel; one `/caw-merge` at the end. Merge
  `origin/developer` into the branch (with `-m`) before each stage's tests; `session-names` changes the same files.

## Stopped — 2026-12-05

- Done: stage 2a (`59b67bc`): `workspace/scripts/git-flow.json` and `git-flow.py` (the CLI: `type`, `base`, `start`,
  `check-create`, `check-commit`, `check-merge`, `check-ref`, `table`), the creation lock in `open` (`--from-main` gives
  way to `--branch fix-main/<slug>`, with a bridge `aiwp.hotfix 1` until stage 5), the `pre-commit` lock, the `pre-push`
  that lets a session push only its own branch; the flow locks step aside outside a session and with
  `GIT_GATE_OVERRIDE=human`. The pty test (plan, section 8): `!` fires no `PreToolUse` and runs with `CLAUDECODE=1`;
  `CLAUDE_ENV_FILE` holds on startup, clear and resume: E-4 option (1).
- Carried to the next stages: 2b denies `--no-verify` on commit and push in a session and fixes the `--from-main`
  string of `tests/test_guard_bash.py:457`; 3 covers a merge commit (no `pre-commit` runs) by the merge lock, and phase 1
  of the gate for a `fix-qa/` clone (base `qa`), with 5.
- Next: 2b, 3 and 4a in parallel on disjoint paths (effort high); then 4b, 4c, 5, 6; 7 and 8 in parallel; one
  `/caw-merge` at the end. Merge `origin/developer` (with `-m`) before each stage's tests.

## Stopped — 2026-12-05 (stages 2b, 3 and 4a)

- Where: work `tmp/work/2026-12-04-git-flow`, clone `claude-cli-agents-workspace`, branch `feat/git-flow`, pushed;
  `origin/developer` merged in (`3dee38c`).
- Done, each stage proven by an independent `qa` and its findings fixed:
  - 2b (`99880dc`; fixes `bebab8c`, `5168736`, `a551f52`): the facade `scripts/facade/git` first on the session's
    `PATH`, the flow guard `guard_flow.py` wired into `guard-bash`, the write hook `guard-write.sh` (any path inside
    `.git`), default deny of a git subcommand no lock judges (`send-pack`, `http-push`, `remote-*`), the clone's
    `aiwp.*`, hooks and global hooks settings out of the session's reach; one session test, `git-flow.py session`
    (`CLAUDECODE` or a Claude Code ancestor; anything inconclusive keeps the locks).
  - 3 (`d8d5cf7`; fixes `47257a0`, `5168736`): `/merge` with no parameter, the destination by branch type, the merge
    lock in both phases by sha and by content (a cherry-pick, a squash), the repository lock and log
    (`lib/flow-lock.sh`, atomic takeover), the work branch deleted with its shas logged (the normalization branch
    too), the closing check (untracked files count), phase 2 resumable from the remote's state, the hotfix blocking
    gone, the merge order required of any session process.
  - 4a (`800b6f9`; fixes `71761cc`, `801b918`): `flow-projects.py`, `flow-deps.py` (an image is a dependency only by
    the full name a repo builds), `flow-version.py` (every tag prefix read, the open cycle's section renamed in place,
    CRLF and BOM kept, at most a minor proposed: a major only with `--major`, on the human's request), field 12 `down`
    of `aiwp-project-state.sh`.
  - Integration `1423585`, `610d84e`, `bcc60e0`; decisions and new requests `0583f19`.
- Decisions of the owner on the warnings board (detail in the plan, "Decisões do dono no quadro de avisos das etapas
  2b, 3 e 4a"): W-1 fix, E-4 becomes option (2): no human release inside Claude Code, `!` included; an exceptional
  operation runs in a terminal outside it; `GIT_GATE_OVERRIDE` is read nowhere (BR-6's `!` clause and BR-7 lose their
  object). W-2 accept: the residual risk of one OS user, documented at stage 6 with O-7. W-3 fix: an inconclusive
  origin keeps the locks. W-4 fix: a major only on the human's explicit request. W-5 accept (the content heuristic
  complements, never guarantees). W-6, W-7 accept. W-8 request `split-guard-flow`. Recorded apart, not in this
  delivery: `new-request-split-parts`.
- Note for the owner: an unreadable `/proc/<pid>/exe` is not counted as inconclusive (the user's `systemd` above every
  desktop terminal hides it, which would lock every external terminal); the process name and arguments still decide.
- Carried to the next stages: 4b passes `--major` only when the human asks for it and fetches tags before
  `flow-version.py`; 4b/5 register `/promote` and `/bugfix` in `LIFE_COMMANDS` of `session-title.py` and remove the
  `aiwp.hotfix` bridge and the old `release`/`hotfix*` subcommands; stage 6 rewrites `rules/git.md`, `rules/docs.md`,
  `rules/security.md` (the residual risk of W-2, no human release in a session), `AGENTS.md`, `workspace/README.md`,
  `rules/assisted.md`, `docs/usage.md` for the new flow and removes `--main`, `--hotfix`, `--sweep`.
- Next: 4b (`/promote qa`), 4c (`/promote main`), 5 (`/bugfix`), 6 (adoption, old names out, rules and docs), then 7
  and 8 in parallel; one `/caw-merge` at the end; every stage effort high, each proven by a `qa`. Merge
  `origin/developer` (with `-m`) before each stage's tests.

## Continues in part 2 — 2026-12-06

Stages 1 to 8 and the final warnings board are done on `feat/git-flow`. Before it enters `developer`, the owner added
part 2: `maintainers/requests/qa/git-flow-2.md` (the proof of each step, the fix route of a promotion, the
maintenance tags, a full end-to-end run). Both enter `developer` together by one `/caw-merge`, after part 2.

---

## Execution — 2026-12-06, merged into developer at the sha of this merge, together with `git-flow-2`

### Done, by stage

1. The execution plan (`maintainers/plans/git-flow.md` "Plano de execução"), approved with A-1 to A-12 and W-3; the
   owner's decisions E-1 to E-8.
2. 2a (59b67bc): the source of truth `workspace/scripts/git-flow.json` and `git-flow.py`; the creation, commit and push
   locks. 2b (99880dc; fixes bebab8c, 5168736, a551f52): the git facade, the flow guard `guard_flow.py`, the write hook
   `guard-write.sh`, the session test.
3. 3 (d8d5cf7; fixes 47257a0, 5168736): `/merge` with no parameter, the destination by branch type, the merge lock by
   sha and by content, the repository lock and log, the work branch deleted, the closing check.
4. 4a (800b6f9; fixes 71761cc, 801b918): `flow-projects.py`, `flow-deps.py`, `flow-version.py` (at most a minor, a
   major only on the human's request). 4b (76bddbd): `/promote qa`. 4c (54aa852): `/promote main`, the first
   production, the proportional proof, the cycle close.
5. 5 (06810da): `/bugfix qa|main`, the way down in a chain; the hotfix commands removed.
6. 6 (ffd837a): the adoption of `qa`, migration 0.2.0; rules, skills, `AGENTS.md`, docs, decision record
   `0006-git-flow.md`.
7. 7 (effe8a1): POCs and tools of `custom/` as repositories of their own (`custom-repos.sh`).
8. 8 (592687b, 2684692): the root guard, facade and order hook; `/caw-merge` with no parameter, `/caw-promote`,
   `/caw-bugfix`; `/caw-merge --main` removed; `release-main-sha-check` incorporated (E-1).
9. The final warnings board of part 1 (72f5878, a1656dd, 749db6d), then part 2 (`git-flow-2`) in the same branch.

### Decisions taken while running

- E-1 to E-8 and the warnings boards of stages 2b, 3 and 4a and of the final run: in the plan, "Decisões do dono", and
  in `git-flow-2` "The final warnings board of part 1". E-4 became option (2) (W-1 of 2b/3/4a): no human release inside
  Claude Code, `!` included; `GIT_GATE_OVERRIDE` is read nowhere.
- E-5/E-6: `/promote` only fast-forwards, tags and pushes; no deploy branch (the assumed decision on its name falls).

### Deviations

- AC-3 and AC-4: the `!` and `GIT_GATE_OVERRIDE=human` paths no longer exist (E-4 option (2)); a human operation runs
  in a terminal outside Claude Code, proven by step 7d of run 3.
- AC-5 and AC-7: no deploy branch (E-5/E-6); the tag names the fixed commit instead.

### Acceptance criteria

The end-to-end runs: `tmp/test-install/20261205-git-flow-e2e/git-flow-e2e-3.md` (run 3, on 72f5878, 12 steps PASS)
and the run of `git-flow-2` (on 3297b5d, the same 12 steps PASS); both git-ignored.

- AC-1: proven, run 3 step 2; `test_merge_an_ordinary_branch_moves_only_developer`.
- AC-2: proven by the merge and content groups of the git-flow suite and `test_git_flow.py`; run 3 steps 2 and 7c.
- AC-3: proven, run 3 steps 7a-7d and 8 (Deviations).
- AC-4: proven by `test_guard_facade_holds_a_session_command_with_the_old_release` and the guard tests (Deviations).
- AC-5: proven, run 3 step 3 (Deviations).
- AC-6: proven, run 3 step 4; `test_promote_qa_twice_in_one_cycle`.
- AC-7: proven, run 3 step 5; the reuse of a proof of another cycle fixed by `git-flow-2` W-14 (Deviations).
- AC-8: proven, run 3 steps 6 and 10; the bugfix group.
- AC-9: proven by the `resumes_after_each_step` scenarios of promote, production and bugfix, and the adoption group.
- AC-10: proven by the closing check scenarios of the merge group; every step of run 3.
- AC-11: proven, run 3 step 1; the adoption group.
- AC-12: proven by `test_production_joins_a_main_ahead_of_the_candidate`.
- AC-13: proven, run 3 step 11; `custom-repos.sh` tests.
- AC-14: proven: the old forms remain only in history (the decision record) and in the tests that refuse them.
- AC-15: proven: every run used local bare remotes and a fake publisher.
- AC-16: proven by `test_promote_qa_two_projects_and_an_unchanged_sdk` and `test_promote_qa_stops_on_pending_work`.
- AC-17: proven, run 3 steps 1 to 5; `test_production_moves_the_requests_to_done_and_pushes_them`.

### Checks

- The stages' own tests, an independent `qa` per stage, three end-to-end runs; the suite and the review of this merge
  in the Execution block of `git-flow-2`.

### Left

- The adoption of `qa` on this repository (`docs/releases.md`), by the owner outside Claude Code.
