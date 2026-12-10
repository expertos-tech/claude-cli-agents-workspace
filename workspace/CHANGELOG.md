# Changelog

All notable changes to Claude CLI Agents Workspace are documented in this file. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html). The `Unreleased` section holds the changes in groups of one subject each, `### <title> (minor|patch)`, and each group is released as a version of its own.

## [Unreleased]

### Changelogs in groups (minor)

#### Added

- `scripts/flow-version.py` reads an `## [Unreleased]` written in groups, `### <title> (minor)` or
  `### <title> (patch)` with the categories as `####` inside, and releases each group as a version of its own:
  numbered from the oldest group up, each bumped by its size from the version below it (a `Removed` or `BREAKING`
  entry makes it at least a minor; a major only with `--major`), each a section `## [X.Y.Z-rc.N] - <date>` with its
  title in bold, only the newest tagged and the lower ones saying `Published within <tag>.`; `to-final` makes every
  candidate section of the cycle final. `next` lists the version each group would get, `entry --group <title> --size
  minor|patch` writes into a group, and `check [--groups]` names each line out of the form (a mixed form, a `####`
  outside a group, an unknown category). `to-rc` and `to-final` take `--prefix` for the `Published within` lines. The
  cycle close of `/promote main` closes a grouped cycle whole.

### Flow of `custom/` without `qa` (minor)

#### Added

- `custom/`, its POCs and its tools follow the git flow without `qa`: a work branch from `developer`, `/merge` into
  `developer`, and `/promote main <target>` (`custom`, `custom/pocs/<name>`, `custom/tools/<name>`) from `developer`
  straight to `main` with a final tag `vX.Y.Z`, no candidate and no `fix-qa/` or `fix-main/` branch
  (`python3 -I scripts/git-flow.py table`, kind `custom`). The checkout of `custom/` stays on `developer`; the requests
  of `custom/` alone reach `main` with that promotion. The gate of a clone of `custom/` tests what changed by its kind:
  the index, the rules configuration, and a stack of `my-docker/` (`scripts/my-docker.py check`: its variables against
  its `.env.example`, `docker compose config`, its host paths and its `name:`), whose failure refuses the merge.
- `.work/custom-main/`, a read-only copy of `main` of `custom/` (`bash scripts/aiwp-cmds.sh custom-main`), made again by
  every `/promote main custom` and by `aiwp update`. `/my-docker` starts each stack from it, with the filled `.env` and
  the data folder of the stack read and written in the checkout (`custom/my-docker/<stack>/.env`, `data/`), so a stack
  never runs what was not promoted: a new or changed stack runs once it is committed and promoted.

#### After updating

- `aiwp update` puts `custom/` and each POC and tool repository on `developer` (made from `main`, pushed where there is a
  remote) and makes `.work/custom-main/`; a repository with changes not committed on `main` is adopted at the next
  update, once they are committed. Then commit and `/promote main custom` the stacks of `custom/my-docker/` before
  `/my-docker` starts them.

### Session index and pointers (minor)

#### Added

- The `@` pointer convention (`AGENTS.md` "Pointers") and a `SessionStart` hook (`scripts/session-index.py`) that gives
  each session, and again after a compaction, the index of which rule to read before which task.

#### After updating

- The session index hook arrives by itself at the next session start (`setup-claude.sh`). The usage log stays off until
  you turn it on.

### telemetry-relay (minor)

#### Added

- `tools/telemetry-relay`: a local OTLP relay for Linux, a `systemd --user` service with no Docker that starts at the login of the graphical session. It receives OTLP (gRPC on `127.0.0.1:24317`, HTTP on `127.0.0.1:24318`) and sends every item, as received and personal data included, to every destination listed in `custom/config/telemetry-relay/destinations.json` (OTLP gRPC or HTTP; credentials as `${VAR}` from `custom/env/telemetry-relay.env`; plain `http://` only to a loopback host). Each destination has its own queue in a SQLite file under `~/.local/state/telemetry-relay/`, so a slow or down destination never delays the others and nothing received is lost on a restart; what a destination keeps refusing for 5 minutes goes to its own dead letter, which never expires. A screen at `127.0.0.1:24319` shows each destination's queue, dead letter, health, last error, sent and failed counts, and lets you replay or discard a dead letter, clear a queue, stop the service and turn its start at login off or on (discard, clear and stop ask for a confirmation; only the screen's own page on the loopback host can act). A launcher in the applications menu opens the screen, or, with the service stopped, shows a notification with the command that starts it. To use it: list your destinations, then `make install` in `tools/telemetry-relay`, and point a source at the relay's ports; the `observability` tool and its ports do not change.
- `tools/telemetry-relay`: `RELAY_ALLOWED_NETWORKS`, a comma-separated list of CIDR networks (for example `192.168.0.0/24`), lets other machines of the local network send telemetry to the relay. Empty, the default, keeps the receivers on this machine only (`127.0.0.1`). Set, `RELAY_GRPC_LISTEN` and `RELAY_HTTP_LISTEN` may listen on `0.0.0.0`, and each connection is accepted only from this machine or from an address inside a listed network; any other is closed before any of its data is read, and the log names the refused address. The screen stays on `127.0.0.1` in every case. To use it: set the three values in `custom/env/telemetry-relay.env`, run `make install` again in `tools/telemetry-relay` (or `systemctl --user restart telemetry-relay`), and open the two ports in the machine's firewall if it has one; there is no encryption or authentication on entry, so list only networks you trust.

### My Docker stacks (minor)

#### Added

- `custom/my-docker/<stack>/`, the home of your general containers: services shared by several projects and third-party images (Postgres, Redis, Kafka...), each stack its own compose project `my-docker-<stack>`, its data in named volumes, a bind mount only of a path inside its folder written relative, its `.env` in the stack folder and its host ports from 20000 in the table of `custom/projects.md` (`rules/rules.md` "Workspace layout" and "Host ports"). `aiwp new` and `aiwp update` write `custom/my-docker/README.md` with those rules when missing, never over yours; Claude writes a new stack by them, with no scaffold command.
- `/my-docker [--down [stack...]]` (`scripts/my-docker.sh list|status|up|down`): checkboxes of the stacks, the ticked ones started with `docker compose up -d --build --wait` after the Docker network check (box C, exit 3), `--down` stops them keeping containers, volumes and images. A stack with a bind mount, a named volume bound to a host `device:` or a secret or config `file:` written absolute or resolving outside its folder, a `name:` other than `my-docker-<stack>`, a missing variable or file, or a busy port is refused with the reason while the others start; each start tags the images it replaces for rollback. The logic shared with `/run-tools` lives in `scripts/docker_stacks.py`; `/run-tools` behaves as before.

#### After updating

- `aiwp update` adds `custom/my-docker/README.md` and, when missing, the line `my-docker/*/data/` to `custom/.gitignore`, both uncommitted: review and commit them in `custom/`. Containers of yours that live in another folder (a shared Postgres, Redis...) can move there as a stack, by the rules of that README.

### Execution record, usage log and reports: fixes and adjustments (patch)

#### Changed

- The end of every operation (session name, report, flow probe, footer) is one rule, `rules/operation-end.md`, that the
  skills point at.

### Execution record, usage log and reports (minor)

#### Added

- `scripts/run-record.py`: the execution record of a work branch (`init`, `run`, `show`, `last`): the identity of the branch in `.work-branch-hash` of the clone, never committed, and each command run for it, with its log, its result, its time and the commit it ran on, under `.work/logs/<id>/`, written by the script, so a result is read from the record instead of being produced by running again.
- `scripts/performance/request-time.py`: where the time of a request goes, per request session and in total (the main model, the subagents, the proofs, git, reading), and the proof runs repeated with nothing changed, read from the transcripts; only aggregates leave it, never a prompt, a file or a command text (`scripts/performance/README.md`).
- The usage log, off by default (`python3 -I -B scripts/usage-log.py on|off|status`): one JSON line per session event in
  `logs/usage/<day>.jsonl`, metadata only, kept 30 days, never leaving the machine; `on --otel [<endpoint>]` also sends
  Claude Code's OpenTelemetry to a receiver on this machine, with prompts and tool content kept off.
- The footer of every skill that changes state, from the execution record (`scripts/run-record.py footer`), the
  telemetry of the operation right below its closing board, in the person's language (`--language`), in three titled
  blocks a person reads: each test in words with its result, attempts and time; each subagent with model, effort, task,
  time, rounds and the time spent correcting; each script with how many times it ran and its time; and the work's time,
  in tests, in subagents and in correction. It names only the records in its scope, and `--work` repeats (a fix and its
  ways down). A subagent is recorded at its launch with its task and an id (`run-record.py agent --task --id`), at each
  resume (`--round`) and at each report (`agent-end`), and its runs carry `CAW_AGENT_ID`;
  `aiwp-cmds.sh run` takes `--level 1|2|3|4|production` and `--class`. With the usage log on, an operation entry in
  `logs/usage/operations.jsonl` (`scripts/operation-report.py`).
- `/bug-report <what happened> | --gather <since> [<until>]`: a report of a problem in `custom/bug-reports/`, secrets
  and your core terms removed, for you to send; `--gather` puts a period's reports in one document by severity.
- The flow probe of the skills that move requests and plans (`scripts/flow-probe.py`): after each move it checks the
  index, the status, the file, the history, the remote and the commit, and shows one board line per item.

### Bytecode cache of the hooks (patch)

#### Added

- The hooks keep their Python bytecode in `.work/cache/python/` of the workspace (`scripts/run-cached.py`): every Python hook of `rules/agents/settings.json`, `guard-bash.sh`, `guard-write.sh` and the check of the git facade run their script through it. The first call compiles and writes the bytecode, the later ones read it, and a changed source is compiled again; the script a hook runs is cached too, which Python never does for a file it runs directly (`guard-bash.py`). A cache that is missing, read-only, stale or corrupt changes no decision: what cannot be read as bytecode is compiled from the source, and with no `.work/` folder nothing is cached.

#### Changed

- `guard-bash`, `guard-write.sh`, the flow guard and the `deny` rules (`Edit(/.work/cache/**)`) refuse a session's write, move, deletion or link of `.work/cache/`, of the root or any folder of that name, where the hooks keep the bytecode they run; reading it is free. The hard rule on passing the flow's locks names it (`rules/security.md`).
- `aiwp update`, `rollback` and `repair` empty `.work/cache/python/`: they change the core the bytecode was compiled from, and the next hook writes it again; a folder that cannot be emptied is a warning, never a failure.

#### After updating

- The bytecode cache needs nothing from you: the hooks arrive through `run-cached.py` at the next session start (`setup-claude.sh`), the first hook call writes `.work/cache/python/`, and `aiwp update` empties it.

### Requests index: fixes and adjustments (patch)

#### Fixed

- A merge of `custom/` was blocked by the step records of a request running in another session; `/request` now commits
  each step record at once.
- `/promote qa` and `/promote main` moved no request since the index went to a temporary copy with the wrong name.

### Requests index (minor)

#### Added

- `bash scripts/aiwp-cmds.sh index status [--doing | --open | --done | --archive <days>] [--json]`: one command builds each view of `/new-request --status`, the same output for the same index, byte for byte, as Markdown or as one JSON document with `version`. Every view starts with a line naming the branch of the index with its short sha and that of its remote branch as git holds it (no fetch), and the legend of a traffic light per row (🔵 in progress, 🔴 high, 🟡 medium, 🟢 low, ⚪ no criticality), and ends with the count of the other statuses. `--status` and `--open` show the pending panel: per project, a table of the requests in progress and the eligible ones in the order of `next`, then one of the blocked requests with why and the plans with no request yet, each with its order, criticality, path and summary, then the next request to run (`/request <name>`, in a new session) and the plan to turn into one (`/new-request <plan>`); `--doing`, `--done` and `--archive <days>` show one table per status with a detail column. The labels and texts follow the `language` of `.claude/settings.local.json` (English, Portuguese or Spanish); the statuses, summaries, names and paths stay as the index holds them. `/new-request --status` runs it once and shows its output as it came, outside a code block so the tables render, instead of the model assembling the view from many index queries; a request in `doing` reads `<name> in progress: <work>, <current step>` (or `no open work`), never with a command to run. Nothing to do after updating.
- Requests and plans of `custom/` are indexed (`rules/index.md`): `requests/`, `plans/` and `archive/` each hold an `index.json` with what exists, where it is, its status and its fields (focus, criticality, priority, order, dependencies, the model and effort of each step, its history with times), checked against `scripts/index.schema.json`. Each status is a folder (`requests/to-do/`, `doing/`, `dev/`, `qa/`, `main/`; `plans/planning/`, `promoted/`; `archive/`), and every move goes through `scripts/index.py` (`bash scripts/aiwp-cmds.sh index list|next|find|show|progress|eligible|move|set|check`), never by hand. Skills and hooks ask the index instead of listing folders or reading tables.
- `scripts/request-format.py` (read only) names what a pending request still lacks of the format of the index (`rules/request-writing.md` "Request format" and "Index"): the session and security lines, no project, state or size line, the short form of an adjustment, the step headings with the same steps in the index, `Depends on`, and the index fields.
- `index.json` merges by a git merge driver of its own (`aiwp-index`, configured by `setup-claude.sh` in `custom/` and by `open` in every clone): two works that changed the index merge field by field, a field changed two ways stops the merge naming it, and a clone with no driver is refused before merging.
- `/request --status`, `--drop <name> --reason <text> [--by <name>]` and `/archive`; `/new-request --status` with its views (`--doing`, `--open`, `--done`, `--archive <days>`); `/new-request` writes each step with its model and effort in the index, and `/request` resumes at the first step not done.
- `/new-request --status` prints the pending panel straight from `index status`, already in its final form: per subject
  group of an optional `custom/groups.json` (with none, per project as before), the tables **Requests** (the running
  ones, then the free ones by round, criticality, priority and dependency) and **Blocked and pending without a
  request**, each row with its traffic light, an inferred criticality marked `*` (`—` for backlog), a running request as
  `<name> running: session <session>, step <step>, branch <branch>`, and a summary ending with what it depends on, what
  is left to decide and by whom, or `no request`; then **With you** and **Dead sessions** (the resume and close
  commands, never run), each saying none in the word that agrees with it in Portuguese and Spanish (`nenhuma sessão`,
  `ninguna sesión`), and **Next to run**, the request `index next` gives across every group, whatever subject group it
  sits in (`index next` orders by the same round, criticality, priority and dependency as the panel); only the active
  items, with no count of the other statuses. Plans and requests take two index fields, `subject` (a group id, checked)
  and `criticalityInferred`, which `/new-request` and `/draft-prompt` write; `index find` matches the subject too.

#### Changed

- The request lifecycle moves through the index: `open --request` takes a request to `doing/`, `/merge` to `dev/` with the sha of each repository it merged, `/promote qa` to `qa/` and `/promote main` to `main/` the requests whose every sha the promoted commit holds, inside the commit the promotion already makes; `close --discard` puts it back in `to-do/`. Every write of `custom/` is a compare and swap, and a write of two indexes writes the archive first and puts back what it wrote when a later one is refused.
- A new `custom/` starts on `main` whatever git's default branch, so `open ... custom` works on a fresh installation.

#### After updating

- The pending panel groups by subject once you write `custom/groups.json` (a list of `id` and `title` per `en`, `pt`,
  `es`) and give each active plan and request its `subject` (`bash scripts/aiwp-cmds.sh index set <name> subject=<id>`).

### Tests and proofs (minor)

#### Changed

- Tests by levels (`rules/quality.md` "Test levels"): the test of the difference per step, the matrix once at the end,
  the integration on the published candidate of `/promote qa` (its review included; a defect goes to `/bugfix qa`), and
  production; the smallest slice first, the stop at the first failure and at 15 minutes. `/promote qa` builds before
  the push and tests the published candidate.
- Environment limits (`rules/quality.md` "Environment limits"): a case the machine cannot run is recorded in the
  project with the version it failed on, and skipped with that reason until the version changes.
- The circuit breaker replaces the effort ladder (`rules/models.md`): two rounds on the same failure, then isolate it,
  work on another front or ask you; a higher effort only by your choice. Subagent briefs carry their rules and
  requirements as text (`rules/models.md` "Brief").
- What a work session tests (`rules/quality.md` "Tests", `rules/review.md`, the `developer` profile): it compiles; the unit tests of what is new, what changed and what calls it, with coverage where a unit test is possible; what it did works and nothing that worked before was lost or broken; nothing changed beyond the request and your decisions, and the scope did not grow; no hypothetical, extremely rare error chased. No full suite closes a wave: the suite of the difference runs at `/merge`, with the review. `/promote qa` proves the difference from `developer` to `qa` once; the only full proof is `/promote main`'s.
- A change is tested in the request that makes it (`rules/quality.md` "Tests", `rules/request-writing.md`, `/new-request`, `/request`): each step runs the tests of what it changes and no other suite, and those tests stay as the tool of the next change to the same thing; running `/merge`, `/promote` or `/bugfix` is use, not development, and never runs a suite of something it does not change. What refuses is a guard or a deterministic validation, never a test run again.
- `rules/git.md` "Testing git" and `rules/scripts.md`: a request that validates git, the flow or its rules does it in one temporary repository opened once, with return points by git's own commands, never a new repository per test; tests that build repositories belong to the maintenance of the workspace, and a script never tests itself at each call.

### Questions and messages (minor)

#### Added

- Every question Claude asks you with `AskUserQuestion` follows one decision format: Problem identified, Example (a real case: data, a file, a command, a value), Alternatives (at least two, each followed by its Result), Recommendation and Decision (ending in `?`), at most one line of context before them, the titles in English, Portuguese or Spanish and the text in your language; the first option is the recommended one, labeled `(Recommended)`, and the Recommendation starts with its name. The hook `scripts/ask-question-format.py` gives Claude the template at the session start (startup, resume, clear, compact, fork), a short reminder at each prompt, and refuses a question out of the format with the reason and the template, so Claude writes it again. The boxes of the `assisted` mode, the checkbox selections of `/run-tools` (header `Tools`) and `/import-workspace` (header `Round`) and the link question of `/import-workspace` (header `Link`) pass as they are. Any error of the hook lets the question through. It is registered only in the workspace's `.claude/settings.json`, never in `~/.claude`; when it is also installed at another scope, each moment acts once per session. `rules/security.md` says such a gate on the form of Claude's questions is no validator: it refuses nothing you asked.

#### Changed

- A message you send while a session works is answered first (`rules/rules.md`).

#### After updating

- The question format: the hook's three entries arrive by themselves at the next session start (`setup-claude.sh`).

### Session names (minor)

#### Added

- Session names that follow the life of a request: a new session is named `ai-workspace-NN` at once (after `/clear`, at its first prompt; `resume` and `compact` keep the name); `/request` names it `rq-<words>` from the request's new line `**Session:** rq-<a>-<b> | rq-<c>-<d>` (written by `/new-request`; without it, the first words of the file name), the first suggestion no open session holds, else the second, else Claude asks you for a new name; its closing board renames it `rq-done-<words>`, `/merge` into `developer` `rq-closed-<words>` (the words of the request that enters), `/promote qa|main [<project>]` `ai-workspace-release-<project>` while it runs (no project: `ai-workspace-release-qa` or `-main`) and `ai-workspace-closed-release-<project>` at its end, and `/bugfix` `fix-<words>`, `fix-done-<words>`, `fix-closed-<words>`. A name another open Claude Code session of the machine holds is never given, whatever folder it was opened in (another workspace included); `/bugfix` gives `fix-done-<words>` right before its publication; an end name held by a finished session still open first asks you to close it, or to take the suffix `02`. `/rename-workspace <text>` names the session `rq-<text>` (lowercase, no accents, words joined by hyphens; `-02`, `-03`... when taken), opens nothing, and offers a branch of the same name. Claude Code's `/rename` stays yours: the next rename of the workspace applies over it. `session-title.py` also runs at the session start; `scripts/session-rename.py` records the rename the skills ask for, allowed with no prompt, and the skill then launches a background subagent (Haiku, effort low, "Rename trigger, just say Ok") whose end fires the hook: the new name shows in a few seconds, with no message from you. Replaces the `<project>-<n>` names of `/request`.
- A session that writes a plan or a request is named after it: the first save of `/draft-prompt` names it
  `plan-<words>` and that of `/new-request` `new-rq-<words>`, the words of the slug of the file saved (a date in front
  left out; from a plan of the same session, `plan-` becomes `new-rq-`); `/merge` of their clone, in the session that
  wrote there, gives `plan-closed-<words>` or `new-rq-closed-<words>`. Typing either command still names nothing.
  `scripts/session-rename.py text` takes `--kind plan` and `--kind new-rq`, and `done` refuses those two kinds
  (exit 1).

#### After updating

- Session names: the hook's new `SessionStart` entry and the allow rule of `scripts/session-rename.py` arrive by themselves at the next session start (`setup-claude.sh`). A session open during the update gets a numbered name at its next prompt; a request written before has no `**Session:**` line, so its words come from its file name.

### Profiles and QA (minor)

#### Added

- Profiles: every run works in exactly one profile, which defines behavior and never the model: `developer` (implements and tests its own work, with an AC → test trace and a refactor mode; was `implementer`), `architect` (designs and writes the business rules and criteria of a loose request; proposes, never imposes), `qa` (tests with no context of the work, from the request's rules and criteria; never edits; was `test-engineer`) and `reviewer`. `/profile <name> <task>` runs one task in one profile, with `/profile-dev`, `/profile-architect`, `/profile-qa` and `/profile-reviewer` as shortcuts. Another profile is only a subagent with a brief that carries none of the caller's context. `/new-request` runs as the architect and the request template gains a Profile column per step; `/request` runs as the developer and follows it.
- The developer's effort ladder (`rules/models.md`): it starts at the effort in effect; after two failed fixes of the same item a developer subagent at `high`; after two more it asks you for `xhigh`; after two more with `xhigh` it stops with a `## Stopped` section; never `max`. Each attempt must change approach. `scripts/attempts.py` keeps the count per item in `tmp/work/<work>/attempts.json`, across sessions (`record`, `next`, `grant`, `show`, which prints it as a table for `## Stopped`): only code failures count, never an infrastructure one, and `next` prints the step (exit 3 is the stop). `aiwp-cmds.sh close` deletes the counter with the work folder.
- The qa at `/merge`: when the range changes code with business rules or their tests, a `qa` subagent reads whether the tests protect each changed rule (no mutation), before the review; at `/promote main`, mutation testing on the most important rules of the production's difference only, and Bruno, Sonar and screens when the project has them (`rules/quality.md` "QA"). The reviewer may call the qa, developer or architect in subagents of its own; the developer answers each BLOCKER with a fix or a dispute that goes to you. A finding is weighed by its probability, impact, evidence and the real conditions of use.
- `scripts/qa-copy.py`: a disposable copy of a work clone in `tmp/qa/` for mutation testing, with no remote, hooks off and git transports never, the paths of its virtualenvs and conda envs pointed at the copy and no `__pycache__`; `scope` gives each mutation tool only the changed code (Stryker lines, mutmut the changed functions and methods, PIT the changed classes with their unchanged methods excluded, Stryker.NET, Gremlins, cargo-mutants), also for a tool run from a monorepo's subfolder (`--path`), and no eligible change in the difference makes mutation N/A while a run with no mutant is a warning; `snapshot` and `verify` prove the clone did not change; `remove` deletes the copy.
- `scripts/sonar.sh check`: the Linux limits and memory SonarQube needs (`vm.max_map_count`, `fs.file-max`, the containers' `nofile` and `nproc`, 4 GiB available), with the commands for you to run; it never changes the machine, and `up` runs it first (exit 4).
- Screen checks run only on a browser of this computer: with several Chrome browsers connected, the agent confirms the one in use is local, asks you which one when it is not, and never takes a page that does not load there for a defect.

#### After updating

- The core agents `implementer` and `test-engineer` are now `developer` and `qa`: `aiwp update` renames them in an `exclude` of `custom/rules-config.json` (not committed: commit `custom/` yourself), warns when an own agent of `custom/my-rules/agents/` takes one of the new names, and never touches it. Rename any of your own texts that call them.

### Docker network guard (minor)

#### Added

- A Docker network never takes an address of a network the machine uses. A task copy's network once took the home router's address after a laptop changed Wi-Fi: Docker's default address pools include `192.168.0.0/16`, and Docker checks for an overlap only when it creates a network. Now:
  - The installer requires a Docker engine: with none answering it offers to install one (the default: Colima through Homebrew on macOS, Docker CE through get.docker.com with `sudo` on Linux and WSL) or to go on without Docker. It then sets Docker's default address pools to `10.213.0.0/16` in `/24` blocks, or the next range of a short list when that one collides, the last being `192.168.255.0/24` in `/28` blocks for a machine whose VPN takes all of `10.0.0.0/8`; a pool already set outside `192.168.0.0/16` (or inside `192.168.255.0/24`) that collides with nothing is kept. It asks before restarting Docker.
  - `scripts/docker-network.py check` names each conflict: pools not set or inside `192.168.0.0/16`, or a Docker network or pool that overlaps the machine's networks, addresses, gateway or DNS servers (Docker's own bridges left out). A `SessionStart` hook runs it at every session start, and the `aiwp` opening runs it before Claude starts: on a conflict the box "DOCKER NETWORK CONFLICT" shows in the terminal, in your language (English, Portuguese or Spanish), even with no AI service, and the first reply asks 1. Fix or 2. Go on without fixing.
  - `aiwp network` runs the check, `aiwp network --fix` the fix, in a terminal or in a session; `--fix --yes` restarts Docker without asking, once you agreed. The fix removes the conflicting networks of the task copies, names a conflicting network of another project with the command to remove it, and moves Docker's pools (Docker Engine, rootless, Colima or Docker Desktop), asking before the restart; when it needs the administrator password the session runs nothing and shows the command to run in a terminal outside Claude Code.
  - Every publication to Docker runs the check first: `aiwp-cmds.sh up`, `deploy` and `rollback`, `/run-tools` and `sonar.sh up`. On a conflict it stops with the box "DOCKER PUBLISHING BLOCKED" (exit 3) and nothing is created: 1. Fix, then publish; 2. Run without Docker, for a task copy and the final stack, or do not publish now, for the tools, Sonar and `rollback`. After `up`, `deploy` and `rollback` the check runs again, and a network of that group that collides goes down at once. The workspace's own containers (validations, the gate, gitleaks, the Sonar scanner) run as always.
  - `aiwp-cmds.sh playground <work>/<clone>` (or `<repo>` for the final stack) runs the project without Docker in `tmp/playground/`: portable runtimes (Node, Python, Java with Maven or the project's wrapper, Go, static sites) and services (PostgreSQL, MariaDB, MongoDB) downloaded from their official sources, each checked against its published checksum and, where the source signs it (Node.js, Go, Temurin, Maven, MariaDB, MongoDB), its OpenPGP signature by the source's pinned keys (it needs `gpg`), and run from that folder; nothing is installed on the machine. Every app is told to listen on 127.0.0.1, and one that listens on any other address is stopped at once. A service with no portable build (redis, mysql...) is left out and named. `--stop`, `--status` and `--destroy`; `close` and `/merge` destroy it like a copy.
  - Two hard rules in `rules/security.md`, enforced by `guard-bash`: publishing to Docker or creating a Docker network while the check fails, and the agent changing the machine's network (interfaces, routes, firewall, DNS, the network service, and Docker's network configuration outside the fix). Deny rules also keep the agent's editor off Docker's `daemon.json` and Colima's `colima.yaml`. Commands that control the Docker engine (`systemctl` or `service` of docker and containerd, `colima`, `dockerd`) are not denied: the check is about the network.

#### After updating

- Docker's address pools: run `aiwp network` in a terminal; on a conflict, `aiwp network --fix` (it asks for your administrator password when Docker's configuration is under `/etc/docker/`). With no Docker installed, run the installer again to install it.

### Plans and request writing (minor)

#### Added

- `/draft-prompt [screen] [text | file]` organizes a loose text (a dictated message, a transcript, notes typed in a hurry) into a plan in your language: fillers and repetitions out, a self-correction keeps its last version, points grouped by subject, names and paths verbatim, nothing added; three sections (context, instructions, and a final guidance that asks the next agent to evaluate, ask, research with generic terms and propose improvements, then lists the gaps as questions). It saves it in `custom/plans/`, committed and pushed there, with a criticality (`high`, `medium`, `low`) and a row in "Pending, by priority" of `custom/plans/README.md`, and shows a short summary with its place in that order; `screen` only prints the plan, ready to copy. A clear request of a line or two goes straight to `/new-request`, and a text too vague to organize gets its questions first. The rules of organizing live in the section "Organize" of `rules/request-writing.md`.
- `/new-request` takes a loose text, organized first by the same rules with no plan saved, or a plan of `/draft-prompt`: then it evaluates the plan, researches it with generic terms and proposes numbered improvements (`I-1`, `I-2`...), each one in the request only if you accept it by its number, and at delivery the plan's status line names the request and its row leaves "Pending, by priority". It shows a summary instead of the whole request (the file, the size, the objective, a line per business rule, what the criteria cover, every assumed decision, the improvements, the open questions, the authorizations, the steps with their effort); the whole request only when you ask for it. `rules/request-writing.md` calls the request a request: "prompt" now names only what `/draft-prompt` writes.

#### Changed

- `/draft-prompt` and `/new-request` no longer commit or push in the checkout of `custom/`: before their first write they open a work clone of `custom/` (`aiwp-cmds.sh open <work> custom --branch docs/<slug>`), or reuse the one of the conversation (a `/new-request` from a draft plan works on the draft's branch), write and commit there by path, and the plan or request reaches `custom/` only through `/merge`. `/new-request`'s summary ends with `/merge`, then `/request <file>.md`; `/draft-prompt`'s with `/new-request` on the same branch, or `/merge` for the plan alone. `/merge` of such a clone (only `plans/` and `requests/` changed) runs with `--docs-only`, with no qa, no CHANGELOG entry and no request moved; `/request` says a request still in a clone is not merged yet.

#### After updating

- A plan or a request of `/draft-prompt` or `/new-request` now waits on its work branch: type `/merge` to bring it into `custom/`, then `/request <file>.md`.

### Installer and installation version: fixes and adjustments (patch)

#### Changed

- The installer and `aiwp new` refuse a folder that is not empty with a highlighted block (bold red on a terminal): the folder, the entries found in it (ten, then how many more) and what to do, including the folders containers of an older installation bring back after a Docker restart, instead of one line that told you to move your projects.

### Installer and installation version (minor)

#### Added

- `install.sh --developer` installs the unreleased product: it checks out the newest commit of the branch `developer` instead of the newest release tag (it wins over `AIWP_REF`), alone or with the workspace folder, in either order, also under `curl ... | bash -s -- --developer <folder>`; an installer older than 0.2.0 does not know the option, so take the installer itself from `developer` (`.../developer/install.sh`) to test before the release. It says the installation is not a release: `aiwp update` moves it only to a release newer than its `workspace/VERSION`, never to a newer commit of `developer`; run the installer with `--developer` again to follow `developer`, or without it to go back to the newest release. `install.sh <folder> --help` now prints the help instead of a usage error.
- The exact version of an installation, in `aiwp list`, `update` and `version`, at install (`checked out: <ref>
  (<exact>)`) and at the session start (`Workspace version: <exact>.`): a release or candidate tag as it is; from
  `developer` or another ref, the newest tag reachable, the commits after it and the commit (`0.2.0-rc.1+12.9cca36d`).
  `bash scripts/aiwp.sh version --exact` prints only the version; the manifest records `exact` and `ref`.

### Assisted mode (minor)

#### Added

- The `assisted` mode of `/pilot`, the default of a new workspace: Claude runs every check as in `auto`, and at the moments a newcomer gets the flow wrong (the first reply of a session, a new task in a long session, a commit or push on `developer`, `qa` or `main`, a change straight in `projects/`, a large or vague request, a change to the core, a secret in the conversation, a refusal of a hook or the gate, the closing board) it first asks, with a short box (`ASSISTED · <group> · <title>`: What, Why, How) shown next to the options: Continue, Don't show this again (that group, until the session ends) or, where there is one, the better way. The boxes only explain: nothing is allowed or refused differently, and a subagent never shows one (`rules/assisted.md`, read only in this mode). `/pilot auto` makes `auto` your default and the boxes stop; `/pilot assisted` brings them back; `/pilot manual` stays a choice of one session. The default lives in `.claude/pilot-mode` of the workspace, never in the shared custom layer (`scripts/pilot-mode.sh`, whose three commands `setup-claude.sh` allows); the session start names the mode in one line, again after `/clear` and a compaction (`release-notice.sh`, whose entry now also runs on `clear` and `compact`). With `/pilot` turned off in `custom/rules-config.json`, every session is in `auto`. `aiwp rollback` to a version without the mode keeps `assisted` for a workspace that never chose, so the next update does not turn it to `auto`.

#### After updating

- The `assisted` mode: a workspace that already has a project or a prompt log is updated to `auto`, so you see no boxes; run `/pilot assisted` to try them. A workspace with neither starts in `assisted`.

### Import of an older workspace: fixes and adjustments (patch)

#### Changed

- `aiwp-cmds.sh bring` only reads its source folder (no optional lock; its fsmonitor, filters and signature checks never run), accepts an empty folder at the destination (the checkout of a parent repo that tracks the new one as a gitlink), and from a folder with missing objects brings every complete branch and tag, naming the others, instead of failing.

### Import of an older workspace (minor)

#### Added

- `/import-workspace <folder>` brings the work of an older workspace of yours, never changing it and never running anything of it, and never its rules; it loses nothing and never shows a secret. Every folder is accounted for: `scripts/workspace-import.py` finds code by its files (manifests, a `Dockerfile` or compose file, the extensions of code such as `.py`, `.tf`, `.sh`), a project made of parts is one candidate, a folder of documents only is judged from its tree (nothing opened), and the plan puts every top folder in one bucket (brought, the older workspace's own, scratch, left behind with the reason). The candidates go through three rounds of checkboxes, POCs, then tools, then projects; what no round takes is left behind, and after the plan you adjust it in your own words ("X is a tool", "leave Y", another name) before you confirm. What is taken is copied whole, as it is: a repository with its `.git` (every branch, tag and stash), its uncommitted, untracked and ignored files, its worktrees and work clones, into `projects/<name>` (worktrees and work clones under `projects/.imported/`); a folder with no repository of its own, with every repository and worktree inside it, becomes a local repository in `projects/<name>` with its history split from the older workspace's repository, or goes to `custom/pocs/<name>` or `custom/tools/<name>` with its history added under it. In a copy, the git hooks and every setting that runs a command (`core.fsmonitor`, filters, `core.sshCommand`...) are disabled and named, a submodule's, a bare repository's and a nested repository's too, and the copy stands alone (an `alternates` resolved; a separate git folder made the copy's own); every link stays a link: pointed at its copy when what it names is copied, else asked, one question per place (bring it into the workspace, the recommendation; keep it; remove it), each one listed in the plan and the pending-work request with its target before and after, and no write of the import ever follows a link out of the workspace; a remote that is a local path is kept and named; a last check fails the step when anything of a copy could still run or reach the older workspace. Only what gitleaks finds safe is committed: a `.env`, a key, an ignored file, a build folder or a flagged file stays in the working tree, uncommitted, in `.git/info/exclude` (of every repository of a copy), and the plan names it before `apply`; one a repository already tracked stays tracked and is named; no value is printed. A history with gitleaks findings comes whole into a local project (named in its pending-work request), and onto local refs `refs/imports/...` in `custom/`, which no branch push carries. One pending-work request per project says what came to review (uncommitted changes, stashes, worktrees, unpushed branches, disabled settings, findings), and the backlog becomes requests in state `idea` with their text unchanged, about any project, POC or tool taken. The state is kept in `custom/migrations/import-<date>.json`; Claude only answers what needs judgement, you confirm the plan before `apply`, which resumes after a failure. It handles a workspace moved to another folder and a copy with missing objects (named). The import commits `custom/` and pushes nothing.
- `aiwp-cmds.sh bring-branch <folder> <repo> <ref> <branch>` fetches one commit of a worktree or work clone outside the workspace into a project as a new local branch, never touching either checkout and never pushing; it also takes the own git folder of a moved worktree, and refuses a ref with a missing object.

### Single-agent mode (minor)

#### Added

- `aiwp update` removes a link `~/.local/bin/single-claude` that points at the updated workspace's `scripts/single-claude.sh`, gone with the single-agent mode, and says so; nothing else in `~/.local/bin` is touched.

#### Removed

- The single-agent mode: `single-claude` (`scripts/single-claude.sh`), `scripts/single-agent.sh`, its `/single-agent` command and plugin, `docs/single-agent.md`, and the deny rule on `SINGLE-AGENT.md` that guarded its instructions. Working alone with one agent on a target is now how the workspace works by default. **Breaking:** the `single-claude` command no longer exists.

#### After updating

- A link `~/.local/bin/single-claude` you made for the single-agent mode is removed by `aiwp update`; a copy or a link elsewhere is yours to delete.

### Languages (minor)

#### Added

- Requests and documents Claude writes to a file are saved in English, and plans (`custom/plans/`) in your language. Whatever Claude shows you is in your language, whatever its source (a plan, a request, a document, a rule, a summary, a board); code and configuration are shown exactly as they are, comments and docstrings shown for reading in your language, and a block to copy into a file, a diff, a patch or a command's output verbatim, explained around it.
- Your preferred language of communication: `aiwp new` asks it once on the terminal, right after the custom layer, by its English name (`portuguese`, `spanish`: English letters, spaces, hyphens and parentheses, at most 40; anything else is asked again), and writes it as the Claude Code setting `language` in `.claude/settings.local.json` of the workspace, keeping that file's other keys. Claude replies in it in every session, even when it runs a request file written in English; with none set (an empty answer, an install with no terminal), in the language you write in. `aiwp update` and `setup-claude.sh` never ask it and never change that file.

#### After updating

- Your preferred language: an existing workspace is not asked. Add `"language": "<its English name>"` (for example `"portuguese"`) to its `.claude/settings.local.json` to have Claude reply in it; change that key to switch.

### Hard rules and warnings (minor)

#### Added

- Hard rules and warnings (`rules/security.md`, decision record 0005): the hooks, the gate and the reviews refuse only a closed list (a secret committed, pushed or read; published history rewritten or a remote repository deleted; a git write in `projects/` or any write in the core outside the gate, Terraform outside `apply`; a merge without your order; a database or Grafana's data deleted without your confirmation; an irreversible change nobody asked for). Everything else is a warning, gathered and shown once, numbered (`W-1`, `W-2`...), each with what was seen, why it may be a problem, its risk (`HIGH`: it can reach the public or production, or lose data; `MEDIUM`: rework or a broken flow later; `LOW`: hygiene or quality) and a suggestion: in a warnings board that ends a wave before its closing board, and in `/merge` before it merges; both wait until you answer `fix`, `request` or `accept` for each, and the closing board's `Warnings:` line and the request's Execution block record your decisions. Also when `/new-request` writes a request, which records what you keep as "Authorizations" so no hook, check or review asks or reports it again.

#### Changed

- The gate's phase 1 refuses only failing tests, secrets (gitleaks and, moved from `vuln`, trivy's secret scanner), env files in the commits, checks that change tracked files, the scope rules of a normalization and the merge lock of the git flow; any other failing check of `validate.sh` (lint, `vuln`, `iac`, coverage, terraform...) is a warning in the "Warnings" section of the audit file, listed by `/merge`. `guard-bash` no longer asks before `aiwp-cmds.sh deploy`, `checkpoint`, `developer --create`, `qa --create` and `gate --untested`: it prints a warning and your permission mode decides. A line it refuses with "Run it alone" shows the warnings of its other commands with the refusal, as a question does (a `deploy` beside a `checkpoint`, for example).
- A warning is only what really needs you (`rules/security.md` "Warnings", now its one definition): something the session cannot resolve on its own, something that would break a hard rule, or a request that, as asked, breaks a flow of the workspace. The obvious consequence of what you asked (a new `index.json` field the validator does not know yet), what you asked or already answered, a rare or hypothetical case and a gap a protection already covers are no longer warned about or asked; a small defect within the scope is fixed by the session and named in `Done`, and the qa and the reviewer report it under a new `FIXES` list apart from their warnings. Each warning names its case instead of a `HIGH`, `MEDIUM` or `LOW` risk. No warning is the normal result: no warnings board, and the closing board says `Warnings: none`. Before any question the session reads your request and your answers again. Nothing to do after updating.

### Work in clones and the merge: fixes and adjustments (patch)

#### Fixed

- The `Stop` hook asked every session about the commits not on the remote of any clone; it asks only the session that
  owns the clone, and an unowned clone is a warning.

### Work in clones and the merge (minor)

#### Added

- Work in a clone with no question: `guard-bash` approves a command line that stays in one clone of `tmp/work/` (its paths included) and reaches no remote system, and `setup-claude.sh` writes allow rules for edits of `tmp/work/` and the border commands of `aiwp-cmds.sh` (`open`, `status`, `push`, `up`, `down`) into `.claude/settings.json`. Leaving the clone falls back to your permission mode. A line it would ask about that holds other commands is refused with "Run it alone", so a question shows only what it approves (decision record 0004).
- A Docker copy per task: `aiwp-cmds.sh up <work>/<clone>` publishes the task's stack in its own compose group `agent_<MMDD>-<slug>` (`--<clone>` for a second clone), with its own images, on random free ports in 61000-65535 (printed, and passed as `AGENT_PORT_*` variables), never touching your stack. Its networks are internal with an isolated gateway, so a container that publishes no port reaches neither the host nor the outside; `up` refuses what its isolation needs (host networking, a Docker socket, a bind outside the clone, external networks or volumes...), naming each; a service with privileges, capabilities, devices or another key off its safe list starts with a warning, and `exec` into it follows your permission mode instead of being approved by the hook. `down` stops it; `status` lists the groups with their ports; the group is destroyed by its label at `/merge` into `developer` and at `close`. Inside the group Claude works with no question: `down -v`, `logs`, and `exec` into a container whose isolation `docker inspect` confirms.
- `/docker-deploy [developer|main]`, which only you run: updates the final stack of a project from that branch (`main` from a temporary checkout whose binds map to the project's own data), tags the replaced images for `rollback`, and never deletes a volume (`aiwp-cmds.sh deploy`, which `guard-bash` flags with a warning).
- The merge only on your order: `/merge` cannot be invoked by Claude; the `UserPromptSubmit` hook records each `/merge` you type (valid for 12 hours; `/merge` takes no parameter, and one typed with an argument is no order), and `gate --merge` refuses without one. A task ends with its tests passing, its copy published, and a closing board with the copy's addresses, one test item per acceptance criterion and the two ways out: `/merge` when approved, `close --discard` when not.
- The return review: after the fixes of a review's findings, one review focused on them (effort `high`) and one light on the whole range for regressions (effort `medium`), in parallel; a class of finding that comes back changes the approach of the fix, and a third round with a BLOCKER open stops and asks you.
- `rules/quality.md` strongly recommends a test seed to a project with a database, and `/normalize-projects` reports its absence.

#### Changed

- The merge review asks three questions at every merge: what was asked against what was done, what went beyond the request, what existed and was lost. Into `developer` it reads only the difference that enters, with effort `medium`; a `/bugfix` its fix against its destination, with effort `high`; `/promote main` everything since the last final tag, with effort `high` (`/promote qa` runs none: what it promotes was reviewed at its merges); a changed script is reviewed by its difference. It is the only independent review of a request (none runs during its waves), its brief carries what you authorized, and it reports BLOCKER only for a hard rule, a correctness defect, a change outside the request, a risk a mistake reaches or a proof the request requires now; the rest is a WARNING that never stops the merge.
- `rules/git.md` "Waves" no longer sends a part through the gate on its own; `/request` and `/normalize-projects` end by offering `/merge` for you to type.
- `guard-bash` asks before deleting, moving or emptying Grafana's data (`tools/observability/.data`), and refuses changes to the session variables and to the `/merge` records.

#### After updating

- A task's Docker copy needs Docker Engine 28 or later; with an older one `aiwp-cmds.sh up <work>/<clone>` refuses with the reason.
- `aiwp-cmds.sh up <repo>` for your final stack is refused: use `/docker-deploy` (`aiwp-cmds.sh deploy <repo> [developer|main]`); `rollback <repo>` still returns to the previous images.
- The allow rules of the clone arrive by themselves at the next session start (`setup-claude.sh`).

### Configurable rules (minor)

#### Added

- Configurable rules: `custom/rules-config.json` turns core rules, skills and agents off (`core.<kind>.exclude`) and replaces a core rule with your own (`replace`); `custom/my-rules/` holds your own rules, skills (`skills/<name>/`) and agents (`agents/<name>.md`), each reaching the session as `custom-<name>`. The mandatory core, declared in `rules/manifest.json` (`AGENTS.md`, `rules.md`, `git.md`, `security.md`, the hooks, the deny rules, `/merge`, `/commit`, `/request`, the agents `reviewer` and `verifier`, `aiwp-cmds.sh`, `aiwp-gate.sh`, `setup-claude.sh`), always loads: a configuration that names it is ignored with a warning at the session start, and so is anything else wrong with it, never stopping a session. A rule turned off also leaves the instructions: the session reads a generated `.claude/AGENTS.md`, without it. Your own skills and agents keep only a closed list of front matter keys: no hooks, permission mode, tool grant or a model the subagent guard refuses. `scripts/rules-config.py` does the work for `setup-claude.sh` (decision record 0003).
- `/rules`: shows the rules, skills and agents a session loads and where each comes from, with the warnings; `exclude`, `include`, `replace <rule>` (copies the core rule as a starting point) and `add <subject>` change them, rebuild `.claude/` and commit in `custom/`; `lessons` proposes own rules from the lessons of `custom/docs/lessons.md` tagged `[grave]` or recurring, never `[rare]`.

#### Changed

- Your own rules move from `custom/rules/` to `custom/my-rules/`; `CLAUDE.md` imports the generated `.claude/AGENTS.md` instead of `AGENTS.md`.

#### After updating

- Your own rules: `git -C custom mv rules my-rules`, then commit and push `custom/`. Until then `custom/rules/` is still read, with a warning at every session start.

### Local tools: fixes and adjustments (patch)

#### Changed

- Azurite without `AZURITE_ACCOUNT_KEY` exits at start with the reason, and the console never starts; the check moved from Compose into the container, so a tool without its key no longer stops the others of the group.
- The tools' networks keep their names (`observability`, `login-simulator`, `safe-browsing-simulator`), so other stacks still attach to them as external.
- `measure.py` says to start observability with `bash scripts/run-tools.sh up observability`.

#### Fixed

- The container consoles (`tools/container-console-docker-ce`, `tools/container-console-colima`): a Compose project group opened and closed in a single frame, with its chevron swapped for another, so a click looked like nothing happened. Its chevron now rotates (right when closed, down when open) and its rows grow and shrink in height in about 200 ms; a closed group's rows stay out of the tab order and the accessibility tree. Only a click animates: the first render, the filter and the rows the live view adds or removes change at once. The chevron of the jobs panel rotates too. The menu switch is now "Animations" and turns off this motion as well as that of the data, like the system's reduced motion. Rebuild an installed console (`make install`) to get it.
- The container consoles: `make check` passed while `npm audit --audit-level=high` reported a high vulnerability, because only the type check run after it decided the result. It now fails on such a finding.

### Local tools (minor)

#### Added

- `/run-tools`: checkboxes with the local tools of this machine (observability, the login and Safe Browsing simulators, the Azurite console, and this machine's container console: docker-ce on Linux and WSL, Colima on macOS), each with its URL and state; it starts the ones you tick and ends with a table of tool, URL and state. Unticking a tool that is up stops nothing; `/run-tools --down` stops. Behind it, `scripts/run-tools.sh` (`list --json`, `status`, `up`, `down`): a tool whose configuration is missing in `custom/` or whose port is busy is refused with the reason while the others start; each start tags the images it replaces as `<name>:rollback-latest`; a console is installed (`make install`) or its service started.
- `tools/compose.yaml`: every container tool in one compose project, `claude-cli-agents-tools`, so the container console shows them as one group. Each tool's own `compose.yaml` still starts it alone, for development, and carries an `x-run-tools` block (title, description, URL) on its main service.

#### Changed

- The login and Safe Browsing simulators read their file from the custom layer by default (`custom/config/login-simulator/config.json`, `custom/config/safe-browsing-simulator/threats.json`) instead of the example; without it they do not start, and a missing file is never created as a folder. The example still runs with `LOGIN_SIMULATOR_CONFIG=./config/config.json` or `SAFE_BROWSING_THREATS=./config/threats.json`.

#### After updating

- The local tools: put the real files of the simulators in `custom/config/login-simulator/config.json` and `custom/config/safe-browsing-simulator/threats.json` (unless `custom/env/<tool>.env` already points to another file), then run `/run-tools`. A tool still running in its own compose project moves into `claude-cli-agents-tools` at its first start: Azurite's volume `azurite-console_azurite-data` is copied to `claude-cli-agents-tools_azurite-data` and the old one kept until you confirm its deletion. When a project's stack is attached to a tool's network (`login-simulator`, for example), `/run-tools` names it and changes nothing: stop that stack, run `/run-tools` again, and the stack attaches again at its next start.

### Request lifecycle (minor)

#### Added

- A request lifecycle in `custom/requests/`, one folder per status, each move made through the index (`rules/index.md`): `to-do/` pending (state `idea` or `ready`), `doing/` while in progress, `dev/` once `/merge` takes it into `developer` (with an "Execution" block: what was done, decisions, deviations, the status of each acceptance criterion), `qa/` once in homologation (`/promote qa`), `main/` once in production; `/promote main` validates every request it covers against the code and records the status of each acceptance criterion; a `/bugfix` moves no request, and its Execution block is written where the request is. A new custom layer (`aiwp new`, an empty remote too) starts with `requests/` in its first commit, and its `README.md` names each of its folders.
- A request in progress: `/request <file>` moves it to `custom/requests/doing/` once its clone is open (`aiwp-cmds.sh open --request <file>`, a rename committed by path in `custom/` and pushed), so no closing board, `/merge` summary or "next request" line offers it again: they name it `<file>.md in progress: <work>`. A request you wrote by hand and did not commit is scanned for secrets first and committed as it is; a secret, or a scan that cannot run (no Docker), refuses before anything is created. Running `/request` on a request in `doing/` shows its work folder, branch, last commit, files not committed, commits not on the remote and its `## Stopped` section, then asks: resume (the clone of that branch, or a new one from the remote branch, `open --resume`) or start over (`close <work> --discard --start-over`: the work folder and its remote work branches deleted, each with a lease on its last pushed sha, then a new clone of the same branch). `close <work> --discard` puts the request back in `custom/requests/`; `/merge` moves it from `doing/` to `qa/<project>/`; `aiwp-cmds.sh status` names the request of each work and lists a file of `doing/` no work records as `stale`; `/request` on a request in `doing/` also names its session. `close` now refuses an unknown option (exit 2).

#### Changed

- `/prompt` and `/draft-prompt` are renamed `/request` and `/new-request` (`rules/request-writing.md`); `/request` opens the work clone before the first change to a project or POC, and its default file is `tmp/request.md`. Requests live in `custom/requests/` instead of `custom/prompts/`.

#### Removed

- The backlog (`custom/backlog/`, `templates/backlog-item.md`): an idea is a request in state `idea`.

#### After updating

- Your custom layer, in this order: `git -C custom mv prompts requests` (the requests and their archive move together); move `custom/requests/log/sources.json` to `custom/config/prompt-log/sources.json`; copy the rest of `custom/requests/log/` to `logs/prompts/` and remove it from `custom/` (`git -C custom rm -r requests/log`); turn each file of `custom/backlog/` into a request in `custom/requests/` with `**State:** idea`; commit and push `custom/`.

### Workspace layout (minor)

#### Changed

- What exists nowhere else, or what something running uses, lives in a new git-ignored `.work/`, and `tmp/` holds only what can be deleted at any time, even while something runs (`rules/rules.md` "Workspace layout"). Each folder of `.work/` is named for what it holds: the work clones in `.work/clones/`, the lock and log of each merge, promotion and fix in `.work/merges/`, the worktrees in `.work/worktrees/`, the default input of `/request` in `.work/request.md`, the analysis of `/normalize-projects` in `.work/normalize/`, the kept `.git` of a POC or tool put back in `.work/undone-repos/`, the checkout of `main` of `/docker-deploy` in `.work/deploy/`, the playgrounds in `.work/playgrounds/` and the test worktrees of a promotion or a fix in `.work/release-tests/`. `.work` joins the writable folders of an installed workspace, its `.gitignore` and the folders a session does not read as instructions; the guards, the git facade, `validate.sh` and the secret scan treat `.work/clones/` as they treated `tmp/work/`. `/import-workspace` finds the clones of an older workspace in either place.
- Any project layout: a folder of `projects/` at any depth may be a repo, inside another repo too; no tool refuses a layout. A clone of a nested repo is named after its path with each `/` as `--` (`billing--billing-api`).
- The prompt log moves to `logs/prompts/` at the workspace root (a new writable folder), never versioned; `prompt-log.py sync --scan` removes any secret from it. Its sources move to `custom/config/prompt-log/sources.json`.

#### After updating

- `aiwp update` moves, once, `tmp/work/merges/` to `.work/merges/`, the rest of `tmp/work/` to `.work/clones/`, `tmp/worktrees/`, `tmp/request.md`, `tmp/normalize/` and `tmp/deploy/` to the same names in `.work/`, `tmp/custom-repos/undone/` to `.work/undone-repos/`, `tmp/playground/` to `.work/playgrounds/` and `tmp/flow/` to `.work/release-tests/` (`scripts/work-folder.py`): each clone's absolute `core.hooksPath` follows it and each worktree stays known to its repository, with its changes. It deletes nothing and never overwrites a path of `.work/`. A final stack of `main` or a playground running from the moved folder gets an `attention:` line: redeploy it with `/docker-deploy`, or close the playground and start it again. A session open inside a moved clone must be opened again from `.work/clones/`. From then on `tmp/` can be deleted at any time.

### Product gate (patch)

#### Added

- `scripts/check-workspace.sh --i18n-pending` (the gate of the product repository) lists missing or outdated translations as pending instead of failing.

#### Changed

- The gate of the product repository (`scripts/check-workspace.sh`, a maintenance tool) requires a `pt-BR` and an `es` translation of every `README.md` of the repository and of every page of its root `docs/`, besides the product's documents.
- `scripts/check-workspace.sh` repeats each missing and each failed suite at the end of its output, so the last lines of a failure still name them.

### Git flow (minor)

#### Added

- `/merge` writes the entries of what enters into the project's `CHANGELOG.md` at every merge, under `## [Unreleased]` with no number: the version is set by `/promote` or `/bugfix`, never by `/merge`. A fix of something that entered the same `Unreleased` adjusts its entry instead of adding a "Fixed" one (`rules/docs.md`).
- The git flow `developer` → `qa` → `main` in every repo of `projects/` (`rules/git.md` "The flow", decision record 0006): `developer` holds reviewed code in evolution, `qa` the candidate in homologation, `main` the version in production, and nothing is developed on `qa` or `main`. One table, `scripts/git-flow.json` (`python3 -I scripts/git-flow.py table`), gives each branch type its base and its one destination, by the prefix of its name: an ordinary branch (`feat/`, `fix/`, `docs/`...) from and into `developer`; `fix-qa/<slug>` from and into `qa`; `fix-main/<slug>` from and into `main`; the steps of a way down, `fix-main-<sha>/` into `qa` and `fix-qa-<sha>/` into `developer`, made only by the flow's scripts. `open` picks the base from the name; you never choose it. The workspace itself, `custom/`, a POC and a tool are outside the flow.
- `/promote qa [<project>...]`: the last version of `developer` to `qa` as a release candidate `vX.Y.Z-rc.N` (`aiwp-cmds.sh promote`, `scripts/aiwp-flow.sh`). It lists the projects with something to promote, each repo with its versions, and asks all, choose or cancel, naming the ones left out; the projects they depend on join by a dependency graph read from each technology's own manifests (`scripts/flow-deps.py`), and a dependency unchanged since its version in use reuses its tag with no branch moved. Pending work on `developer` or an open BLOCKER of a request in `qa/` stops the whole promotion before anything changes, and a conflict between projects (an API, a contract, a shared configuration) is named with its effect and asked once. Per repo it makes the version commit `chore(release): <tag>` (`Unreleased` released as `[X.Y.Z-rc.N] - <date>`, a new candidate of the same cycle renaming that section in place; a project root repo also gets its version and "Components" table), runs the build and the unit tests of the difference on that exact commit, then pushes `developer`, `qa` by a fast-forward and the annotated tag in one atomic push, and moves to `custom/requests/qa/`, in the index, each request whose every repository the candidate holds. A repo whose `Unreleased` is empty is promoted too, as a patch with one entry per commit subject. It never deploys and deletes nothing; a session that publishes an application recreates its work branch at the tag for its own deploy mechanism.
- `/promote main [<project>...]`: the homologated candidate of `qa` (its newest `rc` tag, which you confirm; what entered `qa` after it stays out) to production as the final `vX.Y.Z`. It makes the internal dependencies still in `rc` final, with their consumers' references and lockfiles updated; reviews every request of `qa/<project>/` it covers and records each acceptance criterion as proven, pending or failed before it moves to `custom/requests/main/` in the index; runs the final review once per project, in parallel, with effort `high`; writes the plan of the proof before running it (what this promotion can break, and the full suite and the full unit suite of each repo promoted and of the repos it affects, never of one neither changed nor affected); and proves the documents it promotes (`scripts/flow-docs.py`: each in its place by the conventions the repo already follows, no reference from or to it broken, its standard by `validate.sh --only markdown`; only what this promotion introduced blocks, older debt is reported). Every suite runs and the results are consolidated; then `main` moves by a fast-forward with the annotated tag, in one atomic push, and the cycle closes by itself on `qa` and `developer` (the same `[X.Y.Z]` section with exactly the published entries, later ones back under `Unreleased`). A project root repo gets its "Production versions" table in its `README.md`. The first production of a repo whose `main` holds code never homologated ends with `main` equal to the homologated candidate plus its version commit, proven by a comparison of trees, with no history rewritten. A protected `main` gets a pull request from `promote-main/<tag>`; the same `/promote main` tags it once merged and deletes that branch.
- A finding of a promotion stops it before the branch moves: nothing moves on `qa` or `main` and no tag is made. Each finding goes to the warnings board (fix, a `ready` request, or accept; a BLOCKER, a failing test or suite included, is fixed with no question), and the summary names its route and the rerun: a finding of `/promote qa` is fixed by the normal flow (a `fix/<slug>` clone from `developer` and `/merge`), one of `/promote main` by `/bugfix qa`; then the same `/promote` again, which goes on from where it stopped. The review of `/promote main` also asks whether a document it promotes conflicts with another one.
- `/bugfix qa|main [<description> | <request file>]`: a fix of homologation or production from the last version of `qa` or `main`, in every repo of `projects/` the fix touches, as one unit (`fix-qa/<slug>` or `fix-main/<slug>` of the same name in each, published in dependency order). It goes through the gate and a review against its destination (a change unrelated to the defect is a BLOCKER), then is published with its version and tag: in `qa` the next candidate of the cycle (`v1.1.0-rc.1` → `v1.1.0-rc.2`, whose homologation starts again), in `main` the patch `vX.Y.(Z+1)`. Then the way down, one reviewed step at a time and carrying only the fix: `main` → `qa` → `developer`, or `qa` → `developer`, each step from the tip of the branch below (`aiwp-cmds.sh bugfix down <work>`), its section below the newer ones so the development version never goes back; the fix ends only when its last step is merged. A protected `main` or `qa` gets a pull request, and its branch leaves the remote once merged; the way down accepts a squash merge.
- Versions by a script (`scripts/flow-version.py`): the next version comes from the entries of `Unreleased`, at most a minor; a `Removed` or breaking entry proposes a minor with a note, and a major only when you ask for it for that repo (`--major <repo>`). It reads every tag prefix a repo has used, never reuses a number, keeps CRLF and a BOM. A published tag is never moved, overwritten, deleted or reused: a new publication of the same candidate gets a new `rc.N`.
- The locks of the flow, inside a Claude Code session only: creation (the base comes from the branch name), commit (a `pre-commit` hook checks the branch against the base the clone recorded) and merge (the gate refuses a branch that carries a commit of another permanent branch, by sha and by content: a cherry-pick or a squash of it). A git facade first on the session's `PATH` (`scripts/facade/git`, through `CLAUDE_ENV_FILE`), the flow guard of `guard-bash` (`scripts/guard_flow.py`) and a new write hook (`scripts/guard-write.sh`, on `Write`, `Edit` and `NotebookEdit`) refuse any move of `developer`, `qa`, `main` or a tag outside the flow's scripts, in `projects/`, the workspace and the clones: `--no-verify`, a hooks path or a global hooks setting, a write inside a `.git` folder, a git subcommand no lock judges (`send-pack`, `http-push`...). A clone's `pre-push` lets a session push only its own branch. Outside Claude Code nothing of it applies, and there is no release of the locks inside a session, a `!` command included: an exceptional operation runs in a terminal outside Claude Code. `rules/security.md` gains the hard rules of a move outside the flow and of passing its locks, and says what they cannot stop (the same operating-system user; the remote's protection is the last line).
- One operation at a time per repo: the gate, a promotion and a fix take the lock of the repo (`tmp/work/merges/<repo>/`, `scripts/lib/flow-lock.sh`) and keep a log of each step; a second one is refused, naming the first. Every step reads the state first and goes on from where one stopped, so `/merge`, `/promote` and `/bugfix` resume after an interruption with no tag duplicated or version changed twice. Phase 2 of the gate records the shas, deletes the work branch from the remote (the normalization branch too) and ends with a closing check: every commit on the remote, nothing pending, untracked files included.
- `/promote` and `/bugfix` are your orders, like `/merge`: the `UserPromptSubmit` hook records each one you type with its environment, the scripts refuse inside a session without it, and a `/promote qa` is no order for `main`. Under the order, every branch, commit, merge, push and tag of the operation runs with no question in between; you deploy from the tag the flow returns.
- `bash scripts/aiwp-cmds.sh qa <repo> [--at <revision>] [--create]`: the adoption of `qa`, read only first (where `qa` lands and why: the code published in QA found by reading its candidate tags and branches, else the tip of `main`), then created on the remote once you confirm, with `main` never moved; a fix on `main` that never reached `developer` is recorded as a way down pending for your `/bugfix`. `aiwp-project-state.sh` gains the field `down`, and the session warns when a way down is pending; it blocks no merge.
- Each POC of `custom/pocs/` and each tool of `custom/tools/` is a git repository of its own on `main`, with the history of its folder, ignored by `custom/` through a line of its `.gitignore` (`scripts/custom-repos.sh plan|apply|undo|check|tag`): it never gets `developer`, `qa` or the promotions, and each published version has its tag. `init-repo.sh` creates a new POC or tool that way, `/import-workspace` makes each POC and tool it brings one, and work on one opens its own clone (`aiwp-cmds.sh open <work> custom/pocs/<name>`), taken into its `main` by the gate.
- `/promote main` ends its checks with a final review of everything since the last final tag, widened to what the reviewer judges necessary, with the three questions of every merge review (what was asked against what was done, what went beyond the request, what existed and was lost) against every request it covers, and the `CHANGELOG.md`. An unexplained change or loss stops the production.

#### Changed

- `/new-request --status` prints the pending panel straight from `index status`, already in its final form: per subject
  group of an optional `custom/groups.json` (with none, per project as before), the tables **Requests** (the running
  ones, then the free ones by round, criticality, priority and dependency) and **Blocked and pending without a
  request**, each row with its traffic light, an inferred criticality marked `*` (`—` for backlog), a running request
  as `<name> running: session <session>, step <step>, branch <branch>`, and a summary ending with what it depends on,
  what is left to decide and by whom, or `no request`; then **With you**, **Dead sessions** (the resume and close
  commands, never run) and **Next to run**; only the active items, with no count of the other statuses. Plans and
  requests take two index fields, `subject` (a group id, checked) and `criticalityInferred`, which `/new-request` and
  `/draft-prompt` write; `index find` matches the subject too.
- Tests by levels (`rules/quality.md` "Test levels"): the test of the difference per step, the matrix once at the end,
  the integration on the published candidate of `/promote qa` (its review included; a defect goes to `/bugfix qa`), and
  production; the smallest slice first, the stop at the first failure and at 15 minutes. `/promote qa` builds before
  the push and tests the published candidate.
- Environment limits (`rules/quality.md` "Environment limits"): a case the machine cannot run is recorded in the
  project with the version it failed on, and skipped with that reason until the version changes.
- The circuit breaker replaces the effort ladder (`rules/models.md`): two rounds on the same failure, then isolate it,
  work on another front or ask you; a higher effort only by your choice. Subagent briefs carry their rules and
  requirements as text (`rules/models.md` "Brief").
- A message you send while a session works is answered first (`rules/rules.md`).
- The end of every operation (session name, report, flow probe, footer) is one rule, `rules/operation-end.md`, that the
  skills point at. `/merge`, `/promote` and `/bugfix` end with a closing board in the frame of a wave's, titled
  `MERGED`, `PROMOTED`, `FIXED` or `STOPPED`, its labels holding every field of their former summaries, with the
  footer right below it; the footer runs before the `close` that deletes the folder it reads.

- The installer and `aiwp new` refuse a folder that is not empty with a highlighted block (bold red on a terminal): the folder, the entries found in it (ten, then how many more) and what to do, including the folders containers of an older installation bring back after a Docker restart, instead of one line that told you to move your projects.
- The request lifecycle moves through the index: `open --request` takes a request to `doing/`, `/merge` to `dev/` with the sha of each repository it merged, `/promote qa` to `qa/` and `/promote main` to `main/` the requests whose every sha the promoted commit holds, inside the commit the promotion already makes; `close --discard` puts it back in `to-do/`. Every write of `custom/` is a compare and swap, and a write of two indexes writes the archive first and puts back what it wrote when a later one is refused.
- A new `custom/` starts on `main` whatever git's default branch, so `open ... custom` works on a fresh installation.
- What exists nowhere else, or what something running uses, lives in a new git-ignored `.work/`, and `tmp/` holds only what can be deleted at any time, even while something runs (`rules/rules.md` "Workspace layout"). Each folder of `.work/` is named for what it holds: the work clones in `.work/clones/`, the lock and log of each merge, promotion and fix in `.work/merges/`, the worktrees in `.work/worktrees/`, the default input of `/request` in `.work/request.md`, the analysis of `/normalize-projects` in `.work/normalize/`, the kept `.git` of a POC or tool put back in `.work/undone-repos/`, the checkout of `main` of `/docker-deploy` in `.work/deploy/`, the playgrounds in `.work/playgrounds/` and the test worktrees of a promotion or a fix in `.work/release-tests/`. `.work` joins the writable folders of an installed workspace, its `.gitignore` and the folders a session does not read as instructions; the guards, the git facade, `validate.sh` and the secret scan treat `.work/clones/` as they treated `tmp/work/`. `/import-workspace` finds the clones of an older workspace in either place.

- `/prompt` and `/draft-prompt` are renamed `/request` and `/new-request` (`rules/request-writing.md`); `/request` opens the work clone before the first change to a project or POC, and its default file is `tmp/request.md`. Requests live in `custom/requests/` instead of `custom/prompts/`.
- Any project layout: a folder of `projects/` at any depth may be a repo, inside another repo too; no tool refuses a layout. A clone of a nested repo is named after its path with each `/` as `--` (`billing--billing-api`).
- The prompt log moves to `logs/prompts/` at the workspace root (a new writable folder), never versioned; `prompt-log.py sync --scan` removes any secret from it. Its sources move to `custom/config/prompt-log/sources.json`.
- `/commit`, the implementer and the docs writer no longer write `CHANGELOG.md`; `/merge` does. `/commit` stages the paths before committing them, written out in the command, never in a shell variable.
- `/merge` takes no parameter: it takes the work of the session's clone into the one destination its branch type gives (an ordinary branch into `developer`), never promotes and never deploys; a `fix-qa/`, `fix-main/` or way-down clone is `/bugfix`'s, and a clone opened by the older flow is refused by the gate with the way out (`close <work> --discard`, then open again). The closing board of a wave offers `/merge` only.
- `/normalize-projects` no longer releases `main`: after the merge into `developer` it creates `qa` on the remote (`migrations/0.2.0.md`), and production is your `/promote qa`, then `/promote main`. A project marked `0.1.0` gets the adoption of `qa` with no new analysis.
- `CHANGELOG.md` keeps `## [Unreleased]` with no number during development, and only the flow's scripts write the version sections (`rules/docs.md`): a candidate `[X.Y.Z-rc.N]` by `/promote qa` and `/bugfix qa`, the final `[X.Y.Z]` by `/promote main`, a patch by `/bugfix main`. A project root repo gets the table of its repos' versions at each promotion; a plain folder of repos only the version of each repo, and there is no version of the whole workspace.
- `rules/docs.md`: the workspace's layout and documentation standard hold for the product and its maintenance; a project that defines its own conventions keeps them, and the layout is never imposed on an external or imported project.

#### Removed

- `aiwp-cmds.sh release`: `main` and its tag move only by `/promote main` and `/bugfix main`. `guard-bash` no longer asks before a release, since there is none to ask about.

#### After updating

- A project's `CHANGELOG.md`: a numbered `## [X.Y.Z] - Unreleased` header is read as `## [Unreleased]`, which the next `/merge` writes; nothing to do by hand.
- The git flow, per project: run `/normalize-projects` on each project of `projects/` (`migrations/0.2.0.md`). It shows where `qa` lands in each repo and why (`bash scripts/aiwp-cmds.sh qa <repo>`); confirm it, or name the commit your QA environment runs (`--at <revision>`), and it creates `qa` on the remote, never moving `main`. A way down it names as pending goes down through your `/bugfix`. Optionally, protect `qa` and `main` on your git server: a protected `qa` makes `/promote qa` stop with nothing moved, a protected `main` makes `/promote main` open a pull request.
- From then on: `/merge` with no parameter; `/promote qa`, then `/promote main`, to take a version to production; `/bugfix main` (or `/bugfix qa`) for a fix of production (or of homologation). A work clone opened before the update on a branch of the old flow is refused by the gate: `bash scripts/aiwp-cmds.sh close <work> --discard` (its commits stay on the remote branch), then open it again, bringing only its own changes.
- Your POCs and tools: `/normalize-projects` runs `bash scripts/custom-repos.sh plan` once per workspace; after you confirm, `apply` makes each folder of `custom/pocs/` and `custom/tools/` a repository of its own with its history, ignored by `custom/`, and pushes nothing: give each one a remote of its own if you want it off the machine, and commit and push `custom/`. `bash scripts/custom-repos.sh check` names each version with no tag (`tag` makes it); `undo` puts a folder back.
- The git facade, the flow guard and the write hook arrive by themselves at the next session start (`setup-claude.sh`); `aiwp-cmds.sh open` gives a clone opened before the update the hooks of the flow.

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
