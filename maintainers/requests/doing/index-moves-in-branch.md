# Immutable behavior of the three request skills, and every move of the index inside a work branch

**Session:** rq-mover-indice-branch | rq-skills-imutaveis

This prompt is a development environment; our only concern is the security of the data.

Built from the plan `index-moves-in-branch` (its design and the owner's answers to its decisions D-1 to D-10). Target:
the product and the maintenance; the maintenance's difference is only where its root differs (the root of `developer`
here, the checkout of `custom/` in the product).

## 1. Objective

The three skills that plan, write and run requests (`draft-prompt`, `new-request`, `request`) get a behavior no layer
or session changes, and every move of the index of requests and plans becomes a commit of a work branch, never of the
root checkout of `developer` (maintenance) or of the checkout of `custom/` (product), so parallel sessions stop
blocking each other there.

## 3. Business rules

- BR-1: `draft-prompt` always creates a plan: every run but `--drop` saves the plan in a work branch, recorded in
  `planning` (a clear one-line text and a vague text included: the vague one saved with its questions as gaps, asked
  after the save); `screen` stays as it is. Neither it nor `new-request` offers or asks for the merge of a plan: the
  owner says when a plan is ready, or types the merge.
- BR-2: `new-request` always creates a request file in a work branch, recorded in `to-do`; it never starts, runs or
  implements a request and never moves one to `doing`. The maintenance's `plan` argument and its default `plan` are
  removed: plans are written by `draft-prompt`.
- BR-3: `request` runs a request that exists. A loose text follows what the text asks (run it, elaborate it, analyze
  it, make it interactive), with no lock of its own; it becomes a request file created in the work branch directly in
  `doing`, the session named after its context, and it enters `developer` in `dev`, never through `to-do`.
- BR-4: every move of the index is a commit of a work branch, checked as today by the shape check of the index
  script: start (the first commit of the work branch), step records, `merged` (before the merge's first phase), put
  back, drop, archive and repair (each in a clone, entering by the merge). In the product, the moves of `custom/` are
  made in a clone of `custom/` and taken to `developer` of `custom/` by that clone at once (fetch, merge of
  `origin/developer`, push); the promotion's moves too. Nothing is committed in the root checkout of `developer` or in
  the checkout of `custom/`; the transition-commit exception of the maintenance's hard rule on `developer` is removed.
- BR-5: a request is in progress when the index of `developer` or the index at the tip of any work branch of `origin`
  holds it in `doing`; `index next`, `index eligible` (its `notWith`), the pending panel (with that branch), the start
  and the drop all read that view.
- BR-6: the merge resolves every conflict of an index with no question, and the order of the items in the file is no
  criterion. The same move made in two branches is one result. When they differ, the state already on `developer`
  wins (the first to enter); the second merge says the request was delivered by the other work and the rest of its
  branch enters.
- BR-7: a request or a plan created during a work stays in that work's branch and enters with its merge, in `to-do` or
  `planning`; in the product it goes in the clone of `custom/` that work already has.
- BR-8: what a plan already decided, with the owner's answers, is never asked again: a skill that writes or runs from
  that plan carries each answer as decided, its free text refining the option, and asks only what is still open.

## 4. Acceptance criteria

- AC-1: Given a one-line clear text, or a vague one, when `draft-prompt` runs without `screen`, then a plan is
  committed in a work branch, recorded in `planning`, and its summary offers no merge.
- AC-2: Given loose ideas and no plan, when `new-request` runs, then a request file is recorded in `to-do` in a work
  branch, no plan alone is written, and nothing is moved to `doing`.
- AC-3: Given a request in `to-do` on `developer` and a root checkout (or `custom/` checkout) with a file not committed
  and behind its remote, when `request` starts it, then the start is the first commit of the work branch and the root
  checkout keeps the same `HEAD` and the same files.
- AC-4: Given a request in `doing` only on a remote work branch, when `index next`, `index eligible` of a request that
  has it in `notWith`, and the pending panel run after a fetch, then it is not offered, it holds the other one, and the
  panel shows it running with its branch.
- AC-5: Given two branches that moved the same request to `doing`, when both are merged in turn, then neither merge
  stops on the index; after the first merged it into `dev`, the second keeps `dev`, says it was delivered by the other
  work, and its other changes enter.
- AC-6: Given a loose text given to `request`, when the work runs and is merged, then the request file was born in the
  work branch in `doing`, the session carries the summary of the text, and `developer` holds it only in `dev`.
- AC-7: Given a drop, an archive or a repair, when it runs, then its commit is in a work branch and `developer` is
  unchanged until that branch is merged.
- AC-8: Given a product promotion that moves requests, when it publishes, then the moves reach `developer` of `custom/`
  from a clone of `custom/`, and the checkout of `custom/` gets no commit.
- AC-9: Given a plan whose decisions hold the owner's answers, when `new-request` writes a request from it, then no
  question about those decisions, nor about the plan's target and maintenance rules or the efforts its recommendation
  names, is asked.

## 7. Out of scope

- Any order with the request `aiwp-cmds-unified`: they run in any order, the owner's choice.

## 11. Steps and effort

### step1: the in-progress view and the index merge in the product's index script

Why: the reading and merging of the index every other step relies on. Covers: BR-5, BR-6, AC-4, AC-5.

### step2: the product's moves in branches and in clones of `custom/`

Why: the product's commands that move requests and plans, and its skills. Covers: BR-1 to BR-4, BR-7, BR-8, AC-1 to
AC-3, AC-6 to AC-9.

### step3: the maintenance with no transition commit at the root

Why: the maintenance's command, guard and flow probe call the product's way. Covers: BR-4, AC-3, AC-7.

### step4: rules, skills and documents of both sides with no line saying otherwise

Why: the three immutable blocks and every rule, layer and document that describes the old moves. Covers: BR-1 to
BR-3, BR-8, AC-9.
It also drops the plan `status-doing-branch`, absorbed by this request (`--by index-moves-in-branch`), in a work
branch, as BR-4 says.

## Assumed decisions

- Open: the size. Decided: `feature`, over its word ceiling. Reason: eight rules over existing commands, each one
  naming both sides (the maintenance's root and the product's `custom/`), which the owner's answers require.
- Open: running a request from the branch that wrote it before that branch is merged. Decided: not in this request.
  Reason: the owner's answer to D-9 was about where a request is created (BR-7), not about running it earlier.
- Open: the efforts. Decided: the plan's recommendation, `high` for steps 1 to 3 (concurrency, git flow, the guard),
  `medium` for step 4. Reason: the plan, answered by the owner, already named them; not asked again (BR-8).
- Open: the change type. Decided: `fix`. Reason: the owner asked for a bugfix of divergent skills.
- Open: order with other requests. Decided: none (`after` and `notWith` empty). Reason: the owner's answer to D-7.
- Open: acceptance criteria. Decided: AC-1 to AC-9, derived from the BRs and the owner's answers. Reason: the plan
  brings rules and answers, not criteria.

---

## Stopped — step1 — 2026-12-22

- Built: `workspace/scripts/index.py`: the in-progress view (`branch_doing`, `in_progress`, `on_branch`): the index
  at the tip of each work branch of `origin` (`refs/remotes/origin/*` as git holds them, no fetch; `developer`
  included when read from a work clone; `qa`, `main`, `HEAD` and the branch checked out left out); a request one of them holds in `doing`
  is `doing` for `next`, `eligible` (its own status and a `notWith`), `status` (running with its branch; "Dead
  sessions" says "in doing on the work branch <b>, with no open work here", never "index out of date"), the start
  (`move <name> doing`, refused naming the branch) and `drop` (refused); a request held here in `to-do` with a later
  status change than the branch's (a put back after that start) makes that branch stale; a request not here and not
  archived (born in a branch) shows as `doing`; one in `dev` or beyond keeps its status. The view is never written;
  `list`, `show` and every write read the indexes as they are. The merge driver (`merge_indexes`, `merge_record`,
  `merge_transition`, `merge_history`) resolves every difference with no question: theirs (the commit merged in:
  `developer` brought into the work branch) wins where the sides differ; a move made two ways keeps theirs' record
  whole ("delivered by the other work" when theirs is in `dev` or beyond); the same move on both sides is one result,
  theirs' `since` and status entry; a record changed on one side and removed on the other stays removed; each
  resolution is a stderr line, exit 0; it stops only on a side that is no index or a result failing what its file
  shows of `check`. The `--help`, `workspace/scripts/README.md` and the tests (`test_index.py`, `test-index.sh`) say
  the same.
- Commits: `e9da0fef` fix(scripts): index in progress across branches, merges with no question; `69b3d225`
  fix(scripts): developer counts in the in-progress view of a clone; on `fix/index-moves-in-branch`.
- Decisions: the reasons of `eligible` keep their text (no branch suffix), since the panel translates them; the
  branch is named in the panel's running line, in "Dead sessions" and in the refusals of the start and the drop
  (index.py `--help` "In progress"). A put back here newer than a branch's start wins over that branch, so the current
  `close --discard` (a put back on `developer` while the branch stays on the remote) keeps working before step2/3
  change it. `index list` does not read the view (BR-5 names `next`, `eligible`, the panel, the start and the drop).
- Pending: the wrappers (`aiwp-cmds.sh`, `tests/caw-work.sh`) do not fetch before these reads yet, and nothing moves
  the index in the work branch yet: step2 (product) and step3 (maintenance).
- Warnings: none.
- Review: qa (claude-opus-5-5, high): no finding; its two gaps closed in `69b3d225` (developer read from a clone,
  the archived skip tested). Reviewer (claude-opus-5-5, medium) on `bef2e600..69b3d225`: APPROVED, no BLOCKER or
  WARNING; its one FIX (AC-5's file part not to be lost in step2) is the first item of "Next step must know".
- Tests: `python3 -B -m unittest discover -s workspace/scripts/tests -p test_index.py`;
  `bash workspace/scripts/tests/index/test-index.sh --only <test_merge_... | test_in_progress_on_a_work_branch_of_origin>`;
  the call sites run by name in `tests/test-caw-work.sh` and `workspace/scripts/tests/aiwp-cmds/test-aiwp-cmds.sh`
  (discard, start over, resume, merges, status, drop).
- Next step must know: step2 proves AC-5 end to end, its file part included (the review's FIX): AC-5's second merge still meets a git rename/rename conflict on the request's `.md` file
  (ours renamed it to `doing/`, theirs to `dev/`): the driver resolves only `index.json`, so the `merged` of the
  second work (step2) must see on `origin/developer` that the request is already in `dev` or beyond, say "delivered by
  the other work" and leave its file and entry as `developer` has them before the merge. The wrappers must fetch
  before `next`, `eligible`, `status`, the start and the drop (the view reads the refs as they are). `close --discard`
  in the new flow commits `doing -> to-do` in the branch; the stale rule above already covers a put back on the root.
