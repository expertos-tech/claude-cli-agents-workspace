# Functional request: index-json, part 3 of 5: the product's git flow on the index

**Project:** claude-cli-agents-workspace

This prompt is a development environment; our only concern is the security of the data.

**State:** ready. **Design:** `maintainers/plans/index-json.md` (decisions D-1 to D-30). **Source:** the owner,
2026-12-05 and 2026-12-06. **Where it runs:** the clone and branch of part 1 (`feat/index-json`), after part 2 is
done; BR-1 to BR-4 of `index-json-part-1.md` hold.

## 1. Objective

The product's flow moves each request through `doing`, `dev`, `qa` and `main` with the index script, at the point
where the code really moves, and the composition of a promotion comes from git: a request is in a promotion of a
repository when the commit its merge recorded is an ancestor of the commit promoted.

## 3. Business rules

- BR-1: `open --request` and `close --discard` of `aiwp-cmds.sh` move the request (`to-do → doing`, `doing → to-do`)
  through the script, in `custom/`, with the shape checked before the push: only pure renames of that item and, in the
  index, only its entry and only the fields of a move (`status`, `path`, `since`, one new `history` entry), compared
  field by field; anything else refuses the commit and nothing is pushed.
- BR-2: `/merge` moves its request `doing → dev` (or `to-do → dev`) with the Execution block, in the commit of
  `custom/` it already makes (step 8, the move to `qa/<project>/` today), and records per repository (`repos`) the sha
  of the commit phase 1 judged. Phase 1 of the gate runs the index `check` on the merged state of a branch that
  changed an index, and refuses a merge of a changed index when the merge driver is not configured (part 1, BR-10).
- BR-3: `/promote qa` moves `dev → qa`, once its publication is pushed, every request whose recorded sha, in every
  repository it touches, is an ancestor of the commit promoted, in the step that today writes `Published in qa`
  (`publish_requests` of `aiwp-flow.sh`), which stops writing that line. `/promote main` does the same `qa → main` in
  the step that today moves to `done/` (`done_requests` of `lib/flow-cycle.sh`). A request with a repository not there
  yet keeps its status, and `show` says which repositories are missing. The tag is never stored: `show` and `--done`
  read it from git (the oldest tag holding the sha).
- BR-4: Each of those commits of `custom/` is made on a temporary index and moves `HEAD` only from the commit it read
  (compare and swap, as `commit_parent` of `custom-repos.sh` does), so it never touches the index or the working tree
  that another session uses in `custom/`. A promotion stopped before the commit of `custom/` makes it when it runs
  again (its resume), never twice.
- BR-5: `/bugfix` moves nothing.
- BR-6: The entries a promotion writes into an empty `Unreleased` from the commit subjects leave out the subjects of
  the transition commits (`chore(requests): start`, `put back`, `drop`; `chore(archive): ...`), as merges are left out
  today. It holds for the maintenance too, which uses the same version engine.
- BR-7: The line `Published in qa ...` is no longer written by any product skill or script (`publish_requests`); the
  state of each acceptance criterion stays in the Execution block.

## 4. Acceptance criteria

- AC-1: Given a request in `to-do`, when `open --request` runs, then one commit of `custom/` holds the rename and its
  index entry only; given a commit with any other difference, then nothing is pushed.
- AC-2: Given a work that changed an index merged with the driver missing, when phase 1 runs, then it refuses naming
  the configuration; given one with a broken index after the merge, then phase 1 fails on `check`.
- AC-3: Given two requests merged in two repositories of one project and a `/promote qa` that promotes only one of
  the repositories, then only the request whose every recorded sha is in the promoted commit moves to `qa`, and `show`
  of the other names the missing repository.
- AC-4: Given another session's uncommitted change in `custom/`, when a promotion writes its move, then that change is
  untouched and the move is committed; given `HEAD` of `custom/` moved meanwhile, then the commit is made again on the
  new `HEAD`.
- AC-5: Given a promotion stopped after its publication and before its commit of `custom/`, when it runs again, then
  the move is made once.
- AC-6: Given an empty `Unreleased` and a start commit among the commits promoted, then the changelog has no entry for
  it.

## 7. Out of scope

- The maintenance (`/caw-merge`, `/caw-promote`, `caw-work.sh`): part 4.
- Any change of the git flow's version commit in the product (the index lives in `custom/`, not in the projects).
- A record of deploys: the index follows git, never the deploy (D-24).

## 11. Steps and effort

| Step | Profile | Effort | Why |
| --- | --- | --- | --- |
| 1. `open --request`, `close --discard`, `/merge` and phase 1 of the gate on the index (BR-1, BR-2), with scenario tests | developer | high | Transition commits, the gate |
| 2. `/promote qa`, `/promote main`, the compare and swap of `custom/`, the changelog entries, the lines removed (BR-3 to BR-7), with scenario tests | developer | high | Promotions, concurrency in `custom/` |

The subagents of each step run with the step's effort, passed in the call.

## Assumed decisions

- Open: when a promotion writes its move in `custom/` (the plan said right before the operation). Decided: right
  after the publication, in the step that writes the lines today. Reason: a promotion that stops before its
  publication (`git-flow-2.md` BR-7, BR-8) must leave every request where it was; the index follows git.
- Open: the sha a merge records. Decided: the commit phase 1 judged. Reason: the merge's own commit cannot hold its
  own sha, and the judged commit is an ancestor of whatever the merge publishes.
- Open: acceptance criteria. Decided: AC-1 to AC-6, derived from the BRs. Reason: the plan gives only the rules.

---

## Execution — 2026-12-07, merged into developer with parts 1, 2, 4 and 5

- **Done:** `open --request`, `close` and the merge move requests through the index, shape-checked (6474985); the
  promotions move theirs by compare and swap (5a4d921); a rerun pushes a transition commit an earlier run left
  unpushed (86ab12f).
- **Acceptance criteria:** AC-1 to AC-6 proven by `test-aiwp-cmds.sh`, `test-aiwp-gate.sh`, the git-flow groups
  (`promote.sh`, `production.sh`, `bugfix.sh`), `test-index.sh` and `test_flow_promote.py` (the qa of the merge traced
  each one).
- **Warnings:** in part 5's boards: W-8 fix (4142f0a); M-2, M-3 accept; M-4 fix (2d3a8c5).
- **Checks:** the merge of this work ran by the owner's mandatory rule of 2026-12-07 (in the session of part 5): the
  same steps as `/caw-merge`, every blocking step kept, with a cache on every suite so no suite ran twice for the same
  inputs: `bash tmp/merge-check/merge-check.sh --base origin/developer` (git-ignored, temporary: `tests/check.sh
  --part product --base origin/developer --i18n-pending`, the product suites cached by `workspace/scripts/check-ledger.sh`,
  plus caw-layers, the index check, a personal-path scan and each maintenance suite of `tests/check.sh` cached by the
  content of its inputs) PASS on ea9f178; the qa of the merge (no BLOCKER), the review (APPROVE) and a focused review
  of d455882 and 2d3a8c5 (APPROVE). The run on the commit phase 2 merges is named on the closing board of part 5.
