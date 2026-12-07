# flow-probe.md

**MANDATORY:** the flow of plans and requests on the index has not yet been proven end to end in a real operation.
Every run of a skill that names this file, for each operation of the table below it performs, validates the places,
writes one log line for the run and shows the probe board. Temporary: `index-json-revalidate` removes this file and every line
`@.claude/flow-probe.md` once the log shows each operation OK (`maintainers/requests/to-do/index-json-revalidate.md`).

The probe only reads and appends to the log: it never moves, commits, pushes or fixes anything, and a failure it
finds never stops the skill nor changes what the skill does next. A failure goes into the log and the board, and to
the warnings board of the skill as a warning.

## Operations

Run the probe right after the operation completed (its commit pushed, where it has one), from the root. An item of
the root's `developer` is asked at the root (`bash tests/caw-work.sh index ...`); an item only on the clone's branch
(`plan-add`, `request-add`, `plan-promote`, `convert`), in the clone
(`bash tests/caw-work.sh run <work> -- bash tests/caw-work.sh index ...`).

| Operation | Skill | Item and expected status | The commit (`<sha>`) and where it must be |
| --- | --- | --- | --- |
| `plan-add` | `/caw-draft-prompt`, `/caw-new-request` | the plan, `planning` | the commit of the save, on the clone's branch |
| `request-add` | `/caw-new-request` | the request, `to-do` | the commit of the save, on the clone's branch |
| `plan-promote` | `/caw-new-request` | the plan, `promoted`, its `request` the new request | the commit of the save, on the clone's branch |
| `start` | `/caw-request` | the request, `doing` | `chore(requests): start <name> ...`, on `developer` |
| `convert` | `/caw-request` | the request, its status unchanged | `docs(requests): <name> in the format of the index`, on the clone's branch |
| `put-back` | `/caw-request` (`close --discard`) | the request, `to-do` | `chore(requests): put back <name>`, on `developer` |
| `drop` | `/caw-request --drop`, `/caw-draft-prompt` "Drop" | the item, `dropped` | the drop commit, on `developer` |
| `merge-dev` | `/caw-merge` | the request of the merge, `dev` | `chore(requests): merged <name> into developer`, on `developer` after phase 2 |
| `promote-qa` | `/caw-promote qa` | each request it moved, `qa` | the version commit `chore(release): ...`, on `qa`; its tags |
| `promote-main` | `/caw-promote main` | each request it moved, `main` | the version commit `chore(release): ...`, on `main`; its tags |
| `bugfix` | `/caw-bugfix qa\|main` | its request, `qa` or `main` | the version commit of the fix, on `qa` or `main`; its tags |
| `archive` | `/caw-archive` | each item it archived, `archived` | the archive commit, on `developer` |

## The checks

Each one is a command already there, read only; its result is `ok`, `fail` or `skip: <why>`:

1. `index-check`: `index check` prints `OK`.
2. `status`: `index show <kind>:<name> --json` gives the expected status in `.item.status` (`plan-promote`: also
   `.item.request`).
3. `file`: `.item.path` is the file's place, in the folder of that status
   (`maintainers/requests/<status>/`, `maintainers/plans/<status>/`, `maintainers/archive/dropped/` for `dropped`,
   `maintainers/archive/requests/` or `plans/` for `archived`), and `git ls-files 'maintainers/*/<name>.md'` lists
   only that path.
4. `history`: the last entry of `.item.history` has `to` the expected status and its `at` is of this run (UTC).
   `convert`: `skip: no status change`.
5. `remote`: always at the root, even for an item of the clone (its branch is pushed; `caw-work.sh run` refuses
   `git merge-base`): `git fetch -q origin`, then `git merge-base --is-ancestor <sha> origin/<branch>` exits 0
   (`<branch>` the table's: `developer`, `qa`, `main` or the clone's branch); each tag of a publication by
   `git ls-remote --tags origin '<tag>'`, one line. Never `git branch -r --contains`, which lists branches the remote
   no longer has.
6. `only`: `git show --name-only --format= <sha>` lists only the files of the operation: the item's file (both paths
   of a move), the `index.json` of its collections, and for a `drop` or an `archive` the archive's `README.md` when
   that commit created it; `plan-add`, `request-add` and `plan-promote` also the plan's or request's own files of the
   save. `promote-qa`, `promote-main`, `bugfix`: `skip: a version commit, checked by the flow`.
7. `format`: `request-add` and `convert`, `request-format.py --root maintainers --no-focus <name>` exits 0 (in the
   clone: `bash tests/caw-work.sh run <work> -- python3 workspace/scripts/request-format.py ...`); any other
   operation: `skip: not request-add or convert`.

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
