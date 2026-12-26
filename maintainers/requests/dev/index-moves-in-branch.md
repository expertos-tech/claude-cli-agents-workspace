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

## Stopped — step2 — 2026-12-26

- Built, the product side:
  - Every move of the product's index is committed in a temporary clone of `custom/` in `.work/index-moves/`, with no
    flow hooks, checked by `index shape` and pushed at once to `developer` of `custom/`. The moves covered: the start
    and the add of `open --request`, `open --new`, the put back and start over of `close --discard`, `merged`, the step
    records and resets, repair, the steps change, drop, archive, the promotion moves of `aiwp-flow.sh` and the add of
    `docker-fix.sh` (`lib/index-driver.sh`: `index_move_open`, `index_move_publish`, `index_move_conflicts`,
    `index_move_take`, `index_ff_checkout`, `index_follow_tree`; `aiwp-cmds.sh`: `custom_txn_open`,
    `custom_txn_publish`).
  - On a non-fast-forward the script fetches, then refuses when the remote changed an entry this run also moved
    ("moved meanwhile by another session", BR-5), else merges with the `aiwp-index` driver and an explicit `-m`,
    checks the result and pushes once more. It never force-pushes, and a refusal leaves no clone and nothing pushed.
  - The checkout of `custom/` gets no commit. It fast-forwards only when it has nothing uncommitted (AC-3), and an
    untracked copy identical to what was pushed is removed first. With no remote, the commit goes to the checked-out
    branch by compare-and-swap, keeping uncommitted changes.
  - `open --new .work/requests/<file>` makes a loose request born in `doing` in one commit
    (`index.py shape --add --to doing`, AC-6).
  - `merged` stays after phase 2. When `developer` already holds the request in `dev` or beyond and no merged commit
    names this work (a new `- work:` line), it says "delivered by the other work" and commits nothing (AC-5's file
    part). Merged commits of the old format fall back to the earlier behaviour.
  - `index status`, `next` and `eligible` fetch `custom/` first; the in-progress view of `index.py` also reads
    `origin/<checked-out branch>` when its tip is not HEAD.
  - The skills `draft-prompt` (always saves a plan, never offers its merge), `new-request` (always a request in
    `to-do`, never starts, reuses the work's clone of `custom/`, never re-asks the plan's decisions) and `request`
    (the start in a temporary clone; a loose text with no lock, born in `doing` through `--new`).
- Commits: `6213a645` fix(skills): draft-prompt always saves a plan, new-request never starts; `90cb046b`
  fix(scripts): product index moves in a temporary clone of custom; `26b500f9` fix(scripts): index moves keep a
  dirty checkout, refuse a concurrent start.
- Decisions:
  - Product `merged` runs after phase 2 of `/merge`. The project code lives in other repositories, so `dev` before
    phase 1 would show `dev` for code that may never enter. BR-4's "before the first phase" holds for the maintenance
    (step3).
  - `open --new` is the product's route for a loose request.
  - A race on the same item is refused, not merged; a race on other items merges.
  - `/promote main` carries along only the checkout's unpushed Execution-block commits that touch nothing but the
    promoted requests' files.
  - A `custom/` whose remote cannot be reached refuses every move (BR-4: fetch, merge, push at once).
- Warnings: none.
- Review:
  - qa (claude-opus-5-5, high): 3 BLOCKERs (AC-3 HEAD moved by a fast-forward over an untracked file, AC-6 born
    through `to-do`, a concurrent start merged in silently) and 2 WARNINGs (a leftover hand-written copy blocking the
    resume, old-format merged commits); all five fixed in `26b500f9`, each with a test that fails without it.
  - Reviewer (claude-opus-5-5, medium) on `218b30b7..26b500f9`: APPROVED, no BLOCKER or WARNING.
- Tests (by name, each recorded): `test-aiwp-cmds.sh --only` the tests of the moves of `custom/`; `test-docker-fix.sh`,
  `test-git-flow.sh` (promote, production, custom, bugfix) and `test-index.sh` by name; `test_index.py` `-k
  test_in_progress`, `-k test_an_addition`, `-k test_usage_and_refusals`; `validate.sh --only shell,python,markdown` on
  the changed files.
- Next step must know:
  - Step3 is the maintenance: `tests/caw-work.sh` start, put back, drop, archive and repair become commits of a work
    branch, with no transition commit at the root. The product's helpers (`index_move_*` of `lib/index-driver.sh`) are
    there to reuse (`.claude/rules/review.md` item 5), and the maintenance's `merged` runs before phase 1.
  - The in-progress view skips the checked-out branch's remote tip only when HEAD equals it, so a clone with unpushed
    commits also reads its own remote tip for a moment (the hooks push at once).
  - For step4, a set of wording fixes:
    - AC-7's "developer is unchanged until that branch is merged" holds for the maintenance; in the product, drop,
      archive and repair reach `developer` of `custom/` at once, by BR-4.
    - `request/SKILL.md:21` still says `open` refuses a commit holding another change of `requests/index.json`; the
      code takes only the request's entry.
    - `workspace/AGENTS.md`, `rules/git.md`, `rules/index.md`, the docs and the merge, promote, archive and
      changelog-update skills still describe the old flow.
  - Out of scope here and left as they are: the migration records (`open_migration`) still commit in the checkout,
    since they are no index moves.

## Stopped — step3 — 2026-12-26

- Built, the maintenance side (`tests/caw-work.sh`): nothing commits at the root any more (`transition_commit`,
  `root_problems`, the rollback and the race seams removed).
  - `open <type>/<slug> --request <name> [--start-anyway]` makes the start the first commit of the work branch
    (`index.py move`, `shape --to doing` checked before the first push; a refusal names every reason, removes the
    clone and pushes nothing; a request already in doing, from the old flow or a reused clone, gets no start). `start`
    is a usage error naming `open --request`.
  - `open --request <name> --new .work/requests/<file>`: a loose request born in doing in the branch (`shape --add
    --to doing`), as the product's.
  - `close --discard` puts the request back in the branch (`shape --to to-do`) before the folder goes.
  - `drop [--reason] [--by]`, `archive` and `index move <name> doing --repair --reason <text>` commit in a work clone
    (their own `docs/drop-<name>`, `chore/archive-<date>`, `fix/repair-<name>`, or `--work <work>`), entering by
    `/caw-merge`.
  - `merged <work>` names the work in its body (`- work:`) and says "delivered by the other work" when developer
    already holds the request in dev or beyond; `merged` with no work is a usage error. `index next|eligible|status`
    fetch first.
  - The product's `lib/index-driver.sh` gets `index_merge_resolve`: after a merge stopped only on files of indexed
    items that moved differently on the two sides, each is kept where the merged index names it and the merge is
    committed with the given message; the same path on both sides (a content conflict) stays stopped for the owner.
    `run <work> -- git merge -m ...` and `step start` call it (AC-5).
  - The root guard's docstrings and `.claude/flow-probe.md` (start, put-back, drop, archive read at `clone`) no longer
    name transition commits.
- Commits: `5c12c4bf` fix(scripts): maintenance index moves in work branches, no transition commit at the root;
  `c6d98f74` fix(scripts): a merge of developer resolves the files of an item where the index names them; `2df62d3d`
  fix(scripts): a content conflict of an item file stays stopped at a merge.
- Decisions: the owner decided step3 also covers the maintenance's loose request born in doing (`open --new`) and
  merged's "delivered by the other work" (AC-5). `index_merge_resolve` assumes theirs is developer (a merge of
  developer into a work branch), true for its two callers.
- Warnings: none.
- Review: qa (claude-opus-5-5, high): APPROVED, no finding (AC-3, AC-5, AC-6, AC-7 traced to tests). Reviewer
  (claude-opus-5-5, medium) on `e68bd05d..c6d98f74`: one BLOCKER (a same-path content conflict of a plan or request
  resolved to developer's copy, dropping the branch's edits), fixed in `2df62d3d` with a test; return review:
  APPROVED.
- Tests (by name, recorded): `test-caw-work.sh --only` the 27 scenarios of the changed commands and their call sites
  (open --request, --new, --start-anyway, close --discard, status, merged, step start, drop, archive, repair, start
  over, resume, usage); `test-index.sh --only test_merge_resolve_keeps_the_item_where_the_index_names_it`; shellcheck
  of the changed shell files.
- Next step must know:
  - Step4 rewrites every rule, skill and doc that names `start` or the transition commits (`CLAUDE.md`,
    `.claude/rules/git.md`, `security.md`, `process.md`, `caw-request`, `caw-new-request`, `caw-draft-prompt`,
    `caw-merge`, `caw-archive`, `maintainers/requests/README.md`, `docs/`), and the product's texts step2 listed.
  - A drop, archive or repair work records no request: `/caw-merge` runs no `merged` for it.
  - A request started on developer by the old flow (`aiwp-cmds-unified`) and put back by `close --discard` stays in
    doing on developer until a branch holding the put back is merged, and that branch carries the discarded work:
    step4 documents a clean way.
  - `.claude/flow-probe.md`'s `merge-dev` row still reads at `root` after phase 2, though merged runs in the branch
    before phase 1.

## Stopped — step4 — 2026-12-26

- Built:
  - The three immutable blocks, the first paragraph of `workspace/rules/skills/draft-prompt`, `new-request` and
    `request/SKILL.md`; the request's says "no move of the index is committed in the checkout of `custom/`", since
    content commits (a step's `## Stopped`, the Execution blocks of `/promote main` and `/bugfix`, the migration
    records) still go there.
  - The product texts: `AGENTS.md`, `rules/git.md`, `index.md` (a section "Moves, in progress and merges"),
    `rules.md`, `models.md`, the skills `request`, `new-request`, `draft-prompt`, `merge`, `promote`, `archive`,
    `changelog-update`, `docs/usage.md` (a clear text still gets its plan), `scripts/README.md`; `aiwp-cmds.sh`'s
    no-scan refusal and help ask only to start Docker (no commit in the checkout).
  - The maintenance texts: `CLAUDE.md`, `.claude/rules/git.md` ("Remote": no transition commit, every move a commit
    of a work branch), `security.md` (the exception out of the hard rule on `developer`), `process.md`, the layers
    `caw-request` (`open --request`, `--new`, the drop in a work clone, "A request in progress" with the branch from
    `index status --doing`), `caw-new-request` (no `plan` argument; AC-9), `caw-draft-prompt`, `caw-merge`,
    `caw-archive`, `caw-changelog-update`, the `merge-dev` row of `.claude/flow-probe.md`, the READMEs of
    `maintainers/`, `docs/maintenance.md`.
  - The layers check (`tests/lib/layers.sh` `layer_keeps_immutable`): a skill layer whose "Ignore from the product
    skill" cites its product skill's immutable behavior (any case, wrapped, hyphenated, "behaviour") is refused.
  - The legacy case (a request started on `developer` by the old flow, then given up, as `aiwp-cmds-unified` would
    be): `caw-request` "A request in progress" gives a route of script moves only, each checked by `index.py shape`:
    `close <work> --discard --start-over`, `open docs/put-back-<name> --request <name>` (no start),
    `close <that work> --discard` (the put back committed in that branch, pushed), `open ... --resume`, `/caw-merge`.
  - The plan `status-doing-branch` dropped in this branch, `--by index-moves-in-branch`.
- Commits: `b13f4168`, `93f2f2e6` fix(tests): the layers check; `212c3976` docs(skills): the product texts;
  `b387cf85` docs(maintenance): the maintenance texts; `3190a409` chore(requests): drop status-doing-branch; `508f5628`
  docs(skills): the review's fixes; `942cd82b` fix(scripts): the no-scan advice.
- Decisions:
  - The drop `3190a409` was made with `index.py drop --reason --by` in one commit, not `caw-work.sh drop` (the root's
    script is still the old one, and the clone's resolves its root to the clone): same end state as the script's two
    commits, but `index.py shape --to dropped` refuses it (reason and by belong to a second commit); pushed, never
    rewritten.
  - The `caw-request` layer sets aside the product's temporary clone of `custom/`, never its immutable block.
- Warnings: none.
- Review:
  - qa (claude-opus-5-5, medium) on the layers check: PASS, 3 WARNINGs; the test gap (a hard-coded list) and the
    wrapped citation fixed in `93f2f2e6`; a duplicate Ignore section or a fence holding a heading line accepted (deliberate
    only).
  - Reviewer (claude-opus-5-5, medium) on `b59d1834..3190a409`: CHANGES REQUESTED, 2 BLOCKERs (`usage.md` still
    said a clear text needs no plan; the legacy put back committed by hand with no shape check) and 3 FIXes, all
    fixed in `508f5628`; return review: APPROVED, one WARNING (the script still advised a commit in the checkout),
    fixed in `942cd82b` with its scenario.
- Tests (by name, recorded): `test-caw-layers.sh --only` the immutable scenarios and the skill-layer ones;
  `test-aiwp-cmds.sh --only test_open_request_refuses_when_the_scan_cannot_run`; markdown lint of the changed files;
  shellcheck of the changed shell files.
- Next step must know: none; the request is complete. The translations of the changed `docs/` and `workspace/docs/`
  pages are brought up at `/caw-promote qa`.

## Execution

- Done, by step (from the `## Stopped` sections above):
  - step1 (`e9da0fef`, `69b3d225`): the in-progress view of `index.py` across the work branches of `origin`, and the
    index merge driver resolving every conflict with no question.
  - step2 (`6213a645`, `90cb046b`, `26b500f9`): every move of the product's index in a temporary clone of `custom/`,
    pushed at once to its `developer`; `open --new`; `merged` "delivered by the other work"; the skills
    `draft-prompt`, `new-request`, `request`.
  - step3 (`5c12c4bf`, `c6d98f74`, `2df62d3d`): `tests/caw-work.sh` with no transition commit at the root (`open
    --request` starts in the branch, `start` removed; put back, drop, archive and repair in work clones; `merged
    <work>`); `index_merge_resolve` for the files of moved items.
  - step4 (`b13f4168`, `93f2f2e6`, `212c3976`, `b387cf85`, `3190a409`, `508f5628`, `942cd82b`): the three immutable
    blocks, the rules, skills and docs of both sides, the layers check, the drop of the plan `status-doing-branch`.
- Decisions: product `merged` after phase 2, the maintenance's before phase 1; a race on the same item refused, on
  other items merged; the request's immutable block speaks of moves of the index (content commits still go to the
  checkout of `custom/`).
- Deviations: the drop `3190a409` was made with `index.py drop --reason --by` in one commit (same end state as
  `caw-work.sh drop`'s two commits; `index.py shape --to dropped` refuses its form); pushed, not rewritten.
- Acceptance criteria:
  - AC-1, AC-2, AC-9: proven in the text of the skills (`draft-prompt`, `new-request`, their layers), reviewed in
    step2 and step4; no run exercises a skill.
  - AC-3: proven (step2 product, step3 maintenance tests).
  - AC-4: proven (step1 `test_in_progress_*`).
  - AC-5: proven (step1 merge driver, step2 `merged`, step3 `index_merge_resolve`).
  - AC-6: proven (step2 and step3 `open --new`).
  - AC-7: proven (step3 drop, archive, repair in a work clone; in the product they reach `developer` of `custom/` at
    once, by BR-4).
  - AC-8: proven (step2 `test-git-flow.sh` promote and production).
- Checks: `execute-before-commit.sh` with the base `origin/developer` named the tests of the changed modules: the 51
  runs of the tests the branch added or changed (`test-caw-work.sh`, `test-aiwp-cmds.sh`, `test-index.sh`,
  `test_index.py`, `test-git-flow.sh`, `test-docker-fix.sh`, `test-caw-layers.sh`, `test-caw-guard.sh`), recorded at
  level 3 on `632ac398`: all passed. The validations of phase 1 run after this block.
- Warnings: none in the steps.
- Left: the translations of the changed `docs/` and `workspace/docs/` pages, at `/caw-promote qa`.
