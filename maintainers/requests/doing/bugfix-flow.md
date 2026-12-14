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
