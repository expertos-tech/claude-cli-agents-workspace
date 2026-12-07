# Requests

English · [Português (Brasil)](../../i18n/pt-BR/maintainers/requests/README.md) · [Español](../../i18n/es/maintainers/requests/README.md)

Functional requests for the workspace itself, run at the repository root, where the project is maintained
(`/caw-request <name>`). Each one has the objective, the business rules (BR-n), the acceptance criteria (AC-n), what
is out of scope, and the stages with the effort of each; an adjustment has only What, Where, Done when and Effort.
The design behind a large one is in `maintainers/plans/`.

## Lifecycle

| Folder | State | Moved by |
| --- | --- | --- |
| `requests/` | Pending: `idea` (decisions open) or `ready`; Status `pending` | An approved plan, an idea, or a finding of a review; `bash tests/caw-work.sh close <work> --discard` puts one back |
| `requests/doing/` | In progress: its work is open in a clone of `.work/clones/`, from its start until `/caw-merge`; Status `doing` | `/caw-request`, through `bash tests/caw-work.sh start <name>`, before its clone opens |
| `requests/qa/` | On `developer`, not in production; an "Execution" block records each merge, and "Published in qa vX.Y.Z-rc.N" each candidate it entered | `/caw-merge`, from `doing/` (or from `requests/`, for one that never went through `doing/`); `/caw-bugfix qa` for its own request |
| `requests/done/` | In production; each acceptance criterion's status in its "Execution" block, and "Released in vX.Y.Z" added | `/caw-promote main` (the requests its candidates cover); `/caw-bugfix main` for its own request |

A request moves once, to `doing/`, before its clone opens, and never again while its stages run:
`bash tests/caw-work.sh start <name>` moves it and sets the Status of its row below to `doing`, in one commit pushed
to `developer` (the one exception to `/caw-merge` moving it, `.claude/rules/security.md`); a stage that stops leaves
it there, and `/caw-merge` takes it to `qa/`. A request with the Status `doing` is never offered to run: a closing
board or a summary names it `in progress: <work>`. There is no backlog: an idea is a pending request in state `idea`.

## Pending

Each runs in its own session and clone under `.work/clones/` (`/caw-request <name>`), and enters `developer` through
`/caw-merge`, one at a time; a request starts only after the ones it depends on are on `developer`.

### Recommended order

Nothing runs now: `docker-network-guard`, `request-in-progress`, `assisted-mode` and `draft-prompt` are in qa. A running request has the Status `doing`.

First, before every other pending request, by the owner's order of 2026-12-07: `maintenance-speed-part-1`, a fix
(a change is proven in the request that makes it; merges, promotions and fixes run no suite; the Python bytecode
cache), then `maintenance-speed-part-2`, which measures again on what part 1 built and writes a part 3 only if a
correction is still needed.

0. **Round 0, before the first installation and the first production** (`/caw-promote main`):
   0. `docker-network-guard`, first and alone, is in qa.
   1. Each request in its own session, never chained in one: `session-names` is in qa; `release-main-sha-check` and
      `merge-main-all-projects` are absorbed into `git-flow` and do not run.
      `release-developer-moved` is in qa.
   2. `plans-and-requests-branch` is in qa.
   3. `final-review` last, once everything above is on `developer`, with `rules-size-budget` folded in when the owner
      has answered its decisions.
   4. The first installation, then `/caw-promote qa` and `/caw-promote main`.
1. **Round 1, the next version:** `import-workspace-code-folders` is in qa, then `workspace-import-modules`; `import-from-fork`, the
   first real test of `aiwp update` from the first version in production, then `measure-quality-indicators` (both change
   `measure.py`); `request-speed`, an investigation that runs in its own clone and session by the owner's exception, before
   `merge-queue` (both change `/caw-merge`); `test-the-difference` and `fast-suites` are absorbed into
   `request-speed` and do not run; `merge-queue` (after the release fixes of round 0; `profiles`, which changes the
   same skills, is already in qa); `git-flow` is in qa (it changes `/merge`, `/caw-merge`, the promotions and their proof).
   `index-json-part-1` to `-part-5` run in one clone from now, by the owner's exception, and enter `developer` only
   after `git-flow`.
2. **Round 2:** `fork-my-rules` (needs `rules`), `tools-hub` (needs `run-tools`), `aiwp-remove-v2` (after
   `work-folder`), `onboard`, and the ideas `prompt-log-results` and `gate-audit-gaps` once the owner answers their
   decisions.

The ideas with no round wait for their design. `rules`, `run-tools`, `import-workspace` and
`validators-warn-not-block` are in qa.

### Ready: the plan

| Round | Request | Status | Notes |
| --- | --- | --- | --- |
| 0 | `maintenance-speed-part-1.md` | pending | First, before every other pending request, as a fix: a change is proven in the request that makes it, by the proofs of the areas it touches (one data file); `/caw-merge`, the promotions, the fixes and the ways down run their deterministic validations and no suite; one temporary git repository with return points for a request that validates the flow; the Python bytecode cache in `.work/cache/python/`; design: `plans/maintenance-speed.md` "Parte 1"; runs in the branch `perf/request-speed` by its path, before it is on `developer`, by the owner's exception, and enters with it; source: the owner, 2026-12-07 (effort high) |
| 0 | `maintenance-speed-part-2.md` | pending | After part 1 is on `developer`: the plan's measurements again on the fixed stack, a verdict for each remaining package of the plan, and the request `maintenance-speed-part-3.md` only if a correction is still needed; changes only `maintainers/` (effort medium) |
| 0 | `final-review.md` | pending | Last of round 0, before the first release, with `rules-size-budget` folded in; a whole-product review in a new session; every release now also ends with a final review |
| 1 | `workspace-import-modules.md` | pending | After `import-workspace-code-folders`: `workspace-import.py` (about 4900 lines) split into modules, no change of behaviour; source: the owner, 2026-12-02 (effort high) |
| 1 | `import-from-fork.md` | pending | After the first release: the first real test of `aiwp update` |
| 1 | `request-speed.md` | doing | An investigation of the time a request takes, closed with its final plan `plans/maintenance-speed.md`: it leaves the instruments (the execution record, the planted defects, the time report, the reference request) and changes no rule or script of the flow; what it found is built by `maintenance-speed-part-1` and measured again by `maintenance-speed-part-2` |
| 1 | `test-the-difference.md` | pending | Does not run: absorbed into `request-speed`; design: `plans/test-the-difference.md` |
| 1 | `split-guard-flow.md` | pending | After `git-flow`: `guard_flow.py` split by responsibility, behavior unchanged; source: the warnings board of `git-flow` (W-8); effort high |
| 1 | `projects-pre-push.md` | pending | After `git-flow`: a pre-push hook in every repository of `projects/` that refuses a session's push to `developer`, `qa`, `main` or a tag even when git bypasses the facade; the flow's scripts and the human outside Claude Code still push; a hooks setting written by `git config --file` into another repository's configuration refused from any folder; source: the warnings board of `git-flow` (W-6, W-20); effort high |
| 1 | `promote-blocker-check.md` | pending | After `git-flow`: a machine-readable record of BLOCKERs and acceptance criteria in the Execution block, written by `/merge`, and a script check that stops `/promote` and `/bugfix` on an open one (BR-36); source: the warnings board of `git-flow` (W-14); effort high |
| 1 | `fast-suites.md` | pending | Does not run: absorbed into `request-speed` |
| 1 | `index-json-part-1.md` | doing | The index script, its schema and its structured merge; opens the clone of `feat/index-json` from `developer` with `feat/git-flow` merged in, by the owner's exception (plan D-27): it runs before `git-flow` is on `developer`, but its `/caw-merge` only after; parts 1 to 5 run one after the other in that one clone, each in its own session, and enter `developer` together; design: `plans/index-json.md` (effort high) |
| 1 | `index-json-part-2.md` | pending | The product's requests and plans on the index: `/new-request`, `/request`, steps with model and effort, `--status`, `--drop`, `/archive`; runs only in the clone of `index-json-part-1`, after part 1, moved to `doing/` in its branch, never by `start` (effort high) |
| 1 | `index-json-part-3.md` | pending | The product's git flow on the index: `open --request`, `/merge`, `/promote qa` and `main`, `custom/` by compare and swap; runs only in the clone of `index-json-part-1`, after part 2, moved to `doing/` in its branch, never by `start` (effort high) |
| 1 | `index-json-part-4.md` | pending | The maintenance on the index: the migration of `maintainers/`, `caw-work.sh`, `/caw-promote` moving in its version commit, the hard rule's exception, the layers; runs only in the clone of `index-json-part-1`, after part 3, moved to `doing/` in its branch, never by `start` (effort high) |
| 1 | `index-json-part-5.md` | pending | The proof of the five parts: end-to-end run, maintenance rehearsal, `qa`, the suite, then `/caw-merge` once `git-flow` is on `developer`; runs only in the clone of `index-json-part-1`, after part 4, moved to `doing/` in its branch, never by `start` (effort high) |
| 2 | `new-request-split-parts.md` | pending | After `index-json`: `/new-request` proposes splitting a request into `<name>-part-N` parts chained by the `required` dependencies of `index-json`, the human decides; source: the owner, 2026-12-05 |
| 2 | `fork-my-rules.md` | pending | Needs `rules`; design: `plans/fork-my-rules.md` |
| 2 | `tools-hub.md` | pending | Needs `run-tools`; design: `plans/tools-hub.md` |
| 2 | `aiwp-remove-v2.md` | pending | After `work-folder` (it defines `.work/`): `aiwp remove <folder>` removes one installed workspace and keeps `custom/`, `projects/`, the logs and the history; stops only on work the deletion would lose; `--dry-run`; never touches Docker; product only; design: `plans/aiwp-remove.md` (effort high) |
| — | `session-names-plans.md` | pending | After `session-rename-now` is on `developer`: `plan-<words>` for `/draft-prompt`, `new-rq-<words>` for `/new-request`, recorded at the first save with the rename trigger, and their closed forms at the `/merge` of that clone, product and `caw-`; source: the owner, 2026-12-06 (effort high) |

### Ready: findings of the reviews

Round 1: `merge-queue`.

| Request | Status | What it fixes |
| --- | --- | --- |
| `merge-queue.md` | pending | One merge at a time per git repository (developer, qa and main): a new hard rule, a BLOCKER with no override, the queue file, a log per merge, the unfinished merge, the check at each merge and `/merge-sweep`, product and `caw-` (effort high) |

### Ideas

| Round | Request | Status | What is missing |
| --- | --- | --- | --- |
| 0 | `rules-size-budget.md` | pending | Two decisions; folded into `final-review` or right before it |
| 1 | `measure-quality-indicators.md` | pending | Three decisions; after `import-from-fork` (both change `measure.py`) |
| 2 | `prompt-log-results.md` | pending | Two decisions |
| 2 | `gate-audit-gaps.md` | pending | Three decisions |
| 2 | `onboard.md` | pending | Four decisions; needs `rules`; design: `plans/distribution.md` |
| — | `repo-terms-skip-stops-merge.md` | pending | Today no terms list exists here |
| — | `workflow-agent-session-name.md` | pending | The parent session name in the labels of Workflow agents |
| — | `colima-console-test-on-linux.md` | pending | Three decisions; a real Colima next to docker-ce on Linux to test the Colima console |
| — | `plans-and-requests-branch-warnings.md` | pending | The open warnings of `plans-and-requests-branch` (W-2 to W-7; W-1 fixed at its merge), for `/caw-new-request`; after it is on `developer` |

## QA

| Request | Merged into `developer` | Acceptance criteria |
| --- | --- | --- |
| `qa/work-folder.md` | this merge | All proven: AC-1 by grep (history kept, W-3), AC-2 and AC-3 by a rehearsal of the root migration on a copy, AC-4 by the owner's test installation and `aiwp update`, AC-5 by the `/import-workspace` scenario; the real root migration, the owner's, after the merge |
| `qa/session-rename-now.md` | this merge | AC-1, AC-2 by real sessions before the change; AC-4, AC-6 by the skill texts and unit tests; AC-3 in part; AC-5, AC-7 dropped with the owner's smaller scope |
| `qa/session-names-maintenance.md` | this merge | AC-1 proven by scenarios and real headless sessions in a work clone (at the root once merged); AC-2, AC-3, AC-6 by scenarios; AC-4 by the skill text; AC-5 by the test installation (run by the owner outside a session) and its real sessions for AC-1 |
| `qa/plans-and-requests-branch.md` | this merge | AC-4 proven by a rehearsal with the real scripts; AC-1 to AC-3 by the skill text, their session run pending |
| `qa/git-flow.md` | this merge, with `git-flow-2` | All proven: AC-1 to AC-17 by three end-to-end runs and the git-flow suite; AC-3, AC-4, AC-5 and AC-7 with the deviations of E-4 and E-5/E-6 (no human release in a session, no deploy branch) |
| `qa/git-flow-2.md` | this merge, with `git-flow` | All proven: AC-1 and AC-4 by reading, AC-2, AC-3, AC-5 to AC-8 by the end-to-end run of BR-13 and the suites; the full suites of `/caw-promote main` not run in it (cost) |
| `qa/ask-question-format.md` | this merge | All proven: AC-1 to AC-3 in sessions of a test installation (AC-2 on a pty), AC-4 by `test-install.sh`, AC-5 to AC-7 by unit and scenario tests; the global install on this machine pending, by the owner |
| `qa/session-names.md` | this merge | AC-1, AC-3 to AC-8 proven by scenario tests, AC-1, AC-3 and AC-4 also in real headless sessions of a test installation (with a fork and two sessions started together); AC-2 (`/clear`) by its scenario only |
| `qa/attempts-counter.md` | this merge | All proven by the suites: AC-1 to AC-3 by `attempts`, AC-4 and AC-5 by the close tests of `aiwp-cmds` and `caw-work` |
| `qa/import-workspace-code-folders.md` | this merge | All proven: AC-1 to AC-11 by unit and end-to-end scenarios (AC-6, AC-7 as the owner's decision D-7 restates them), AC-5, AC-8, AC-10 to AC-12 also on a copy of a real older workspace; missing objects and gone alternates of a project repository only by scenarios |
| `qa/profiles.md` | this merge | All met: AC-1, AC-3 to AC-5 and AC-7 by headless runs in a test installation, AC-2, AC-6, AC-8 to AC-10 by the suites; AC-2's subagent brief by the rule text only |
| `qa/docker-network-guard.md` | this merge | All proven: AC-3, AC-7 and AC-8 by real runs and the test installation, AC-1, AC-2, AC-4 to AC-6 by scenario tests with fakes (AC-2 also on this machine); AC-7 not run for real on macOS or arm64 |
| `qa/draft-prompt.md` | this merge | Met: AC-1 and AC-2 by the suite and the session-title test; AC-3 to AC-9 by headless runs (AC-9 with `AGENTS.md` given to the session) |
| `qa/custom-skeleton-requests-folder.md` | this merge | Met: by the scenarios of the `aiwp` suite and the test installation |
| `qa/release-developer-moved.md` | this merge | Met: by the text of "Release" step 8; its first real run is a release where `developer` moves |
| `qa/2026-11-19-requests-priorities.md` | this merge | Met |
| `qa/2026-11-20-install-developer.md` | this merge | Met: by the scenarios of the `aiwp` suite and a run on the test installation's repository |
| `qa/request-in-progress.md` | this merge | AC-1 to AC-3, AC-7, AC-8 proven by scenario tests; AC-4 to AC-6 by headless rehearsals |
| `qa/assisted-mode.md` | this merge | All proven: AC-1, AC-5, AC-6 in interactive and headless sessions of a test installation, AC-2 and AC-9 headless (AC-9 at the root and in a work clone), AC-8 headless, AC-3, AC-4, AC-7, AC-10 by scenario tests |
| `qa/import-workspace.md` | this merge | All proven: AC-1 to AC-9 by scenario tests, AC-10 by a headless run on a copy of a real older workspace |
| `qa/warnings-board.md` | 58ead34 | All proven: AC-3 and AC-4 by headless runs, in a clone or at the root and in a test installation |
| `qa/2026-11-18-caw-work-close-readonly.md` | this merge | Met: by the scenarios of `test-caw-work.sh` |
| `qa/preferred-language.md` | this merge | All proven: AC-1 and AC-2 by headless runs, AC-3 on a pty of the test installation |
| `qa/validators-follow-ups.md` | this merge | AC-1, AC-3, AC-4 proven (AC-4 by scenarios and a run from a clone); AC-2 at the first release |
| `qa/rules-as-product-layers.md` | this merge | All proven: AC-2 and AC-5 by headless runs, AC-4 by the table of its Execution block |
| `qa/validators-warn-not-block.md` | this merge | AC-8, AC-9 proven; AC-1, AC-2 at script level; AC-3 to AC-6 by this merge's review and summary; AC-7 in part |
| `qa/merge-versioned-changelog.md` | 8e01d75 | AC-1 to AC-3 pending (end-to-end run) |
| `qa/autonomous-work.md` | this merge | AC-2, AC-4, AC-6 to AC-9, AC-14 proven; AC-1, AC-3, AC-5, AC-10 at script level, their session part pending; AC-11 to AC-13, AC-15 in part |
| `qa/caw-merge-two-changelogs.md` | d4c22bd | AC-3 and AC-4 pending (first release) |
| `qa/project-docs.md` | f9ba9cf | All proven |
| `qa/readme-get-involved-first.md` | f9ba9cf | All proven |
| `qa/review-and-translation-cadence.md` | fb442c1 | All proven |
| `qa/request-lifecycle.md` | this merge | AC-1, AC-2, AC-4 and part of AC-3 pending; AC-5 met by `qa/old-names-leftovers.md`; AC-6 met by `qa/caw-layers-missing-target.md` |
| `qa/merge-release-step-reference.md` | this merge | Met |
| `qa/review-final-brief-unreleased.md` | this merge | Met |
| `qa/run-tools.md` | this merge | AC-2, AC-3, AC-5, AC-6 proven; AC-1 by a real run; AC-4 and RN-8 in a session pending |
| `qa/accordion-motion.md` | this merge | AC-2, AC-5, AC-7, AC-8 proven; AC-1 measured; AC-3, AC-4 in part; AC-6 and the owner's visual run pending |
| `qa/rules.md` | this merge | AC-2 to AC-4, AC-6, AC-8 proven; AC-1, AC-1a, AC-5, AC-7 at script level, their session part pending |
| `qa/hotfix-from-main.md` | this merge | AC-1, AC-6, AC-8 proven; AC-4, AC-7 at script level; AC-2, AC-3, AC-5, AC-9 and the session run of AC-10 pending |
| `qa/process-merge-check-command.md` | this merge | Met |
| `qa/2026-11-18-maintenance-closing-board.md` | this merge | Met |
| `qa/old-names-leftovers.md` | this merge | Met |
| `qa/caw-layers-missing-target.md` | this merge | Met |
| `qa/console-npm-audit.md` | this merge | Met |

## Done

| Request | Released in |
| --- | --- |
| `done/normalize-projects.md` | v0.1.0; a second test on unseen projects is still worth doing |
| `done/release-main-sha-check.md` | Not released on its own: incorporated into `git-flow.md` (E-1) |
| `done/release-tag-after-pull-request.md` | Not released on its own: incorporated into `release-main-sha-check.md` |
| `done/execution-block-after-fixes.md` | Not released on its own: incorporated into `release-main-sha-check.md` |
| `done/clone-path-findings-loop.md` | Not released on its own: incorporated into `release-main-sha-check.md` |
| `done/merge-project-name.md` | Not released on its own: incorporated into `merge-main-all-projects.md`, then into `git-flow.md` |
| `done/merge-main-all-projects.md` | Not released on its own: incorporated into `git-flow.md` |
| `done/qa-validation-on-developer.md` | Not released on its own: replaced by `git-flow.md` |
| `done/release-per-project-proof.md` | Not released on its own: incorporated into `merge-main-all-projects.md`, then into `git-flow.md` |
| `done/aiwp-remove.md` | Not released on its own: replaced by `aiwp-remove-v2.md` |
