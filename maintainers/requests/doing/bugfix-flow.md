# The bugfix flow: a fix of qa or main published and taken down by the flow, to the end

**Session:** rq-bugfix-flow | rq-fix-descent

This prompt is a development environment; our only concern is the security of the data.

## 1. Objective

A fix of `qa` or `main` runs the same cycle as a request; only its end differs: the destination (`qa` or `main`, not
`developer`), the version and its tags, and the way down through each lower branch, which never changes the upper
one. Today a fix across several repositories stalls and ends outside the flow: the publication stops on a git server
that refuses `--atomic`, and the person aligns `qa` by force push, makes tags by hand and takes the fix down by squash
and a script run in a terminal, leaving a "way down pending" warning that never clears. After this request, one
`/bugfix --merge` typed by the person publishes every repository of the fix, versions it, takes it down to
`developer` and cleans up, with no question in the middle and no command for the person to run.

Design reference: the plan `bugfix-flow` (its items 1.1 to 1.16 and decisions D-1 to D-20). Target: both, with no
rule of the maintenance's own: the maintenance runs the product's flow, and what does not apply to it (there is no
environment here) goes through its Mapping.

## 3. Business rules

### The architecture

- BR-1: No library holds a branch, a place or a remote by name. A fix is the request's cycle with its end taken from
  the flow's table (its types, bases, destinations and version formats, the descent tag's format among them) and its
  places from the entry's profile; an entry for a request and one for a fix differ only in parameters.

### Publishing without atomicity, and two small ones

- BR-2: A push of several refs tries `--atomic`; only when the server refuses atomicity, it pushes the branch first,
  then each tag, each one checked on the remote before the next, so a tag never points at a commit outside its branch.
  A rerun skips a ref already at the right sha and stops, moving nothing, when a ref is at another sha. A server that
  accepts `--atomic` behaves as today.
- BR-3: `git merge-tree` without `--write-tree` is a read for the guard, never judged as a write of a place.
- BR-4: A command the flow gives the person to run in a terminal comes as a file (`bash tmp/<script>.sh`), with no
  `set -e`: it stops at the first error saying what it already changed, and runs again safely. The rule of the
  scripts (`workspace/rules/scripts.md`, which asks `set -euo pipefail`) states this as its one exception, for a
  command handed to the person.

### Versions, tags, warning and CHANGELOG

- BR-5: The version of a fix is the next patch of the version published on the fix's branch, in every repository of
  the fix, in the format the repository uses; one per `/bugfix --merge`, whatever the number of commits. `main`
  `v1.4.6` gives `v1.4.7`; `qa` `v1.4.2-rc.4` gives `v1.4.3-rc.1`. A version a final tag used passes to the next one;
  a candidate of `qa` never blocks the patch of `main`. The message of a fix's final tag says which version it
  patches (`v1.4.7`: a patch of `v1.4.6`).
- BR-6: A lower branch changes number in the way down only when it holds the version the fix took:

  | Lower branch | Is at | The fix took | Becomes |
  | --- | --- | --- | --- |
  | `qa` | `v1.4.7-rc.3` | `v1.4.7` | `v1.4.8-rc.1` |
  | `qa` | `v1.5.8-rc.6` | `v1.4.7` | `v1.5.8-rc.7` |
  | `qa` | `v1.4.6` (closed cycle, no candidate) | `v1.4.7` | `v1.4.7` (fast-forward, no new tag) |
  | `developer` | top CHANGELOG version `1.4.8` | `v1.4.8-rc.1` | `1.4.9` |
  | `developer` | `Unreleased`, or `1.6.2` | `v1.4.8-rc.1` | unchanged |

  `qa` gets a candidate tag at the merge of the way down (but in a closed cycle), its message saying it includes the
  fix, and the closing board says the homologation restarts on it. `developer` never gets a version tag.
- BR-7: `developer` gets one annotated tag per fix, `down/<the tag the way down carries>` (`down/v1.4.8-rc.1`; here,
  in the maintenance's series, `down/vm1.4.8-rc.1`), in the same push as the merge; its format lives in the flow's
  table.
- BR-8: A way down is done when the upper branch is an ancestor of the lower one, or when the descent tag of the upper
  branch's last version exists; never by comparing content. The "way down pending" warning (the project's state and
  the session title) follows that rule. A way down made outside the flow clears only with that tag, which the flow
  creates in a regularization that checks the content and takes the person's order.
- BR-9: The flow writes the `CHANGELOG.md` of each lower branch; git's text merge never decides that file in a way
  down. The fix's text enters `Fixed` of the branch's top version at that moment (the new candidate in `qa`; the top
  title in `developer`, `Unreleased` or the version being built; in a changelog of groups, `Fixed` of the newest
  group, never a group of its own). The fix's released section (`[1.4.7]`) stays in the lower changelog, in its
  version's place and unchanged. No other entry of a released section moves to the top version, and an equal entry
  already there is not repeated.
- BR-10: The next `/promote main` releases a cycle whose versions a fix took at the cycle's highest version
  (`v1.4.8`), its section naming the candidates it replaces (`Released as v1.4.8: the candidates 1.4.7-rc.1 to
  1.4.7-rc.3.`); the fix's own section stays as it is.
- BR-11: A read command of the flow writes to `.work/` the package that analyzes a way down: the upper and the base
  trees, the fix's diff, the lower branch's diff since the base, and the conflicts `git merge-tree` lists; the
  migration guide of `2026-12-10-bugfix-migration` uses it, and a profile with no shell reads it.

### The fix, from opening to close

- BR-12: Every repository of a fix has the same branch name; a repository joins an open fix by the `open` that
  exists, on its work, with no new command. The fix is published in all of them or in none: a stop in the middle is
  completed by running `/bugfix --merge` again, which skips what is already right (BR-2).
- BR-13: A fix changes nothing around it while it happens: no tag, version or warning before `/bugfix --merge`, not
  even of an artifact. At that order it merges with what its destination holds then.
- BR-14: `/bugfix --merge`, typed by the person as `/merge` is, runs to the end with no question in the middle: the
  tests of the difference, one review of all the fix's clones together before any push (a BLOCKER stops it before any
  push), the warnings board, the push to the origin, the version tag in every repository, the flow's way-down branch
  (`fix-qa-<sha>/<slug>`, `fix-main-<sha>/<slug>`, named as today), the merge into each lower branch down to
  `developer`, and the descent tag on `developer`.
- BR-15: A way down has no review: only the build and the unit tests of what changed, also when a conflict was
  adapted. It never changes the upper branch: `qa` and `main` stay as published.
- BR-16: After the last way down the flow checks every clone of the fix and of each way down: nothing uncommitted,
  nothing not pushed. Only then it removes the work branches, local (the clones of the work and of each way down) and
  remote (the fix's branch and the way-down branches); only the tags and the permanent branches stay. Anything not on
  the remote: nothing is removed, and the closing board names what and where.
- BR-17: Publishing the application in an environment stays the person's, outside the flow: the flow never publishes
  it, knows no provider, compares no environment with a branch and asks nothing about it.

## 4. Acceptance criteria

- AC-1: Given a remote that does not advertise atomic push, when a fix is published with its tag, then the branch
  arrives first and the tag after it, each checked on the remote; given a stop after the branch, the rerun pushes only
  the tag; given the tag already on the remote at another sha, the rerun stops with nothing moved.
- AC-2: Given a remote that accepts `--atomic`, when the same fix is published, then one atomic push carries the
  branch and its tags, as today.
- AC-3: Given a session at the root of a repository, when it runs `git merge-tree <a> <b>`, then the guard lets it
  run as a read; with `--write-tree`, the guard judges it as today.
- AC-4: Given a command the flow hands to the person that fails at its second change, when the file is run again,
  then it completes without repeating the first change, and the first run said what it had changed.
- AC-5: Given `main` at `v1.4.6` and `qa` at `v1.4.7-rc.3`, when a fix of `main` is published and taken down, then
  `main` gets `v1.4.7`, `qa` gets `v1.4.8-rc.1` with a message naming the fix, and `developer` gets only
  `down/v1.4.8-rc.1`; each other row of BR-6 gives the value its table says.
- AC-6: Given `qa` at `v1.4.2-rc.4`, when a fix of `qa` is published, then every repository of the fix gets
  `v1.4.3-rc.1`.
- AC-7: Given the fix's version published in `qa` and a `developer` with an `Unreleased` of its own (the real case,
  reproduced first), when the way down runs, then the fix's text is in `Fixed` of the top version once, the fix's
  released section is unchanged in its place, and no other entry of a released section appears in `Unreleased`;
  given a changelog of groups, the text is in `Fixed` of the newest group.
- AC-8: Given a way down made by the flow, then the "way down pending" warning is gone from the project's state and
  the session title; given one made by squash outside the flow, the warning stays until the regularization, on the
  person's order, creates the descent tag.
- AC-9: Given a cycle whose versions a fix took, when `/promote main` runs, then it releases at the cycle's highest
  version and its section names the candidates it replaces.
- AC-10: Given a way down with a conflict, when the analysis command runs, then `.work/` holds the two trees, the two
  diffs and the conflict list, and nothing else changed.
- AC-11: Given a fix of `qa` in two repositories, the second joined later to the open work, when the push of the
  second fails, then a new `/bugfix --merge` completes it without pushing the first again, and no tag points outside
  its branch.
- AC-12: Given a BLOCKER in the review of a fix, when `/bugfix --merge` runs, then nothing is pushed in any
  repository.
- AC-13: Given a way down with a conflict the flow adapted, then no review runs and the build and unit tests of what
  changed run.
- AC-14: Given every clone of a finished fix clean and pushed, when the close runs, then the work clones and the fix
  and way-down branches are gone locally and on the remote and every tag remains; given a commit not pushed in a
  way-down clone, nothing is removed and the board names it.
- AC-15: Given a fix open and not yet ordered, then no tag, version or "way down pending" warning appears in any
  repository, project state or session title.

## 7. Out of scope

- The tests and the merge of several clones of a local stack (plan items 1.13 to 1.15): a plan of their own.
- Publishing the application in an environment (items 1.2 and 1.3): manual (BR-17).
- One `/merge` for several ready works, and testing only the difference: built elsewhere, used here (Assumed
  decisions).

## Depends on

- `multi-step-requests`: this request runs as a request with several steps, each from the current `developer`, the
  whole entering `developer` after its last step.
- `2026-12-10-bugfix-migration`: the record of each correction and the migration guide that BR-11 and the adapted
  way down (BR-15) use.

## 11. Steps and effort

### step1: the test rules: execute-before-commit in the bugfix flow, no whole test as the only proof, the two plans

Why: the owner's decisions of 2026-12-14, taken while this request ran: the fix tests only its difference, as the
request and the merge already do, before the flow below is built on it. Covers: the text of
`workspace/scripts/execute-before-commit.sh` made clear (before any test; before the commit when a change had no
test; a passing test and build committed at once), the same wording wherever the product and the maintenance repeat
it, and the same rule given as a functional specification to the standalone scripts project (`scripts/`,
`change-control`), with BR-2 for its `publication`; `execute-before-commit.sh` applied to every phase of the bugfix
flow (the fix, the gate, the publication, the way down; the product's `bugfix` skill and `/caw-bugfix`), each with
the base that gives its difference; no rule saying a whole test is the only proof (`.claude/rules/git.md` "Proofs",
`tests/proofs.json`), every test open to a partial run on the files the script names, `/promote` unchanged; the
plans `sonar-scan-script` and `flow-test-lab` (both product and maintenance, then the scripts project from a
functional specification). Tests: what `execute-before-commit.sh` names, and the bugfix phases tried in an example
repository, the owner guiding that test.

### step2: publishing without atomicity, merge-tree as a read, the terminal command as a file

Why: they unblock every publication today and change no version. Covers: BR-1, BR-2, BR-3, BR-4, AC-1 to AC-4; for
BR-4 the rule's exception (`workspace/rules/scripts.md`), its library and AC-4's executable proof coming with its
first real caller, the plan `sonar-scan-script` (the owner, 2026-12-14). Tests: what `execute-before-commit.sh`
names.

### step3: the record of the way down: versions, the descent tag, the warning, the CHANGELOG, the analysis package

Why: the fix's end, read from the flow's table, before the flow runs it alone. Covers: BR-5 to BR-11, AC-5 to AC-10.
Tests: what `execute-before-commit.sh` names.

### step4: the fix of several repositories published and taken down by the flow, to the close

Why: the order typed once runs everything after it. Covers: BR-12 to BR-17, AC-11 to AC-15. Tests: what
`execute-before-commit.sh` names.

## Assumed decisions

- Open: plan items 1.8 (the test of a fix) and 1.9 (one `/merge` for several works). Decided: used, not built: a fix
  tests what `workspace/scripts/execute-before-commit.sh` names, as every merge, with no measurement of the old 40
  minutes; one order covers every ready work as `2026-12-13-merge-takes-every-work` delivers. Reason: delivered by
  other work since the plan.
- Open: how the refusal of atomicity is recognized (a gap of the plan). Decided: by git's own message when the server
  does not advertise atomic push, reproduced by a test remote that does not advertise it. Reason: the real server's
  text is unknown; git's is stable.
- Open: the ways down made outside the flow before this change (a gap of the plan). Decided: the regularization of
  BR-8, on the person's order; until then the warning stays. Reason: D-6 of the plan.
- Open: all or none across repositories with remotes of their own. Decided: a stop is completed by the rerun (BR-12).
  Reason: separate remotes have no common atomic push.
- Open: concurrency. Decided: not with `promote-blocker-check`. Reason: both change the checks and scripts of
  `/bugfix`.
- Open: priority. Decided: high, equal to the criticality. Reason: the default.
- Open: acceptance criteria. Decided: AC-1 to AC-15, derived from the BRs and the plan's examples. Reason: the plan
  brings the rules and their cases.

---

## Stopped — step1 — 2026-12-14

- Built: the text of `workspace/scripts/execute-before-commit.sh` (before any test; before the commit of a change no
  test ran on; a passing test and build committed at once), the same wording in `workspace/AGENTS.md`, the `merge`
  and `request` skills, `workspace/rules/models.md` and the root `CLAUDE.md`; the bugfix flow tests its difference in
  each phase: the fix (no base), the gate (`origin/qa` or `origin/main`), the publication (the build of the commit),
  each way-down step (`origin/<lower>`, after the merge is committed), in the product's `bugfix` skill,
  `workspace/rules/quality.md`, `workspace/rules/git.md` and the messages of `aiwp-gate.sh`, `aiwp-cmds.sh`,
  `lib/flow-bugfix.sh` and `lib/flow-down.sh`; in the maintenance, `tests/lib/flow.sh` (`fix_tests`, the plan of a fix
  and of a way down is the validations), `tests/check.sh` (a fix branch is a work branch: area proofs only with
  `--proofs`), `/caw-bugfix`, `process.md`, `git.md`, `docs/maintenance.md`, `docs/releases.md`; a partial run counts
  as proof (every proof of a test script in `tests/proofs.json` accepts more words, refusing only `--allow-suites`,
  `--proof` and `--jobs`; the test installation and the product gate are no test with parts; `git.md` "Proofs"); the
  adapted step of the cycle close of `/caw-promote main` keeps the validations and the proofs of its areas
  (`down_plan_areas`); the plans
  `sonar-scan-script` and `flow-test-lab` in `maintainers/plans/planning/`, recorded in the index.
- Commits: on `feat/bugfix-flow`: `13ad1f6` chore(requests): steps of bugfix-flow; `e2549c8` docs(ai):
  execute-before-commit before every test and commit, a partial run counts as proof; `aa8b61a` docs(plans):
  sonar-scan-script and flow-test-lab; `6c5eb1e` docs(skills): the bugfix flow tests what execute-before-commit names
  in each phase; `36668ee` feat(tests): a fix and a way down proven by the tests of the difference, never a whole area
  proof; `b6314bb` docs(maintenance): /caw-bugfix tests what execute-before-commit names; `a5cad07` fix(tests): a clean way down
  of a fix names its tests, the gate's at level 3, the guard tests run in part (the step's qa); `52f07a4` fix(tests): the cycle close of a production keeps its area proofs; every test proof
  counts a partial run (the step's review).
- Decisions: the owner's of 2026-12-14, in the conversation of this step: the old steps 1-3 became step2-4 and this
  step came first; Sonar stays optional and outside the merge, its parametrizable script a plan of its own
  (`sonar-scan-script`), the last step before the merge when asked; no whole test is ever the only proof, each stage
  has its own rules; the git flow is tested in one lab, step by step, reset on error, commit and push on success, the
  next step from that commit (`flow-test-lab`, which also changes `/promote`; `/promote` unchanged here, its cycle close included); BR-4's
  exception is written in step2, its library and AC-4's executable proof come with its first real caller, the plan
  `sonar-scan-script`; the
  standalone scripts project gets each change as a functional specification, made by an agent that reads only
  `scripts/`.
- Pending: the standalone scripts project's branch `feat/change-timing-and-push-fallback` (`fc48af0`, `9459a01`:
  change-control's text, publication one ref at a time when the remote refuses atomicity) is not merged nor pushed,
  by that project's own flow; its `publication status` does not show a publication stopped halfway. The new
  assertions of `tests/flow-lab.sh` run only in a lab a rehearsal opened: not run in this step. The tests `execute-before-commit.sh` names for a fix and
  for each step of its way down are printed for the session and run through the record, but the publication checks
  only the plan of validations: nothing refuses a publication whose tests were not run, where the product's gate
  requires `--test`. Plan item 1.13 (sibling clones): the publication builds in
  `.work/release-tests/<repo>/`, where `../commons` does not exist, so a repository that requires a sibling is
  published `--untested`.
- Warnings: none.
- Review: the qa (claude-opus-5-5, high): no BLOCKER, four FIX applied in `a5cad07`; the reviewer (claude-opus-5-5,
  medium) on `97fd7f3..a5cad07`: REJECTED for the cycle close of `/caw-promote main` losing its area proofs, with
  three WARNING and three FIX, all applied in `52f07a4`; the return review on `a5cad07..52f07a4`: APPROVED.
- Tests: through `bash tests/caw-work.sh run 2026-12-13-bugfix-flow --level 1 -- ...`: `tests/test-proofs.py
  RealMap`; `test-execute-before-commit.sh`; `test-aiwp-gate.sh --only test_gate_needs_tests_unless_docs_only`;
  `test-git-flow.sh --group bugfix --only` three way-down scenarios; `test-check.sh --only` two; `test-caw-work.sh
  --only` eight (after the qa's fixes: `test_bugfix_qa`, `test_bugfix_main_and_its_way_down`,
  `test_migration_fix_of_qa_mixed_way_down`, `test_promote_main_and_the_cycle_close`, `test_down_stops_on_a_conflict`);
  `tests/test-proofs.py` whole; lint of the changed files: all passed. The bugfix phases in an example installation, the owner
  running it in a terminal: `tmp/test-install/20261214-020105/bugfix-lab.sh` (git-ignored), two Go repositories,
  `commons` and `telemetry-relay` requiring it, local bare remotes, return points `refs/lab/<step>`: a fix of `qa` in
  one repository, in two (one joining the open work later), a way down with a conflict adapted, a fix of `main` with
  `qa` holding a candidate (conflict on `qa`), a failing gate reset and run again: every step passed, the script
  naming only the difference in each phase.
- Next step must know: the lab stays in the clone's `tmp/test-install/20261214-020105/` with its points `seed`,
  `s1`..`s5` (`bugfix-lab.sh --from <step>`, `--status`); step4 tests the single `/bugfix --merge` of several
  repositories there. The lab runs only in a terminal: the session's git facade refuses the tags.

## Stopped — step2 — 2026-12-14

- Built: BR-2 in the product's push (`workspace/scripts/lib/flow-commit.sh` `push_refs`): one atomic push first; only
  when git says the remote does not support `--atomic` (read in the C locale), `push_refs_one_by_one` pushes the
  branches (and any ref not a tag) first, in their order, then each tag, each checked on the remote (`ls-remote`)
  before the next; before anything moves it reads each ref on the remote: one already at its object is skipped, a tag
  at another object or a branch that is not an ancestor of its commit stops it with nothing moved. Return 0, 1
  (nothing moved), 3 (stopped halfway: what is on the remote named, the same command again pushes the rest). The old
  "impediment" is gone: `flow_push_or_pr` returns 6 for a stop halfway and prints the notes of a push that passed;
  the promotions, the production, the cycle close, the fix, the gate's way down and the maintenance's publication
  (`tests/lib/flow.sh`, which calls the product's `push_refs`) say "the same command again pushes the rest", and two
  reruns were made true: `promote main` of a `custom/` target pushes `developer` before `main`, and the maintenance's
  `promote qa` takes `developer` already at the version commit as a publication stopped halfway. BR-3: `git_reads` of
  `guard-bash.py` takes `git merge-tree` as a read unless `--write-tree` (the root guard reads the same function).
  BR-4: the exception written in `workspace/rules/scripts.md` and pointed at by `.claude/rules/scripts.md`; its
  library and AC-4's executable proof come with `sonar-scan-script` (the owner, 2026-12-14). BR-1: the new code names
  no branch or place.
- Commits: on `feat/bugfix-flow`: `0579f19` fix(scripts): read git merge-tree without --write-tree as a read;
  `c792141` feat(scripts): push one ref at a time when the remote has no atomic push; `63ee868` docs(ai): hand the
  person a terminal command as a file with no set -e; `601ddc0` test(scripts): prove the stop on a diverged branch
  after a good one (the step's qa); `f25a8dd` fix(scripts): resume a promotion stopped halfway one ref at a time (the
  step's review).
- Decisions: the review's W-1 (the new push names the remote `origin`, BR-1) decided by the developer as no warning:
  every library of the flow names `origin` and the flow's table holds no remote yet, so the remote enters by parameter
  (the entry's profile or the table) with the rest of the flow's `origin` in step4, where the fix's cycle is read from
  the table; the owner may overturn it.
- Pending: for step4, BR-1's remote (above) and the rerun of a whole `/bugfix --merge` of several repositories after a
  stop halfway (BR-12); a promotion's rerun recomputes its refs from the remote (`promote qa` of a project sends only
  `qa` and the tag once `developer` is there), so its "skip" is the flow's own. The cycle close stopped halfway
  (`qa` pushed, `developer` not) reads the remote again and should send only `developer`: not proven by a test. The
  "no atomic push" line names the maintenance's root by its absolute path (`flow_shown`; the terminal only, never
  committed), as the old impediment did.
- Warnings: none.
- Review: the qa (claude-opus-5-5, high): APPROVED, no finding; a weak proof (a diverged branch after a good one)
  strengthened in `601ddc0`. The reviewer (claude-opus-5-5, high) on `1d110cb..601ddc0`: APPROVED_WITH_WARNINGS, W-1
  (decided above), two FIX applied in `f25a8dd`; no BLOCKER, so no return review.
- Tests: through `bash tests/caw-work.sh run 2026-12-13-bugfix-flow --level 1 -- ...`, all passed:
  `test_guard_bash.GitTests.test_merge_tree_reads_unless_it_writes_a_tree`; `test-caw-guard.sh --only
  test_bash_at_the_root`; `test-git-flow.sh` bugfix `test_bugfix_push_refs_one_by_one_stops_before_moving`,
  `test_bugfix_no_atomic_push_one_ref_at_a_time`, `test_bugfix_protected_main_and_qa_go_through_pull_requests`;
  promote `test_promote_qa_no_atomic_push_one_ref_at_a_time`; production `test_production_resumes_after_each_step`,
  `test_production_protected_main_goes_through_a_pull_request`; custom
  `test_custom_promote_main_no_atomic_push_resumes_halfway`,
  `test_custom_promote_main_a_poc_resumes_after_a_refused_push`; `test-caw-work.sh --only
  test_publish_is_atomic_or_nothing`; shellcheck, ruff and markdownlint of the changed files.
- Next step must know: step3 (versions, descent tag, warning, CHANGELOG, analysis package) builds on this push; a
  publication on a remote with no atomic push is no longer all or nothing, and a stop halfway is completed by the
  same command.
