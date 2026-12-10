# Changelog

The history of this repository: the maintenance of the project (`CLAUDE.md`, `.claude/`, `tests/`, `maintainers/`,
`i18n/`, `docs/`, `README.md`) in detail, and each product change as a summary under "Product". The product's own
changelog, with the detail, is [`workspace/CHANGELOG.md`](workspace/CHANGELOG.md).

The versions here are the maintenance's own, apart from the product's: tags `vmX.Y.Z` (candidates `vmX.Y.Z-rc.N`), the
first `vm0.2.0`, continuing the numbering of the sections below; the product's are `vX.Y.Z` (and its GitHub releases).
A section records, under "Product", the publication of the product version it ships, when there is one
([releases](docs/releases.md)).

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the versions
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Product

- `rules/security.md` and `rules/review.md` agree on what stops a merge: the closed list of hard rules refuses what
  the person asked, and a review BLOCKER returns the agent's work ([product changelog](workspace/CHANGELOG.md)).

- The pending panel of `/new-request --status` in the layout asked for: subject groups, two tables, inferred
  criticality, running requests with their session, With you, Dead sessions and Next to run, straight from
  `index status`; the index fields `subject` and `criticalityInferred` ([product changelog](workspace/CHANGELOG.md)).

- The flow without `qa` for `custom/`, its POCs and its tools, with a read-only copy of `main` of `custom/` that
  `/my-docker` starts the stacks from; the exact version of an installation; the usage log with its local telemetry
  option; the footer, the operation report and `/bug-report`; the flow probe in the product; test levels, environment
  limits, the circuit breaker and subagent briefs; the `@` pointer convention with a session index hook; one rule for
  the end of an operation; fixes of the `Stop` hook, of the merge of `custom/` and of the requests a promotion moves
  ([product changelog](workspace/CHANGELOG.md)).

- `custom/my-docker/`, the home of general containers created by `aiwp new` and `aiwp update`, the `/my-docker` skill
  that starts and stops its stacks on logic shared with `/run-tools`, and a highlighted message for a folder that is
  not empty at install ([product changelog](workspace/CHANGELOG.md)).
- `index status`: one command builds each view of `/new-request --status`, Markdown and JSON, deterministic: the
  pending panel per project with a traffic light per row and the next request and plan to run, one table per status
  for the other views, labels in the person's language; the skill shows its output as it came, outside a code block
  ([product changelog](workspace/CHANGELOG.md)).
- Requests and plans of `custom/` on an index (`index.json` per collection, a folder per status, `scripts/index.py`, its
  own merge driver), with every move of the lifecycle made by the script: `/request --status`, `--drop`, `/archive`,
  `/new-request --status` ([product changelog](workspace/CHANGELOG.md)).
- What exists nowhere else, or what something running uses, lives in a new git-ignored `.work/` (work clones,
  worktrees, `request.md`, the deploy checkout, playgrounds, a promotion's worktrees); `tmp/` can be deleted at any
  time, and `aiwp update` moves the old paths once (`scripts/work-folder.py`) ([product changelog](workspace/CHANGELOG.md)).
- `/merge` writes the changelog entries at every merge, under `## [Unreleased]` with no number; the version comes
  from the promotion or the fix ([product changelog](workspace/CHANGELOG.md)).
- The git flow `developer` → `qa` → `main` in every repo of `projects/` (decision record 0006): one table of branch
  types (`scripts/git-flow.json`), `/merge` with no parameter into the destination of its branch type,
  `/promote qa` (candidates `vX.Y.Z-rc.N`) and `/promote main` (finals `vX.Y.Z`, the cycle close), `/bugfix qa|main`
  with its way down in a chain; the dependency graph and the version engine (at most a minor; a major only on
  request); one atomic push per publication; a protected `main` through a pull request.
- The locks of the flow inside a session: creation, commit and merge locks, a git facade on the session's `PATH`, the
  flow guard of `guard-bash` and the write hook `guard-write.sh`; no release of the locks inside a session; two new
  hard rules; one operation at a time per repo, resumable, with a closing check.
- The proof of each step: a work session tests only its difference, the suite of the difference runs at `/merge`,
  `/promote qa` proves the difference once, and `/promote main` plans its full proof of the repos promoted and proves
  the documents it promotes (`scripts/flow-docs.py`). A finding stops a promotion before the branch moves and takes
  its fix route (`fix/` and `/merge` for `qa`, `/bugfix qa` for `main`).
- The adoption (`migrations/0.2.0.md`): `qa` created on each remote at the code in QA or the tip of `main`, by
  `/normalize-projects`, which no longer releases `main`; POCs and tools of `custom/` become repositories of their
  own (`scripts/custom-repos.sh`); `aiwp-cmds.sh release` removed.
- Requests are saved in English and plans in the person's language; whatever is shown is in the person's language,
  but code and configuration, shown exactly as they are.
- `/draft-prompt` organizes a loose text into a plan placed in a priority order with a criticality; `/draft-request` is
  renamed `/new-request`, which takes a text or a plan, accepts the improvements it proposes one by one, and shows a
  summary instead of the whole request.
- The i18n check of the product gate also requires the translations of every README and of the root `docs/`, and can
  report them as pending (`--i18n-pending`).
- `/promote main` ends with a final review of everything since the last final tag, once per project, by the three
  questions of every merge review.
- A request lifecycle (pending, `qa/`, `done/`) with an Execution block at each merge, its `requests/` folder in a
  new custom layer from the first commit; the versions per project with
  the project's own changelog in its root repo; any project layout, nested repos included; `/prompt` becomes
  `/request`; the prompt log moves to `logs/`; no backlog.
- `/run-tools` and `tools/compose.yaml`: the local tools started by checkbox, the container ones in one compose group,
  their configuration from `custom/`.
- The container consoles animate opening and closing a Compose group, and the chevron of the jobs panel rotates; the
  menu switch is now "Animations".
- `make check` of the container consoles fails on a high `npm audit` finding instead of ignoring it.
- Configurable rules: the custom layer turns optional core rules, skills and agents off, replaces a core rule, and
  keeps its own in `custom/my-rules/` (was `custom/rules/`); the mandatory core in `rules/manifest.json`; `/rules`.
- Work in a clone with no question (`guard-bash` approves lines that stay in it, allow rules from `setup-claude.sh`,
  "Run it alone"), a Docker copy per task in its own `agent_` group on internal networks, `/docker-deploy` for the
  final stack, the merge only on the person's order, and the merge review by three questions with a return review
  after fixes (decision record 0004).
- Validators refuse only a closed list of hard rules; the rest is a warning shown once (a numbered warnings board
  with a risk level per warning, before the closing board of a wave and before the merge, waiting for a decision on
  each; `/new-request` with "Authorizations"); one review per merge, effort `medium` into `developer` and
  `high` into `main`; the gate's non-secret checks, four asks of `guard-bash` and the copy's unsafe services become
  warnings (decision record 0005).
- `guard-bash`: a line refused with "Run it alone" shows the warnings of its other commands, as a question does.
- The preferred language of communication: asked by `aiwp new` and kept as the Claude Code setting `language`, which
  wins over the language of a request file; the single-agent mode is removed.
- `/import-workspace`: the work of an older workspace brought into this one by `scripts/workspace-import.py`, never
  its rules, losing nothing and showing no secret: every folder accounted for, code found by its files, POCs, tools
  and projects chosen in rounds of checkboxes, each copied whole as it is (repositories with `.git`, worktrees, work
  clones and uncommitted files; a folder with no repository as a local repository with its split history), hooks and
  command settings disabled in the copy, only what gitleaks finds safe committed; pending work and backlog as
  requests; `aiwp-cmds.sh bring-branch`, and `bring` with a read-only source and partial bring of a folder with
  missing objects.
- A request in progress: `/request` moves it to `custom/requests/doing/` when its clone opens, no board offers it
  again, and running it again asks resume or start over; `/merge` takes it to `qa/`.
- `/pilot assisted`, the default of a new workspace: `auto` plus short boxes that explain the flow at the moments a
  newcomer gets it wrong, each waiting for Continue, Don't show this again or the better way; `/pilot auto` makes
  `auto` the default, kept per workspace in `.claude/pilot-mode`; an existing workspace with history updates to
  `auto`. The `aiwp` suite is split in three to stay under the time budget.
- `install.sh --developer`: the unreleased product, from the newest commit of `developer`, for testers.
- The Docker network guard: the installer requires Docker and sets an uncommon address range, every session and
  every publication checks for a conflict with the machine's network (boxes A and C), `aiwp network [--fix]`, two
  hard rules enforced by `guard-bash`, and a playground without Docker on portable versions.
- Profiles (developer, architect, qa, reviewer) with `/profile` and its shortcuts; the developer's effort ladder kept
  by `scripts/attempts.py`; the qa at `/merge` and mutation on the production's difference in a disposable copy
  (`scripts/qa-copy.py`); `sonar.sh check`; screen checks only on a local browser; `aiwp update` renames
  `implementer` and `test-engineer`.
- Session names that follow the life of a request (`ai-workspace-NN`, `rq-<words>`, `rq-done-`, `rq-closed-`, the
  `/promote` and `/bugfix` sessions), never one another open session of the machine holds, in any folder;
  `/rename-workspace`; the request's `**Session:**` line. The names, commands and request folders are a profile of
  `session-rename.py`, so the maintenance runs the same code. A name a skill records shows in a few seconds: a
  background Haiku subagent ("Rename trigger, just say Ok") fires the hook when it ends.
- Every question Claude asks (`AskUserQuestion`) follows one decision format (problem, example, alternatives with
  their result, recommendation, decision), kept by a hook of the workspace scope that refuses a question out of it.

- `/draft-prompt` and `/new-request` write a plan or a request in a work clone of `custom/`, on a `docs/<slug>`
  branch, and it reaches `custom/` only through `/merge`; nothing commits in the checkout of `custom/`
  ([product changelog](workspace/CHANGELOG.md)).
- A change is tested in the request that makes it, never again by `/merge`, `/promote` or `/bugfix`; one temporary
  repository with return points for a request that validates git; the hooks and the facade check keep their bytecode
  in `.work/cache/python/` (`scripts/run-cached.py`), protected by the guards and the `deny` rules and emptied by
  `aiwp update`; `scripts/run-record.py`, the execution record of a work branch, and
  `scripts/performance/request-time.py`, where the time of a request goes
  ([product changelog](workspace/CHANGELOG.md)).
- `tools/telemetry-relay`: a local OTLP relay with no Docker that fans out the telemetry to several destinations,
  each with a queue and a dead letter of its own that survive a restart, a loopback screen with the settings actions,
  a menu launcher, and an opt-in list of local networks allowed to send to it (`RELAY_ALLOWED_NETWORKS`)
  ([product changelog](workspace/CHANGELOG.md)).
- A warning is only one of three cases (what the session cannot resolve, a hard rule, a request that breaks a flow),
  defined once in `workspace/rules/security.md` "Warnings"; a small defect in scope is fixed, a `FIX` in the reports
  of the qa and the reviewer, and each warning names its case instead of a risk level
  ([product changelog](workspace/CHANGELOG.md)).
- The session names `plan-<words>` and `new-rq-<words>` at the first save of `/draft-prompt` and `/new-request`, and
  their closed forms at the merge of their clone ([product changelog](workspace/CHANGELOG.md)).

### Added

- The request `session-numbering` (`maintainers/requests/to-do/session-numbering.md`): a new numbered session name
  is the highest number among the numbered sessions open, plus one (`01` with none), counted by the name Claude Code's
  registry shows, and the store follows a name changed outside; item 1 of the draft plan `product-use-fixes`
  (`maintainers/plans/planning/product-use-fixes.md`) records the decision.
- The request `status-panel-next-and-none` (`maintainers/requests/to-do/status-panel-next-and-none.md`): the
  pending panel names the same next request as `index next`, and its empty lines agree with their section.

- `tests/caw-telemetry.py`: a local receiver of Claude Code's OpenTelemetry for the maintenance (`127.0.0.1:14318`,
  `start|stop|status|env`), writing what it receives in `logs/telemetry/`, with its tests
  (`tests/test-caw-telemetry.py`) and the area `telemetry-receiver` of `tests/proofs.json`.

- The request `maintainer-layer-conflicts` (`maintainers/requests/to-do/maintainer-layer-conflicts.md`), from its
  plan, now promoted (`maintainers/plans/promoted/maintainer-layer-conflicts.md`): find the pieces of the maintenance
  that conflict with each other and the product rules restated in it without the reference, revalidate each finding
  with a subagent with no context, and fix the confirmed ones so the maintenance keeps only its difference.
- The request `real-warnings-only` (`maintainers/requests/to-do/real-warnings-only.md`), from its plan, now
  promoted (`maintainers/plans/promoted/real-warnings-only.md`): a warning only when it is real (the session cannot
  resolve it, it breaks a hard rule, or the request breaks a flow), no confirmation loop on simple changes, and the
  definition kept once in the product, the other rules and the layers pointing to it.
- The request `my-docker-import` (`maintainers/requests/to-do/my-docker-import.md`): the step4 of `my-docker`, the
  stacks of an older workspace in `/import-workspace`, taken out at its merge; `ready` false until the request of the
  plan `migration-references` exists.
- The requests `deliver-ready-software` and `product-first-maintenance-rule`
  (`maintainers/requests/to-do/deliver-ready-software.md`, `maintainers/requests/to-do/product-first-maintenance-rule.md`)
  and the draft plan `maintenance-scripts-folder` (`maintainers/plans/planning/maintenance-scripts-folder.md`): the
  skills that plan and run a request open with the rule that a request delivers ready software, whose tests are never
  part of running it; the maintenance's skills and review rule open with the rule of the product first and the
  maintenance by reference, with a `target` field in the index and the duplicate scripts decided with the owner; and
  a proposal to move the maintenance's scripts out of `tests/` into a `scripts/` folder.
- The request `status-panel-layout` (`maintainers/requests/to-do/status-panel-layout.md`): a new layout for the
  status views of `index status`, a header line and, per group, two Markdown tables with a traffic light, then the
  next one to run, labels in the owner's language.
- The plan `workflow-orchestration` (`maintainers/plans/planning/workflow-orchestration.md`), a draft with high
  priority: orchestration of subagents by Claude Code's `Workflow` tool, product first, the maintenance only importing
  it through its layers, with the gaps left as questions.
- The plan `local-telemetry-collector` (`maintainers/plans/promoted/local-telemetry-collector.md`) and its request
  `local-telemetry-collector` (`maintainers/requests/to-do/local-telemetry-collector.md`): a new product tool,
  `telemetry-relay`, a local service with no Docker that fans out OTLP telemetry to several destinations, with a
  queue and a dead letter per destination, a screen and a menu launcher.
- The request `product-urgent-fixes` and three plans from the real use of an installed workspace
  (`maintainers/requests/to-do/product-urgent-fixes.md`, `maintainers/plans/promoted/product-urgent-fixes.md`,
  `maintainers/plans/planning/product-use-fixes.md`, `maintainers/plans/planning/product-import-improvements.md`): the
  Stop hook that asks only the session owning a clone, the merge of `custom/` no longer blocked by a running request,
  the project flow without `qa` for `custom/`, POCs and tools, a detailed usage log with `/bug-report`, a local
  telemetry receiver, the flow probe in the product, the version of an installation from `developer`, and tests in the
  smallest slice; then the daily-use fixes with the user experience on par with the maintenance, and the import
  improvements last.
- `caw-work.sh index status` passes `/caw-request`, `/caw-new-request`, `caw-work.sh status`, the open works of this
  root and the `language` of the root's `.claude/settings.local.json` to the product's `index status`, and
  `/caw-new-request --status` maps to it.
- The request `maintenance-speed-part-1-1` (`maintainers/requests/to-do/maintenance-speed-part-1-1.md`): the product
  gate's suites and the `test-caw-work.sh` scenarios in parallel, a proof the clone changed under said at once,
  `request-time.py` windows, and a throwaway sample project to time the validations on agent-written code.
- The plan `status-doing-branch` (`maintainers/plans/planning/status-doing-branch.md`): the branch missing from
  `index status --doing`.
- The request `my-docker` and its plan (`maintainers/requests/to-do/my-docker.md`,
  `maintainers/plans/promoted/my-docker.md`): `custom/my-docker/` as the home of the person's general containers, the
  `/my-docker` skill on logic shared with `/run-tools`, the stacks of an older workspace in `/import-workspace`, and a
  clear message for a folder that is not empty at install.
- The plan `migration-references` (`maintainers/plans/planning/migration-references.md`): one rule of references for
  a migration, owned by `/normalize-projects` and read by `/import-workspace` through an `@` pointer, so moved paths
  and remapped ports are fixed in the migration itself.
- The request `new-request-status-script` and its plan (`maintainers/requests/to-do/new-request-status-script.md`,
  `maintainers/plans/promoted/new-request-status-script.md`): `/new-request --status` built by one command of the
  index script, as text and JSON, the same output for the same index.
- The flow probe (`.claude/flow-probe.md`, temporary): while the plans and requests flow on the index is not proven
  by real use, `/caw-draft-prompt`, `/caw-new-request`, `/caw-request`, `/caw-merge`, `/caw-promote`, `/caw-bugfix`
  and `/caw-archive` check the places of each operation they perform, append one line to `logs/flow-probe.jsonl` and
  show a probe board; `index-json-revalidate` now reads that log, removes the probe once every operation was seen
  OK, and fixes only what a failure names.
- `/caw-request` checks a request against the format of the index first (`workspace/scripts/request-format.py
  --root maintainers --no-focus`), and one written before the index is converted by the first commit of its work;
  `/caw-new-request` delivers only a request that passes it; the session index says when to read
  `request-writing.md` for it.
- `tests/caw-migrate-index.py` and its answers: the one move of `maintainers/` to the index, run once by the owner on
  `developer` right after this merge, outside Claude Code, with a `--dry-run`.
- The request `test-install-from-a-clone` (ready), from the warnings board of `index-json-part-5` (W-3).
- `bash tests/caw-work.sh drop <name>` and `archive`, transition commits of the index on `developer` like `start`,
  and the skill `/caw-archive [--plans | --requests] [--days N]`: the requests in production and the plans promoted
  for more than N days (default 7) listed, then moved to `maintainers/archive/` in one transition commit.
- The request `aiwp-remove-v2` (ready, round 2, after `work-folder`), from the plan `aiwp-remove` with the
  owner's decisions D-8 to D-18: `aiwp remove <folder>` removes one installed workspace and keeps `custom/`,
  `projects/`, the logs and the history, stops only on work the deletion would lose, has a `--dry-run` and never
  touches Docker; the old request `aiwp-remove` retired to `maintainers/requests/done/`, replaced by it.
- The plan `work-folder` evolved with the owner's decisions and its request `work-folder` (ready, round 1):
  what exists nowhere else (work clones, worktrees, a stopped stage's `request.md`, analyses, draft requests) moves
  from `tmp/` to a git-ignored `.work/`, in the product and the root, by a direct path replacement, with a one-time
  migration script for the root; `tmp/` keeps only what can be deleted at any time.
- This changelog of the repository, next to the product's.
- `/caw-merge`, with no parameter: the work of the session into `developer` through the suite of the difference and a
  clean-context review, writing both changelogs under `## [Unreleased]`. Every push it makes comes right after a
  passing suite on that same commit, so nothing reaches this public repository without the company-terms scan.
- Requests in `maintainers/requests/` for the features discussed and not built yet (among them a hotfix flow from
  `main`, and the findings of the reviews), in the order they run, and the
  `/rules` lessons and the local delivery of `/fork-my-rules` in the `rules` and `fork-my-rules` requests.
- `maintainers/requests/done/`: delivered requests, and every plan the owner approves, recorded at approval.
- `maintainers/requests/qa/`: the requests on `developer` or in homologation, not in production yet, each with what
  each merge did; the
  backlog becomes pending requests (`idea` or `ready`).
- `tests/check.sh` checks every `caw-*` layer, whatever its name: its `@` line names an existing product skill (the
  same-named one when there is one) and its three sections are there; a `caw-<name>` with no `@` line next to a
  product skill `<name>` fails.
- `docs/`: the documentation of the project: getting started, features, commands and updates, hooks, the repository,
  contributing, maintenance, releases and translations.
- `pt-BR` and `es` translations of `docs/` and of every README outside the product, each with a language links line.
- `tests/caw-work.sh`: opens a work clone (`open <type>/<slug>`), runs a closed list of commands in it (`run`),
  publishes what changed (`publish`: a tool as a Docker copy, the installer, a hook, a script or a rule as a test
  installation), pushes and closes it (the work folder first, a read-only test installation in it included, then
  the remote branch, so a failed delete never leaves a clone without its branch); the clone's hooks push its branch
  after each commit only after the company-terms scan of what leaves, and refuse `developer`, `qa`, `main`, tags and
  force. `.claude/settings.json` allows
  it and edits of `tmp/work/` with no prompt, so the one prompt of a task is the push of `developer`.
- `/caw-pilot` and `/caw-docker-deploy`, the layers of `/pilot` and `/docker-deploy`.
- The request `validators-warn-not-block`: validators block only real errors, the rest is a warning.
- `.claude/rules/security.md` "Hard rules", the product's closed list with this repository's rows over it, and
  "Warnings": a company term in what a work clone pushes is a warning, the push waits, and
  `bash tests/caw-work.sh push <work> --accept-terms` (an ask prompt: the owner's confirmation) records it in a
  private file next to the terms list and pushes; `check.sh` repo-terms honours it, and a new term warns again.
- The session index, a hook of the root: at the start of a session and after each compaction,
  `tests/caw-session-index.py` tells the session which rule to read before which task, built from the product's own
  index (`workspace/AGENTS.md` "Reference") with `.claude/session-index.md` over it (rules left out, such as
  `quality.md`; words mapped, such as the gate to `/caw-merge`; rows only this repository has). It also defines the
  pointer: a line holding only `@<path>` in the root `CLAUDE.md` or a rule or skill of `.claude/` names a file to read
  in full from the root; any other `@`, in a file of `workspace/` too, is not one.
- `tests/check.sh` checks the rule layers and the index layer in `caw-layers` (a rule with a product counterpart that
  is not a layer, a layer whose product rule is gone, a missing section, the hook missing from the settings), with
  scenario tests (`caw-layers-tests`), and runs the hook's scenario tests (`caw-session-index`).
- The requests `warnings-board` (the numbered warnings board with risk levels before the closing board),
  `preferred-language` with its plan (the reply language as Claude Code's `language` setting) and
  `validators-follow-ups`.
- The plan and request `draft-prompt`: `/draft-prompt` turns a loose text into a plan placed in a priority order with
  a criticality, or prints it with `screen`; `/draft-request` renamed `/new-request`, taking a text or a plan and
  showing a summary instead of the whole request; plans saved in the person's language, requests in English, and
  the screen always in the person's language, but code and configuration.
- `/caw-draft-prompt`: a loose text of the owner becomes a draft plan in `maintainers/plans/`, in the owner's language,
  placed with a criticality in the new section "Pending, by priority" of `maintainers/plans/README.md`; nothing is
  committed. `/caw-draft-request` is renamed `/caw-new-request`, which from a draft plan writes into it the options,
  the recommendation and the decisions, with the improvements the owner accepts, then the request (`process.md`
  steps 2 and 3).
- Review fixtures (`tests/review-fixtures/`): one made-up change per hard rule, expected BLOCKER, and three expected
  WARNING only; `/caw-promote main` reviews each once per production (`reviewer`, effort `medium`) and judges the
  reports with `tests/review-fixtures.sh`; a failing fixture is a warning of the production, read to tell a
  fixture's own defect from a review rule that drifted. `tests/check.sh` checks the judge and the set
  (`review-fixtures`), never the model.
- `tests/caw-language.py`, a second SessionStart hook at the root (start, resume, clear, compact): with no `language`
  setting in the root `.claude/settings.local.json` or the user settings, it has the session ask the preferred language
  of communication first and save it there; with one, it prints nothing; it never fails a session start. Its
  scenarios run in `tests/check.sh` (`caw-language`). `bash tests/caw-work.sh open` copies that `language` into the
  clone's own `.claude/settings.local.json`, so a session inside a clone replies in it too.
- The plan and request `import-workspace`, proven on a copy of a real older workspace (its AC-10, recorded in the
  request without names); the request `import-workspace-code-folders` with its plan (every code folder found by
  extension, POC, tool or project in rounds, a local repository with its history), from a warning of that run, built
  and proven again on that copy (its AC-12), with the owner's decision D-7 (the import loses nothing and shows no
  secret: what is local is copied as it is); the
  plan `terms-list` (the company-terms list of the maintainer machine), decided as is.
- A request in progress: `bash tests/caw-work.sh start <name>` moves a ready request to `maintainers/requests/doing/`
  and sets its row's new Status column to `doing`, in one commit pushed to `developer` before the clone opens: the
  one exception to `developer` moving only by `/caw-merge`, refused unless the root is clean, equal to
  `origin/developer`, and the commit is only that rename and that cell. `/caw-request` resolves `doing/` and asks
  resume or start over (`open --resume`, `close --discard --start-over`); `open --request <name>` records the
  request of a work, and `close --discard` makes the reverse commit; `bash tests/caw-work.sh status` prints the
  request of each work (`request=`) and a request of `doing/` no work records (`stale:`); `/caw-merge` moves the
  request from `doing/` to `qa/`; no closing board offers a request in progress.
- `/caw-pilot assisted` at the root, the default: the root `CLAUDE.md` "Pilot mode" imports the git-ignored
  `.claude/pilot-mode.local.md` that `/caw-pilot auto` and `/caw-pilot assisted` write (a missing import is skipped
  silently, so no hook was added for it); in `assisted` the session reads `.claude/assisted.md`, a layer over the
  product's `rules/assisted.md` with the maintenance's situations (the first reply, a change with no request, a commit
  or push on `developer` or `main`, something private to commit, a new task after a closing board, a translation
  between releases), which `tests/check.sh` checks with the other layers (`caw-layers`). A session started in a work
  clone, where Claude Code skips that import, gets the mode from `tests/caw-session-index.py`, which reads the root's
  file. The request `assisted-mode`, proven in real sessions of a test installation and at the root.
- The plan and request `session-names`: session names that follow the life of a request (`ai-workspace-NN` for a new
  session and after `/clear`, `rq-<words>` on `/request`, `rq-done-` with the closing board, `rq-closed-` at the
  merge, `fix-` in their place for a fix, `ai-workspace-release-<project>` for a promotion), `/rename-workspace`,
  and `/rename` left to Claude Code; checked against the Claude Code hooks documentation.
- The request `custom-skeleton-requests-folder`, from a test installation: a new custom layer (`aiwp new`, an empty
  remote too) starts with its `requests/` folder, kept by a `.gitkeep`, and its README names `doing/`.
- The plan and request `docker-network-guard`, first of round 0: a task copy's Docker network took the address of
  the home router (Docker's default pools include `192.168.0.0/16`, and its overlap check runs only when a network is
  created) and cut the machine's network. The installer requires Docker and sets an uncommon address range, every
  session starts by checking for a conflict (a box in the terminal even with no network), a hard block on publishing
  to Docker while one lasts, the fix through `aiwp network --fix`, and a temporary playground with portable versions
  in place of a blocked publication.
- The request `docker-network-guard`, built in five stages: the review fixtures `f10` and `f11` for its two hard
  rules; the suites that create real Docker networks (`aiwp-cmds`, `guard-bash`, `tests/test-caw-work.sh`) run the
  network check first and fail on a conflict; `/caw-docker-deploy` and `/caw-test-install` start with the check and
  box C.
- The request `merge-main-all-projects`, round 0, later absorbed by `git-flow` into `/promote`: the projects with
  something to promote listed to choose from; only what is on the source branch reaches the destination, and pending
  work or a BLOCKER in one selected project stops the whole promotion; each project keeps its own versioning; a script
  reads `projects/` with no model call. It incorporates `merge-project-name` and `release-per-project-proof`.
- The plan and request `profiles`, round 1: each run works in one profile (developer, architect, qa, reviewer), which
  defines behavior and never the model; the developer's effort ladder (`high` on its own, `xhigh` only with the
  owner's approval, never `max`), qa and review with no context of the work, mutation testing only on the production's
  difference in a temporary copy, `/profile` and its shortcuts, the rename of `implementer` and `test-engineer` in
  `aiwp update`, and the `caw-` layers.
- The profiles in the maintenance: `.claude/agents/developer.md`, `architect.md`, `qa.md` and `reviewer.md` are
  layers over the product agents (the duplicated reviewer text gone), checked by `caw-layers`; `/caw-profile` and its
  shortcuts layer the product skills; `/caw-request` takes a loose request of `tmp/requests/`, follows the Profile
  column and keeps the effort ladder with `workspace/scripts/attempts.py --root`, its counter
  `tmp/work/<work>/attempts.json`, which `bash tests/caw-work.sh close` deletes with the work; `/caw-merge` calls the
  qa.
- The plan and request `test-the-difference`, round 1 after `profiles`: while implementing only compiling and the
  unit tests of what changed, one proof of the difference when the work is done, any language; a production proven by
  dependency since the last tag instead of every suite; the suites of `tests/check.sh` itself only when their inputs
  changed; a warning for a changed code file past 800 lines; `quality.md` and the agents as maintenance layers, the
  duplicated test cadence removed.
- The plan and request `git-flow`, last of round 1: the git flow `developer → qa → main` here and in the
  projects of the product, decided by scripts from one source of truth and enforced by a facade, a guard and hooks,
  never against the human outside a session; the branch type from its name (`fix-qa/`, `fix-main/`, the way down
  with the merge sha); `/merge` with no parameter, `/promote qa|main` and `/bugfix qa|main`; release candidates,
  dependencies and artifacts by the dependency graph, the automatic cycle close; POCs and tools of `custom/` as
  repositories of their own. It absorbs `merge-main-all-projects` and replaces `qa-validation-on-developer`, both
  now in `maintainers/requests/done/`. Built in eight stages, with its execution plan in `maintainers/plans/git-flow.md`
  and three end-to-end runs in test installations with local bare remotes; it incorporates `release-main-sha-check`
  (to `done/` with a note).
- The request `git-flow-2`, part 2 of `git-flow`, entering `developer` with it: what each step proves (a stage only its
  difference, `/caw-merge` the suite of the difference, `/promote qa` the difference once, `/promote main` the full
  proof of what it publishes, planned first, and the proof of its documents), where a promotion sends what it finds,
  and the maintenance's own version and tags; proven by one more end-to-end run in a new test installation.
- From the warnings of `git-flow`: the requests `projects-pre-push`, `promote-blocker-check`, `fast-suites` and
  `split-guard-flow`, and the plan `flow-dry-run` (a dry run before every real flow command); from the owner, the
  request `new-request-split-parts`.
- `/caw-promote qa|main`, the layer of `/promote` for this repository's two projects, the product and the
  maintenance, each with its own tags: `qa` takes the last version of `developer` as the candidates (the
  translations brought up to date once per cycle, the proof of the difference, `Published in qa` in the requests of
  `qa/`), `main` the homologated candidate as the finals (the plan of the full proof of the side that changed, the
  document proof of what `main` gets, the review fixtures, the final review, the requests of `qa/` to `done/`, then
  the cycle close of `qa` and `developer`). A promotion with no product change promotes the maintenance alone.
- `/caw-bugfix qa|main`, the layer of `/bugfix`: a fix of `qa` or `main` from its last version, in the maintenance's
  series always and the product's when the fix changes it, then its way down one step at a time.
- The maintenance's own versions: the root `CHANGELOG.md` is versioned apart from the product, with tags `vmX.Y.Z`
  (candidates `vmX.Y.Z-rc.N`), the first `vm0.2.0`, beside the product's `vX.Y.Z`, each series with its own rc
  counter; the installer still reads only `vX.Y.Z`. A publication that changes the product makes both tags and the
  root changelog records it under `### Product`; one with no product change makes only the `vm` tag. All the refs of
  a publication (the branches and the tags) go in one atomic push or none: a remote with no atomic push stops it
  with nothing published.
- `tests/caw-work.sh promote qa|main` (`--open`, then the publication of the judged sha), `bugfix` and `down`, which
  alone move `qa`, `main` and the version tags from the root, after the company-terms scan; `open` takes the base
  from the flow's table, and a clone's hooks also refuse `qa` and anything from a promotion clone (`tests/lib/flow.sh`).
- The root guard of the git flow: `tests/caw-guard.sh` before each Bash call and each write refuses a move of `qa`,
  `main` or a tag outside `/caw-promote` and `/caw-bugfix`, a write inside a `.git` folder and what skips the hooks of
  a clone; `tests/caw-guard.py session-env` puts the git facade `tests/facade/git` first on the session's `PATH`;
  `tests/caw-order.py` records the owner's `/caw-promote` and `/caw-bugfix`. They reuse the product's logic with this
  repository's paths, and a deny rule keeps the session off `.history/merge-orders/`.
- `tests/check.sh --part product|maintenance`: the proof of one of the two projects of this repository; a change to
  `docs/`, `README.md` or the `README.md` of `maintainers/` alone runs the gate's checks with no suite, and `i18n/`
  the translation check.
- The review fixtures `f12` (a branch started on a base its name does not give) and `f13` (the flow's locks passed
  from inside a session), both expected BLOCKER.
- `docs/releases.md` describes the git flow of this repository: the branches, the two changelogs and their tags,
  `/caw-promote qa`, `/caw-promote main`, `/caw-bugfix`, the adoption of `qa` (run once by the owner outside Claude
  Code, at the tip of `main`) and the installers and tags; `docs/getting-started.md` says how to install a candidate
  (`AIWP_REF=vX.Y.Z-rc.N`).
- The request `ask-question-format`: every `AskUserQuestion` in one decision format (problem, example,
  alternatives with their result, recommendation, decision), shown in the person's preferred language; a hook of the
  product registered in the workspace scope only, and in a clone of this repository a choice, asked once, of the root
  or the user settings of the machine.
- The plan and request `plans-and-requests-branch`: writing a plan or a request follows the flow of any task, on a
  work branch named from its subject and merged by `/caw-merge`, in the maintenance and in `custom/` of the product;
  `/caw-merge` and `/caw-commit` no longer commit at the root, so no file is left loose on `developer`.
- The plan `index-json`: one `index.json` per collection folder (requests, plans, the archive) as the only source of
  the status, written only by a product script that the maintenance calls through a wrapper; request status and
  folder by the position of the code in the git flow (`to-do`, `doing`, `dev`, `qa`, `main`); moves with no content
  change as transition commits on the source branch, start and promotions included; a structured three-way merge of
  the index; `/new-request --status` to list, `/request --status` to sum up the running session, `--drop` and
  `/archive`. Two short plans of next steps: `scripts-no-copy` and `index-everywhere`.
- The request `index-json`, in five chained parts (`index-json-part-1` to `-part-5`): the index script with its
  schema and its structured merge (a git merge driver, refused when not configured), the product's requests and plans
  on it (steps with their model and effort, `--status`, `--drop`, `/archive`), the product's git flow on it, the
  maintenance and the migration of `maintainers/`, and an end-to-end proof. The promotions move their requests inside
  the version commit they already make, so no commit is made on `qa` (plan D-28, over D-23). By the owner's exception
  (D-27) it runs before `git-flow` is on `developer`, in one clone that merges `feat/git-flow`, and its `/caw-merge`
  waits until `git-flow` is on `developer`.
- The plan `aiwp-remove`, with the owner's decisions: `aiwp remove <folder>`, product only, removes one installed
  workspace but keeps the person's data (`projects/` through a temporary `.pre-remove` with a log a second run resumes
  from, `custom/` left in place, `logs/` and `.history/` under `pre-remove/`), with a new `README.md` in the person's
  language; it stops only on what would be lost (a work clone not on its remote, a running `claude`, an unreadable
  folder of another owner); it never touches Docker or Kubernetes and lists the workspace's running containers at the
  end. The request `aiwp-remove` gains the evidence from use and is to be retired for an `aiwp-remove-v2` written for
  the new git flow. Three draft plans: `commit-message-file`, `multi-workspace-install` (several workspaces on one
  machine and an uninstall, hypotheses) and `import-removed-workspace` (`/import-workspace` from the folder a remove
  leaves).
- The draft plan `work-folder`: what must not be deleted at any time (candidates: work clones, private analyses,
  draft requests, the notes of a stopped stage) leaves `tmp/` for a new git-ignored `.work/`, so `tmp/` can be wiped
  without worry; its scope (the maintenance only or the product too), what counts as not deletable and the move of
  the open clones are left as questions.
- `tests/caw-ask-question-format.py`: in a clone of this repository the question format is asked once, at the
  root (the root's `.claude/settings.json` runs the product hook) or global (a copy of the hook in `~/.claude/hooks/`
  registered in `~/.claude/settings.json`, which keeps every other key and a backup); the choice is kept in the
  git-ignored `.claude/ask-question-format.local`, with `set root|global` and `show`. Its suite runs in
  `tests/check.sh`, and `tests/test-install.sh` proves the hook is registered in the workspace and absent from
  `~/.claude`.
- The request `maintainers/requests/session-names-plans.md`: session names `plan-<words>` for `/draft-prompt` and
  `new-rq-<words>` for `/new-request` (and their `caw-` layers), closed at the merge of their clone; it runs after
  `session-rename-now`.
- The request `maintainers/requests/session-names-maintenance.md`: the session names of `session-names` also in
  the maintenance sessions (root and clones), from one implementation in the product; it runs before `index-json`,
  and `maintainers/plans/session-names.md` notes the lifted exclusion.
- Session names in the maintenance: `tests/caw-session-name.py`, a hook of the root at every session start and
  prompt, runs the product's naming with this repository's profile: `caw-NN` for a session at the root or in a work
  clone, `rq-<words>` of `/caw-request`, `rq-done-` at its closing board and `rq-closed-` at `/caw-merge`,
  `caw-release-<environment>` and `caw-closed-release-<environment>` of `/caw-promote`, `fix-`, `fix-done-` and
  `fix-closed-` of `/caw-bugfix`; one store at the root's `.history/session-names/` for the root and its clones; only
  the names, never the product hook's orders or project warnings. The `caw-` skills run its `done`, `closed` and
  `text` (allowed with no prompt), `/caw-new-request` writes the `**Session:**` line, and its suite runs in
  `tests/check.sh`.
- The areas of this repository and their proofs: `tests/proofs.json` (the paths of each area, the proofs whoever
  changes it calls, and the paths with no proof), read by `tests/proofs.py` (`list`, `areas`, `unmapped`, `check`)
  and printed by `bash tests/check.sh --list`. `.claude/rules/git.md` "Proofs" writes the git flow row out: the flow
  rehearsal, the unit tests of the flow guard and `tests/test-caw-guard.sh`.
- `bash tests/check.sh --validations --base <ref>`: the deterministic validations of the difference, never a suite:
  every changed path mapped to an area or to the paths with no proof (one in neither fails and is named), the layers,
  the lint and secrets of the changed files outside `workspace/` (Markdown included), the product gate's checks
  other than its suites, and the company-terms scan. `--merge` adds the check of the proofs: each proof of an area
  the difference touches needs a recorded pass on a commit that holds the last commit of the branch in that area,
  else it runs there, alone, and is recorded.
- The execution record in the work clones: `tests/caw-work.sh open` gives each clone the identity of its branch, and
  `run` records each command (its log, result, time and commit) under `.work/logs/<id>/` of the root, through the
  product's `run-record.py`.
- `tests/flow-lab.sh`: the one temporary repository of a request that validates the flow (a root on `developer`, a
  local remote with `developer`, `qa` and `main`, a work clone, running the branch's own flow scripts with the suites
  stubbed), in `.work/clones/<work>/agent-flow-lab/`; `mark` and `back` keep and restore every ref, the git state the
  flow reads and clean work trees by git's own commands; `rehearse` runs the chain once (two candidates, the
  production, a fix of `qa` and its way down, a fix of `main` and its ways down), each step checked and each refusal
  tested, resumable with `--from <step>`.
- `tests/proof-lab/`: the instruments of the investigation `request-speed`: ten planted defects that judge an
  arrangement of proofs (`defects.py`), and a small fixed reference request run end to end by a headless session in a
  throwaway copy with a local remote (`reference.sh`).
- The plan `maintenance-speed` (the final plan of the investigation, saved in Portuguese) and `request-speed`, and the
  requests `request-speed`, `maintenance-speed-part-1` and `maintenance-speed-part-2`.
- `/caw-draft-prompt`, `/caw-new-request` and `/caw-merge` map the product's `plan-` and `new-rq-` session names to
  `tests/caw-session-name.py text --kind plan|new-rq` and `closed`, and `tests/test-caw-session-name.py` proves them
  from a work clone in the main root's store; the request `session-names-plans`.

### Changed

- The maintenance keeps only its difference over the product: `CLAUDE.md`, `.claude/rules/`, `.claude/skills/caw-*`,
  `.claude/agents/`, `.claude/session-index.md` and `.claude/assisted.md` point at the product where they restated
  it and settle the places where they contradicted each other; `docs-writer`, `requirements-analyst`,
  `script-engineer`, `verifier` and `web-researcher` become layers over the product's agents, and
  `tests/lib/layers.sh` requires a layer of every agent with a product counterpart. `CLAUDE.md` step 4 says what
  the review returns (a BLOCKER of `workspace/rules/review.md`) apart from what refuses the owner's order.
- A company term found by `tests/check.sh` (`repo-terms`) or by the flow's scan of `/caw-promote` and `/caw-bugfix`
  is a warning the owner keeps with `--accept-terms`, no longer a refusal; `/caw-check` and `/caw-merge` say so.
- `tests/lib/caw_common.py` finds the main root of a clone, the merge orders and the work name once for every
  script; `tests/caw-guard.py`, `tests/lib/flow.sh`, `tests/flow-lab.sh`, `tests/caw-session-index.py`,
  `tests/caw-ask-question-format.py`, `tests/proofs.py` and `tests/caw-migrate-index.py` read the product's
  constants and modules instead of copies. `bash tests/caw-work.sh publish` reads the installer's area from
  `tests/proofs.json`, `run` accepts `python3 -I -B`, and `open` always asks the product's flow (`check-create`).
- The planted-defects proof of the `gate` area runs four defects at a time (`--jobs 4`), within the 15 minutes of a
  level 2 run.

- `bash tests/caw-work.sh index status` passes the close command and the session of each open work (through
  `tests/caw-session-name.py works`, the product's `session-rename.py`), with no logic of its own;
  `maintainers/groups.json` holds the six subject groups of the panel, and every active request and plan has its
  `subject` and, when none was written, an inferred criticality.

- `tests/caw-session-index.py` is a thin wrapper over the product's `workspace/scripts/session-index.py`, with this
  repository's paths; `CLAUDE.md` "Layout" and `.claude/session-index.md` follow the product's `@` pointers through the
  layers, and the area `hook-session-index` covers the product's script.
- `.claude/flow-probe.md` keeps only the maintenance's difference over the product's flow probe
  (`workspace/scripts/flow-probe.py`).
- `bash tests/caw-work.sh run` takes `--level 1|2|3|4|production` and `--class <class>` for the execution record.
- `/caw-promote qa` runs the review of the integration on the published candidate (a BLOCKER takes `/caw-bugfix qa`);
  `.claude/rules/process.md`, `.claude/rules/models.md`, `.claude/rules/review.md`, `/caw-request` and `/caw-merge`
  follow the product's test levels, circuit breaker and briefs; the agents of `.claude/agents/` leave the reading of
  their rules to the session that calls them.
- `docs/maintenance.md`, `docs/hooks.md`, `docs/getting-started.md`, `docs/commands-and-updates.md`,
  `docs/releases.md` and `docs/repository.md` describe the receiver, the session index, the exact version and the
  integration review.
- The request `product-urgent-fixes` moves to `dev` with its Execution block.

- `tests/test-install.sh` checks that `custom/my-docker/README.md` is there, uncommitted, after the installation and
  after `aiwp update`.
- The request `product-urgent-fixes` and its plan (`maintainers/requests/to-do/product-urgent-fixes.md`,
  `maintainers/plans/promoted/product-urgent-fixes.md`): four test levels, the environment limit with its version, the
  subagent brief carrying the rules that apply, a footer of every skill built from the execution record, an
  investigation circuit breaker, a review of the integration at the promotion to `qa`, one `@` pointer convention with
  a session index in the product and the maintenance's as its wrapper, and no rule left contradicting another.
- The maintenance moves its requests through the index: `bash tests/caw-work.sh start`, `close --discard`, the merge
  (`doing` to `dev` in the work branch) and `/caw-promote` (`dev` to `qa`, `qa` to `main` in the version commit);
  `bash tests/caw-work.sh index ...` wraps the product's script; `tests/check.sh` runs the index check and the
  migration's scenarios (`caw-migrate-index`); the layers, rules and READMEs ask the index.
- The request `aiwp-remove-v2` opens with a `**MUST:**` line: the command's tests are development tests, run again
  only when a change touches the command or what it calls, never by what uses it (a skill, a hook, `aiwp update`,
  the check of a merge or a promotion that does not touch it); AC-12 proves it, and the plan `aiwp-remove` records
  it as D-21 and names the work clones by their new place, `.work/clones/`.
- The root keeps its work in `.work/`, each folder named for what it holds: `tests/caw-work.sh` opens clones in
  `.work/clones/`, and the lock and log of each merge and promotion are in `.work/merges/`; the root guard, the git
  facade, the session index, the session names and the question-format hook find the main root from there;
  `/caw-request` reads `.work/request.md`, `.work/requests/` and `.work/notes/`; private analyses and drafts go to
  `.work/`, loose notes to `.work/notes/`; `/caw-docker-deploy` checks `main` out in `.work/deploy-main`;
  `.gitignore`, `claudeMdExcludes` and `Edit(/.work/clones/**)` follow. `tmp/` holds only what a command regenerates (test installations, rehearsals, logs).
  An open root moves once with a temporary script the owner runs, outside the repository.
- `.claude/rules/scripts.md`: a new script whose logic the product also needs lives in `workspace/scripts/`, and the
  maintenance calls it through a wrapper with no logic of its own, until the plan `scripts-no-copy` is requested.
- The `caw-` skills ignore the session renames and the `**Session:**` line of the product skills: no product hook runs
  at the root.
- The request `release-main-sha-check`: `main` and the tag only on the sha the checks judged, a tag-only step after a
  pull request into a protected `main`, the Execution block after fixes, the findings commit of the clone path. It
  incorporates `release-tag-after-pull-request`, `execution-block-after-fixes` and `clone-path-findings-loop`; it is
  itself incorporated into `git-flow`, which keeps its guarantees in `/caw-promote` and `/caw-bugfix`. The
  incorporated requests are in `done/` with a note, never run on their own.
- The request `merge-queue`: one merge at a time per git repository instead of a queue. A second merge on the same
  repository becomes a hard rule, a BLOCKER shown in red with no override; a queue file of the merges running, a log
  per merge, the recovery of an unfinished merge, a check at every merge, and the listing of stalled ones,
  `/merge-sweep`, in the product and the `caw-` skills; aligned in text with the git flow (`/promote`, `/bugfix`,
  the lock per repository the flow already takes).
- `CLAUDE.md` "Language": the session replies in the `language` setting, even when a request file is in English; with
  none set, in the language the person writes in. `.claude/rules/product.md`: the invariant "no language setting"
  becomes the preferred language as the `language` setting, asked at install.
- The `pt-BR` and `es` translations of the product's README, `docs/README.md`, `docs/usage.md` and
  `scripts/README.md` are up to date with their sources.
- `developer` is the default branch; `qa` and `main` move only by the git flow, `/caw-promote` and `/caw-bugfix`, on
  the owner's order, with no confirmation in between (`.claude/rules/git.md`, `security.md`: the hard rules gain
  `qa`). The maintenance is promoted alone too: "maintenance changes alone are never released" is gone.
- The maintenance rules with a product counterpart (`security`, `review`, `models`, `git`, `docs`, `scripts` of
  `.claude/rules/`) are layers over the product rule of the same name, which stays the one source: each holds only
  what differs here ("Ignore from the product rule", "Mapping", "CAW rules"), so the hard rules no longer live in two
  lists that can drift, and a line the product rule gains reaches the maintenance with no copy to update.
- `/caw-request` works in a clone on a work branch under `tmp/work/`, and finds a bare file name in
  `maintainers/requests/`, then `tmp/requests/`, then `tmp/`.
- The maintenance skills carry the prefix `caw-`, apart from the product's; `/caw-merge`, `/caw-request` (was
  `/caw-prompt`), `/caw-commit` and `/caw-new-request` are layers over the product skill of the same purpose.
- An approved plan is recorded as a pending request, no longer in `done/`.
- Plans are saved in the owner's language and requests in English; both are shown in the owner's language.
- A merge into `developer` checks and reviews only the difference that enters, by the three questions, with effort
  `medium` (`high` into `main`), the owner's authorizations in the brief, and a return review after the fixes of its
  BLOCKERs; a WARNING never blocks and goes to the warnings board, where the owner decides each one before the merge goes on.
  No independent review runs during the stages of a request, hooks and security included; a stage with warnings ends
  with the warnings board, and the closing board lists the owner's decisions.
- Translations are brought up to date once per cycle, at `/caw-promote qa`, by one agent; between promotions they are
  listed as pending, and `/caw-promote main` runs the strict suite.
- `/caw-promote main` ends with the same final review as the product's: since the last final tag, by the three
  questions.
- A stage tests only its difference (the tests of what it changed and markdownlint on the changed Markdown), never
  the full suite or `tests/check.sh`, which runs at `/caw-merge` with the review (`CLAUDE.md`, `process.md` steps 4
  and 5, `review.md`, the `developer` agent, `/caw-request`, `/caw-check`).
- `/caw-request`: a fix of `qa` or `main` not taken down yet no longer refuses the start; it says that `/caw-bugfix`
  ends it first. Its clone is always an ordinary branch on `developer`.
- `CLAUDE.md`, `.claude/assisted.md`, `docs/maintenance.md`, `docs/translations.md` and the README index describe the
  git flow, its promotions and its root hooks.
- `/caw-request` and `/caw-merge` no longer push the work branch by hand: the clone's hooks do; `/caw-commit` stages
  before it commits by path, with the paths written out.
- `README.md` keeps the intro, "Get involved", a short "Quick start", the index of `docs/` and the license.
- `docs/features.md` lists `/run-tools` and the tools' compose group.
- The `rules-config` plan records that it is built, with what the build decided beyond it.
- Maintenance work ends with a closing board (`.claude/rules/process.md` step 6), like the product's: what was done,
  verified, left and pending, the request, and the next command.
- The recommended order of the pending requests (`maintainers/requests/README.md`): round 0 is what comes before
  the first installation and the first release, `final-review` last with `rules-size-budget` folded in; round 1 the
  next release, round 2 the later ones.
- The test installation runs from a work clone: the clone's pre-push lets its snapshot reach the throwaway repository
  inside the clone's own `tmp/` (an absolute path, no named remote or URL, links resolved), any branch; a tag, a
  non-branch ref and a force push stay refused there, `developer`, `qa` and `main` to `origin` too, and the
  company-terms scan still runs, counting what `origin` already has as scanned. `/caw-test-install` runs there,
  never from a copy of the branch without hooks.
- `docs/getting-started.md`: installing the unreleased product with `install.sh --developer`, the installer taken
  from `developer`.

- Plans and requests follow the flow of any task: `/caw-draft-prompt` and `/caw-new-request` open (or reuse) a
  `docs/<slug>` work clone before their first write and commit each save by path there; a `/caw-new-request` from a
  draft plan works on the draft's branch; a request runs (`/caw-request`) only once `/caw-merge` has put it on
  `origin/developer`. `/caw-merge` and `/caw-commit` no longer commit at the root: with no clone they refuse; the
  root gets only the start and put-back commits of `tests/caw-work.sh`. The message of a commit in a clone moves
  from `.git/CAW_COMMIT_MSG`, which `caw-work.sh run` refuses, to the clone's `tmp/caw-commit-msg.txt`.
- A change is proven in the request that makes it: each stage runs the proofs of the areas it changes through
  `bash tests/caw-work.sh run`, which records them, and no other suite (`.claude/rules/process.md` steps 4 and 5,
  `/caw-request`, `/caw-new-request`, which writes them into each stage, `/caw-commit`, which no longer asks for the
  suite before a commit, and the `developer`, `qa` and `script-engineer` agents).
- `/caw-merge` runs `bash tests/check.sh --merge --base origin/developer --i18n-pending`, never a suite because it
  exists; a line written after it runs the validations again, and a fix the proofs of its areas only. The reviewer's
  brief carries the lines of that run and the execution record of the clone.
- `/caw-promote qa`, `/caw-promote main`, `/caw-bugfix` and the ways down run no suite and no test installation: the
  plan of a promotion is the validations of what it promotes (strict from the last final tag for `main`), a fix's is
  the merge check of its areas, a clean way down needs no proof and an adapted one proves what the adaptation
  touches; a publication still refuses a commit with no recorded pass of its plan (`tests/lib/flow.sh`,
  `tests/caw-work.sh`, `docs/releases.md`).
- `/caw-check`, the full run (`bash tests/check.sh --all`), the review fixtures and `/caw-test-install` are tools:
  they run when the owner asks, or as the proof of their own area.
- The root hooks, the root guard and the facade check run through the product's `run-cached.py`, their bytecode in
  `.work/cache/python/` of the checkout; the root guard and the `deny` rules refuse a session's write of
  `.work/cache/`, and `tests/test-install.sh` checks the cache of a test installation (AC-12 of part 1).
- `.claude/rules/scripts.md` (a script's tests are the proof of its area; a new check of the flow runs in the flow
  lab), `review.md` (a BLOCKER's fix runs the validations and the proofs of its areas only), `docs.md`,
  `docs/maintenance.md`, `docs/contributing.md`, `docs/releases.md`, `docs/translations.md`, `CLAUDE.md` and
  `.claude/assisted.md` say the same.
- `.claude/rules/process.md`, the security and review layers, the reviewer layer and `CLAUDE.md` point to the one
  definition of a warning instead of widening it: a company term is case 1, asked once; a personal path in a diff is
  a `FIX`; a stage with no warning closes with `Warnings: none` and its small fixes in `Done` (`real-warnings-only`).
- `real-warnings-only` ran alongside `product-urgent-fixes` by the owner's order: its `notWith` left the index.

### Removed

- `/release`: replaced by `/caw-promote qa|main`.
- The plan and request `normalize-rules` (importing an older workspace's rules): replaced by `import-workspace`.

### Fixed

- `tests/test-caw-guard.sh` drops every git facade folder from the PATH it inherits: in a session started at the
  root, the root's facade first on PATH made the facade nesting scenario find the real git before the test's
  wrapper, so the suite failed there. A new scenario proves the facade skips other facade folders on PATH (another
  copy's `tests/facade`, a product's `scripts/facade`): the real git runs once, and a tag is still refused.
- `.claude/rules/process.md` step 4 names the suite `/caw-merge` runs into `developer`
  (`--base origin/developer --i18n-pending`), not the strict `--all`, which fails on translations left for
  `/caw-promote qa`.
- The caw-layers check of `tests/check.sh` no longer reports a present section as missing now and then: the layer
  body went through a pipe into a `grep` that stops at the first match, and under `pipefail` a long body made the
  writer take SIGPIPE. It is read from a here-string now, with a regression test on a body larger than a pipe buffer.

## [0.1.0] - 2026-11-16

### Product

- Released [v0.1.0](https://github.com/expertos-tech/claude-cli-agents-workspace/releases/tag/v0.1.0): see its
  [changelog](https://github.com/expertos-tech/claude-cli-agents-workspace/blob/v0.1.0/workspace/CHANGELOG.md).

### Added

- The maintenance at the repository root: the process, rules, skills and agents for whoever maintains the product,
  the repository suite (`tests/check.sh`) and the test installation (`tests/test-install.sh`).
