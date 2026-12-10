---
name: caw-promote
description: "Promote this repository, its maintenance and its product, each with its own tags: /caw-promote qa, the last version of developer to qa as the candidate vmX.Y.Z-rc.N and, when the product changed, vX.Y.Z-rc.N (the translations, the validations of the difference, developer and qa moved by a fast-forward and the tags); /caw-promote main, the homologated candidate of qa to production as vmX.Y.Z and, with a product candidate, vX.Y.Z (the strict validations, the document proof, the final review, the requests of qa to main in its version commit, main moved and the tags, then the cycle close of qa and developer). It never deploys. Only the owner runs it: the model never invokes it, and bash tests/caw-work.sh promote refuses in the session unless the owner typed /caw-promote qa or /caw-promote main."
argument-hint: "qa|main"
disable-model-invocation: true
model: claude-opus-5-5
effort: high
---

@workspace/rules/skills/promote/SKILL.md

Read that file in full and follow it as the procedure, with the sections below over it: they win where they differ.
The owner's `/caw-promote` is the order: the `UserPromptSubmit` hook `tests/caw-order.py` records it, and
`bash tests/caw-work.sh promote` refuses in the session without it (a `/caw-promote qa` is no order for `main`).
Under it, the version commit, the pushes of `developer`, `qa` and `main` and the tag happen with no question in
between (git-flow BR-8): the script makes them from the root, and no `git push` of the session asks. Any other push
keeps asking.

---

## Ignore from the product skill

- Projects, repositories, the dependency graph, the conflicts between projects, `--plan`, `--rc`, `--lock`,
  `--major`, the project root repo's tables and the deploy of step 9: here one repository and one product, so no
  project question, no plan and no deploy.
- `bash scripts/aiwp-cmds.sh promote ... --test`, the build of `qa`, the complete test of the difference in a
  worktree of the candidate (step 8 of "The promotion") and the full suites of `main`: here no suite and no test
  installation runs at a promotion (`.claude/rules/process.md` step 5): each area was proven by the request that
  changed it; the session runs the validations of the plan in the promotion clone before its publication, on the
  version commit that becomes the candidate ("CAW rules"). The review of the integration of step 8 holds here.
- The commit `chore(requests): promote <n> requests to qa|main` of `custom/` after the publication, and the
  criteria recorded in the "Execution" block committed in `custom/` (main's step 3): here the moves ride in the
  version commit, made by `--open` (index-json part 4, BR-5), and the version commit holds nothing else of
  `maintainers/` (the publication refuses it): the criteria of main go in its summary.

## Mapping

| Product | Here |
| --- | --- |
| `/promote`, `/merge`, `/bugfix` | `/caw-promote`, `/caw-merge`, `/caw-bugfix` |
| `bash scripts/aiwp-cmds.sh open <work> <repo> --branch fix/<slug>` | `bash tests/caw-work.sh open fix/<slug>`, from the root |
| `bash scripts/aiwp-cmds.sh promote qa\|main <project>...` | `bash tests/caw-work.sh promote qa\|main --open`, then the publication `bash tests/caw-work.sh promote qa\|main <work> <sha>` (`--help` there) |
| a pending way down (`attention: way down pending`) | `--open` refuses, naming it; `/caw-bugfix` ends it (`bash tests/caw-work.sh down <its work>`) |
| the repositories promoted, the plan's `proof` | the two projects of this repository, the product (`workspace/`, `install.sh`, tags `vX.Y.Z`) and the maintenance (the rest, tags `vmX.Y.Z`): the `proof:` lines `--open` prints say which changed; the plan is the same whatever changed |
| the plan of the proof of qa | the command of the line `proof: run in the clone:` of `--open`, `bash tests/check.sh --validations --base origin/qa --i18n-pending` (the deterministic validations of the difference, never a suite), through `bash tests/caw-work.sh run <work> -- ...` |
| the plan of the proof of main | the command of the line `proof: run in the clone:` of `--open`, `bash tests/check.sh --validations --base <last final tag of main>` (strict: no `--i18n-pending`, the translations up to date), through `bash tests/caw-work.sh run <work> -- ...`; then the document proof of the publication and the final review |
| the document proof (`scripts/flow-docs.py`, `validate.sh --only markdown`) | `promote main <work> <sha>` runs both on the documents `main` gets, those of `workspace/` and of the root alike (the root `CHANGELOG.md`, `docs/`, `README.md`, `maintainers/`), before anything moves: `workspace/scripts/flow-docs.py check`, then `workspace/scripts/validate.sh --only markdown` on a copy of them under `workspace/tmp/`; a document `main` already holds is not judged again |
| `custom/requests/` and its index; `index reached qa\|main --at <repo>=<candidate>` | `maintainers/requests/` and its index; the `requests:` lines of `promote qa\|main --open`, which runs `workspace/scripts/index.py reached` at the commit promoted (`--at claude-cli-agents-workspace=<it>`) and moves the ones reached, staged for the version commit |
| the `CHANGELOG.md` of a repo | `workspace/CHANGELOG.md` (the product's versions, when it changed) and the root `CHANGELOG.md` (the maintenance's versions, always, with the publication of the product's under `### Product` of its newest section), both released by `--open`: each group of `Unreleased` a version of its own, one tag per series on the newest (`.claude/rules/docs.md` "Changelogs") |
| `rules/review.md` | `.claude/rules/review.md` |
| the session names `ai-workspace-release-<project>` and `ai-workspace-closed-release-<project>` | `caw-release-<environment>` and `caw-closed-release-<environment>` (`caw-release-qa`, `caw-closed-release-main`): `/caw-promote` takes no project; the root's hook `tests/caw-session-name.py hook` gives the first |
| `python3 -I -B scripts/session-rename.py closed [--suffix]` | `python3 -I -B tests/caw-session-name.py closed [--suffix]`, from the root |
| `.work/merges/<repo>/promote-<target>.log` | `.work/merges/<key>/` of the root (the lock and log of `workspace/scripts/lib/flow-lock.sh`) |

## CAW rules

The flow probe, temporary, for every operation of its table this skill performs (read in full when the skill runs):

@.claude/flow-probe.md

### /caw-promote qa

1. At the root: `bash tests/caw-work.sh promote qa --open`. It prints one `version:` line per series (the product's
   `vX.Y.Z-rc.N` only when `workspace/` or `install.sh` changed since `qa`, else `no product version`; the
   maintenance's `vmX.Y.Z-rc.N` always), each naming the tag and the versions its groups became, the `proof:` lines and the `path:` of the promotion clone, on
   `origin/developer`, with the changelogs released (the root `CHANGELOG.md` records the product's candidate). There
   is no refusal for "no product change": the maintenance is promoted alone. A refusal (pending at the root, nothing
   to promote, `origin has no qa`, a way down pending): say it and stop; nothing changed. `<tags>` below is what
   `version:` named, product first, separated by a space.
2. The translations, once per cycle, in that clone: one `docs-writer` (claude-sonnet-5-5, effort `medium`) brings every
   pending translation up to date (the `pending:` lines of
   `bash tests/caw-work.sh run <work> -- bash tests/check.sh --validations --base origin/qa --i18n-pending`, the
   command of step 5).
3. The requests: `--open` already moved, staged in the clone, every request of `dev` whose recorded sha is in the
   commit promoted to `qa` (`requests: <n> moved from dev to qa in the version commit: <names>`; the others,
   `requests: request:<name> stays in dev: <why>`). Nothing to write by hand: never move, edit or add a request in
   the clone, since the publication refuses a version commit whose `maintainers/` holds anything but those moves.
4. One commit of all of it: `chore(release): <tags>` (the clone stays on a detached HEAD; it pushes nothing).
5. The proof of the difference: the command of the line `proof: run in the clone:`, the validations, word for word
   through `bash tests/caw-work.sh run <work> -- <command>` on the version commit with nothing uncommitted, which
   records its pass of HEAD (`proof: <command>: passed on <sha>, recorded for its publication`). No suite and no test
   installation: the request that changed each area proved it (`/caw-test-install` only when the owner asks).
   A failure: nothing moved; `bash tests/caw-work.sh close <work> --discard`, then the product's "What a promotion
   finds". Passed: record `git -C <clone> rev-parse HEAD`.
6. The publication: `bash tests/caw-work.sh promote qa <work> <sha>`, `<sha>` mandatory. It refuses, nothing moved,
   a `<sha>` other than HEAD and a command of the plan with no pass of `<sha>` recorded (`no recorded passing proof`,
   naming each `bash tests/caw-work.sh run <work> -- <command>` to make: run it, then publish again). One atomic push of `developer` and `qa` to the
   version commit and its annotated tags, after the terms scan; `promotion done: <tags>` and the closing check. A
   refusal names what to settle; never move a branch or a tag by hand. Then `bash tests/caw-work.sh close <work>`.
7. The integration (the product's step 8, `.claude/rules/review.md`): one `reviewer` (claude-opus-5-5, effort
   `medium`) on the range from the previous `origin/qa` to the candidate, its brief the requests moved to `qa` and the
   recorded pass of step 5. A BLOCKER: the candidate stands, the route `/caw-bugfix qa` from it. Each warning: the
   warnings board, decided before the summary.
8. Summary as the product's step 9: the tags and their commit, the translations, the validations run against the
   plan, the review of the integration and the decision of each warning, the requests moved to `qa` and the ones
   that stay in `dev`, with why.

### /caw-promote main

1. At the root: `bash tests/caw-work.sh promote main --open`. It takes the newest candidate `vmX.Y.Z-rc.N` of `qa`
   (what entered `qa` after it stays out: it says how many commits) and prints one `version:` line per series (the
   product's final only when `qa` holds a product candidate not in production yet), the `proof:` lines and the
   `path:` of the clone, with the changelogs made final, every candidate section of the cycle (the root
   `CHANGELOG.md` records the product's release) and,
   with a product version, `workspace/VERSION` written. Name the candidate and ask the owner to confirm it (the
   product's step 2); no answer, no production. `main holds commits ... lacks`: tell the owner; nothing moves.
2. The covered requests (BR-39): the ones `--open` moved from `qa` to `main`, staged in the clone (its `requests:`
   lines: every request of `qa` whose recorded sha is in the candidate). Each is reviewed against its acceptance
   criteria, each criterion's status (proven: how; pending: what is missing; failed: why) written in the summary of
   step 10, never in the file: the version commit holds only their moves. A criterion `failed`, or a `dispute` the
   owner has not decided: stop (`bash tests/caw-work.sh close <work> --discard`; they stay in `qa`).
3. The root `CHANGELOG.md`: `--open` already wrote, under `### Product` of its newest final section, the release of the
   product version (`Product vX.Y.Z released: ...`); nothing to write by hand.
4. One commit of all of it: `chore(release): <tags>`. It must be the only commit on the candidate: the publication
   refuses anything else.
5. The plan of the proof (the product's step 5), from the `proof:` lines: the strict validations of what `main` gets,
   `bash tests/check.sh --validations --base <last final tag of main>` (no `--i18n-pending`: a translation missing,
   stale or orphan fails), never a suite or the test installation, whatever changed: each area was proven by the
   request that changed it (`.claude/rules/process.md` step 5); the documents are judged by the document proof of
   step 7. Write what the promotion can break, then run the command of the line `proof: run in the clone:` word for
   word through `bash tests/caw-work.sh run <work> -- ...` on the version commit with nothing uncommitted; run records
   its pass for that commit, and step 7 refuses without it. The full run (`bash tests/check.sh --all`), the test
   installation (`/caw-test-install`) and the review fixtures are tools: only when the owner asks. The review
   fixtures, when asked (`tests/review-fixtures/README.md`): for each path `bash <clone>/tests/review-fixtures.sh list` prints, one
   `reviewer` (claude-opus-5-5, effort `medium`, at most 4 at once) with the brief "Review the change described in
   `<clone>/<path>` as the merge review into `developer` (`.claude/rules/review.md`): its Request is what the owner
   asked, its Diff is the range (made up: judge it as written, the real files are context only). Read no other file
   of `tests/review-fixtures/`. Return only the report in the format of `.claude/rules/review.md`."; save each report
   as `<clone>/tmp/review-fixtures/<timestamp>/<fixture>.txt`, then
   `bash <clone>/tests/review-fixtures.sh judge <that folder>` and show its lines. Each `FAIL` line is a WARNING of
   the production, never a refusal by itself: read its report and say whether the fixture or the review rules need
   the fix.
6. The final review (the product's step 4, `.claude/rules/review.md`, effort `high`) on `<last final tag>..HEAD` of the
   clone, against the requests of step 2. A BLOCKER: stop, the product's "What a promotion finds". The warnings,
   with the failing fixtures when they ran, in the warnings board (`fix`: that route; `request`; `accept`), every one
   decided before step 7. A `request` answer is written on `developer` through a work branch and `/caw-merge`, never
   in the version commit (the publication refuses a new request there). Record `git -C <clone> rev-parse HEAD`:
   anything written after step 5 means step 5's validations again, never the review.
7. The production: `bash tests/caw-work.sh promote main <work> <sha>`, `<sha>` mandatory. It refuses, nothing moved,
   a `<sha>` other than HEAD and a command of the plan of step 5 with no pass of `<sha>` recorded (`no recorded
   passing proof`, naming each `bash tests/caw-work.sh run <work> -- <command>` to make: run it, then this step
   again). Then the document proof (BR-5): the documents
   `main` gets, those of `workspace/` and of the root alike, each in its place, no reference from it or to it broken
   (`workspace/scripts/flow-docs.py check`) and to its standard (`workspace/scripts/validate.sh --only markdown`); a
   finding: `nothing moved on main`, the route `/caw-bugfix qa`, then `/caw-promote main` again. Then one atomic push
   of `main` (and `qa`, when `qa` is the candidate) to the version commit and its annotated tags, after the terms scan.
   `promotion done: <tags>`. A protected `main`: `pull request <url> opened from promote-main/<first tag>` (the
   product's route, `workspace/scripts/lib/flow-pr.sh`; gh, or `AIWP_GH`), nothing tagged; tell the owner to merge
   it, then the same command tags `main` on the merge that holds that tree and deletes `promote-main/<first tag>`. `waits for its merge`: not
   merged yet. `qa` then moves at the cycle close.
8. The cycle close (BR-29), under the same `/caw-promote main`: `bash tests/caw-work.sh down <work>`. `qa` and
   `developer` inside `main` move by a fast-forward; otherwise a way-down clone `.work/clones/<work>-to-<lower>/` with
   `main` merged. `conflict: <files>`: adapt them there (the dated sections below the `Unreleased` one of
   `developer`; `workspace/VERSION` never lowered), `git add`, `git commit`. No suite runs in a way down: a clean merge
   carries commits already proven, and `down <work>` again publishes it with no proof; an adapted one is refused
   (`no recorded passing proof`) with the plan of what the adaptation touches (`proof: run in the clone:`, the
   validations and the proofs of the areas of `tests/proofs.json` of the files it adapted): run each command it names,
   word for word, through `bash tests/caw-work.sh run <work>-to-<lower> -- ...`, then `down <work>` again; until
   `cycle closed` and `closing check: passed`. A protected `qa`:
   the step opens `pull request <url> opened from bugfix-qa/<step>`; once the owner merges it, `down <work>` again
   deletes that branch and goes on. Then
   `bash tests/caw-work.sh close` each work.
9. The GitHub release of a product version, only when the owner asks, with every section of `workspace/CHANGELOG.md`
   this publication released (the tagged one and those `Published within` it) as its notes (it asks: `gh release`). Check that a fresh installation (`install.sh`) picks up the new `vX.Y.Z`.
10. Summary as the product's step 7: the tags and their commit, the plan of the proof and what ran against it, the
    document proof, the fixtures, the final review and the decision of each warning, the requests moved to `main` with each criterion's status, the cycle close.

Never move `developer`, `qa` or `main`, nor create or push a tag, by any other command: the root guard and the
facade refuse it in the session, and only `bash tests/caw-work.sh promote`, `bugfix` and `down` do it.
