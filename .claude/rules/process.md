# process.md

How the project is maintained. Every change goes through these steps; a typo fix may skip 2 and 3.

The requests and plans of `maintainers/` are indexed: `workspace/rules/index.md` holds here, with `maintainers/` for
`custom/` and `bash scripts/caw-work.sh index <command>` for `bash scripts/aiwp-cmds.sh index <command>`.

## 1. Evaluate

- Read the product in `workspace/` as code: what it does, its tests, its docs.
- Real use is evidence, read only: an installed work workspace, session transcripts, the prompt log, measurements
  (`workspace/scripts/performance/measure.py`). Never edit an installed workspace or its custom layer from here.
- What a finding of real use may bring into the repository: `security.md` "What never goes in".

## 2. Plan

- Plans and requests are committed in a work clone (`git.md` "Remote"): `/caw-draft-prompt` and `/caw-new-request`
  open one (`bash scripts/caw-work.sh open docs/<slug>`) before their first write, or reuse the clone of the
  conversation or of the draft plan they build on. Neither offers nor asks for the merge of a plan: the owner says
  when a plan is ready, or types `/caw-merge` from the clone. A request or plan created during a work stays in that
  work's branch and enters `developer` with its merge.
- `/caw-draft-prompt` always writes a plan (every run but `--drop`; `screen` prints and saves nothing); a new plan
  comes only from it.
- A loose text of the owner (dictated, hurried) starts as a draft plan of `/caw-draft-prompt`: organized, with the
  gaps as questions, in `maintainers/plans/planning/`, recorded in the index (`index add plan`) with a criticality
  and a priority.
- A plan lives in `maintainers/plans/planning/<kebab-name>.md`: the problem, the options with their trade-offs, a
  recommendation, and numbered decisions (D-1, D-2...) for the owner to answer.
- Ask only what has no best alternative; list the rest as assumed decisions the owner can overturn. What a plan
  already decided with the owner's answers is never asked again: each answer is carried as decided, its free text
  refining the option.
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
  each.
- A request runs (`/caw-request`) only once it is on `origin/developer`, through `/caw-merge` from the clone that
  wrote it; `bash scripts/caw-work.sh open ... --request <name>` refuses it before.
- `/caw-new-request` writes a request in `to-do` in a work branch, never a new plan, and never starts it;
  `requirements-analyst` finds the gaps of a long or ambiguous one.
- From a draft plan of `/caw-draft-prompt`, `/caw-new-request` first writes into the plan the options, the
  recommendation and the decisions (step 2), with the improvements the owner accepts one by one, then the request;
  the plan moves to `promoted`, naming the request. From a plan the owner already answered, it asks nothing about
  those decisions, the plan's target and maintenance rules, or the efforts its recommendation names.

## 4. Execute

- One stage at a time (`/caw-request <name>`); the model and effort of the stage and of each subagent: `models.md`.
- `/caw-request` works in a clone on a work branch under `.work/clones/<yyyy-mm-dd>-<slug>/` (`claudeMdExcludes`
  covers `.work/**`), so several requests run in separate sessions, each in its own clone. The next request is the one
  of `bash scripts/caw-work.sh index next`; a request starts when `index eligible <name>` passes (its `required`
  predecessors in `dev` or beyond, `ready` true, no `notWith` in `doing`), or, held only by its order or its
  concurrency (exit 3), when the owner decides to start it anyway (`/caw-request` asks, or takes the owner's explicit
  authorization; `bash scripts/caw-work.sh open <type>/<slug> --request <name> --start-anyway`; never a change of its
  `after` or `notWith`);
  `ready` false and the status stay refusals. `/caw-merge` takes each into `developer`,
  one at a time, with the tests `execute-before-commit.sh` names with the base passing and
  `bash scripts/check.sh --merge --base origin/developer --i18n-pending` green (step 5).
- A request moves to `doing` as `workspace/rules/git.md` "Requests" says, with `git.md` "Mapping": `/caw-request`
  opens the clone with `bash scripts/caw-work.sh open <type>/<slug> --request <name>`, whose first commit is the start
  (`git.md` "Remote"); the root does not change. A request in `doing` (on `developer` or on a work branch of
  `origin`, `index status`) is resumed or started over, never started again (`/caw-request`).
- A fetch in a clone is a plain `git -C <clone> fetch -q origin`: `bash scripts/caw-work.sh run` refuses what reaches
  anything remote.
- Release once per batch of requests, after the final review, not once per request; installed workspaces then get one
  reviewed update.
- The rule of the proof is `workspace/rules/quality.md` "Tests", its bullet "where a proof runs", with `/caw-merge`,
  `/caw-promote` and `/caw-bugfix` for the product's commands.
- The tests of a stage: what `execute-before-commit.sh` names (`CLAUDE.md` "The maintenance process", step 4), each
  through the execution record, `bash scripts/caw-work.sh run <work> --level <n> -- <test>` (the levels of step 5),
  which keeps the command, its level, the commit and the result (`workspace/scripts/run-record.py`). The clone stays
  untouched while a recorded test or proof runs: one whose clone changed meanwhile (a file written, a commit made)
  ends with a line naming the files and does not count; the next step's edits wait for its end or go to another
  clone. The proofs of the areas (`scripts/proofs.json`, `bash scripts/check.sh --list`, which also tells which tests
  cover a path) run only when the owner asks or the script's output names them. A stage does not close with a test it
  ran failing.
- The agent is the developer of the stage (`workspace/rules/review.md` "Two roles"): the stage closes with those
  tests, never with the full run or `scripts/check.sh`. A warning follows `workspace/rules/security.md` "Warnings"; its
  board is step 6.
- A request with more than one step: each stage is one step, with the life of `workspace/rules/git.md` "Waves" for a
  step (`git.md` "Ignore from the product rule"), and the request enters `developer`, and `dev`, only after its last
  step. Before its first change, `bash scripts/caw-work.sh step start <work>` (`developer` merged into the work branch
  when it has something new, its `base` recorded; exit 3: resolve the conflict in the clone, commit it, start again),
  then the `## Stopped` section of every earlier step read, in order, and written as text into every brief of the
  stage; its tests on `base..HEAD`; at its close, its review on `bash scripts/caw-work.sh step range <work>`
  (`review.md`), its `## Stopped — <step id> — <yyyy-mm-dd>` section committed in the request's file, then
  `bash scripts/caw-work.sh step done <work>`. Meanwhile `/caw-merge` and `merged` refuse it, naming the next step.
- A stage that cannot finish: write where it stopped and the next steps into the request, or into `.work/request.md`.

## 5. Prove

- The levels of `workspace/rules/quality.md` "Test levels" hold here, with their slice, their 15 minutes, their
  stop at an identical repeated failure and the classes of failure, and map so: 1, what `execute-before-commit.sh`
  names for a stage's changes; 2, the matrix of those tests, where the change has one; 3, `/caw-merge`: the tests the
  script names with the base `origin/developer`, then the validations of the difference, with the review
  (`claude-opus-5-5`, effort `medium`); 4, `/caw-promote qa`:
  the validations of the difference from `qa`, recorded on the version commit that becomes the candidate, then the
  review of the integration on the published candidate (`claude-opus-5-5`, effort `medium`, `review.md`), a defect
  going to `/caw-bugfix qa`. The production, `/caw-promote main`: its whole unit suite here is the proofs each area's
  request recorded, so it runs no suite: the strict validations, the document proof and the final review
  (`claude-opus-5-5`, effort `high`). The full run (`bash scripts/check.sh --all`) stays the owner's tool.
- A stage: what `execute-before-commit.sh` names (step 4).
- Every merge into `developer`, by `/caw-merge` with the review: first `execute-before-commit.sh` with the base
  `origin/developer` and the tests it names, recorded at level 3; then
  `bash scripts/check.sh --merge --base origin/developer --i18n-pending`, the deterministic validations of the
  difference (lint and format of the changed files, Markdown outside `workspace/` included; the layers; the
  translations reported as pending; the product gate's checks other than its suites; a changed path in no area of
  `scripts/proofs.json` and not among the paths with no proof fails and is named). A work branch and a fix branch get no
  check of the area proofs (`SKIP proofs`): their tests are those `execute-before-commit.sh` names with the base.
  Never a suite because it exists.
- `/caw-promote qa`, `/caw-promote main`, `/caw-bugfix` and each way down: no suite and no test installation. The
  plan of the proof is the validations of what it promotes
  (`bash scripts/check.sh --validations --base <ref> [--i18n-pending]`), with, at `/caw-promote qa`, the review of the
  integration on the published candidate and, at the production, the document proof and the final review. A defect found
  before the publication is fixed in the promotion clone when the owner decides so, with its changelog entry, and the
  plan runs again on its last commit (`.claude/skills/caw-promote/SKILL.md` "A fix in the promotion"). A fix is
  proven in its own clone by the tests `execute-before-commit.sh` names (during the work with no base, then, under
  the owner's `/caw-bugfix --merge`, with the base `origin/qa` or `origin/main`), then one review of the fix (effort
  `high`) before its publication; each step of a way down, by those it names with the base of the branch below,
  the merge committed, and no review, even with a conflict adapted. A publication still refuses a commit with no
  recorded pass of its plan. A failing check is fixed, never skipped.
- Tools: the full run (`bash scripts/check.sh --all`, `/caw-check`), only when the owner asks; the proofs of the areas
  (`scripts/proofs.json`), the review fixtures (`tests/review-fixtures/`, which call the model) and the test
  installation (`/caw-test-install`, the proof of the area of the installer, the product's hooks and
  `workspace/scripts/setup-claude.sh`), when the owner asks or the output of `execute-before-commit.sh` names them.
- A claim in a plan, request or doc is checked against the code or a run before it is written.

## 6. Close

- Commit per `git.md` (`/caw-commit`), in the work clone (`git.md` "Remote"); translations: `docs.md`.
- The request lifecycle (`maintainers/requests/README.md`, `workspace/rules/index.md`): `to-do` (`ready`, or an idea
  with decisions open), `doing` from its start, the first commit of its work branch, until its merge, `dev` once
  `/caw-merge` takes it into `developer` with its "Execution" block (`bash scripts/caw-work.sh merged`), `qa` and `main`
  in the version commit of `/caw-promote qa` and `/caw-promote main` (`/caw-bugfix` moves none); out of the work, to
  `maintainers/archive/`, by a drop (`/caw-request --drop`, `/caw-draft-prompt --drop`) or `/caw-archive`, each a commit
  of a work clone entering `developer` by `/caw-merge`.
- The closing board of a stage of a request with a step not `done` after it
  (`bash scripts/caw-work.sh run <work> -- bash scripts/caw-work.sh index steps-left <name>`, exit 1) offers that step,
  `➜ Next: /caw-request <name> (<step id>, <effort>)`, never `/caw-merge`, and `Left:` names each step left with its
  effort; the board of its last step offers `/caw-merge`.
- The closing board of a stage and of `/caw-merge` and any "next request" line offer the next free request of the same
  group as the one that ended, its `subject` (`maintainers/groups.json`), the first of it in
  `bash scripts/caw-work.sh index next --all`; none there: they say so. Never one in `doing` (the in-progress view, on `developer` or on a work
  branch of `origin`: `bash scripts/caw-work.sh index status --doing`):
  `Left` and `➜ Next` name each one `<name> in progress: <work>`, the work from its `request=` line of
  `bash scripts/caw-work.sh status` (none: `<name> in progress: no open work`), the words `in progress:` in English like
  the labels, with no `/caw-request` command. Every request in `doing` is named in the board itself, at the end of
  `➜ Next` (`; <name> in progress: <work>`), never only in the text above it. The one exception is this stage's own
  request with stages left: `/caw-request <name>` resumes it.
- `/caw-merge` takes the work into `developer` and writes the root `CHANGELOG.md` and, for a product change,
  `workspace/CHANGELOG.md` (`docs.md`); the pushes, the versions and their tags: `git.md` "Remote" and
  `docs/releases.md`.
- Warnings: the board of `workspace/rules/git.md` "Waves" step 2, in place of the closing board until the owner has
  decided every one; here `fix` is committed in the clone, and `request` is a request in `to-do` (`ready=true`),
  recorded with `index add request` in the clone and committed there with its file.
- End with the closing board, the last thing of the reply with the footer of the execution record right below it, in
  the same code block (`workspace/rules/operation-end.md` "The footer"): it is the delivery report. The summary comes
  first, and a line with nothing to say is left out. Its labels stay as below; the
  values are in the language of the conversation. A stage that cannot finish writes where it stopped into the request
  first (step 4), the decisions of the warnings board among them, and the board names it.

```text
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
STAGE CLOSED: <request> — <stage>

<summary, for a person who did not follow the work, 3 to 6 short lines in plain words: what was asked, what was done in
 this session, what changes for who uses it, what they have to do now; no file, no command, no commit>

Commits:    <sha and title of each, branch pushed; the small fixes made>
Verified:   <the tests execute-before-commit.sh named, and those the owner asked for: passed or failed, each in the footer; each skip named>
Delivered:  <what the owner asked to publish, with the line that shows it>
Left:       <next stages, with effort | /caw-merge | <name> in progress: <work>>
Pending:    <decisions for the owner, findings, refused push>
Warnings:   <the decision of each warning of the board: W-1 accept, W-2 fix in <sha>, W-3 request <file>>
Request:    <its path, from index show> | .work/request.md
➜ Next: <the command to run, and where: /caw-merge from the clone, /caw-request <the name of index next>>[; <name> in progress: <work>, each request in doing]

━━━ TESTS: <branch> ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
<the rest of the footer, as printed, down to its closing rule line>
```
