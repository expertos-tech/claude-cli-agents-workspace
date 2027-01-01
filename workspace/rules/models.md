# models.md

## Models

- Allowed: `claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5`. The main session and `CLAUDE_CODE_SUBAGENT_MODEL` follow the `opus` alias. Agent files use the full ids; a call that accepts only aliases uses `opus`, `sonnet`, `haiku`.
- Fable: only the human activates it, in the main session, through `/model`. Never select or start it on your own, never as a fallback, never in a skill or agent file. A subagent runs on it only when the human expressly asks for one with Fable and an effort; the hook then asks the human to confirm.
- `rules/agents/settings.json` starts every session on `opus` with effort `medium`. The `PreToolUse` hook `scripts/guard-subagent-model.sh` denies a fork and a model outside the list, asks on Fable, and sets `opus` on a call that would inherit.
- The goal is the correct result at the lowest cost that keeps it. A model or an effort above the default of the table needs the human's approval; no rule or skill uses an effort above `high`, but the one the human chooses at the circuit breaker ("Circuit breaker"). Never `max`.
- Model unavailable: fall back only inside the allowed list, and say so in the delivery summary.

## Skills

- Every `rules/skills/*/SKILL.md` sets `model: claude-opus-5-5`, the main session's model, and an `effort`. Another model would re-read the whole session with no prompt cache.

## Subagents

| Task | Agent | Model | Effort |
| --- | --- | --- | --- |
| Functional gaps of a request | `requirements-analyst` | claude-opus-5-5 | high |
| A solution design, a definition left open, a hard-to-reverse decision | `architect` | claude-opus-5-5 | high |
| Implementation, refactoring and the tests of what it touched | `developer` | claude-opus-5-5 | high |
| Testing with no context: the tests against the rules, mutation, Bruno, Sonar, screens | `qa` | claude-opus-5-5 | high |
| Merge review and the review of the integration (`rules/review.md`) | `reviewer` | claude-opus-5-5 | by the base: `medium` into `developer` and for the integration of `/promote qa`; `high` for `/promote main` and `/bugfix` |
| Return review after fixes (`rules/review.md`) | `reviewer`, two in parallel | claude-opus-5-5 | `high` focused on the findings, `medium` light on the whole range |
| Code search, locating reuse | `code-explorer` | claude-sonnet-5-5 | medium |
| Web research: docs, versions, prices | `web-researcher` | claude-sonnet-5-5 | high |
| Documentation | `docs-writer` | claude-sonnet-5-5 | medium |
| Terraform and cost estimates | `infra-engineer` | claude-opus-5-5 | high |
| Reusable scripts in `scripts/` | `script-engineer` | claude-sonnet-5-5 | medium |
| Running checks and returning only the result lines | `verifier` | claude-haiku-5-5 | low |
| The line of diagnosis of an operation report, in the background (usage log on; `scripts/operation-report.py`); the rename trigger of a reply that records a session name | `general-purpose` | claude-sonnet-5-5 | medium |
| The context lines of a `/bug-report` (`scripts/bug-report.py context`) | `general-purpose` | claude-sonnet-5-5 | medium |
| The four analysts of `/normalize-projects` (read only) | `code-explorer` | claude-opus-5-5 (`model: opus` in the call) | high |

## Profiles

Each run works in one profile: `developer`, `architect`, `qa` or `reviewer` (their files in `rules/agents/`). A profile
sets behavior, responsibilities and skills, never the model, and lasts for the task, not for the rest of the session.

- One run, one profile; another profile enters only as a subagent, with a brief that carries none of the run's
  context. The main session runs its profile on its own model; a subagent keeps the table above.
- By skill: `/draft-prompt` none (it only organizes); `/new-request` the architect; `/request` the developer, following
  the `profile` of each step in the index ("Effort of a step"; none: the developer); `/merge` orchestrates (several
  works: a `developer` subagent per work), and its review is the reviewer's (`rules/review.md`); `/profile <profile>
  <task>` the profile given, for that task only.
- The qa and the reviewer never change what they judge: a BLOCKER they find goes back to the developer; a WARNING goes
  to the warnings board (`rules/git.md` "Waves"); a FIX the developer applies (`rules/review.md` "Findings").
- The specialist agents (`script-engineer`, `infra-engineer`, `docs-writer`, `code-explorer`, `verifier`,
  `web-researcher`, `requirements-analyst`) are no profiles: they stay as the table says.

## Circuit breaker

An investigation stops itself. A higher effort is the human's choice, here, never a raise by itself.

- A round is one hypothesis, one change or probe, and one run of the test. Rounds count per failure (the same test with the same error signature), never per run: the same violation in 36 projects is one failure. Each run goes through the execution record with its level (`rules/quality.md` "Test levels"), which keeps the signature, so the record counts the rounds of each failure (`run-record.py footer --json`, its `attempts`; the footer shows the attempts per test); a run stopped at the 15 minutes counts as a round. Each round changes its hypothesis; never the same one again.
- After two rounds without a fix, ask yourself "can I go on without it?":
  - Yes, it blocks nothing: isolate the failure by a skip with its reason written in the project (the test's own skip; a limit of the environment, `rules/quality.md` "Environment limits"), and put it in the warnings board (`rules/git.md` "Waves") with its evidence and the time spent; the closing board shows it as "not verified", never as passed. Never for a hard rule of security (`rules/security.md` "Hard rules").
  - No, but other fronts do not depend on it: work on them, and come back to it once, for a third and last round; that round failing makes it blocking.
  - In the flow of `/request`, nobody is asked: the session tries another cause, or leaves the failure with no proof and goes on; the closing board names it, and `/merge` lists the test again and enters nothing without it. The next line is for work out of that flow.
  - Blocking (everything depends on it, or no front is left): the execution stops and the human is asked through `/question`, a decision, with the scenario (what fails, where, the evidence, the rounds and the time spent), the impact (what is not delivered or not verified, and the risk of going on without it) and the suggestions (the hypotheses left and what each would cost), saying how many times the fix came back and the size of the fix left. Three choices: ignore it (a documented skip and a warning, and the work goes on), raise the effort (the work goes on at a higher effort, each round within the 15 minutes), or say how to go on.
- A raise the human chooses inside a step of a request in the index is recorded as the step's effort: `bash scripts/aiwp-cmds.sh index set <request> --step <id> effort=<e>`, which appends it to `history` and commits it at once in a temporary clone of `custom/`, pushed to its `developer`; never a lower effort.
- No round is counted for a failure of infrastructure, a service down, a lack of resources or a contradictory requirement: they follow `rules/quality.md` "Tests" (their class and evidence, never a change of the code to get around them).
- A wave stopped by a blocking failure writes the rounds, the evidence and the human's answer into the request's `## Stopped` section (`rules/git.md` "Waves").
- The stop at the third return review (`rules/review.md` "The return review") holds, and the breaker never gets around it: the first limit reached stops the flow.
- A delegated mechanical action (a suite, a script, a large search) runs at `low`, with the exact command in its brief, as the `verifier` does. Reading a file is never delegated.
- An effort the human gives (in the request or with `/effort`) holds for the step.

## Effort of a step

- A request's steps carry their `profile`, `model`, `effort` and `status` in the index (`steps`;
  `bash scripts/aiwp-cmds.sh index show <request>`), never in its file; an `adjustment` gives one `**Effort:**` line
  and no steps. `/new-request` writes them: `claude-opus-5-5` with `medium` by default, another model or effort only
  after the human confirms it (`rules/request-writing.md` "Effort"). `claude-haiku-5-5` never for a step with code;
  never Fable (only the human, by `/model`).
- The main session keeps its model, whatever the step. A step whose model is not the session's runs in a subagent of
  the step's profile (`rules/agents/<profile>.md`), with the step's model and effort in the call: the one exception to
  "one agent, no subagent" ("When to delegate"), only for that step. Several profiles: each in the order they act.
- A step on the session's model: at its start, say in one line the effort it asks for. The human sets the session's
  level with `/effort`; do not wait for it.
- Pass the effort of the step in every subagent call of that step. It replaces the default of the table above for that
  call. Two roles keep their own: `verifier` at `low`, with the exact command in its brief, and `reviewer` by
  `rules/review.md` ("When" and "The return review").
- A raise the human chooses at the circuit breaker is recorded through the script ("Circuit breaker"); `history` keeps every raise.
- No effort given (no steps and no `**Effort:**` line): the defaults of the table.

## When to delegate

- Default: one agent, no subagent ("Effort of a step" holds the one exception per step). A role existing in the table is no reason to use it: a subagent starts with no context and must gather what the session already knows.
- Delegate for: independent work that runs in parallel on disjoint files; a search whose output would flood the context; a review, which needs a context that did not write the code.
- A long, noisy check (a full suite, `scripts/validate.sh`) may run through `verifier`, which returns only the result lines.
- At most 4 subagents at once. Two writers on overlapping files run one after the other, or each in its own clone (`rules/git.md` "Work area").
- The `reviewer` runs after the implementation is complete, never beside the writer it reviews.
- Subagents never commit, merge or push: the main session does. The exceptions, in their own clones only, whose hooks push: in a merge done by hand, with no flow, a work subagent commits and brings its destination in (`rules/skills/merge/procedure.md` "Several works"); a project subagent of `/normalize-projects` commits (`rules/skills/normalize-projects/SKILL.md` "Several projects").

## Brief

A subagent does not see the conversation, and it reads no file to find its rules, its requirements or what changed: its brief carries them as text. The calling session is the one that reads: it reads each file of the subagent's profile once (its definition in `rules/agents/` and each file it points at with an `@<path>` line) and writes into the brief only the rules that apply to that subagent's task, never the whole set; subagents of one profile called together share that reading (four reviewers: one reading, not four). Its brief states:

```text
GOAL: <one sentence: the outcome, not the steps>
CONTEXT: <request summary, decisions already taken>
REQUIREMENTS: <the business rules (BR-n) and acceptance criteria (AC-n) it covers, as text>
RULES: <as text, only those that apply to its task: its test level, the smallest slice and the stop at the first failure, the 15 minutes (`rules/quality.md` "Test levels"), the environment limits of the project ("Environment limits"), the classes of failure ("Tests"), the circuit breaker; a reviewer, its questions and findings (`rules/review.md`)>
CHANGED: <what changed: the files with what changed in each, or the diff of that implementation>
TEST: <bash scripts/execute-before-commit.sh <clone path> <work branch>, run before every test run and before the commit of a change no test ran on, that change committed at once when those tests and the build pass: its output says what to test>
FILES: read=<the code and data it works on> change=<paths> do-not-touch=<paths>
CLONE: <absolute path of the clone in .work/clones/, when it changes files of a repo>
DONE WHEN: <checks that can be verified>
VERIFY: <the exact commands to run>
VERIFICATION: <auto|manual: the session's mode (`rules/quality.md` "Verification mode"), `assisted` passed as `auto`, never a box; left out of a `reviewer` brief>
RETURN: <the format below, at most 30 lines>
```

- The code and data it works on: by path, never pasted. Its rules, its requirements and what changed: as text, never a path to read them from.
- It decides how to work within them. When it needs more, it ends its run with `STATUS: needs` and `NEED:` (what it needs, and why); the calling session answers by resuming that same subagent with the information, never by starting another one from nothing.
- A subagent that runs a task heavy on CPU or GPU (graphics, 3D rendering) follows `rules/machine-load.md`: say so in the brief.

## Return format

```text
STATUS: done | partial | blocked | needs
CHANGED: <path> — <one line>
CHECKS: <command> → pass|fail
OPEN: <gaps, risks, questions for the human>
NEED: <with STATUS needs: what it needs to go on, and why>
```

- Never raw logs, whole files or diffs: cite `path:line`. A large artifact goes to a file, and the return gives its path.
- A number or a claim from a subagent that will go into a plan or a decision record: confirm it against the code or the log first.
