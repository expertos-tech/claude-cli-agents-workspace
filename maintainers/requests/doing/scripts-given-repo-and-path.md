# Functional request: every script runs on the repository and the path it is given

**Session:** rq-scripts-path | rq-given-path

This prompt is a development environment; our only concern is the security of the data.

Continues the survey of request `product-first-maintenance-rule` (its step3) and the plan `scripts-no-copy`.

## 1. Objective

A script runs on the repository and the path it is given, never on what it infers from where it lives or from a fixed
name. Today each script carries "where it runs" inside it (its root is the folder above it, the clone has a fixed name,
the base is `developer`, the requests live in `maintainers/` or `custom/`, the clone's settings use `caw.` or `aiwp.`),
so the product and the maintenance could not share one script for the same job: they became two copies that drifted,
and about 29 fixes of the maintenance never reached the product. The owner calls this a strong concept error.

## 3. Business rules

- BR-1: The rule: every script of the product (`workspace/scripts/`, its `lib/` and `facade/`) and of the maintenance
  (`tests/`, but the test suites and fixtures) takes the repository, the clone path, the base, the data root and the
  settings prefix it works on as input. The maintenance and the product differ only by what they pass, or by a
  `caw-<name>` script that loads the product's and implements only the difference.
- BR-2: Inventory first: every script that infers a location (from its own folder, a fixed name, a fixed branch, a
  fixed data root or settings prefix), each with the line, what it infers and the input that replaces it, written in
  "Findings" below, with the survey of the pairs already there.
- BR-3: The owner guides the work: each step starts by showing the owner, in plain text, what it will change in each
  script (the inputs, the rules each side keeps, examples of the result before and after), and changes code only with
  the owner's direction. The owner's decisions are written in this request.
- BR-4: A pair that does the same job: the rules only the maintenance has enter the product first, tested there
  first; the protections only the product has enter the maintenance; then the maintenance calls the product's script
  with its own inputs and keeps only the difference the owner decides.
- BR-5: Same input, same result: after each change, each side gives the same output as before for the same input,
  but what the owner decided.
- BR-6: The maintenance's company-terms scan is removed completely: the scan of what leaves a work clone at push,
  `push --accept-terms` and its accepted list, `repo-terms` of `tests/check.sh` and the list it writes for the
  product gate, `tests/lib/terms.sh`, and every rule, skill and document of the maintenance that names them. The
  product's check (`custom-terms` of its gate, the cleaning of `bug-report.py`) stays.

## 4. Acceptance criteria

- AC-1: Given "Findings", when read after step1, then each script that infers a location has its line, what it
  infers, the input that replaces it and the owner's decision.
- AC-2: Given a script changed, when it runs from another folder with its inputs given, then it works on what it was
  given; no line of it derives a location from its own folder or a fixed name, but a default the owner accepted.
- AC-3: Given the maintenance's new entry after step3, when the scenarios of `tests/test-caw-work.sh` of the work
  branch run against it, then they give the result they give against `tests/caw-work.sh`, but the differences the
  owner decided (D-3, D-7, D-8), each scenario that changes named with its decision; it calls the product's
  libraries, and each maintenance rule that entered the product has a scenario in the product's tests.
- AC-4: Given a maintenance work branch after step3, when a commit that carries `config/.env` is pushed, or a push
  names another work branch, then the push is refused.
- AC-5: Given a maintenance work branch after step4, when a commit is pushed, then no company-terms scan runs and no
  line about it prints; no maintenance script, rule, skill or document names the scan.
- AC-6: Given `tests/lib/flow.sh` after step5, when the flow rehearsal runs, then it passes with the publication on
  the product's scripts; a fix published while an earlier way down is pending is refused.
- AC-7: Given the product's new entry after step2, when the scenarios of
  `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh` of the work branch run against it, then they give the result
  they give against `workspace/scripts/aiwp-cmds.sh`, but the differences the owner decided, each named; each new
  library, copied to a folder outside the workspace and given its parameters, runs on what it was given.

## 7. Out of scope

- Moving the maintenance's scripts out of `tests/` (plan `maintenance-scripts-folder`).
- The choice of the proofs of a difference (P7: `tests/proofs.py` and the suite selection of the product's gate), a
  design change of the product's gate.
- Conflicts and duplicates of rules, skills and agents (request `maintainer-layer-conflicts`).

## Depends on

- product-first-maintenance-rule: the rule "the product first, the maintenance by reference" in the skills and the
  field `target` of the index.

## Findings

From the survey of `product-first-maintenance-rule` step3 (2026-12-09; line numbers of that commit). Pairs P4 and
P8 were done there, and the product's side of P5; P3 (the company-terms scan) is removed from the maintenance (BR-6);
P5 and P6 enter the inventory; P7 is out of scope.

### P6: the root guard's decision, `tests/caw-guard.py` and `workspace/scripts/guard-bash.py`

`tests/caw-guard.py` already loads the product's guard and adds only its difference (`developer` free at the root,
the maintenance's names); lines 200-208 repeat the body of `flow_verdict` (`guard-bash.py` 3574-3580). With the rule
of BR-1, `flow_verdict` takes the repository kinds to judge and the maintenance calls it.

### P5: the session environment, `tests/caw-guard.py` and `workspace/scripts/setup-claude.sh`

`product-first-maintenance-rule` brought the product's `write_session_env` (`setup-claude.sh`) to the maintenance's
rule: with the git facade missing it writes nothing. The maintenance still runs its own copy, `cmd_session_env` of
`tests/caw-guard.py` (the facade first on `PATH`, once per `CLAUDE_ENV_FILE`). With the rule of BR-1, the product's
logic takes the facade folder and the env file it is given, and the maintenance calls it.

### The locations each side infers

| Inferred today | Maintenance (`tests/caw-work.sh`) | Product (`workspace/scripts/aiwp-cmds.sh`) |
| --- | --- | --- |
| Root | the folder above the script (line 383) | the folder above the script |
| Clone | one per work, fixed name `claude-cli-agents-workspace` (`clone_dir`, line 386) | `.work/clones/<work>/<repo>`, several repos |
| Base | `developer` (61 mentions) | by the repo's kind (`git-flow.py` table) |
| Clone settings | `caw.branch`, `caw.base`, `caw.pushed`, `caw.flow`, `caw.proof`, `caw.tag` | `aiwp.*` |
| Requests | `maintainers/`, the same repository: start, put back, drop and archive are transition commits on `developer` | `custom/`, a repository of its own |

### P1: `tests/caw-work.sh` (2284 lines) and `workspace/scripts/aiwp-cmds.sh` (2248)

- Functions: 74 (1777 lines) in the maintenance, 82 (1881) in the product; 46 and 54 exist on one side only. Of the
  28 with the same name, 3 are identical (`die`, `flow_locks_apply`, `settings_language`), 3 similar (`works_json`,
  `copies_status`, `cmd_precommit`) and 22 do the same job with other rules (`open`, `close`, `run`, `push`,
  pre-push, `merged`, `drop`, `archive`, `status`, the clone hooks).
- History on `developer`: 41 commits on the maintenance's script (17 `fix`), 50 on the product's (22 `fix`), 12 on
  both. Fixes only in the maintenance include: start over refuses a clone with no recorded push; `run` takes only a
  closed list of commands and exact git options and never pushes around the clone's hooks; close deletes read-only
  trees before the branch; a promotion publishes only a sha whose planned proof passed.
- Only in the maintenance: never a force push (a rewrite of pushed commits is refused, with how to keep the change);
  the company-terms scan of what leaves, with the owner's acceptance; `run` by an allow-list, paths inside the clone,
  the proof record and the index merge-driver check; close against `origin/<base>`, deleting the merged remote
  branch; transition commits checked against `origin/developer` by `index.py shape`; `start` as its own command,
  `publish`, `push --accept-terms`.
- Only in the product: a commit that carries `.env` or `local.settings.json` refused at push, and gitleaks on what
  leaves (Docker needed); in a session, a clone pushes only its own branch (`git-flow.py check-ref`); several repos,
  `.env` copies, the owning session; `up`, `down`, `deploy`, `rollback`, `playground`, `custom-main`, step records.
- Examples: an amend of a pushed commit is pushed with a lease by the product and refused by the maintenance; a commit
  adding `config/.env` is refused by the product and pushed by the maintenance; `git push origin
  HEAD:refs/heads/feat/other-work` from a clone is refused by the product and let through by the maintenance; `run
  <work> -- cat /etc/hosts` is refused by the maintenance and run by the product.
- What carries over as is (it takes the clone path): never force, the `run` allow-list, close against the remote,
  deleting the merged branch, removing read-only trees. What needs inputs: `open` and `status` (several repos, the
  base of each). What stays the maintenance's: the transition commits at the root.

### P2: `tests/lib/flow.sh` (1199) and `workspace/scripts/aiwp-flow.sh` (577) with `lib/flow-production.sh`, `lib/flow-bugfix.sh`, `lib/flow-down.sh`, `lib/flow-cycle.sh`

- Both use the product's libraries for the lock, tags, atomic push, merge lock, closing check, order and pull request;
  the orchestration is written twice: tag and publish (`flow_publish` 662 : `publish_repo`, `publish_main`,
  `fix_publish_repo`), the pull request of a protected branch, the document proof, the requests a promotion moves, the
  fix and the way down.
- Only in the maintenance: publication only with recorded passes (the ledger); two tag series in one atomic push;
  requests moved inside the version commit, checked by `shape`; the adapted way-down merge proven by its areas; the
  cycle close inside `down`.
- Only in the product: a fix refused while an earlier fix's way down is pending (`flow-bugfix.sh` line 239); the
  `CHANGELOG.md` rebuilt on the way down (`flow-bugfix.py down-changelog`); the document proof in a worktree with the
  repo's own lint settings; several repos in dependency order.

### Already by reference, and maintenance only

- By reference: `tests/caw-session-index.py`, `tests/caw-session-name.py`, `tests/caw-order.py`, `tests/facade/git`,
  `tests/caw-ask-question-format.py` (its `root` mode), and since `product-first-maintenance-rule` `tests/caw-guard.sh`
  and the `env` of `tests/caw-telemetry.py`.
- Maintenance only, no product counterpart: `tests/caw-language.py`, `tests/caw-migrate-index.py`,
  `tests/flow-lab.sh`, `tests/review-fixtures.sh`, `tests/lib/layers.sh`, `tests/proof-lab/`.
- Copies inside the maintenance: the "main root of a work clone" test six times (`caw-session-index.py`,
  `caw-ask-question-format.py`, `caw-guard.py`, `caw-telemetry.py`, `proofs.py`, `lib/flow.sh`), the language read
  three times.

### Inventory (step1)

Survey of 2026-12-10 on `45cbf44`, line numbers of that commit; every script of `workspace/scripts/` (with `lib/`,
`facade/`, `performance/`) and of `tests/` but the suites and fixtures. Not a finding: a script finding its own code
(a sibling module, library or data file such as `git-flow.json`) from its own folder. "Root from its folder" is
`root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"` in shell and `ROOT = os.path.dirname(HERE)` in Python. The
input names (`AIWP_DATA_ROOT`...) are the proposal of the decisions below.

#### The kinds of location and the input proposed for each

| Inferred | Today | Proposed input (default: the product's layout of today) |
| --- | --- | --- |
| Root | from the script's folder, 16 shell and 14 Python scripts; `CLAUDE_PROJECT_DIR` first in the three hooks and `docker-network.py` | `--root` where the script has a CLI, else `AIWP_ROOT`; default the folder above the script |
| Data root | `custom/` written in about 40 scripts; `maintainers/` in 8 of `tests/` | `AIWP_DATA_ROOT`, default `custom` |
| Clones | `.work/clones/<work>/<repo>` built in 12 scripts | `AIWP_CLONES_DIR`, default `<root>/.work/clones` |
| Projects | `projects/` in 20 scripts | `AIWP_PROJECTS_DIR`, default `<root>/projects` |
| Work, state, logs | `.work/` (merges, cache, usage-log, playgrounds, deploy, logs), `.history/` (merge-orders, session names, check-ledger), `logs/` (usage, prompts, telemetry) | `AIWP_WORK_DIR`, `AIWP_STATE_DIR`, `AIWP_LOG_DIR`; defaults `.work`, `.history`, `logs` |
| Base and permanents | `developer`, `qa`, `main` written in 25 scripts, though `git-flow.json` holds `kinds.<kind>.permanents` | the flow table, always; no input of its own |
| Settings prefix | `aiwp.*` read in 5 scripts with no helper (30 reads in `aiwp-cmds.sh`); `caw.*` in 5 of `tests/`; `guard_flow.py:168` judges only `aiwp.` (`tests/caw-guard.py:119` patches it) | `AIWP_CONFIG_PREFIX`, default `aiwp`, read through one helper |
| Remote | `origin` written in `index.py`, `tests/caw-work.sh`, `lib/flow.sh`, `caw-migrate-index.py`, `proof-lab/` | `AIWP_REMOTE`, default `origin` |
| Clone name | `claude-cli-agents-workspace` in 6 files of `tests/` | the repository's name, given like any repo of the product |
| Work name | the clone's parent folder: `aiwp-cmds.sh:1279,1594,1984,2219`, `aiwp-gate.sh:542,780` | the clone's setting `<prefix>.work` |

#### What blocks the root as an input

The libraries and sibling scripts are reached through the work root (`. "$root/scripts/lib/..."`), never through the
script's own folder: a root given as input would load code from there. `aiwp-cmds.sh:451,463,749,866,1049,1071,2036,
2212,2230`, `aiwp-gate.sh:156,159,287,298,402,449`, `aiwp-flow.sh:184`, `history.sh:48`, `init-repo.sh:54,225,277`,
`aiwp-project-state.sh:63`, `custom-repos.sh:121`, `sonar.sh:56`, `sync-env.sh:46`, `validate.sh:72`,
`check-workspace.sh:169`, `check-ledger.sh:50-51`, `lib/flow-direct.sh:173`, `lib/flow-down.sh:150`,
`lib/flow-order.sh:39`; in Python `usage-log.py:233`, `session-title.py:589`, `prompt-log.py:599`, `run-tools.py:27`,
`performance/measure.py:719`, `rules-config.py:887`, `guard_flow.py:677,691`.

#### Product: the shell scripts

| Script | Lines | Infers | Input |
| --- | --- | --- | --- |
| `aiwp-cmds.sh` | 334 (85 uses), 335 and `clone_path` 374-387 (55), 340 and `source_repo` 389-408 (121), 405-408 (23), 339, 1509, 2028-2031, 1111-1143 and 30 reads, 1347-1413 and 2051 | root, clones, data root, projects, permanents (`protected_re`, `aiwp.base \|\| developer`, deploy `developer`), prefix, `.work/playgrounds` and `.work/deploy` | root, clones, data root, projects, the table, prefix, work |
| `aiwp-gate.sh` | 154 (68), 155 and 196-201, 171, 205-208 (19), 592/598/902, 200/539-541/782-795, 928-974/1146/1240-1242 (23 lines), 656 | root, clones, `.history/merge-orders`, projects, data root, prefix, permanents, `.work/merges` | root, clones, state, projects, data root, prefix, the table, work |
| `aiwp-flow.sh` | 176 (16), 336 (9), 245-250, 297-310/404 | root, data root, projects, permanents | root, data root, projects, the table |
| `custom-repos.sh` | 116, 118 (70), 126/717, 399/575, 417-450/787-883 | root, data root, `.work/custom-main`, `tmp/` and `.work/undone-repos`, permanents | root, data root, work, the table |
| `aiwp.sh` | 748 (already `--workspace`), 17, 1315, 1320/1380/1700-1745, 1713-1734 | the writable folders (the one definition), logs, projects and data root, permanents | logs, projects, data root, the table |
| `aiwp-project-state.sh` | 60, 135/206/232/242-245, 230/262-322 | root, permanents, projects and `custom/pocs` | root, the table, projects, data root |
| `init-repo.sh`, `history.sh`, `sync-env.sh`, `validate.sh`, `sonar.sh`, `check-workspace.sh` | 51/112/164-218; 45/49/73-88; 43/74/82-91; 69/179-446/398; 53; 129 | root; `main` at init; projects, data root; `.history`; the writable list copied (`sync-env.sh:74`, `validate.sh:220,376,446`) | root, the table, projects, data root, state; the list read from `aiwp.sh` |
| `pilot-mode.sh`, `setup-claude.sh`, `release-notice.sh`, `my-docker.sh`, `run-tools.sh` | 98; 146-167/436/80; 69; 55; 52 | data root (root already `--root` or `CLAUDE_PROJECT_DIR`); `Edit(/.work/clones/**)` | data root, clones |
| `guard-bash.sh`, `guard-write.sh`, `guard-subagent-model.sh` | 258, 42, 42 (`usage_note` copied three times) | `.work/usage-log/on` | work |
| `check-ledger.sh` | 15 | `.history/check-ledger` | state |
| `lib/env.sh`, `lib/projects.sh`, `lib/flow-lock.sh` | 26; 30-104; 29-31/41/85 | data root, projects, `.work/merges` | arguments: data root, projects, work |
| `lib/flow-close.sh`, `lib/flow-down.sh`, `lib/flow-bugfix.sh`, `lib/flow-adopt.sh`, `lib/flow-commit.sh`, `lib/flow-order.sh` | 71; 31/79-83/222; 124-154/204/315/335; 54/71/126/133; 40-41; 46 | `.work/merges` rebuilt, clones, prefix, permanents, `.work/release-tests`, `.history/merge-orders` | work, clones, prefix, the table, state |
| `lib/flow-merge.sh`, `lib/flow-cycle.sh`, `lib/flow-direct.sh`, `lib/index-driver.sh` | 49-50; 25-43; 71/84-85/185; 11/209-210 | permanents; the driver name `aiwp-index` | the table; `${INDEX_DRIVER:-aiwp-index}` |
| `facade/git` | 67 | root of its cache from its folder | `AIWP_ROOT` or `CLAUDE_PROJECT_DIR` |

No finding: `heavy-run.sh`, `lib/flow-hooks.sh`, `lib/flow-pr.sh`, `lib/flow-tag.sh`, `lib/flow-production.sh`.

#### Product: flow, guard, index and record (Python)

| Script | Lines | Infers | Input |
| --- | --- | --- | --- |
| `flow-promote.py`, `flow-production.py`, `flow-projects.py`, `flow-direct.py`, `flow-adopt.py`, `index.py` | 95; 105/159/310; 49; 80; 214-224; 1660 | permanents written in code (`SOURCE, DESTINATION = 'developer', 'qa'`, `ROUTES`...) | the table |
| `flow-bugfix.py`, `flow-production.py`, `flow-promote.py`, `flow-projects.py`, `flow-deps.py`, `index.py` | 78/225; 277/292/544/554; 431-489; 74/96/101; 654; 1610 | `projects/` (the `startswith('projects/')` test written three times) | projects |
| `flow-direct.py`, `git-flow.py`/`git-flow.json`, `index.py`, `guard-bash.py` | 79/102-118; 197 and json:14; 410/816-835; 847/3645 | the data root `custom` (the kind `custom` resolved in four places) | data root |
| `guard_flow.py` | 61 (no `--root` in `cmd_facade` 906), 392, 398, 168, 677/691 | root, clones, projects, prefix `aiwp`, the names of the flow scripts | root, clones, projects, prefix |
| `guard-bash.py` | 847/882/1686/1689/2080 and 2287/2292/2316/3411, 3568-3580 | clones, projects, data root, `.history`, `.work/cache`; `flow_verdict` judges only a clone (P6) | clones, projects, data root, state, work; the repository kinds to judge |
| `attempts.py`, `run-record.py` | 116-121; 436/540/964/1094, 195 | clones; `.work/logs`; `AGENT_ENV = 'CAW_AGENT_ID'`, the maintenance's name inside the product | clones, work; `AIWP_AGENT_ID` with the maintenance passing its own |
| `flow-probe.py` | 530-544 | the usage log found by `scripts/usage-log.py` above the data root: from `maintainers/` it never finds it (it sits in `workspace/scripts/`), so the event is never written | work |
| `index.py` | 1621/2195 | the remote `origin` | remote |
| `flow-*.py` (8), `attempts.py`, `guard_flow.py` | `--root default=os.path.dirname(HERE)` | root, already an input with a default | keep |

No finding: `flow-docs.py`, `flow-refs.py`, `flow-version.py` (`--source` already given), `guard-subagent-model.py`,
`request-format.py`. Repeated: `load_sibling()` ten times, the release of `Unreleased` (`flow-direct.py:132`,
`flow-bugfix.py:144`), the repository of a folder three times.

#### Product: the other Python scripts

| Script | Lines | Infers | Input |
| --- | --- | --- | --- |
| `bug-report.py`, `prompt-log.py`, `rules-config.py`, `workspace-import.py`, `run-tools.py`, `performance/measure.py`, `session-index.py`, `session-title.py` | 60-61; 46; 58-61 (about 30 uses); 206-210/287/363/2803/5515 (about 30); 82; 768; 85; 545 | data root `custom/` | data root |
| `prompt-log.py`, `agent-copy.py`, `workspace-import.py`, `work-folder.py`, `performance/measure.py`, `session-title.py` | 339; 1038; 1615/1669/2380/4556/5204; 312; 796; 526 | projects | projects |
| `usage-log.py`, `run-cached.py`, `bug-report.py`, `operation-report.py`, `playground.py`, `session-title.py`, `qa-copy.py` | 87-91; 38-39; 169; 286; 2071/2260; 128/114-116; 237 | `.work/usage-log`, `.work/cache`, `.work/logs`, `logs/usage`, `.work/playgrounds`, `.work/request.md`, `.history/merge-orders`, `tmp/qa` | work, state, logs |
| `prompt-log.py`, `performance/request-time.py`, `performance/measure.py`, `session-title.py` | 45; 227/940; 73/121/123; 88-93 | `logs/prompts`; the clone pattern `.work/clones` in regexes | logs, clones |
| `qa-copy.py`, `session-rename.py`, `workspace-import.py` | 112, 91, 205 | root from its folder with no `--root` (only `main(root=)`) | `--root` |
| `prompt-log.py`, `performance/measure.py` | 738, 750 | `--root` hidden | a public `--root` |
| `docker-network.py` | 895-897 | root by `CLAUDE_PROJECT_DIR` then its folder | keep |
| `bug-report.py`, `operation-report.py`, `usage-log.py`, `rules-config.py`, `work-folder.py`, `performance/request-time.py`, `session-index.py` | `--root` with a default | root, already an input | keep |

No finding: `ask-question-format.py` (its shared temp marker on purpose), `docker_stacks.py` and `my-docker.py`
(`AIWP_CUSTOM_DIR`). Repeated: the transcripts folder (`usage-log.py:745`, `measure.py:709`, `request-time.py:933`),
`AIWP_CUSTOM_DIR` read twice and written once more (`run-tools.py:82`).

#### Maintenance: `tests/`

| Script | Lines | Infers | Input |
| --- | --- | --- | --- |
| `caw-work.sh` | 407-409, 410/648, 417/647/2458/2462, 465-466/2174, 478-489/709-711/1373; after 407: `developer` 53, `origin` 83, `caw.` 18 | root, clone name, data root `maintainers`, base `caw.base \|\| developer`, remote | P1 (steps 2 to 4) |
| `lib/flow.sh` | 26-41 (from `caw-work.sh`), 120/453/475/492-536, 145-147/586/968/973/1206/1247, 184/669-674/1313, 69-80 | data root, base, prefix `caw.`, remote | P2 (step5) |
| `caw-guard.py` | 58-59, 119, 132, 186-208, 239, 275 | root, prefix `(aiwp\|caw)`, base `developer` free at the root, the body of `flow_verdict` again (P6), the merge-orders path again, `tmp/` | P6 (step6) |
| `caw-guard.sh`, `facade/git`, `caw-order.py`, `caw-session-name.py`, `caw-session-index.py`, `caw-ask-question-format.py` | 45; 31; 20-45; 43/70-74/78/89; 27/108; 83-85/321 | root from the folder; `maintainers` and `.history/session-names` in the profile | root by `CLAUDE_PROJECT_DIR`; the profile gives the data root |
| `lib/caw_common.py`, `caw-telemetry.py`, `proofs.py` | 37-38/54-68; 128-140/145; 84-85/417-420/578 | clone name, the marker `tests/caw-work.sh`; its own looser main-root test; `logs/telemetry`; `caw.base` | one main-root test (the product's `WORK_NAME`); logs; prefix |
| `check.sh` | 221, 265-271, 389/394 | root, `maintainers`, the product's `workspace/custom/` | root, data root |
| `caw-migrate-index.py` | 101/1257, 107, 109, 113-114, 491-493/1072/1112 | root, `maintainers`, repo name, `origin/developer`, remote | root, data root, repo, the table, remote |
| `flow-lab.sh`, `proof-lab/reference.sh`, `proof-lab/defects.py`, `lib/layers.sh` | 147/152-158 (42 `developer`, 20 `caw.`); 86-87/158/618-683; 96-103/274-316; 235 | root, clone name, base, prefix, data root, remote, `tmp/proof-lab` | root, clone name, the table, prefix, data root, remote |

No finding: `caw-language.py`, `review-fixtures.sh`, `proof-lab/reference/approve.py`. Copies: the main root of a
clone (`caw_common.py:54-68`, and its looser copy `caw-telemetry.py:128-134`); the clone name six times; opening a
clone (`caw-work.sh:1370-1388`, `lib/flow.sh:67-85`); the `maintainers/` of a commit (`caw-work.sh:716-727`,
`lib/flow.sh:508-515`).

### The owner's decisions: the work branch (P1)

Taken with the owner on 2026-12-10, step1, one point at a time (BR-3).

- D-1, the approach: the existing scripts are not changed. New libraries are written in the product, one per
  responsibility, and new thin entry scripts on each side; `workspace/scripts/aiwp-cmds.sh` and `tests/caw-work.sh`
  stay as they are until the new ones replace them. The maintenance's `tests/caw-work.sh` is the base, the more
  evolved one; then only the product's rules it lacks are added.
- D-2, the libraries know no place: each takes what it works on as parameters (a path, a repository, a remote, a
  branch, a file, a data root). From its own folder it finds only its own code; copied out of the workspace, it runs.
- D-3, the concept: a work branch is a branch of a repository with a path where it is checked out (a clone is only how
  it is made). The git flow (`workspace/scripts/git-flow.py`, `git-flow.json`) decides what may and may not happen to
  it: its type, base and start, creating it, a commit, a ref moved, a push, a merge. Its record lives in the path's own
  git configuration, in the branch's native section (`branch.<name>.base`, `branch.<name>.pushed`,
  `branch.<name>.session`): no `aiwp.` or `caw.` prefix.
- D-4, the responsibilities: the flow (existing, gains the push check: only the own branch, never a force); the work
  branch's life (open, resume, status, close, discard, start over); the branch's git hooks; what may not leave (the
  local env files, the secret scan); the push; running a command in the branch's path with the execution record; the
  link of a work and its request; the transition commit of the index in the repository that holds the data root. The
  index is already `workspace/scripts/index.py --root`. Out of these: Docker, deploy, playground, and the flow's
  publications (P2, step5).
- D-5, the language: Python (standard library, `python3 -I`), testable per function and portable; in bash only the
  one-line git hooks.
- D-6, never a force: a commit not pushed yet may be amended or rebased; a pushed one never. When the flow would need
  a force, the script stops, explains why and prints the command for the person to run in a terminal; a session never
  runs it.
- D-7, `run` has no list of commands: it asks the guard's judge of place, one library shared by `run`, the Bash guard
  and the write guard (today two judges: `in_clone` of `guard_flow.py`, `path_kind` of `guard-bash.py`), the rule the
  product already uses (`approval`, `guard-bash.py:2246`). Every command of the line stays in the session's own work
  branch path and reaches no remote system: it runs, with no question, recorded. A wrong place (a permanent branch,
  another session's work branch, a path named outside the own branch): denied, saying where the right place is,
  with no way around. The right place but reaching a remote, or a line the judge cannot tell: refused with the command
  through `workspace/scripts/run-record.py run`, which the permission mode judges and which is still recorded. The
  maintenance's closed list (`tests/caw-work.sh:1436`) goes. The session that owns a work branch is recorded at open.
- D-8, the secret scan: gitleaks at push on both sides, as the product does; Docker down refuses the push and the
  commit stays in the path. The maintenance's company-terms scan goes in step4 (BR-6).
- D-9, the criterion of every protection: the product in real use is the evidence, and Claude Code's auto mode judges
  what a rule leaves open; zero failures is not the goal. What must never be lost: no regression (BR-5), nothing
  deleted that must stay, and a revert always able to fix a serious mistake (history never rewritten, D-6).
  A regression is losing anything that worked and was not asked: not part of a request, plan, flow or the person's own
  ask (asked to add only a health-full endpoint, removing the existing health is one; a CSS fix for one layout bug
  that changes the page's layout is one). Replacing script-a by script-b because this request says so, or deleting
  script-a once script-b is validated and the owner asks, is not. So a library is never stricter than the script it
  replaces where that one worked: the transition commit of `custom/` keeps requiring clean only the paths the move
  writes, and never touches the person's other files.

## Authorizations

- Authorized: removing the maintenance's company-terms scan, a protection of what leaves a work clone. Reason: the
  owner: "remove this validation completely in the maintainer"; the owner never asked for it and it kept warning.

## Assumed decisions

- Open: target of the index. Decided: `both`. Reason: it changes the product's scripts and the maintenance's.
- Open: rules specific to the maintenance. Decided: the owner states them per script in each step (BR-3). Reason: the
  request is built with the owner.
- Open: order. Decided: after `product-first-maintenance-rule` (required); never with `maintainer-layer-conflicts`.
  Reason: it uses that rule and field; both change maintenance scripts.
- Open: priority. Decided: `high`, equal to the criticality. Reason: the default.
- Open: acceptance criteria. Decided: AC-1 to AC-6, derived from the BRs and the survey. Reason: the ideas bring the
  rule and the pairs.

## 11. Steps and effort

The order the owner decided on 2026-12-10: the work branches of both sides synced first (steps 2 to 4), on the
decisions D-1 to D-9; each later step starts by showing the owner its pair (BR-3).

### step1: inventory of every script that infers a location, decided with the owner

Why: the changes stand on it and on the owner's direction. Covers: BR-1, BR-2, BR-3, AC-1. Proofs: none (it changes
only this request).

### step2: the work branches synced, the product's libraries and entry

Why: the product first (BR-4): the libraries of the work branch, one per responsibility of D-4, under
`workspace/scripts/workbranch/`, each taking what it works on as parameters (D-2), in Python (D-5), in the order
place and record, then life, hooks, leave and push, then run, then link and transition; `git-flow.py` gains its push
check (only the own branch, never a force, D-6); then the product's new thin entry, which maps the workspace's
layout to their parameters, shown to the owner once the libraries are in (the owner, 2026-12-10: the libraries
first, the script that calls them after). `workspace/scripts/aiwp-cmds.sh` is not changed (D-1). Covers:
BR-1, BR-4, BR-5, AC-2, AC-7. Proofs: the unit tests of each library, `bash tests/check.sh --part product --base
origin/developer --i18n-pending`, the work-branch scenarios of `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh`
against the new entry and, since `git-flow.py` changes, the flow's proofs (`.claude/rules/git.md` "Proofs": the flow
rehearsal, `python3 -m unittest discover -s workspace/scripts/tests -p test_guard_flow.py`,
`bash tests/test-caw-guard.sh`).

### step3: the work branches synced, the maintenance's entry

Why: the maintenance on the product's libraries, with its own differences only: the source is the root itself, the
data root `maintainers/`, the transition committed on the root's `developer`. The new thin entry
`tests/caw-work-branch.py`; `tests/caw-work.sh` is not changed (D-1). Covers: BR-1, BR-4, BR-5, AC-2, AC-3, AC-4.
Proofs: the work-branch scenarios of `bash tests/test-caw-work.sh` against the new entry, and the proofs of each area
it changes, as `bash tests/check.sh --list` prints them.

### step4: the switch to the new entries

Why: the skills, rules, hooks and documents of both sides call the new entries; the work-branch commands leave
`workspace/scripts/aiwp-cmds.sh` and `tests/caw-work.sh` (what is out of D-4 stays there until its own step: Docker,
deploy, playground, the flow's publications); with them the maintenance's company-terms scan goes (BR-6:
`tests/lib/terms.sh`, `repo-terms` of `tests/check.sh` and the list it writes, `push --accept-terms`, and every
mention). Covers: BR-5, BR-6, AC-5. Proofs: those of each area it changes, as `bash tests/check.sh --list` prints them,
the product's first, among them `python3 tests/test-proofs.py`, `bash tests/test-check.sh` and the planted defects
(`python3 tests/proof-lab/defects.py run --name merge --defect-alone --expect-caught --proof 'bash tests/check.sh
--merge --base origin/developer --i18n-pending'`); `bash tests/test-install.sh` (`/caw-test-install`) when it changes
a hook or a path of the installer.

### step5: P2, the git flow publications on the product's scripts

Why: publication, tags and the hard rules of the flow. Covers: BR-1, BR-3, BR-4, BR-5, AC-2, AC-6. Proofs:
`bash tests/check.sh --part product --base origin/developer --i18n-pending` first, then the flow rehearsal
(`bash tests/flow-lab.sh rehearse <work>`), `python3 -m unittest discover -s workspace/scripts/tests -p
test_guard_flow.py`, `bash tests/test-caw-guard.sh` and `bash tests/test-caw-work.sh`.

### step6: the other scripts of the inventory, P5 and P6 among them

Why: the rule end to end, each pair shown to the owner first (BR-3). Covers: BR-1, BR-3, BR-5, AC-2. Proofs: those of
each area it changes, as `bash tests/check.sh --list` prints them, the product's first; `bash tests/test-install.sh`
(`/caw-test-install`) when it changes a path of the installer.

## Stopped

On 2026-12-10, in step2, the owner paused for the night.

Done in step2: the libraries of `workspace/scripts/workbranch/` (common, record, life, hooks, leave, push, place, run,
link, transition) and `git-flow.py check-push`, 116 tests of `workspace/scripts/tests/workbranch/test-workbranch.sh`
passing; the transition commit takes `clean='repo'` (the maintenance) or `clean='own'` (the product's `custom/`: only
the paths the move writes must be clean, never a `reset --hard`), after the owner's definition of a regression (D-9).
The public functions (no `_`, with a docstring) are a contract from now on: a plan in draft will expose them to
`custom/my-scripts/` as "Workspace shared libs".

Next: the entry `workspace/scripts/work-branch.py`, its points shown to the owner one at a time, none answered yet:

1. Its layout comes from a JSON profile given by path (`--profile`) with the root (`--root`); a profile holds only
   places and names (source of the repositories, works folder, data root, clean mode, the product scripts' paths); the
   protections (secret scan, `.env`/`local.settings.json`, only the own branch leaves in a session, never a force,
   the scanner's command) are fixed in the code, never in a profile. The product's `workspace/scripts/work-branch.json`,
   the maintenance's `tests/caw-work-branch.json` (step3 becomes that file unless a maintenance-only rule appears).
2. The commands in the product's shape `<work> <repo> [--branch <type>/<slug>]`, the repository optional when the
   profile has one (the maintenance: `open --branch feat/x`, the work named from the date and the slug).
3. The lines printed (`request=`, `uncommitted=`, `not-pushed=`, `stale:`) identical to today's: the skills read them.
4. The session and the list of work branch paths of the judge of place: the works folder of the profile, scanned.
5. The hooks' command: the entry's absolute path with the profile and the root, fixed at `open`.

Then: the entry implemented with the scenarios of `test-aiwp-cmds.sh` (AC-7), and the proofs of the end of step2
(the package suite, the git-flow suite, `bash tests/flow-lab.sh rehearse <work>`, the flow guard's unit tests,
`bash tests/test-caw-guard.sh`, the product gate, lint).
