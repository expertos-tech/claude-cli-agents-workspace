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

## Stopped — step3 — 2026-12-14

- Built: the product's records of a fix's end, read from the flow's table. `flow-bugfix.py version` gives the next
  patch of the branch's published version (qa `v1.4.2-rc.4` -> `v1.4.3-rc.1`, a section of its own; main never
  blocked by a qa candidate, a version a final used passes to the next; the final tag's message names the version it
  patches); `down-version` gives what each lower branch becomes (BR-6's rows); `down-changelog --fix --top` puts the
  fix's text in `Fixed` of the lower's top version or newest group, the fix's released section kept in place, nothing
  else moved, no duplicate; `package` writes the way-down analysis package; `git-flow.json` holds the descent tag's
  format (`versions.descent`, `down/<tag>`) and which permanent branch has a version; `git-flow.py way-down` decides a
  way down by ancestry or the descent tag of any series of the upper's last version; `/promote main` names the
  candidates a fix replaced (`Released as ...`). Wired into today's flow: `bugfix publish` tags the patch with its
  message; the way-down merge writes the lower changelog and its new version; `gate --merge` of a way-down branch
  pushes qa's new candidate (`homologation: restarts on <tag>`) and developer's `down/<tag>` in the same push as the
  merge; a step a protected branch took by a squash gets its descent tag on the squash, and the step below keeps it
  instead of making it again; the closing check, `aiwp-project-state.sh`, `session-title.py` and `flow-adopt.py`
  read the descent tag, never the content (`flow_squash_holds` and `flow_squash_of` removed); new
  `bugfix regularize <repo> <upper> <lower>` (on the person's /bugfix order, after checking that merging changes
  nothing) and `bugfix analyze <work>`. The maintenance runs the product's records: `tests/lib/flow.sh` numbers both
  series with `flow-bugfix.py version` (its own `patch_tag` removed), gives qa its candidates and developer
  `down/<vm tag>` on the way down, writes both changelogs with `down-changelog`, writes the package on a conflict,
  passes the replaced candidates to the production, and has `bash tests/caw-work.sh regularize <upper> <lower>`. The
  docs: the product's `bugfix` and `promote` skills, `workspace/rules/git.md`, `workspace/docs/usage.md`, ADR 0006;
  `/caw-bugfix`, `/caw-promote`, `.claude/rules/git.md`, `docs/releases.md`, `docs/maintenance.md`.
- Commits: on `feat/bugfix-flow`: `c765651` feat(scripts): compute the patch version of a fix, its way down and its
  descent tag; `509585b` feat(tests): the maintenance's fix takes the product's patch version, way down and descent
  tag; `479ec8c` feat(scripts): the way down of a fix versions each lower branch and leaves its descent tag;
  `6fc023e` docs(skills): a fix publishes a patch, versions each lower branch and leaves a descent tag; `2f65c61`
  fix(scripts): a way down taken in by a squash leaves its descent tag (the step's qa); `3a8bfd2` fix(scripts): the
  way down below a squashed step keeps the descent tag it already holds (the step's review); `03a8d1c` fix(tests):
  regularize takes the descent tag the product's way-down check names (the return review).
- Decisions: the owner's, 2026-12-14: this step's scope, the records wired into today's step-by-step flow, with the
  maintenance now. The developer's, the owner may overturn: a way down taken in by a squash leaves `down/<tag>` on
  that lower branch too (qa), so nothing compares content after the merge; an empty Unreleased of a changelog of
  groups gets no fix text (no group of its own), the fix staying in its released section, with a note; a lower
  version below the fix's moves above it (a version never goes back); `regularize` makes the descent tag the
  way-down check names; the package uses `git merge-tree --write-tree` (objects only, no ref, index or worktree;
  git 2.38+); the maintenance keeps one difference, a main fix with no vm final on main yet continuing from the
  newest final section of `CHANGELOG.md`, and on a squash tags the product's series too.
- Pending: the real case of BR-9 reproduced only in part: the fix's text never reached developer's Unreleased (fixed);
  released entries reappearing there did not reproduce through the flow, as the plan guessed (a way down made outside
  it). BR-10 and BR-6's developer-title row: unit tests in the product, end to end only in the maintenance. The
  translations of `docs/releases.md` and `docs/maintenance.md` wait for the cycle's translation pass. BR-1's remote
  (`origin`) stays for step4.
- Warnings: none.
- Review: the qa (claude-opus-5-5, high): REJECTED, one BLOCKER (a squashed way down into a protected qa kept "way
  down pending" forever; the closing check compared trees) and four WARNING (docs wording, an untested `<=`, literal
  branch names in `flow-adopt.py`, the session title untested), all fixed in `2f65c61`. The reviewer
  (claude-opus-5-5, high) on `eca6d61..2f65c61`: REJECTED, one BLOCKER (a closed-cycle squash made the step below
  want the same descent tag on another commit) and one FIX (the homologation line of the closing board), fixed in
  `3a8bfd2`. The return reviews: focused (high) on `2f65c61..3a8bfd2` APPROVED with one FIX applied in `03a8d1c`;
  light (medium) on `eca6d61..3a8bfd2` APPROVED.
- Tests: through `bash tests/caw-work.sh run 2026-12-13-bugfix-flow --level 1 -- ...`, all passed: unittest
  `test_flow_bugfix`, `test_flow_version`, `test_flow_production`, `test_git_flow`, `test_flow_adopt`,
  `test_guard_flow`, `test_session_title` and the call sites `test_flow_promote`, `_projects`, `_direct`,
  `_migration`; `test-git-flow.sh --group bugfix --only` each new and changed scenario (patch numbering, a main fix
  giving qa a candidate and developer its descent, the descent tag resumed one ref at a time, a hand squash pending
  until regularized, analyze, a squash merge, a closed-cycle squash, protected main and qa) and the adoption and
  merge scenarios that read the way down; `test-aiwp-project-state.sh --only test_a_way_down_pending_in_the_chain`;
  `test-caw-work.sh --only` each fix, way-down, migration, regularize, squash and production scenario;
  `test-caw-guard.sh --only test_descent_tags`; shellcheck, ruff and markdownlint of the changed files.
- Next step must know: step4 runs the whole fix from one `/bugfix --merge` on these records: the version from
  `flow-bugfix.py version`, each lower branch from `down-version`, the tags pushed by the gate's way-down merge, the
  close checked by `git-flow.py way-down`; the remote (`origin`) still to take by parameter (BR-1); the lab of step1
  (`tmp/test-install/20261214-020105/`, its points `seed`, `s1`..`s5`) predates this step's numbering.

## Stopped — step4 — 2026-12-14

- Built: in the product, the order `/bugfix --merge [<work>]` (the hook `session-title.py` records `merge` and its
  work, never renaming the session; `lib/flow-order.sh` `flow_order_require <root> bugfix merge [<work>]`), required
  by `bugfix publish`, `bugfix down`, the way-down open and the gate's way-down merge; `/bugfix qa|main` only opens
  and works a fix; `regularize` takes any `/bugfix` order. The skill's single sequence after the order: the tests of
  the difference, one `reviewer` (high) of all the fix's clones before any push, the warnings board, the publication
  of every repository (all or none, a rerun completes a stop), every way-down step with no review (a conflict adapted
  included), the close. At `fix done`, `_close-check` (the same `close_losses` as `close`) checks every work of the
  fix, all or none: it passes, the `close: <work>` lines, the footer, then `close` of each; it fails, nothing closed,
  the order not spent, the losses named. A repository joins an open fix by `open`. The product's texts: the hard rule
  of `workspace/rules/security.md`, `review.md`, `git.md`, `quality.md`, `operation-end.md`, `AGENTS.md`, the
  skills `bugfix`, `merge`, `promote`, `normalize-projects`, `docs/usage.md`, ADR 0006, `scripts/README.md`. In the
  maintenance, `/caw-bugfix --merge` recorded through the product's parsing (`tests/caw-order.py`), required by
  `bash tests/caw-work.sh bugfix` and `down`; `down` at fix done checks every work with `close`'s own check
  (`close_losses`), all or none; no review of an adapted way-down step; the texts of `.claude/`, `docs/`,
  `CLAUDE.md`. The request `flow-remote-parameter` in `to-do` takes BR-1's remote.
- Commits: on `feat/bugfix-flow`: `4f5caeab` docs(requests): flow-remote-parameter, the flow's remote by parameter;
  `ae176335` docs(skills): one /bugfix --merge runs a fix to its close, one review before any push, no review in the
  way down (it holds the product's scripts and tests too: the commit of the scripts alone was refused, a word of its
  body read as a path); `d5f22d38` feat(tests): the maintenance's fix takes the merge order, one review before the
  publication and the close all or none; `4bc8e5be` fix(tests): a closed fix leaves no tracking ref of its work
  branches at the root (the step's qa).
- Decisions: the owner's, 2026-12-14, in the conversation of this step: `/bugfix qa|main` opens and works, the
  publication, the way down and the close need `/bugfix --merge` (D-13); the close is the existing unified `close`,
  with a read-only check of every work first, no new command; the scenario of several repositories is two or more;
  BR-1's remote out of the step, into the request `flow-remote-parameter`; W-1 accepted (below). The developer's, the
  owner may overturn: a `/bugfix --merge` naming no work orders any open fix (the skill names the session's one fix
  work); the maintenance's cycle close of `/caw-promote main` is no fix and keeps its review of an adapted step; the
  remote work branches still leave at their own merge (the fix's at the publication, each way-down branch at its
  step), the final check judging the clones.
- Pending: `tests/flow-lab.sh` (the order of a fix in the lab) checked by reading and `bash -n` only: a rehearsal runs
  it. A fix published through a squash-merged pull request (its version commit not in `qa` or `main` by ancestry)
  would fail close's check of the fix clone, in the product and the maintenance alike; no scenario covers it. The
  product's `close_losses` does not fetch, so a stale tracking ref can hide a squashed step there.
- Warnings: W-1 (the qa: AC-12 has no executable proof; only the skill's order of steps puts the review before the
  publication) accepted by the owner: the same guarantee as the review of `/merge`, whose gate records no review.
- Review: the qa (claude-opus-5-5, high): no BLOCKER, W-1, one FIX applied in `4bc8e5be`; mutation of the changed
  Python by hand, 10 of 11 mutants killed, the survivor equivalent. The reviewer (claude-opus-5-5, medium) on
  `ad57061f..4bc8e5be` (the step range): APPROVED, no finding.
- Tests: through `bash tests/caw-work.sh run 2026-12-13-bugfix-flow --level 1 -- ...`, after
  `execute-before-commit.sh`, all passed: `test-git-flow.sh --group bugfix` whole (33) and `--group adoption --only`
  two; `test_session_title`, `test_flow_adopt`; `test-aiwp-gate.sh --only` one; `test-aiwp-cmds.sh --only` the close
  call sites; `test-caw-work.sh --only` the fix, way-down, regularize, migration, protected-branch, cycle-close and
  close scenarios; `test-caw-guard.sh --only test_orders` and three more; `test-caw-session-name.py`; shellcheck, ruff
  and markdownlint of the changed files. One run of `python3 -m unittest tests/test-caw-session-name.py` failed to
  load the file (a hyphen in a module name), classed environment: the same tests passed as a script.
- Next step must know: the request's last step; `/caw-merge` takes it into `developer`. The real use: the owner types
  `/caw-bugfix qa|main` to open, then `/caw-bugfix --merge` to publish and take down.

## Execution

- Four steps of `/caw-request` (2026-12-14), on `feat/bugfix-flow`, each with its qa and reviewer; the request
  entered `developer` by `/caw-merge` after its last step.
- step1, the test rules: `execute-before-commit.sh` before every test and before a commit no test ran on, a passing
  test and build committed at once, the same wording across the product and the maintenance; each phase of the
  bugfix flow tests its difference; no whole test is the only proof, a partial run counts; the plans
  `sonar-scan-script` and `flow-test-lab`. Commits `13ad1f6` to `52f07a4`. Review: the qa, four FIX; the reviewer
  REJECTED (the cycle close of `/caw-promote main` losing its area proofs), fixed in `52f07a4`, the return review
  APPROVED.
- step2, publishing without atomicity (BR-1 to BR-4): `push_refs` tries `--atomic` and, on a server that refuses it,
  pushes the branches first and each tag after them, each checked on the remote, a ref at the right object skipped
  and one at another object stopping it with nothing moved; `git merge-tree` without `--write-tree` is a read for
  the guard; the exception of a command handed to the person as a file in `workspace/rules/scripts.md`. Commits
  `0579f19` to `f25a8dd`. Review: the qa APPROVED; the reviewer APPROVED_WITH_WARNINGS, W-1 (the remote named
  `origin`, BR-1) left for later and then moved to the request `flow-remote-parameter`.
- step3, the record of the way down (BR-5 to BR-11): the patch version of a fix, each lower branch's version, the
  descent tag `down/<tag>` on `developer` in the flow's table, the "way down pending" warning by ancestry or that
  tag, the changelog of each lower branch written by the flow, the analysis package, `bugfix regularize` and
  `bugfix analyze`, and the candidates a fix replaced named by `/promote main`; the maintenance on the product's
  records. Commits `c765651` to `03a8d1c`. Review: the qa REJECTED (a squashed way down pending forever), the
  reviewer REJECTED (a closed-cycle squash), both fixed, the return reviews APPROVED.
- step4, the fix to its close (BR-12 to BR-17): `/bugfix qa|main` opens and works a fix, and one `/bugfix --merge`
  typed by the person runs it to its end: the tests of its difference, one review of all its clones before any push,
  the publication of every repository (a rerun completes a stop), the way down with no review, and at fix done a
  read-only check of every work, all or none, before the `close` of each; `/caw-bugfix --merge` in the maintenance
  through the product's code. Commits `4f5caeab`, `ae176335`, `d5f22d38`, `4bc8e5be`. Review: the qa, no BLOCKER,
  W-1 and one FIX (`4bc8e5be`); the reviewer APPROVED.
- Decisions: the owner's, 2026-12-14: step1 put first and the old steps renumbered; Sonar optional, its script a plan
  of its own; the git flow tested in one lab, step by step; BR-4's library and AC-4's executable proof come with the
  plan `sonar-scan-script`; the scope of step3 (the records wired into the step-by-step flow); in step4,
  `/bugfix --merge` as the only order that publishes (D-13), the close through the existing `close`, the scenario of
  two or more repositories, BR-1's remote moved to the request `flow-remote-parameter`.
- Deviations: BR-1 is met for branches and places, not for the remote (`origin` stays in the flow libraries), by the
  owner's decision; BR-4's library and AC-4's executable proof wait for `sonar-scan-script`.
- Acceptance criteria:
  - AC-1, AC-2: proven (`test_bugfix_no_atomic_push_one_ref_at_a_time`,
    `test_bugfix_push_refs_one_by_one_stops_before_moving`, `test_publish_is_atomic_or_nothing`).
  - AC-3: proven (`test_guard_bash` `test_merge_tree_reads_unless_it_writes_a_tree`).
  - AC-4: pending (no command is handed to the person yet; it comes with `sonar-scan-script`).
  - AC-5, AC-6: proven (`test_bugfix_main_fix_gives_qa_a_new_candidate_and_developer_its_descent`,
    `test_bugfix_qa_fix_numbers_each_repo_from_its_qa`, `test_flow_bugfix`).
  - AC-7: proven in part (`test_flow_bugfix` `down-changelog`); the real case's released entries reappearing did not
    reproduce through the flow.
  - AC-8: proven (`test_bugfix_squash_by_hand_stays_pending_until_regularized`, `test_a_way_down_pending_in_the_chain`).
  - AC-9: proven (`test_promote_main_names_the_candidates_a_fix_replaced`, `test_flow_production`).
  - AC-10: proven (`test_bugfix_analyze_writes_the_way_down_package`).
  - AC-11: proven (`test_bugfix_two_repos_joined_later_complete_on_a_rerun`).
  - AC-12: proven by the order of the skills' steps only (W-1, accepted).
  - AC-13: proven (`test_bugfix_way_down_conflict_is_adapted_in_the_destination`,
    `test_migration_an_adapted_step_merges_with_the_next_fix`).
  - AC-14: proven (`test_bugfix_fix_done_lists_the_works_to_close_all_or_none`, `test_bugfix_main_and_its_way_down`).
  - AC-15: proven (`test_bugfix_qa_fix_numbers_each_repo_from_its_qa`, `test_bugfix_main_and_its_way_down`).
- Checks: `bash workspace/scripts/execute-before-commit.sh <clone> feat/bugfix-flow origin/developer`
  named every changed test module and the call sites of the changed code; each ran by name at level 3 through
  `bash tests/caw-work.sh run 2026-12-13-bugfix-flow --level 3 -- ...` on `d5fba085`: the Python units
  (`test_flow_bugfix`, `test_flow_version`, `test_git_flow`, `test_flow_production`, `test_flow_adopt`,
  `test_guard_flow`, `test_session_title`, `test_guard_bash` merge-tree, `tests/test-proofs.py`,
  `tests/test-caw-session-name.py`), `test-git-flow.sh --group bugfix` and seven changed scenarios of the other
  groups, seven `test-aiwp-cmds.sh` close and open scenarios, four `test-aiwp-gate.sh` and one
  `test-aiwp-project-state.sh` scenario, four `test-caw-guard.sh`, one `test-check.sh` and 24 `test-caw-work.sh`
  scenarios: 58 of 59 passed; `test_bugfix_main_and_its_way_down` failed (the session's git facade refused its
  commit made with the hooks left out), its scenario fixed in `097b0b80` and passed; the merge's qa (no BLOCKER) gave
  one FIX, `2304c482` (the note proved to be the one commit off the remote), and the scenario passed again. The merge's
  review: APPROVED, two FIX (the test rule in a changelog group of its own; this record after the qa's FIX). The
  validations of phase 1: in the closing board of `/caw-merge`.
- Warnings: step2 W-1 (the remote named `origin`) moved to `flow-remote-parameter`; step4 W-1 (AC-12 with no
  executable proof) accepted by the owner: the same guarantee as the review of `/merge`. The merge: none.
- Left: the request `flow-remote-parameter` (the flow's remote by parameter); `tests/flow-lab.sh`'s fix order runs
  only in a rehearsal; a fix published through a squash-merged pull request would fail close's check of the fix
  clone (no scenario).
