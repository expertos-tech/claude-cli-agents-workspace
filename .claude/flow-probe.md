# flow-probe.md

**MANDATORY:** the flow of plans and requests on the index has not yet been proven end to end in a real operation.
Every run of a skill that names this file, for each operation of the table below it performs, validates the places,
writes one log line for the run and shows the probe board. Temporary: `index-json-revalidate` removes this file and every line
`@.claude/flow-probe.md` once the log shows each operation OK (`maintainers/requests/to-do/index-json-revalidate.md`).

The probe only reads and appends to the log: it never moves, commits, pushes or fixes anything, and a failure it
finds never stops the skill nor changes what the skill does next. A failure goes into the log and the board, and to
the warnings board of the skill as a warning.

## Operations

Run the probe right after the operation completed (its commit pushed, where it has one), from the root, on the
checkout that holds the result: the root after a transition commit, a promotion or a merge's phase 2; the clone
(`bash tests/caw-work.sh run <work> -- <command>`) for what is only there.

| Operation | Skill | Item and expected status | Commit on the remote |
| --- | --- | --- | --- |
| `plan-add` | `/caw-draft-prompt`, `/caw-new-request` | the plan, `planning` | the clone's branch |
| `request-add` | `/caw-new-request` | the request, `to-do` | the clone's branch |
| `plan-promote` | `/caw-new-request` | the plan, `promoted`, its `request` set | the clone's branch |
| `start` | `/caw-request` | the request, `doing` | `chore(requests): start <name> ...` on `origin/developer` |
| `convert` | `/caw-request` | the request, its status unchanged; `request-format.py` exit 0 | `docs(requests): <name> in the format of the index` on the clone's branch |
| `put-back` | `/caw-request` (`close --discard`) | the request, `to-do` | `chore(requests): put back <name>` on `origin/developer` |
| `drop` | `/caw-request --drop`, `/caw-draft-prompt` "Drop" | the item, `dropped`, in `maintainers/archive/dropped/` | the drop commit on `origin/developer` |
| `merge-dev` | `/caw-merge` | each request of the merge, `dev`, its `repos` sha | the merge on `origin/developer` |
| `promote-qa` | `/caw-promote qa` | each request it covers, `qa` | the version commit and both tags on the remote |
| `promote-main` | `/caw-promote main` | each request it covers, `main` | the version commit, both tags and `main` on the remote |
| `bugfix` | `/caw-bugfix qa\|main` | its request, `qa` or `main` | the fix, the tags, and its way down |
| `archive` | `/caw-archive` | each item it archives, `archived`, in `maintainers/archive/` | the archive commit on `origin/developer` |

## The checks

Each one is a command already there, read only; its result is `ok`, `fail` or `skip` (with why):

1. `index-check`: `bash tests/caw-work.sh index check` (in the clone: `run <work> -- bash tests/caw-work.sh index
   check`) prints `OK`.
2. `status`: `index show <kind>:<name> --json` gives the expected status of the table.
3. `file`: the file is at the entry's `path`, which lies in the folder of that status, and no file of that name is
   left in another status folder (`git ls-files 'maintainers/**/<name>.md'`).
4. `history`: the last `history` entry is this operation's (`to` the expected status), with today's date.
5. `remote`: the commit of the table is on the remote (`git fetch -q origin`, then `git branch -r --contains <sha>`;
   tags by `git ls-remote --tags origin <tag>`).
6. `only`: the commit holds only what the operation writes (its files, the `index.json` of the collections, the
   README of the archive when it was created): `git show --stat --format= <sha>`.
7. `format`: for `request-add` and `convert`, `python3 workspace/scripts/request-format.py --root maintainers
   --no-focus <name>` exits 0; else `skip`.

## The log

One JSON line per run of the skill, with every operation and item it performed, appended to `logs/flow-probe.jsonl`
of the root (git-ignored; never committed; earlier lines never changed), with
`printf '%s\n' '<json>' >> logs/flow-probe.jsonl`:

```json
{"at": "2026-12-07T18:00:00Z", "skill": "/caw-request", "session": "rq-x-y", "operations": [{"operation": "start", "item": "request:x", "sha": "<sha or null>", "checks": {"index-check": "ok", "status": "ok", "file": "ok", "history": "ok", "remote": "ok", "only": "ok", "format": "skip: not request-add or convert"}, "result": "ok", "detail": ""}]}
```

An operation's `result` is `ok` when no check is `fail`; a `fail` keeps in `detail` the place that failed, what was
expected and what was found. A run that performed no operation of the table writes no line and shows no board.

## The board

Shown right before the warnings board or the closing board, which stay the last thing of the reply; one per run,
with one line per operation and item:

```text
━━━ FLOW PROBE: <skill> ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
<operation> <item>:  index-check ok · status ok · file ok · history ok · remote ok · only ok · format skip
Result:  OK | FAIL (<check>: <what was expected, what was seen>)   log: logs/flow-probe.jsonl
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```
