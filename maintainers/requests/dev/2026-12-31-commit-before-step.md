# A change left uncommitted no longer holds the start of a step

**Session:** rq-commit-antes-passo | rq-mudanca-solta

This prompt is a development environment; our only concern is the security of the data.

## Requested

The owner, from a real session of an installed workspace (names replaced by invented ones):

> The release arrived, the flow is unlocked. I was starting step 2 (accounts and transactions). Before the code, the
> flow runs an automatic step, start-step: it brings developer into the work branch and marks step 2 as started.
> It stopped there, by two locks that contradict each other:
>
> 1. start-step runs only with everything committed in the clone, so the merge is not mixed with a loose change. There
>    was a file not committed, and it said "commit them first".
> 2. When I went to commit it, the hook refused: at that step the flow only authorizes starting the step.
>
> The uncommitted file was mine: with step 1 closed, you asked for the address to see it; to bring the Docker copy up I
> removed the line network_mode: none from local/compose.yaml, which `aiwp-cmds.sh up` refuses. Since the flow had
> ended, I left the commit for step 2.
>
> The workspace's fault: the flow asks for a commit it forbids. It holds in the new version and can happen to any
> request resumed with a file not committed. The fix is in the product: allow the commit at that step, or offer it when
> the request is resumed.

The owner's order: fix it in the flow (`/caw-request fix no flow`, with the report above).

## Where

`components/scripts/execution-flow/`: the program step `start-step` of `flows/request.json` (`start_step` in
`execution_flow/request_actions.py`, which calls `step start`, refused by `workbranch/steps.py` "N file(s) not
committed: commit them first"), and the same kind of program step in `flows/merge.json` (`bring-base`, a merge of the
base into a clone that may hold uncommitted changes). A program step that raises leaves the run at that step with no
result and no action allowed: only the person's release gets it out.

## 1. Objective

Three program steps of the flows need every clone committed, `start-step` and `finish-step` of `/request` and
`bring-base` of `/merge`, and none of them leaves a way to commit: `/request` waits for the person's release, `/merge`
takes none. The flow itself must lead the session to settle the clone and then go on, as it already does for a conflict
(`resolve-conflict`), with no protection weakened.

## 3. Business rules

- BR-1: `start-step` whose `step start` is refused, and `bring-base` before it merges, look at every clone of the work;
  files not committed, commits not pushed, or HEAD on no branch give the result `unsettled`, never a failure with no
  result. On it nothing is merged and no step is recorded. A step already started is resumed as today, with its work
  still open: `step start` answers for it and brings nothing in.
- BR-2: `unsettled` of those two leads to an AI step, `settle-clone`, that allows only writing in the clones and the
  commit. `settled` goes back to the program step that sent it, only once every clone is committed and pushed (the proof
  `clone-clean`, as `resolve-conflict` has); `need-person` goes to the person and comes back.
- BR-3: `settle-clone` shows, for each clone, why it is held, each file not committed as `git status` gives it, and
  each commit not pushed with its short sha and title.
- BR-4: The change left in a clone is the session's: it commits what is of the work, or writes the file back as the last
  commit holds it. The program never commits, stashes, restores or deletes it. A change the session cannot judge, a new
  file that would have to be deleted, a push that is refused, or HEAD on no branch: `need-person`.
- BR-5: What is committed before the base of a step and after the last step done belongs to the step: its tests are
  listed, its commits are in what the reviewer reads and in the summary, and it counts as a change of the step.
- BR-6: `finish-step` refused with a clone not settled gives `unsettled` too, which goes to `list-tests`: that change is
  tested, committed and reviewed before the step is recorded, never committed straight at the end.
- BR-7: No protection gets weaker: `step start` and `step done` still refuse a clone with files not committed, `/merge`
  still takes no release, and `settle-clone` authorizes nothing besides writing in the clones and the commit.
- BR-8 (found by the replay): the folder of the requests is brought to its remote before the flow reads the status of
  the request, the step that comes next, what is left, and whether `/merge` may take the work. The commands that move a
  request leave that folder as it is while a file of any session is open there, so with one open the next step was read
  as the step already done, and `/merge` refused a finished request ("steps left"). A file open there is never moved
  over; when the folder cannot follow, why is said.

## 4. Acceptance criteria

- AC-1: Given `/request` at `start-step`, its `step start` refused and a file not committed in the clone, then the
  result is `unsettled` naming the file; with the clone committed and pushed, the refusal is still an error said as it
  is; a conflict still gives `conflict`.
- AC-2: Given a step already started and a file not committed, when `/request` is resumed, then the step goes on
  (`started`), with no commit asked.
- AC-3: Given `/merge` at `bring-base` with a file not committed, then the result is `unsettled` and nothing is merged,
  even when no file of the merge touches it.
- AC-4: Given a commit not pushed, then `unsettled` names its short sha and title.
- AC-5: Given a run at `settle-clone`, then a write in the clone and the commit are authorized, and `prove`, `run-test`
  and any other action are refused; `settled` with a file still loose is refused, naming the clone.
- AC-6: Given `settle-clone` answered `need-person`, when the person answers, then the run is back at `settle-clone`.
- AC-7: Given a step whose base comes after a commit made at `settle-clone`, then its tests are listed from the branch
  it goes into (less the ones already proven), and that commit is in its summary; with no such commit, the tests are
  listed from the base of the step, as today; the commits of the steps done and of the branch it goes into are none of
  these.
- AC-8: Given `finish-step` with a file not committed, then the run goes to `list-tests`, and no step is recorded.
- AC-9: Given a throwaway workspace where step 2 starts with a file changed and not committed, when the flow runs with
  no release, then it reaches `settle-clone`, the session commits, step 2 is recorded as started, and the test of that
  file is in its list; and `/merge` started with a loose file reaches `changelog` the same way.
- AC-10: Given a file of another session never committed in the folder of the requests, when step 1 ends and the request
  runs again, then the step is step 2; and once step 2 ends, `/merge` takes the work.

## 7. Out of scope

- The other refusals of `step start` and `bring-base` (a branch type with no steps, a remote that could not be fetched,
  HEAD on another branch): they still fail as an error said as it is. Recommendation: a result `refused` leading to
  `say-refused`.
- The tests of the commit that resolves a conflict at `start-step`, which is a merge commit and sits before the base of
  the step: older than this request; its review covers it already (`step range`, a resolution).
- Any change to `step start` or `step done`, or the program committing or stashing for the session.
- The maintenance of this repository: it runs no flow.

## Assumed decisions

- The way out is a result of the program step and an AI step, as `resolve-conflict`, not words read from the refusal of
  another component. `bring-base` looks before it merges, since `git merge` refuses only a loose change it would
  overwrite; `start-step` looks after the refusal, since a step already started must stay resumable with its work open.
- The tests of a commit made before the base are listed from the branch the work goes into: what earlier steps proved on
  the same content does not run again.

## 11. Steps and effort

### step1: the flow commits what holds it, and reads the requests as the remote has them

Why: the same few program steps, checked by the same tests and the same replay on a throwaway workspace.
Covers: BR-1 to BR-8, AC-1 to AC-10.

## Execution

**Done:** step1, in `fix/commit-before-step`. f60a2375: `start-step` refused by `step start`, `finish-step` refused by
`step done`, and `bring-base` before it merges answer `unsettled` when a clone holds files not committed or commits not
pushed, each named (`side.unsettled`); `unsettled` of the first and the last leads to the AI step `settle-clone`, which
allows only a write in the clones and the commit and goes back once the clone is clean and pushed; of `finish-step`, to
`list-tests`. A commit made before the base of a step and after the last step done lists the tests of the step from the
branch the work goes into, and is in its summary (`request_actions.starts`). The folder of the requests follows its
remote before the request, its next step, what is left and the merge are read (`catch_up`), which the replay found: a
file of another session open there made the next step read as the one done, and `/merge` refuse a finished request.
42546291: the request with its step and that rule. dc93dc53: both changelogs. 59013fc8: the release test, failing on
`developer` since `find-asks` came after `open-clone`, now checks only that the step passed by hand is not told as the
program's. fd0a24c6, what the qa of the merge found: the commit that settled a clone was left out of the summary of its
step once the step was recorded as done; and tests for the merge that starts a step, why the folder of the requests
could not follow, a clone on no branch, and what was settled not told again, each seen failing with its error put in.
The review approved the work with two small corrections: why the folder of the requests could not follow is said as the
request is identified too, and the changelog no longer suggests that `/merge` takes a release.

**Decisions:** the owner asked for the fix in the product from the report of a real session, target product. Assumed:
the way out is a result of the program step, as `resolve-conflict`, never words read from the refusal of another
component; `bring-base` looks before it merges, `start-step` after the refusal, so a step already started stays
resumable with its work open.

**Acceptance:** AC-1 to AC-8 and AC-10 (its unit part) proven by `test_workspace.py` (`Settle`, `Behind`, `Pushed`,
`Flows`) and `test_machine.py`. AC-9 and AC-10 by `tests/simulation/dead-ends.py loose` on a throwaway workspace whose
scripts are only read, with no release asked: step 2 started with a loose file, its test in the list of the step, the
end of the step with a loose file back to the tests, `/merge` from a loose file to `changelog`; the replays `lines`,
`left` and `record` passed too. The replay runs from the session in a scratch folder, out of the execution record: built
inside the clone, its workspace commits on `developer`, which the git facade refuses (two failed runs, classified).

**Checks:** the tests `execute-before-commit.sh` named with the base `origin/developer`, recorded at level 3:
`test_workspace` in three parts, `test_machine` and `test_release`, passed on fd0a24c6, and the ones of the review's
corrections after it; the release test had failed the same way on `origin/developer` before its fix. The validations of
`/caw-merge` and its review are in its closing board.
