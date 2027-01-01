# The flows keep going with no key: refused twice, the work goes on outside the flow and comes back to it

## Requested

The owner, after two days of real use of an installed workspace:

> We created a key flow to authorize flow.sh, but it is holding the process. Let us keep flow.sh: revise the
> instructions to keep the flow mandatory, but without the validation key, without free. The agent has to try to do
> everything through the flow, but the process cannot stop: if something does not pass through the flow, it goes on
> outside and then comes back to the flow. I tested for two days and it did not work. Remember, the goal is always:
> the autonomy of the request, without the human as much as possible, up to the moment of the merge.
>
> Analyse, elaborate, evolve and make this fix.

Target: both (the component `components/scripts/execution-flow`, `workspace/scripts/flow.sh`, the product's settings,
skills and docs). Rules specific to the maintenance: none, since it follows the procedure by hand and runs no flow.

## What holds the work today (read in the code)

The "key" is three layers of the component `execution-flow`:

1. The token of each step, `<run>-<hash>`, valid only while the run is at that step: `Machine._current` refuses an old
   or an invented one (`machine.py`), and every call carries it (`done`, `again`, `test`, `prove`, `copy`, `diff`,
   `run ... commit`). A session that lost its context, or copied the token of the step before, is refused.
2. The refusals: a result the step does not have, lacks what it needs or whose proof denies it (`_accept`); an action
   the step does not authorize (`check`, through `flow-facade.py`); and the PreToolUse hooks (`hooks.py`), which deny a
   write in a clone, a draft or the request, a commit, a test, the commands the program does, and the reading of the
   diff, whenever the step does not authorize them.
3. The way out is only the person's: `flow.sh ask` registers a request, and the person answers it with `flow.sh free`
   in a terminal of their own (`free-flow.py`, `ask-free.py`, `release.py`; the deny rules of `flow.sh free` in
   `workspace/rules/agents/settings.json`). A step of the program that failed twice says
   `STOP ... Only the person goes on from here`. So a wrong answer the flow does not foresee waits for a human, for
   hours (a session waited 7 hours at night, `2026-12-31-flow-no-dead-ends`).

Under a release the flow already does what the owner asks: any result of the step is taken and what would refuse it is
noted, `--goto` leads to any step, a step of the program is done by the session, the hooks have no opinion, and the
notes come back as `OUTSIDE THE FLOW` lines. Only it needs the person and a key.

## What stopped the real runs

51 flows of two days of an installed workspace, read only:

1. `ask-resume`, 23 times, answered `resume` every time: a question with nothing to decide.
2. A raw test denied, about 20 calls, several of them no test at all: a `chmod` of `test-site.sh`, `bash -n` of a
   script, a Python heredoc that edits a file whose text names a test.
3. Reading the log of a failed test, about 14 calls: the flow names `.work/flow/tests/output/<id>.log`, and its hook
   denies every command that names `.work/flow/`.
4. `fix` over its two visits, 6 of the 9 `ask-person` of `/request`: the visits count different failures together, and
   the answer of the person was almost always empty.
5. `--goto` under a release, about 30 times: going back to the list of tests, to the correction or to the commit.

## Direction

Make that behaviour the flow's own, with no person and no key: the flow still refuses the first time, with what to do
(the agent tries the flow first); the same refusal again at the same step lets the work go on outside the flow, noted;
the flow takes the agent back at its next call. `/merge` stays strict: it is the person's moment, and its gate enters
nothing that is not proven.

## Objective

`/request` and `/new-request` go from their start to their closing board with no person and no key: the flow stays
mandatory and is always tried first, a refusal teaches once, the same refusal again at the same step lets the work go
on outside the flow, noted, and the next step is through the flow again. What went outside reaches the person at
`/merge`, which stays the person's moment and stays strict.

## Business rules

- **BR-1 The flow is mandatory.** `/request`, `/merge` and `/new-request` run as flows through `bash scripts/flow.sh`,
  and the agent does each step the flow's way first: by the command the step gives, with what it authorizes.
- **BR-2 No key.** The token stays in every command as the name of its run, and its step part is no longer checked: any
  token of a run (an old one, one with any step part) is taken as the current step of that run. A token of no run acts
  on the session's open flow; with none open, the command says so, runs nothing, and names `start` and `where`.
- **BR-3 The first refusal teaches.** A refusal of a step (a result the step has without what it needs or whose proof
  denies it, an action or a target the step does not authorize, a `--goto`, a hook's denial of the step) says why, what
  the step expects, and that the same again at this step goes on outside the flow.
- **BR-4 The same again goes outside.** The second refusal of the same kind at the same visit of a step is not a
  refusal: the call runs or the result is taken, and the flow notes the step, what was done and what would have refused
  it. A kind is an action with its target, a result, a `--goto`, a write of one place, a command the program does;
  another kind at that step is still refused once first.
- **BR-5 Back to the flow.** Entering a step, by a result or by `--goto`, makes the flow strict again, with no kind
  refused yet; `where` gives the current step at any time. A result the current step does not have is never taken: its
  refusal names `--goto` and the step that has it.
- **BR-6 A step of the program that fails.** It fails once: `again`. It fails again at the same step: the step goes to
  the session, which does it by hand and gives its result with what the step keeps, noted as done by the session; no
  answer says that only the person goes on.
- **BR-7 The hooks.** Every denial of a step follows BR-3 and BR-4: a write in a clone, a draft or the request, a
  command the program does, a raw commit, a raw test, the reading of the change by hand. The first one points to the
  command of the flow, which is the way; the same again has no opinion, is noted, and the permissions and guards of the
  workspace judge the command as they would with no flow.
- **BR-8 The turn goes on.** The Stop hook holds the end of the turn at every step of the AI or of the program not done,
  one gone outside or by hand included, at most `stopsPerStep` times a step; never at a step of the person, at the end,
  or while a task of the session works in the background.
- **BR-9 No release.** `flow.sh free`, `flow.sh ask`, the person's release of a run or of every flow, and everything of
  them (their scripts, their deny rules, the hook's message, the lines of the skills and docs) are removed; a call of
  `free` or `ask` is a usage error that names `where`.
- **BR-10 What never goes outside.** The flow of `/merge` takes no outside path: its refusals stay refusals, and a step
  of its program that fails twice still tells the person, who typed `/merge` and is there. The actions of a merge (the
  gate, the merge, `merged`, the close of the work) never go outside, in any flow, by a command or by a hook. Nor does a
  delivery nobody read back: `delivered` needs its proof every time, and `failed` is the honest result. Nor does a test
  asked for that could not run or brings more than a test, since nobody is asked for what runs there. And no `--goto`
  leads to a step only the person asks for (a work started over, a request dropped, a delivery given up, the networks of
  Docker corrected).
- **BR-11 What went outside is told.** The notes are kept in the run, shown by `where` and at the end as
  `OUTSIDE THE FLOW` lines; the closing board of `/request` has an `Outside:` line with them, and the last reply of
  `/new-request`, which has no board, says them. The record of the work (the step's `## Stopped` section, or the draft) carries them, and `/merge` names them in its closing
  board.
- **BR-12 The protections stay.** The outside path frees only the order of the steps: the deny rules of secret files,
  the files of the flow written only by its program, the message format of a commit by the command of the flow, the
  hooks of a commit (no skipped hook, no secret),
  the guards of projects and shared branches, and the gate of `/merge`, which never enters work with a failing check,
  stay as they are.
- **BR-13 A broken flow.** When the flow itself cannot be read or its program breaks (no refusal of a step), a command
  of the flow runs all the same and says the flow is broken, and the hooks have no opinion, as today; never an action of
  a merge.
- **BR-14 No regression.** Everything else of the flows stays: the steps, their order, the proofs and the steps of the
  program on the first attempt, the steps of the person and their limits of visits, the list of tests, the mutation, the
  index records, the boards. The replays of the dead ends still go on by themselves, with nothing outside.

- **BR-15 Resume with no question.** A request in `doing` is resumed by the program. The person is asked only when they
  asked to start over, or when a flow of another session worked on the same request in the last hours (`config.json`).
- **BR-16 A limit of visits does not call the person.** In `/request`, a step over its limit goes to the session, which
  takes another cause never tried, or goes on with what is missing named as not proven; over the limit of that step too,
  the flow goes on by itself. What is not proven is noted as in BR-11, never passed, and `/merge` asks for it again and
  enters nothing without it.
- **BR-17 A barred test does not call the person.** In `/request`, a test a protection barred is left with no proof, with
  what waits for it, noted; `/merge` asks the person about it, as today.
- **BR-18 The files of the flow are read.** A command that only reads under `.work/flow/` runs; one that may write there
  is denied every time.
- **BR-19 Only a test is a test.** The text of a heredoc given to no shell, the name of a file after `.sh`, and a syntax
  check (`bash -n`) are not a raw test.

## Acceptance criteria

- **AC-1 (BR-2)** A test: `done`, `check` and the facade take the token of the step before, and `<run>-000000000000`,
  at the current step; a token of no run acts on the session's open flow; with no flow open it exits 3, names `start`
  and `where`, and the command does not run.
- **AC-2 (BR-3)** A test: the first `done` of a result whose proof denies it exits 3, the run does not move, and the
  message names what the step expects and says that the same again goes on outside the flow.
- **AC-3 (BR-4)** A test: the same call again moves the run, exit 0, and `where` shows a note with the step, the result
  and the reason of the proof; at that step, another result, an action and a `--goto` are each refused once first.
- **AC-4 (BR-4)** A test of the facade: an action the step does not authorize, and a target not in its list, exit 3 with
  the command not run, then run the second time, noted, with the exit code of the command.
- **AC-5 (BR-5)** A test: after the run enters a new step, a kind that went outside at the step before is refused once
  again; a result the step does not have is refused every time, its message naming `--goto <the step that has it>`.
- **AC-6 (BR-6)** A test: an actions program that fails twice at `open-clone` gives no `STOP` line and no
  `only the person`; the view says by hand with the step's `saves`, `done opened --set clones=...` moves the run, and the
  note says the session did it.
- **AC-7 (BR-7)** A test of the hooks: a write in a clone at a step with no `write-clone`, a raw `git commit` and a raw
  test are each denied once, naming the command of the flow when there is one, then have no opinion, with a note in the
  run; a write in `.work/flow/` and a call of the gate are denied every time.
- **AC-8 (BR-8)** A test: the Stop hook blocks at a step of the AI and at a step of the program gone by hand, at most
  `stopsPerStep` times; none at a step of the person, at the end, or with a task running in the background.
- **AC-9 (BR-9)** `free-flow.py`, `ask-free.py` and the release module are gone; `flow.sh free` and `flow.sh ask` exit 2
  naming `where`; `workspace/rules/agents/settings.json` has no `flow.sh free` rule and keeps `Edit(/.work/flow/**)`
  (`test_flow_command.py` updated); no skill, rule, doc or help of `workspace/` or `components/scripts/` names the
  release, `free` or `ask` of a flow (a search).
- **AC-10 (BR-10)** A test: in a flow with the outside path refused, the same refusal three times exits 3 each time with
  no note, and a step of its program that fails twice still tells the person; in a `/request` flow the facade and the
  hook refuse the gate, the merge, `merged` and the close of the work every time; `flows/merge.json` refuses the outside
  path.
- **AC-11 (BR-11)** A test: a run with notes ends with them as `OUTSIDE THE FLOW` lines, in `where --json` and in the
  `Outside:` line of the closing board of `/request` (`boards.json`); a reading: the steps `write-stopped`,
  `update-draft` and the close of `/merge` ask for them.
- **AC-12 (BR-12)** A test: an outside commit by `flow.sh run <token> commit` with a message out of the format, or with
  `--no-verify`, is still refused; a reading: the deny rules of secret files, the gate and the commit hooks unchanged.
- **AC-13 (BR-13)** A test: with the run file unreadable, the facade runs the command, prints `THE FLOW IS BROKEN` and
  returns the exit of the command; an action of a merge is refused.
- **AC-15 (BR-15)** A test: a request in `doing` goes to its step with no step of the person; with words that ask to start
  over, and with a recent open flow of another session on it, it stops at `ask-resume`.
- **AC-16 (BR-16)** A test: `fix` over its limit goes to a step of the session; `another` goes back to `fix`; `go-on`
  takes the failing tests out of the list, notes them, and reaches the commit; no path of it has a step of the person.
- **AC-17 (BR-17)** A test: `barred` in `/request` reaches the next list of tests with no step of the person, and `/merge`
  still stops at `ask-barred`.
- **AC-18 (BR-18)** A test: `grep`, `cat`, `tail` and `sed -n` of a log under `.work/flow/` run; `rm`, `sed -i`, `tee` and a
  `>` there are denied every time.
- **AC-19 (BR-19)** A test: the three false positives of "What stopped the real runs" have no opinion; `bash <<EOF` with a
  test inside is still a raw test.
- **AC-14 (BR-1, BR-14)** The suites of the component pass, `test_release.py` replaced by the tests of the outside path;
  `tests/simulation/dead-ends.py` goes on in every replay with no note outside; a reading: the three `SKILL.md`,
  `procedure.md`, `workspace/AGENTS.md`, `workspace/docs/usage.md`, `flow.sh --help`, the comment of `setup-claude.sh`,
  the component's README and guide say the flow is tried first and the same refusal again goes outside, with no other
  change of the flows' steps.

## Out of scope

- The other steps of the person: they are decisions (start a request held by its order, tests over 15 minutes, a network
  of Docker, a delivery nothing shows, a criterion not proven at the end of a step, the warnings), not refusals.
- The refusals of the index that are results of a step (a request not eligible, `say-refused`).
- An outside path in `/merge`, and any change of its gate.
- The maintenance: it runs no flow (no side file); no rule of its own.
- The translations of the changed docs (`i18n/`): brought up to date at the promotion, as the maintenance's rule says.
- A hostile caller: the flow guards against mistakes; whoever can read `.work/flow/` could always read a token.
- The hooks read command lines: a file changed by a shell command is still not seen (README "Not met yet").

## Assumed decisions

- **AD-1** The token keeps its shape and only loses its check (over removing tokens from every command): every command,
  skill and test keeps its form. Trade-off: a string that looks like a key and is none, which the README says.
- **AD-2** The count is per kind and per visit of a step (over opening the whole step, or the whole run as the release
  did): the closest reading of "tries everything through the flow". Trade-off: a step blocked on two kinds costs two
  tries each. The number of refusals before outside (2) is a value of `config.json`, not of the code.
- **AD-3** A raw commit and a raw test go outside too, the second time (over denying them forever, as the first draft of
  these rules had): a denial with no end is the dead end the owner asked to remove, and the raw test was the most
  frequent one. The guards of the workspace still judge them, and the hooks of the clone still run on a commit.
- **AD-4** `/merge` stays strict, as the draft proposed (over an outside path for its steps before the gate): the person
  is there, and a merge writes shared branches.
- **AD-5** The notes live in the run, are told in the board and the record, and are never a warning of the board (over
  a warning): a warning would ask the person in the middle of the request; the person reads them at `/merge`.
- **AD-6** `free` and `ask` go entirely, the 24-hour release of every flow and the deny rules of `flow.sh free`
  included: rules of a command that no longer exists protect nothing, and `Edit(/.work/flow/**)` stays. This touches the
  product's deny rules (mandatory core, `.claude/rules/product.md`): the owner's words ask it, and the review at the
  merge reads it.
- **AD-7** A flow that cannot be read lets its commands run (over refusing them): the process never stops on the flow's
  own failure; an action of a merge still never runs.
- **AD-8** A token of no run falls back to the session's open flow (over refusing it): a session that lost its token
  still goes on.
- **AD-9** `fix` over its limit no longer stops for the person in `/request` (over the third choice of the circuit breaker
  of `workspace/rules/models.md`, "Blocking"): the owner wants no human up to the merge, and the gate refuses what
  fails. The rule is updated with it.

## Execution

Done in one stage by `/caw-request`, as a loose request born in `doing` on `fix/flow-without-key`.

- `a4db54fb` the component: `outside.py` in place of the release (`ask-free.py`, `free-flow.py`, `release.py` removed);
  the machine takes any token of a run, refuses once and takes the same refusal again with a note, does a program step
  by hand after two failures, and never goes outside in a flow with `"outside": false`; the facade and the hooks follow
  the same rule, the gate, `merged` and `close` refused every time; the files of the flow read, never written; a heredoc
  given to no shell, a file name and `bash -n` no longer a test; `/request` resumes with no question (`resume`), sends a
  step over its limit to `stuck` and then `leave-unproven`, and leaves a barred test with no proof (`leave-barred`);
  the notes reach the closing boards (`Outside:`). Tests: `test_outside.py` in place of `test_release.py`, and the
  machine, workspace and simulation replays updated.
- `1f207752` the product's skills, procedures, `AGENTS.md`, usage guide, circuit breaker, `flow.sh --help`, the
  comment of `setup-claude.sh`, and the two deny rules of `flow.sh free` removed (`Edit(/.work/flow/**)` kept).
- `69a1acb1` the three maintenance layers and `scripts/proofs.json` name the way outside.
- `466af359` the request: target, type and keywords in the index; two rules aligned with what was built (the last reply
  of `/new-request` says the notes; a delivery nobody read back never goes outside).
- `646051c8`, `29c85748` the changelogs: the group "A flow that never stops the work (minor)" in both; the second commit
  puts back old lines the first had rewrapped.
- `0ff3592d` the tests the `qa` of the merge found missing: the rules below were built and not protected.
- `32926239` the three blockers of the review of the merge. A test the person asked for that no changed file leads to was
  never listed again by `/merge` (BR-16, BR-17): it is now, and the gate asks for it, when its flow went outside or did
  not end. A step done by hand gave its one clone as a text, which the next step read letter by letter (BR-6): the flow
  file names what is a list (`lists`). `--goto start-over`, twice, discarded the work and its remote branch with nobody
  asked (BR-10): no jump leads to a step only the person asks for (`onlyAsked`: also a request dropped, a delivery given
  up, the networks of Docker corrected).
- `fa27083a` what the return review found left of the first one: the merge dropped, in silence, a test asked for by a
  command no pattern knows (`npm run e2e`). It lists now every one the flow kept, and what could not run, or brings more
  than a test, is refused every time as it is named, never filtered later.
- `a1e1d093` what the second return review found: one wrong line of that answer hid the next one, so a name with no
  clone could still be kept and hold a merge. Every line is judged at once, and the merge takes such a name for each
  clone where it can run. The common commands of a suite (`go test ./...`, `dotnet test -c Release`) are taken.
- `eeab703f` the two small fixes of the third return review, which found no blocker: a word as `upload` is refused only as
  what the command does, and the only clone of a work in front of a test is taken off.

Decisions: target `both`, no rule specific to the maintenance (the owner, through `/caw-question`). AD-3 of the draft
(raw commit and test denied forever) overridden: the same rule of two applies to them, since a denial with no end is the
dead end the owner asked to remove. Notes of a barred test and of a step left unproven are one per reason.

Criteria:

- AC-1 to AC-8, AC-10, AC-11, AC-13, AC-15 to AC-19: proven by `test_machine.py`, `test_outside.py` and
  `test_workspace.py` (the cases of `cases.json`), and AC-11 also by the replay `left`, whose board shows the `Outside:`
  line.
- AC-9: proven by `test_workspace.py` (`free` and `ask` exit 2 naming `where`), `test_flow_command.py` (no `flow.sh`
  deny rule, `Edit(/.work/flow/**)` kept) and a search of
  `workspace/` and `components/scripts/` with no release, `free` or `ask` of a flow left.
- AC-12: proven by the cases of `run ... commit` in `test_workspace.py` (a message out of the format and `--no-verify`
  refused); the deny rules of secret files, the gate and the commit hooks unchanged (read).
- AC-14: the modules of the component pass; `dead-ends.py` `lines`, `left` and `loose` passed in throwaway workspaces of
  `build-workspace.sh`, by hand (not in the execution record), and again with `record` on `a1e1d093`; the texts read.

The `qa` of the merge read the tests against the rules: no BLOCKER, ten rules with a change of the code no test would
see. Each has its test now, and eight of those changes, made in a copy, each fail the test of its rule. The `reviewer` found
three blockers and one comment to correct, all fixed in `32926239`; the return review found one of them open for some
commands, fixed in `fa27083a`, and the second one another way into it, fixed in `a1e1d093`. Each fix has a test that
fails without it.

Tests seen, at level 3 through the execution record: `test_machine`, `test_outside`, `test_workspace` and `test_asks` of
`test-execution-flow.sh` on the content of `a1e1d093`, the last three again on `eeab703f`; the one case of `test_tests` that changed on `32926239`; the
whole `test_tests` and `test_flow_command.py` on `29c85748`, their code unchanged since; all passed. Lint: ruff check and
format of the changed Python, shellcheck and markdownlint of the changed shell and Markdown, passed in the stage. The
validations of the merge: the closing board of `/caw-merge`.

Warnings: none.

Left: the translations of the changed docs (at the promotion); a live agent session on the new flow, not run.
