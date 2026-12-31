---
paths:
  - "**/*.{go,py,ts,tsx,js,jsx,mjs,cjs,sh,bash,java,kt,cs,rs,rb,php,swift,sql}"
---

# quality.md

## Design

- MUST NOT duplicate logic. Second occurrence: extract and reuse.
- MUST separate domains: business rules NEVER depend on transport, persistence, UI or vendor SDK types.
- One responsibility per module, class and function. Name by responsibility, not by layer jargon.
- Integrate each external system through one owner module with explicit inputs, outputs, errors and deadlines.
- Introduce an interface/port only when a second implementation exists or is required now (including a test double that cannot be built otherwise).
- PREFER composition over inheritance.
- Configuration via environment or service settings; NEVER as constants in code. Fail fast on invalid config at startup.
- Use explicit time zone for "today" and deadlines; inject the clock.
- Changing a contract others consume (port, endpoint, network, path): MUST update every consumer in the same change, including those outside the repo, or not change it.
- Before recreating a running service: MUST compare its config file with what is running. Another session may have changed the file.

## Functional quality patterns (apply when the trigger exists)

- Decision, validation or scoring output: MUST be explainable (what was compared, outcome, reason).
- Replacing a behavior that writes to external systems: MUST support shadow mode (external writes disabled, results compared).
- Event, message, webhook or retried operation: MUST be idempotent.
- Every external call: MUST have an explicit timeout. Retry only transient failures (timeout, 5xx), with backoff, inside the overall deadline. NEVER retry business errors.
- AI output: MUST be structured and schema-validated; NEVER parse JSON from free text. Use AI only where deterministic code cannot solve it.
- Projects: changing a model, provider or prompt: MUST run evals on a reference set first: the data the human sent, or one the session builds (`rules/security.md` "Test and example data").
- Development and staging MUST call simulators or test environments, NEVER production.
- Moving data: MUST copy, compare files and a fixed-time baseline before and after, check the destination's retention, and keep the original until the user confirms deletion.
- Projects: a total shown to the user: MUST be reconciled with its raw source for the selected period and filter before delivery.

## Input validation

- MUST validate at every boundary: API, CLI, events, files, environment, AI output.
- Validate type, format, range, size and batch limits before use. Reject unknown fields where the format allows.
- NEVER build queries or commands by string concatenation with external values.

## Tests

- Mandatory floor, every change, deterministic and with no model in the loop: the `secrets` check, and format and integrity of the changed files (lint or parse per file type, through `scripts/validate.sh`; in a project, the gate of `/merge` runs it). `scripts/check-workspace.sh` is the gate of the product repository, a maintenance tool: in an installed workspace it checks nothing and says so.
- Strategy: the session chooses how to test the change: reuse a script or test that exists, or write a check for this change. Never a test out of proportion to the risk.
- Checking a skill (`rules/skills/`): run its possible scenarios and a few error scenarios by following its steps. A scenario that acts outside its own temp files (a remote, a merge, a deletion) stays a human test.
- Shared library: a new test or script joins `scripts/` or `scripts/tests/` only with a concrete second use; a check for one task stays in that task (`rules/scripts.md`). NEVER a second mechanism for what an existing one already does.
- Everywhere: a check a human could do by hand (manual run of the app or a script, browser, visual, manual end-to-end, exploratory, manual acceptance, a screenshot, a console log) follows the session's mode ("Verification mode").
- `tools/` and `custom/pocs/`: only the floor and what `rules/rules.md` "Workspace layout" requires. The rest of this section applies to projects, unless a line says otherwise.
- `scripts/` and `docker/`: scenarios only: the possible paths, a few error paths, one regression test per defect found. No coverage gate, except Python under `scripts/`, whose tests run through `scripts/.coveragerc`.
- Projects: unit tests mandatory for every module whose kind of code has a unit-test convention in its ecosystem (application and library code, yes; a skill, a prompt or a Markdown file, no). They favor the changed behavior and the relevant regressions.
- Test of a rule that reads shipped data (world, catalog, parameters): MUST include a case on the real data file. Test of a parser of a message from an external system (webhook, connector, queue): MUST include a case on a real captured message: the tests run on it as sent, outside the repo, and the versioned fixture keeps its structure, types and formats, nulls, empty lists and fixed protocol values, with every personal or identifying value replaced by an invented one of the same type and format; the raw capture never enters a repo, a log or a report and is deleted once the fixture is written and the tests ran on it (`rules/security.md` "Test and example data"). NEVER only invented fixtures, because they hide values and types the real data has: a hand-made DocuSign Connect fixture hid that `pages` is a list or null, and the generic-docusign agent rejected every real envelope.
- Coverage MUST be >= 85% lines AND >= 85% branches per module, generated code excluded, measured once, at the gate. In Go, a module is a `go.mod`. Measure with the language's standard coverage tool.
- Exception for Go and bash, whose standard tools do not measure branches: the automatic gate is 85% lines. In Go, the `developer` also lists every decision and error path with its test, and `reviewer` checks the list.
- Everywhere, a work session (a wave of a request, a fix, a warning fixed): the developer only (1) makes sure it compiles; (2) tests what `scripts/execute-before-commit.sh` names, as its output says, with coverage where a unit test is possible; (3) makes sure what it did works and, at least, that nothing that worked before the session began was lost or broken; (4) makes sure nothing changed beyond the request and the human's decisions; (5) makes sure the scope did not grow without the human asking; (6) never chases hypothetical, extremely rare errors. Its tests are those of levels 1 and 2 ("Test levels"); the test of the difference (what `scripts/execute-before-commit.sh` names with the base) runs at `/merge` or at the gate of `/bugfix --merge`, with the review, because a merge can bring code nobody tested yet.
- Everywhere, where a proof runs: a fix or an improvement is validated and tested while it is implemented, in the request that makes it, by the tests of the project or script it changes and of what calls it. Those tests stay as the tool of the next change to the same thing; they never become a mandatory run of a request, a merge, a promotion or a fix that does not change it. Running `/merge`, `/promote` or `/bugfix` is use, not development: what refuses there is a guard or a deterministic validation, never a test of the flow run again. Two examples: a request that changes the merge (`scripts/aiwp-cmds.sh`, its gate) runs what `scripts/execute-before-commit.sh` names for its changes and is delivered on `developer`; a request that changes nothing of the merge runs none of them by running the merge. A project's `/merge` runs the project's tests: they are the proof of the request that changed the project.
- Everywhere: during the work, what to test is what `scripts/execute-before-commit.sh` names ("Test levels"), and nothing more: a proof, a suite or the gate that a request, a step, a plan or a brief lists on its own does not widen it; when they differ, the script prevails. The one addition is a test the person asks for, in the words of the request or during the work (`Tests: the library's tests.`): it runs too, even with no code changed, and not again on the same content. In `/request` it joins the list of the tests. After a failure: find the exact test and step, classify it, fix it, and run that test alone, in its smallest slice. The test of the difference (what the script names with the base) happens once, at the gate, and the check ledger reuses what still holds (`rules/scripts.md`); it runs again only when a fix invalidates earlier results or the state prevents a safe resume. The whole suite of a project runs only at `/promote main`.
- Everywhere: a failure of environment, infrastructure or an unstable test is not a code defect: report its class and evidence, and NEVER change the code under test to get around it; an unstable test is fixed in the test itself.
- Everywhere: NEVER a test of a test, unless a concrete reliability reason of the test infrastructure is written in the delivery summary.
- Everywhere: extreme cases (concurrency, `kill -9`, many writers) run only when the request names them, after a real defect, or on a change to that module's lock code. They stay out of the default run.
- Promotions, one rule for every language and framework (git-flow BR-20, "Test levels"): `/promote qa` builds the commit `qa` gets in each repo it promotes, publishes the candidate, and then runs on that candidate the complete test of the difference from the previous `qa` to it, with the review of the integration (`rules/review.md` "When"); a defect it finds is fixed by `/bugfix qa` from that candidate. `/promote main` runs the full suites, proportional to the change: each repo changed since its last production version, the repos it affects (the graph, `scripts/flow-deps.py`) and their dependencies, never one neither changed nor affected; every suite runs, a failing one does not stop the others, the results are consolidated at the end, and nothing reaches `main` while one fails. A defect either finds before its publication is fixed inside the promotion when the person decides so, and the proof runs again on the commit with the fix (`rules/skills/promote/SKILL.md` "What a promotion finds"). A fix of `qa` or `main` (`/bugfix --merge`) runs, at the gate of each clone, the build and the tests `scripts/execute-before-commit.sh` names with the base `origin/qa` or `origin/main`, then the build of the commit it publishes (the version commit adds only the version and the changelog); a step of its way down that needs a person, the build and the tests the script names with the base of the branch below, the merge committed, run by `aiwp-cmds.sh prove`: the fix and what an adaptation touched, with no review (a step that needs none goes down in the publication's push, with no test of its own). Each on the exact commit, in a temporary worktree, never the checkout.
- Script suite: at most 60 s. Full gate: at most 3 min. A changed gate script or shared library runs only the suites that depend on it (`scripts/check-workspace.sh` `suite_inputs`), NEVER every suite. `scripts/check-workspace.sh` prints the time of each check.
- Every acceptance criterion MUST have at least one automated test that proves it; when only the running system can show it: one check under "Verification mode". Reference the criterion id (`AC-n`) in the test name or doc comment.
- Each rule gets passing and failing cases.
- Tests MUST be deterministic and isolated: injected clock, seeded randomness, no shared mutable state, no network to real services.
- Choose test doubles (fake, stub, mock, contract test) per risk and dependency; record the strategy in `docs/` when non-obvious.
- Integration tests use controlled dependencies, isolated data and cleanup.
- Test data: the data the human sends, as sent; none sent: the session builds its own (`rules/security.md` "Test and example data").
- Tests that start containers or bind ports MUST isolate each run: unique project name, free ports, own network; cleanup removes only its own resources. NEVER a fixed shared name: simultaneous sessions destroy each other's run.
- A check that passes on empty results proves nothing: assert behavior with fixtures and confirm it fails when the bug is restored.
- Intermittent failure: MUST find the cause and keep its logs. NEVER rerun until green.

## Test levels

Tests run in four levels, and the production closes them. Each test command of a work runs through its execution record with its level (`bash scripts/aiwp-cmds.sh run <work>/<clone> --level 1|2|3|4|production -- <command>`; `python3 -I -B scripts/run-record.py --help`), which keeps its duration and result, so the record keeps each run with its level (`run-record.py footer --json`), a run of level 2 before the implementation ends included, and the footer shows each test with its result, attempts and time. The clone stays untouched while a test or a proof runs: a recorded command whose clone changed meanwhile (a file written, a commit made) ends with a line naming the files, and its result is no proof; the next change waits for its end or goes to another clone.

| Level | When | What runs | Who judges |
| --- | --- | --- | --- |
| 1, the work | during the work, after each change | what `scripts/execute-before-commit.sh` names for the change; a change with a screen, a browser driven by Claude, within the session's mode ("Verification mode") | the session |
| 2, the matrix | only where the change has a matrix, at the end of the implementation or of a wave, once | the tests `scripts/execute-before-commit.sh` names, across that matrix (each browser, width, project and version they cover); with no matrix (a script, a document), nothing beyond level 1; never a whole suite, never the gate | the session |
| 3, the merge | `/merge` into `developer`; the gate of `/bugfix --merge` into `qa` or `main` | the test of the difference: the build and what `scripts/execute-before-commit.sh` names with the base (`origin/developer`; a fix, `origin/qa` or `origin/main`), the gate (`rules/git.md` "Gate") | the merge's review, `claude-opus-5-5`, effort `medium`; a fix, `high`, one review of all its clones before any push, and none on its way down (`rules/review.md`) |
| 4, the integration | `/promote qa`, once the candidate is published | each merge reviewed its own work, so this level proves that everything works together: the complete test of the difference from the previous `qa` to the commit promoted, run on the published candidate (its commands recorded with `--level 4`) | one review of the integration, `claude-opus-5-5`, effort `medium`; a defect goes to `/bugfix qa` from that candidate, whose `/bugfix --merge` runs it to its end: a new candidate on `qa`, and its way down to `developer` (a step resolved in its clone is proven by the tests the script names) |
| The production | `/promote main`, and only there | the whole unit suite of each project and the complete validation of the code (the full suites, "Tests"; its commands recorded with `--level production`) | the final review, `claude-opus-5-5`, effort `high` |

- Deterministic tests first, and the result depends only on them: the difference, the review of the code, the quality and the standards of that application, script, document or file, the build, and the unit tests where the stack has them. A model runs only where it makes a difference.
- A step of a request with more than one step: its level 2 is narrowed to what the step changed, `base..HEAD` of each clone (the `base` `step start` recorded, `rules/git.md` "Waves"), and what calls it; what earlier steps changed was proven when they closed.
- The smallest slice: a failing test runs again in the smallest slice that reproduces it (one browser, one width, one project, one version, the test that failed: `--only`, `pytest --lf`, `go test -run`, `vitest --changed`), and an investigation stops at the first failure (the runner's fail-fast option: `-x`, `--bail`, `-failfast`).
- A test run during the work (levels 1 and 2) takes at most 15 minutes: one that passes them is stopped (`timeout 15m <command>`), counts as a round of the circuit breaker (`rules/models.md` "Circuit breaker"), and its slice is cut smaller.
- A run stops at an identical failure repeated across a matrix (the same test with the same error signature of the record, in several browsers, projects or versions) and shows it once, with its count.
- Every failure is classified (code, environment, infrastructure, unstable test: `--class` of the record, or `python3 -I -B scripts/run-record.py classify`) before anything runs again. A limit of the environment: "Environment limits".

## Environment limits

A limit of the environment found by a test (a browser that crashes in a container, an API a headless browser lacks) is recorded once in the project, and no later run or session probes it again on the same environment.

- The record is `docs/environment-limits.md` in the project's repository (a project whose documentation lives elsewhere: the same file there, named in its README "How to test"), committed with the work that found it, one row per limit:

  | Skipped | Why | Tested by hand | Environment |
  | --- | --- | --- | --- |
  | the cases, as the runner names them (`e2e/upload.spec.ts`, the `webkit` project) | the limit and its evidence, one line | who tests it by hand, and how | the version it failed on: the image (tag and digest), the browser, the runtime |

- Before a suite runs, at any level, the session reads that file and compares each row's environment with the one in use (the image's digest, the `--version` of the browser and of the runtime). The same version: those cases are skipped, with the recorded reason (the runner's skip or filter option), and named in the delivery as skipped, never as passed; no run probes them. Another version: they run again; passing, the row goes away; failing on that environment, the row takes its version.
- Only a limit of the environment goes there, once its failure is classified so; a failure of the code never does.

## QA

The `qa` profile (`rules/agents/qa.md`) tests with no context of the work; when it runs: `rules/review.md` "QA at the merge", and a step of `/request` whose `profile` in the index names it. It knows every tool below and uses the ones that serve; none is mandatory every time, and what the project already has comes first. Mutation testing and the reading of tests complement the coverage gate above; they never replace it.

- Mutation testing (Stryker, PIT, mutmut, gremlins, cargo-mutants, through the project's own toolchain): always in a temporary copy of the clone, `python3 -I -B scripts/qa-copy.py copy <clone>` (no remote, no hooks), removed at the end (`remove`); what the tool installs or writes there dies with it. Limited to the difference: `scope <copy> --base <ref> --tool <tool>` gives the argument, native where the tool can (Stryker.NET `--since`, gremlins `--diff`, cargo-mutants `--in-diff`), else a deterministic list from `git diff`: lines for Stryker JS, the changed functions and methods for mutmut (mutant name globs), the changed classes with their unchanged methods excluded for PIT (`excludedMethods`; line level needs a paid plugin, never used); a tool that runs from a subfolder (a monorepo's `backend/`) gets `--path <subfolder>`, so its paths and module names are relative to it. `scope` exit 4, no eligible change in the difference: mutation is N/A, said in the summary. The tool run on an eligible scope that generates no mutant: mutation did not run, a WARNING, never a clean result. `snapshot <clone>` before and `verify <clone> <digest>` after: no file of the clone changes; a change found is a BLOCKER of the run, never cleaned in silence.
- Bruno: the CLI on the workstation, never in Docker, only when the project has a collection. A compatible `bru` already installed is used; none: the install command (`npm install -g @usebruno/cli`) goes to the human for authorization.
- Sonar: optional, the local stack of `scripts/sonar.sh` (`up` when needed, `scan --path <the copy>`, `down` after); never SonarCloud or another external service with private code. Its absence never stops a request or a release, unless the project requires it. A machine requirement (`sonar.sh check`, exit 4: Linux limits, memory) is never changed by the agent: Sonar stays out with a WARNING carrying the command the human runs in a terminal outside Claude.
- Screens: Claude in Chrome in an interactive session, a subagent included, on a browser of this computer ("Verification mode"); with none (headless), the check is the human's. No Playwright fallback.
- Installing a tool: on first use, only for the project's stack, with the human's authorization; never again when a compatible version exists; no QA container left running with no use.
- A tool in a container blocked by a Docker network conflict (`scripts/docker-network.py guard`, exit 3) is a WARNING (case 1 of `rules/security.md` "Warnings"); any other Docker failure is a failure of infrastructure ("Tests").
- The qa returns results and evidence, never a fix. Its findings follow `rules/review.md` "Findings": a BLOCKER goes back to the developer, a WARNING to the warnings board, a FIX to the developer.

## Test seed

- A project with a database SHOULD, strongly recommended, have a test seed: one command that rebuilds the database from nothing with invented data (`rules/security.md` "Test and example data"), named in the README "How to test". Each task's Docker copy (`aiwp-cmds.sh up <work>/<clone>`) then starts with its database rebuilt, and its volumes can be thrown away freely. `/normalize-projects` reports a project without one as a gap.

## Verification mode

Who runs a check a human could do by hand (running the app, a browser, a screenshot): the agent (`assisted`, `auto`) or the human (`manual`). `/pilot` sets it.

- Every session starts in the installation's default, which the start context names in one line (`Pilot mode: ...`): `assisted` until the person runs `/pilot auto`, which makes `auto` the default; `/pilot assisted` makes it `assisted` again. `manual` is a choice of the session only, never a default. `/pilot` turned off in `custom/rules-config.json`: `auto`. After a `/clear` or a compaction the start line comes again with the default; a `/pilot` of this session (its last `Verification mode:` line) wins over it.
- `assisted`: everything of `auto`, plus the boxes of `rules/assisted.md`, read in full at the session start. It changes only what the agent says; every rule, hook and gate stays as in `auto`. A subagent's brief carries `auto`.
- A skill or rule that routes a test to the human by name (e.g. `/normalize-projects`, which tests the branch with the human) wins over `auto` and `assisted`.
- Both modes: the agent runs unit tests, coverage, lint, format, `secrets` and `scripts/validate.sh`. Never hand them to the human.
- `auto`: the agent runs every check the delivery needs, visual ones included, with the browser tool the session has, and asks the human nothing. Before the first visual check, confirm the browser is on this computer (Claude in Chrome: `list_connected_browsers`, the one in use with `onThisComputer`, else `isLocal`): a browser of another computer cannot reach this machine's local addresses, so with several connected and none of this computer in use, ask the human which one, never pick it, and never take a page that does not load there for a defect. Then open the app's local address and confirm the page loads.
- `auto`, exception: what the agent must not or cannot do alone goes to the human as a `manual` item, with the reason: a login with a real credential, a physical device, a remote, a deletion, a tool that is not available.
- `auto`, a failing check: its rounds follow the circuit breaker (`rules/models.md` "Circuit breaker").
- `manual`: once the automatic checks pass, give the human a numbered list, one item per change: what changed, where to see it, short steps with the command ready to copy, the expected result and what to send back. Then wait.
- `manual`, a return that asks for a change: change only what it asks. The delivery closes when every item is ok, when the human asks to finish (switch to `auto` for the rest), or when the human waives an item (list it as not verified).
- The delivery summary names the mode and, per check, who ran it and the result.
- The checks of a delivery run on the task's Docker copy (`bash scripts/aiwp-cmds.sh up <work>/<clone>`, its own group and ports), never on the final stack; the closing board gives its addresses and one test item per acceptance criterion (`rules/git.md` "Waves").

## Readability

- Short functions, low nesting, low cognitive complexity. Extract a named function instead of adding a comment.
- One way to do the same thing inside a project; follow the existing pattern before introducing a new one.
- Linter and formatter configured per project, run in CI and locally; zero errors to finish.
