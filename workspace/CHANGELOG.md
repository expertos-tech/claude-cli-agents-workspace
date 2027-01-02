# Changelog

All notable changes to Claude CLI Agents Workspace are documented in this file. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html). The `Unreleased` section holds the changes in groups of one subject each, `### <title> (minor|patch)`, and each group is released as a version of its own.

## [Unreleased]

### The flow waits when the person asks it to (patch)

#### Fixed

- A person who answers a question of `/request`, `/merge` or `/new-request` with "wait, I will send the points one at
  a time" is waited for: the turn ends, and their next message takes the work back where it stopped; the Stop hook no
  longer holds the turn and loops on the question.
- An answer or a wait no longer counts as a failed try of a correction, which took the work away from it too early.

## [0.50.0-rc.1] - 2027-01-01

**A flow that never stops the work**.

### Changed

- `/request` and `/new-request` no longer stop at a refusal of their flow: refused twice for the same reason, the work
  goes on outside the flow, noted, and comes back to it; nobody is asked for a key before `/merge`.
- A request in progress is resumed with no question, unless you ask to start over or another session is working on it.
- A test a protection bars, or a failure still there after its corrections, is left with no proof and named in the
  `Outside:` line of the closing board; `/merge` asks for that proof again and enters nothing without it.

### Removed

- `flow.sh free` and `flow.sh ask`, the person's release of a flow, with their deny rules.

### Fixed

- Reading the log of a test, a syntax check and a text that only names a test are no longer refused as a test.

## [0.49.4] - 2026-12-31

### Fixed

- A production made right after a fix of qa brings developer to the new version in the same push; it took
  developer as up to date and left it behind until the command ran again.
- A production writes `Published within <tag>.` in each section a changelog update numbered since the previous
  final version, as it does in the cycle's candidates; the versions 0.46.0 to 0.49.1 now say it.

## [0.49.3] - 2026-12-31

### Fixed

- The GitHub release of a production lists every version since the previous one, also those `/changelog-update`
  numbered, which it left out.

## [0.49.2] - 2026-12-31

**Changelog update**.

Published within v0.49.3.

### Changed

- Changelog last version updated to: 0.49.1.

## [0.49.1] - 2026-12-31

**A file left loose no longer holds a flow**.

Published within v0.49.3.

### Fixed

- A file left not committed in a work clone no longer holds the start or the end of a step of `/request`, which waited
  for your release, nor the start of `/merge`, which takes none: the flow names it, the session commits it or writes it
  back, and the flow goes on; what is committed so is tested and reviewed with the step.
- A request resumed with a file of another session open in `custom/` no longer runs again the step already done, and
  `/merge` no longer refuses it as having steps left.

## [0.49.0] - 2026-12-31

**The errors put in the code during development**.

Published within v0.49.3.

### Changed

- Each step of `/request` also puts small errors in the code it changed, after its tests and before its review: the
  step is not committed while an error no test saw has no answer (a better test, or why it does not matter), and that
  answer holds at the merge.
- Each error stops at the first test that fails, but in jest and Karma, and with vitest, jest and .NET runs only the
  tests that reach its line.
- The result of the errors is kept per file while its lines keep their content: `/merge` puts errors only in the files
  with no result that still holds, and at its 15 minutes asks only whether all the tests run or nothing enters.
- In a request the errors run last, out of the 15 minutes after which you are asked; a test you went on without is left
  out of them, and a tool that broke in a step is said at the merge.

## [0.48.0] - 2026-12-31

**Ways back in the flow of /request and /merge**.

Published within v0.49.3.

### Changed

- A wrong answer to a step of `/request` or `/merge` is corrected in the flow itself, with no release: a line that
  says how a project runs its tests or tools and needs a shell (`$PWD`, `$(id -u)`, `~/`, `&&`) is refused with how to
  write it, and one that makes the tests fail is replaced at the correction (`runner-wrong`), then the tests run again.
- A step that takes several lines takes them in one value too, one per line; a script named `test.sh` (or
  `test.py`, `test.mjs`) is a test you may ask for.
- A test barred by a protection no longer holds the ones that wait for it: you see their names, and going on without
  it leaves them out too.

### Fixed

- The record of a step is no longer refused for files another session left open in `custom/`.
- A failed test that the correction renamed or removed no longer holds the flow: the list is made again.
- The second run of the errors put in the code, in the same clone, no longer fails on the copies of read-only files;
  a failure of the flow itself is said as such and never sent to be corrected in your project.

## [0.47.0] - 2026-12-31

**The GitHub release of a production**.

Published within v0.49.3.

### Added

- `/promote main` creates the GitHub release of each final tag it published, its notes the changelog sections of that
  publication; a repository not on GitHub, or a `gh` that fails, is named with the command to create it later, and the
  promotion stands.

## [0.46.0] - 2026-12-31

**Fixes inside a promotion**.

Published within v0.49.3.

### Changed

- A defect found by `/promote qa` or `/promote main` before anything is published is fixed inside the promotion, on the
  person's answer to one question (fix there, or cancel), and published in the same version; every fix needs its own
  entry in the version's changelog section, which the command checks.

## [0.45.7] - 2026-12-31

### Fixed

- A test that runs in Docker (`docker run`, `docker build`, `docker compose run`) runs in the test step of `/request`
  and `/merge` and counts as proof, as long as it reaches only the clone and what the work itself created; before, one
  protection refused it and the other refused the way around it.
- What the work creates in Docker (a container, a volume, a network, an image) it may also change and remove with no
  question; what was there before is never touched without asking you.
- A container that changes the git hooks or the git configuration of the clone fails its test, and they are put back.
- A test a protection still refuses is brought to you as a question at its step; with your yes, the flow itself runs it
  and counts the result.

## [0.45.6] - 2026-12-30

### Fixed

- `/request` publishes or deploys what the request asks for, of any kind (a package, an image, a site, an application),
  at the end and after its tests, and closes the step only when it was read back from where it went, or when you say so.
- Asked in a message, a publication or a deploy is done at once, with or without a request, from any branch; with files
  not committed, Claude warns and asks what goes. A deploy from the tag of a version is no longer only yours to run.
- The tests a request or you ask for run even when no code changed.
- A step of `/request` closes with an acceptance criterion open only by your decision.
- A changed file, as a stylesheet, whose name a test puts together from parts has that test run, and the list of tests
  names the ones no test mentions.

## [0.45.5] - 2026-12-30

**The proofs of a request's step, and what the gate runs**.

### Fixed

- A file with brackets in its path, as a route folder like `[...locale]`, counts as tested once the session says which
  test proves it, and its neighbours no longer pass as tested with it.
- The commit step of `/request` accepts a clone whose branch was pushed with no upstream: the clone counts as pushed
  when the remote branch holds its last commit, and a commit not pushed yet is named.
- The README and the guide say what the gate of `/merge` runs, the test of the difference and not the whole suite, and
  that `/merge` writes the `CHANGELOG.md` entries under `Unreleased`, with no version.

## [0.45.4] - 2026-12-30

**Instructions after a request's name**.

Published within v0.45.5.

### Fixed

- `/request <name>` followed by any words, in any form (`(step3, medium)`, "go to the second step", a branch already
  open), runs that request with those words as its instructions, no longer as a new free text; a step or a branch
  they name is checked against the index and the remote.
- The summary of `/draft-prompt` offers `/new-request` with its path only, so the copied line runs as it is.

## [0.45.3] - 2026-12-30

**Changelog update**.

Published within v0.45.5.

### Changed

- Changelog last version updated to: 0.45.2.

## [0.45.2] - 2026-12-30

**Libraries of the tools**.

### Security

- The Azurite console and the telemetry relay use versions of their libraries with no known serious vulnerability.

## [0.45.1] - 2026-12-30

**Promotion after a changelog update**.

### Fixed

- `/promote qa` counts from the newest version of the changelog, also when a changelog update numbered it with no tag.

## [0.45.0] - 2026-12-30

**Flows of request, merge and new-request**.

### Added

- `/request`, `/merge` and `/new-request` run as flows: a program says each step, does what needs no decision (the
  tests of the difference, the commit, the closing board) and lets a step run only what it authorizes.
- A flow that does not fit the work is released only by the person, in a terminal: `bash scripts/flow.sh free`.

### Changed

- `/request` with a typed text does the work at once, from a draft, with no request in the index; `/merge` records it
  in `dev`, already concluded.
- Only the tests of what changed run, never again one that passed on the same content; `/merge` puts errors in the
  changed code to see that the tests catch them, and an agent reads the tests only where none could be put.
- `/merge` takes several works one after the other, in the session itself, no longer in parallel subagents.
- The closing board opens with a summary of the work for the person, and its next request is of the same project or
  group.

### After updating

- Restart Claude Code after `aiwp update`, so the session takes the hooks and permissions of the flows.

## [0.44.0] - 2026-12-29

**One command for the product and the maintenance**.

### Changed

- `aiwp-cmds.sh` runs the work-branch command of the components with the product's profile; its commands, options
  and outputs stay as they were.
- An installation carries the components in `scripts/components/`, read only and updated with the core;
  `setup-claude.sh` sets `AIWP_COMPONENTS` for the session.
- The gate, the hooks and the scripts read the record of a work branch (`branch.<name>.*`); a clone opened by an
  older version is adopted with nothing lost.
- The flow guard protects the record of a work branch and refuses a rename or copy of a recorded branch.
- A company, customer or project name in what goes to a public repository or into a report is checked by the session
  reading that text before the commit, the push or the report, no longer by a script.

### Removed

- The company-terms check of the gate, `custom/core-terms.txt` and `AIWP_TERMS_FILE`.
- The old flow scripts (`aiwp-flow.sh` and its libraries), replaced by the components.

### After updating

- Restart Claude Code after `aiwp update` (`aiwp` runs `setup-claude.sh`, which sets `AIWP_COMPONENTS`); to run
  `scripts/aiwp-cmds.sh` in your own terminal, `export AIWP_COMPONENTS=<workspace>/scripts/components` first.
- Finish a `/promote main` of a repository of `custom/` left half done before updating: the update refuses it.

## [0.43.0] - 2026-12-27

**One repository per type for POCs and tools**.

### Changed

- POCs and tools live in one repository per type, `custom/pocs` and `custom/tools`, one folder per item: the first
  item creates it, the next ones enter its `developer` by `/merge`, whose gate runs the "How to test" command of each
  item the work touches (`--item-test <item>=<command>` when the README has none).
- `/promote main custom/pocs|tools` releases every item changed since its last tag, each with a tag of its own,
  `<item>/vX.Y.Z`, in one push; naming an item promotes its type.
- `/import-workspace` brings the POCs and tools of an older workspace into the repository of their type: with none
  yet it makes it, with one there it opens a work clone that enters by `/merge`.

### After updating

- `aiwp update` brings the POCs and tools to one repository per type, with their whole history and their tags as
  `<item>/<tag>`; a repository made per item before stays where it was, and the update prints the command that
  removes it. What it cannot bring yet (a staged change, another branch, a linked worktree) is a warning with the way
  out, and the next update tries again.
- A POC or tool whose README has no command under "How to test" needs one, or `--item-test`, at its next `/merge`.

## [0.42.0] - 2026-12-26

**Index moves in work branches**.

### Changed

- Every move of the index of `custom/` (start, step records, put back, drop, archive, repair, promotion) is committed
  in a temporary clone of `custom/` and pushed at once to its `developer`; the checkout of `custom/` gets no index
  commit and keeps what it has uncommitted.
- A request running on a work branch of the remote of `custom/` counts as in progress for `index next`, `eligible`,
  the pending panel, the start and the drop, and a merge resolves every conflict of an index with no question, the
  first work to enter `developer` winning.
- `/draft-prompt` always saves a plan, a clear one-line text too, and never offers its merge; `/new-request` always
  writes a request and never starts one; `/request` with a loose text creates its request directly in `doing`
  (`open --new`), with no lock of its own.
- `merged` of a request another work already delivered says so and commits nothing.

## [0.41.0] - 2026-12-22

**Tests of a change**.

### Added

- `scripts/performance/request-time.py --from --to` measures one request inside a long session.

### Changed

- The product gate runs the suites it selects in parallel, as many at a time as the machine has processors
  (`--jobs 1` runs them one after another); a suite that ends with no result, or a machine with no `mv` or `sleep`,
  fails the gate instead of holding it.
- A recorded test whose clone changed while it ran says so in its last line, naming the files, and counts as no
  proof: keep the clone untouched while a test runs.

## [0.40.0] - 2026-12-22

**Session names**.

### Added

- Each workspace has a short tag, asked by `aiwp new` and, when missing, by `aiwp update`, that starts its session
  names (`ai-acmep-01`, `acmep-rq-login-sso`), so the tabs of several workspaces are told apart; a workspace with no
  tag keeps the names it had.

### Changed

- A session started from free text (`/request <text>`, `/bugfix <env> <description>`) is named by a short functional
  summary of the work, written by the session in your language, instead of the first words typed.

### After updating

- `aiwp update` asks the tag once, suggesting one from the folder name (with `--all` or no terminal it takes the
  suggestion); to change it later, edit `.claude/workspace-tag`.

## [0.39.1] - 2026-12-21

**Git flow**.

### Fixed

- The cycle close after a first production whose join holds commits never homologated keeps their code on
  `developer`, so the next promotion brings it to `main` whole.

## [0.39.0] - 2026-12-21

**Bugfix flow**.

### Added

- `/bugfix --merge`, typed by you once a fix is ready, runs it to its end with no question: the tests of its
  difference, one review of all its repositories before any push, the publication, the way down to `developer` and
  the close of its clones, all or none; the same order again completes a stop halfway.
- `bugfix regularize` gives a way down made outside the flow its descent tag, on your order, and `bugfix analyze`
  writes the trees, diffs and conflicts of a way down to `.work/way-down/`.

### Changed

- `/bugfix qa` and `/bugfix main` only open and work a fix: no tag, version or warning appears before
  `/bugfix --merge`.
- A fix publishes the next patch of the version on its branch (`v1.4.6` to `v1.4.7`, `v1.4.2-rc.4` to
  `v1.4.3-rc.1`); its way down writes each lower changelog itself, gives `qa` a new candidate when it changed, leaves
  a `down/<tag>` descent tag on `developer` and has no review; "way down pending" now clears by that tag or by
  ancestry, never by comparing content.
- The `/promote main` after a fix releases the cycle at its highest version, naming the candidates it replaces, and
  leaves no candidate section of the cycle in the changelog of `main`.
- A publication to a git server with no atomic push sends the branch first and each tag after it, checked on the
  server, and the same command again completes a stop halfway.

### Fixed

- The Bash guard lets `git merge-tree` run as a read unless it writes a tree.

## [0.38.2] - 2026-12-21

**Tests of a change**.

### Changed

- Every test of a work, a merge, a fix and its way down runs only what `execute-before-commit.sh` names, and a
  partial run counts as proof.

## [0.38.1] - 2026-12-14

**Hidden git asked everywhere**.

### Fixed

- The Bash guard no longer asks before a git line with an editor, pager or alias on it (`GIT_EDITOR=true git rebase
  --continue`) in a work clone or in a repository of `tmp/`; it still asks in the workspace core, `projects/` and
  `custom/`, its question names what it found, and such a line no longer gets past a refusal of the same command.

## [0.38.0] - 2026-12-14

**Question models**.

### Added

- The `/question` skill: every question Claude asks goes through it, which has a script build each one in the model
  of its kind and in your language, a decision's options showing what each one results in, and asks them together
  or one at a time; typed by you, it asks the questions of Claude's last reply.

### Changed

- Every question Claude asks follows the model of its kind (a decision, a confirmation, a choice, a selection or a
  request for information), checked by the question hook, which shows only the template of the model it recognized;
  checkbox questions use the selection model under any header.
- The question hook no longer adds the models to the context at session start or on each prompt; it only checks each
  question, and its refusal points at `/question`.

## [0.37.0] - 2026-12-13

**Tests of what changed**.

### Added

- `scripts/execute-before-commit.sh` says what to test, before every test run and before a commit with no test: only
  what the diff holds (the changed modules by name, the places that call them, the lint of a changed document), never
  a whole suite, the gate or a full validation. Given the base, at `/merge`, it covers all the work of the branch once.

### Changed

- `/request` and `/merge` run that script first and test only what it names: a proof, a suite or the gate that a
  request, a step or a plan lists no longer adds to it, and the matrix of a level 2 runs only where a change has one.

## [0.36.0] - 2026-12-13

**One merge for every work**.

### Changed

- One `/merge` takes every work of the session that is ready when you type it, whatever request each one ran: no
  question of which clone, and no `/merge` per repository. Each work is brought to green by a subagent of its own (at
  most 3 at a time), which fixes what it can; the works that pass enter, and what only you can decide comes to you as
  a question, without holding the others. A work that becomes ready after you typed `/merge` still needs a new one.
- `/normalize-projects` takes several projects in one run, each in its own subagent (at most 3 at a time), asks each
  approval per project in rounds of one block per project, and ends with that one `/merge` for all of them.

## [0.35.0] - 2026-12-13

**Requests in steps**.

### Changed

- A request with several steps reaches `developer`, and `dev`, only after its last step: until then `/merge`, the
  gate and `merged` refuse it, change nothing and name the next step, and the closing board of a step offers
  `/request <name>` with that step, never `/merge`. Each step starts from the current `developer`, is tested on what it
  changed and reviewed on what no review saw yet, and leaves a short `## Stopped — <step> — <date>` summary in the
  request that the next steps read; the task's Docker copy stays between steps. The final `/merge` reviews only what
  came after the last step. Steps may be added, split or reordered while the request runs, and a step done never
  changes. A request with one step or none works as before.

### Added

- `bash scripts/aiwp-cmds.sh step start|done <work>` and `step range <work>/<clone>` start a step, record the commit
  its review approved and show what that review covers; `index move <name> doing --repair --reason "<why>"` brings
  back to `doing` a request that reached `dev` with steps left, and `index repairs` lists those requests.

### After updating

- Run `bash scripts/aiwp-cmds.sh index repairs` once: it lists each request already in `dev` with steps not done, with
  the repair command for the ones you decide to bring back.

## [0.34.0] - 2026-12-13

**Migration records of a fix**.

### Added

- `/bugfix` keeps the migration records of each fix of `qa` or `main` in `custom/migration/`: an `index.json` the
  script writes and one guide per fix, in the folder of each project it touches, saying how each correction applies
  to the branch below (merged as it is, adapted to that branch's code, or already fixed there). The way down prints
  the guide, merges by it and records what each step did, until the fix is `done`. The records help and never block:
  a fix with none goes down by the code (`bash scripts/aiwp-cmds.sh bugfix migration <work> <command>`).

## [0.33.0] - 2026-12-13

**Request order**.

### Changed

- `/request` no longer refuses a request held only by its order (a `required` predecessor not merged yet) or by a
  `notWith` request in progress: it asks you whether to start it anyway, or takes your explicit authorization, and
  the start commit and the request's history name the reasons you accepted (`open --request <name> --start-anyway`).
  An idea with decisions open (`ready` false) is still refused.

## [0.32.0] - 2026-12-12

**Container stacks folder**.

### Changed

- Your general containers live in `custom/my-dockers/` (plural, like `custom/my-rules/`), each stack run as the
  compose project `my-dockers-<stack>`. A workspace that still has `custom/my-docker/` keeps working without a second
  folder, but a stack whose data is still under the old name is not started: after updating, run `aiwp docker-fix`,
  then `/request docker-fix-my-dockers`.

### Added

- New `aiwp docker-fix` records the request that moves your stacks to `custom/my-dockers/` with their data: the agent
  copies each volume to the new project, moves the `.env` and `data/`, starts again the stacks that were running and
  leaves the rename as one fix commit for your merge, deleting nothing.

## [0.31.1] - 2026-12-12

**Session names**.

### Fixed

- `/request <text>`, a request typed with no request file, names the session `rq-<words>` from the first words of the
  text, as `/bugfix` does, instead of leaving its numbered name; the file the loose request becomes carries that name
  in its `**Session:**` line, so its merge closes it as `rq-closed-<words>`.

## [0.31.0] - 2026-12-10

**Telemetry relay**.

### Added

- `RELAY_PLAINTEXT_NETWORKS` lets a destination of `tools/telemetry-relay` use plain `http://` when its host is an IP
  address of a network you list, so one relay forwards to another of the local network (empty: the loopback host only,
  as before).
- `tools/telemetry-relay` installs on macOS: `make install` sets up a LaunchAgent and the app "Telemetry Relay", and the
  service reads `custom/env/telemetry-relay.env` itself; to send to the local network, turn on its Local Network
  permission in System Settings and restart it (README "How to run").

## [0.30.0] - 2026-12-10

**Changelog backlog numbered without a promotion**.

### Added

- New `/changelog-update [<project>... | custom]` numbers the groups waiting in a changelog's `Unreleased` into dated
  versions, with no promotion or tag, in a work clone that `/merge` takes in.

## [0.29.2] - 2026-12-10

**Version of an installation from `developer`**.

### Fixed

- An installation from `developer` shows the newest version of the changelog, not the last tag (`0.29.1+N.<commit>`).

## [0.29.1] - 2026-12-10

**Changelog in functional summaries**.

### Changed

- `/merge` writes each changelog entry as one short functional summary of what changed for the reader, never a list of
  files or a log of the commits.
- The pending changes of this changelog are in versions in the order they happened, each entry a functional summary.

## [0.29.0] - 2026-12-10

**The product first, the maintenance by reference**.

### Added

- Plans and requests of the index take an optional `target` field (`both`, `product` or `maintenance`), shown by `index
  show`.

### Changed

- `guard-bash.sh` can be reused by another script with its own check; run as the hook, it decides as before.

### Fixed

- The git facade is added to the session's `PATH` at the next start even when it was missing the first time.

## [0.28.1] - 2026-12-10

**Session numbering: fix**.

### Fixed

- A new session is numbered from the sessions open only (`ai-workspace-NN`), no longer counting old names; a name you
  give with `/rename` is kept.

## [0.28.0] - 2026-12-10

**Changelogs in groups**.

### Added

- `Unreleased` is written in groups (`### <title> (minor|patch)`) and `/promote qa` and `/promote main` release each
  group as a version of its own, sized by the group; `scripts/flow-version.py check --groups` validates the form.

## [0.27.4] - 2026-12-10

**Session names of plans and the panel by subject**.

### Added

- A session that writes a plan or a request is named after it (`plan-<words>`, `new-rq-<words>`) and renamed at its
  `/merge`.
- `/new-request --status` prints the pending panel by subject group (requests, blocked items, dead sessions, the next
  request to run); plans and requests take the index fields `subject` and `criticalityInferred`.

### After updating

- To group the pending panel by subject, write `custom/groups.json` and give each active plan and request its `subject`
  (`bash scripts/aiwp-cmds.sh index set <name> subject=<id>`).

## [0.27.3] - 2026-12-09

**Installation version and relay networks**.

### Added

- `aiwp list`, `update` and `version`, the installer and the session start show the exact version of the installation;
  `bash scripts/aiwp.sh version --exact` prints it alone.
- `RELAY_ALLOWED_NETWORKS` lets machines of the networks you list send telemetry to `tools/telemetry-relay` (empty: this
  machine only); set it in `custom/env/telemetry-relay.env` and run `make install` again, listing only networks you
  trust.

## [0.27.2] - 2026-12-09

**Rule adjustments: test levels, circuit breaker, messages and warnings**.

### Changed

- Tests run by levels: the difference per step, the matrix once at the end, the integration on the published candidate
  of `/promote qa`; the smallest slice first, stopping at the first failure and at 15 minutes.
- A case the machine cannot run is recorded with the version it failed on and skipped until the version changes.
- A circuit breaker replaces the effort ladder: two rounds on the same failure, then isolate it, work elsewhere or ask
  you.
- A message you send while a session works is answered first.
- A warning is only what really needs you (what the session cannot resolve, a hard rule, a request that breaks a flow);
  small defects are fixed and named in `Done`, and no warning is the normal result.
- A review BLOCKER is defined by `rules/review.md` alone; the hard rules govern only the refusal of what you asked.

## [0.27.1] - 2026-12-09

**Fixes: requests index and `Stop` hook**.

### Fixed

- A merge of `custom/` is no longer blocked by the step records of a request running in another session.
- `/promote qa` and `/promote main` move the requests they cover again.
- The `Stop` hook asks about unpushed commits only the session that owns the clone.

## [0.27.0] - 2026-12-09

**Usage log, footer and reports**.

### Added

- A usage log, off by default (`python3 -I -B scripts/usage-log.py on|off|status`): metadata of each session event in
  `logs/usage/`, kept 30 days; `on --otel` also sends OpenTelemetry to a receiver on this machine.
- Every skill that changes state ends with a footer of its execution record: tests, subagents, scripts and time, in your
  language.
- `/merge`, `/promote` and `/bugfix` end with a closing board (`MERGED`, `PROMOTED`, `FIXED` or `STOPPED`) with the
  footer right below it.
- New `/bug-report <what happened> | --gather <since> [<until>]` writes a report of a problem, with secrets removed, for
  you to send.
- The skills that move requests and plans check the index, the file and the remote after each move and show a line per
  item.

## [0.26.0] - 2026-12-09

**Session index and pointers**.

### Added

- A session start hook gives each session, and again after a compaction, the index of which rule to read before which
  task.

## [0.25.0] - 2026-12-09

**Flow of `custom/` without `qa`**.

### Added

- `custom/`, its POCs and its tools follow the git flow without `qa`: `/merge` into `developer`, then `/promote main
  <target>` straight to `main` with a final tag.
- The gate of a clone of `custom/` tests what changed, `my-docker/` stacks included (`scripts/my-docker.py check`).
- `/my-docker` starts each stack from a read-only copy of the promoted `main` (`.work/custom-main/`), so a stack runs
  only once it is committed and promoted.

### After updating

- `aiwp update` puts `custom/` and each POC and tool on `developer` and makes `.work/custom-main/`; commit and `/promote
  main custom` your `custom/my-docker/` stacks before `/my-docker` starts them.

## [0.24.0] - 2026-12-09

**telemetry-relay**.

### Added

- New `tools/telemetry-relay`, a local OTLP relay for Linux (a `systemd --user` service) that sends telemetry to the
  destinations of `custom/config/telemetry-relay/destinations.json`, each with its own queue and dead letter, and a
  screen at `127.0.0.1:24319`; list your destinations and run `make install` there.

## [0.23.1] - 2026-12-09

**Installer: a folder that is not empty**.

### Changed

- The installer and `aiwp new` refuse a folder that is not empty with a highlighted block that lists what was found and
  what to do.

## [0.23.0] - 2026-12-09

**My Docker stacks**.

### Added

- `custom/my-docker/<stack>/` is the home of your general containers (Postgres, Redis, Kafka...), each stack its own
  compose project; the rules are in `custom/my-docker/README.md`.
- `/my-docker [--down [stack...]]` starts the stacks you tick or stops them; a stack that breaks the rules is refused
  with the reason while the others start.

### After updating

- `aiwp update` adds `custom/my-docker/README.md` and a line of `custom/.gitignore`, uncommitted: review and commit them
  in `custom/`.

## [0.22.2] - 2026-12-07

**A change tested in its request**.

### Changed

- A change is tested in the request that makes it: each step runs the tests of what it changes and no other suite, and
  running `/merge`, `/promote` or `/bugfix` never runs a suite of something it does not change.
- A request that validates git or the flow uses one temporary repository opened once, never a new repository per test.

## [0.22.1] - 2026-12-07

**Bytecode cache of the hooks**.

### Added

- The hooks keep their Python bytecode in `.work/cache/python/` and start faster; a missing, stale or corrupt cache
  changes no decision.

### Changed

- The guards refuse a session's write to `.work/cache/`, and `aiwp update`, `rollback` and `repair` empty it.

## [0.22.0] - 2026-12-07

**Execution record**.

### Added

- `scripts/run-record.py` keeps the execution record of a work branch (each command run, its result, time and commit),
  so a result is read instead of run again.
- `scripts/performance/request-time.py` shows where the time of a request goes, from the transcripts, as aggregates
  only.

## [0.21.0] - 2026-12-07

**Requests index**.

### Added

- `bash scripts/aiwp-cmds.sh index status [--doing | --open | --done | --archive <days>] [--json]` builds the views of
  `/new-request --status` in one command.
- Requests and plans of `custom/` are indexed (`requests/`, `plans/` and `archive/`, each with an `index.json` and a
  folder per status), and every move goes through `bash scripts/aiwp-cmds.sh index ...`.
- `scripts/request-format.py` names what a pending request still lacks of the index format.
- `index.json` merges field by field through a git merge driver of its own; a field changed two ways stops the merge
  naming it.
- New `/request --status`, `/request --drop <name> --reason <text>` and `/archive`; `/new-request` writes each step with
  its model and effort, and `/request` resumes at the first step not done.

### Changed

- The request lifecycle moves through the index: `/request` to `doing/`, `/merge` to `dev/`, `/promote qa` to `qa/`,
  `/promote main` to `main/`; `close --discard` puts it back in `to-do/`.
- A new `custom/` starts on `main` whatever git's default branch.

## [0.20.0] - 2026-12-07

**The `.work/` folder**.

### Changed

- What exists nowhere else, or what something running uses (work clones, merges, `.work/request.md`, playgrounds...),
  lives in a new git-ignored `.work/`, and `tmp/` holds only what can be deleted at any time.

### After updating

- `aiwp update` moves the old `tmp/` folders into `.work/` once, deleting nothing; redeploy a stack or restart a
  playground that gets an `attention:` line, and reopen a session that was inside a moved clone from `.work/clones/`.

## [0.19.0] - 2026-12-06

**Plans and requests in a clone of `custom/`**.

### Changed

- `/draft-prompt` and `/new-request` write and commit in a work clone of `custom/`, never in its checkout, and the plan
  or request reaches `custom/` only through `/merge`.

### After updating

- A plan or request waiting on its work branch is brought into `custom/` with `/merge`, then `/request <file>.md`.

## [0.18.0] - 2026-12-06

**Git flow**.

### Added

- New git flow `developer` → `qa` → `main` in every repo of `projects/`: each branch type has its base and destination
  by its name (`fix-qa/`, `fix-main/`...), and `open` picks the base from the name.
- `/promote qa [<project>...]` takes `developer` to `qa` as a release candidate `vX.Y.Z-rc.N`, after the build and the
  unit tests of the difference, and moves the requests it covers to `qa/`; it never deploys.
- `/promote main [<project>...]` takes the homologated candidate to production as the final `vX.Y.Z`, after a review of
  the requests it covers, the proof of its documents and a final review; a protected `main` gets a pull request.
- A finding of a promotion stops it before anything moves and goes to the warnings board; a finding of `/promote qa` is
  fixed by the normal flow, one of `/promote main` by `/bugfix qa`.
- `/bugfix qa|main [<description> | <request file>]` fixes homologation or production from the last version, publishes
  the next candidate or patch, then takes the fix down to `qa` and `developer`, one reviewed step at a time.
- Versions are computed by `scripts/flow-version.py` from `Unreleased` (a major only when you ask); a published tag is
  never moved or reused.
- Locks of the flow in a Claude Code session: a git facade, the flow guard and a write hook refuse any move of
  `developer`, `qa`, `main` or a tag outside the flow, and any way around the hooks.
- One operation at a time per repo; `/merge`, `/promote` and `/bugfix` resume after an interruption.
- `/promote` and `/bugfix` are your orders, like `/merge`: under them nothing is asked in between.
- `bash scripts/aiwp-cmds.sh qa <repo> [--at <revision>] [--create]` adopts `qa` in a repo, showing first where it
  lands.
- Each POC of `custom/pocs/` and tool of `custom/tools/` is a git repository of its own on `main`
  (`scripts/custom-repos.sh`).

### Changed

- `/merge` takes no parameter: it takes the work into the one destination its branch gives, and never promotes or
  deploys.
- `/normalize-projects` no longer releases `main`: it creates `qa`, and production is `/promote qa`, then `/promote
  main`.
- `CHANGELOG.md` keeps `## [Unreleased]` with no number; only the flow's scripts write the version sections.
- A project that defines its own documentation conventions keeps them.

### Removed

- `aiwp-cmds.sh release` is gone: `main` and its tag move only by `/promote main` and `/bugfix main`.

### After updating

- Run `/normalize-projects` on each project to adopt the flow: confirm where `qa` lands (`bash scripts/aiwp-cmds.sh qa
  <repo>`) and it creates `qa` on the remote.
- Use `/merge` with no parameter, then `/promote qa` and `/promote main`; a work clone opened before the update is
  refused: run `bash scripts/aiwp-cmds.sh close <work> --discard` and open it again.
- `/normalize-projects` also makes each folder of `custom/pocs/` and `custom/tools/` a repository of its own once you
  confirm (`bash scripts/custom-repos.sh plan`); `check` names a version with no tag.
- Optionally protect `qa` and `main` on your git server: a protected `main` makes `/promote main` open a pull request.

## [0.17.1] - 2026-12-06

**What a work session tests**.

### Changed

- A work session tests only its difference (the unit tests of what is new, what changed and what calls it); no full
  suite closes a wave, `/merge` runs the suite of the difference, and the only full proof is `/promote main`'s.

## [0.17.0] - 2026-12-06

**Question format**.

### Added

- Every question Claude asks with `AskUserQuestion` follows one decision format (problem, example, alternatives,
  recommendation, decision), and the hook `scripts/ask-question-format.py` refuses a question out of it.

## [0.16.0] - 2026-12-04

**Session names**.

### Added

- Session names follow the life of a request: `ai-workspace-NN` at the start, `rq-<words>` at `/request`, `rq-done-` and
  `rq-closed-` at its end and at `/merge`, `fix-<words>` for `/bugfix`, `ai-workspace-release-<project>` for a
  promotion; a name another open session holds is never given.
- `/rename-workspace <text>` names the session `rq-<text>`.

## [0.15.1] - 2026-12-02

**Product gate: failures summed up at the end**.

### Changed

- `scripts/check-workspace.sh` repeats each missing and each failed suite at the end of its output.

## [0.15.0] - 2026-12-02

**Profiles and QA**.

### Added

- Every run works in one profile (`developer`, `architect`, `qa` or `reviewer`); `/profile <name> <task>` runs one task
  in a profile, with `/profile-dev`, `/profile-architect`, `/profile-qa` and `/profile-reviewer` as shortcuts.
- The developer's effort ladder (`rules/models.md`), with `scripts/attempts.py` counting the failed fixes of each item
  across sessions.
- The qa at `/merge` reads whether the tests protect each changed rule; `/promote main` runs mutation testing on the
  most important rules, and Bruno, Sonar and screens when the project has them.
- Mutation testing runs on a disposable copy of the clone (`scripts/qa-copy.py`), and `scripts/sonar.sh check` names the
  Linux limits SonarQube needs.
- Screen checks run only on a browser of this computer.

### After updating

- The agents `implementer` and `test-engineer` are now `developer` and `qa`: `aiwp update` renames them in
  `custom/rules-config.json` (commit `custom/` yourself); rename any of your own texts that call them.

## [0.14.0] - 2026-12-02

**Docker network guard**.

### Added

- A Docker network never takes an address of a network the machine uses: the installer requires Docker and sets its
  default address pools to a free range, asking before it restarts Docker.
- `aiwp network` checks the conflicts and `aiwp network --fix` fixes them; the check also runs at every session start,
  and a conflict shows the box "DOCKER NETWORK CONFLICT".
- Every publication to Docker (`aiwp-cmds.sh up`, `deploy`, `rollback`, `/run-tools`, `sonar.sh up`) runs the check
  first and stops with "DOCKER PUBLISHING BLOCKED" on a conflict.
- `aiwp-cmds.sh playground <work>/<clone>` runs a project without Docker in `tmp/playground/`, with portable runtimes
  and services downloaded from their official sources and verified.
- Two hard rules in `rules/security.md`: publishing to Docker while the check fails, and the agent changing the
  machine's network.

### After updating

- Run `aiwp network` in a terminal and, on a conflict, `aiwp network --fix`; with no Docker installed, run the installer
  again to install it.

## [0.13.0] - 2026-11-20

**Request writing and plans**.

### Added

- `/draft-prompt [screen] [text | file]` organizes a loose text into a plan in your language, saved in `custom/plans/`
  with a criticality.
- `/new-request` takes a loose text or a plan of `/draft-prompt`, proposes numbered improvements (`I-1`...) you accept
  by number, and shows a summary instead of the whole request.
- Requests and documents Claude writes to a file are in English and plans in your language; whatever Claude shows you is
  in your language.

### Changed

- `/prompt` and `/draft-prompt` are renamed `/request` and `/new-request`, and requests live in `custom/requests/`
  instead of `custom/prompts/`.

## [0.12.1] - 2026-11-20

**Installer: `--developer`**.

### Added

- `install.sh --developer` installs the unreleased product from the newest commit of `developer`; `aiwp update` then
  moves it only to a newer release, and `install.sh <folder> --help` prints the help.

## [0.12.0] - 2026-11-20

**Assisted mode**.

### Added

- New `assisted` mode of `/pilot`, the default of a new workspace: at the moments a newcomer gets the flow wrong, Claude
  first shows a short box (What, Why, How) that only explains; `/pilot auto` turns the boxes off and `/pilot assisted`
  brings them back.

### After updating

- A workspace that already has a project or a prompt log is updated to `auto`; run `/pilot assisted` to see the boxes.

## [0.11.0] - 2026-11-20

**Request lifecycle**.

### Added

- A request lifecycle in `custom/requests/`, one folder per status (`to-do/`, `doing/`, `dev/`, `qa/`, `main/`) moved
  through the index; `/merge` records an "Execution" block and `/promote main` validates each acceptance criterion.
- `/request <file>` moves a request to `doing/` once its clone is open, so no closing board offers it again; running it
  on a request in `doing/` asks to resume or start over, and `close <work> --discard` puts it back.

## [0.10.0] - 2026-11-19

**Import of an older workspace**.

### Added

- `/import-workspace <folder>` brings the work of an older workspace of yours without changing it, running anything of
  it or showing a secret: you choose POCs, tools and projects in three rounds, confirm the plan, and it copies them
  whole with their history, disabling what could run, with a pending-work request per project and the backlog as
  requests in state `idea`.
- `aiwp-cmds.sh bring-branch <folder> <repo> <ref> <branch>` brings one commit of a worktree outside the workspace into
  a project as a new local branch.

### Changed

- `aiwp-cmds.sh bring` only reads its source and, from a folder with missing objects, brings every complete branch and
  tag, naming the others, instead of failing.

## [0.9.0] - 2026-11-18

**Preferred language**.

### Added

- `aiwp new` asks your preferred language once and writes it as the setting `language` of `.claude/settings.local.json`;
  Claude replies in it in every session.

### After updating

- An existing workspace is not asked: add `"language": "<its English name>"` (for example `"portuguese"`) to its
  `.claude/settings.local.json`.

## [0.8.0] - 2026-11-18

**Single-agent mode**.

### Added

- `aiwp update` removes a link `~/.local/bin/single-claude` to the removed mode, and says so.

### Removed

- The single-agent mode, with its `single-claude` command and `/single-agent`: working alone with one agent is now how
  the workspace works by default. **Breaking:** the `single-claude` command no longer exists.

### After updating

- Delete a `single-claude` copy or link you kept anywhere else.

## [0.7.0] - 2026-11-18

**Hard rules and warnings**.

### Added

- Hooks, gate and reviews refuse only a closed list of hard rules (`rules/security.md`); everything else is a numbered
  warning (`W-1`...) shown once, and you answer `fix`, `request` or `accept`, recorded in the closing board and the
  request.

### Changed

- The gate refuses only failing tests, secrets, env files and the flow's locks; any other failing check is a warning
  listed by `/merge`.
- `guard-bash` no longer asks before `deploy`, `checkpoint`, `developer --create`, `qa --create` and `gate --untested`:
  it warns and your permission mode decides.

## [0.6.0] - 2026-11-18

**Work in clones and the merge**.

### Added

- Work in a clone with no question: commands that stay in one clone of `tmp/work/` run without a prompt, and leaving the
  clone falls back to your permission mode.
- `aiwp-cmds.sh up <work>/<clone>` publishes a task's Docker stack in its own isolated compose group on random free
  ports, never touching yours; `down` stops it, and `/merge` and `close` destroy it.
- `/docker-deploy [developer|main]`, which only you run, updates the final stack of a project from that branch and tags
  the replaced images for `rollback`, never deleting a volume.
- `/merge` only on your order: Claude cannot invoke it, and a task ends with a closing board with the copy's addresses
  and one test per criterion.
- A return review after the fixes of a review's findings.
- A project with a database gets a recommended test seed, and `/normalize-projects` reports its absence.

### Changed

- The merge review asks three questions at every merge (what was asked against what was done, what went beyond it, what
  was lost), reads only the difference that enters, and reports a BLOCKER only for what must stop the merge.
- `/request` and `/normalize-projects` end by offering `/merge` for you to type.
- `guard-bash` asks before deleting Grafana's data.

### After updating

- A task's Docker copy needs Docker Engine 28 or later.
- `aiwp-cmds.sh up <repo>` for your final stack is refused: use `/docker-deploy`.

## [0.5.0] - 2026-11-18

**Configurable rules**.

### Added

- `custom/rules-config.json` turns core rules, skills and agents off or replaces a core rule, and `custom/my-rules/`
  holds your own rules, skills and agents; the mandatory core always loads, and a wrong configuration is a warning at
  the session start.
- `/rules` shows what a session loads and where it comes from, and changes it with `exclude`, `include`, `replace`,
  `add` and `lessons`.

### Changed

- Your own rules move from `custom/rules/` to `custom/my-rules/`.

### After updating

- Run `git -C custom mv rules my-rules`, then commit and push `custom/`.

## [0.4.1] - 2026-11-18

**Container consoles: fixes**.

### Fixed

- A Compose project group of the container consoles animates when it opens and closes (rebuild a console with `make
  install`), and the menu switch "Animations" turns it off.
- `make check` of the container consoles now fails on a high `npm audit` finding.

## [0.4.0] - 2026-11-18

**Local tools**.

### Added

- `/run-tools` shows the local tools of this machine as checkboxes, starts the ones you tick and ends with a table of
  URL and state; `/run-tools --down` stops them.
- `tools/compose.yaml` runs every container tool as one compose project, `claude-cli-agents-tools`.

### Changed

- The login and Safe Browsing simulators read their file from `custom/config/` by default and do not start without it.
- Azurite without `AZURITE_ACCOUNT_KEY` exits at start with the reason and no longer stops the other tools.

### After updating

- Put the files of the simulators in `custom/config/login-simulator/config.json` and
  `custom/config/safe-browsing-simulator/threats.json`, then run `/run-tools`; a tool still in its own compose project
  moves into `claude-cli-agents-tools` at its first start.

## [0.3.0] - 2026-11-17

**Workspace layout and the backlog**.

### Changed

- Any project layout: a folder of `projects/` at any depth may be a repo, nested repos included.
- The prompt log moves to `logs/prompts/`, never versioned.

### Removed

- The backlog (`custom/backlog/`): an idea is a request in state `idea`.

### After updating

- Move your custom layer to the new layout (`git -C custom mv prompts requests`, the prompt-log sources and logs, each
  backlog file as a request with `**State:** idea`), then commit and push `custom/`.

## [0.2.1] - 2026-11-17

**Product gate: pending translations**.

### Added

- `scripts/check-workspace.sh --i18n-pending` lists missing or outdated translations as pending instead of failing.

### Changed

- The gate of the product repository requires a `pt-BR` and an `es` translation of every README and every page of the
  root `docs/`.

## [0.2.0] - 2026-11-17

**Changelog written by `/merge`**.

### Added

- `/merge` writes the entries of what enters into the project's `CHANGELOG.md` under `## [Unreleased]`; `/promote` or
  `/bugfix` sets the version.

### Changed

- `/commit`, the implementer and the docs writer no longer write `CHANGELOG.md`.

## [0.1.0] - 2026-11-16

Initial public release.

### Added

- The installer (`install.sh`), which installs the data folder and creates the workspace, and the `aiwp` command: new workspaces with a read-only core and a manifest, a registry of installed workspaces (`aiwp list`, `aiwp forget`), `aiwp update` over every registered workspace by command only (with backup and journal), rollback and repair. Opening detects a new release and never updates.
- Rules for Claude Code sessions (`AGENTS.md`, `rules/`), with subagents and skills generated into `.claude/` by `scripts/setup-claude.sh`.
- Work in clones under `tmp/work/` and the merge gate (`/merge`, `scripts/aiwp-cmds.sh`, `scripts/aiwp-gate.sh`), with release and Terraform apply on request.
- Hooks: `guard-bash` (it also refuses `chmod`, `chown` and `git init` on the read-only core, and `aiwp update`, `rollback`, `repair`, `forget` and the opening inside a session), `guard-subagent-model`, the `Stop` check, session names, the prompt log and the release notice at session start.
- Filled `.env` files in the custom layer, `custom/env/<name>.env`, created from the `.env.example` templates of the core by `/local-env` and read by compose with `--env-file`.
- The custom layer (`custom/`) for company data, written requests, lessons and extra rules.
- Workspace projects: the marker `<!-- AI-WORKSPACE-PROJECT x.y.z -->` on line 1 of each project's and POC's `README.md` (written by `scripts/init-repo.sh`), `migrations/` with what each version asks of the projects (`migrations/0.1.0.md`), `scripts/aiwp-project-state.sh`, and a warning at every message that names a project without the marker or out of date (the `UserPromptSubmit` hook, `aiwp-cmds.sh open` and the gate), which asks to normalize it and never blocks.
- `/normalize-projects`: lists the state of the projects, or brings a project or POC into the workspace (`--from` a URL or a folder): four Opus analysts and a plan in `custom/migrations/` that the person approves with the language of the documentation; then checkpoint tags pushed before any change, a tested branch `feat/ai-workspace-migration` with the complete documentation and `AI-WORKSPACE-MIGRATION.md`, `/merge` into `developer` and the release of `main` (a pull request when `main` is protected). New `aiwp-cmds.sh` commands `developer`, `checkpoint` and `bring`; the gate judges a normalization on what it adds; `custom/claude-md-excludes.txt` keeps a team's instruction files out of the sessions.
- Validation tools in Docker (`scripts/validate.sh`) and the product gate (`scripts/check-workspace.sh`).
- Request writing (`/draft-prompt`, `/prompt`, `templates/request.md`), the single-agent mode and performance measurement.
- Local tools in `tools/`, with your own tools in the custom layer (`custom/tools/`): observability, container consoles, login and Safe Browsing simulators (their real configuration lives in `custom/config/<tool>/`), Azurite console, usage report and Fable alert.
