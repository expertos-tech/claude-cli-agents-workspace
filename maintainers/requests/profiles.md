# Functional request: specialized profiles for each run

**Project:** claude-cli-agents-workspace

This prompt is a development environment; our only concern is the security of the data.

**State:** ready. **Where it runs:** a work clone of this repository; it changes the product (`workspace/rules/agents/`,
`workspace/rules/models.md`, `quality.md`, `review.md`, the skills `new-request`, `request`, `merge` and the new
`profile` ones, `workspace/templates/request.md`, `scripts/rules-config.py`, `aiwp update`, `workspace/CHANGELOG.md`)
and the maintenance (`.claude/agents/`, the `caw-` skills, `tests/check.sh` caw-layers). Design and the owner's
decisions D-1 to D-12 and N-1 to N-8: `maintainers/plans/profiles.md` (pt-BR), approved on 2026-12-02. Round 1,
after the first release.

## 1. Objective

Each run works in one specialized profile: developer, architect, qa or reviewer. A profile defines behavior,
responsibilities and skills, never the model, and lasts for the task, not for the rest of the session. Review and qa
always run with no context of the work and never change what they judge: a BLOCKER they find goes back to the
developer, and the rest goes to the warnings board. The same holds in the product and, through the `caw-` versions, in the maintenance.

## 3. Business rules

- BR-1: Four profiles, as agent files of `rules/agents/`: `developer` (was `implementer`), `architect` (widened), `qa`
  (was `test-engineer`) and `reviewer` (widened), each with its role, posture, what it never does and its starting
  effort (plan, section 3). One run, one profile; other profiles enter only as subagents. The main session runs a
  profile on its own model; subagents keep the model table of `models.md`, the Fable rule and the
  `guard-subagent-model` hook as they are. The specialist agents stay as they are. No capability is lost: the
  `implementer`'s refactor mode, its never editing `CHANGELOG.md`, its brief's change list and its tests of what it
  touched; the `test-engineer`'s tests for an acceptance criterion with none and its AC-n → test list (now the
  developer's, the qa points at the gap); the `architect`'s decision records; the `reviewer`'s never editing and its
  authorizations. The rules around them stay too: the coverage gate of `quality.md` (85% lines and branches), which
  mutation testing and the reading of tests complement and never replace; subagents never commit, merge or push; the
  `verifier` at `low` with the exact command.
- BR-2: The developer's effort ladder. It starts at the effort in effect (`medium` by default; started at `high`, no
  step to `high`). Two failed fix attempts of the same item: a developer subagent at `high`, its brief carrying the
  item and each attempt with its cause and its change of approach. Two more failed: stop and ask the human for
  `xhigh`. Granted and two more failed: stop for good, with the evidence and the approaches tried in the request's
  `## Stopped` section. Never `max`. Each attempt changes its approach. The counter belongs to the item, whatever the
  session, context or subagent: kept under the work folder `tmp/work/<work>/`, reset when the request starts over,
  copied to `## Stopped` on a stop. An infrastructure failure, a service down, a lack of resources or a contradictory
  requirement takes no attempt. The stop at the third return review holds, and the ladder never gets around it; the
  first limit reached stops the flow. A delegated mechanical action (a suite, a script, a large search) runs at `low`
  with the exact command; a file read is never delegated. An effort the human gives wins.
- BR-3: `/profile <profile> <task>` runs the task in exactly one profile (an unknown or a second profile: refused),
  in the main session, and ends with the line "profile `<x>` ended"; it recommends a new session. `/profile reviewer`
  says it is not a gate approval and, in the session that wrote the code, not an independent review. The shortcuts
  `/profile-dev`, `/profile-architect`, `/profile-qa`, `/profile-reviewer` call it and carry
  `disable-model-invocation: true`.
- BR-4: `/new-request` runs as the architect: it treats the ideas as a hypothesis and proposes the best solution, even
  a different one, as improvements and decisions the human decides; it never imposes one. The request template gains
  a `Profile` column in "Steps and effort". `/draft-prompt` does not change: it only organizes. `/request` runs as the
  developer and follows the `Profile` column (none: the developer); it calls the qa to test and the architect for a
  definition left open, each with a brief with no context; the request is the law, and a divergence of the architect
  goes to the warnings board. A loose request with no request file: before any code, an architect subagent writes its
  business rules and acceptance criteria into the request file; they are shown to the human, and in autonomous work
  the work goes on and they reach the closing board.
- BR-5: `/merge` keeps one formal review per merge, by the reviewer with no context: effort `medium` into `developer`
  (the range), `high` into `main` (since the last tag). The reviewer may call any profile in subagents of its own,
  with briefs carrying none of its context, within the limits of today (at most 4 subagents at once, model and effort
  explicit, the hook); a qa it calls calls no other profile. The developer answers each finding: fix, or dispute with
  evidence; a dispute goes to the human with both positions. BLOCKER and WARNING keep their meaning and the closed
  list of `review.md`; the review weighs probability, impact, concrete evidence, the requirements, the real conditions
  and the cost of not fixing: a theoretical case is a WARNING; a rare case with a concrete scenario and a severe impact
  (data loss, a vulnerability, a duplicated financial operation) is a BLOCKER within the items that exist. Nothing with
  valid evidence for the same state of code, configuration and environment runs again.
- BR-6: The qa works with no context: its brief carries the business rules and acceptance criteria, how to run, the
  addresses of the Docker copy, the range and the paths, and never the developer's summary, tests or claims. It may
  read code, tests screens, runs tools and returns results and evidence, never a fix. It enters during `/request` when
  the `Profile` column says so; into `developer` when the range changes code with business rules or their tests (never
  for documentation or configuration only), reading whether the tests protect the changed rules, with no mutation; into
  `main` when the release holds such code, with mutation testing on the most important business rules of the release's
  difference only, and Sonar, Bruno and screens when the project has them. The summary says why it ran or not. What
  the qa finds follows the review's levels: a BLOCKER goes back to the developer, a WARNING to the warnings board for
  the human to decide.
- BR-7: QA tools, none mandatory every time, what the project already has first:
  - mutation testing (Stryker, PIT, mutmut, gremlins, cargo-mutants) always in a temporary copy of the clone,
    discarded at the end, limited to the difference (natively where the tool can, else a deterministic list taken from
    `git diff`); no file of the clone changes;
  - Bruno CLI on the workstation, never in Docker;
  - Sonar optional, a local SonarQube container started when needed and stopped after, its scanner reading the
    temporary copy; its absence never stops a request or a release unless the project requires it;
  - screens with Claude in Chrome in an interactive session; with none, the check is the human's (verification mode);
  - installed on demand, only for the project's stack, with the human's authorization, never reinstalled when a
    compatible version exists, no idle container, never an external service with private code;
  - a machine requirement (Sonar's Linux limits) is never changed by the agent: the tool stays out with a WARNING and
    the command the human runs in a terminal outside Claude;
  - a tool in a container blocked by a Docker network conflict is a WARNING; any other Docker failure follows the
    infrastructure rules of today.
- BR-8: `aiwp update` migrates the names: in `custom/rules-config.json`, `implementer` → `developer` and
  `test-engineer` → `qa`, keeping every setting and exclusion; idempotent; old and new name together are merged with a
  warning; an own agent with a new name is a warning of conflict and is never overwritten; the old agent files leave
  the installation; `reviewer` and `verifier` stay in the mandatory core. A request with no `Profile` column runs with
  the developer.
- BR-9: The maintenance keeps parity: `.claude/agents/{developer,architect,qa,reviewer}.md` become layers (a first
  line to read `workspace/rules/agents/<name>.md`, then "Mapping" and "CAW rules"), checked by caw-layers, which ends
  the duplicated reviewer text; `/caw-profile` and its shortcuts are layers over the product skills; `/caw-new-request`,
  `/caw-request` and `/caw-merge` follow BR-4 and BR-5, with the maintenance's own permissions.

## 4. Acceptance criteria

- AC-1: Given an installation, when its agents are listed, then `developer`, `architect`, `qa` and `reviewer` exist,
  `implementer` and `test-engineer` do not, and the model table, the Fable rule and the hook are unchanged.
- AC-2: Given an item failing twice at `medium`, when the developer goes on, then a subagent at `high` takes it with
  the attempts in its brief; after two more failures it asks for `xhigh`; with `xhigh` granted and two more failures it
  stops with the evidence in `## Stopped`; a failure classed as infrastructure adds no attempt; a new session on the
  same work keeps the count.
- AC-3: Given `/profile architect qa` or an unknown name, then it is refused; given `/profile reviewer` in the session
  that wrote the code, then it says it is no gate approval and no independent review.
- AC-4: Given a loose request in a session, when `/request` starts, then a request file with business rules and
  acceptance criteria written by an architect subagent exists before any code change.
- AC-5: Given a merge into `developer` that changes only documentation, then no qa runs and the summary says why;
  given one that changes a business rule, then the qa runs with a brief holding no summary of the developer.
- AC-6: Given a release whose difference changes two business rules, when the qa runs mutation testing, then only the
  changed code is mutated, in a temporary copy, and the clone has no changed or new file after it.
- AC-7: Given the reviewer of a merge, when it needs a proof, then it calls a qa subagent itself and its verdict cites
  the result; given a finding the developer disputes, then the human sees both positions.
- AC-8: Given a Linux host without Sonar's limits, when the qa would run Sonar, then it does not, the summary has a
  WARNING with the `sysctl` command for the human, and nothing on the machine changed.
- AC-9: Given an installation of the previous version with `test-engineer` excluded in `custom/rules-config.json`,
  when `aiwp update` runs twice, then `qa` is excluded, the file is the same after the second run, and an own agent
  named `qa` was not overwritten.
- AC-10: Given the maintenance, when `tests/check.sh` runs, then the four agent layers and the `caw-profile` skills
  pass caw-layers, and a layer whose product file is missing fails.

## 7. Out of scope

- Changing the model table, the Fable rule or the `guard-subagent-model` hook.
- Checking or installing QA tools at install or update time.
- A Playwright fallback for screens with no Chrome.
- Mutation testing on merges into `developer`.

## 11. Steps and effort

| Step | Profile | Effort | Why |
| --- | --- | --- | --- |
| 1. The four profiles, the ladder and its counter in `models.md`, the rename in every reference | developer | medium | rules and agents text |
| 2. QA: the rules of `quality.md`, mutation in a temporary copy limited to the difference, Bruno and Sonar on demand | developer, qa to prove | high | isolation, nothing changed in a project |
| 3. Skills: `/profile` and its shortcuts, `/new-request` and the `Profile` column, `/request` with its subagents and the loose request, `/merge` with the reviewer's own subagents, the qa and the answers to findings | developer | high | `/merge` is a risky action |
| 4. The migration in `aiwp update` and `rules-config` | developer | high | the installer |
| 5. Maintenance parity: agent layers, caw-layers, the `caw-profile` skills | developer | medium | clear scope |
| 6. The proof: a clean install and an update, `/profile`, a loose request, `/merge` with the reviewer's subagents in headless runs; Claude in Chrome in a subagent of an interactive session | qa | high | end-to-end proof |

The subagents of each step run with the step's effort, passed in the call.

## Assumed decisions

- Open: the size. Decided: feature, with nine rules over the ceiling of eight. Reason: the plan's decisions cover the
  product and the maintenance in one delivery.
- Open: acceptance criteria. Decided: AC-1 to AC-10, derived from the BRs. Reason: the plan brings the rules.
- Open: the `Profile` column in this request. Decided: written, though `/caw-request` reads it only after step 3.
  Reason: the plan's preview of the steps.
