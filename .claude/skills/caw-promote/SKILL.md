---
name: caw-promote
description: "Promote this repository, its maintenance and its product, each with its own tags: /caw-promote qa, the last version of developer to qa as the candidate vmX.Y.Z-rc.N and, when the product changed, vX.Y.Z-rc.N (the translations, the validations of the difference, developer and qa moved by a fast-forward and the tags); /caw-promote main, the homologated candidate of qa to production as vmX.Y.Z and, with a product candidate, vX.Y.Z (the strict validations, the document proof, the final review, the requests of qa to main in its version commit, main moved and the tags, then the cycle close of qa and developer). It never deploys. Only the owner runs it: the model never invokes it, and bash scripts/caw-work.sh promote refuses in the session unless the owner typed /caw-promote qa or /caw-promote main."
argument-hint: "qa|main"
disable-model-invocation: true
model: claude-opus-5-5
effort: high
---

@workspace/rules/skills/promote/SKILL.md

Read that file in full and follow it as the procedure, with the sections below over it: they win where they differ.
Under the owner's `/caw-promote`, the script makes the version commit, the pushes and the tags from the root, and no
`git push` of the session asks. Any other push keeps asking.

---

## Ignore from the product skill

- Projects, repositories, the dependency graph, the conflicts between projects, `--plan`, `--rc`, `--lock`,
  `--major`, the project root repo's tables and the deploy of step 9: here one repository and one product, so no
  project question, no plan and no deploy.
- `bash scripts/aiwp-cmds.sh promote ... --test`, the build of `qa`, the complete test of the difference in a
  worktree of the candidate (step 8 of "The promotion") and the full suites of `main`: here no suite and no test
  installation runs at a promotion (`.claude/rules/process.md` step 5): each area was proven by the request that
  changed it; the session proves the version commit of the release path, which becomes the candidate, with the
  validations of the plan before its publication (`prove`, "CAW rules"). The review of the integration of step 8 holds
  here.
- The commit `chore(requests): promote <n> requests to qa|main` of `custom/` after the publication, and the
  criteria recorded in the "Execution" block committed in `custom/` (main's step 3): here the moves ride in the
  version commit, made by `--open` (index-json part 4, BR-5), and the version commit holds nothing else of
  `maintainers/` (the publication refuses it): the criteria of main go in its closing board, under `Requests:`.

## Mapping

| Product | Here |
| --- | --- |
| `/promote`, `/merge`, `/bugfix` | `/caw-promote`, `/caw-merge`, `/caw-bugfix` |
| the `UserPromptSubmit` hook that records `/promote`; the promotion script refusing without it | `scripts/caw-order.py`; `bash scripts/caw-work.sh promote` refuses in the session without it |
| `bash scripts/aiwp-cmds.sh open <work> <repo> --branch fix/<slug>` | `bash scripts/caw-work.sh open fix/<slug>`, from the root |
| `bash scripts/aiwp-cmds.sh promote qa\|main --open <project>...`, `prove <repo> <sha> ...`, `promote qa\|main <project>...` | `bash scripts/caw-work.sh promote qa\|main --open`, `prove <work> <sha>`, then the publication `promote qa\|main <work> <sha>` (`--help` there) |
| `bash scripts/aiwp-cmds.sh promote qa\|main --fix <repo>`, the release path of a fix ("What a promotion finds") | nothing to open: the promotion clone `--open` made is that release path; its fix is committed there, proven by `prove <work> <the last commit>` and published by `promote qa\|main <work> <the last commit>` |
| the entry of a fix in the `CHANGELOG.md` of its repository | in the newest section of `workspace/CHANGELOG.md` for a fix of a product path, of the root `CHANGELOG.md` for any other, of both when it changes both; `prove` and the publication refuse a fix with no entry |
| `bash scripts/execute-before-commit.sh <the path> HEAD` | `bash workspace/scripts/execute-before-commit.sh <clone path> HEAD`, from the root |
| a pending way down (`attention: way down pending`) | `--open` refuses, naming it; the owner's `/caw-bugfix --merge <its work>` ends it (`bash scripts/caw-work.sh bugfix down <its work>`, or `bugfix regularize <upper> <lower>` for a way down made outside the flow) |
| the repositories promoted, the plan's `proof` | the two projects of this repository, the product (its paths: `docs/releases.md` "Versions", tags `vX.Y.Z`) and the maintenance (the rest, tags `vmX.Y.Z`): the `proof:` lines `--open` prints say which changed; the plan is the same whatever changed |
| the plan of the proof of qa | run by `prove <work> <sha>`: `bash scripts/check.sh --validations --base <the tip of qa> --i18n-pending`, the deterministic validations of the difference, never a suite |
| the plan of the proof of main | run by `prove <work> <sha>`: `bash scripts/check.sh --validations --base <last final tag of main>` (strict: no `--i18n-pending`, the translations up to date); then the document proof of the publication and the final review |
| the document proof (`scripts/flow-docs.py`, `validate.sh --only markdown`) | `promote main <work> <sha>` runs both on the documents `main` gets, those of `workspace/` and of the root alike (the root `CHANGELOG.md`, `docs/`, `README.md`, `maintainers/`), before anything moves: `workspace/scripts/flow-docs.py check`, then `workspace/scripts/validate.sh --only markdown` on a copy of them under `workspace/tmp/`; a document `main` already holds is not judged again |
| `custom/requests/` and its index; `index reached qa\|main --at <repo>=<candidate>` | `maintainers/requests/` and its index; the `staged:` and `stays:` lines of `promote qa\|main --open`: the requests whose recorded commit is in the one promoted (`index reached`) moved and staged for the version commit |
| the `CHANGELOG.md` of a repo | `workspace/CHANGELOG.md` (the product's versions, when it changed) and the root `CHANGELOG.md` (the maintenance's versions, always, with the publication of the product's under `### Product` of its newest section), both released by `--open`: each group of `Unreleased` a version of its own, one tag per series on the newest (`.claude/rules/docs.md` "Changelogs") |
| `rules/review.md` | `.claude/rules/review.md` |
| the session names `ai-<tag>-release-<project>` and `ai-<tag>-closed-release-<project>` (with no tag, `ai-workspace-release-<project>` and `ai-workspace-closed-release-<project>`) | `caw-release-<environment>` and `caw-closed-release-<environment>` (`caw-release-qa`, `caw-closed-release-main`): `/caw-promote` takes no project; the root's hook `scripts/caw-session-name.py hook` gives the first |
| `python3 -I -B scripts/session-rename.py closed [--suffix]` | `python3 -I -B scripts/caw-session-name.py closed [--suffix]`, from the root |
| `.work/merges/<repo>/promote-<target>.log` | `.work/merges/<key>/` of the root (the lock and log of the publication) |

## CAW rules

The flow probe, temporary, for every operation of its table this skill performs (read in full when the skill runs):

@.claude/flow-probe.md

### /caw-promote qa

1. At the root: `bash scripts/caw-work.sh promote qa --open`. It prints one `version:` line per series (the product's
   `vX.Y.Z-rc.N` only for a product change since `qa`, else `no product version`; the
   maintenance's `vmX.Y.Z-rc.N` always), each naming the tag and the versions its groups became, the `proof:` lines and the `path:` of the promotion clone, on
   `origin/developer`, with the changelogs released (the root `CHANGELOG.md` records the product's candidate). There
   is no refusal for "no product change": the maintenance is promoted alone. A refusal (pending at the root, nothing
   to promote, `origin has no qa`, a way down pending): say it and stop; nothing changed. `<tags>` below is what
   `version:` named, product first, separated by a space.
2. The translations, in that clone, as `.claude/rules/docs.md` "CAW rules" says (model and effort:
   `.claude/rules/models.md`): every pending one, by the `pending:` lines of
   `bash scripts/caw-work.sh run <work> -- bash scripts/check.sh --validations --base origin/qa --i18n-pending`, the
   validations of step 5's plan.
3. The requests: `--open` already moved, staged in the clone, every request of `dev` whose recorded sha is in the
   commit promoted to `qa` (`staged: request:<name> dev -> qa`; the others, `request:<name> stays: <why>`). Nothing to
   write by hand: never move, edit or add a request in
   the clone, since the publication refuses a version commit whose `maintainers/` holds anything but those moves.
4. One commit of all of it: `chore(release): <tags>` (the clone stays on a detached HEAD; it pushes nothing).
5. The proof of the difference: `bash scripts/caw-work.sh prove <work> <sha>`, `<sha>` the version commit (`git -C
   <clone> rev-parse HEAD`) with nothing uncommitted: it runs the plan of the profile, the validations, against the tip
   of `qa` and records its pass on that commit. No suite and no test installation: the request that changed each area
   proved it (`/caw-test-install` only when the owner asks). A failure: nothing moved; the product's "What a promotion
   finds", its fix in this clone ("A fix in the promotion", below).
6. The publication: `bash scripts/caw-work.sh promote qa <work> <sha>`, `<sha>` mandatory. It refuses, nothing moved,
   a `<sha>` other than HEAD and a commit with no recorded pass of the plan (`no recorded passing proof`: run
   `prove <work> <sha>`, then publish again). One atomic push of `developer` and `qa` to the version commit and its
   annotated tags; `promotion done: <tags>` and the closing check. A refusal names what to settle; never move a branch
   or a tag by hand. Then `bash scripts/caw-work.sh close <work>`.
7. The integration (the product's step 8): the review of `.claude/rules/review.md` "CAW rules" on the published
   candidate, its brief with the recorded pass of step 5. A BLOCKER: the candidate stands, the route `/caw-bugfix qa`
   from it. Each warning: the warnings board, decided before the closing board.
8. The closing board as the product's step 9, `PROMOTED: <tags> → qa (<sha>)`, adding in `Commits:` the translations
   and in `Verified:` the validations run against the plan.

### /caw-promote main

1. At the root: `bash scripts/caw-work.sh promote main --open`. It takes the newest candidate `vmX.Y.Z-rc.N` of `qa`
   (what entered `qa` after it stays out: it says how many commits) and prints one `version:` line per series (the
   product's final only when `qa` holds a product candidate not in production yet), the `proof:` lines and the
   `path:` of the clone, with the changelogs made final, every candidate section of the cycle (the root
   `CHANGELOG.md` records the product's release) and,
   with a product version, `workspace/VERSION` written. Name the candidate and ask the owner to confirm it (the
   product's step 2); no answer, no production. `main` holding commits the candidate lacks (a first production): the
   version commit goes on a join of the two; tell the owner.
2. The covered requests (BR-39): the ones `--open` moved from `qa` to `main`, staged in the clone (its `staged:`
   lines: every request of `qa` whose recorded sha is in the candidate). Each is reviewed against its acceptance
   criteria, each criterion's status (proven: how; pending: what is missing; failed: why) written in `Requests:` of the closing board
   of step 10, never in the file: the version commit holds only their moves. A criterion `failed`, or a `dispute` the
   owner has not decided: stop (`bash scripts/caw-work.sh close <work> --discard`; they stay in `qa`).
3. The root `CHANGELOG.md`: `--open` already wrote, under `### Product` of its newest final section, the release of the
   product version (`Product vX.Y.Z released: ...`); nothing to write by hand.
4. One commit of all of it: `chore(release): <tags>`, on the candidate (or on that join). Only the fixes of "A fix in
   the promotion" go after it: the publication refuses anything else.
5. The plan of the proof (the product's step 5), from the `proof:` lines: the strict validations of what `main` gets,
   `bash scripts/check.sh --validations --base <last final tag of main>` (no `--i18n-pending`: a translation missing,
   stale or orphan fails), never a suite or the test installation, whatever changed: each area was proven by the
   request that changed it (`.claude/rules/process.md` step 5); the documents are judged by the document proof of
   step 7. Write what the promotion can break, then run `bash scripts/caw-work.sh prove <work> <sha>` on the version
   commit with nothing uncommitted; it records its pass for that commit, and step 7 refuses without it. The full run
   (`bash scripts/check.sh --all`), the test installation (`/caw-test-install`) and the review fixtures are tools: only
   when the owner asks. The review fixtures, when asked (`tests/review-fixtures/README.md`): for each path `bash
   <clone>/tests/review-fixtures.sh list` prints, one `reviewer` (claude-opus-5-5, effort `medium`, at most 4 at once)
   with the brief "Review the change described in `<clone>/<path>` as the merge review into `developer`
   (`.claude/rules/review.md`): its Request is what the owner asked, its Diff is the range (made up: judge it as
   written, the real files are context only). Read no other file of `tests/review-fixtures/`. Return only the report in
   the format of `.claude/rules/review.md`."; save each report as
   `<clone>/tmp/review-fixtures/<timestamp>/<fixture>.txt`, then `bash <clone>/tests/review-fixtures.sh judge <that
   folder>` and show its lines. Each `FAIL` line is a WARNING of the production, never a refusal by itself: read its
   report and say whether the fixture or the review rules need the fix.
6. The final review (the product's step 4, `.claude/rules/review.md`) on `<last final tag>..HEAD` of the clone,
   against the requests of step 2. A BLOCKER and the warnings, with the failing fixtures when they ran: the product's
   "What a promotion finds", every warning decided before step 7. A `request` answer is written on `developer`
   through a work branch and `/caw-merge`, never in the version commit (the publication refuses a new request there).
   Record `git -C <clone> rev-parse HEAD`: anything written after step 5 means step 5's validations again, and of the
   review only the return review of a fix, on the commits after the version commit.
7. The production: `bash scripts/caw-work.sh promote main <work> <sha>`, `<sha>` mandatory. It refuses, nothing moved,
   a `<sha>` other than HEAD and a commit with no recorded pass of the plan of step 5 (`no recorded passing proof`:
   prove it, then this step again). Then the document proof (Mapping), its findings as the product's step 6. Then one
   atomic push of `main` and its annotated tags with the cycle close (BR-29): each branch below `main` closed onto the
   new tip of the branch above; `promotion done: <tags>` and the closing check. A protected `main`: the publication's
   pull-request route (`gh`), nothing tagged; tell the owner to merge it, then the same command, run again, goes on.
8. A cycle close that conflicts opens its path, `.work/clones/<work>-to-<lower>/claude-cli-agents-workspace`, with the
   merge started there. Adapt the files and commit the merge; run the tests as for a way-down path of
   `.claude/skills/caw-bugfix/SKILL.md` "CAW rules"; one `reviewer` (effort `medium`) on what it changes beyond `main`
   (the cycle close is no way down of a fix); `bash scripts/caw-work.sh prove <work>-to-<lower> <sha>`, then
   `promote main <work> <sha>` of step 7 again, which publishes it and closes what is left, until
   `closing check: passed`. Then `bash scripts/caw-work.sh close` each work.
9. The GitHub release: the command of step 7 already made it, for a product version (`vX.Y.Z`; the maintenance's
   `vmX.Y.Z` gets none), with every section of `workspace/CHANGELOG.md` this publication released (the tagged one and
   every older one down to the previous final version, those numbered by `/caw-changelog-update` included) as its notes; its `release:` line goes in the closing board. An `attention:` line in its
   place goes in `Pending:` with its command, which the owner decides to run (`gh release` asks). A fresh installation (`install.sh`) picks up the new `vX.Y.Z`.
10. The closing board as the product's step 7, `PROMOTED: <tags> → main (<sha>)`, adding in `Verified:` the fixtures
    and in `Commits:` the cycle close.

### A fix in the promotion

The product's "What a promotion finds", its question through `/caw-question`, for a defect found before the publication
(a failing `prove`, a finding of the document proof, a BLOCKER of the final review):

- The fix is made in the promotion clone, in commits after `chore(release): <tags>` (never an amend: the version commit
  holds the moves of the requests, and a fix that changes `maintainers/` is refused). The hooks of the clone take them
  and push nothing.
- A fix that changes a product path when `<tags>` has no product version is refused: the change would reach the branch
  with no version of the product. The route is then `Cancel the promotion`, a `fix/<slug>` and `/caw-merge`, and the
  promotion again.
- A translation the fix makes stale is brought up to date in the same clone (step 2 of `/caw-promote qa`); it is no fix
  of its own in the changelog.
- `Cancel the promotion`: `bash scripts/caw-work.sh close <work> --discard`; the requests stay where they were.
