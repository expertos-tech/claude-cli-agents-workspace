# Overview

Claude CLI Agents Workspace guides Claude Code in development sessions. The human defines **what** to do; Claude decides **how**. Day-to-day use: [usage.md](usage.md).

## How the pieces connect

```mermaid
flowchart TD
  C[CLAUDE.md] --> A[AGENTS.md: what applies in every session]
  A --> R[rules/*.md read when the task needs them]
  A --> P[rules with paths: loaded by Claude Code when a matching file is touched]
  S[rules/agents/settings.json] --> H1[guard-bash hook: destructive commands, push, secrets in commits]
  S --> H2[guard-subagent-model hook: the model of each subagent]
  S --> H3[session start hook: setup-claude.sh]
  H3 --> CL[generated .claude/]
  AG[rules/agents/] --> CL
  SK[rules/skills/] --> CL
  P --> CL
  A --> V[scripts/validate.sh and check-workspace.sh]
  V --> D[docker/ tools]
  A --> PR[projects/ independent repositories]
  A --> PT[tools/ local tools]
  A --> CU[custom/ the company layer: rules, POCs, requests]
  CU --> CL
```

## Principles

| Principle | How it shows |
| --- | --- |
| Freedom in the work, rigor at the merge | Work happens in a clone under `.work/clones/` (`.work/` holds what exists nowhere else; `tmp/` can be deleted at any time), with no questions, and ends with a Docker copy and a closing board; the gate (`/merge`, typed only by you) is the only way into `projects/`, with the heavy checks; only a hard rule refuses what you asked, and the review returns the agent's work only for a BLOCKER (a hard rule, a defect, a change out of scope, a real risk, a proof the request requires); a warning, only for what the session cannot resolve, a hard rule or a broken flow, is yours to decide |
| One session per request | The review is a clean-context subagent inside the gate (effort `medium` into `developer`, `high` for `/promote main` and `/bugfix`); no session waits for another |
| Guarantees in mechanisms | What must not happen lives in a hook, a permission or `aiwp-cmds.sh`, not in text; the rest follows Claude Code's permission mode |
| One record per fact | The commit records the request; a decision record only for what is hard to reverse |
| Short rules | `AGENTS.md` fits one page; a topic rule loads only when a file of its kind is touched |

The base design and its reasons: [decision 0001](decisions/0001-base-design.md).

## What each part does

- **`AGENTS.md`**: role, local environment, where the work happens, the Definition of Done, safety and what to do when a rule gets in the way. It points at `rules/questions.md`, so every question goes through `/question` in every session.
- **Path rules** (`quality`, `security`, `frontend`, `infra`, `docs`, `scripts`): they carry `paths:` at the top; `setup-claude.sh` copies them to `.claude/rules/`, and Claude Code loads them when a matching file is read or edited.
- **Reference rules** (`git`, `review`, `models`, `rules`, `machine-load`): read when the task needs them. `assisted` is read only in the `assisted` mode (`/pilot`), when the session start names it.
- **`scripts/aiwp-cmds.sh`**: the work area (clones under `.work/clones/`, automatic push with a secret scan, a Docker copy per task, and the deploy of the final stack with a rollback) the gate (`aiwp-gate.sh`: the merge into the destination of a branch, and Terraform apply) and the git flow (`/promote`, `/bugfix` and the adoption of `qa`, with the table of `scripts/git-flow.json`). It runs the unified work-branch command of `scripts/components/` with the product's profile.
- **`scripts/components/`**: the components behind `aiwp-cmds.sh`, installed with the core and read only; `AIWP_COMPONENTS` names the folder.
- **Hooks**: `guard-bash` (git in `projects/` and in the core, the git flow's locks, Terraform, databases, secrets in the commits of `custom/`), `guard-write` (the write lock of the flow), `flow` (the steps of `/request`, `/merge` and `/new-request`), `guard-subagent-model` (the model of each subagent), the `Stop` hook (commits not on the remote in the clones the session owns) and the session start hook, which keeps `.claude/` up to date. `deny` rules keep the core and `projects/` read only.
- **Validation**: `scripts/validate.sh` runs the tools of `docker/compose.yaml`; `scripts/check-workspace.sh` is the gate of the product repository.
- **Profiles and subagents**: each run works in one profile, `developer`, `architect`, `qa` or `reviewer`, which sets its behavior and never its model; the others enter only as subagents with no context of the work. Eleven agents in all, with a fixed model per role (`rules/models.md` "Profiles"). `/request` runs as the developer, `/new-request` as the architect, and `/merge` calls the reviewer and, for code with business rules, the qa. A failure that two rounds did not fix trips the circuit breaker: a blocking one stops and asks you, and a higher effort is your choice (`rules/models.md` "Circuit breaker"). A subagent's brief carries, as text, the rules that apply to its task, its requirements and what changed ("Brief").

## How the workspace evolves

- **The core is read only.** In an installed workspace, rules, hooks, scripts and tools change only by an update from a new release. A session never edits them: it writes the proposal in `custom/docs/lessons.md`.
- **Changing the product:** through a pull request to the product repository, maintained from its root, where the product's own rules are code being edited and never instructions.
- **Lessons:** they go to `custom/docs/lessons.md`, which is not loaded in sessions. You review the list and decide what becomes a hook, what becomes a sentence in a rule and what is deleted. No lesson becomes a rule on its own.
- **A rule with no exception** becomes a hook or a permission. **A preference** stays a short sentence, with no `MUST` or `NEVER`.
- **Your own rules:** `custom/my-rules/` holds your rules, skills and agents, and `custom/rules-config.json` turns core rules, skills and agents off or replaces a core rule with your own; `/rules` shows and changes both. The mandatory core (`rules/manifest.json`) always loads.
- **Decision record:** only for a choice that is hard to reverse, with its `Status:` line. The index is [decisions/README.md](decisions/README.md).
- **Measuring:** `scripts/performance/measure.py` reads the Claude Code transcripts and shows how much of each session was process, validation and work. Run it again after large changes to the rules.

## Local environment

Docker Engine on Linux (Colima on macOS), whose address pools the installer sets to a range that collides with none of your machine's networks ("Docker and the machine's network" in [usage.md](usage.md)), and a temperature reading before a heavy task (`rules/machine-load.md`). POC exclusions are in `custom/pocs/.gitignore`.

What belongs to the company (visual identity, cloud and tenant, projects and ports, written requests, lessons) lives in the custom layer, `custom/`, a repository of its own that reaches the session through `setup-claude.sh`; so do your POCs and your own tools (`custom/pocs/`, `custom/tools/`: one repository per type, one folder per item), your general containers (`custom/my-dockers/<stack>/`: services shared by several projects and third-party images, each stack its own compose project, with no absolute bind mount and its ports from 20000) and the filled `.env` files (`custom/env/`, git-ignored).
