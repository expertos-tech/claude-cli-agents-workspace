# Functional request: the urgent product fixes, the project flow for custom/, POCs and tools, and a detailed usage log

**Session:** rq-urgent-fixes | rq-usage-log

This prompt is a development environment; our only concern is the security of the data.

Built from the plan `product-urgent-fixes` (`maintainers/plans/`), written from the real use of an installed workspace
on 2026-12-07 and 2026-12-08, with several sessions at once.

## 1. Objective

Fix what blocks or endangers the daily use of an installed workspace when several sessions run at once: the Stop hook
that asks a session to push another session's clones, and the `/merge` of `custom/` refused while any `/request` runs.
Give `custom/`, the POCs and the tools the same flow as the projects, without `qa`. Make real use measurable and
reportable: a detailed usage log turned on by a flag, an operation report, `/bug-report`, the flow probe board, the
exact version of an installation from `developer`, and a local telemetry receiver in the maintenance. Stop the slowness
of running a whole test matrix at every step of an investigation, and answer every message the person sends mid-work.

## 2. Users

| User or system | What it does |
| --- | --- |
| The person using an installed workspace | Works in several sessions at once, turns the usage log on or off, reports a problem with `/bug-report`, promotes `custom/`, POCs and tools |
| The maintainer (this repository) | Receives the usage data and the reports of real use to plan the next fixes |
| Claude Code | Runs the hooks, writes the session transcripts and, when turned on, exports OpenTelemetry |

## 3. Business rules

- BR-1: The Stop hook asks for a push only of the clones the current session opened. A clone records the session that
  opened it; a session that resumes another session's work becomes its owner; `status` shows the owner of each clone.
- BR-2: A clone with no owner (opened before this change, or by a terminal) gives a warning at the stop, never a block.
- BR-3: Each step event of a `/request` (start, end, effort raised) is committed at once in `custom/`, holding only that
  request's entry, checked like the start and merged commits. The `/merge` of a clone of `custom/` is never refused
  because of the registry of a request another session is running, and that registry reaches the remote unchanged.
- BR-4: `custom/` and each POC and tool repository follow the flow of the projects without `qa`: a work branch, the
  tests of what changed, `/merge` with its warnings board into a new `developer` branch, and the promotion from
  `developer` straight to `main` by `/promote main`, which names `custom`, a POC or a tool as its target. No release
  candidate (`rc`); each repository gets its own final tag `vX.Y.Z`.
- BR-5: The tests of what changed, by kind: a container stack of `custom/` its compose configuration against its
  `.env.example`, its validation and the contract of its rule; a rule of `custom/` or its configuration, the check of
  the rules configuration; a registry of the index, `index check`; a POC or a tool, the command of its
  `## How to test`.
- BR-6: The checkout of `custom/` stays on `developer`, where the registry and the work enter. The person's container
  stacks start from a read-only copy of `main` kept in `.work/`, refreshed at each promotion, so a stack never runs
  what was not promoted. What is local to a stack and never versioned (its filled `.env` and its data folder in
  `custom/my-docker/<stack>/`) stays in the checkout of `custom/`, outside the copy, and the stack started from the
  copy reads its `.env` and writes its data there.
- BR-7: The adoption is a migration of `aiwp update` that creates `developer` from `main` in `custom/` and in each POC
  and tool repository. The current repository model (one repository per POC or tool) stays.
- BR-8: The version of an installation names exactly what is installed: from a tag, that tag; from `developer` or any
  other ref, the last reachable tag, the commits after it and the commit (for example `0.2.0-rc.1+12.9cca36d`). The
  installation records the ref and the commit it came from, and the version is shown at install, by `aiwp` (its list
  and `update`), at session start, by `/bug-report` and in the usage log. A migration of a version not yet published
  runs on an installation from `developer` as it does today, and the version says so.
- BR-9: A flag in `.work/` turns the detailed usage log on and off; one command turns it on, off, and shows its state.
  Off: no hook writes and no subagent runs for the log.
- BR-10: With the flag on, the hooks record, with no model involved, the start and end of each session, each skill
  called, each tool call with its duration, each hook with its duration, each refusal of a guard and each permission
  question with its reason, each subagent with its model, effort and tokens, and each message of the person with
  whether it got an answer. Only metadata: never the content of a tool call or a prompt. One JSON line per event, in a
  daily file under `logs/usage/`, kept 30 days. A transcript is read by the `cwd` of each record, so two workspaces
  whose names differ only in case never mix.
- BR-11: With the flag on, at the end of each operation that changes state (`/request` and each of its steps,
  `/merge`, `/promote`, `/bugfix`, `/new-request`, `/draft-prompt`, `/import-workspace`, `/normalize-projects`, and
  the other skills that change state), a deterministic script computes the numbers of the operation from the events
  and the transcript (total time, time per phase, time waiting for the person, slowest tools, repeats, refusals, tokens
  per subagent), and a background subagent (`claude-sonnet-5-5`, effort `medium`) only interprets them into an
  operation entry with a line of diagnosis. When the same reply records a session name, the end of that subagent is
  the rename trigger, and no other trigger runs.
- BR-12: `/bug-report <what happened>` works with the flag on or off. It records the person's text with the time, the
  session, the operation running and the version, and a subagent (`claude-sonnet-5-5`, effort `medium`) adds the
  context: the last events, refusals and errors, the failed command and the operating system. It writes a report in
  Markdown ready to send to the product, with no secret and no company term (secret scan and `custom/core-terms.txt`
  before it is written). One command gathers the reports of a period into one document, ordered by severity, ready to
  become a plan.
- BR-13: The flow probe is a read-only script of the product. At the end of each operation on the index of `custom/`
  (plan or request added, plan promoted, start, conversion, put back, drop, merge, promotion, bugfix, archive) it
  checks the index, the status, the file, the history, the remote, that the commit holds only the item's files, and
  the request format, and the skill shows the `FLOW PROBE` board, always. With the flag on it also writes its line in
  the usage log. A failure never stops the skill and never becomes a warning: it goes to the board, the log and
  `/bug-report`. The maintenance's probe becomes a layer over this script, and `index-json-revalidate` validates
  through it.
- BR-14: The maintenance offers a local receiver of Claude Code OpenTelemetry, listening only on the local machine.
  An installed workspace with the flag on can send its sessions' telemetry to it. The prompts and the content of tool
  calls stay off; the data land in the maintenance's git-ignored logs and never leave the machine. The OpenTelemetry
  data are an optional source of the usage log; the default sources stay the hooks and the transcript, with no
  service running.
- BR-15: Tests run in four levels:
  - during the work: the build, the unit tests and simulated integration tests of what changed (with a browser driven
    by Claude when the change has a screen, within the session's verification mode, `rules/quality.md` "Verification
    mode"); a failing test runs in the smallest slice that reproduces it (one browser, one width, one project, one
    version, the test that failed), and an investigation stops at the first failure;
  - at the end of the implementation or of a wave, when the session running it decides: the whole matrix of the tests
    of what changed, once; never the whole suite of the project;
  - at the merge into `developer`: the complete test of the delta (the branch against `developer`) with the merge's
    review, `claude-opus-5-5`, effort `medium`;
  - at the promotion to `qa`: each merge reviewed its own work, so this level proves that everything works together.
    The promotion takes a fixed commit of `developer`, merges it into `qa` (conflicts resolved), publishes the
    candidate, and then one review of the integration with the complete test of the delta from the previous `qa` to
    that commit runs on it, `claude-opus-5-5`, effort `medium`. A defect it finds is fixed by `/bugfix qa` from that
    candidate, whose flow runs to its end: a new candidate on `qa`, and its way down to `developer` with no new test;
  - at the promotion from `qa` to `main`, and only there: the whole unit suite of the project and the complete
    validation of the code, with `claude-opus-5-5`, effort `high`.

  Deterministic tests first, and the result depends only on them: the delta, the review of the code, the quality and
  the standards of that application, script, document or file, the build, and the unit tests where the stack has
  them; a model runs only where it makes a difference. A test run during the work takes at most 15 minutes: one that
  passes it is stopped, counts as a round of BR-20, and the slice is cut smaller. A run stops at an identical failure
  repeated across a matrix and shows it once with its count. Every failure is classified (code, environment,
  infrastructure, unstable test) before anything runs again.

  This changes the product's rules that say otherwise, in the same step: the promotion to `qa` gains the review of the
  integration (`rules/review.md` "When", today "`/promote qa` runs no review"), its proof runs on the published
  candidate and its defects go to `/bugfix qa` (`rules/quality.md` "Tests", the line on promotions, and
  `rules/skills/promote/SKILL.md`). The maintenance follows through its layers (`.claude/rules/process.md` step 5,
  `.claude/rules/review.md`, `/caw-promote qa`).
- BR-16: A message the person sends while the session works always gets a short answer in text before the session
  goes on: a question is answered, an instruction confirmed and applied.
- BR-17: An environment limit found (a browser that crashes in a container, an API a headless browser lacks) is
  recorded once in the project, with what is skipped, why, who tests it by hand, and the version of the environment it
  failed on (image, browser, runtime). Later runs and sessions skip it with that reason and test it again only when
  that version changed.
- BR-18: The brief of every subagent carries, as text, the rules of the workspace that apply to what that subagent
  does (its test level, the smallest slice, the stop at the first failure, the environment limits of the project, the
  classes of failure), the requirements it covers (BR, AC), what to test already in its slice, and what changed (the
  files or the diff of that implementation). The session that calls the subagents is the one that reads: it reads
  each file of the subagent's profile once (the agent's definition and the files it points at with `@`, BR-21) and
  puts what applies in the brief, so four reviewers called together cost one reading, not four. The subagent reads no
  file to find rules, requirements or what changed, and decides how to work within them; when it needs more, it ends
  its run with what it needs and why, and the calling session answers by resuming it with that information. Only the
  rules that apply to its task go in, never the whole set. The maintenance gets the same through its layers.
- BR-19: Every command a session runs for a work goes through the work's execution record, as the maintenance does
  today: the command, its test level, its start, its duration, its result and the commit it ran on. Every skill that
  changes state (`/request` and each of its steps, `/merge`, `/promote`, `/bugfix`, `/new-request`, `/draft-prompt`
  and the others) ends with a footer built by a script from that record, as the maintenance's closing board does:
  the runs per test level with the duration of each and the total, the attempts of each failing test until it passed,
  the failures by class, and the subagents with their model and effort. It is shown whether the usage log is on or
  off.
- BR-20: An investigation has a circuit breaker. A round is one hypothesis, one change or probe, and one run of the
  test, counted per failure (the same test with the same error signature), never per run: the same violation in 36
  projects is one failure. After two rounds without a fix, the session asks itself "can I go on without it?":
  - yes, it blocks nothing: the failure is isolated by a skip with its reason written in the project, and goes to the
    warnings board with its evidence and the time spent; the closing shows it as "not verified", never as passed. Never
    for a hard rule of security;
  - no, but other fronts do not depend on it: the session works on them and comes back once, for a third and last
    round; that round failing makes it blocking;
  - blocking (everything depends on it, or no front is left): the execution stops and the person is asked, in the
    decision format, with the scenario (what fails, where, the evidence, the rounds and the time spent), the impact
    (what is not delivered or not verified, and the risk of going on without it) and the suggestions (the hypotheses
    left and what each would cost). The person can ignore it (a documented skip and a warning, and the work goes on),
    raise the effort (the session goes on at a higher effort, each round within the 15 minutes of BR-15), or say how to
    go on. The question says how many times the fix came back and the size of the fix left, so the person can weigh
    whether a higher effort is worth it.

  This takes the place of the automatic raise of the effort ladder (`rules/models.md` "Effort ladder"): a higher
  effort is the person's choice at the breaker. It holds in the product and, through its layers, in the maintenance.
- BR-21: A rule or a script is never duplicated between the product and the maintenance: the maintenance imports the
  product's and writes only its difference. For rules, one convention in both: a line holding only `@<path>`, in any
  Markdown file of the instructions (`AGENTS.md`, `CLAUDE.md`, a rule, a skill, an agent, a rule of `custom/`), names a
  file to read in full when the file holding it applies; in an agent's definition, the session that calls the agent
  reads it and puts it in the brief (BR-18). The product states it in its `AGENTS.md` and a session-start
  hook of the product announces it, with the session's rules index built from the "Reference" of `AGENTS.md` and the
  person's own rules. A product rule that needs the text of another one points at it with `@` instead of copying it.
  The maintenance's session index becomes a thin wrapper over that hook with its own layer, as its session names
  already are over the product's.
- BR-22: No rule contradicts another. Each step that changes a behavior changes, in the same step, every place of the
  product and of the maintenance's layers that says otherwise (a rule, a skill, an agent, a template, a document), so
  no place says to do what another says not to, and none says mandatory what another says is no longer so; the step
  names those places in its commit.

## 4. Acceptance criteria

- AC-1: Given two sessions, each with a clone holding commits not on the remote, when one session stops, then it is
  asked to push only its own clone.
- AC-2: Given a clone with no owner and commits not on the remote, when a session stops, then it gets a warning naming
  the clone and is not blocked.
- AC-3: Given a session that resumes another session's work, when it stops with commits not on the remote there, then
  it is asked to push that clone, and `status` shows it as the owner.
- AC-4: Given a `/request` in another session with a step in `doing`, when `/merge` of a clone of `custom/` runs, then
  both of its phases pass and the other request's entry reaches the remote unchanged.
- AC-5: Given a change in `custom/`, a POC or a tool, when it goes through its work branch and `/merge`, then it enters
  `developer` after the tests of what changed and the warnings board, and `main` does not move.
- AC-6: Given `developer` ahead of `main` in `custom/`, when `/promote main custom` runs, then `main` gets the commit
  with a final tag `vX.Y.Z`, no `rc` tag exists, and the read-only copy the stacks start from holds the new `main`.
- AC-7: Given an installed workspace with `custom/` only on `main`, when `aiwp update` runs, then `developer` exists in
  `custom/` and in each POC and tool repository, equal to `main`, and the checkout of `custom/` is on `developer`.
- AC-8: Given an installation from `developer` 12 commits after `v0.2.0-rc.1`, when the version is shown at session
  start, by `aiwp` and by `/bug-report`, then it reads `0.2.0-rc.1+12.<commit>`, and the installation records its ref
  and commit.
- AC-9: Given the flag off, when a session runs an operation, then nothing is written under `logs/usage/` and no log
  subagent runs; given the flag on, the events of BR-10 are written, with no prompt or tool content in them.
- AC-10: Given two workspaces whose names differ only in case sharing one transcript folder, when the operation numbers
  are computed, then each workspace's numbers hold only its own records.
- AC-11: Given the flag on, when a `/merge` ends, then the log holds its operation entry with total time, time per
  phase, time waiting for the person, slowest tools, repeats, refusals and tokens per subagent, and the same numbers
  come out when the script runs again on the same events.
- AC-12: Given the flag off, when the person runs `/bug-report` with a text, then the report holds the text, the
  version, the operation and the last errors, and holds no secret and no term of `custom/core-terms.txt`.
- AC-13: Given a plan added in a clone of `custom/`, when the skill ends, then the `FLOW PROBE` board shows each check
  of that plan; given a check that fails, then the skill still ends normally and the board shows the failure with what
  was expected and what was seen.
- AC-14: Given the maintenance's receiver running and an installed workspace with the flag on, when a session there
  runs a tool, then the receiver records that tool's result with its duration and no prompt or tool content, and the
  receiver cannot be reached from another machine.
- AC-15: Given the product's rules and the test step of `/request`, `/merge` and `/promote`, when they are read, then
  they state the four levels of BR-15 with the model and effort of each, the smallest slice, the 15 minutes, and the
  stop at an identical repeated failure shown once with its count; given a promotion to `qa`, then the review of the
  integration runs on the published candidate, and a defect it finds goes to `/bugfix qa`; given the execution record of a work, then each test command
  is recorded with its level and duration, so a whole-matrix run before the end of the implementation shows in the
  footer.
- AC-16: Given a stack in `custom/my-docker/<stack>/` with a filled `.env` and a data folder, when it starts from the
  read-only copy of `main`, then it reads that `.env` and writes its data in the checkout of `custom/`, and the copy
  stays unchanged.
- AC-17: Given an environment limit recorded in a project with the version it failed on, when a later session runs
  the suite on the same version, then the limited cases are skipped with the recorded reason and no probing run
  happens; on another version, they run again.
- AC-18: Given the product's rules, when they are read, then they state BR-16; given the usage log with the flag on,
  when the person sends a message while the session works, then the log records the message and whether a text
  answer came before the next action, and the operation report names any message left unanswered.
- AC-19: Given the product's rule on subagent briefs, when it is read, then it requires the four contents of BR-18 as
  text and only the rules that apply to the task; given a test subagent called by `/request`, then its brief holds
  them and names no file for it to read the rules from; given four reviewers called together, then the profile's
  files are read once, by the calling session; given a subagent that ends asking for more, then the calling session
  resumes it with what it asked.
- AC-20: Given a `/request` step that ran three test commands, one of them failing twice before it passed, when the
  step ends, then its footer shows the runs per level with each duration and the total, two attempts for that test,
  the failures by class and the subagents with model and effort, built from the execution record, with the usage log
  off.
- AC-21: Given the product's rules and the effort ladder, when they are read, then they state the circuit breaker of
  BR-20, the round counted per failure and not per run, and the raise of effort as the person's choice; given the
  execution record of a work, then each round of a failing test is recorded, so a third round with no question to the
  person shows in the footer.
- AC-22: Given a failure that blocks every front after its rounds, when the session stops, then its question carries
  the scenario, the impact and the suggestions with the three choices of BR-20; given a failure skipped as not
  blocking, then the closing names it "not verified" and the warnings board holds it with its evidence and time.
- AC-23: Given a skill of the product holding a line `@rules/quality.md`, when a session of an installed workspace runs
  that skill, then the session index of the start names the convention, and the session reads that rule in full
  before the skill's task; given an `@` inside a sentence or a code block, then it is no pointer.
- AC-24: Given the product's session index hook and the maintenance's wrapper, when the maintenance session starts,
  then its index holds the same product rows with the maintenance's layer applied, and the wrapper holds no logic of
  building the index; given the rules this request changes, then none copies a paragraph another rule holds, and
  each duplicate found in a rule it does not change is a `ready` request in `to-do`.
- AC-25: Given each step of this request, when the merge's review reads the places its commit names and the rules of
  the behavior it changed, then no two of them contradict each other.

## 5. Non-functional requirements (optional)

| Item | Value |
| --- | --- |
| Data retention (by type of data) | Usage log and telemetry: 30 days (assumed decision); `/bug-report` reports: until the person deletes them |
| Personal data | Not applicable: the log holds metadata only; a report quotes only what passed the secret and terms scan |

## 6. Integrations

| System | Direction | Format and frequency | Test environment |
| --- | --- | --- | --- |
| Claude Code transcripts (local) | Inbound, read only | JSON lines, read at the end of each operation | Any local session |
| Claude Code OpenTelemetry (local) | Outbound from the installed workspace to the maintenance's receiver | OTLP, while a session runs with the flag on | A test installation and the maintenance on the same machine |

## 7. Out of scope

- The flow of `custom/` for container stacks only, as the original report proposed: replaced by BR-4.
- One repository per type for POCs and tools (plan `product-import-improvements`).
- A `qa` branch or release candidates for `custom/`, POCs and tools.
- Sending usage data, telemetry or reports to any remote service.
- Running a promotion of the product as part of this request.

## 11. Steps and effort

### step1: the Stop hook asks only the session that owns the clone

Why: it can make a session push in the middle of another session's work. Covers: BR-1, BR-2, AC-1, AC-2, AC-3.
Proofs: `bash tests/check.sh --part product --base origin/developer --i18n-pending`; `bash tests/test-install.sh`
when the hook registration changes.

### step2: the merge of custom/ is not blocked by a request running elsewhere

Why: it blocks every merge of plans and requests while sessions run in parallel. Covers: BR-3, AC-4.
Proofs: `bash tests/check.sh --part product --base origin/developer --i18n-pending`; `bash tests/test-caw-work.sh`
when `workspace/scripts/index.py` changes.

### step3: the project flow without qa for custom/, POCs and tools

Why: a new flow with its adoption migration, on top of the fixed merge. Covers: BR-4, BR-5, BR-6, BR-7, AC-5, AC-6,
AC-7, AC-16.
Proofs: `bash tests/flow-lab.sh rehearse <work>`;
`python3 -m unittest discover -s workspace/scripts/tests -p test_guard_flow.py`; `bash tests/test-caw-guard.sh`;
`bash tests/check.sh --part product --base origin/developer --i18n-pending`; `bash tests/test-install.sh`;
`bash tests/test-caw-work.sh` when `workspace/scripts/lib/flow-*.sh` changes.

### step4: the exact version of an installation from developer

Why: the log and every report depend on it. Covers: BR-8, AC-8.
Proofs: `bash tests/test-install.sh`; `bash tests/check.sh --part product --base origin/developer --i18n-pending`.

### step5: the usage log flag and the events recorded by the hooks

Why: the data every later step reads. Covers: BR-9, BR-10, AC-9, AC-10.
Proofs: `bash tests/check.sh --part product --base origin/developer --i18n-pending`; `bash tests/test-install.sh`.

### step6: the operation report and /bug-report

Why: what turns the events into a report of real use, the footer of every skill, and the record of the level of each
test and of each round of a failing test (per failure signature) that step9's rules rely on. Covers: BR-11, BR-12,
BR-19, AC-11, AC-12, AC-20.
Proofs: `bash tests/check.sh --part product --base origin/developer --i18n-pending`;
`python3 tests/test-caw-session-name.py` when the rename trigger changes.

### step7: the local telemetry receiver of the maintenance

Why: a listening port and data from another installation. Covers: BR-14, AC-14.
Proofs: `bash tests/check.sh --part product --base origin/developer --i18n-pending`; `bash tests/test-install.sh`;
`python3 tests/test-proofs.py`, `bash tests/test-check.sh` and the planted-defects proof of the `gate` area
(`bash tests/check.sh --list`) for the new maintenance paths in `tests/proofs.json`.

### step8: the flow probe in the product

Why: a read-only script and a board in the skills, with the maintenance's probe as its layer. Covers: BR-13, AC-13.
Proofs: `bash tests/check.sh --part product --base origin/developer --i18n-pending`.

### step9: test levels, environment limits, subagent brief, circuit breaker, mid-work answers

Why: rules and skills only, over the record of step6, measured by the log and the footer. Covers: BR-15, BR-16,
BR-17, BR-18, BR-20, BR-22, AC-15, AC-17, AC-18, AC-19, AC-21, AC-22, AC-25.
Proofs: `bash tests/test-caw-session-index.sh` when `workspace/AGENTS.md` changes.

### step10: one convention of `@` pointers and a session index in the product

Why: a hook of the product and the maintenance's hook turned into a wrapper. Covers: BR-21, AC-23, AC-24.
Proofs: `bash tests/test-caw-session-index.sh`; `bash tests/test-install.sh`;
`bash tests/check.sh --part product --base origin/developer --i18n-pending`; `bash tests/test-caw-layers.sh`.

## Assumed decisions

- Open: where the owner of a clone is kept. Decided: in the clone itself, next to its branch; the session id reaches
  `open` from the session start. Reason: no file shared by parallel sessions, so no lock.
- Open: how the merge of `custom/` stops being blocked. Decided: an immediate commit per step event (BR-3). Reason: the
  same shape as the start and merged commits, already checked.
- Open: where the flag and the log live. Decided: the flag in `.work/`, the log in `logs/usage/`, 30 days. Reason: the
  product keeps logs in `logs/`, and `.work/` is the person's local state.
- Open: which operations get the report. Decided: every operation that changes state, with the flag on. Reason: the
  owner asked for every operation.
- Open: `/bug-report` with the flag off. Decided: it works, with what exists. Reason: a problem is reported when it
  happens.
- Open: the flow probe board with the flag off. Decided: always shown. Reason: read only and cheap.
- Open: the promotion command and tag of `custom/`, POCs and tools. Decided: `/promote main` with them as targets, a
  final `vX.Y.Z` per repository. Reason: no new command.
- Open: the tests of a change in `custom/`. Decided: BR-5. Reason: the checks each kind already has.
- Open: the adoption and the repository model. Decided: BR-7. Reason: one repository per type is a later plan.
- Open: where an environment limit is recorded. Decided: in the project. Reason: it holds for everyone who runs it.
- Open: which suites the smallest slice covers. Decided: every parameterized suite, not only e2e. Reason: the same
  waste happens in any matrix.
- Open: how a mid-work message is enforced. Decided: a rule, measured by the log; a hook only if the log shows the rule
  is not enough. Reason: no hook before evidence.
- Open: the version format of an installation from a branch. Decided: BR-8. Reason: exact, with no new state.
- Open: what the footer reads. Decided: the execution record of the work, the one the maintenance already uses, built
  by a script. Reason: the owner asked for the maintenance's pattern; no agent has to report a number.
- Open: how the circuit breaker meets the effort ladder. Decided: the breaker replaces the ladder's automatic raise
  to `high`; a higher effort, `xhigh` included, is the person's choice at the breaker, each round within 15 minutes.
  Reason: two rules for the same failure would contradict each other.
- Open: whether the maintenance's `/caw-promote qa` gains the review of the integration of BR-15. Decided: yes,
  through its layers, since the maintenance imports the product's rules and writes only its difference (BR-21).
- Open: how the product makes `@` a pointer outside `CLAUDE.md`, where Claude Code imports it natively. Decided: the
  convention in `AGENTS.md` and a session-start hook of the product that announces it with the rules index, as the
  maintenance does. Reason: a skill, a rule or an agent is not imported by Claude Code.
- Open: the duplicates that exist today. Decided: this request turns the session index into a wrapper and replaces the
  copies it finds in the rules it touches; any other duplicate found becomes a `ready` request, one per duplicate.
  Reason: a full sweep of every rule and script would double this request.
- Open: the acceptance criteria. Decided: AC-1 to AC-25, derived from the BRs. Reason: the plan brings the rules.

## At the end

Commit each step in the work clone. The promotion of the product stays the owner's decision after the merge.

---

## Execution

Branch `fix/product-urgent-fixes`, work `2026-12-08-product-urgent-fixes`, into `developer` by the owner's
`/caw-merge`.

- step1 (`18a9dab`), the `Stop` hook asks only the session that owns the clone; an unowned clone is a warning that
  never blocks; a resumed work records its new owner.
- step2 (`eb723a9`), `/request` commits each step record at once in `custom/`, so a merge of `custom/` is never
  blocked by a request running in another session.
- step3 (`b11e2c6`, `e350a63`, `3fe9b95`, `219779f`), the flow without `qa` for `custom/`, its POCs and its tools
  (kind `custom` of `git-flow.json`, `/promote main <target>`, `lib/flow-direct.sh`), the adoption of `developer` by
  `aiwp update` (`custom-repos.sh adopt`), the read-only copy `.work/custom-main/` (`custom-repos.sh main-copy`); the
  requests of `custom/` alone reach `main` with the direct promotion (`3fe9b95`); `/my-docker` starts each stack from
  the copy, with its `.env` and its data in the checkout (`219779f`, at this merge, once `my-docker` was on
  `developer`).
- step4 (`280b6b5`, `32de9cb`), the exact version of an installation (`aiwp.sh` `version --exact`, the manifest's
  `exact` and `ref`, `install.sh` `record_source`, the release notice).
- step5 (`2e8b0a2`, `6c2ac9b`), the usage log (`scripts/usage-log.py`, hooks on nine events, `run-cached.py` timing,
  the guards' notes, the deny rule of `logs/usage/`), `on --otel`.
- step6 (`be9843d`), `run-record.py` `--level`, `--class`, the signature and the footer; `operation-report.py`,
  `bug-report.py` and `/bug-report`; the footer in the skills.
- step7 (`51297ca`), `tests/caw-telemetry.py`, the maintenance's local receiver.
- step8 (`e915203`, `be19eab`, `7be1eff`), `scripts/flow-probe.py` in the product skills; `.claude/flow-probe.md` keeps
  the maintenance's difference.
- step9 (`f45b4a3`), test levels, environment limits, the subagent brief, the circuit breaker in place of the effort
  ladder, mid-work answers, the integration review of `/promote qa` (`a099fc5` aligns its help and messages).
- step10 (`5c5c37d`), the `@` pointer convention and `scripts/session-index.py`; `tests/caw-session-index.py` a
  wrapper.
- `2f4007e`, one rule for the end of an operation (`rules/operation-end.md`), out of about fifteen skills.
- `9df862f`, tests that run with no git and no bash, as the coverage image of the gate runs them.

Decisions taken while running: the session ran under the owner's rule of using what it implements (its levels, its
breaker, its briefs, its answers first); only real warnings reach the owner (a thing the session cannot solve, a hard
rule, a request that breaks a flow), so the warnings of the stage that were hypothetical or exactly what the request
asks (W-2, W-4, W-5 of the first board) were dropped. At this merge, `origin/developer` brought `/my-docker`, whose
start from the checkout contradicted the rule of the copy: AC-16 was implemented here (a `data` link in the copy to the
checkout's data folder; compose from the copy, `--env-file` from the checkout; a stack not on `main` yet refused until
promoted). The conflicts of `rules/rules.md` and `aiwp.sh` kept both sides (`17cd667`). Before phase 1, `origin/developer` had moved again (`status-panel-layout`,
`relay-network-sources`): its merge (`071f21e`) kept both sides of the help of `index status` and `index set --step`
(`aiwp-cmds.sh`, `index.py`, `scripts/README.md`) and of `docs/usage.md` (the route of a request of `custom/` alone and
the panel of `/new-request --status`). From then on, by the owner's order, the merge ran on the scripts of this
branch, not the root's: each test through this branch's `run-record.py` with its level, and its own new scripts used on
this work's real data. The footer (`run-record.py footer --work`), which the branch's `/merge` ends with, printed 500
lines for this work: 427 commands that are no test (git, the index, a lint) listed one by one and counted as failed
attempts. Fixed in `4227471`: a command with no level is only counted ("not a test") and is no attempt or class, as BR-19
asks of the failing tests; `--json` still lists every run; the footer of this work, 19 lines.

Deviations: `test-install` runs only in a terminal outside Claude Code: in a session the git facade refuses the tag of
its throwaway repository under the clone (`in_clone` of `guard_flow.py`).

Acceptance criteria:

- AC-1, AC-2, AC-3 proven: the `Stop` scenarios of `tests/aiwp-cmds/test-aiwp-cmds.sh`.
- AC-4 proven: the step records of `tests/aiwp-cmds/test-aiwp-cmds.sh`, `tests/aiwp-gate/test-aiwp-gate.sh` and
  `test_index.py`.
- AC-5, AC-6 proven: `tests/git-flow/groups/custom.sh`, `test_flow_direct.py`, `test_git_flow.py`, and the flow
  rehearsal; the test of a changed stack of `my-docker/` at the gate of `custom/` (BR-5): `CheckTests` of
  `test_my_docker.py` and `test_gate_of_custom_tests_a_changed_container_stack` of `tests/aiwp-gate/test-aiwp-gate.sh`.
- AC-7 proven: `tests/aiwp-update/test-aiwp-update.sh`, `tests/custom-repos/test-custom-repos.sh`.
- AC-8 proven: `tests/aiwp/test-aiwp.sh`, `test_bug_report.py`, and `tests/test-install.sh` (`checked out: v0.1.0
  (0.1.0)`).
- AC-9, AC-10 proven: `test_usage_log.py` (`test_off_writes_nothing`, `test_on_records_the_events_with_no_content`,
  `test_window_keeps_only_this_workspace`).
- AC-11 proven: `test_operation_report.py` (`test_ac11_the_entry_of_a_merge_and_the_same_numbers_again`).
- AC-12 proven: `test_bug_report.py` (`test_ac12_flag_off_text_version_operation_and_errors_with_no_secret_or_term`).
- AC-13 proven: `test_flow_probe.py` (`test_plan_added_board_ok`, `test_wrong_status_fails_exit_zero`).
- AC-14 proven: `tests/test-caw-telemetry.py` (`test_tool_result_kept_with_duration_and_no_content`,
  `test_server_binds_loopback`, `test_not_reachable_on_the_machine_address`).
- AC-15, AC-19, AC-21 proven by the rules (`rules/quality.md` "Test levels", `rules/models.md` "Brief" and "Circuit
  breaker", `rules/review.md`) and `test_run_record.py` (level, signature, footer).
- AC-16 proven with a fake docker: `test_my_docker.py` and `tests/my-docker/test-my-docker.sh` (the AC-16 cases),
  `tests/custom-repos/test-custom-repos.sh` (the `data` link). Not run against a real Docker engine.
- AC-17 pending: the rule and its record (`rules/quality.md` "Environment limits") are written; the skip on a recorded
  limit is a session's behaviour, with no script and no test.
- AC-18 proven: the rule (`rules/rules.md`), `test_usage_log.py` (`test_queued_messages_answered_or_not`) and
  `test_operation_report.py` (`test_ac11_the_entry_of_a_merge_and_the_same_numbers_again`, its `unanswered`). The qa
  of this merge found the operation report did not name a message left unanswered (a BLOCKER): fixed at this merge.
- AC-20 proven: `test_run_record.py` (the footer).
- AC-22 pending: the rule states it (`rules/models.md` "Circuit breaker"); no session stopped by a blocking failure
  here.
- AC-23 proven: `test_session_index.py` (`test_convention_line_present`,
  `test_at_in_a_sentence_or_code_block_is_no_pointer`).
- AC-24 proven: `tests/test-caw-session-index.sh` and `test_session_index.py` (`test_layer_applied`); the duplicates
  of the rules it changes moved to `rules/operation-end.md` (`2f4007e`). At this merge, a search of the product rules
  for sentences of 100 characters or more held by two files found four, recorded as the `ready` request
  `dedupe-rule-sentences` (`6a4d3e4`).
- AC-25 proven by the review of this merge: the contradictions it found were fixed (`5f2c6d3`, `494fb68`).

Checks, from the execution record of the clone: the flow rehearsal, the unit tests of the flow guard and the root
guard pass on `a099fc5`; `bash tests/test-caw-work.sh` pass on `a099fc5`; the session index, the receiver, the review
fixtures and the gate's own proofs pass on `ebf97a3`; `bash tests/test-install.sh` pass on `32de9cb`, run by the owner
in a terminal; the suites of `my-docker` and `custom-repos` pass on the AC-16 change; after the merge of
`origin/developer`, `bash tests/check.sh --part product --base origin/developer --i18n-pending` failed once on
`219779f` (the adoption warning test expected only its own change in `custom/`, where `aiwp update` now also writes
`custom/my-docker/`), fixed in `8ed5db9`, then passed on `8ed5db9`, and again after the fixes of the merge's findings,
on the clean tree that holds this block, with `tests/test-review-fixtures.sh` after `rules/security.md` changed. After the second merge of
`origin/developer` (`071f21e`, help text and docs only, against the merge git makes itself): level 1, the tests of what
it resolved, `test_index.py`, `test-aiwp-cmds.sh --only` `test_usage`, `test_a_step_record_is_committed_at_once` and
`test_index_status_passes_the_names_and_the_works`, and the lint of `index.py` and `aiwp-cmds.sh`, pass; after the
footer fix, `test_run_record.py` and the lint and coverage of its files pass; level 3, `bash tests/test-caw-work.sh`
(86 tests) and `bash tests/check.sh --part product --base origin/developer --i18n-pending` pass on `4227471`. `bash tests/test-install.sh` passed on `2f19a52`, run by the owner in a terminal. Then `origin/developer` moved a
third time (`real-warnings-only`, `product-first-maintenance-rule`, `maintainer-layer-conflicts`): its merge
(`d873249`) kept both sides of `rules/review.md`, its layer, `rules/git.md` (the warnings by case and the FIX level)
and the root `CHANGELOG.md`, and kept `product-first-maintenance-rule` in `doing/`, which git took for a rename of
that folder; `index check` OK. Level 3 again on `d873249`: `bash tests/test-caw-session-index.sh` (25 tests) and
`bash tests/test-review-fixtures.sh` (55 checks) pass. Phase 1 of this merge
(`bash tests/check.sh --merge --base origin/developer --i18n-pending`) runs on the commit that holds this block.

Findings of the merge: the qa found AC-18 unmet in the operation report (BLOCKER, fixed in `b41254c`); the review
found BR-5 unmet for a container stack at the gate of `custom/` (BLOCKER, fixed in `d3a8cd8`, `940b9e8`) and six
warnings, all fixed: the Execution block's AC-24, `CLAUDE.md`'s list of the root's product hooks, the section
`rules/security.md` cites, two changelog entries, and the route of a request of `custom/` alone in `docs/usage.md`
(`5f2c6d3`, `494fb68`, `6a4d3e4`). The return review approved both parts: the focused one found both BLOCKERs
fixed, each proven by a test that fails on the code before the fix; the light one found no regression of the fixes.
Its one note, `/merge` naming the stack check of the gate of `custom/`, was applied in `efc91a4`.

Warnings of the stage: W-1 fix in `3fe9b95` (the requests of `custom/` alone stayed in `dev`); W-3 accept (AC-16 not
verified while `my-docker` was not on `developer`), then delivered at this merge in `219779f`.

Left: AC-17 and AC-22 have no test; the translations of the changed READMEs and docs, at `/caw-promote qa`.
