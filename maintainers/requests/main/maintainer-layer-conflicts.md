# Functional request: maintainer layer conflicts and duplicates

**Session:** rq-layer-conflicts | rq-layer-duplicates

This prompt is a development environment; our only concern is the security of the data.

Built from the plan `maintainer-layer-conflicts` (`maintainers/plans/`).

## 1. Objective

The maintenance holds only its difference over the product: each layer points to its product file and keeps "Ignore
from the product ...", "Mapping" and "CAW rules" (`CLAUDE.md` "Layout"). Find and remove what breaks this: pieces of
the maintenance that cancel or conflict with each other, and product rules copied into the maintenance without the
reference.

## 3. Business rules

- BR-1: The scope is the root `CLAUDE.md`, all of `.claude/` (rules, skills, agents, `session-index.md`, the boxes) and
  the maintenance scripts of `tests/` (`caw-*`, `check.sh`, `lib/`, `facade/`, `flow-lab.sh`), compared with
  `workspace/`; test suites (`test-*`) and fixtures are out (assumed decision). Maintenance rules with no product
  counterpart (`process.md`, `product.md`) count for conflicts.
- BR-2: A conflict is two pieces of the maintenance, or a layer and its product file, that order different things for
  the same case, or one that cancels another. A duplicate is a product rule restated in the maintenance, in the same
  or other words, instead of referenced.
- BR-3: The analysis is complete and detailed. Each finding names both places (file and section), quotes the lines
  and says whether it is a conflict or a duplicate. The findings are recorded in this request, in a section
  "Findings" (assumed decision).
- BR-4: A subagent with no context of the analysis, effort `medium`, revalidates each finding from the files. Only
  confirmed findings are fixed. One it does not confirm is dropped, with its reason recorded (assumed decision).
- BR-5: A duplicate becomes the reference to the product plus the difference only. A conflict leaves one rule, the one
  the product and the rest of the maintenance follow. A conflict whose intent neither reading can decide is the one
  warning of this request, asked to the owner (assumed decision).
- BR-6: Nothing in the product changes for a duplicate: the maintenance follows the product. The scripts duplicated
  between `tests/` and `workspace/scripts/` are out: request `product-first-maintenance-rule` decides each pair with
  the owner.

## 4. Acceptance criteria

- AC-1: Given the section "Findings", when read, then each finding has both places, the quoted lines, its kind and its
  revalidation result (confirmed, or dropped with the reason).
- AC-2: Given each confirmed duplicate, when its layer is read after the fix, then it holds the reference and only
  the difference, with no restated product text.
- AC-3: Given each confirmed conflict, when the two places are read after the fix, then they order the same thing.
- AC-4: Given the layers, when the validations of `/caw-merge` run, then the check of the layers passes.

## 7. Out of scope

- What a warning is and the warnings board (request `real-warnings-only`).
- The size budget of what every session loads (request `rules-size-budget`).
- New checks that find duplicates on their own.
- The pairs of scripts that do the same job in `tests/` and `workspace/scripts/` (request
  `product-first-maintenance-rule`, BR-3 to BR-5).

## Assumed decisions

- Open: report only or fix. Decided: analysis, revalidation and fix of what is confirmed. Reason: the plan asks that
  the maintenance keep only the difference.
- Open: the scope. Decided: BR-1. Reason: the plan names rules, components, skills and scripts of the maintenance.
- Open: where the findings live. Decided: this request, "Findings". Reason: step2 and step3 work from them.
- Open: a finding the revalidation does not confirm, and an undecidable conflict. Decided: BR-4 and BR-5. Reason: a fix
  stands on two readings; only what cannot be resolved goes to the owner.
- Open: model and effort. Decided: `claude-opus-5-5`, `medium` for step1 (the plan's `medium` for the revalidation),
  `high` for step2 and step3 (the maintenance rule for security and hooks: step2 may change
  `.claude/rules/security.md`). Reason: no proposal beyond the rules.
- Open: order. Decided: after `product-urgent-fixes`, `real-warnings-only` and `product-first-maintenance-rule`
  (suggested), never together with them. Reason: they change the same rules, skills and `CLAUDE.md` "Layout".
- Open: acceptance criteria. Decided: AC-1 to AC-4, derived from the BRs. Reason: the plan brings only the rules.

## 11. Steps and effort

### step1: analysis and revalidation

Why: the fixes stand on confirmed findings. Covers: BR-1 to BR-4, AC-1. Proofs: none (it changes only this request).

### step2: fix rules, skills, agents and CLAUDE.md

Why: paths with no proof, judged by the validations and the review of the merge. Covers: BR-5, BR-6, AC-2 to AC-4.
Proofs: `bash tests/test-caw-session-index.sh` when it changes `.claude/rules/*.md` or `.claude/session-index.md`;
`bash tests/test-review-fixtures.sh` when it changes `.claude/rules/security.md`, `.claude/rules/review.md` or
`.claude/agents/reviewer.md`.

### step3: fix the maintenance scripts

Why: scripts and hooks have proofs of their own; only conflicts and duplicates inside the maintenance or with a
product rule, never a pair of scripts of BR-6. Covers: BR-5, BR-6, AC-3. Proofs: those of each area it changes, as
`bash tests/check.sh --list` prints them (for example `bash tests/test-caw-work.sh`, `bash tests/test-caw-guard.sh`,
`bash tests/test-caw-layers.sh`, the flow rehearsal for the git flow); none when nothing is confirmed there.

## Findings

step1, 2026-12-09: the analysis of four areas (BR-1), each finding with both places, the quoted lines, its kind and the fix it proposes; the revalidation of each one follows the list (BR-4). A, R and S name the same case in three findings: A-3, R-1 and S-10; A-2 and R-2; A-9 and R-10.

### Rules and CLAUDE.md

- R-1, conflict (same as A-3). `.claude/rules/models.md` "Ignore": the `VERIFICATION:` line dropped vs `CLAUDE.md` "Pilot mode" and `caw-pilot` "Mapping" (the verification mode exists here). Fix: delete the Ignore bullet; a Mapping row: `VERIFICATION:` gives the `/caw-pilot` mode.
- R-2, conflict (same as A-2). `.claude/session-index.md` Ignore of `rules/quality.md` vs `process.md` step 4 and `git.md` "Proofs" citing its "Tests".
- R-3, conflict. `workspace/rules/review.md` "Two roles": "the suite of the difference runs at `/merge`, with the review" and `workspace/rules/quality.md` "Tests" (promotions run suites) vs `.claude/rules/process.md` step 5 "Never a suite because it exists." / "no suite and no test installation" and `CLAUDE.md` step 5. No layer ignores or maps those product sentences. Fix: Ignore them in `.claude/rules/review.md` and in the scoping of `quality.md`.
- R-4, conflict. `.claude/rules/security.md` "What never goes in": a change that weakens a protection "needs the owner's explicit approval (a request or the conversation)" vs `.claude/rules/product.md`: a change to the mandatory core (hooks, deny rules) "needs a plan with the owner's decision, not only a request". Fix: name the plan for the mandatory core and the hard rules.
- R-5, conflict. `CLAUDE.md` step 4: "only a hard rule (`.claude/rules/security.md`) refuses" vs `workspace/rules/review.md` "Findings": a BLOCKER is a hard rule, a correctness defect, a change out of scope, a real security risk, an AC not proven. Fix: "the review refuses only a BLOCKER (`review.md` "Findings")".
- R-6, conflict. `.claude/rules/scripts.md` "CAW rules": "A script in `tests/` is exercised by running it, and gets `bash -n` and shellcheck by hand." vs the same section: lint through the product's containers and the area's recorded proofs. Fix: delete or narrow to a script with no area.
- R-7, conflict. `.claude/rules/docs.md` "Ignore": "The rules of a project, a POC, a component, an SDK and a project root repo" vs the same file's "Mapping" row of the root `CHANGELOG.md` and `.claude/rules/review.md` question 1, which rely on the product's CHANGELOG bullet. Fix: keep the CHANGELOG bullets out of the Ignore.
- R-8, conflict. `.claude/rules/docs.md` "Mapping": the root `CHANGELOG.md` sections "released with the product's" vs `.claude/rules/git.md` "Remote": two independent series, `vmX.Y.Z` the version of the root `CHANGELOG.md`, every publication makes it. Fix: reword the row.
- R-9, conflict. `.claude/rules/git.md` "Remote": hooks push "after each commit, amend, rebase or merge" vs the same section: "no rebase or amend of a pushed commit" (every commit is pushed at once). Fix: "after each commit or merge".
- R-10, conflict (with A-9). `.claude/rules/models.md` "CAW rules": "Effort `high` for hooks, the installer, security and risky actions; the effort of the stage otherwise." vs its table: "high for hooks and the installer, else medium". Fix: the table cell follows the bullet.
- R-11, conflict. `CLAUDE.md` step 3: "stages with effort" in the request vs `process.md` step 3, `workspace/rules/models.md` "Effort of a step" ("never in its file"), `workspace/templates/request.md` §11. Fix: "stages (their effort in the index)".
- R-12, duplicate. `CLAUDE.md` "Commits": Conventional Commits, one logical change, `[#automatic-agent-commit]`, no trailer vs `workspace/rules/git.md` "Commits" and `.claude/rules/git.md` "CAW rules". Fix: keep the attribution setting and the pointer.
- R-13, duplicate. `.claude/rules/process.md` step 4 "The rule of the proof ..." and `CLAUDE.md` step 5 "use, not development" vs `workspace/rules/quality.md` "Tests". Fix: point to it.
- R-14, duplicate. `.claude/rules/process.md` step 4: the agent is the developer of the stage, no independent review during the stages vs `workspace/rules/review.md` "Two roles". Fix: keep the difference, point to it.
- R-15, duplicate. `.claude/rules/process.md` step 4 "A doubt never stops a stage ..." and step 6 "No warnings, the normal result ..." vs `workspace/rules/security.md` "Warnings" (which says it is never restated) and `workspace/rules/git.md` "Waves" step 2. Fix: pointers, keep the clone-specific `fix` and `request`.
- R-16, duplicate. `.claude/rules/process.md` intro (status, order... live only in the index; never a table) and step 3 "never a table" vs `workspace/rules/index.md` "Ask the script". Fix: keep the first sentence.
- R-17, duplicate. `.claude/rules/process.md` step 4 "Say the effort of each stage as it starts." and "Writers run in parallel only on disjoint paths." (also `CLAUDE.md` step 4) vs `workspace/rules/models.md` "Effort of a step" and "When to delegate" (drifted: drops "or each in its own clone"). Fix: remove, rely on `models.md`.
- R-18, duplicate. `.claude/rules/process.md` step 4 and step 6: the request moves once to `doing`, never again; no backlog vs `workspace/rules/git.md` "Requests" and `.claude/rules/git.md` "Mapping". Fix: once, as a pointer.
- R-19, duplicate. `.claude/rules/git.md` "Remote": `qa` and `main` move only by the git flow on the owner's order; never rewrite published history; tags annotated, never moved vs `workspace/rules/git.md` "The flow", "Authorization", `.claude/rules/security.md` row 1. Fix: keep the differences.
- R-20, duplicate. `.claude/rules/git.md` "Remote": "Starting a request over is not a force push ..." vs `workspace/rules/git.md` "Work area" (same text). Fix: delete.
- R-21, duplicate. `.claude/rules/git.md` "Proofs": "Tests that build repositories live only here ..." vs `workspace/rules/git.md` "Testing git" and `workspace/rules/scripts.md`. Fix: keep the folder names.
- R-22, duplicate. `.claude/rules/scripts.md` "CAW rules": a script's tests run in the stage that changes it, never at a merge... vs `workspace/rules/scripts.md` "Writing a script". Fix: keep `tests/proofs.json` and the record.
- R-23, duplicate. `.claude/rules/review.md` "CAW rules": "Into `developer`: what is already on `developer` was reviewed by the merge that brought it; never again." vs `workspace/rules/review.md` "When". Fix: delete.
- R-24, duplicate. `.claude/rules/review.md` "CAW rules": "The warnings: at a merge into `developer`, at `/caw-bugfix` and at `/caw-promote main`, the warnings board ..." vs `workspace/rules/review.md` "Findings" and `workspace/rules/git.md` "Waves" step 2. Fix: delete, or a Mapping row.
- R-25, duplicate. `.claude/rules/security.md` "Hard rules here" row 3 (a merge into a base without the owner's order) vs `workspace/rules/security.md` "Hard rules" row of a merge into a permanent branch, through the layer's Mapping. Fix: delete row 3.
- R-26, duplicate. `.claude/rules/docs.md` "CAW rules": line 1 of each translation vs `workspace/rules/docs.md` "Placement and language". Fix: keep "from the repository root" and the recompute.
- R-27, duplicate (within). `.claude/rules/security.md` "Hard rules here" row 2 (the checks of the transition commits) vs `.claude/rules/git.md` "Remote". Fix: point to `git.md` for the checks.
- R-28, duplicate (within). `CLAUDE.md` step 4 and `process.md` step 4: explicit model and effort, high for hooks... vs `.claude/rules/models.md` "CAW rules". Fix: pointers.
- R-29, duplicate (within). `CLAUDE.md` step 6 and "The trail and the prompts", `process.md` step 6: other pushes only when the owner asks; the versioning vs `.claude/rules/git.md` "Remote". Fix: point to `git.md`.
- R-30, duplicate (within). `CLAUDE.md` step 1, `process.md` step 1, `.claude/rules/docs.md` "`maintainers/` is public ..." vs `.claude/rules/security.md` "What never goes in". Fix: keep `security.md`.
- R-31, duplicate (within). `.claude/rules/docs.md` "Ignore" and `process.md` step 6 (translations once per cycle) vs `.claude/rules/docs.md` "CAW rules" and `models.md` table (effort twice). Fix: keep `docs.md` for when, `models.md` for model and effort.
- R-32, duplicate (within). `CLAUDE.md` steps 3 and 6, `process.md` steps 2 and 6: committed in a clone, nothing at the root but the transition commits vs `.claude/rules/git.md` "Remote". Fix: keep `git.md`, pointers elsewhere.

### Skills

- S-1, conflict. `.claude/skills/caw-request/SKILL.md` "Ignore": "here the lookup goes on in `maintainers/requests/`, `doing/`, `.work/requests/` and `.work/notes/`" vs the same file "CAW rules": "Never list a folder of `maintainers/` to find a request." and `workspace/rules/index.md`. Fix: drop the `maintainers/` folders from the Ignore.
- S-2, conflict. `caw-request` "Mapping": `start` first, then `open --request` "(`--resume` the same)" vs the same file "A request in progress" ("Neither makes a start commit") and `tests/caw-work.sh start` (refuses a request in `doing`). Fix: `--resume` with no `start`.
- S-3, conflict. `caw-request` "CAW rules": a stage that stops writes `## Stopped` in the request's file (path from `index show`) vs `workspace/rules/skills/request/SKILL.md` step 8 (`.work/request.md` copied into `to-do`) and `.claude/rules/process.md` step 4 (into `.work/request.md`). Fix: the layer ignores step 8's copy; a request of the index, else `.work/request.md`.
- S-4, conflict. `.claude/skills/caw-bugfix/SKILL.md` "Mapping": `python3 -I -B workspace/scripts/index.py --root maintainers show <name>` (and the tags from git) vs `tests/caw-work.sh index` (adds `--group-alias all=prod --self-repo claude-cli-agents-workspace`, without which `show` cannot find this repository). Fix: `bash tests/caw-work.sh index show request:<name>`; the raw `index.py add` rows of `caw-merge` the same.
- S-5, conflict. `caw-bugfix` "CAW rules": "A doc it changes that has a translation: the translation in the fix." vs `.claude/rules/docs.md` (translations once per cycle; pending between promotions) and its own Mapping (`--i18n-pending` for a fix of `qa`). Fix: only a fix of `main`.
- S-6, conflict. `caw-bugfix` "Mapping": the gate's phase 1 = the `proof:` line of `bugfix <work> --version` vs its "CAW rules" order (review, then `--version`) and the product's order (phase 1 before the review). Fix: map phase 1 to the command, before the review.
- S-7, conflict. `.claude/skills/caw-merge/SKILL.md` "Ignore": "The review of the product's skill: here `.claude/rules/review.md` ..." vs the same file "Mapping" (`rules/review.md` → `.claude/rules/review.md`, the qa of the merge) and "Fixes and findings", which rely on product step 5. Fix: delete the Ignore bullet.
- S-8, conflict. `caw-merge` "Ignore": the Execution block written before phase 1, and "Fixes and findings": "its checks name the commands of the passing run" vs product `merge` step 8: each check names the run it reports (the last phase 1, the closing check). Fix: the block records the proofs and the last validations; the closing check only in the summary.
- S-9, conflict. `.claude/skills/caw-commit/SKILL.md` "Ignore": "The step that checks a project's `CHANGELOG.md`" vs product `commit` step 4: "Never write `CHANGELOG.md`: `/merge` writes it from the commits ..." (no product step checks a changelog). Fix: delete the Ignore bullet.
- S-10, conflict (same as A-3, R-1). `.claude/skills/caw-pilot/SKILL.md` "Mapping" keeps the verification mode and product step 5 (`VERIFICATION: auto`) vs `.claude/rules/models.md` "Ignore".
- S-11, conflict. `caw-pilot` "CAW rules": the detailed check on what `bash tests/caw-work.sh publish <work>` published (a script: its proofs; documentation: the rendered pages) vs `tests/caw-work.sh` `publish` (a test installation for a script or a rule; "nothing to publish" for documentation). Fix: per kind of change, not "what publish published", or align `publish` (with T-5).
- S-12, conflict. `.claude/skills/caw-docker-deploy/SKILL.md` "Mapping": rollback = "the `rollback-latest` tags `run-tools.sh up` wrote, as its `--help` says"; bullet 1 "2: nothing is published now" vs product `docker-deploy` step 4 (answer 2 runs `playground`, which does not exist here) and `run-tools.sh --help` (no procedure). Fix: Ignore the `playground` answer; a concrete rollback or "none".
- S-13, conflict. `.claude/skills/caw-new-request/SKILL.md` "CAW rules": "the `steps` with the effort of each by `.claude/rules/models.md`" vs product `new-request` step 2 and `workspace/rules/request-writing.md` "Effort" (`medium` unless the person confirmed a proposal asked in one question). Fix: delete the clause, or override explicitly.
- S-14, conflict. `.claude/skills/caw-test-install/SKILL.md` description: "Use after a change to the installer, a hook or setup-claude.sh, and before a release." vs `.claude/rules/process.md` step 5 (no test installation at a promotion; a tool when the owner asks) and `caw-promote` step 5. Fix: remove ", and before a release".
- S-15, conflict. `.claude/skills/caw-promote/SKILL.md` "/caw-promote main" step 9: "Check that a fresh installation (`install.sh`) picks up the new `vX.Y.Z`." vs the same skill step 5 and `process.md` step 5 (no test installation). Fix: a statement, as in `caw-bugfix`.
- S-16, conflict. `caw-test-install` "Procedure" step 2: the writable folders without `logs/` vs `.claude/rules/product.md`, `tests/test-install.sh`, `workspace/scripts/aiwp.sh`. Fix: point to `product.md` and `aiwp.sh`.
- S-17, conflict. `caw-merge` "Ignore": removes "the "way down pending" line of step 7" vs the same file "Where the session is", last bullet, which adds the check back (also `caw-request`). Fix: keep the product line, with a Mapping row of the check.
- S-18, duplicate. `caw-bugfix` and `caw-promote` preambles: the owner's command is the order, recorded by the hook; no question in between (git-flow BR-8) vs product `bugfix` and `promote` first paragraphs. Fix: Mapping rows; keep "Any other push keeps asking."
- S-19, duplicate. Closing lines of `caw-bugfix`, `caw-promote`, `caw-merge` ("Never move `developer`, `qa` or `main` ... by any other command") vs the product skills' closing lines, `.claude/rules/git.md` "Remote", `.claude/rules/security.md` "Hard rules here". Fix: delete.
- S-20, duplicate. `caw-bugfix` "CAW rules" way-down bullet vs `caw-promote` "/caw-promote main" step 8 (nearly the same) and product `bugfix` "The way down". Fix: once in `caw-bugfix`, pointer in `caw-promote`.
- S-21, duplicate. `caw-bugfix` "CAW rules": the clone from the last version tag, the review of step 6 effort `high`, moves no request vs product `bugfix` steps 3, 6 and "The end" step 1. Fix: delete, keep the mapped parts.
- S-22, duplicate. `caw-promote` "/caw-promote qa" step 2 (`docs-writer` model and effort), "main" step 6 (effort `high`), step 7 (the document proof and the PR route) vs `.claude/rules/models.md`, `.claude/rules/docs.md`, product `promote` "The production" steps 4 and 6, its own Mapping. Fix: pointers.
- S-23, duplicate. `caw-bugfix` and `caw-promote` step 9: the GitHub release only when the owner asks vs `.claude/rules/security.md` "Mapping". Fix: keep the release notes, cite `security.md`.
- S-24, duplicate. `caw-commit` "In a work clone": `--all`, commits only, company data, stage and commit by the same paths, a refused push vs product `commit` (same, after the Mapping). Fix: keep the mapping of the commands and "No suite before a commit".
- S-25, duplicate. `caw-commit` "At the root" (no clone: refuse) vs `caw-merge` "Where the session is" "No clone" and `.claude/rules/git.md` "Remote". Fix: one text, a pointer in the other.
- S-26, duplicate. `.claude/skills/caw-draft-prompt/SKILL.md` and `caw-new-request` "CAW rules": commit each save by path in the clone, the hooks push vs product `draft-prompt` step 5, `new-request` step 3, `caw-commit` "In a work clone". Fix: one Mapping row per skill.
- S-27, duplicate. `caw-draft-prompt` and `caw-new-request`: "Public text: no company names ..." (two lists that differ) vs `.claude/rules/security.md` "What never goes in". Fix: delete both.
- S-28, duplicate. `caw-draft-prompt` and `caw-new-request`: the plan in the owner's language, `summary` and `keywords` too, no status line vs product `draft-prompt` steps 4-5, `new-request` step 6, `CLAUDE.md` "Language", `process.md` step 2. Fix: delete both.
- S-29, duplicate. `caw-draft-prompt`, `caw-new-request`, `caw-request`: a request runs only once on `origin/developer` vs `.claude/rules/process.md` step 3. Fix: keep `process.md`, the action in `caw-request`.
- S-30, duplicate. `caw-draft-prompt` and `caw-new-request`: ask the index, never list a folder of `maintainers/` vs `workspace/rules/index.md` and `process.md` intro. Fix: keep the subject-specific part.
- S-31, duplicate. `caw-new-request` **Request**: the template headings, no `**State:**`, fields only in the index, `index check` vs product `new-request` step 2 and `process.md` step 3. Fix: keep the `request-format.py --no-focus` check and the plan's name.
- S-32, duplicate. `caw-new-request` **A draft plan given** (write into the plan the options, recommendation, decisions; the plan to `promoted`) vs `.claude/rules/process.md` step 3 last bullet and product step 2. Fix: point to `process.md`.
- S-33, duplicate. `caw-new-request`: the proofs of each stage, never a suite of an area not changed, never `/caw-merge` as a proof vs `workspace/rules/request-writing.md` "Effort", product `new-request` step 3, `process.md` step 4. Fix: keep the mapping to `bash tests/check.sh --list`.
- S-34, duplicate. `caw-new-request` last bullet: `➜ Next: /caw-merge from the clone; then /caw-request <name>` vs product `new-request` step 5 after the Mapping. Fix: keep only the plan-alone line.
- S-35, duplicate. `caw-merge` preamble: "`/caw-merge` takes no parameter ..." vs product `merge` preamble. Fix: delete.
- S-36, duplicate. `caw-merge` "Where the session is", plans and requests bullet vs product `merge` "Plans and requests". Fix: keep the definition and the changelog difference.
- S-37, duplicate. `caw-merge` "The request to dev" (never move by hand, refused, `already`; the timing three times) vs product `merge` step 8. Fix: timing once, keep the differences.
- S-38, duplicate. `caw-merge`: the summary never offers a request in `doing` (`<name> in progress: <work>`) vs product `merge` step 10 and `.claude/rules/process.md` step 6. Fix: delete, or keep the `stale:` mapping.
- S-39, duplicate. `caw-merge` "The two changelogs": entries under `## [Unreleased]` with no version vs product `merge` step 2 and `workspace/rules/docs.md`. Fix: keep what goes where.
- S-40, duplicate. `caw-merge` "The warnings board" vs product `merge` preamble and step 6, `.claude/rules/review.md` "CAW rules". Fix: keep the mapped part.
- S-41, duplicate. `caw-merge` "Push gate", "Fixes and findings" bullets 2-3, "The warnings board": validations again, proofs of the changed area only (four times) vs `.claude/rules/review.md` "CAW rules", `process.md` step 5. Fix: once, in "Push gate".
- S-42, duplicate. `caw-request` "CAW rules" "Prove each stage in the stage ..." vs `.claude/rules/process.md` steps 4 and 5. Fix: pointer, keep the new parts.
- S-43, duplicate. `caw-request` "CAW rules": `start` then `open --request` vs its own Mapping row, `process.md` step 4, `.claude/rules/git.md` Mapping. Fix: keep the Mapping row, the refusal and the list.
- S-44, duplicate. `caw-request` "CAW rules": "Then it moves only as the product's step 8 says ..." and "The steps of the index (the product's step 5) ..." vs product `request` steps 5 and 8, its own Mapping row, `process.md` step 6. Fix: delete, keep the `## Stopped` sentence.
- S-45, duplicate. `caw-request` `--drop` bullet vs `caw-draft-prompt` "Drop" (nearly the same). Fix: one text, a pointer.
- S-46, duplicate. `caw-request` "Profiles": "the `Profile` column of a stage calls the `qa` ... or the `architect` as the product skill says" (the column no longer exists) vs product `request` step 5 and `request-writing.md`. Fix: keep the developer sentence and `attempts.json`.
- S-47, duplicate. `.claude/skills/caw-archive/SKILL.md` "CAW rules": the checks of `archive` vs `.claude/rules/git.md` "Remote" and `.claude/rules/security.md`. Fix: pointer.
- S-48, duplicate. `.claude/skills/caw-profile/SKILL.md` "CAW rules": "The developer pushes nothing by hand ..." vs `workspace/rules/agents/developer.md` and `.claude/rules/git.md` "Remote". Fix: delete.
- S-49, duplicate. `caw-test-install` "Procedure" steps 3 and 4: the root list and the mandatory hooks vs `.claude/rules/product.md`. Fix: reference.
- S-50, duplicate. `caw-docker-deploy` "CAW rules" bullet 1 and `caw-test-install` step 0: the box C procedure vs product `docker-deploy` step 4. Fix: keep the guard call, cite the product step.

### Agents, session index and boxes

- A-1, conflict. `.claude/agents/{developer,architect,qa,reviewer}.md` preamble: "this agent file of the product is the one product file you follow as instructions (`CLAUDE.md` "Layout")" vs the same files' "Mapping" rows sending to `workspace/rules/quality.md`, `workspace/rules/rules.md`, `workspace/templates/request.md` and the rule layers. Fix: "this agent file and the product files its Mapping names are the only product files you follow as instructions".
- A-2, conflict. `.claude/session-index.md` "Ignore from the product index": "`rules/quality.md`: the maintenance does not follow it; a request may bring it in." vs `.claude/rules/process.md` step 4 "The rule of the proof (`workspace/rules/quality.md` "Tests")", `.claude/rules/git.md` "Proofs", the agent layers' Mapping row of `rules/quality.md`. Fix: the Ignore bullet says it is not loaded with code here, its "Tests" section is the rule of the proof.
- A-3, conflict. `.claude/rules/models.md` "Ignore": "Brief, the `VERIFICATION:` line: this repository has no verification mode." vs `.claude/skills/caw-pilot/SKILL.md` "Mapping" (`rules/quality.md` "Verification mode" | the same rules) and `.claude/assisted.md` "Mapping"; `workspace/rules/agents/developer.md` "no `VERIFICATION:` line: run none and report it in `OPEN`". Fix: delete the `models.md` Ignore bullet.
- A-4, conflict. `.claude/assisted.md` "Ignore": "The start context line `Pilot mode: ...`: the root learns the mode from `CLAUDE.md` "Pilot mode" and the file it imports." vs `CLAUDE.md` "Pilot mode": "... gives the mode in a line `Pilot mode: ...`, which wins." Fix: as `caw-pilot`: a work clone from the line of `tests/caw-session-index.py`, which wins.
- A-5, conflict. `.claude/agents/qa.md` "CAW rules": "No Docker copy, Bruno or screens here; Sonar only if the brief asks." vs `.claude/skills/caw-pilot/SKILL.md` "CAW rules"/"Mapping": the Docker copy is `bash tests/caw-work.sh publish <work>` for a tool of `workspace/tools/`. Fix: no Bruno; the Docker copy only for a tool of `workspace/tools/`, screens only on its rendered pages.
- A-6, conflict. `.claude/agents/qa.md` "CAW rules": "the full run (`bash tests/check.sh --all`) only when the brief asks" vs `.claude/rules/process.md` step 5 and `CLAUDE.md` step 5: the full run is a tool the owner asks for. Fix: only when the owner asked for it (the brief says so).
- A-7, conflict. `.claude/agents/reviewer.md` frontmatter: "once per merge (/caw-merge into developer or main)" vs `CLAUDE.md` step 6 (`/caw-merge` takes the work into `developer`) and `.claude/rules/review.md` "CAW rules" (the final review of `/caw-promote main`). Fix: into developer, the final review of `/caw-promote main` and `/caw-bugfix`, or when the owner asks.
- A-8, conflict. `.claude/agents/docs-writer.md`: "Then the translations in `i18n/pt-BR/<path>` and `i18n/es/<path>` for every changed document that has them" vs `.claude/rules/docs.md` "CAW rules" (once per cycle, at `/caw-promote qa`, one `docs-writer` call), `process.md` step 6, `models.md` table. Fix: translations only when the brief is the cycle's call.
- A-9, conflict. `.claude/agents/script-engineer.md` frontmatter "effort: high" vs `.claude/rules/models.md` table: "high for hooks and the installer, else medium". Fix: `effort: medium`.
- A-10, conflict. `.claude/assisted.md` row M2: "Small: it goes on in a clone; large: `/caw-new-request` first" vs `.claude/rules/process.md` intro: "a typo fix may skip 2 and 3". Fix: M2 says a typo fix.
- A-11, conflict. `.claude/flow-probe.md` "The log": appended to `logs/flow-probe.jsonl` of the root vs `CLAUDE.md` step 4: "writes and commits only in the clone". Fix: the git-ignored `logs/` of the root named as the exception, with the temporary probe.
- A-12, conflict. `.claude/agents/qa.md` "CAW rules": `qa-copy.py` writes under `<repository root>/workspace/tmp/qa/` vs `.claude/rules/scripts.md` "Mapping": "`tmp/` of the workspace | `tmp/` of this repository". Fix: `scripts.md` says a product script run from the root writes its `tmp/` under `workspace/tmp/`.
- A-13, duplicate. `.claude/agents/developer.md` "CAW rules": "Public repository: no company term, personal path or secret in what you write" vs `.claude/rules/security.md` "What never goes in" (reached through the product developer's `rules/security.md` and the Mapping). Fix: remove.
- A-14, duplicate. `.claude/agents/developer.md` "CAW rules": "Never commit, merge or push: the session does, in the clone." vs `workspace/rules/agents/developer.md` "Never commit, merge or push." Fix: remove.
- A-15, duplicate. `.claude/agents/developer.md` and `script-engineer.md`: "Never run the product's hooks or `setup-claude.sh` inside `workspace/`." vs `CLAUDE.md` "The product is code". Fix: remove both.
- A-16, duplicate. `.claude/agents/developer.md` and `script-engineer.md`: the proofs run through `bash tests/caw-work.sh run <work> -- <proof>`, no other suite, never `tests/check.sh` vs `.claude/rules/process.md` step 4, `.claude/rules/scripts.md` "CAW rules". Fix: keep the pointer to `process.md` step 4 and the markdownlint / `validate.sh` lines.
- A-17, duplicate. `.claude/agents/architect.md` "CAW rules": decision records in `workspace/docs/decisions/`, the plan in the owner's language, "in English", the `product.md` sentence vs `.claude/rules/docs.md` "Mapping", `CLAUDE.md` "Language", `process.md` step 2, `.claude/rules/product.md`. Fix: pointers only.
- A-18, duplicate. `.claude/agents/qa.md` "CAW rules": "A tool not installed: ask for the owner's authorization in `OPEN`." and the company-term line vs `workspace/rules/agents/qa.md` and `.claude/rules/security.md` "What never goes in". Fix: remove both.
- A-19, duplicate. `.claude/agents/reviewer.md` "CAW rules": read the range, the product is code, "BLOCKER also for a secret in the diff", "Rare hypotheses ... are not findings", "Never edit, commit or push" vs `workspace/rules/agents/reviewer.md`, `workspace/rules/review.md`, `CLAUDE.md`. Fix: keep the command form, the Bash read-only line, "a personal path is a FIX".
- A-20, duplicate. `.claude/agents/reviewer.md` "CAW rules": the company term as case 1, and the subagent model/effort/4 at once/brief vs `.claude/rules/security.md`, `.claude/rules/models.md`, `workspace/rules/models.md`, `workspace/rules/agents/reviewer.md`. Fix: remove both.
- A-21, duplicate. `.claude/agents/docs-writer.md`: source of truth, line 1 of a translation, links in a translation vs `workspace/rules/agents/docs-writer.md` and `.claude/rules/docs.md` "CAW rules". Fix: a layer over the product agent, or remove the three bullets.
- A-22, duplicate. `.claude/agents/requirements-analyst.md`: plan decisions, BR/AC checks, stage effort (drifted: no "risky actions"), no technical choices vs `process.md` step 2, `workspace/rules/agents/requirements-analyst.md`, `models.md`. Fix: a layer over the product agent.
- A-23, duplicate. `.claude/agents/script-engineer.md`: tests first, scenarios, suite in `check-workspace.sh`, lint command, "Never commit." vs `workspace/rules/scripts.md`, `.claude/rules/scripts.md`, `workspace/rules/models.md`. Fix: a layer over `workspace/rules/agents/script-engineer.md`.
- A-24, duplicate. `.claude/agents/verifier.md` (run once, no fix, 5 lines per failure, 30 lines) and `web-researcher.md` (URL and access date) vs `workspace/rules/agents/verifier.md`, `workspace/rules/agents/web-researcher.md`. Fix: layers over the product agents.
- A-25, duplicate. `.claude/session-index.md` "CAW index": the index trigger "never a table or a folder" and the rows of `docs.md` (`i18n/`, `maintainers/`) and `scripts.md` (`tests/`, `install.sh`) vs `process.md` intro, `CLAUDE.md` step 2 and the layers' own `paths:`. Fix: shorten the trigger; drop the rows the `paths:` cover.
- A-26, duplicate. `.claude/assisted.md` preamble: "Read only when the root `CLAUDE.md` "Pilot mode" gives `assisted`, or the owner runs `/caw-pilot assisted`." vs `CLAUDE.md` "Pilot mode" and `workspace/rules/assisted.md`. Fix: remove the sentence.

### Maintenance scripts

- T-1, conflict. `tests/check.sh` `repo_terms()` (lines 347-376): a match sets `failed=1`, "FAIL repo-terms: the lines above hold a company term ..." (run by `--merge` and `--validations`) vs `.claude/rules/security.md` "What never goes in": "A company term is case 1 of a warning ..., asked once, never a refusal" and `tests/lib/terms.sh` line 4. Fix: a WARNING with the `--accept-terms` route, no `failed`.
- T-2, conflict. `tests/check.sh` usage (lines 89-91): "The fixtures themselves run against the reviewer only at the production (/caw-promote main)" vs `.claude/skills/caw-promote/SKILL.md` (the review fixtures are tools, only when the owner asks), `tests/proofs.json` area `review-fixtures`, `tests/review-fixtures.sh` (lines 12-13). Fix: the help says when the owner asks.
- T-3, conflict. `tests/proofs.json` area `product-scripts`, proof `product-gate`: `bash tests/check.sh --part product ...` vs `.claude/rules/process.md` step 4 ("never with the full run or `tests/check.sh`") and `.claude/skills/caw-request/SKILL.md` ("never `tests/check.sh`"). Fix: the exception of a proof of `tests/proofs.json` named in the rule and the skill, or the proof calls the product gate directly.
- T-4, conflict. `tests/check.sh` usage (lines 97-99): `--part` is "the plan of a promotion that changed only one of them" vs `tests/lib/flow.sh` `proof_plan()` (lines 175-180): the plan is only `--validations`, "no suite and no test installation"; `process.md` step 5. Fix: drop the promotion clause from the help.
- T-5, conflict. `tests/caw-work.sh` `cmd_publish()` (line 1675): a test installation for `workspace/rules/* | workspace/AGENTS.md | workspace/CLAUDE.md | .claude/*` vs `tests/proofs.json` area `installer` and `.claude/rules/product.md` (nothing of `.claude/` reaches an install). Fix: decide by `tests/proofs.py areas <path>`.
- T-6, conflict. `tests/caw-work.sh` `run` (`script_reason()`, lines 1407-1413): "with no option before" the file (so no `python3 -I <file>`) vs `.claude/rules/scripts.md` "CAW rules": "Python runs with `python3 -I`". Fix: `run` accepts `-I` and `-B`.
- T-7, conflict. Six definitions of the main root of a work clone that disagree: `tests/caw-guard.py` `main_root()` (marker `tests/caw-work.sh`), `tests/caw-session-index.py` `main_root_of_clone()` and `tests/caw-ask-question-format.py` `main_root()` (marker `CLAUDE.md`, `\d`), `tests/lib/flow.sh` `order_root()`, `tests/flow-lab.sh` (lines 141-148), `tests/proofs.py` `find_main_root()` (no marker). Fix: one helper.
- T-8, conflict. `tests/lib/flow.sh` `flow_scan()` (lines 607-616): "NOT moved: a company term in what leaves ..." and `tests/caw-work.sh` help "a term stops it" vs `.claude/rules/security.md`: "never a refusal: only the owner keeps one". Fix: the warning with the keep route.
- T-9, conflict. `tests/caw-guard.py` `main()` (lines 396-398): any exception returns `EXIT_USAGE` (2) vs `.claude/rules/scripts.md`: "`2` a usage error". Fix: exit 1 on a failure to judge.
- T-10, duplicate (drift). `tests/proofs.py` (lines 90-94, 408-440): `IDENTITY_FILE`, `RECORD_FILE`, `ID_RE` `^[0-9a-f]{6,64}$`, the record path vs `workspace/scripts/run-record.py` (lines 87-92): `ID_RE` `^[0-9a-f]{12}$`, `read_identity`, `logs_dir`, `load_record`. Fix: load `run-record.py`.
- T-11, duplicate. `tests/lib/terms.sh` `terms_list()`, `terms_patterns()` and `tests/check.sh` `repo_terms()` (line 359) vs `workspace/scripts/check-workspace.sh` `custom_terms_list()`, `check_custom_terms()` (lines 258-285). Fix: a shared product library.
- T-12, duplicate. `tests/caw-guard.py` line 61 `WORK_NAME`, line 63 `ORDERS` (also `caw-work.sh` 384, `flow-lab.sh` 132, `caw-session-index.py` 47, `caw-ask-question-format.py` 46) vs `workspace/scripts/guard-bash.py` `WORK_NAME` (line 2042), `MERGE_ORDERS` (line 2292), already loaded as `GUARD`. Fix: use `GUARD.WORK_NAME`, `GUARD.MERGE_ORDERS`.
- T-13, duplicate. `tests/caw-work.sh` lines 387-388 `branch_re`, `ordinary_re` (a match skips `flow check-create`) vs `workspace/scripts/git-flow.json` `"types"` and `aiwp-cmds.sh` line 972. Fix: always `flow check-create`.
- T-14, duplicate. `tests/caw-ask-question-format.py` lines 48-53 `REGISTRATIONS` vs `workspace/rules/agents/settings.json` `hooks` of `ask-question-format.py`. Fix: read them from the product's settings.
- T-15, duplicate. `tests/flow-lab.sh` `write_order()` (lines 235-238) vs `workspace/scripts/session-title.py` `append_order()`, `record_merge_order()` (lock, no-follow). Fix: call `caw-order.py` or `append_order`.
- T-16, duplicate (drift). `tests/check.sh` `maintenance_suites()` (lines 269-345): the full run's hard-coded suites vs `tests/proofs.json` (also `guard-flow-unit`, `proofs-unit`, `check-modes`, which the full run never runs); `.claude/rules/git.md` "Proofs": the map is the one place. Fix: take them from `tests/proofs.py list --json`.
- T-17, duplicate. `tests/caw-migrate-index.py` line 149 `DELIVERED = ('dev', 'qa', 'main')` vs `workspace/scripts/index.py` line 299 `SATISFIED`. Fix: `ix.SATISFIED`.
- T-18, duplicate (two copies that differ). `tests/caw-guard.py` line 147 `PRODUCT_COMMAND` (trailing guard) vs `tests/lib/flow.sh` `flow_require_order()` line 57 sed (no trailing guard: `/merged` becomes `/caw-merged`). Fix: one rule.

### Revalidation

Four `qa` subagents with no context of the analysis (claude-opus-5-5, effort `medium`), one per area, each finding checked from the files: 120 confirmed, 6 dropped (A-6, R-3, R-9, S-6, S-13, T-16), each with its reason below; a case confirmed in more than one area (A-3, R-1, S-10; A-2, R-2; A-9, R-10) is fixed once. One confirmed conflict has an intent neither reading decides: R-5 (BR-5).

#### Revalidation of R-1 to R-32: 30 confirmed, 2 dropped

- R-1 confirmed: the pilot mode stays; the `models.md` Ignore bullet becomes a Mapping row.
- R-2 confirmed: the citations stay; the Ignore narrows.
- R-3 dropped: explicit Ignores already resolve it (`caw-merge` "Ignore": no suite runs because the merge happens; `caw-promote` "Ignore": no suite and no test installation at a promotion); the product's suite of the difference maps to the check of the recorded proofs.
- R-4 confirmed: `product.md`'s plan stays (`security.md` hard-rule row 4 already requires one).
- R-5 confirmed, intent undecidable: the product itself disagrees. `workspace/rules/security.md` "Hard rules": "A hard refusal (a `deny`, a refusal of a hook or of the gate, a BLOCKER that stops a merge) exists only for this closed list. Each hook, the gate and `rules/review.md` refuse only what is here.", which `CLAUDE.md` step 4 echoes, vs `workspace/rules/review.md` "Findings": a BLOCKER also for a correctness defect, a change out of scope, a real security risk, an AC not proven. The warning of this request (BR-5).
- R-6 confirmed: the containers and proofs bullets stay.
- R-7 confirmed: the Mapping and the CHANGELOG bullets stay; the Ignore narrows.
- R-8 confirmed: `git.md` stays.
- R-9 dropped: the hook trigger list describes a mechanism; an amend or rebase of a commit whose push was refused is not of a pushed commit; the layer's Ignore of the clone bullet handles the rest.
- R-10 confirmed: the bullet stays.
- R-11 confirmed: the effort in the index stays.
- R-12 to R-32 confirmed (duplicates), each against the quoted product or maintenance lines.

#### Revalidation of S-1 to S-50: 48 confirmed, 2 dropped

- S-1 confirmed: the CAW rules stay; the `maintainers/` folders leave the Ignore.
- S-2 confirmed: "A request in progress" stays (`--resume` with no `start`; `tests/caw-work.sh` line 755 refuses a `start` in `doing`).
- S-3 confirmed: `process.md` stays; the layer ignores the copy of step 8.
- S-4 confirmed: `bash tests/caw-work.sh index show` stays.
- S-5 confirmed: the caw-bugfix rule stays and `docs.md` gets the fix exception: `/caw-promote main` runs strict validations on a candidate that holds the `qa` fix, so the finding's "only a fix of `main`" would break that check.
- S-6 dropped: the Mapping and the "CAW rules" agree (proofs, review, `--version`, its proof line); the place after the review differs from the product on purpose.
- S-7 confirmed: the Mapping stays; the Ignore bullet goes.
- S-8 confirmed: the placement before phase 1 stays; the block records the proofs and the earlier validations, the closing check only in the summary.
- S-9 confirmed: product step 4 stays; the bullet goes.
- S-10 confirmed: the pilot side stays; the `models.md` Ignore goes.
- S-11 confirmed: the per-kind checks stay; the link to what `publish` published changes.
- S-12 confirmed: "nothing is published now" stays (Ignore the `playground` answer); the rollback gets a concrete command or "none".
- S-13 dropped: "effort of each by `.claude/rules/models.md`" is a deliberate layer override, consistent with `models.md`, `process.md` step 4 and `CLAUDE.md`.
- S-14 confirmed: `process.md` stays; ", and before a release" goes.
- S-15 confirmed: `process.md` stays; step 9 becomes a statement.
- S-16 confirmed: `product.md` and `aiwp.sh` stay; the skill points to them.
- S-17 confirmed: the behavior stays; the Ignore entry goes, with a Mapping row for the check.
- S-18 to S-50 confirmed (duplicates), each against the quoted product or maintenance lines.

#### Revalidation of A-1 to A-26: 25 confirmed, 1 dropped

- A-1 confirmed: the preamble and the Mapping of the four profiles disagree; the Mapping stays, the preamble widens.
- A-2 confirmed: `session-index.md` ignores `quality.md`, `process.md` step 4 takes its "Tests"; `process.md` and `git.md` stay.
- A-3 confirmed: `caw-pilot` stays, the `models.md` Ignore bullet goes.
- A-4 confirmed: `CLAUDE.md` and `caw-pilot` stay.
- A-5 confirmed: `caw-work.sh` `cmd_publish` exists; the qa line drops only Bruno.
- A-6 dropped: the qa runs the full run only when its brief asks, and `process.md` governs when a brief may ask it (the owner asked); they do not order different things.
- A-7 confirmed: `/caw-merge` goes only into `developer`; `CLAUDE.md` and `review.md` stay.
- A-8 confirmed: `docs.md` stays.
- A-9 confirmed: the `models.md` table stays.
- A-10 confirmed: `process.md` stays.
- A-11 confirmed: the git-ignored probe log stays, `CLAUDE.md` step 4 names it.
- A-12 confirmed: `qa-copy.py` lines 236-237 write under its own `tmp/qa`; the Mapping gets the exception.
- A-13 to A-26 confirmed (duplicates), each against the quoted product or maintenance lines.

#### Revalidation of T-1 to T-18: 17 confirmed, 1 dropped

- T-1 confirmed: the security rule stays (a WARNING with the `--accept-terms` route).
- T-2 confirmed: "when the owner asks" stays.
- T-3 confirmed: `proofs.json` stays as the map; `process.md` step 5 already allows the full run as the proof of its own area, so the rule and the skill name the exception.
- T-4 confirmed: `proof_plan` and `process.md` stay; the promotion clause leaves the help.
- T-5 confirmed: the areas of `proofs.json` stay.
- T-6 confirmed: the rule stays; `run` accepts `-I` and `-B`.
- T-7 confirmed: one helper, the shape `caw-work.sh open` creates (work-name pattern plus marker), as `caw-guard.py` checks it.
- T-8 confirmed: the security rule stays (a warning with the keep route).
- T-9 confirmed: the rule stays (exit 1); `caw-guard.sh` asks on any non-zero exit.
- T-10 confirmed: a copied rule inside a script with another job, not a script pair; drifted (`{6,64}` vs `{12}`).
- T-11 confirmed: the product has no terms library, so it is copied logic, not a pair.
- T-12, T-13, T-14, T-15, T-17, T-18 confirmed (duplicates), each against the quoted lines.
- T-16 dropped: both sides are maintenance and no rule says the full run runs every proof of the map; `check.sh` defines the full run by its own steps.

### Confirmed and not fixed, and the warning

- R-5: its intent was not decidable (the product disagreed with itself on what refuses a merge): the warning of this
  request (BR-5), W-1, answered `fix` by the owner on 2026-12-10. Fixed: `workspace/rules/security.md` "Hard rules"
  keeps the closed list for a refusal of what the human asked, and a BLOCKER of a review, which returns the agent's own
  work, is defined by `workspace/rules/review.md` "Findings" alone; `CLAUDE.md` step 4 and
  `workspace/docs/overview.md` say the same. The change of a mandatory core file stands on that decision
  (`.claude/rules/product.md`).
- T-11: the fix needs a terms library in the product, and a duplicate changes nothing of the product (BR-6); the pair
  goes with the shared libraries of `product-first-maintenance-rule`.

## Execution

Branch `refactor/maintainer-layer-conflicts`, work `2026-12-09-maintainer-layer-conflicts`, into `developer` by the
owner's `/caw-merge`. It ran without `start` (its `notWith` requests were in `doing`), on the owner's order, so it goes
from `to-do` to `dev` here.

- step1 (`c815202`), the section "Findings": 126 candidates in four areas (rules and `CLAUDE.md`, skills, agents with
  the session index and the boxes, scripts), each revalidated by a `qa` with no context: 120 confirmed, 6 dropped
  with the reason; the same case confirmed in two areas is fixed once.
- step2 (`ed1617b`), the rules, skills, agents, session index, boxes and `CLAUDE.md` keep only their difference over
  the product; five agents become layers. `3f77818` merged `origin/developer` (`product-urgent-fixes`), keeping its
  new rules and this step's removals.
- step3 (`081b859`), the maintenance scripts: a company term is a warning with `--accept-terms`, one helper
  (`tests/lib/caw_common.py`) for the main root, the orders and the work name, the product's constants and modules read
  instead of copies, `caw-work.sh` `publish`, `run` and `open` aligned, `tests/lib/layers.sh` requires the layer of
  every agent with a product counterpart. `d4c7221`, the planted-defects proof with `--jobs 4`.
- `8cd6eb1`, W-1 (R-5), answered `fix` by the owner: `workspace/rules/security.md` "Hard rules" and
  `workspace/rules/review.md` "Findings" agree, and `CLAUDE.md` step 4 and `workspace/docs/overview.md` say the same.
- `02e43e2` merged `origin/developer` at this merge; its one conflict (`.claude/skills/caw-merge/SKILL.md`, "Where the
  session is") kept this branch's side, since the lines `developer` added restate the product's "Plans and requests".
- `94b45bc` merged `origin/developer` again, once `changelog-version-groups` reached it during this merge. Its
  conflicts kept both: the groups of the changelogs (`.claude/rules/docs.md` "Changelogs", `/caw-merge`,
  `/caw-promote` step 9, `/caw-bugfix`'s `### Fixed`, the one tag per series of `.claude/rules/git.md`) over this
  branch's removals of what restated the product; in `tests/flow-lab.sh` step `second`, the new numbering
  (`v0.3.0-rc.1`, `one_tag_per_series`) with this branch's company term kept by `--accept-terms`; the help of
  `tests/test-check.sh`, both lines. `b4b2d5d` rewrote the changelog entries in groups; `9350fcc`, the blank lines
  around the "Changelogs" heading of `.claude/rules/docs.md` that markdownlint asked.
- The qa of this merge (`claude-opus-5-5`, `high`, read only, no mutation): pass, no BLOCKER or WARNING; T-8 weak for
  `bugfix` and `down`, one FIX. The review (`claude-opus-5-5`, `medium`): APPROVED, no BLOCKER or WARNING, three
  FIXes, applied: `a21a931`, a scenario of `tests/test-caw-work.sh` for `--accept-terms` of `bugfix` and `down` (a
  term reaches the remote only through `push --accept-terms`, so the publication and the way down send nothing new
  to scan; the option is taken only last); `4bade6a`, `/caw-promote` step 9 states again that a fresh installation
  picks up the version (the merge `94b45bc` had brought back "Check that", undoing S-15); `d5892e8`, the changelog
  entries of the layers in the existing group `Maintenance layers (minor)`.
- `c9076be` merged `origin/developer` a third time (`status-panel-next-and-none`, `changelog-patch-groups`), with no
  conflict; the entries of this request stay in their minor groups, each a change of use (a rule, an output).
- `7179722` merged `origin/developer` a fourth time (`session-numbering`, `operation-end-fixes`), its conflicts in
  `.claude/rules/process.md`, `/caw-bugfix`, `/caw-merge` and `/caw-promote` keeping the closing board and the footer
  it brought over this branch's removals; `/caw-merge`'s mapping of the in-progress line follows the product's move
  to the closing board.

Decisions taken while running: from the owner's message after step3's first run, the new rules of the test levels
held for what was left (level 2 once per area at the end of the stage, 15 minutes at most); the one result that broke
them, the planted-defects proof at 17 minutes, became the fix `d4c7221`. Only real warnings reached the owner (the
three cases of `workspace/rules/security.md` "Warnings").

Deviations: T-11 (the company-terms logic repeated in `tests/lib/terms.sh` and `tests/check.sh`) is not fixed: it needs
a library in the product, which BR-6 keeps out; it belongs to `product-first-maintenance-rule`. Seen out of scope:
`workspace/scripts/check-workspace.sh` still fails the product gate on an unaccepted company term inside `workspace/`,
where the rule asks for a warning.

Acceptance criteria:

- AC-1 proven: the section "Findings" and its "Revalidation" (`request-format.py --no-focus`, exit 0).
- AC-2 and AC-3 proven by reading after the fix, step2 and step3, and by the review of this merge.
- AC-4 proven: `bash tests/test-caw-layers.sh` (41 tests) and the layers check of the validations of this merge.

Checks: the proofs of the areas changed, recorded in the execution record of the clone, all passing: step2,
`test-caw-session-index.sh` (25), `test-review-fixtures.sh` (55), `test-caw-layers.sh`; step3, `test_guard_flow.py`
(51), `test-caw-guard.sh` (16), `test-caw-session-index.sh` (25), `test-caw-session-name.py` (10),
`test-caw-ask-question-format.py` (23), `test-caw-migrate-index.py` (16), `test-caw-layers.sh` (41), `test-proofs.py`
(36), `test-check.sh` (10); level 2, `test-caw-work.sh` (86, 505 s), `flow-lab.sh rehearse` (234 checks, 83 s), the
planted defects with `--jobs 4` (9 of 10, the control missed, 357 s); W-1, `test-review-fixtures.sh` (55); after
the merge `94b45bc`, level 2, `test-check.sh` (11) and `flow-lab.sh rehearse` (334 checks, 110 s, in a lab opened
again, since the old one held the changelogs in categories); after the fixes of the review, level 2,
`test-caw-work.sh` (87, 540 s). This merge: `bash tests/check.sh --merge --base origin/developer --i18n-pending`, level 3, on the commit that holds this
block, with the review.

Warnings: W-1 fix in `8cd6eb1`.

Left: T-11, with `product-first-maintenance-rule`.
