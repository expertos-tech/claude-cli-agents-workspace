---
name: caw-promote
description: "Promote the product of this repository: /caw-promote qa, the last version of developer to qa as the candidate vX.Y.Z-rc.N (the translations, the suite, developer and qa moved by a fast-forward and the tag); /caw-promote main, the homologated candidate of qa to production as vX.Y.Z (the strict suite, the review fixtures, the final review, the requests of qa/ to done/, main moved and the tag, then the cycle close of qa and developer). It never deploys. Only the owner runs it: the model never invokes it, and bash tests/caw-work.sh promote refuses in the session unless the owner typed /caw-promote qa or /caw-promote main."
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
- `bash scripts/aiwp-cmds.sh promote ... --test`: here the script does not run the tests; the session runs them in the
  promotion clone before its publication ("CAW rules").
- `Published in qa <tag>` committed by path in `custom/`: here in the promotion clone, in its version commit.
- "The session name": the hook `session-title.py` and `session-rename.py` do not run here.

## Mapping

| Product | Here |
| --- | --- |
| `/promote`, `/merge`, `/bugfix` | `/caw-promote`, `/caw-merge`, `/caw-bugfix` |
| `bash scripts/aiwp-cmds.sh open <work> <repo> --branch fix/<slug>` | `bash tests/caw-work.sh open fix/<slug>`, from the root |
| `bash scripts/aiwp-cmds.sh promote qa\|main <project>...` | `bash tests/caw-work.sh promote qa\|main --open`, then the publication `bash tests/caw-work.sh promote qa\|main <work> <sha>` (`--help` there) |
| a pending way down (`attention: way down pending`) | `--open` refuses, naming it; `/caw-bugfix` ends it (`bash tests/caw-work.sh down <its work>`) |
| the build and unit tests of qa | `bash tests/caw-work.sh run <work> -- bash tests/check.sh --base <newest tag> --i18n-pending` |
| the full suites of main | `bash tests/caw-work.sh run <work> -- bash tests/check.sh --all --base <last final tag>` (translations included) and `bash <clone>/tests/test-install.sh` |
| `custom/requests/qa/<project>/`, `done/<project>/` | `maintainers/requests/qa/`, `done/`, and their rows in `maintainers/requests/README.md` |
| the `CHANGELOG.md` of a repo | `workspace/CHANGELOG.md` (the version) and the root `CHANGELOG.md`, both released by `--open` |
| `rules/review.md` | `.claude/rules/review.md` |
| `tmp/work/merges/<repo>/promote-<target>.log` | `tmp/work/merges/<key>/` of the root (the lock and log of `workspace/scripts/lib/flow-lock.sh`) |

## CAW rules

### /caw-promote qa

1. At the root: `bash tests/caw-work.sh promote qa --open`. It prints `version: <tag>` and the `path:` of the
   promotion clone, on `origin/developer`, with both changelogs released as `[X.Y.Z-rc.N]`. A refusal (nothing to
   promote, `origin has no qa`, a way down pending): say it and stop; nothing changed.
2. The translations, once per cycle, in that clone: one `docs-writer` (claude-sonnet-5-5, effort `medium`) brings every
   pending translation up to date (the `pending:` lines of
   `bash tests/caw-work.sh run <work> -- bash tests/check.sh --base <newest tag> --i18n-pending`).
3. Each request of `maintainers/requests/qa/` with no `Published in qa` line gets `Published in qa <tag>` (BR-39).
4. One commit of all of it: `chore(release): <tag>` (the clone stays on a detached HEAD; it pushes nothing).
5. The suite: `bash tests/caw-work.sh run <work> -- bash tests/check.sh --base <newest tag> --i18n-pending` and, when
   the range changes the installer, a hook or `workspace/scripts/setup-claude.sh`, `/caw-test-install` from the clone.
   A failure: nothing moved; `bash tests/caw-work.sh close <work> --discard`, then the product's "What a promotion
   finds". Passed: record `git -C <clone> rev-parse HEAD`.
6. The publication: `bash tests/caw-work.sh promote qa <work> <sha>`. One atomic push of `developer` and `qa` to the
   version commit and its annotated tag, after the terms scan; `promotion done: <tag>` and the closing check. A
   refusal names what to settle; never move a branch or a tag by hand. Then `bash tests/caw-work.sh close <work>`.
7. Summary as the product's step 8: the tag and its commit, the translations, the suite, the requests that got
   `Published in qa`.

### /caw-promote main

1. At the root: `bash tests/caw-work.sh promote main --open`. It takes the newest candidate tag of `qa` (what entered
   `qa` after it stays out: it says how many commits) and prints `version: <tag>` and the `path:` of the clone, with
   both changelogs made final and `workspace/VERSION` written. Name the candidate and ask the owner to confirm it
   (the product's step 2); no answer, no production. `main holds commits ... lacks`: tell the owner; nothing moves.
2. The covered requests (BR-39): each request of `maintainers/requests/qa/` whose `Published in qa` tags are among the
   candidates of this version, reviewed against its acceptance criteria, each criterion recorded in its "Execution"
   block as proven, pending or failed; then each moved to `maintainers/requests/done/` with `Released in <tag>`, and
   its row in the README. A criterion `failed`, or a `dispute` the owner has not decided: stop.
3. The root `CHANGELOG.md`, its released section: under `### Product`, the line `Released [vX.Y.Z](<repo
   URL>/releases/tag/vX.Y.Z): see its [changelog](<repo URL>/blob/vX.Y.Z/workspace/CHANGELOG.md).` (the repository URL
   of `README.md`).
4. One commit of all of it: `chore(release): <tag>`. It must be the only commit on the candidate: the publication
   refuses anything else.
5. The strict suite: `bash tests/caw-work.sh run <work> -- bash tests/check.sh --all --base <last final tag>` and
   `bash <clone>/tests/test-install.sh`. Then, once per production, the review fixtures
   (`tests/review-fixtures/README.md`): for each path `bash <clone>/tests/review-fixtures.sh list` prints, one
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
   with the failing fixtures, in the warnings board (`fix`: that route; `request`; `accept`), every one decided
   before step 7. Record `git -C <clone> rev-parse HEAD`: anything written after the suite (a request of the board) means step 5's suite again, never the review.
7. The production: `bash tests/caw-work.sh promote main <work> <sha>`. One atomic push of `main` (and `qa`, when `qa`
   is the candidate) to the version commit and its annotated tag, after the terms scan. `promotion done: <tag>`.
   A protected `main`: `pull request <url> opened from promote-main/<tag>` (the product's route,
   `workspace/scripts/lib/flow-pr.sh`; gh, or `AIWP_GH`), nothing tagged; tell the owner to merge it, then the same
   command tags `main` on the merge that holds that tree and deletes `promote-main/<tag>`. `waits for its merge`: not
   merged yet. `qa` then moves at the cycle close.
8. The cycle close (BR-29), under the same `/caw-promote main`: `bash tests/caw-work.sh down <work>`. `qa` and
   `developer` inside `main` move by a fast-forward; otherwise a way-down clone `tmp/work/<work>-to-<lower>/` with
   `main` merged. `conflict: <files>`: adapt them there (the dated sections below the `Unreleased` one of
   `developer`; `workspace/VERSION` never lowered), `git add`, `git commit`; clean or adapted: the suite there
   (`bash tests/caw-work.sh run <work>-to-<lower> -- bash tests/check.sh --base origin/<lower> --i18n-pending`), then
   `bash tests/caw-work.sh down <work>` again, until `cycle closed` and `closing check: passed`. A protected `qa`:
   the step opens `pull request <url> opened from bugfix-qa/<step>`; once the owner merges it, `down <work>` again
   deletes that branch and goes on. Then
   `bash tests/caw-work.sh close` each work.
9. The GitHub release, only when the owner asks, with the section of `workspace/CHANGELOG.md` as its notes (it asks:
   `gh release`). Check that a fresh installation (`install.sh`) picks up the new tag.
10. Summary as the product's step 7: the tag and its commit, the suites, the fixtures, the final review and the
    decision of each warning, the requests moved to `done/` with each criterion's status, the cycle close.

Never move `developer`, `qa` or `main`, nor create or push a tag, by any other command: the root guard and the
facade refuse it in the session, and only `bash tests/caw-work.sh promote`, `bugfix` and `down` do it.
