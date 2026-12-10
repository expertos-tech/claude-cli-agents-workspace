# operation-end.md

What a skill does at the end of an operation: the session name, the operation report, the flow probe, the footer and,
for `/merge`, `/promote` and `/bugfix`, the closing board. A skill that applies it holds a line with only
`@rules/operation-end.md`, and says only its own part: the command of its session name, the operations it probes and
their arguments, the selection of its footer, what its closing board adds, and where it differs.

## The order

The end of a reply that closes an operation, in this order:

1. The session name, where the skill records one, and its rename trigger.
2. The operation report, with the usage log on.
3. The `FLOW PROBE` board, where the skill ran the probe.
4. The footer, always; its command runs before any step that deletes a folder its selection names (a `close`), and
   what it printed is shown here.
5. The question of an exit 3 of the session name, when there is one.
6. The warnings board while a warning is undecided, else the closing board ("The closing board" below for `/merge`,
   `/promote` and `/bugfix`; `rules/git.md` "Waves" for a wave), else the last reply: always the last thing of the
   reply.

## The session name

The skill's command of `scripts/session-rename.py`, run in the same reply right before the last thing of the reply; it
records the name, and the hook applies it, over a title the person set with `/rename` too:

- Exit 0: right after it, launch the rename trigger, a background subagent whose end fires the hook, which applies the
  name in a few seconds: with the usage log on, the subagent of the operation report, and no other; with it off, one
  with model haiku, effort low, the prompt `Rename trigger, just say Ok` and nothing else. Answer its report with at
  most one line. Exit 1, 2 or 3: no trigger.
- Exit 3, the name held by another session still open (one that finished and was not closed): nothing is recorded.
  Right before the last thing of the reply, ask, with the name the command gave:

  ```text
  The session rq-closed-login-sso, already finished, is still open.
    (1) I closed the session   ← recommended
    (2) Use the suffix 02 in this session
  ```

  At the person's answer: (1) run the same command again; still exit 3: ask once more, and at the next (1) add
  `--suffix`. (2): the same command with `--suffix` (it takes `-02`, or `-03`... when that one is held too; the next
  names of the session keep it).
- Exit 1 (no name this session can take; the skill says when): no rename, nothing to say.

## The operation report

With the usage log on (the file `.work/usage-log/on` exists), `python3 -I -B scripts/operation-report.py` (`--help`):
`phase start --operation <the skill>` as the skill begins and `phase <n>` at each numbered step it runs; at its end,
before the footer, `report --operation <the skill>`, then one background subagent (model `claude-sonnet-5-5`, effort
`medium`), given only the line `report` printed, that writes the line of diagnosis with `diagnose` and does nothing
else. When the same reply records a session name, that subagent is the rename trigger, and no other trigger is
launched.

## The flow probe

At the end of each operation the skill lists, once its commit is pushed, run
`python3 -I -B scripts/flow-probe.py --root <data root> --skill <the skill> --op <operation> <kind>:<name> --sha <sha> --branch <branch>`
(`--help`: the options, the place, the seven checks and the board; several operations of one reply: one run, one
`--op` each) and show its `FLOW PROBE` board as printed, in one `text` code block; always. It only reads (and fetches):
a check that fails never stops the skill nor changes what it does next, and never becomes a warning: it stays in the
board, for `/bug-report`. The branch of `custom/`: `git -C custom branch --show-current`.

## The footer

The footer of the execution record closes the operation, always, with the usage log on or off: run
`python3 -I -B scripts/run-record.py footer --root . <selection>`, the selection the skill names (none named:
`--this-session`, the runs and subagents of this session), and show what it prints, as printed, in one `text` code
block: the runs per test level with each duration and the total, the attempts of each failing test until it passed,
the failures by class and the subagents with model and effort (`--help`).

- The commands of a work run through that record:
  `bash scripts/aiwp-cmds.sh run <work>/<clone> [--level 1|2|3|4|production] [--class <class>] -- <command>`.
- Record each subagent as it is launched:
  `python3 -I -B scripts/run-record.py agent --root . [--clone <the clone it works in>] --type <agent> --model <model> --effort <effort>`.

## The closing board

The end of `/merge`, `/promote qa|main` and `/bugfix qa|main` is a closing board, the delivery report, in the frame of
the closing board of `rules/git.md` "Waves" (the same rule lines; the labels in English, the values in the language of
the conversation): the last thing of the reply, right after the footer. It replaces a summary: the skills keep no list
of fields of their own, only what their board adds. With a warning still undecided, the warnings board is the last
thing instead, with no closing board, as in a wave. A refusal before the operation starts (a parameter, no clone, no
order) is a reply of one or two lines, with no board.

```text
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
MERGED: <request> → <branch> (<sha>)
Done:       <what entered or was published>
Verified:   <each check, test and proof with its result; what did not run, with why>
Review:     <the qa and the reviews, or why not; each BLOCKER and its fix or dispute>
Decisions:  <the person's answers | none>
Warnings:   <W-1 accept, W-2 fix in <sha>, W-3 request <file> | none>
Requests:   <each request moved, from and to; each left where it is, with why | none>
Pending:    <what the person must act on | none>
➜ Next: <the command to run and where | nothing>[; <name> in progress: <work>]
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

The title names the operation, what it carried, the branch it reached and the commit:

- `MERGED: <request> → <branch> (<sha>)`; a clone of plans and requests: the names of the plans and requests it brings;
  no request: the work branch.
- `PROMOTED: <tags> → <qa|main> (<sha>)` and `FIXED: <tags> → <qa|main> (<sha>)`.
- Several repositories: no `(<sha>)` in the title; each commit in `Done:`.
- An operation that stopped with nothing moved (a finding of a promotion, of a production, of a fix):
  `STOPPED: <the operation typed> → <branch>: nothing moved`.

The labels come in that order, each `none` when it has nothing. `➜ Next:` never offers a request in `doing` to run: it
names it `<name> in progress: <work>` (`rules/git.md` "Waves"). Every field the three skills gave in their summary
goes to one label:

| Label | What goes there |
| --- | --- |
| `Done:` | what entered the destination or was published: the branch and the sha; each tag and the commit it marks (the lines of the script, as printed), the tags reused, the repositories left out and why, the projects joined by the graph; the references made final and the lockfiles regenerated; the CHANGELOG entries and the version; `promotion done`, `fix done`; each step of a way down with its conflicts and how they were adapted |
| `Verified:` | each check, test, build, suite and proof with its result: phase 1, the closing check, the build per repository, the tests of the integration (the command, on the candidate, and the difference it proves), the plan of the proof and the suites against it (passed, reused with its run, failed), the document proof with its pre-existing debt; each one not run or `--untested` named as not run, with why, never as passed |
| `Review:` | whether the qa ran and why or why not, its file; each review (of the merge, of the integration, the final review, of a fix) with its verdict; each BLOCKER with its fix or dispute |
| `Decisions:` | the person's answers: the audit items with their classification, the conflicts between projects, the candidate confirmed |
| `Warnings:` | the decision of each warning of the delivery, of the waves' boards and of the operation's board: `W-1 accept, W-2 fix in <sha>, W-3 request <file>` |
| `Requests:` | each request moved, from and to (the `requests to qa:` lines, the requests moved to `main` with each acceptance criterion's status); each one left where it is, with the repositories it waits for; the request whose Execution block was written |
| `Pending:` | what the person must act on: a way down pending, a pull request to merge, a refused push, a `pending:` item of a closing check, a document debt that predates the promotion; a stop: each finding with its route |
| `➜ Next:` | the command to run and where: the rerun after a stop, `/promote main` again on a new candidate, `/request <name>` of the requests a merge of plans and requests brought, the next request of the index; or `nothing` |
