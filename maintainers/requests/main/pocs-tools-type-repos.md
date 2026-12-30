# Functional request: POCs and tools in one repository per type

**Session:** rq-pocs-tools | rq-type-repos

This prompt is a development environment; our only concern is the security of the data.

It builds item 1, its first bullet, of the plan `product-import-improvements` (a lesson of the real use of an installed
workspace), with its improvement I-1.

## 1. Objective

Today each POC of `custom/pocs/` and each tool of `custom/tools/` is a git repository of its own. The person's model is
two repositories, one for `custom/pocs/` and one for `custom/tools/`, each item a folder inside. Change the rule, the
creation of an item, the work on it, the gate, the promotion, the update of an installed workspace and
`/import-workspace` to that model.

## 3. Business rules

- BR-1: `custom/pocs/` is one git repository and `custom/tools/` another, each holding one folder per item; `custom/`
  ignores both folders as a whole. A POC that `custom/pocs/.gitignore` excludes stays outside the workspace, as today.
- BR-2: Each type repository follows the flow without `qa` of the custom layer: `developer` and `main`, a work branch,
  the merge into `developer`, the promotion straight to `main`. It is born with `developer` and `main` and no remote
  (assumed decision); the person gives it a remote, as with `custom/`.
- BR-3: Creating a POC or tool adds its folder to the repository of its type; the first item of a type creates that
  repository. Working on an item opens a clone of its type's repository.
- BR-4: The gate of a type repository runs the test of each item the difference touches (the "How to test" of its
  README); a difference in several items is no refusal (I-1).
- BR-5: Each item keeps its own version and changelog. The promotion of a type repository releases every item changed
  since its last tag, each with the tag `<item>/vX.Y.Z`; an item with no change gets no tag. The target of the
  promotion is the type; an item named as the target promotes its type's repository, and the confirmation lists every
  item it releases (assumed decision).
- BR-6: The update of an installed workspace brings it to this model from whatever it has: folders still tracked by
  `custom/`, and repositories per item made before. Each item keeps its whole history, and its tags become
  `<item>/<tag>`. Nothing is deleted: an older repository per item stays on disk and on its remote, and the update
  shows the ready command the person runs to remove it. A step that fails leaves everything as it was.
- BR-7: `/import-workspace` brings the POCs and tools of an older workspace into the repositories of their types, with
  the history it brings today.
- BR-8: Every rule, document and help of the product that states one repository per POC or tool states the new model,
  in the same change.

## 4. Acceptance criteria

- AC-1: Given a workspace with no POC, when the person creates two POCs, then `custom/pocs/` is one repository with
  both folders on `developer`, and `custom/` ignores `custom/pocs/`.
- AC-2: Given a work that changes two POCs, when it is merged, then the gate runs the test of each one, and a failing
  test of either one refuses the merge.
- AC-3: Given two POCs changed on `developer` and a third unchanged, when the type repository is promoted, then `main`
  moves, the two changed get `<item>/vX.Y.Z` with their changelogs made final, and the third gets no tag.
- AC-4: Given a workspace with one POC tracked by `custom/` and one tool that is a repository of its own, with commits
  and the tag `v0.1.0`, when the update runs, then both are in the repository of their type with all their commits,
  the tag is `<tool>/v0.1.0`, the older repository is still there, and the update printed the command that removes it.
- AC-5: Given the update stopped at any step, when it runs again, then it ends in the same state as a run with no stop,
  and nothing was lost.
- AC-6: Given an older workspace with a POC and a tool, when `/import-workspace` applies, then both land in the
  repositories of their types.

## 7. Out of scope

- The history of a POC or tool that lived inside the older workspace's repository, imported today as one commit (plan
  `product-import-improvements`, item 5).
- The project index `custom/my-projects/index.json` and the other items of that plan.
- A `qa` branch or release candidates for POCs and tools.
- Creating a remote on a git server.

## 11. Steps and effort

### step1: POCs and tools created and worked on in the repository of their type

Why: the model itself, usable alone by a new workspace. Covers: BR-1, BR-2, BR-3, BR-4, BR-8, AC-1, AC-2.
Tests: what `workspace/scripts/execute-before-commit.sh` names for its changes; for the kind of repository of the flow,
the flow rehearsal, the unit tests of the flow guard and the root
guard (`.claude/rules/git.md` "Proofs").

### step2: the promotion of a type repository, one tag per item changed

Why: the release of an item, checkable on its own once the repository exists. Covers: BR-5, AC-3.
Tests: what `workspace/scripts/execute-before-commit.sh` names for its changes; the flow rehearsal, the unit tests of
the flow guard and the root guard (`.claude/rules/git.md`
"Proofs").

### step3: an installed workspace brought to the model by its update

Why: the migration, with its own risk to the person's history. Covers: BR-6, AC-4, AC-5.
Tests: what `workspace/scripts/execute-before-commit.sh` names for its changes; the test installation (`bash
tests/test-install.sh`) is the owner's tool, run in a terminal when the
owner asks.

### step4: /import-workspace into the repositories of the types

Why: the import, separate from the creation. Covers: BR-7, AC-6.
Tests: what `workspace/scripts/execute-before-commit.sh` names for its changes.

## Assumed decisions

- Open: the remote of each type repository. Decided: born with no remote; the person adds one, as with `custom/`.
  Reason: the workspace never creates a remote, and its name is the person's.
- Open: the target of the promotion. Decided: the type; an item named promotes its type's repository, listing every
  item released. Reason: one `main` per repository.
- Open: acceptance criteria. Decided: AC-1 to AC-6, derived from the BRs. Reason: the ideas bring only the rules.

## At the end

Commit each step in the work clone.

---

## Stopped — step1 — 2026-12-27

- Built: `custom/pocs/` and `custom/tools/` as one repository each, one folder per item, ignored whole by `custom/`
  (`/pocs/`, `/tools/`). New `workspace/scripts/type-repo.py` (`items`, `touched`, `test-command`, `type-of`).
  `custom-repos.sh` works per type (plan, apply, undo, adopt). `init-repo.sh`: the first item makes the repository
  (`developer` and `main` on one commit, no remote), a later one is born in a work clone (`--work`). `aiwp-cmds.sh open`
  maps an item to its type. `aiwp-gate.sh`: `type_repo_tests`, `--item-test <item>=<command>`. The kind `custom` of
  `git-flow.json` accepts a type. Rules, documents and help of creation, open and the gate.
- Commits: `46ddc9ec` feat(scripts): POCs and tools live in one repository per type; `47501798` fix(scripts): the ways
  out and texts of the type repositories; on `feat/pocs-tools-type-repos`.
- Decisions (`workspace/docs/decisions/0007-one-repository-per-type.md`): a later item reaches `developer` only by
  `/merge`, since nothing else moves `developer` (AC-1 is proven with that merge). A new item whose "How to test" holds
  only the placeholder is skipped by name, never passed; one already on `developer` is refused. The names `down` and
  `ai-workspace-migration` are refused for an item: its tags read `<item>/vX.Y.Z`.
- Pending: the FIX of the review, for step2: the line of a published version with no tag, for a legacy item repository
  only. Until step3 a type holding a legacy item repository refuses a new item; the suites of `aiwp update` and of the
  import assert the old model until steps 3 and 4.
- Warnings: none.
- Review: `qa` (AC-1 and AC-2 proven; its fixes in `47501798`), then one `reviewer`: APPROVED, one FIX (above).
- Tests: `bash workspace/scripts/tests/git-flow/test-git-flow.sh --group custom --only test_custom_type_repo_chain`;
  the scenarios of `custom-repos/test-custom-repos.sh`; `test-projects-layout.sh`; `test_type_repo.py`.
- Next step must know: the chain `test_custom_type_repo_chain` builds its workspace once and goes back by git between
  cases (`case_start`, `case_end`); step2 appends its promotion steps at the marked end, with no other repository.
  `custom-repos.sh tag` already refuses an item of a type repository. Promoting a type still makes one plain `v` tag.

## Stopped — step2 — 2026-12-27

- Built: `/promote main custom/pocs|tools` releases every item changed since its last tag: one version commit with the
  `<item>/CHANGELOG.md` of each, one annotated tag `<item>/vX.Y.Z` per item, all in one atomic push (`flow-direct.py`
  `TypePlan`, `lib/flow-direct.sh`). An item named as the target promotes its type; the plan lists what is released and
  what is left out, with the reason. `--major custom/<type>/<item>`. `custom-repos.sh check` reads each item of a type.
- Commits: `8fb095c3` feat(scripts): the promotion of a type repository tags each changed item; `bfa8057a` fix(scripts): a
  promotion with no remote resumes after any stop.
- Decisions: an item with no tag is released when it has a commit after `main` or an entry under `Unreleased`; only
  root files changed releases nothing (`flow-direct.py --help`). With no remote `developer` moves before `main`, for
  `custom/` and a legacy item repository too: a stop between the two used to block the next run.
- Pending: nothing of this step. The FIX of the step1 review is in `8fb095c3`.
- Warnings: none.
- Review: `qa` (AC-3 and BR-5 proven; its gap, the promotion with no remote, closed in `bfa8057a`), then one `reviewer` on
  `8fb095c3`: APPROVED, no finding. `bfa8057a` came after it: the review of step3 covers it.
- Tests: `bash workspace/scripts/tests/git-flow/test-git-flow.sh --group custom --only test_custom_type_repo_chain`;
  `test_flow_direct.py`.
- Next step must know: the tags of an item keep the format its own tags have (`<item>/` before it), so a tag brought by
  the update as `<item>/<tag>` counts as its last version. A `developer` ahead of `main` after the update is released by
  the next promotion; the update itself must not put unreleased work on `main`.

## Stopped — step3 — 2026-12-27

- Built: `aiwp update` (`custom-repos.sh adopt`, which runs `apply` per type) brings what `custom/` tracks and the
  repositories an older core made per item into the repository of their type: every commit rewritten under the item's
  folder, each tag as `<item>/<tag>` (`lib/item-history.sh`, `lib/type-legacy.sh`). The switch is journaled in
  `.work/type-repos/<type>/` and proved before and after (`lib/type-journal.sh`): a stopped run is finished or put back
  by the next one. The older `.git` is kept in `.work/item-repos/<type>-<name>.git`, its remote untouched, and the
  command that removes it is shown. `index.py`: a request recorded on an older repository follows its commit through the
  kept `.map` (`mapped_sha`), and the tags `<item>/vX.Y.Z` show (`tag_scope`).
- Commits: `0cfb33b0` feat(scripts): aiwp update brings POCs and tools to one repository per type; `64efc96a`,
  `7ff4472e` and `96527f00`, its fixes.
- Decisions (decision 0007): `main` never gets work an item had only on its `developer`. Stops, each with its way out
  and a warning of the update: another branch, detached, behind the remote, a linked worktree, a name git refuses, a
  staged change under the type. What is not brought (branches, stash, notes, staged version) is named before the
  removal command, which leaves the `.map`. No new `migrations/<version>.md`: it would mark every project out of date.
- Pending: the suites of `/import-workspace` assert the older model until step4.
- Warnings: none. The one of the `qa`, the `.map` deleted by the removal command, was fixed.
- Review: `qa` (AC-4 and AC-5 proven; one BLOCKER, fixed in `64efc96a`); `reviewer` on `64efc96a`: REJECTED, one
  BLOCKER (a staged version lost), fixed in `7ff4472e`; the return review, two `reviewer` on `7ff4472e`: APPROVED, two
  FIXes, in `96527f00`. That commit came after it: the review of step4 covers it.
- Tests: `bash workspace/scripts/tests/custom-repos/test-custom-repos.sh`; the migration tests of
  `tests/aiwp-update/test-aiwp-update.sh` (`--only`); `test_index.py -k Promotions -k mapped_sha`.
- Next step must know: `custom-repos.sh apply custom/<type>` stops on a staged change of `custom/` under the type, so the
  import commits its files before it calls it. `custom-repos.sh` sources the three libraries above and `type-repo.py`.

## Stopped — step4 — 2026-12-27

- Built: `workspace-import.py` brings each POC and tool into the repository of its type, by a route chosen per type. No
  repository of the type yet: its items are committed in `custom/`, then `custom-repos.sh apply custom/<type>` makes it.
  Repository there: a work clone of it, on the first free `feat/import-<slug>`, which enters its `developer` by
  `/merge`; the names are recorded, so a resumed apply goes on in the same clone.
- Commits: `2452f69c` feat(scripts): the import brings POCs and tools into the repository of their type; `b037d8a2` and
  `befb228a`, its fixes.
- Decisions: with no repository of the type yet, it holds the commit that brought each item, and the original commits stay
  in the history of `custom/`, as the import did before. In a work clone, files not committed (`.env`, flagged ones) also
  go to the checkout, listed in its exclude file, never over an existing path. The clone's hooks push the work branch when
  the type has a remote, and the plan the person approves says so. An apply whose route changed since the plan is refused.
- Pending: `GitFolderTest.test_the_git_folders_of_submodules_are_read_and_disabled` of `test_workspace_import.py` did not
  run: the session guard refuses the `core.hooksPath` it writes. This work did not change that class; it runs in a
  terminal.
- Warnings: none.
- Review: `qa` on `2452f69c` (AC-6 proven in both routes; one BLOCKER, a second import stuck on the branch of another, and
  three FIXes, all in `b037d8a2`); `reviewer` on `96527f00`, `2452f69c` and `b037d8a2`: APPROVED, one FIX, in `befb228a`,
  which came after it: the review of the merge covers it.
- Tests: `test-workspace-import-folders.sh` (test_ac6, test_br8c, test_ac7, test_w4,
  test_a_poc_repository_keeps_every_ref); `test-workspace-import.sh` (test_ac4_and_ac9); `test_workspace_import.py` but the
  case above.
- Next step must know: this was the last step; the request enters `developer` by `/caw-merge`.

## Execution

- Done, by step (from the `## Stopped` sections above):
  - step1 (`46ddc9ec`, `47501798`): one repository per type, its creation, the clone of an item's work and the gate that
    tests each item touched.
  - step2 (`8fb095c3`, `bfa8057a`): the promotion of a type with one tag `<item>/vX.Y.Z` per changed item.
  - step3 (`0cfb33b0`, `64efc96a`, `7ff4472e`, `96527f00`): `aiwp update` brings what `custom/` tracks and the older
    repositories per item to the model, journaled and resumable.
  - step4 (`2452f69c`, `b037d8a2`, `befb228a`): `/import-workspace` into the repositories of the types.
- Decisions taken while running, with no answer of the owner (who ran the request unattended):
  - A second item of a type enters `developer` by `/merge` of its work clone.
  - A new item whose "How to test" has no command is skipped by name at the gate; one already on `developer` is refused
    until it has one or `--item-test` gives it.
  - The update never puts on `main` what an item had only on its `developer`; what it cannot bring safely stops that type
    as a warning. Its removal command leaves the map of commits, which the index needs. No `migrations/<version>.md`.
  - The import of a type with no repository yet keeps the original commits in the history of `custom/`, as before; its
    work branch goes to the remote of the type, when there is one, and the approved plan says so.
- Deviations: none.
- Acceptance criteria:
  - AC-1, AC-2: proven (`test_custom_type_repo_chain`, `test_type_repo.py`).
  - AC-3: proven (`test_custom_type_repo_chain`, `test_flow_direct.py`).
  - AC-4: proven (`test_apply_brings_tracked_and_own_repos_into_type_repos_ac4`,
    `test_update_brings_pocs_and_tools_into_type_repos_ac4`).
  - AC-5: proven (`test_apply_stopped_at_each_point_ends_as_a_run_with_no_stop_ac5`).
  - AC-6: proven (`test_ac6_a_poc_repository_with_its_history_and_a_tool_with_no_repository`, the unit `test_ac6_*`).
- Checks: `execute-before-commit.sh` with the base `origin/developer`; the tests of the changed modules, recorded at
  level 3 on `f1f3f901`, all passed: `test_type_repo.py`, `test_flow_direct.py`, `test_flow_promote.py`,
  `test_git_flow.py`, `test_index.py`, `test_workspace_import.py` but `GitFolderTest`, `test-custom-repos.sh`,
  `test-projects-layout.sh`, `test-my-docker.sh`, the `custom` group of `test-git-flow.sh` and one test of its `promote`
  group, four tests of `test-aiwp-update.sh`, five of `test-workspace-import-folders.sh`, one of
  `test-workspace-import.sh`. Two runs of the validations failed on one check, the coverage of `type-repo.py`
  (70%) and `flow-direct.py` (71%): their cases need git, which the coverage image lacks. Fixed with the same rules on a
  faked git, tests only, in `63a771cd`, `76858a23` and `bb1c09a7`; both test files passed again there. The validations run
  again after this block.
- Not run: `GitFolderTest` of `test_workspace_import.py`, unchanged by this work: the session guard refuses the
  `core.hooksPath` one of its cases writes. No promotion or import against a remote on another machine was run.
- Warnings: none.
- Left: the translations of the changed `workspace/docs/` pages and READMEs, at `/caw-promote qa`.
