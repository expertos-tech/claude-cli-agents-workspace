# The flows leave no wrong answer without a way back, so nobody has to release them

**Session:** rq-destravar-flow | rq-flow-sem-becos

This prompt is a development environment; our only concern is the security of the data.

## Requested

The owner, from real sessions of an installed workspace (names replaced by invented ones):

> We developed flow.sh to force deterministic tests, and only the ones needed, but this block is holding the requests.
> We already corrected some. Analyse the logs of the installed workspace in depth and see where `flow.sh free` was
> needed. Yesterday and today, in two simple flows, the release was asked for twice. Say what has to be done before
> changing anything.
>
> (After the analysis:) Go on. If needed, copy the code of the installed workspace (without its remote); what matters
> now is to simulate real situations and make the final adjustments of the flow.
>
> (During the work, a report:) The second run of the errors put in the code, in the same clone, fails with "Permission
> denied": the copies of the core's files are only read. The flow took it for a failed test and asked to correct the
> project. Remove the target before the copy; and, when the preparation of the flow itself fails, say so.

Target: product (the component `execution-flow`; the maintenance follows the procedure by hand and runs no flow). Rules
specific to the maintenance: none.

## What the real sessions showed

Each one is a dead end or a refusal of the component `components/scripts/execution-flow`, flows `request` and `merge`:

1. Two flows, the same cause, both released by the person (one waited 7 hours at night). At `find-runner` the session
   gave how the project runs Node as
   `tool:node => docker run --rm --user "$(id -u):$(id -g)" -v "$PWD/{root}:/w" -w /w node:24`. The program runs a test
   with no shell, so Docker got `$PWD` as written. `runner-valid` accepted the line, `save-runner` kept it, and nothing
   leads back to `find-runner`: the test can never pass, `fix` can only change the code. One of the lines also mounted
   the folder read-only (`:ro`), which no reading of the line finds wrong.
2. `write-stopped`: refused twice because `custom/` had files not committed of other sessions, with the section of the
   step committed and pushed. The proof reads the section on the remote.
3. A list given in one value with one item per line (`--set "proofs=a => b<newline>c => d"`), or separated by a semicolon and a space:
   refused 9 times in 6 sessions (`proofs`, `runner`, `answers`), once up to asking for the release. Only the same name
   given twice makes a list, and the steps do not say so.
4. `bash scripts/test.sh --only audit`, the script of tests of the project, is "neither a test file nor a command that
   only runs tests" at `name-asks`: only names with `test-` or `test_` count.
5. A barred test the others wait for (the install of the dependencies): `prove` answers `barred` by itself, and the proof
   `tests-barred` refuses it because the others, which never started, did not pass. No result of the step is left.

## 1. Objective

A session that follows `/request` or `/merge` and gives a wrong answer has, in the flow itself, a way to correct it:
nobody has to run `flow.sh free` for it. No way back lets a test, a gate or the list be skipped.

## 3. Business rules

The line that says how a project runs (`runner-valid`, both flows):

- BR-1: A runner line is refused when it needs a shell, since the program runs it with none:
  - outside quotes: `|`, `&`, `;`, `<`, `>`; `~/` at the start of a word; a `NAME=value` before the command;
  - outside single quotes: `$NAME`, `${`, `$(` and a backtick;
  - quotes that do not close.

  The refusal quotes the part it found and says how to write it: `./{root}` for the folder, the script of the project,
  `env NAME=value` before the command. The patterns and these texts live in `config.json`, never in the code.
- BR-2: What only looks like it stays accepted: anything in the argument of `bash -c` or `sh -c`, anything in single
  quotes, an operator in double quotes, a quoted pattern that ends in `$`, and the program's own places (`{root}`,
  `{path}`, `{inside}`, `{name}`).

A saved line that is wrong (`runner-wrong`, both flows):

- BR-3: The step `fix` has the result `runner-wrong`: the failure is of the line that says how the project runs its
  tests or its tools, not of the code. It is refused, saying so, when no failed test was made by a saved line, of a
  folder or of a tool: `custom/tests-config.json` or what the work learned.
- BR-4: A step of the program then finds which saved line made each failed test, the lint, the build and the install
  included, and leads to `find-runner`, which shows the old line, the failure and the names that need a new line. The
  new line replaces the old one in what the work learned, which wins over `custom/tests-config.json`. The old failures
  are cleared, and the list is made again. Of each failed test it is only the line that made it, by what the last list
  says of the test, never another line that looks like it.
- BR-5: The new line is of the same folder or tool as the old one, with another command: the same line, or one that
  the old line still wins over (`. => ...` over a wrong `web => ...`), is refused, naming what to give.
- BR-6: The step of BR-4 is entered at most 2 times (assumed), then `ask-person`. The count starts again at the step
  `commit` of `/request`, as the one of `fix` does, and with each work of `/merge`.
- BR-7: `runner-wrong` proves nothing by itself: the tests run again by the new line and have to pass. The old line,
  the new one and the failure stay in the history of the flow, and the step asks for them in the last reply.

The record of a step:

- BR-8: The proofs of `write-stopped` look only at the file of the request: no change of it that is not committed, and
  the section of the step on the remote branch. Any other file or commit of `custom/`, of any session, never counts.
  What they ask of the section (its heading, its criteria) does not change.

Lists:

- BR-9: Wherever a step takes lines `<x> => <y>` (`proofs`, `runner`, `answers`, `asked`, `delivered`), one value may
  hold several, one per line or separated by `;` and a space. It is taken as the list
  everywhere, in the proof and in what is kept.
  - A new line starts only where the one before is whole and what follows reads as one. After a semicolon and a space: one word before
    ` => ` (after the name of its clone, with several clones) for `proofs`, `runner` and `answers`; `=> test:`,
    `=> deliver:` or `=> none:` for `asked`; never for `delivered`, whose text is what a command printed.
  - Any other `;` and a space or line break is text of the line it is in:
    `a.yml => none: a sample; nobody reads it` is one line.
  - A value whose first part is not such a line is taken whole, and judged as today.
  - Each line is still judged by the proof of its step: nothing is accepted that would be refused given alone.
- BR-10: Each step that takes such lines says both ways in its text (the same `--set` name once per line, or one value
  with a line each), and a refusal of the form of a line says them too.

What counts as a test:

- BR-11: A script named exactly `test.<extension>`, run by `bash`, `sh`, `python3` or `node`, is a command of tests
  (`hooks.tests` of `config.json`), whatever follows it, as `test-` and `test_` are. It may be asked for at `name-asks`,
  with the other limits of an asked command, and the hook refuses it outside the list. `latest.sh` and
  `contest.py` are none.

A barred test the others wait for:

- BR-12: `tests-barred` accepts a barred test when each other test of the step passed or only waits for a barred one,
  by the `after` of the last list, followed to its end. A test that ran and failed, or that waits for no barred one,
  still refuses it. The barred one may be a step the tests of the step wait for (a build, an install), even when the
  step does not name it. So what `prove` answers as `barred` by itself is accepted, unless a test that waits already ran
  and failed on this same content: the refusal names it, and it is `failed`, or `barred` with its own line.
- BR-13: `ask-barred` shows the person which tests wait for a barred one, found by a step of the program
  (`find-waiting`) whichever step said it is barred. In `/request`, `go-on` leaves those out of
  the list with it, each one said with what it waits for; without this the list would run the barred one again and stop
  at the same place. The merge asks for all of them again, and still has no `go-on`.

Dead ends of the same kind found in the analysis:

- BR-14: In `/request`, after a correction, a failed test that is not in the last list, or whose file is no longer
  there (renamed, removed), leads to `list-tests`, not to `test-failed`, where it could never pass. The list is made
  from the change as always, so nothing not proven is left out. A test file the correction removed is said in the
  final reply.
- BR-17: At the record of a step, the checkout of `custom/` goes to its remote when nothing in the way is open, so the
  file of the request is the one in `doing`; when Git cannot, the step says why. No file of another session is touched.
- BR-18: The errors put in the code (the merge) are prepared again in a clone where a run before left its files, also
  with the core installed only for reading: what is copied from it takes the place of the copy that is there.
- BR-19: A preparation of those errors that fails is a tool that broke, as one that breaks while it runs: it holds no
  work, is said, and the merge still has those files read. Any other failure of the flow's own programs at a test says
  that it is the flow, to be taken to the person, and never asks for a correction of the project.

For all of them:

- BR-15: No protection gets weaker. Nothing runs outside the list; no result added here leads past `test`, `check` or
  `review`; `/merge` still takes no release; only the person allows, leaves out or replaces a test.
- BR-16: The two flows say the same step with the same words, and the documents of the component say the new results.

## 4. Acceptance criteria

Unit tests are of `components/scripts/execution-flow/tests/`, their tables in `cases.json`. A simulation is a run of
`scripts/flow.sh` in the throwaway workspace of `tests/simulation/build-workspace.sh`, with `billing-api` given a
`package.json` and a stand-in for its tool, no Docker and no network.

- AC-1 (BR-1): Unit test (`test_tests.py`, `Runners`): each of these is refused, the refusal quoting the part and how
  to write it: `tool:node => docker run -v "$PWD/{root}:/w" node:24`, `--user "$(id -u)"`, `` `pwd` ``, `${HOME}`,
  `a {path} | b`, `a {path} && b`, `a {path}; b`, `a {path} > x`, `~/bin/a {path}`, `CI=1 a {path}`, `a "{path}`.
- AC-2 (BR-2): Unit test: accepted: `bash -c "cd {root} && npm test -- $0" {path}`, `a '$NAME' {path}`,
  `a --grep "^x$" {path}`, `a --only "x|y" {path}`, `docker run --rm -v ./{root}:/w -w /w node:24`,
  `env CI=1 a {path}`, `bash scripts/node.sh --dir {root}`.
- AC-3 (BR-1): Reading: the patterns and the texts of the refusals are in `config.json`; no pattern in the code.
- AC-4 (BR-3): Unit test (`test_workspace.py`), in both flows: `runner-wrong` is refused with a failed test made by no
  saved line (`python3 -m unittest a.py`), and accepted with one made by a folder line, by a tool line, and with a
  failed lint, build or install of a tool.
- AC-5 (BR-4): Unit test, in both flows: from `fix`, `runner-wrong` leads to `find-runner` with the old line, the
  message and the names; the new line is the one of what the work learned, also when the old one is in
  `custom/tests-config.json`, which does not change; `failures` and `message` are empty, and `list-tests` comes next.
- AC-6 (BR-5): Unit test: refused: the same line; `. => a {path}` with a wrong `web => b {path}`. Accepted:
  `web => a {path}`; a new `tool:node` line for a wrong one.
- AC-7 (BR-6): Unit test (`test_machine.py`): the third `runner-wrong` leads to `ask-person`; after the step `commit`
  of `/request`, and in the next work of `/merge`, the count starts again.
- AC-8 (BR-3 to BR-7): Simulation, `/request` and then `/merge`: a tool line that passes `runner-valid` and is wrong
  (the stand-in fails as a read-only folder does) goes test, `fix`, `runner-wrong`, `find-runner`, test passed, commit;
  no `ask` nor `free` in the runs.
- AC-9 (BR-8): Unit test (`test_workspace.py`, `Pushed`): with the section on the remote, `stop-written` and
  `stop-names-the-open` hold with another file of `custom/` changed, a new file, and a commit of another file not
  pushed; they refuse the file of the request changed and not committed, and the section committed and not pushed.
- AC-10 (BR-8): Simulation: with files of another session not committed in `custom/`, a step of `report-currency` goes
  from `write-stopped` to its record as done, and those files stay as they were.
- AC-11 (BR-9): Unit test, for each of the five names: the same list given as one value by lines, as one value by
  `;` and a space, and as the name repeated is kept the same; `a.yml => none: a sample; nobody reads it` is one line;
  `a.yml => none: x; c.yml => none: y`, with `c.yml` not asked, is refused naming `c.yml`; a line of `delivered` that
  holds ` => ` or `;` and a space in what the command printed stays whole.
- AC-12 (BR-10): Unit test: the text of each step whose `needs` has one of the five names, in both flows, says the two
  ways; so does the refusal of a line with no ` => `.
- AC-13 (BR-11): Unit test (`test_asks.py` and `Hooks` of `test_workspace.py`): `bash scripts/test.sh --only audit`,
  `python3 test.py` and `node scripts/test.mjs` are taken at `name-asks` and refused by the hook outside the list;
  `bash latest.sh` and `python3 contest.py` are not tests; `cat scripts/test.sh` runs; `bash /tmp/test.sh` and
  `bash scripts/test.sh && npm publish` are still refused at `name-asks`.
- AC-14 (BR-12): Unit test (`Barred`): with the install barred, the build waiting for it and a test waiting for the
  build, the proof holds; with one more test failed, or not passed and waiting for nothing barred, it is refused and
  names that test; a barred build that the step does not name, which its test waits for, is accepted.
- AC-15 (BR-13): Unit test: `go-on` with a barred install leaves out it and all that waits for it, each with its
  reason, and `list-tests` answers with the others alone, or `none`; `ask-barred` gets the names of the waiting ones;
  the results of `ask-barred` in `/merge` stay `allowed`, `defect`, `run-again`.
- AC-16 (BR-12, BR-13): Simulation: the stand-in prints a line of a protection at the install; `prove` leads by itself
  to `ask-barred`; `go-on`, and in another run `defect` with `runner-wrong` and a good line, each reach the commit.
- AC-17 (BR-14): Unit test: `find-failed` answers `none` for a failed test out of the last list and for one whose file
  is gone, and `some` for one still there; the list made next has the renamed test.
- AC-18 (BR-15): Unit test (`Flows`): in both flows, each new result leads only to `find-runner`, `list-tests`, `fix`,
  a step of the person or a new step of the program (`find-waiting` leads only to `ask-barred`); no new step authorizes a command or a file; `/merge` keeps
  `release: false`. The tests of the component that exist pass, changed only where a rule here changes them.
- AC-19 (BR-16): Reading: the texts of the steps that both flows have are the same but where the flows differ today;
  `README.md` and the guide of the component say the lists, `runner-wrong`, what waits for a barred test,
  and no longer that a wrong runner only shows in what the test prints.
- AC-20 (BR-17): Simulation: with a file of another session never committed in `custom/` from the start, the section is
  written in `doing`, and that file stays. Unit test: a checkout that cannot follow gives the path in `doing` and why.
- AC-21 (BR-18): Unit test: the preparation runs twice in the same folder with its sources only read.
- AC-22 (BR-19): Unit test: a preparation that cannot write leaves no failed test and is said; an error of the program
  says that the flow failed, one of a test does not.

## 7. Out of scope

Dead ends seen in the same flows and left for a request of their own, each with its recommendation:

- A wrong answer of the work about a test (an asked command, a line of `proofs`): it is only added, never replaced. The
  session can still correct the script it names; no real session was held by it. Recommended: a result `test-wrong`,
  decided by the person, in a request of its own.
- At `write-record` of `/merge`, a field the index refuses (more than 10 keywords) breaks `record` after the work
  entered. Recommended: a request soon, the index asked before.
- A test that hangs: `prove` has no limit of time for each one. Recommended: a request of its own.
- A repository forgotten or wrong in `repos` (`read-request`, `read-file`, `write-draft`): no step opens another clone
  after the first ones. Recommended: a request, since the base and the review of a step change with it.
- `open-clone` refused (a branch or a folder that exists): `ask-person` comes back with the same words. The person's
  answer may already carry others (`answered --set words=<other>`), which no step says. Recommended: with the one
  above.
- A step with nothing to change (done by an earlier one): `implement` accepts `done` only with a change. Recommended: a
  small request, with the person's word.
- A check of change-control that is wrong about a file: `fix` has nothing to correct. Recommended: a pattern in
  `notWrong` of `config.json` for each real case, as today.
- A lint, build or test command of a kind of project that does not fit one project: the person writes its `kinds` in
  `custom/tests-config.json`, with no release.
- A result takes any `--set`, also of a name its step does not ask for, and it takes the place of what the flow kept
  (`passed --set tests=<one>` narrows its own proof). It is a protection to add, not a dead end. Recommended: a request
  soon; the merge still asks for every test.
- In `/merge`, the reason of a survivor (`explained`) stays for the reviewer after a better test replaced it: for the
  work in progress on the errors put in the code, as is any change of those steps but BR-9 for `answers`.

Also out: `/new-request`; the release itself (`flow.sh ask`, `free`), which stays for a flow that is wrong; judging
whether a runner is right before it runs; checking the lines already in `custom/tests-config.json`, which `runner-wrong`
corrects when they fail; the maintenance's skills.

## Files

In `components/scripts/execution-flow/`:

- `flows/request.json`, `flows/merge.json`: the result `runner-wrong`, its step, the texts. In
  `merge.json` another branch changes the steps of the errors: only the text of `survivors` changes there.
- `config.json`: the patterns and the texts of BR-1, `hooks.tests`.
- `execution_flow/test_runners.py`: BR-1, BR-2.
- `execution_flow/tests_of.py`: the saved line of a failed test, the new line over the old one, `proofs`, what waits.
- `execution_flow/request_actions.py`, `execution_flow/merge_actions.py`: the steps and the proofs of both flows.
- `execution_flow/asks.py`: `asked`, `delivered`.
- One place for the lists of BR-9, shared by all of them (`execution_flow/machine.py` has `as_list`).
- `tests/test_tests.py`, `tests/test_workspace.py`, `tests/test_asks.py`, `tests/test_machine.py`, `tests/cases.json`,
  `tests/simulation/build-workspace.sh`.
- `README.md`, and `components/scripts/docs/guide/execution-flow.md`.

## 11. Steps and effort

### step1: the ways back of the flow, and its replay on real situations

Why: the flows are used every day, and each dead end stops a session until the person releases it.
Covers: BR-1 to BR-19, AC-1 to AC-22.

## Execution

**Done:** step1, in `fix/flow-no-dead-ends`. 9044ea60: a runner line that needs a shell is refused with how to write it
(the patterns and texts in `config.json`, `shell`); `fix` has the result `runner-wrong`, proven only when a saved line
of a folder or a tool made a failed test, and the program step `find-wrong-line` (at most 2 visits, reset at `commit`
of `/request` and at each work of `/merge`) names those lines for `find-runner`, whose new line must give another
command and takes the old one's place; `save-runner` clears the failures. A test waiting for a barred one, by the
`after` of the last list, need not pass, is shown to the person, and leaves the list with it at `go-on`. A failed
test out of the last list, or whose files are gone, leads to a new list. The record of a step looks only at the file
of its request (not committed, not pushed), and brings the checkout of the requests to its remote first, naming why
when it cannot. Several lines in one value for `proofs`, `runner`, `answers`, `asked`, `delivered`
(`execution_flow/several.py`); `test.<extension>` is a test command. Found during the work and added (BR-17 to BR-19):
the checkout behind its remote at the record; the second run of the errors put in the code, whose copies of read-only
files refused the copy, now removed first; a preparation that fails is a tool that broke, and an error of the flow's
own program is said as the flow's, never sent to be corrected in the project. 8ec321f7 and 38cdfcac: the request in
the format of the index, its new rules, its step done. 71fb7ae4: both changelogs. 7f26a3ee: the tests of the list run in
a session. 4991d6a0, what the qa of the merge found: each item of the list says the tool that made it, so only the line
that made a failed test needs another; a test that waits for a barred one and already failed on this content is not
excused; the program step `find-waiting` names who waits, whichever step said barred; a fetch that fails and a crash
of the flow's own programs are said; a break inside the text of a line starts no line.

**Decisions:** the owner approved the analysis and its items, target product, and asked for real situations to be
simulated, copying the code of the installed workspace without its remote; then reported the second run of the errors
put in the code, which joined the work. Assumed: 2 visits of `find-wrong-line`; the module of the lists named
`several.py`.

**Acceptance:** AC-1, AC-2, AC-4 to AC-7, AC-9, AC-11 to AC-15, AC-17, AC-18, AC-20 (its unit part) to AC-22 proven by
the unit tests of `test_tests.py` (`Runners`, `Own`, `List`), `test_workspace.py` (`Hooks`, `Flows`, `Correction`,
`Behind`, `WrongLine`, `Barred`, `Pushed`), `test_asks.py` and `test_machine.py`; the test of AC-21 was seen failing
with the code before. AC-8, AC-10, AC-16 and AC-20 by `tests/simulation/dead-ends.py` on a throwaway workspace whose
scripts are only read: `/request` to its commit and `/merge` to the reading of the tests, with no release asked.
AC-3 and AC-19 by reading. Not proven with the real tool: the second run of the errors put in a .NET project
(Stryker), proven by the unit test of the preparation.

**Checks:** the tests named by `execute-before-commit.sh` with the base `origin/developer`, at level 3, all by the
session: `test_tests.py` (`List` whole, `Runners`, `KindsOfProject`, `Config`, `Own`, `Judge`), `test_workspace.py`,
`test_asks.py` (`Words`, `Delivery`) and `test_machine.py`; ruff, shellcheck and the Markdown lint of the changed
files; the validations of the merge on the sha `/caw-merge` judges. The repository of `test_tests.List` is now on a
work branch, so the git facade of a session allows its commits; before, a terminal ran them.

**Left:** out of scope, with recommendations in the request: a test answer that is wrong is only added to; fields the
index refuses at `write-record`; no time limit for a test; a result that overrides kept data. The work on the errors
put in the code changes the same lines of `mutation.py`: a small conflict at the second merge.
