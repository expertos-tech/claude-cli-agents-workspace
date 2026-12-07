# Functional request: index-json, part 4 of 5: the maintenance on the index

**Project:** claude-cli-agents-workspace

This prompt is a development environment; our only concern is the security of the data.

**State:** ready. **Design:** `maintainers/plans/index-json.md` (decisions D-1 to D-30). **Source:** the owner,
2026-12-05 and 2026-12-06. **Where it runs:** the clone and branch of part 1 (`feat/index-json`), after part 3 is
done; BR-1 to BR-4 of `index-json-part-1.md` hold.

## 1. Objective

`maintainers/` moves to the index once, and the maintenance asks the product's script through layers and a wrapper,
with no logic of its own. The promotions of this repository carry their status changes in the version commit they
already make, so no commit is ever made on `qa` outside a promotion or a fix.

## 3. Business rules

- BR-1: One migration command of the script (deterministic, idempotent, one commit), as the plan's "Migração":
  `requests/*.md` to `to-do/`, `qa/` to `dev/` (or `qa/`, by the ancestry of the tags the git flow created), `done/` to
  `main/`, the absorbed and replaced requests to `archive/dropped/` with their `by`; the plans to `planning/` or
  `promoted/`; the index generated from the tables, the rounds and the headers; the status lines and the tables
  removed. Nothing outside `maintainers/` changes. What it cannot determine safely is shown to the owner before the
  commit, never invented: the order of each dependency (`required` or `suggested`), a `created` with no date in git, a
  plan with no request, a request with no recorded sha.
- BR-2: The migration runs again after every sync with `developer` that brought changes to `maintainers/requests/` or
  `maintainers/plans/` (a file the migration changed takes `developer`'s side, then the command runs again), and a last
  time right before `/caw-merge` (assumed decision): requests written or started on `developer` meanwhile are never
  lost.
- BR-3: `bash tests/caw-work.sh start` and `close --discard` move through the script (no more `readme_status`), with
  the shape check of part 3 BR-1 before the push; `bash tests/caw-work.sh index ...` is the wrapper (already allowed,
  no change to `.claude/settings.json`). `open` and the promotion and way-down clones configure the merge driver.
- BR-4: `/caw-merge` moves its request `doing → dev` in the work branch, with the Execution block and the sha phase 1
  judged; the suite (`tests/check.sh`) runs the index `check`.
- BR-5: `/caw-promote qa` moves `dev → qa`, and `/caw-promote main` `qa → main`, inside the version commit the
  promotion already makes (D-28): the requests whose recorded sha is an ancestor of the commit promoted. The
  maintenance's check of its version commit, as `git-flow-2.md` leaves it (today "the candidate plus its one version
  commit" of `promote_publish` in `tests/lib/flow.sh`), accepts, besides the changelogs, the index and pure renames of
  request files. The product's check (`release_tag` of `flow-promote.py`, the version commit of a project) does not
  change: the product's index lives in `custom/` (part 3). The version commit rises to `main` with the promotion and comes down to `developer` with the cycle close the
  git flow already does. A promotion stopped before it moves (`git-flow-2.md` BR-7, BR-8) leaves every request where
  it was. The lines `Published in qa` and `Released in` leave `/caw-promote` and `/caw-bugfix`. The two tag series of
  `git-flow-2.md` (BR-10 to BR-12) hold: a promotion of the maintenance alone moves its requests too.
- BR-6: The exception of the hard rule (`.claude/rules/security.md`, `.claude/rules/git.md` "Remote") becomes the
  closed list of transition commits on `developer`: start, put back, drop, archive, made and pushed only by
  `bash tests/caw-work.sh` within the shape check; nothing on `qa` or `main` (D-28). `workspace/rules/security.md` and
  `rules/git.md` say the same of `custom/`.
- BR-7: The layers: `/caw-new-request`, `/caw-request` and `/caw-draft-prompt` get Mapping lines for the script and
  the `--status` and `--drop` of part 2 (a `--drop` on `developer` is a transition commit; its reason and `--by` go in
  a branch, as the plan says); `/caw-archive` is born as a layer over `/archive`; `.claude/rules/process.md` points
  to `workspace/rules/index.md`; `maintainers/requests/README.md` and `maintainers/plans/README.md` keep only the
  behavior; the session index (`.claude/session-index.md`) names the script where it names the requests README; the
  root `CLAUDE.md` loses what the index now holds.
- BR-8: The status line of a plan (`Status:`, `Criticality:`) leaves `CLAUDE.md` "Language" and `/caw-draft-prompt`:
  the index holds it.

## 4. Acceptance criteria

- AC-1: Given this repository's `maintainers/`, when the migration runs twice, then the second run changes nothing,
  `check` passes, and every request and plan is in the folder of its status; given an open dependency order, then it
  was shown before the commit.
- AC-2: Given a request added to `maintainers/requests/` on `developer` after the migration, when the branch syncs with
  `developer`, then the migration run again indexes it.
- AC-3: Given a request in `to-do`, when `bash tests/caw-work.sh start` runs, then one commit on `developer` holds the
  rename and its index entry only, pushed; given any other difference, then it rolls back and nothing is pushed.
- AC-4: Given two requests in `dev`, when `/caw-promote qa` runs, then its version commit moves both to `qa`, the
  version check accepts it, and `qa` holds no other commit; when `/caw-promote main` runs, then its version commit
  moves them to `main`, it reaches `main`, and the cycle close brings it to `developer`.
- AC-5: Given `.claude/rules/security.md` and `git.md`, then the exception lists start, put back, drop and archive
  only, on `developer`, by `caw-work.sh`.
- AC-6: Given a session that asks what runs next, then it asks the script and reads no table.

## 7. Out of scope

- The plan `scripts-no-copy` (the unification of `caw-work.sh` and `aiwp-cmds.sh`).
- Translations of the changed READMEs: brought up to date at the release (`.claude/rules/docs.md`).

## 11. Steps and effort

| Step | Profile | Effort | Why |
| --- | --- | --- | --- |
| 1. The migration and its rerun after a sync (BR-1, BR-2), with scenario tests on a copy of `maintainers/` | developer | high | A migration of every request and plan |
| 2. `caw-work.sh`, `/caw-merge`, `/caw-promote` and the version commit check, the hard rule's exception (BR-3 to BR-6), with scenario tests | developer | high | A hard rule, transition commits, promotions |
| 3. The layers, the rules and the READMEs (BR-7, BR-8) | developer | medium | Text over behavior that exists |

The subagents of each step run with the step's effort, passed in the call.

## Assumed decisions

- Open: requests that change on `developer` while this work runs. Decided: the migration runs again after each sync
  and right before `/caw-merge` (BR-2). Reason: this work stays open until the git flow is on `developer`.
- Open: acceptance criteria. Decided: AC-1 to AC-6, derived from the BRs. Reason: the plan gives only the rules.

## Decided at the warnings board (2026-12-06)

The owner's decisions on the warnings of steps 1 to 3. They win over BR-1, BR-2, AC-1 and AC-2 where they differ.

- The migration happens once, on `developer`, run by the owner, never by an agent: it leaves `index.py` for a
  one-shot script of the maintenance, with `--dry-run`. The work branch keeps `maintainers/` in the old layout (the
  tables, the folders, the header lines; the content edits of the branch, such as the "Review before running" lines,
  stay) and enters `developer` with the code and the rules only, through the one `/caw-merge` of part 5.
- BR-2 (the rerun after each sync, `--theirs`) is dropped: with one run on `developer` right after the merge, there is
  no sync after the migration. W-1 (the rerun took developer's README) goes with it.
- The answers the owner gave at the review of the pending requests (2026-12-06: the dependency orders, `none` when the
  predecessor is delivered, `required` on `index-json-part-5` for `new-request-split-parts`,
  `guard-merge-driver-config` and `promote-blocker-check`, the `notWith` of the four requests that edit
  `guard_flow.py` with `split-guard-flow` first, the other `after` set then, and the drops of
  `repo-terms-skip-stops-merge`, `workflow-agent-session-name` and the plans `distribution` and `terms-list` with their
  reasons) are an answers file the script reads, committed with it.
- W-1 to W-5 fix (W-1 by the above), W-6 and W-7 accept.

### step4: the migration on `developer`, by the owner, right after the `/caw-merge` of part 5

1. The owner runs `python3 -I -B tests/caw-migrate-index.py --dry-run` at the root, on `developer` (equal to
   `origin/developer`, nothing uncommitted), from a terminal outside Claude Code or with `!`, and pastes its log into
   the session. A request added on `developer` meanwhile may raise an open question: its answer goes into
   `tests/caw-migrate-index/answers.json` through a work branch first.
2. The session reviews it with the owner: every move, every index entry, every open question (none expected: the
   answers file holds them), every problem.
3. The owner runs `python3 -I -B tests/caw-migrate-index.py` (the same, without `--dry-run`), outside Claude Code: one
   commit `chore(requests): migrate maintainers to the index` on `developer`,
   pushed fast-forward, `index check` passing.
4. The session closes this request, then asks every other active session to merge `origin/developer` into its work
   branch and reload the new rules.

---

## Execution — 2026-12-07, merged into developer with parts 1 to 3 and 5

- **Done:** the maintenance moves its requests through the index: transition commits, merged, the promotions in their
  version commit (c64d10a); by the owner's decisions at its board, `maintainers/` stays in the old layout in the branch
  (af0fcd3) and the migration is the one-shot script `tests/caw-migrate-index.py` with its answers (4cc2f0b), which the
  owner runs on `developer` after this merge (step4 above).
- **Acceptance criteria:** AC-1 (as redecided) by `tests/test-caw-migrate-index.py` (15 OK) and the dry run (0 open
  questions, 0 problems, check OK); AC-3, AC-4 by `tests/test-caw-work.sh`; AC-5, AC-6 by the rule texts
  (`.claude/rules/git.md` "Remote", `.claude/rules/security.md`); AC-2 dropped by the board.
- **Pending:** the migration itself, by the owner (step4).
- **Checks:** the merge of this work ran by the owner's mandatory rule of 2026-12-07 (in the session of part 5): the
  same steps as `/caw-merge`, every blocking step kept, with a cache on every suite so no suite ran twice for the same
  inputs: `bash tmp/merge-check/merge-check.sh --base origin/developer` (git-ignored, temporary: `tests/check.sh
  --part product --base origin/developer --i18n-pending`, the product suites cached by `workspace/scripts/check-ledger.sh`,
  plus caw-layers, the index check, a personal-path scan and each maintenance suite of `tests/check.sh` cached by the
  content of its inputs) PASS on ea9f178; the qa of the merge (no BLOCKER), the review (APPROVE) and a focused review
  of d455882 and 2d3a8c5 (APPROVE). The run on the commit phase 2 merges is named on the closing board of part 5.
