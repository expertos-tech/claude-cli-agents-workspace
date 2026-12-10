# process.md

How the project is maintained. Every change goes through these steps; a typo fix may skip 2 and 3.

The requests and plans of `maintainers/` are indexed: `workspace/rules/index.md` holds here, with `maintainers/` for
`custom/` and `bash tests/caw-work.sh index <command>` for `bash scripts/aiwp-cmds.sh index <command>`. Their status
is the folder they are in, and it, their order, criticality, priority, dependencies and steps live only in the
`index.json` the product's script writes; what exists and what runs next is asked of it (`index next`, `index list`,
`index find`, `index show`), never read from a table, a header line or a folder listing.

## 1. Evaluate

- Read the product in `workspace/` as code: what it does, its tests, its docs.
- Real use is evidence, read only: an installed work workspace, session transcripts, the prompt log, measurements
  (`workspace/scripts/performance/measure.py`). Never edit an installed workspace or its custom layer from here.
- A finding that names a company, a customer, a person or a project stays in the git-ignored `.work/` or in the owner's
  custom layer. What reaches the repository is the general lesson, written without those names (`security.md`).

## 2. Plan

- Plans and requests are written in a work clone, never at the root: `/caw-draft-prompt` and `/caw-new-request` open
  one (`bash tests/caw-work.sh open docs/<slug>`) before their first write, or reuse the clone of the conversation or
  of the draft plan they build on, commit each save there by path (the clone's hooks push it), and end with
  `/caw-merge` from the clone, which takes them into `developer` (`git.md` "Remote").
- A loose text of the owner (dictated, hurried) starts as a draft plan of `/caw-draft-prompt`: organized, with the
  gaps as questions, in `maintainers/plans/planning/`, recorded in the index (`index add plan`) with a criticality
  and a priority.
- A plan lives in `maintainers/plans/planning/<kebab-name>.md`: the problem, the options with their trade-offs, a
  recommendation, and numbered decisions (D-1, D-2...) for the owner to answer.
- Ask only what has no best alternative; list the rest as assumed decisions the owner can overturn.
- The plan stays the design reference after the request is written; `/caw-new-request` moves it to `promoted`, naming
  the request (`index move plan:<name> promoted --request <name>`). Its path, wherever it went: `index show plan:<name>`.
- A plan the owner approves in a session (plan mode) is recorded at once, in English and in the request format, as a
  request in `to-do` (`maintainers/requests/to-do/<kebab-name>.md`, `index add request <name> ready=true ...`), in a
  work clone like any request.
- A plan is saved in the owner's language, a request in English (`CLAUDE.md` "Language"); both are shown in the
  owner's language, with one line naming the file and the language it is saved in.

## 3. Request

- With the owner's answers, write `maintainers/requests/to-do/<kebab-name>.md` in the format of
  `workspace/templates/request.md`: objective, business rules (BR-n), acceptance criteria (AC-n, verifiable), out of
  scope, and the stages.
- Record it in the index (`index add request <name>`): `ready` (false for an idea with decisions open), `round`,
  `after` and `notWith` (each `required` or `suggested`), `plan`, and the `steps` with the profile, model and effort of
  each. The order it runs in is the index's (`index next`), never a table.
- A request runs (`/caw-request`) only once it is on `origin/developer`, through `/caw-merge` from the clone that
  wrote it; `bash tests/caw-work.sh start` refuses it before.
- `/caw-new-request` writes plans and requests; `requirements-analyst` finds the gaps of a long or ambiguous one.
- From a draft plan of `/caw-draft-prompt`, `/caw-new-request` first writes into the plan the options, the
  recommendation and the decisions (step 2), with the improvements the owner accepts one by one, then the request;
  the plan moves to `promoted`, naming the request.

## 4. Execute

- One stage at a time (`/caw-request <name>`). Say the effort of each stage as it starts.
- Subagents always get an explicit model and effort (`models.md`). Writers run in parallel only on disjoint paths.
- `/caw-request` works in a clone on a work branch under `.work/clones/<yyyy-mm-dd>-<slug>/` (`claudeMdExcludes`
  covers `.work/**`), so several requests run in separate sessions, each in its own clone. The next request is the one
  of `bash tests/caw-work.sh index next`; a request starts only when `index eligible <name>` passes (its `required`
  predecessors in `dev` or beyond, `ready` true, no `notWith` in `doing`). `/caw-merge` takes each into `developer`,
  one at a time, with `bash tests/check.sh --merge --base origin/developer --i18n-pending` green (step 5).
- A request in `to-do` moves once, to `doing`, before its clone opens: `/caw-request` runs
  `bash tests/caw-work.sh start <name>` at the root (the move of its file and its index entry, a transition commit
  pushed to `developer` within the checks of the script, `security.md`), then opens the clone with `--request <name>`,
  so its branch holds the move. A request in `doing` is resumed or started over, never started again
  (`/caw-request`).
- Release once per batch of requests, after the final review, not once per request; installed workspaces then get one
  reviewed update.
- The rule of the proof (`workspace/rules/quality.md` "Tests"): a fix or an improvement is validated and tested in the
  request that makes it; its tests stay as the tool of the next change to the same thing, never a mandatory run of a
  request, a merge, a promotion or a fix that does not change it. Running `/caw-merge`, `/caw-promote` or
  `/caw-bugfix` is use, not development; what refuses is a guard or a deterministic validation. The owner's two
  examples: a request that changes the merge runs every test of the scripts involved and delivers them on
  `developer`; a request that changes nothing of the merge runs none of them by running the merge.
- The proofs of a stage: each stage of a request names the proofs it calls, those of the areas it changes
  (`tests/proofs.json`, `bash tests/check.sh --list`; `/caw-new-request` writes them). The stage runs them, and no
  other suite, through the execution record: `bash tests/caw-work.sh run <work> --level <n> -- <proof>` (the levels of
  step 5), which keeps the command, its level, the commit and the result (`workspace/scripts/run-record.py`). A stage does not close with a proof of an area it
  changed failing or missing.
- Hooks, the installer, security and risky actions: effort high. The agent is the developer of the stage: it
  implements, tests what it did, fixes and tests again; the stage closes with its own tests of its difference and the
  proofs of its areas (a work session, `workspace/rules/quality.md` "Tests"), never with the full run or
  `tests/check.sh`. No
  independent review runs during the stages, hooks and security included: the one review runs at `/caw-merge`
  (`review.md`). A doubt never stops a stage: a warning, only one of the three cases of `workspace/rules/security.md`
  "Warnings", goes to the warnings board (step 6); a small defect within the scope is fixed and named in `Done`.
- A stage that cannot finish: write where it stopped and the next steps into the request, or into `.work/request.md`.

## 5. Prove

- The levels of `workspace/rules/quality.md` "Test levels" hold here, with their slice, their 15 minutes, their
  stop at an identical repeated failure and the classes of failure, and map so: 1, the tests of a stage's difference;
  2, the proofs of the areas the stage changed, once at its end; 3, `/caw-merge`: the validations of the difference
  and the check of the recorded proofs, with the review (`claude-opus-5-5`, effort `medium`); 4, `/caw-promote qa`:
  the validations of the difference from `qa`, recorded on the version commit that becomes the candidate, then the
  review of the integration on the published candidate (`claude-opus-5-5`, effort `medium`, `review.md`), a defect
  going to `/caw-bugfix qa`. The production, `/caw-promote main`: its whole unit suite here is the proofs each area's
  request recorded, so it runs no suite: the strict validations, the document proof and the final review
  (`claude-opus-5-5`, effort `high`). The full run (`bash tests/check.sh --all`) stays the owner's tool.
- A stage: the tests of its difference and the recorded proofs of the areas it changed (step 4).
- Every merge into `developer`: `bash tests/check.sh --merge --base origin/developer --i18n-pending`, run by
  `/caw-merge` with the review. It runs the deterministic validations of the difference (lint and format of the
  changed files, Markdown outside `workspace/` included; the layers; the company-terms scan; the translations
  reported as pending; the product gate's checks other than its suites) and the check of the proofs: each area the
  difference touches has a recorded pass of each of its proofs on, or after, the last commit that changed it; one
  missing runs there, alone, and is recorded; a changed path in no area and not among the paths with no proof fails
  and is named. Never a suite because it exists.
- `/caw-promote qa`, `/caw-promote main`, `/caw-bugfix` and each way down: no suite and no test installation. The
  plan of the proof is the validations of what it promotes
  (`bash tests/check.sh --validations --base <ref> [--i18n-pending]`), with, at `/caw-promote qa`, the review of the
  integration on the published candidate and, at the production, the document proof and the final review. A fix is proven in its own clone by the proofs of the areas it touches; a way down whose conflict
  was adapted, by the proofs of the areas the adaptation touches. A publication still refuses a commit with no
  recorded pass of its plan. A failing check is fixed, never skipped.
- Tools, run when the owner asks or as the proof of their own area: the full run (`bash tests/check.sh --all`,
  `/caw-check`), the review fixtures (`tests/review-fixtures/`, which call the model) and the test installation
  (`/caw-test-install`, the proof of the area of the installer, the product's hooks and
  `workspace/scripts/setup-claude.sh`).
- A claim in a plan, request or doc is checked against the code or a run before it is written.

## 6. Close

- Commit per `git.md` (`/caw-commit`), in the work clone, one logical change per commit; nothing is committed at the
  root but the transition commits of `bash tests/caw-work.sh` (start, put back, drop, archive). Translations are not
  updated per commit: one agent brings them all up to date at `/caw-promote qa` (`docs.md`).
- The request lifecycle (`maintainers/requests/README.md`, `workspace/rules/index.md`): `to-do` (`ready`, or an idea
  with decisions open), `doing` from its start until its merge, `dev` once `/caw-merge` takes it into `developer` with
  its "Execution" block (`bash tests/caw-work.sh merged`), `qa` and `main` in the version commit of `/caw-promote qa`
  and `/caw-promote main` (`/caw-bugfix` moves none); out of the work, to `maintainers/archive/`, by a drop
  (`/caw-request --drop`, `/caw-draft-prompt --drop`) or `/caw-archive`. A request moves once, to `doing`, before its
  clone opens, and never again while its stages run: a stage that stops leaves it there;
  `bash tests/caw-work.sh close <work> --discard` puts it back. There is no backlog: an idea is a request in `to-do`
  with `ready` false.
- The closing board of a stage and of `/caw-merge` and any "next request" line offer the request of
  `bash tests/caw-work.sh index next`, never one in `doing` (`bash tests/caw-work.sh index list --status doing`):
  `Left` and `➜ Next` name each one `<name> in progress: <work>`, the work from its `request=` line of
  `bash tests/caw-work.sh status` (none: `<name> in progress: no open work`), the words `in progress:` in English like
  the labels, with no `/caw-request` command. Every request in `doing` is named in the board itself, at the end of
  `➜ Next` (`; <name> in progress: <work>`), never only in the text above it. The one exception is this stage's own
  request with stages left: `/caw-request <name>` resumes it.
- `/caw-merge` takes the work into `developer` and writes the root `CHANGELOG.md` and, for a product change,
  `workspace/CHANGELOG.md`, under `## [Unreleased]`. Other pushes only when the owner asks, each request covering
  that push only. The product and the maintenance are versioned by the git flow developer -> qa -> main, each with
  its own tags (`vX.Y.Z` and `vmX.Y.Z`, the version of the root `CHANGELOG.md`): `/caw-promote qa` (the candidates
  `-rc.N`), `/caw-promote main` (the finals) and `/caw-bugfix qa|main` (a fix from the last version, then its way
  down); the product's tag only when the product changed (`docs/releases.md`).
- A stage that gathered warnings shows first the warnings board of `workspace/rules/git.md` "Waves" (step 2 there:
  its format, the stop until the owner has decided every warning, the answers), the last thing of the reply, with no
  closing board. `fix` is committed in the clone; `request` is a request in `to-do` (`ready=true`), recorded with
  `index add request` in the clone and committed there with its file. No warnings, the normal result: the closing board comes straight, `Warnings: none`.
- End with the closing board, the last thing of the reply with the footer of the execution record right below it, in
  the same code block (`workspace/rules/operation-end.md` "The footer"): it is the delivery report. Its labels stay as below; the
  values are in the language of the conversation. A stage that cannot finish writes where it stopped into the request
  first (step 4), the decisions of the warnings board among them, and the board names it.

```text
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
STAGE CLOSED: <request> — <stage>
Done:       <what changed: commits (sha, title), branch pushed; the small fixes made>
Verified:   <the proofs of its areas and the tests of its difference: passed or failed, each in the footer; each skip named>
Left:       <next stages, with effort | /caw-merge | <name> in progress: <work> | nothing>
Pending:    <decisions for the owner, findings, refused push | none>
Warnings:   <the decision of each warning of the board: W-1 accept, W-2 fix in <sha>, W-3 request <file> | none>
Request:    <its path, from index show> | .work/request.md | none
➜ Next: <the command to run, and where: /caw-merge from the clone, /caw-request <the name of index next>>[; <name> in progress: <work>, each request in doing]

━━━ TESTS: <branch> ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
<the rest of the footer, as printed, down to its closing rule line>
```
