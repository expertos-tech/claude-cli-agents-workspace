# Changelog

The history of this repository: what changed in the maintenance of the project (`CLAUDE.md`, `.claude/`, `tests/`,
`maintainers/`, `i18n/`, `docs/`, `README.md`), and each product change as `- Product:` lines, one per thing the
product did, in the same groups as the product's changelog, followed, when the maintenance took part, by a
`- Maintenance:` line saying what changed for whoever maintains it. Every entry is a functional summary of what
changed, never a list of files; the product's entries are in [`workspace/CHANGELOG.md`](workspace/CHANGELOG.md). Plans
and requests are not recorded here: the index of `maintainers/` records them.

`## [Unreleased]` holds the changes in groups of one subject each, `### <title> (minor)` or `### <title> (patch)`,
newest first; at `/caw-promote qa` each group is released as a version of its own. The versions here are the
maintenance's own, apart from the product's: tags `vmX.Y.Z` (candidates `vmX.Y.Z-rc.N`), the first `vm0.2.0`,
continuing the numbering of the sections below; the product's are `vX.Y.Z` (and its GitHub releases). A publication
makes one tag per series, on its newest version; the lower sections it releases say `Published within <tag>.`
([releases](docs/releases.md)).

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the versions
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### The flow waits when the person asks it to (patch)

- Product: a person who asks a flow to wait is waited for, with no loop of the Stop hook; see
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: built with `/caw-request`; nothing changes in the maintenance, which follows its procedures by hand,
  with no flow.

## [0.52.0-rc.1] - 2027-01-01

**A flow that never stops the work**.

- Product: the flows need no key nor release; what they refuse twice goes on outside them and is named on the board, and
  a request in progress resumes with no question; see [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: built with `/caw-request`; the layers and the proofs of the components name the way outside instead of
  the release.

### Product

- Product v0.50.0-rc.1 published in qa: see [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

## [0.51.4] - 2026-12-31

### Product

- Product v0.49.4 released: see [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

### Fixed

- Product: a production right after a fix of qa closes developer in its first run, and the sections a changelog
  update numbered say the release that published them; see [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-promote main` no longer needs a second run after a `/caw-bugfix qa`, and the sections 0.48.0 to
  0.51.1 of this changelog say `Published within vm0.51.3.`.

## [0.51.3] - 2026-12-31

### Product

- Product v0.49.3-rc.1 published in qa: see [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Product v0.49.3 released: see [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

### Fixed

- Product: the GitHub release of a production lists every version since the previous one. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: the versions numbered this cycle no longer repeat the fixes v0.45.6, v0.45.7, vm0.47.7 and vm0.47.8,
  already published.

## [0.51.2] - 2026-12-31

**Changelog update**.

Published within vm0.51.3.

### Changed

- Changelog last version updated to: 0.51.1.

### Product

- Product v0.49.2-rc.1 published in qa: see [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

## [0.51.1] - 2026-12-31

**A file left loose no longer holds a flow**.

Published within vm0.51.3.

- Product: a file left not committed no longer holds a step or a merge, and a request resumed with a file open in
  `custom/` takes the right step. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

## [0.51.0] - 2026-12-31

**The errors put in the code during development**.

Published within vm0.51.3.

- Product: each step of `/request` puts errors in the code it changed, each error stops at its first failing test, and
  `/merge` puts them only where no result holds. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-request` puts no errors in the code at a step's end; its qa reads whether the tests protect the
  changed rules.

## [0.50.0] - 2026-12-31

**Ways back in the flow of /request and /merge**.

Published within vm0.51.3.

- Product: a wrong answer to a step of `/request` or `/merge` is corrected in the flow, with no release; a barred test
  no longer holds those waiting for it; several lines in one value. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

### Fixed

- Product: the record of a step ignores other sessions' files, and the second run of the errors put in the code in a
  clone works. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

## [0.49.0] - 2026-12-31

**The GitHub release of a production**.

Published within vm0.51.3.

- Product: `/promote main` creates the GitHub release of the tag it published. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-promote main` creates the release of the product version `vX.Y.Z` only; the maintenance's `vmX.Y.Z`
  gets none.

## [0.48.0] - 2026-12-31

**Fixes inside a promotion**.

Published within vm0.51.3.

- Product: a defect a promotion finds is fixed inside it, with its own changelog entry. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-promote qa|main` asks to fix or cancel and fixes in its release path, the same changelog rule for
  the maintenance's own version.

## [0.47.8] - 2026-12-31

### Product

- Product v0.45.7 released: see [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

### Fixed

- Product: a test that runs in Docker and stays in the clone runs in the test step of `/request` and `/merge`, and
  counts.
- Product: a test a protection refuses becomes a question to the person, and with their yes the flow runs it. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-request` and `/caw-merge` run Docker commands in a work clone by the same rules.

## [0.47.7] - 2026-12-30

### Product

- Product v0.45.6 released: see [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

### Fixed

- Product: `/request` publishes or deploys what the request or the person asks for, with the proof that it arrived.
- Product: the tests asked for run even with no code changed, and a step closes with a criterion open only by the
  person's decision.
- Product: a test that puts the name of a changed file together is found. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-request` runs the tests the owner asks for besides those of the change, and its closing board says
  what was published.

## [0.47.6] - 2026-12-30

**The proofs of a request's step, and what the gate runs**.

- Product: a file with brackets in its path counts as tested once its test is named.
- Product: the commit step accepts a branch pushed with no upstream.
- Product: the README and the guide say what `/merge` runs. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: the documents of `/caw-merge` and `/caw-promote main` name the review of each step and the fourth question
  of the final review; the language links of the README open their pages on GitHub.

### Product

- Product v0.45.5-rc.1 published in qa: see [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Product v0.45.5 released: see [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

## [0.47.5] - 2026-12-30

**Instructions after a request's name**.

Published within vm0.47.6.

- Product: words after a request's name are instructions for that request, checked against the index and the
  remote; `/draft-prompt` offers `/new-request` with its path only. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-request` reads the words after a request's name the same way.

### Product

- Product v0.45.4-rc.1 published in qa: see [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

## [0.47.4] - 2026-12-30

**Validations of the translated diagrams**.

Published within vm0.47.6.

### Fixed

- The validations of `/caw-merge` and `/caw-promote` read the Mermaid diagrams of the documents outside the product,
  which they took for missing files.

## [0.47.3] - 2026-12-30

**Changelog update**.

Published within vm0.47.6.

### Changed

- Changelog last version updated to: 0.47.2.

## [0.47.2] - 2026-12-30

**Libraries of the tools**.

- Product: safer library versions in the Azurite console and the telemetry relay. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

## [0.47.1] - 2026-12-30

**Promotion after a changelog update**.

- Product: `/promote qa` counts from the newest version of the changelog, tagged or not. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-promote qa` accepts a migration guide named for a version `/caw-changelog-update` gave.

## [0.47.0] - 2026-12-30

**Flows of request, merge and new-request**.

- Product: `/request`, `/merge` and `/new-request` run as flows of a program, which runs only the tests of what
  changed, checks them by mutation at the merge and opens the closing board with a summary; a typed request works from
  a draft. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-request`, `/caw-merge` and `/caw-new-request` follow the same steps, read from the product's
  procedure, until the maintenance has a flow of its own.

## [0.46.0] - 2026-12-28

**One command for the product and the maintenance**.

- Product: `aiwp-cmds.sh` on the components' command, installed as `scripts/components/`; the work-branch record read
  by the gate and the hooks; the company-terms check replaced by a rule; the old flow scripts gone. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `bash scripts/caw-work.sh` runs the same command with the maintenance's profile, and the maintenance's
  own scripts and their tests live in `scripts/` and `scripts/tests/`; `/caw-merge`, `/caw-promote` and `/caw-bugfix`
  run on it.

### Added

- One `aiwp-cmds.sh` in `components/scripts/aiwp-cmds/`, on the standalone components, with a profile for each side,
  proven by parity to do what the product's and the maintenance's commands did.

### Changed

- The standalone scripts are now `components/scripts/` of this repository, versioned with it and not used
  until the owner authorizes it.
- The standalone components gained what both sides need, are tested on one repository pair brought back by git, and
  are split into small libraries, each usable alone with its guide.

### Removed

- The company-terms scan of what leaves a work clone, `push --accept-terms` and the terms check of the repository:
  the session reads names before a commit or a push.
- The maintenance's old command and its scenarios, the flow lab's rehearsal and the parity harness of the unified
  command.

### After updating

- Export `AIWP_COMPONENTS=<repository root>/components/scripts` in every terminal and runner that calls
  `bash scripts/caw-work.sh` or `/caw-test-install`; a Claude Code session gets it at its start.
- Restart every session opened before the update: until then `bash scripts/caw-work.sh` and the hooks of its clones
  refuse, naming the variable. A session or work clone opened before the update is refused at its old paths
  (`Scripts moved: read the project rules again in full.`) until it restarts, or until the clone is resumed with
  `bash scripts/caw-work.sh open <branch> --resume`.
- Have no promotion, fix or way-down work open when updating: finish or discard it before the merge.
- Keep Docker running: clone pushes and publications run the secret scan.

## [0.45.0] - 2026-12-27

**One repository per type for POCs and tools**.

- Product: POCs and tools in one repository per type, a tag per item at the promotion, `aiwp update` and
  `/import-workspace` brought to it. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

## [0.44.0] - 2026-12-26

**Index moves in work branches**.

- Product: every move of the index in a clone of `custom/`, never in its checkout; requests running on a work
  branch count as in progress; index conflicts resolved at the merge; a fixed behavior for `/draft-prompt`,
  `/new-request` and `/request`. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: nothing is committed at the root any more: `open --request` starts a request as the first commit of
  its branch (`start` removed), drop, archive and repair commit in a work clone and enter by `/caw-merge`,
  `/caw-new-request` no longer writes a plan alone, and the layers check refuses a layer that sets aside the product's
  immutable behavior; built with `/caw-request`.

## [0.43.0] - 2026-12-22

**Tests of a change**.

- Product: the product gate runs its suites in parallel, a test whose clone changed while it ran is no proof, and
  `request-time.py` measures one request inside a session. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `tests/test-caw-work.sh` runs its scenarios in parallel (`--jobs`); built with `/caw-request`.

## [0.42.0] - 2026-12-22

**Session names**.

- Product: a session from free text named by a functional summary, and the workspace's tag at the start of every
  session name. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: the sessions of `/caw-request`, `/caw-bugfix`, `/caw-draft-prompt` and `/caw-new-request` are named
  `caw-rq-`, `caw-fix-`, `caw-plan-` and `caw-new-rq-`, and a `/caw-request` of free text takes a functional summary;
  built with `/caw-request`.

## [0.41.1] - 2026-12-21

**Git flow**.

- Product: the cycle close keeps on `developer` the code a first production's join holds. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: the flow rehearsal (`bash tests/flow-lab.sh`) proves the whole git flow again, the product's projects
  included, step by step in one lab, and a failing proof of `/caw-promote` names the route of its finding; built with
  `/caw-request`.

## [0.41.0] - 2026-12-21

**Bugfix flow**.

- Product: one typed `/bugfix --merge` publishes a fix, takes it down to `developer` and closes it, with one review
  before any push and none in the way down.
- Product: a fix publishes the next patch, each lower branch gets its version, changelog and a `down/<tag>` descent
  tag, and a publication without atomic push goes one ref at a time. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-bugfix --merge` runs the product's flow with both tag series; built with `/caw-request`.

## [0.40.2] - 2026-12-21

**Tests of a change**.

- Product: every test of a work, a merge and a fix runs only what `execute-before-commit.sh` names, a partial run
  counting as proof. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: each stage of `/caw-request` and each `/caw-merge` test only what `execute-before-commit.sh` names;
  built with `/caw-request`.

## [0.40.1] - 2026-12-14

**Hidden git asked everywhere**.

- Product: a git line with an editor, pager or alias asks only where the facade does not hold the flow, never in a
  work clone or `tmp/`, and names what it found. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: the root guard runs the product's rule, so `GIT_EDITOR=` and `git -c` no longer ask in the clones and
  in `scripts/tmp/worktrees/`; built with `/caw-request`.

## [0.40.0] - 2026-12-14

**Question models**.

- Product: five question models checked by the question hook, with no header exempt.
- Product: every question asked through the new `/question` skill, the hook only checking. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: sessions at the root ask through `/caw-question`, over the product's skill and hook; built with
  `/caw-request`.

## [0.39.0] - 2026-12-13

**Tests of what changed**.

- Product: tests limited to what `execute-before-commit.sh` names, in `/request` and `/merge`, over any proof a request
  lists. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-request` and `/caw-merge` run the same script; the validations of `/caw-merge` skip the area
  proofs on a work branch (a fix branch keeps them), and the area proofs become tools the owner asks for.

## [0.38.1] - 2026-12-13

**Standalone scripts**.

### Added

- `scripts/`, a separate product of standalone scripts kept outside this repository's history, which the maintenance
  runs by path; how it works is in `scripts/README.md`.

## [0.38.0] - 2026-12-13

**One merge for every work**.

- Product: one `/merge` takes every ready work of the session, each brought to green by its own subagent, and
  `/normalize-projects` normalizes several projects in parallel and ends with that one `/merge`. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-merge` takes every ready clone of the session the same way and pushes `developer` once, at the
  end; `bash tests/caw-work.sh open` records the session that owns each clone.

## [0.37.0] - 2026-12-13

**Requests in steps**.

- Product: a request with several steps enters `developer` only after its last step, each step started from the
  current `developer`, reviewed on what no review saw and summarized for the next; new `step` commands and the repair
  of a request merged with steps left. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-request` runs the same steps through `bash tests/caw-work.sh step start|done|range`, with the step
  records in the work branch; `/caw-merge` and `merged` refuse a request with steps left; the repair is a transition
  commit, `bash tests/caw-work.sh index move <name> doing --repair`.

## [0.36.0] - 2026-12-13

**Migration records of a fix**.

- Product: `/bugfix` records how each correction of a fix applies to the branch below and follows that guide on the
  way down. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-bugfix` keeps the same records in `migration/` at the root, committed in the fix and way-down
  clones (`bash tests/caw-work.sh migration <work> <command>`); a step of the way down of a fix with a record goes
  through its way-down clone, a fast-forward too, so each step records its own outcome.

## [0.35.0] - 2026-12-13

**Request order**.

- Product: `/request` asks you, instead of refusing, to start a request held only by its order or by a request it
  must not run with, and records your decision. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-request` asks the same, through `bash tests/caw-work.sh start <name> --start-anyway`.

## [0.34.0] - 2026-12-12

**Container stacks folder**.

- Product: the container stacks move to `custom/my-dockers/`, and the new `aiwp docker-fix` records the request that
  moves an installed workspace's stacks with their data. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: the test installation checks the new folder.

## [0.33.1] - 2026-12-12

**Session names**.

- Product: `/request <text>` names the session from the words of the text. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-request <text>` gets the same `rq-<words>` name through the product's naming.

## [0.33.0] - 2026-12-10

**Telemetry relay**.

- Product: plain `http://` to listed local networks and the macOS installation for the telemetry relay. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

## [0.32.0] - 2026-12-10

**Changelog backlog numbered without a promotion**.

- Product: new `/changelog-update` numbers the backlog of a changelog into dated versions with no promotion or tag. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-changelog-update [product|maintainer]` numbers the product's changelog, the root's or both, each
  in its own series, and `/caw-merge` takes it in with no entry of its own.

## [0.31.2] - 2026-12-10

**Version of an installation from `developer`**.

- Product: an installation from `developer` shows the newest version of the changelog. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

### Fixed

- Getting started says how to follow `developer`: the installer with `--developer`, then `aiwp update`.

## [0.31.1] - 2026-12-10

**Changelog in functional summaries**.

- Product: `/merge` writes each changelog entry as a functional summary.
- Product: the pending changes of its changelog are in versions in the order they happened. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-merge` writes both changelogs the same way, the review flags an entry that is a log, and the
  pending changes of this changelog are in versions in the order they happened too.

## [0.31.0] - 2026-12-10

**The product first, the maintenance by reference**.

- Product: a plan or request of the index takes a `target` field.
- Product: `guard-bash.sh` can be reused by another script.
- Product: the git facade is added to the session's `PATH` at the next start. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-draft-prompt`, `/caw-new-request`, `/caw-request` and the review rule open with the mandatory rule
  "the product first, the maintenance by reference".

### Changed

- The root guard and `tests/caw-telemetry.py env` reuse the product's `guard-bash.sh` and `otel_env` with no logic of
  their own.

## [0.30.1] - 2026-12-10

**Session numbering: fix**.

- Product: a new session is numbered from the sessions open only. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `caw-NN` is numbered the same way.

## [0.30.0] - 2026-12-10

**Changelogs in groups**.

- Product: `Unreleased` in groups, each released as a version of its own. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-merge` checks both changelogs in groups, and `/caw-promote qa` releases each group as a version of
  its own.

### Added

- Both changelogs keep `Unreleased` in groups of one subject; the root's sums up what the product did and details
  what the maintenance did alone.
- `/caw-merge` also reviews the groups: an entry in a group of another subject, a size its content contradicts, product
  detail repeated here, a missing `- Maintenance:` line.

## [0.29.4] - 2026-12-10

**Session names of plans and the panel by subject**.

- Product: `plan-<words>` and `new-rq-<words>` session names.
- Product: the pending panel of `/new-request --status` by subject group. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-draft-prompt`, `/caw-new-request` and `/caw-merge` name their sessions the same way, and
  `/caw-new-request --status` shows the panel.

## [0.29.3] - 2026-12-09

**Installation version and relay networks**.

- Product: the exact version of an installation.
- Product: `RELAY_ALLOWED_NETWORKS` for the telemetry relay. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

## [0.29.2] - 2026-12-09

**Rule adjustments: test levels, circuit breaker, messages and warnings**.

- Product: tests by levels and environment limits.
- Product: a circuit breaker in place of the effort ladder.
- Product: a message sent while a session works is answered first.
- Product: a warning is only what really needs you.
- Product: a review BLOCKER is defined by `rules/review.md` alone. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-promote qa` reviews the integration on the published candidate, and the layers of `.claude/rules/`
  follow the product's rules.

### Changed

- The planted-defects proof of the `gate` area runs four defects at a time.
- A company term found by `tests/check.sh` or by a promotion's scan is a warning the owner keeps with `--accept-terms`,
  no longer a refusal.

## [0.29.1] - 2026-12-09

**Fixes: requests index and `Stop` hook**.

- Product: a merge of `custom/` is no longer blocked by a request running elsewhere.
- Product: `/promote qa` and `/promote main` move the requests they cover again.
- Product: the `Stop` hook asks only the session that owns the clone. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: the transition commits of the requests index are made and pushed only within their checks.

### Fixed

- A start, put-back, drop or archive of `tests/caw-work.sh` no longer publishes another session's merge made meanwhile.

## [0.29.0] - 2026-12-09

**Usage log, footer and reports**.

- Product: a usage log, off by default.
- Product: a footer at the end of every skill that changes state.
- Product: a closing board for `/merge`, `/promote` and `/bugfix`.
- Product: `/bug-report`.
- Product: a check of the index after each move of the skills. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `bash tests/caw-work.sh run` records the proofs, and the `caw-` skills and stage boards follow the
  product's footer.

### Added

- `tests/caw-telemetry.py` starts a local receiver of Claude Code's OpenTelemetry for the maintenance
  (`start|stop|status|env`).
- The temporary flow probe (`.claude/flow-probe.md`) checks each move of the `caw-` skills and shows a probe board.

## [0.28.0] - 2026-12-09

**Session index and pointers**.

- Product: the `@` pointer convention.
- Product: the session index hook. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `tests/caw-session-index.py` gives the session the index of which rule to read before which task.

## [0.27.0] - 2026-12-09

**Flow of `custom/` without `qa`**.

- Product: `custom/`, its POCs and tools in the git flow without `qa`.
- Product: `/my-docker` runs from a read-only copy of the promoted `main`. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

## [0.26.0] - 2026-12-09

**telemetry-relay**.

- Product: new `tools/telemetry-relay`, a local OTLP relay. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

## [0.25.1] - 2026-12-09

**Installer: a folder that is not empty**.

- Product: the installer and `aiwp new` refuse a folder that is not empty with a highlighted block. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

## [0.25.0] - 2026-12-09

**My Docker stacks**.

- Product: `custom/my-docker/<stack>/`, the home of general containers.
- Product: `/my-docker` starts and stops the stacks. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-test-install` checks the `custom/my-docker/README.md` of an installation.

## [0.24.2] - 2026-12-07

**A change tested in its request**.

- Product: a change is tested in the request that makes it.
- Product: one temporary repository to validate git. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-request` stages run the proofs of their areas (`tests/proofs.json`), `/caw-merge` runs the
  validations of the difference, and `/caw-promote` and `/caw-bugfix` run no suite.

### Added

- `bash tests/check.sh --list` prints the areas and proofs of `tests/proofs.json`, and `--validations --base <ref>` runs
  the deterministic checks of a difference.
- `bash tests/flow-lab.sh` opens the one temporary repository that validates the flow, with `mark`, `back` and
  `rehearse`; `tests/proof-lab/` holds the instruments of the proofs investigation.

### Changed

- `/caw-check`, the full run, the review fixtures and `/caw-test-install` are tools that run when the owner asks.

## [0.24.1] - 2026-12-07

**Bytecode cache of the hooks**.

- Product: the hooks keep their bytecode in `.work/cache/python/`. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: the root hooks and guard run through the same cache.

## [0.24.0] - 2026-12-07

**Execution record**.

- Product: `scripts/run-record.py` keeps the execution record of a work branch.
- Product: `request-time.py` shows where the time of a request goes. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `bash tests/caw-work.sh run` records each command of a work clone.

## [0.23.0] - 2026-12-07

**Requests index**.

- Product: requests and plans indexed, a folder per status.
- Product: an `aiwp-index` merge driver for `index.json`.
- Product: `request-format.py` checks the request format.
- Product: `index status`, the views of `/new-request --status`.
- Product: `/request --status`, `--drop` and `/archive`.
- Product: the request lifecycle moves through the index. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: the requests of `maintainers/` move through the index, by `/caw-request`, `/caw-archive` and
  `/caw-new-request --status`.

### Added

- `bash tests/caw-work.sh drop <name>` and `archive` and `/caw-archive [--plans | --requests] [--days N]` move requests
  and plans out of the work as transition commits on `developer`.
- `/caw-request` checks a request against the index format first, and `/caw-new-request` delivers only one that passes.
- `tests/caw-migrate-index.py` makes the one move of `maintainers/` to the index, run once by the owner.

### Changed

- The maintenance moves its requests through the index (`start`, `close --discard`, the merge, `/caw-promote`).

## [0.22.0] - 2026-12-07

**The `.work/` folder**.

- Product: new `.work/` for what exists nowhere else, `tmp/` deletable at any time. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: work clones, merges, `.work/request.md` and notes live in `.work/`.

## [0.21.0] - 2026-12-06

**Plans and requests in a clone of `custom/`**.

- Product: plans and requests written in a work clone of `custom/`, taken in by `/merge`. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-draft-prompt` and `/caw-new-request` write in a `docs/<slug>` work clone, and `/caw-merge` and
  `/caw-commit` refuse with no clone.

## [0.20.0] - 2026-12-06

**Git flow**.

- Product: the git flow `developer` → `qa` → `main`.
- Product: `/merge` with no parameter.
- Product: `/promote qa` and `/promote main`.
- Product: `/bugfix qa|main` and its way down.
- Product: versions computed by `flow-version.py`.
- Product: the locks of the flow and one operation at a time.
- Product: `aiwp-cmds.sh qa` adopts `qa`, and POCs and tools of `custom/` are repositories of their own, with
  `aiwp-cmds.sh release` removed. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: the repository follows the same flow, released by `/caw-promote qa|main` and fixed by
  `/caw-bugfix qa|main`.

### Added

- `/caw-promote qa|main` and `/caw-bugfix qa|main` promote and fix this repository's two projects, the product and the
  maintenance, each with its own tags (`vX.Y.Z`, `vmX.Y.Z`) pushed atomically.
- The root guard (`tests/caw-guard.sh`, `tests/caw-order.py`, the git facade) refuses a move of `qa`, `main` or a tag
  outside `/caw-promote` and `/caw-bugfix`.
- `docs/releases.md` describes the git flow of this repository, and `docs/getting-started.md` how to install a
  candidate.

### Changed

- `developer` is the default branch; `qa` and `main` move only by `/caw-promote` and `/caw-bugfix`, on the owner's
  order, and the maintenance is promoted alone too.
- Translations are brought up to date once per cycle at `/caw-promote qa`, and `/caw-promote main` ends with the same
  final review as the product's.
- `/caw-request` no longer refuses to start while a fix of `qa` or `main` is not taken down yet.

### Removed

- `/release` is replaced by `/caw-promote qa|main`.

### Fixed

- `tests/test-caw-guard.sh` passes in a session started at the root, where the root's git facade came first on the
  `PATH`.

## [0.19.1] - 2026-12-06

**What a work session tests**.

- Product: a work session tests only its difference. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-request` stages test only their difference, and `/caw-merge` runs the full check.

### Added

- `bash tests/check.sh --part product|maintenance` proves one of the two projects of this repository.

## [0.19.0] - 2026-12-06

**Question format**.

- Product: every `AskUserQuestion` follows one decision format. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `tests/caw-ask-question-format.py` asks once per clone whether the question-format hook runs at the root
  or in the user settings.

## [0.18.0] - 2026-12-04

**Session names**.

- Product: session names follow the life of a request.
- Product: `/rename-workspace`. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `tests/caw-session-name.py` names sessions `caw-NN`, `rq-<words>`, `caw-release-<environment>` and
  `fix-<words>` for the `caw-` skills.

## [0.17.1] - 2026-12-02

**Product gate: failures summed up at the end**.

- Product: the gate repeats the missing and failed suites at the end of its output. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

## [0.17.0] - 2026-12-02

**Profiles and QA**.

- Product: the profiles `developer`, `architect`, `qa` and `reviewer`, and `/profile`.
- Product: the developer's effort ladder.
- Product: the qa at `/merge` and mutation testing on a disposable copy.
- Product: `sonar.sh check`.
- Product: screen checks only on a browser of this computer. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: the agents of `.claude/agents/`, `/caw-profile`, `/caw-request` and `/caw-merge` follow the profiles.

## [0.16.0] - 2026-12-02

**Docker network guard**.

- Product: the installer sets safe Docker address pools.
- Product: the network check at every session start and publication to Docker.
- Product: `aiwp network [--fix]`.
- Product: `aiwp-cmds.sh playground`, a project run without Docker.
- Product: two hard rules enforced by `guard-bash`. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-docker-deploy` and `/caw-test-install` start with the network check, and the review fixtures
  cover its two hard rules.

## [0.15.0] - 2026-11-20

**Request writing and plans**.

- Product: `/prompt` and `/draft-prompt` renamed `/request` and `/new-request`.
- Product: `/draft-prompt` organizes a loose text into a plan.
- Product: `/new-request` takes a text or a plan and shows a summary.
- Product: requests saved in English, plans in the person's language. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-draft-prompt` writes a draft plan in `maintainers/plans/`, and `/caw-new-request` turns it into a
  request.

## [0.14.1] - 2026-11-20

**Installer: `--developer`**.

- Product: `install.sh --developer` installs the unreleased product. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `docs/getting-started.md` says how to use it.

## [0.14.0] - 2026-11-20

**Assisted mode**.

- Product: the `assisted` mode of `/pilot`.
- Product: the `aiwp` suite split in three. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-pilot assisted|auto` at the root, with the maintenance's own situations in `.claude/assisted.md`.

## [0.13.0] - 2026-11-20

**Request lifecycle**.

- Product: the request lifecycle in `custom/requests/`.
- Product: a request in progress in `doing/`, resumed or started over. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `bash tests/caw-work.sh start` and `/caw-request` move a request to `doing` and resume or start it over.

## [0.12.0] - 2026-11-19

**Import of an older workspace**.

- Product: `/import-workspace`.
- Product: `aiwp-cmds.sh bring-branch`.
- Product: `aiwp-cmds.sh bring` with a read-only source. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

## [0.11.0] - 2026-11-18

**Preferred language**.

- Product: `aiwp new` asks the preferred language, the Claude Code setting `language`. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `tests/caw-language.py` has a session with no `language` ask for it first, and `caw-work.sh open` copies
  it into each clone.

## [0.10.0] - 2026-11-18

**Single-agent mode**.

- Product: the single-agent mode is removed, and `aiwp update` removes its link. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

## [0.9.0] - 2026-11-18

**Review fixtures**.

### Added

- `/caw-promote main` reviews made-up changes (`tests/review-fixtures/`), one per hard rule expected to be a BLOCKER and
  three expected as WARNING only; a failing fixture is a warning of the production.
- Review fixtures `f12` and `f13` cover a branch started on the wrong base and the flow's locks passed from inside a
  session.

## [0.8.0] - 2026-11-18

**Hard rules and warnings**.

- Product: hard rules and warnings.
- Product: the gate refuses only failing tests and secrets, and `guard-bash` warns instead of asking. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: a company term in a push is a warning kept with `bash tests/caw-work.sh push <work> --accept-terms`.

## [0.7.0] - 2026-11-18

**Work in clones and the merge**.

- Product: work in a clone with no question.
- Product: a Docker copy per task and `/docker-deploy`.
- Product: the merge only on the person's order, with a closing board.
- Product: the merge review by three questions and a return review.
- Product: `/request` and `/normalize-projects` end by offering `/merge`, and `guard-bash` asks before deleting
  Grafana's data.
- Product: a test seed recommended for a project with a database. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: every change is made in a work clone by `/caw-request` and enters `developer` only by `/caw-merge`.

### Added

- `/caw-merge` takes the work of the session into `developer` through the validations and a clean-context review,
  writing both changelogs.
- `bash tests/caw-work.sh` opens a work clone, runs a closed list of commands in it, publishes what changed and closes
  it, and the clone's hooks push its branch after the company-terms scan.

### Changed

- `/caw-request` works in a work clone, and a merge into `developer` reviews only the difference that enters, by the
  three questions.
- Maintenance work ends with a closing board, and `/caw-test-install` runs from a work clone.

### Fixed

- `.claude/rules/process.md` names the check `/caw-merge` runs into `developer`, not the strict `--all`.

## [0.6.0] - 2026-11-18

**Configurable rules**.

- Product: `custom/rules-config.json` and `custom/my-rules/`.
- Product: `/rules`. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

## [0.5.1] - 2026-11-18

**Container consoles: fixes**.

- Product: the container consoles animate a Compose group, and their `make check` fails on a high `npm audit` finding.
  See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

## [0.5.0] - 2026-11-18

**Local tools**.

- Product: `/run-tools` and `tools/compose.yaml`.
- Product: the simulators read their configuration from `custom/`.
- Product: Azurite without its key exits at start with the reason. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `docs/features.md` lists `/run-tools`.

## [0.4.0] - 2026-11-17

**Workspace layout and the backlog**.

- Product: any project layout, nested repositories included.
- Product: the prompt log moves to `logs/prompts/`.
- Product: the backlog is removed. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

## [0.3.2] - 2026-11-17

**Product gate: pending translations**.

- Product: `check-workspace.sh --i18n-pending` lists missing translations as pending. See
  [workspace/CHANGELOG.md](workspace/CHANGELOG.md).

## [0.3.1] - 2026-11-17

**Project documentation and changelog**.

### Added

- A changelog of this repository and the project documentation in `docs/` (getting started, features, commands, hooks,
  contributing, maintenance, releases, translations), with `pt-BR` and `es` translations.

### Changed

- `README.md` keeps the intro, "Get involved", a short "Quick start", the index of `docs/` and the license, and the docs
  describe the receiver, the session index, the exact version and the integration review.

## [0.3.0] - 2026-11-17

**Maintenance layers**.

### Added

- `/caw-pilot` and `/caw-docker-deploy` layer the product's `/pilot` and `/docker-deploy`.
- `bash tests/check.sh` checks every `caw-*` skill, rule and index layer against its product counterpart.

### Changed

- The maintenance rules and skills with a product counterpart (`security`, `review`, `models`, `git`, `docs`, `scripts`;
  `/caw-merge`, `/caw-request`, `/caw-commit`, `/caw-new-request`) are layers over the product's, holding only what
  differs here; skills carry the prefix `caw-`, and `/caw-prompt` is now `/caw-request`.
- A new script whose logic the product also needs lives in `workspace/scripts/`, and the maintenance's scripts read the
  product's constants and modules instead of copies.

### Fixed

- The layer check of `tests/check.sh` no longer reports a present section as missing now and then.

## [0.2.0] - 2026-11-17

**Changelog written by `/merge`**.

- Product: `/merge` writes the changelog of what enters. See [workspace/CHANGELOG.md](workspace/CHANGELOG.md).
- Maintenance: `/caw-merge` writes both changelogs.

## [0.1.0] - 2026-11-16

### Product

- Released [v0.1.0](https://github.com/expertos-tech/claude-cli-agents-workspace/releases/tag/v0.1.0): see its
  [changelog](https://github.com/expertos-tech/claude-cli-agents-workspace/blob/v0.1.0/workspace/CHANGELOG.md).

### Added

- The maintenance at the repository root: the process, rules, skills and agents for whoever maintains the product,
  the repository suite (`tests/check.sh`) and the test installation (`tests/test-install.sh`).
