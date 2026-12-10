# Changelog

The history of this repository: the maintenance of the project (`CLAUDE.md`, `.claude/`, `tests/`, `maintainers/`,
`i18n/`, `docs/`, `README.md`) in detail, and each product change as `- Product:` lines, one per thing the product
did, in the same groups as the product's changelog, followed by a `- Maintenance:` line with the `caw-` references
through which the maintenance uses it (`/caw-*` skills, `tests/caw-*` scripts, `.claude/` layers). The detail of a
product change is in [`workspace/CHANGELOG.md`](workspace/CHANGELOG.md); the detail here is only what the maintenance
did alone. Plans and requests are not recorded here: the index of `maintainers/` records them.

`## [Unreleased]` holds the changes in groups of one subject each, `### <title> (minor)` or `### <title> (patch)`,
newest first; at `/caw-promote qa` each group is released as a version of its own. The versions here are the
maintenance's own, apart from the product's: tags `vmX.Y.Z` (candidates `vmX.Y.Z-rc.N`), the first `vm0.2.0`,
continuing the numbering of the sections below; the product's are `vX.Y.Z` (and its GitHub releases). A publication
makes one tag per series, on its newest version; the lower sections it releases say `Published within <tag>.`
([releases](docs/releases.md)).

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the versions
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### The product first, the maintenance by reference (minor)

- Product: an optional `target` field of a plan and a request in the index.
- Product: `scripts/guard-bash.sh` that a wrapper can source with its own check and text.
- Product: the session environment of `setup-claude.sh` that waits for the git facade. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-draft-prompt`, `/caw-new-request`, `/caw-request`, `.claude/rules/review.md`,
  `.claude/rules/scripts.md`, `CLAUDE.md`, `tests/caw-guard.sh`, `tests/caw-telemetry.py`.

#### Added

- The maintenance's mandatory rule "the product first, the maintenance by reference", right after the `@` line of
  `/caw-draft-prompt`, `/caw-new-request`, `/caw-request` and `.claude/rules/review.md`: every improvement is built in
  the product, its target in the index, the product's tests first; it replaces the temporary line of
  `.claude/rules/scripts.md`, and `CLAUDE.md` "Layout" names the four layers.

#### Changed

- `tests/caw-guard.sh` sources the product's `workspace/scripts/guard-bash.sh` with the root guard's check and text,
  with no logic of its own; `tests/caw-telemetry.py env` prints the product's `otel_env`.

### Session numbering: fix (patch)

- Product: the number of a new numbered session counts only the numbered sessions open, by the name Claude Code shows.
  See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `caw-NN` the same way, through `tests/caw-session-name.py`.

### Changelogs in groups (minor)

- Product: `scripts/flow-version.py` reads and releases an `Unreleased` in groups, each a version of its own (`next`,
  `entry --group`, `check`), and the cycle close closes a grouped cycle. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-merge`, `/caw-promote`, `/caw-bugfix`, `tests/lib/flow.sh`, `tests/check.sh`, `tests/flow-lab.sh`,
  `.claude/rules/docs.md`, `.claude/rules/review.md`, `.claude/rules/git.md`, `docs/releases.md`.

#### Added

- Both changelogs keep `Unreleased` in groups of one subject, minor or patch, and converge: the product's holds the
  detail; the root's lists what the product did (`- Product:`), the `caw-` references of the maintenance
  (`- Maintenance:`), and details only what the maintenance did alone. The `Unreleased` of both was regrouped, the
  git flow its oldest group, the fixes and adjustments of a capability that keep its use in a patch group right above
  it, and plans and requests write no entry any more (the index of `maintainers/` records them).
- `/caw-promote qa` releases each group as a version of its own, one tag per series on the newest, the `version:` lines
  naming the versions; it refuses a `workspace/migrations/X.Y.Z.md` named for a version no group gets. A fix of `qa`
  or `main` still writes `### Fixed` in categories and joins the newest candidate or makes the patch of the newest
  final.
- The validations of `/caw-merge` (`bash tests/check.sh --merge`) check both changelogs in groups, naming the file and
  the line; the promotions and fixes check them without requiring groups.
- The flow rehearsal runs with grouped changelogs and checks the tags, the `Published within` lines, the fix of `qa`
  joining the newest candidate, the migration refusal and the cycle close.
- The review of `/caw-merge` also judges the groups: an entry in a group of another subject, a size its content
  contradicts, product detail repeated in the root, a missing `caw-` reference.

### Session names of plans and the panel by subject (patch)

- Product: the session names `plan-<words>` and `new-rq-<words>` of `/draft-prompt` and `/new-request`.
- Product: the pending panel of `/new-request --status` by subject group, with the index fields `subject` and
  `criticalityInferred`; its Next to run is the request of `index next`, which orders as the panel. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `tests/caw-session-name.py`, `/caw-new-request --status`, `tests/caw-work.sh index status`.

#### Added

- `/caw-draft-prompt`, `/caw-new-request` and `/caw-merge` map the product's `plan-` and `new-rq-` session names to
  `tests/caw-session-name.py text --kind plan|new-rq` and `closed`, and `tests/test-caw-session-name.py` proves them
  from a work clone in the main root's store.
- `bash tests/caw-work.sh index status` passes the close command and the session of each open work (through
  `tests/caw-session-name.py works`, the product's `session-rename.py`), with no logic of its own;
  `maintainers/groups.json` holds the six subject groups of the panel, and every active request and plan has its
  `subject` and, when none was written, an inferred criticality.

### Installation version and relay networks (patch)

- Product: the exact version of an installation (`aiwp.sh version --exact`).
- Product: `RELAY_ALLOWED_NETWORKS`, the local networks allowed to send to the relay. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

### Rule adjustments: test levels, circuit breaker, messages and warnings (patch)

- Product: test levels and environment limits (`rules/quality.md`).
- Product: the circuit breaker in place of the effort ladder, and subagent briefs (`rules/models.md` "Brief").
- Product: a message sent while a session works is answered first (`rules/rules.md`).
- Product: a warning is only one of three cases (`rules/security.md` "Warnings").
- Product: the closed list refuses what the person asked, and a review BLOCKER, which returns the agent's work, is
  `rules/review.md`'s alone. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `.claude/rules/security.md`, `.claude/rules/review.md`, `.claude/rules/process.md`,
  `.claude/rules/models.md`, `CLAUDE.md`, `/caw-promote`, `tests/caw-work.sh promote`, `bugfix` and `down
  --accept-terms`, `tests/check.sh`.

#### Changed

- `/caw-promote qa` runs the review of the integration on the published candidate (a BLOCKER takes `/caw-bugfix qa`);
  `.claude/rules/process.md`, `.claude/rules/models.md`, `.claude/rules/review.md`, `/caw-request` and `/caw-merge`
  follow the product's test levels, circuit breaker and briefs; the agents of `.claude/agents/` leave the reading of
  their rules to the session that calls them.
- The planted-defects proof of the `gate` area runs four defects at a time (`--jobs 4`), within the 15 minutes of a level 2 run.
- `.claude/rules/process.md`, the security and review layers, the reviewer layer and `CLAUDE.md` point to the one
  definition of a warning instead of widening it: a company term is case 1, asked once; a personal path in a diff is
  a `FIX`; a stage with no warning closes with `Warnings: none` and its small fixes in `Done` (`real-warnings-only`).
- A company term found by `tests/check.sh` (`repo-terms`) or by the flow's scan of `/caw-promote` and `/caw-bugfix` (`bash tests/caw-work.sh promote`, `bugfix`, `down`) is a warning the owner keeps with `--accept-terms`, no longer a refusal; `/caw-check` and `/caw-merge` say so. `CLAUDE.md` step 4 tells what the review returns (a BLOCKER of `workspace/rules/review.md`) apart from what refuses the owner's order.

### Fixes: requests index and `Stop` hook (patch)

- Product: fixes of the merge of `custom/` during a running request and of the requests a promotion moves.
- Product: the `Stop` hook asks only the session that owns a clone. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `tests/caw-work.sh`.

#### Fixed

- The transition commits of `tests/caw-work.sh` (start, put back, drop, archive) read their base from
  `origin/developer` right after the fetch, check HEAD before the commit and before the push, push only their own
  commit (`<sha>:refs/heads/developer`) and roll back only that commit and their own files: a start that ran while
  another session's `/caw-merge` fast-forwarded the root published that merge with it. Hook points `CAW_TEST_HOOK_*`
  inject the race in the scenarios.

### Usage log, footer and reports (minor)

- Product: the usage log (`scripts/usage-log.py`), off by default, with its local telemetry option.
- Product: the footer of every skill that changes state and the operation report (`scripts/operation-report.py`).
- Product: `/merge`, `/promote` and `/bugfix` end with a closing board (`MERGED`, `PROMOTED`, `FIXED`, `STOPPED`), with
  the footer right below it as the telemetry of the operation: tests, subagents with their rounds and correction time,
  scripts and times, in three titled blocks in the person's language.
- Product: `/bug-report`.
- Product: the flow probe (`scripts/flow-probe.py`).
- Product: `rules/operation-end.md`, one rule for the end of an operation. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `tests/caw-work.sh run`, `tests/caw-telemetry.py`, `.claude/flow-probe.md`, `/caw-merge`, `/caw-promote`,
  `/caw-bugfix`, `.claude/rules/process.md` step 6.

#### Added

- `tests/caw-telemetry.py`: a local receiver of Claude Code's OpenTelemetry for the maintenance (`127.0.0.1:14318`,
  `start|stop|status|env`), writing what it receives in `logs/telemetry/`, with its tests
  (`tests/test-caw-telemetry.py`) and the area `telemetry-receiver` of `tests/proofs.json`.
- The flow probe (`.claude/flow-probe.md`, temporary): while the plans and requests flow on the index is not proven
  by real use, `/caw-draft-prompt`, `/caw-new-request`, `/caw-request`, `/caw-merge`, `/caw-promote`, `/caw-bugfix`
  and `/caw-archive` check the places of each operation they perform, append one line to `logs/flow-probe.jsonl` and
  show a probe board; `index-json-revalidate` now reads that log, removes the probe once every operation was seen
  OK, and fixes only what a failure names.

#### Changed

- `.claude/flow-probe.md` keeps only the maintenance's difference over the product's flow probe
  (`workspace/scripts/flow-probe.py`).
- `bash tests/caw-work.sh run` takes `--level 1|2|3|4|production` and `--class <class>` for the execution record.
- The stage board of `.claude/rules/process.md` step 6 (`STAGE CLOSED`) and the closing boards of `/caw-merge`,
  `/caw-promote` and `/caw-bugfix` follow the product's: no bottom rule line, the footer right below it, `Verified:` holding the checks
  and the footer the tests. Found by two sessions with no context ending a `/merge` from the rules alone.

### Session index and pointers (minor)

- Product: the `@` pointer convention (`AGENTS.md` "Pointers").
- Product: the session index hook (`scripts/session-index.py`), at the session start and after a compaction. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `tests/caw-session-index.py`, `.claude/session-index.md`, `CLAUDE.md` "Layout".

#### Added

- The session index, a hook of the root: at the start of a session and after each compaction,
  `tests/caw-session-index.py` tells the session which rule to read before which task, built from the product's own
  index (`workspace/AGENTS.md` "Reference") with `.claude/session-index.md` over it (rules left out, such as
  `quality.md`; words mapped, such as the gate to `/caw-merge`; rows only this repository has). It also defines the
  pointer: a line holding only `@<path>` in the root `CLAUDE.md` or a rule or skill of `.claude/` names a file to read
  in full from the root; any other `@`, in a file of `workspace/` too, is not one.

#### Changed

- `tests/caw-session-index.py` is a thin wrapper over the product's `workspace/scripts/session-index.py`, with this
  repository's paths; `CLAUDE.md` "Layout" and `.claude/session-index.md` follow the product's `@` pointers through the
  layers, and the area `hook-session-index` covers the product's script.

### Flow of `custom/` without `qa` (minor)

- Product: `custom/`, its POCs and its tools in the git flow without `qa`, promoted by `/promote main <target>`.
- Product: `.work/custom-main/`, the read-only copy of `main` of `custom/` (`aiwp-cmds.sh custom-main`), adopted by
  `aiwp update`. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

### telemetry-relay (minor)

- Product: `tools/telemetry-relay`, a local OTLP relay with no Docker, its queues, dead letters, screen and launcher.
  See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

### Installer: a folder that is not empty (patch)

- Product: the installer and `aiwp new` refuse a folder that is not empty with a highlighted block. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

### My Docker stacks (minor)

- Product: `custom/my-docker/<stack>/`, the home of general containers, its README written by `aiwp new` and `aiwp
  update`.
- Product: `/my-docker` (`scripts/my-docker.sh`), on logic shared with `/run-tools` (`scripts/docker_stacks.py`). See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-test-install` (`tests/test-install.sh`).

#### Changed

- `tests/test-install.sh` checks that `custom/my-docker/README.md` is there, uncommitted, after the installation and
  after `aiwp update`.

### A change tested in its request (patch)

- Product: a change tested in the request that makes it (`rules/quality.md` "Tests").
- Product: one temporary repository to validate git (`rules/git.md` "Testing git", `rules/scripts.md`). See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-merge`, `/caw-promote`, `/caw-bugfix`, `/caw-request`, `/caw-check`, `tests/check.sh`,
  `tests/proofs.json`, `tests/flow-lab.sh`, `tests/proof-lab/`, `.claude/rules/process.md`.

#### Added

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
- `tests/flow-lab.sh`: the one temporary repository of a request that validates the flow (a root on `developer`, a
  local remote with `developer`, `qa` and `main`, a work clone, running the branch's own flow scripts with the suites
  stubbed), in `.work/clones/<work>/agent-flow-lab/`; `mark` and `back` keep and restore every ref, the git state the
  flow reads and clean work trees by git's own commands; `rehearse` runs the chain once (two candidates, the
  production, a fix of `qa` and its way down, a fix of `main` and its ways down), each step checked and each refusal
  tested, resumable with `--from <step>`.
- `tests/proof-lab/`: the instruments of the investigation `request-speed`: ten planted defects that judge an
  arrangement of proofs (`defects.py`), and a small fixed reference request run end to end by a headless session in a
  throwaway copy with a local remote (`reference.sh`).

#### Changed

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
- `.claude/rules/scripts.md` (a script's tests are the proof of its area; a new check of the flow runs in the flow
  lab), `review.md` (a BLOCKER's fix runs the validations and the proofs of its areas only), `docs.md`,
  `docs/maintenance.md`, `docs/contributing.md`, `docs/releases.md`, `docs/translations.md`, `CLAUDE.md` and
  `.claude/assisted.md` say the same.

### Bytecode cache of the hooks (patch)

- Product: `scripts/run-cached.py`: the hooks' bytecode in `.work/cache/python/`, protected by the guards and the `deny`
  rules, emptied by `aiwp update`, `rollback` and `repair`. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: the root hooks, `tests/caw-guard.sh`, the facade check, `tests/test-install.sh`.

#### Changed

- The root hooks, the root guard and the facade check run through the product's `run-cached.py`, their bytecode in
  `.work/cache/python/` of the checkout; the root guard and the `deny` rules refuse a session's write of
  `.work/cache/`, and `tests/test-install.sh` checks the cache of a test installation (AC-12 of part 1).

### Execution record (minor)

- Product: `scripts/run-record.py`, the execution record of a work branch.
- Product: `scripts/performance/request-time.py`, where the time of a request goes. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `tests/caw-work.sh run`.

#### Added

- The execution record in the work clones: `tests/caw-work.sh open` gives each clone the identity of its branch, and
  `run` records each command (its log, result, time and commit) under `.work/logs/<id>/` of the root, through the
  product's `run-record.py`.

### Requests index (minor)

- Product: `scripts/index.py`, one `index.json` per collection of `custom/`, a folder per status (`rules/index.md`).
- Product: the `aiwp-index` merge driver of `index.json`.
- Product: `scripts/request-format.py`.
- Product: `aiwp-cmds.sh index status`, the views of `/new-request --status`.
- Product: `/request --status`, `--drop`, `/archive`.
- Product: the request lifecycle moved through the index; a new `custom/` on `main`. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `tests/caw-work.sh index`, `start`, `drop` and `archive`, `/caw-archive`, `/caw-request`,
  `/caw-new-request --status`, `tests/caw-migrate-index.py`.

#### Added

- `caw-work.sh index status` passes `/caw-request`, `/caw-new-request`, `caw-work.sh status`, the open works of this
  root and the `language` of the root's `.claude/settings.local.json` to the product's `index status`, and
  `/caw-new-request --status` maps to it.
- `/caw-request` checks a request against the format of the index first (`workspace/scripts/request-format.py
  --root maintainers --no-focus`), and one written before the index is converted by the first commit of its work;
  `/caw-new-request` delivers only a request that passes it; the session index says when to read
  `request-writing.md` for it.
- `tests/caw-migrate-index.py` and its answers: the one move of `maintainers/` to the index, run once by the owner on
  `developer` right after this merge, outside Claude Code, with a `--dry-run`.
- `bash tests/caw-work.sh drop <name>` and `archive`, transition commits of the index on `developer` like `start`,
  and the skill `/caw-archive [--plans | --requests] [--days N]`: the requests in production and the plans promoted
  for more than N days (default 7) listed, then moved to `maintainers/archive/` in one transition commit.

#### Changed

- The maintenance moves its requests through the index: `bash tests/caw-work.sh start`, `close --discard`, the merge
  (`doing` to `dev` in the work branch) and `/caw-promote` (`dev` to `qa`, `qa` to `main` in the version commit);
  `bash tests/caw-work.sh index ...` wraps the product's script; `tests/check.sh` runs the index check and the
  migration's scenarios (`caw-migrate-index`); the layers, rules and READMEs ask the index.

### The `.work/` folder (minor)

- Product: `.work/` for what exists nowhere else, `tmp/` deletable at any time (`scripts/work-folder.py`). See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `tests/caw-work.sh`, `/caw-request`, `/caw-docker-deploy`, `.gitignore`, `claudeMdExcludes`.

#### Changed

- The root keeps its work in `.work/`, each folder named for what it holds: `tests/caw-work.sh` opens clones in
  `.work/clones/`, and the lock and log of each merge and promotion are in `.work/merges/`; the root guard, the git
  facade, the session index, the session names and the question-format hook find the main root from there;
  `/caw-request` reads `.work/request.md`, `.work/requests/` and `.work/notes/`; private analyses and drafts go to
  `.work/`, loose notes to `.work/notes/`; `/caw-docker-deploy` checks `main` out in `.work/deploy-main`;
  `.gitignore`, `claudeMdExcludes` and `Edit(/.work/clones/**)` follow. `tmp/` holds only what a command regenerates (test installations, rehearsals, logs).
  An open root moves once with a temporary script the owner runs, outside the repository.

### Plans and requests in a clone of `custom/` (minor)

- Product: plans and requests written in a work clone of `custom/`, taken in by `/merge`. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-draft-prompt`, `/caw-new-request`, `/caw-merge`, `/caw-commit`.

#### Changed

- Plans and requests follow the flow of any task: `/caw-draft-prompt` and `/caw-new-request` open (or reuse) a
  `docs/<slug>` work clone before their first write and commit each save by path there; a `/caw-new-request` from a
  draft plan works on the draft's branch; a request runs (`/caw-request`) only once `/caw-merge` has put it on
  `origin/developer`. `/caw-merge` and `/caw-commit` no longer commit at the root: with no clone they refuse; the
  root gets only the start and put-back commits of `tests/caw-work.sh`. The message of a commit in a clone moves
  from `.git/CAW_COMMIT_MSG`, which `caw-work.sh run` refuses, to the clone's `tmp/caw-commit-msg.txt`.

### Git flow (minor)

- Product: the git flow `developer` → `qa` → `main` (`scripts/git-flow.json`, decision record 0006).
- Product: `/merge` with no parameter, writing the changelog under `## [Unreleased]`.
- Product: `/promote qa` and `/promote main`, with the final review and the proof of the documents.
- Product: `/bugfix qa|main` and its way down.
- Product: the version engine (`scripts/flow-version.py`).
- Product: the locks of the flow (the git facade, the flow guard, `guard-write.sh`) and one operation at a time per
  repo.
- Product: the adoption (`migrations/0.2.0.md`, `aiwp-cmds.sh qa`), POCs and tools of `custom/` as repositories of their
  own, `aiwp-cmds.sh release` removed. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-promote`, `/caw-bugfix`, `tests/caw-work.sh promote|bugfix|down`, `tests/caw-guard.sh`,
  `tests/caw-order.py`, `tests/facade/git`, `.claude/rules/git.md`, `docs/releases.md`.

#### Added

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
- `docs/releases.md` describes the git flow of this repository: the branches, the two changelogs and their tags,
  `/caw-promote qa`, `/caw-promote main`, `/caw-bugfix`, the adoption of `qa` (run once by the owner outside Claude
  Code, at the tip of `main`) and the installers and tags; `docs/getting-started.md` says how to install a candidate
  (`AIWP_REF=vX.Y.Z-rc.N`).

#### Changed

- `developer` is the default branch; `qa` and `main` move only by the git flow, `/caw-promote` and `/caw-bugfix`, on
  the owner's order, with no confirmation in between (`.claude/rules/git.md`, `security.md`: the hard rules gain
  `qa`). The maintenance is promoted alone too: "maintenance changes alone are never released" is gone.
- Translations are brought up to date once per cycle, at `/caw-promote qa`, by one agent; between promotions they are
  listed as pending, and `/caw-promote main` runs the strict suite.
- `/caw-promote main` ends with the same final review as the product's: since the last final tag, by the three
  questions.
- `/caw-request`: a fix of `qa` or `main` not taken down yet no longer refuses the start; it says that `/caw-bugfix`
  ends it first. Its clone is always an ordinary branch on `developer`.
- `CLAUDE.md`, `.claude/assisted.md`, `docs/maintenance.md`, `docs/translations.md` and the README index describe the
  git flow, its promotions and its root hooks.

#### Removed

- `/release`: replaced by `/caw-promote qa|main`.

#### Fixed

- `tests/test-caw-guard.sh` drops every git facade folder from the PATH it inherits: in a session started at the
  root, the root's facade first on PATH made the facade nesting scenario find the real git before the test's
  wrapper, so the suite failed there. A new scenario proves the facade skips other facade folders on PATH (another
  copy's `tests/facade`, a product's `scripts/facade`): the real git runs once, and a tag is still refused.

### What a work session tests (patch)

- Product: what a work session tests (`rules/quality.md` "Tests"). See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-request`, `/caw-check`, `tests/check.sh`, `.claude/rules/process.md`.

#### Added

- `tests/check.sh --part product|maintenance`: the proof of one of the two projects of this repository; a change to
  `docs/`, `README.md` or the `README.md` of `maintainers/` alone runs the gate's checks with no suite, and `i18n/`
  the translation check.

#### Changed

- A stage tests only its difference (the tests of what it changed and markdownlint on the changed Markdown), never
  the full suite or `tests/check.sh`, which runs at `/caw-merge` with the review (`CLAUDE.md`, `process.md` steps 4
  and 5, `review.md`, the `developer` agent, `/caw-request`, `/caw-check`).

### Question format (minor)

- Product: the decision format of every `AskUserQuestion` (`scripts/ask-question-format.py`). See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `tests/caw-ask-question-format.py`.

#### Added

- `tests/caw-ask-question-format.py`: in a clone of this repository the question format is asked once, at the
  root (the root's `.claude/settings.json` runs the product hook) or global (a copy of the hook in `~/.claude/hooks/`
  registered in `~/.claude/settings.json`, which keeps every other key and a backup); the choice is kept in the
  git-ignored `.claude/ask-question-format.local`, with `set root|global` and `show`. Its suite runs in
  `tests/check.sh`, and `tests/test-install.sh` proves the hook is registered in the workspace and absent from
  `~/.claude`.

### Session names (minor)

- Product: session names that follow the life of a request (`session-title.py`, `scripts/session-rename.py`).
- Product: `/rename-workspace`. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `tests/caw-session-name.py`, the `caw-` skills.

#### Added

- Session names in the maintenance: `tests/caw-session-name.py`, a hook of the root at every session start and
  prompt, runs the product's naming with this repository's profile: `caw-NN` for a session at the root or in a work
  clone, `rq-<words>` of `/caw-request`, `rq-done-` at its closing board and `rq-closed-` at `/caw-merge`,
  `caw-release-<environment>` and `caw-closed-release-<environment>` of `/caw-promote`, `fix-`, `fix-done-` and
  `fix-closed-` of `/caw-bugfix`; one store at the root's `.history/session-names/` for the root and its clones; only
  the names, never the product hook's orders or project warnings. The `caw-` skills run its `done`, `closed` and
  `text` (allowed with no prompt), `/caw-new-request` writes the `**Session:**` line, and its suite runs in
  `tests/check.sh`.

#### Changed

- The `caw-` skills ignore the session renames and the `**Session:**` line of the product skills: no product hook runs
  at the root.

### Product gate: failures summed up at the end (patch)

- Product: `scripts/check-workspace.sh`: the missing and failed suites repeated at the end. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

### Profiles and QA (minor)

- Product: the profiles `developer`, `architect`, `qa` and `reviewer`, `/profile` and its shortcuts.
- Product: the developer's effort ladder (`scripts/attempts.py`).
- Product: the qa at `/merge` and mutation in a disposable copy (`scripts/qa-copy.py`).
- Product: `scripts/sonar.sh check`.
- Product: screen checks only on a browser of this computer. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `.claude/agents/`, `/caw-profile`, `/caw-request`, `/caw-merge`.

#### Added

- The profiles in the maintenance: `.claude/agents/developer.md`, `architect.md`, `qa.md` and `reviewer.md` are
  layers over the product agents (the duplicated reviewer text gone), checked by `caw-layers`; `/caw-profile` and its
  shortcuts layer the product skills; `/caw-request` takes a loose request of `tmp/requests/`, follows the Profile
  column and keeps the effort ladder with `workspace/scripts/attempts.py --root`, its counter
  `tmp/work/<work>/attempts.json`, which `bash tests/caw-work.sh close` deletes with the work; `/caw-merge` calls the
  qa.

### Docker network guard (minor)

- Product: the installer requires Docker and sets uncommon address pools.
- Product: `scripts/docker-network.py check`, at every session start and every publication to Docker.
- Product: `aiwp network [--fix]`.
- Product: `aiwp-cmds.sh playground`, a project run without Docker.
- Product: two hard rules enforced by `guard-bash`. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-docker-deploy`, `/caw-test-install`, the review fixtures `f10` and `f11`.

#### Added

- The request `docker-network-guard`, built in five stages: the review fixtures `f10` and `f11` for its two hard
  rules; the suites that create real Docker networks (`aiwp-cmds`, `guard-bash`, `tests/test-caw-work.sh`) run the
  network check first and fail on a conflict; `/caw-docker-deploy` and `/caw-test-install` start with the check and
  box C.

### Request writing and plans (minor)

- Product: `/prompt` and `/draft-prompt` renamed `/request` and `/new-request`.
- Product: `/draft-prompt`, a loose text organized into a plan.
- Product: `/new-request`, which takes a text or a plan and shows a summary.
- Product: requests saved in English, plans in the person's language, everything shown in it. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-draft-prompt`, `/caw-new-request`, `CLAUDE.md` "Language".

#### Added

- `/caw-draft-prompt`: a loose text of the owner becomes a draft plan in `maintainers/plans/`, in the owner's language,
  placed with a criticality in the new section "Pending, by priority" of `maintainers/plans/README.md`; nothing is
  committed. `/caw-draft-request` is renamed `/caw-new-request`, which from a draft plan writes into it the options,
  the recommendation and the decisions, with the improvements the owner accepts, then the request (`process.md`
  steps 2 and 3).

#### Changed

- Plans are saved in the owner's language and requests in English; both are shown in the owner's language.

### Installer: `--developer` (patch)

- Product: `install.sh --developer`. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `docs/getting-started.md`.

#### Changed

- `docs/getting-started.md`: installing the unreleased product with `install.sh --developer`, the installer taken
  from `developer`.

### Assisted mode (minor)

- Product: the `assisted` mode of `/pilot` (`rules/assisted.md`, `scripts/pilot-mode.sh`).
- Product: the `aiwp` suite split in three to stay under the time budget. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-pilot`, `.claude/assisted.md`, `.claude/pilot-mode.local.md`.

#### Added

- `/caw-pilot assisted` at the root, the default: the root `CLAUDE.md` "Pilot mode" imports the git-ignored
  `.claude/pilot-mode.local.md` that `/caw-pilot auto` and `/caw-pilot assisted` write (a missing import is skipped
  silently, so no hook was added for it); in `assisted` the session reads `.claude/assisted.md`, a layer over the
  product's `rules/assisted.md` with the maintenance's situations (the first reply, a change with no request, a commit
  or push on `developer` or `main`, something private to commit, a new task after a closing board, a translation
  between releases), which `tests/check.sh` checks with the other layers (`caw-layers`). A session started in a work
  clone, where Claude Code skips that import, gets the mode from `tests/caw-session-index.py`, which reads the root's
  file. The request `assisted-mode`, proven in real sessions of a test installation and at the root.

### Request lifecycle (minor)

- Product: the request lifecycle in `custom/requests/`, a folder per status.
- Product: a request in progress in `doing/`, resumed or started over. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `tests/caw-work.sh start`, `/caw-request`.

#### Added

- `maintainers/requests/done/`: delivered requests, and every plan the owner approves, recorded at approval.
- `maintainers/requests/qa/`: the requests on `developer` or in homologation, not in production yet, each with what
  each merge did; the
  backlog becomes pending requests (`idea` or `ready`).
- A request in progress: `bash tests/caw-work.sh start <name>` moves a ready request to `maintainers/requests/doing/`
  and sets its row's new Status column to `doing`, in one commit pushed to `developer` before the clone opens: the
  one exception to `developer` moving only by `/caw-merge`, refused unless the root is clean, equal to
  `origin/developer`, and the commit is only that rename and that cell. `/caw-request` resolves `doing/` and asks
  resume or start over (`open --resume`, `close --discard --start-over`); `open --request <name>` records the
  request of a work, and `close --discard` makes the reverse commit; `bash tests/caw-work.sh status` prints the
  request of each work (`request=`) and a request of `doing/` no work records (`stale:`); `/caw-merge` moves the
  request from `doing/` to `qa/`; no closing board offers a request in progress.

#### Changed

- An approved plan is recorded as a pending request, no longer in `done/`.

### Import of an older workspace (minor)

- Product: `/import-workspace` (`scripts/workspace-import.py`).
- Product: `aiwp-cmds.sh bring-branch`.
- Product: `aiwp-cmds.sh bring` with a read-only source. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

### Preferred language (minor)

- Product: the preferred language asked by `aiwp new`, the Claude Code setting `language`. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `tests/caw-language.py`, `CLAUDE.md` "Language".

#### Added

- `tests/caw-language.py`, a second SessionStart hook at the root (start, resume, clear, compact): with no `language`
  setting in the root `.claude/settings.local.json` or the user settings, it has the session ask the preferred language
  of communication first and save it there; with one, it prints nothing; it never fails a session start. Its
  scenarios run in `tests/check.sh` (`caw-language`). `bash tests/caw-work.sh open` copies that `language` into the
  clone's own `.claude/settings.local.json`, so a session inside a clone replies in it too.

#### Changed

- `CLAUDE.md` "Language": the session replies in the `language` setting, even when a request file is in English; with
  none set, in the language the person writes in. `.claude/rules/product.md`: the invariant "no language setting"
  becomes the preferred language as the `language` setting, asked at install.

### Single-agent mode (minor)

- Product: the single-agent mode removed (`single-claude`), its link removed by `aiwp update`. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

### Review fixtures (minor)

#### Added

- Review fixtures (`tests/review-fixtures/`): one made-up change per hard rule, expected BLOCKER, and three expected
  WARNING only; `/caw-promote main` reviews each once per production (`reviewer`, effort `medium`) and judges the
  reports with `tests/review-fixtures.sh`; a failing fixture is a warning of the production, read to tell a
  fixture's own defect from a review rule that drifted. `tests/check.sh` checks the judge and the set
  (`review-fixtures`), never the model.
- The review fixtures `f12` (a branch started on a base its name does not give) and `f13` (the flow's locks passed
  from inside a session), both expected BLOCKER.

### Hard rules and warnings (minor)

- Product: hard rules and warnings (`rules/security.md`, decision record 0005).
- Product: the gate's phase 1 refuses only failing tests and secrets; `guard-bash` warns instead of asking. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `.claude/rules/security.md`, `tests/caw-work.sh push --accept-terms`.

#### Added

- `.claude/rules/security.md` "Hard rules", the product's closed list with this repository's rows over it, and
  "Warnings": a company term in what a work clone pushes is a warning, the push waits, and
  `bash tests/caw-work.sh push <work> --accept-terms` (an ask prompt: the owner's confirmation) records it in a
  private file next to the terms list and pushes; `check.sh` repo-terms honours it, and a new term warns again.

### Work in clones and the merge (minor)

- Product: work in a clone with no question (`guard-bash`, the allow rules of `setup-claude.sh`, decision record 0004).
- Product: a Docker copy per task (`aiwp-cmds.sh up`) and `/docker-deploy`.
- Product: the merge only on the person's order, and the closing board.
- Product: the merge review by three questions and the return review.
- Product: `rules/git.md` "Waves" ends by offering `/merge`; `guard-bash` asks before deleting Grafana's data.
- Product: a test seed recommended (`rules/quality.md`). See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `tests/caw-work.sh`, `/caw-merge`, `/caw-request`, `/caw-commit`, `/caw-test-install`.

#### Added

- `/caw-merge`, with no parameter: the work of the session into `developer` through the suite of the difference and a
  clean-context review, writing both changelogs under `## [Unreleased]`. Every push it makes comes right after a
  passing suite on that same commit, so nothing reaches this public repository without the company-terms scan.
- `tests/caw-work.sh`: opens a work clone (`open <type>/<slug>`), runs a closed list of commands in it (`run`),
  publishes what changed (`publish`: a tool as a Docker copy, the installer, a hook, a script or a rule as a test
  installation), pushes and closes it (the work folder first, a read-only test installation in it included, then
  the remote branch, so a failed delete never leaves a clone without its branch); the clone's hooks push its branch
  after each commit only after the company-terms scan of what leaves, and refuse `developer`, `qa`, `main`, tags and
  force. `.claude/settings.json` allows
  it and edits of `tmp/work/` with no prompt, so the one prompt of a task is the push of `developer`.

#### Changed

- `/caw-request` works in a clone on a work branch under `tmp/work/`, and finds a bare file name in
  `maintainers/requests/`, then `tmp/requests/`, then `tmp/`.
- A merge into `developer` checks and reviews only the difference that enters, by the three questions, with effort
  `medium` (`high` into `main`), the owner's authorizations in the brief, and a return review after the fixes of its
  BLOCKERs; a WARNING never blocks and goes to the warnings board, where the owner decides each one before the merge goes on.
  No independent review runs during the stages of a request, hooks and security included; a stage with warnings ends
  with the warnings board, and the closing board lists the owner's decisions.
- `/caw-request` and `/caw-merge` no longer push the work branch by hand: the clone's hooks do; `/caw-commit` stages
  before it commits by path, with the paths written out.
- Maintenance work ends with a closing board (`.claude/rules/process.md` step 6), like the product's: what was done,
  verified, left and pending, the request, and the next command.
- The test installation runs from a work clone: the clone's pre-push lets its snapshot reach the throwaway repository
  inside the clone's own `tmp/` (an absolute path, no named remote or URL, links resolved), any branch; a tag, a
  non-branch ref and a force push stay refused there, `developer`, `qa` and `main` to `origin` too, and the
  company-terms scan still runs, counting what `origin` already has as scanned. `/caw-test-install` runs there,
  never from a copy of the branch without hooks.

#### Fixed

- `.claude/rules/process.md` step 4 names the suite `/caw-merge` runs into `developer`
  (`--base origin/developer --i18n-pending`), not the strict `--all`, which fails on translations left for
  `/caw-promote qa`.

### Configurable rules (minor)

- Product: `custom/rules-config.json` and `custom/my-rules/` (`scripts/rules-config.py`, decision record 0003).
- Product: `/rules`. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

### Container consoles: fixes (patch)

- Product: the container consoles animate a Compose group; their `make check` fails on a high `npm audit` finding. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

### Local tools (minor)

- Product: `/run-tools` (`scripts/run-tools.sh`) and `tools/compose.yaml`.
- Product: the simulators read their configuration from `custom/`.
- Product: Azurite without its key exits at start with the reason; the tools keep their network names; `measure.py`
  names the command that starts observability. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `docs/features.md`.

#### Changed

- `docs/features.md` lists `/run-tools` and the tools' compose group.

### Workspace layout and the backlog (minor)

- Product: any project layout, nested repositories included.
- Product: the prompt log in `logs/prompts/`.
- Product: the backlog removed. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

### Product gate: pending translations (patch)

- Product: `scripts/check-workspace.sh`: `--i18n-pending`, the translations of every README and of the root `docs/`. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

### Project documentation and changelog (patch)

#### Added

- This changelog of the repository, next to the product's.
- `docs/`: the documentation of the project: getting started, features, commands and updates, hooks, the repository,
  contributing, maintenance, releases and translations.
- `pt-BR` and `es` translations of `docs/` and of every README outside the product, each with a language links line.

#### Changed

- `docs/maintenance.md`, `docs/hooks.md`, `docs/getting-started.md`, `docs/commands-and-updates.md`,
  `docs/releases.md` and `docs/repository.md` describe the receiver, the session index, the exact version and the
  integration review.
- The `pt-BR` and `es` translations of the product's README, `docs/README.md`, `docs/usage.md` and
  `scripts/README.md` are up to date with their sources.
- `README.md` keeps the intro, "Get involved", a short "Quick start", the index of `docs/` and the license.

### Maintenance layers (minor)

#### Added

- `tests/check.sh` checks every `caw-*` layer, whatever its name: its `@` line names an existing product skill (the
  same-named one when there is one) and its three sections are there; a `caw-<name>` with no `@` line next to a
  product skill `<name>` fails.
- `/caw-pilot` and `/caw-docker-deploy`, the layers of `/pilot` and `/docker-deploy`.
- `tests/check.sh` checks the rule layers and the index layer in `caw-layers` (a rule with a product counterpart that
  is not a layer, a layer whose product rule is gone, a missing section, the hook missing from the settings), with
  scenario tests (`caw-layers-tests`), and runs the hook's scenario tests (`caw-session-index`).

#### Changed

- `.claude/rules/scripts.md`: a new script whose logic the product also needs lives in `workspace/scripts/`, and the
  maintenance calls it through a wrapper with no logic of its own, until the plan `scripts-no-copy` is requested.
- The maintenance rules with a product counterpart (`security`, `review`, `models`, `git`, `docs`, `scripts` of
  `.claude/rules/`) are layers over the product rule of the same name, which stays the one source: each holds only
  what differs here ("Ignore from the product rule", "Mapping", "CAW rules"), so the hard rules no longer live in two
  lists that can drift, and a line the product rule gains reaches the maintenance with no copy to update.
- The maintenance skills carry the prefix `caw-`, apart from the product's; `/caw-merge`, `/caw-request` (was
  `/caw-prompt`), `/caw-commit` and `/caw-new-request` are layers over the product skill of the same purpose.
- `CLAUDE.md`, `.claude/rules/`, `.claude/skills/caw-*`, `.claude/agents/`, `.claude/session-index.md` and `.claude/assisted.md` keep only their difference over the product: they point at it where they restated it and settle the places where they contradicted each other; `docs-writer`, `requirements-analyst`, `script-engineer`, `verifier` and `web-researcher` become layers over the product's agents, and `tests/lib/layers.sh` requires a layer of every agent with a product counterpart.
- `tests/lib/caw_common.py` finds the main root of a clone, the merge orders and the work name once for every script; `tests/caw-guard.py`, `tests/lib/flow.sh`, `tests/flow-lab.sh`, `tests/caw-session-index.py`, `tests/caw-ask-question-format.py`, `tests/proofs.py` and `tests/caw-migrate-index.py` read the product's constants and modules instead of copies. `bash tests/caw-work.sh publish` reads the installer's area from `tests/proofs.json`, `run` accepts `python3 -I -B`, and `open` always asks the product's flow (`check-create`).

#### Fixed

- The caw-layers check of `tests/check.sh` no longer reports a present section as missing now and then: the layer
  body went through a pipe into a `grep` that stops at the first match, and under `pipefail` a long body made the
  writer take SIGPIPE. It is read from a here-string now, with a regression test on a body larger than a pipe buffer.

### Changelog written by `/merge` (minor)

- Product: `/merge` writes the changelog of what enters; `/commit` and the agents no longer do. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-merge`.

## [0.1.0] - 2026-11-16

### Product

- Released [v0.1.0](https://github.com/expertos-tech/claude-cli-agents-workspace/releases/tag/v0.1.0): see its
  [changelog](https://github.com/expertos-tech/claude-cli-agents-workspace/blob/v0.1.0/workspace/CHANGELOG.md).

### Added

- The maintenance at the repository root: the process, rules, skills and agents for whoever maintains the product,
  the repository suite (`tests/check.sh`) and the test installation (`tests/test-install.sh`).
