# models.md

## Models

- Allowed: `claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5`. The main session and `CLAUDE_CODE_SUBAGENT_MODEL` follow the `opus` alias. Agent files use the full ids; a call that accepts only aliases uses `opus`, `sonnet`, `haiku`.
- Fable: only the human activates it, in the main session, through `/model`. Never select or start it on your own, never as a fallback, never in a skill or agent file. A subagent runs on it only when the human expressly asks for one with Fable and an effort; the hook then asks the human to confirm.
- `rules/agents/settings.json` starts every session on `opus` with effort `medium`. The `PreToolUse` hook `scripts/guard-subagent-model.sh` denies a fork and a model outside the list, asks on Fable, and sets `opus` on a call that would inherit.
- The goal is the correct result at the lowest cost that keeps it. A model or an effort above the default of the table needs the human's approval; no rule or skill uses an effort above `high`, but `xhigh` of the effort ladder ("Effort ladder"), which the human grants at that moment. Never `max`.
- Model unavailable: fall back only inside the allowed list, and say so in the delivery summary.

## Skills

- Every `rules/skills/*/SKILL.md` sets `model: claude-opus-5-5`, the main session's model, and an `effort`. Another model would re-read the whole session with no prompt cache.

## Subagents

| Task | Agent | Model | Effort |
| --- | --- | --- | --- |
| Functional gaps of a request | `requirements-analyst` | claude-opus-5-5 | high |
| A solution design, a definition left open, a hard-to-reverse decision; the rules of a loose request | `architect` | claude-opus-5-5 | high |
| Implementation, refactoring and the tests of what it touched; the ladder's step at `high` | `developer` | claude-opus-5-5 | high |
| Testing with no context: the tests against the rules, mutation, Bruno, Sonar, screens | `qa` | claude-opus-5-5 | high |
| Merge review (`rules/review.md`) | `reviewer` | claude-opus-5-5 | by the base: `medium` into `developer`; `high` for `/promote main` and `/bugfix` |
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
  the `profile` of each step in the index ("Effort of a step"; none: the developer); `/merge` orchestrates, and its review is the
  reviewer's (`rules/review.md`); `/profile <profile> <task>` the profile given, for that task only.
- The qa and the reviewer never change what they judge: a BLOCKER they find goes back to the developer; a WARNING goes
  to the warnings board (`rules/git.md` "Waves").
- The specialist agents (`script-engineer`, `infra-engineer`, `docs-writer`, `code-explorer`, `verifier`,
  `web-researcher`, `requirements-analyst`) are no profiles: they stay as the table says.

## Effort ladder

The developer's effort for an item that does not get fixed. An item is one failing check, test or finding.

| Step | Rule |
| --- | --- |
| Start | The effort in effect (`medium` by default). Started at `high` or above: no step to `high` |
| 2 failed fix attempts of the item | A `developer` subagent at `high`; its brief carries the item and each attempt, with its cause and its change of approach |
| 2 more failed | Stop and ask the human for `xhigh` |
| `xhigh` granted, 2 more failed | Stop for good: the evidence and the approaches tried go into the request's `## Stopped` section (`rules/git.md` "Waves") |
| `max` | Never through the ladder |

- Each attempt changes its approach; never the same strategy again.
- A raise of the ladder inside a step of a request in the index (the `developer` subagent at `high`, the `xhigh` the
  human grants) is recorded as the step's effort:
  `bash scripts/aiwp-cmds.sh index set <request> --step <id> effort=<e>`, which appends the raise to `history` and
  commits it at once in `custom/`; never
  a lower effort.
- The counter belongs to the item, whatever the session, context or subagent: `.work/clones/<work>/attempts.json`, kept
  only through `python3 -I -B scripts/attempts.py`. Before a fix of an item, `next <work> <item> --start <effort in
  effect>` says the step; after it, `record <work> <item> --effort <e> --cause <c> --approach <a> --result
  failed|fixed [--class ...]` (a repeated approach is refused); the human's grant of `xhigh`, `grant <work> <item>
  xhigh`; exit 3 is the stop. A work with no folder (no clone): the request's file, under `## Attempts`, by hand.
  Starting the request over or `close <work>` deletes the work folder, and so the counter; a stop copies
  `show <work> <item>` (a markdown table) into `## Stopped`.
- No attempt is counted for a failure of infrastructure, a service down, a lack of resources or a contradictory
  requirement: they follow `rules/quality.md` "Tests" (their class and evidence, never a change of the code to get
  around them).
- The stop at the third return review (`rules/review.md` "The return review") holds, and the ladder never gets around
  it: the first limit reached stops the flow.
- A delegated mechanical action (a suite, a script, a large search) runs at `low`, with the exact command in its brief,
  as the `verifier` does. Reading a file is never delegated.
- An effort the human gives (in the request or with `/effort`) wins over the ladder.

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
- The ladder raises the step's effort through the script ("Effort ladder"); `history` keeps every raise.
- No effort given (no steps and no `**Effort:**` line): the defaults of the table.

## When to delegate

- Default: one agent, no subagent ("Effort of a step" holds the one exception per step). A role existing in the table is no reason to use it: a subagent starts with no context and must gather what the session already knows.
- Delegate for: independent work that runs in parallel on disjoint files; a search whose output would flood the context; a review, which needs a context that did not write the code.
- A long, noisy check (a full suite, `scripts/validate.sh`) may run through `verifier`, which returns only the result lines.
- At most 4 subagents at once. Two writers on overlapping files run one after the other, or each in its own clone (`rules/git.md` "Work area").
- The `reviewer` runs after the implementation is complete, never beside the writer it reviews.
- Subagents never commit, merge or push: the main session does.

## Brief

A subagent does not see the conversation. Its brief states:

```text
GOAL: <one sentence: the outcome, not the steps>
CONTEXT: <request summary, acceptance criteria, decisions already taken>
FILES: read=<paths> change=<paths> do-not-touch=<paths>
CLONE: <absolute path of the clone in .work/clones/, when it changes files of a repo>
DONE WHEN: <checks that can be verified>
VERIFY: <the exact commands to run>
VERIFICATION: <auto|manual: the session's mode (`rules/quality.md` "Verification mode"), `assisted` passed as `auto`, never a box; left out of a `reviewer` brief>
RETURN: <the format below, at most 30 lines>
```

- Point to files by path; never paste content the subagent can read.
- A subagent that runs a task heavy on CPU or GPU (graphics, 3D rendering) follows `rules/machine-load.md`: say so in the brief.

## Return format

```text
STATUS: done | partial | blocked
CHANGED: <path> — <one line>
CHECKS: <command> → pass|fail
OPEN: <gaps, risks, questions for the human>
```

- Never raw logs, whole files or diffs: cite `path:line`. A large artifact goes to a file, and the return gives its path.
- A number or a claim from a subagent that will go into a plan or a decision record: confirm it against the code or the log first.
