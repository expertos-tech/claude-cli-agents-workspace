# flow-probe.md

**MANDATORY:** the flow of plans and requests on the index has not yet been proven end to end in a real operation. Every
run of a skill that names this file, for each operation of the table below it performs, runs the product's flow probe
(`workspace/scripts/flow-probe.py`; `--help` gives its options, its seven checks, its skips and its board), appends its
log line and shows its board. Temporary: `index-json-revalidate` removes this file and every line
`@.claude/flow-probe.md` once the log shows each operation OK (`maintainers/requests/to-do/index-json-revalidate.md`).
This file holds only the maintenance's difference: the checks, the board and the log line are the script's.

The probe only reads and appends to the log; the only other thing it changes is the remote-tracking refs of the
repository of its `remote` check, by `git fetch -q origin`. A failure it finds never stops the skill nor changes what
the skill does next, and goes only into the log and the board, never to a warnings board: fixing it belongs to
`index-json-revalidate`.

## The call

One call per run of the skill, at the root, every operation of the run in it (one `--op` each, its options after it),
right after the last operation completed (its commit pushed, where it has one):

```bash
python3 -I -B workspace/scripts/flow-probe.py --root maintainers --group-alias all=prod \
  --self-repo claude-cli-agents-workspace --no-focus --skill /caw-<skill> --session <session name> \
  --log logs/flow-probe.jsonl --op <operation> <kind>:<name> [--root <place>] [--ref <branch>] \
  --sha <sha> --branch <branch> [--tag <tag>]... [--request <name>] [--remote-at .]
```

Its places ("Read at" below), as arguments:

- `root`: `--root maintainers` (the default above).
- `clone`: `--root .work/clones/<work>/claude-cli-agents-workspace/maintainers`, and `--remote-at .`, so the fetch and
  the commit are read at the root, as before.
- `ref`: `--ref <branch>`: the entry of the published `maintainers/<collection>/index.json` and the files of
  `origin/<branch>`, after the fetch at the root. A publication pushes from its own clone, so the root's checkout does
  not hold it.

The log is `logs/flow-probe.jsonl` of the root (git-ignored; never committed; earlier lines never changed); the script
appends its line in one write. A publication through a pull request (a protected `qa` or `main`) is completed only by
the command that tags it after the merge: its probe runs then, never while the pull request waits.

## Operations

| Operation | Skill | Item and expected status | Read at | The commit (`--sha`) and its branch |
| --- | --- | --- | --- | --- |
| `plan-add` | `/caw-draft-prompt`, `/caw-new-request` | the plan, `planning` | `clone` | the commit of the save; the clone's branch |
| `request-add` | `/caw-new-request` | the request, `to-do` | `clone` | the commit of the save; the clone's branch |
| `plan-promote` | `/caw-new-request` | the plan, `promoted`, `--request` the new request | `clone` | the commit of the save; the clone's branch |
| `start` | `/caw-request` | the request, `doing` | `clone` | `chore(requests): start <name>`, the first commit of the work branch; the clone's branch |
| `convert` | `/caw-request` | the request, its status unchanged (`--status doing`) | `clone` | `docs(requests): <name> in the format of the index`; the clone's branch |
| `put-back` | `/caw-request` (`close --discard`) | the request, `to-do` | `clone` | `chore(requests): put back <name>`, before the clone goes; the clone's branch |
| `drop` | `/caw-request --drop`, `/caw-draft-prompt` "Drop" | the item, `dropped` | `clone` | the drop commit `chore(requests): drop <name>`; the clone's branch |
| `merge-dev` | `/caw-merge` | the request of the merge, `dev` | `clone`, before phase 1, right after `merged` | `chore(requests): merged <name> into developer`, pushed by the clone's hooks (none when it was delivered by the other work: no probe); the clone's branch |
| `promote-qa` | `/caw-promote qa` | each request it moved, `qa` | `ref` `qa` | the version commit `chore(release): ...`; `qa`, and its tags |
| `promote-main` | `/caw-promote main` | each request it moved, `main` | `ref` `main` | the version commit `chore(release): ...`; `main`, and its tags |
| `bugfix` | `/caw-bugfix --merge` (of a fix opened by `/caw-bugfix qa\|main`) | its request when it ran one, else `work:<work>`; it moves no request | `root`, `--branch qa` or `main` | the version commit `chore(release): ...`; `qa` or `main`, and its tags |
| `archive` | `/caw-archive` | each item it archived, `archived` | `clone` | the archive commit `chore(archive): archive ...`; the clone's branch |

The expected status of each operation is the script's default (`--help`); `--status` only where the table names one.
A run that performed no operation of the table runs no probe and shows no board.

## The board

The script prints it; show it as printed, in one `text` code block, right before the warnings board or the closing
board, which stay the last thing of the reply.
