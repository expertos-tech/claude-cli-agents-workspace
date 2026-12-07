# Plans

English · [Português (Brasil)](../../i18n/pt-BR/maintainers/plans/README.md) · [Español](../../i18n/es/maintainers/plans/README.md)

The approved designs behind the requests in `maintainers/requests/`. A plan says what to build and why; its request
says what must be true when it is done. Read the plan before running its request.

## Pending, by priority

The drafts of `/caw-draft-prompt` not yet requested, in the order to take them: by criticality (`high`, `medium`,
`low`), then by what each depends on. A plan leaves this table when `/caw-new-request` turns it into a request.

| # | Plan | Criticality | Summary |
| --- | --- | --- | --- |
| 1 | `maintenance-speed.md` | high | The final plan of the `request-speed` investigation, awaiting the owner's approval. A fix first: a change is proven in the request that makes it, the merge checks the execution record, and merges, promotions and fixes stop re-running suites nobody touched; the table "area, proofs" read by `/new-request` and `/request`; a git flow rehearsal in one temporary repository. Then the proof tools made faster (no inherited git facade, scenarios side by side, a bytecode cache in `.work/cache/python/`), subagents with a minimal context, effort medium by default, the gaps of the root guard, and the product side of each |
| 2 | `commit-message-file.md` | high | `/caw-commit` puts the commit message in the clone's `.git/CAW_COMMIT_MSG`, which `caw-work.sh run` refuses as a path in the git dir: every commit in a clone fails at first; make them agree, with a test |
| 3 | `aiwp-remove.md` | medium | `aiwp remove <folder>` removes one installed workspace but keeps the person's data: `projects/` through a temporary `.pre-remove` with a resumable log, `custom/` left in place, `logs/` and `.history/` under `pre-remove/`, and a new README; it stops only on what would be lost (a work clone not on its remote, a running `claude`, an unreadable folder of another owner); never touches Docker or Kubernetes and lists the workspace's containers; retires `requests/aiwp-remove.md`, replaced by a new `aiwp-remove-v2.md` |
| 4 | `scripts-no-copy.md` | low | A script with a product counterpart lives in the product, the maintenance calls it through a wrapper; unify `tests/caw-work.sh` with `aiwp-cmds.sh`; removes the temporary line of `.claude/rules/scripts.md` |
| 5 | `index-everywhere.md` | low | The `index.json` pattern of `index-json` taken to the rest of the maintenance and the product (the session index of `workspace/AGENTS.md` first, then skills, scripts, tools, docs, decisions), where it reduces errors or reading; after `index-json` |
| 6 | `multi-workspace-install.md` | low | Hypotheses to evolve in plans of their own: `install.sh` aware that one machine holds several workspaces, and an uninstall that takes `aiwp` off the machine and clears its rules in every installed workspace; out of `aiwp-remove` |
| 7 | `import-removed-workspace.md` | low | `/import-workspace` reads the folder an `aiwp remove` left (projects, custom, logs, history) and brings it into a new workspace; `aiwp new` still needs an empty folder; after `aiwp-remove` |

## Other plans

| Plan | Covers | Request |
| --- | --- | --- |
| `work-folder.md` | `.work/` for what exists nowhere else, `tmp/` only for the disposable, in the product and the root, by a direct path replacement and a one-time migration script | `requests/work-folder.md` |
| `distribution.md` | The three folders, the installer and `aiwp`, the manifest sync, the read-only install, the maintenance at the repository root, platforms and languages | Built in the 0.1.0 publication |
| `normalize-projects.md` | The project analysis and migration, the version marker and the check at every interaction | `requests/done/normalize-projects.md` |
| `rules-config.md` | `custom/rules-config.json`, `custom/my-rules/`, the mandatory core and `/rules` | `requests/qa/rules.md` |
| `autonomous-work.md` | Work in the branch with no prompt, a Docker copy per task, the merge only by the person, the merge review | `requests/autonomous-work.md` |
| `import-workspace.md` | Bringing the work of an older workspace (repositories, worktrees, work clones, backlog), not its rules | `requests/qa/import-workspace.md` |
| `run-tools.md` | The single compose file of the tools and `/run-tools` | `requests/qa/run-tools.md` |
| `tools-hub.md` | The tools page, the menu icon and the Workspace area | `requests/tools-hub.md` |
| `fork-my-rules.md` | Giving own rules back to the project by fork and pull request | `requests/fork-my-rules.md` |
| `assisted-mode.md` | `/pilot assisted`: boxes that teach the workspace to a newcomer, the default per person, `/caw-pilot` | `requests/qa/assisted-mode.md` |
| `preferred-language.md` | The reply language as Claude Code's `language` setting: asked at install, asked by a root hook in the maintenance | `requests/qa/preferred-language.md` |
| `plans-and-requests-branch.md` | Plans and requests on a work branch, merged like any task | `requests/plans-and-requests-branch.md` |
| `request-in-progress.md` | The "doing" state of a request from the opening of its clone to its merge, so no list suggests a request already running | `requests/qa/request-in-progress.md` |
| `draft-prompt.md` | `/draft-prompt` turns a loose text into a plan in a priority order; `/draft-request` renamed `/new-request`, with a summary on screen; plans in the person's language, requests in English, the screen in the person's language | `requests/qa/draft-prompt.md` |
| `import-workspace-code-folders.md` | Every code folder of an older workspace found by extension, classified in rounds (POC, tool, project) and brought with a local repository | `requests/import-workspace-code-folders.md` |
| `session-names.md` | Session names that follow the life of a request: `ai-workspace-NN`, `rq-<words>`, `rq-done-`, `rq-closed-`; `/rename-workspace`; `/rename` free | `requests/session-names.md` |
| `docker-network-guard.md` | A Docker network never takes an address of the machine's network: the installer sets an uncommon range, the session start checks, a hard block on publishing while a conflict lasts, a playground without Docker | `requests/docker-network-guard.md` |
| `profiles.md` | Profiles per run (developer, architect, qa, reviewer): one profile per run, the developer's effort ladder, qa and review with no context, mutation on the release difference, `/profile` | `requests/profiles.md` |
| `test-the-difference.md` | The developer flow (compile and unit tests while implementing, one proof of the difference at the end), the release proven by dependency since the last tag, a size warning per changed file, `quality.md` and the agents as layers in the maintenance | `requests/test-the-difference.md` |
| `terms-list.md` | The company-terms list of the maintainer machine, the commit e-mail, a visible SKIP when there is none | none: option A (as today) decided |
| `git-flow.md` | The git flow `developer → qa → main` here and in the product: one source of truth with facade, guard and hooks, the branch type from its name, `/merge` with no parameter, `/promote`, `/bugfix`, the chain down, release candidates, dependencies and artifacts, the cycle close | `requests/git-flow.md` |
| `index-json.md` | An `index.json` per collection folder as the one source of requests, plans and the archive, written only by a product script; status folders `to-do`, `doing`, `dev`, `qa`, `main`; transition commits for start, put back, drop and archive, the promotions' moves in their version commit; structured merge of the index; `--status`, `--drop`, `/archive` | `requests/index-json-part-1.md` to `requests/index-json-part-5.md` |
| `flow-dry-run.md` | A `--dry-run` in every command of the flow that moves a branch, a tag or a request, run first by the skills | none: dropped by the owner (2026-12-06), who had asked for something else |
| `request-speed.md` | An investigation of why a request is slow: each proof once and at the right moment, an execution record per work branch in `.work/logs/`, one definition of the proofs read by scripts and skills, subagents with a self-contained brief, the hard rules tested one by one, measured against a baseline with planted defects and a reference request | `requests/request-speed.md` |

The order in which they run is in `maintainers/requests/README.md`.
