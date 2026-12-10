# operation-end.md

What a skill does at the end of an operation: the session name, the operation report, the flow probe and the footer. A
skill that applies it holds a line with only `@rules/operation-end.md`, and says only its own part: the command of its
session name, the operations it probes and their arguments, the selection of its footer, and where it differs.

## The order

The end of a reply that closes an operation, in this order:

1. The session name, where the skill records one, and its rename trigger.
2. The operation report, with the usage log on.
3. The `FLOW PROBE` board, where the skill ran the probe.
4. The footer, always.
5. The question of an exit 3 of the session name, when there is one.
6. The warnings board, the closing board, the summary or the last reply: always the last thing of the reply.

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
