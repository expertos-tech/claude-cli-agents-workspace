# A test runs as its project says: the flows never run it on the host by a guess that cannot be corrected

**Session:** rq-comando-teste-projeto | rq-testes-na-imagem

This prompt is a development environment; our only concern is the security of the data.

## Requested

A report of a real `/merge` of an installed workspace (names replaced by invented ones), which the owner asked to turn
into a request:

> `/merge`: the Python tests ran on the host, and the flow does not take a correction of the command. The step `test`
> listed two tests with the host's Python (`python3 -m pytest tools/img/tests/test_export.py`: `No module named
> pytest`; `python3 img/hazards/tests/test_hazards.py`: `No module named 'numpy'`). The project runs them in its own
> Docker image, `bash tools/img/in-image.sh python -m pytest <file>`: the failure was of the environment, not of the
> code. Running them in the image was refused by the hook; `runner-wrong` was refused ("no test that failed was made by
> a line that says how the project runs its tests or tools: it is the code"); the person chose, at `need-person`, to run
> them in the image, and the flow went back to `fix` with no result that applied it. The way around was installing
> numpy and pytest on the host, with other versions than the image's. Done when a test that only runs in the image of
> its project passes through `/merge` on a machine with neither numpy nor pytest, with nothing installed on the host.
> Also seen: a changed test file (a `.gd` of a game) left out of the list, which entered with no run; and `close`
> failing on files of another user in a folder of the clone (`infra/.terraform`), removed by the person with sudo.

Target: both (the components `execution-flow` and `change-control`, which the product's flows run, and `workbranch`,
whose `close` the maintenance runs too). Rules specific to the maintenance: none.

Read in the code of `v0.50.0-rc.1` and reproduced on a throwaway repository: a runner line of the project
(`runners` of `custom/tests-config.json`, "<folder> => <command>") is read only for a file `change-control` has no
command for. A Python, shell or Go test always gets the command `change-control` guesses, whatever line the project
gives for its folder; and the proof of `runner-wrong` takes only a test made by a line, so a guessed command can never
be corrected. A test file of a kind `change-control` does not know as code (`.gd`) is no test to it, and the list says
nothing of it.

## 1. Objective

A test runs the way its project says, and a wrong command is always correctable in the flow itself: a project whose
tests run only in its own image goes from `/request` through `/merge` with nothing installed on the host and nobody
asked for more than the command, once.

## 3. Business rules

- BR-1: A runner line of the project wins over the command the flows would guess for every test file of its folder,
  whatever its kind (Python, shell, Go or any other); the nearest folder wins, as today. A file no line holds keeps
  today's command.
- BR-2: At `fix`, `runner-wrong` is also taken when a failed test ran by a command the flows guessed: the step that
  follows asks for a runner line of the test's folder, in place of the guess; once kept, it is the project's line of
  BR-1, kept where the work keeps what it learned. The same limits as today: the new line needs no shell, the same
  command is refused, the tests run again and have to pass.
- BR-3: A failure whose output says a module, a package or a program is missing (`No module named`, `ModuleNotFoundError`,
  `command not found`, the hints `config.json` already keeps for Node) is named in the failure as possibly of the
  environment, pointing to `runner-wrong` and to the command of the project, before any change of the code. The
  patterns live in `config.json`. It only says so: the failure still counts, and no test is skipped for it.
- BR-4: The answer of the person at `ask-person` is applied: a command they give for a test is taken as the runner line
  of BR-2, with no other step for it.
- BR-5: Every test file the work changed is in the list: a file named as a test (the names and folders of tests the
  flows already know) that no command runs asks for its runner line (`no-runner`), as a file of an unknown kind does
  today; it never leaves the list silently. A fixture or data file in a test folder is no test file.
- BR-6: `close` of a work whose folder holds files it cannot delete (another owner, no permission) names each top
  folder left, with its owner, and the command the person can run for them, and says that nothing else was kept. What
  it could delete is deleted; the branch and the record are handled as today.

## 4. Acceptance criteria

- AC-1: Given a Python test under a folder with the runner line `<folder> => bash tools/img/in-image.sh python -m pytest
  {path}`, when the list is made, then it runs by that line, never by `python3`.
- AC-2: Given a failed test that ran by a guessed command, when the session ends `fix` with `runner-wrong` and gives a
  runner line of its folder, then it is taken, kept for the project, and the test runs again by it.
- AC-3: Given a failure that prints `No module named 'numpy'`, when the flow gives it to `fix`, then the message names a
  possible failure of the environment and `runner-wrong`, and the test still counts as failed.
- AC-4: Given `ask-person` after a failed test, when the person answers with a command for that test, then the flow
  keeps it as the runner line and the tests run again, with no return to the same `fix`.
- AC-5: Given a changed `.gd` test file and no command known for it, when the list is made, then it is named for a
  runner line and the list does not pass without it.
- AC-6: Given a work folder with a folder owned by another user, when `close` runs, then it removes the rest, names that
  folder, its owner and the command to remove it, and ends with a non-zero exit.

## 7. Out of scope

- A state of the flow for waiting on the person: a step of the person already ends the turn.
- The text of a question that only names a test: no longer refused as a test since `v0.50.0-rc.1`.
- Deleting files of another user: `close` only says which and how.

## 11. Steps and effort

### step1: the command of the project wins, and a wrong one is always correctable

Why: the report's main failure, one chain of the list and of `fix`. Covers: BR-1, BR-2, BR-3, BR-4, AC-1, AC-2, AC-3,
AC-4.

### step2: every changed test file is in the list

Why: a test that entered with no run; its own part of the list. Covers: BR-5, AC-5.

### step3: close says what it could not delete

Why: another component, `workbranch`. Covers: BR-6, AC-6.

## Assumed decisions

- Open: where the command of a folder is declared. Decided: the runner lines that already exist (`runners`), read for
  every kind. Reason: the projects already write them, and the report asks for a line per folder.
- Open: what a missing module does. Decided: it is named, never skipped or reclassified. Reason: a test that cannot run
  proves nothing.
- Open: what a test file is. Decided: the names and folders of tests the flows already know, fixtures and data left out.
  Reason: the `.gd` of the report fits them.
- Open: acceptance criteria. Decided: AC-1 to AC-6, derived from the rules. Reason: the report brings the rules and one
  "done when".

---

## Stopped — step1 — 2027-01-01

Built: the report of change-control has `test_files` (each test file chosen, its command and its reasons);
`flow-tests.py` applies the runner line by the file (`of_the_project`, `command_for`), never by reading the guessed
command; `tests_of.same_way` judges a line given after a failure, at `find-runner` and at `ask-person` (result `runner`,
proof `runner-answered`); the signs of the environment are `tests.hints` of `execution-flow/config.json`.

Criteria:

- AC-1: proven, `test_the_line_of_the_project_wins_over_the_guess`, `test_each_file_of_a_guess_runs_by_its_line` and
  `test_a_test_with_any_name_runs_by_its_line` of `test_tests.List`.
- AC-2, AC-3 and AC-4: proven, `test_tests.List.test_a_test_that_runs_only_in_its_image` (from `No module named` to the
  pass by the line, in both flows) and `test_workspace.WrongLine`.

Commits: 7066f1db, 7bd215a7, 6f283fbe and 5836dc6b, in `fix/tests-run-as-the-project-says`.

Decisions: after a failure, a line given has to change how at least one failed test runs; the others may have failed
for the code, and are left (the README of execution-flow).

Pending: `change-control/test-change-control.sh` did not run. In a Claude session the git guard refuses its fixture (a
commit on `master`, `git update-ref --stdin` of repo-marks). In its place, the reports of the old and the new code were
compared on 40 real commits: the same but for `test_files`.

Review: the qa found one BLOCKER and the reviewer three, all corrected; then APPROVED, with no warning.

Tests: `bash components/scripts/execution-flow/test-execution-flow.sh --tmp <folder> <module>.<Class>.<test>`.

Next step must know: the list is made in `choose()` of `flow-tests.py`; `change_control.selection.test_files()` gives
only the kinds of `CODE_KINDS`, so a `.gd` is no test to it, and `selection.material()` takes it out of `changed` in
silence.

## Stopped — step2 — 2027-01-01

Built: `unlisted()` of `flow-tests.py` adds to the list each changed, not deleted test file that no test of the list
runs. It runs by the line of its folder or by its project; with neither, it is in `no_runner` and the list does not
pass. What a test file is: `selection.is_test_file` and the lists `files`, `onlyInFolders` and `notTests` of
`execution-flow/config.json`, with the kind change-control gives and `tests_config.never_a_test`.

Criteria:

- AC-5: proven, `test_tests.List.test_every_changed_test_file_is_in_the_list` and
  `test_a_test_file_is_asked_for_its_runner_only_when_nothing_runs_it`.

Commits: 509510e0, ee77cc58, 9037dd73, a13306fc and 63c23db2, in `fix/tests-run-as-the-project-says`.

Decisions:

- The name makes a test, of a file of code or of an extension change-control does not know; a folder of tests alone
  makes none, and a bare `test.<ext>` needs one (`settings/test.py` is how the tests are set up).
- A file of data is none, whatever its name: a `.sql` is data, so a pgTAP test stays out of the list, as before.
- `find-runner` got no answer "this is no test": AC-5 asks that the list does not pass without the line. A name guessed
  wrong is undone by `none` of the tests config of the project.

Pending: nothing.

Review: the qa found one BLOCKER (a data file a tool keeps beside a test) and the reviewer three in two rounds (project
files, a test in `test/data/`, the settings of the test environment), all corrected; then APPROVED with no warning, and
its last two small fixes were applied after it.

Tests: `bash components/scripts/execution-flow/test-execution-flow.sh --tmp <folder> <module>.<Class>.<test>`.

Next step must know: nothing of this step is used by `workbranch`; step3 changes only `close` there.
