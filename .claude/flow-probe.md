# flow-probe.md

**MANDATORY:** the flow of plans and requests on the index has not yet been proven end to end in a real operation. Every
run of a skill that names this file, for each operation of the table below it performs, validates the places, writes one
log line for the run and shows the probe board. Temporary: `index-json-revalidate` removes this file and every line
`@.claude/flow-probe.md` once the log shows each operation OK (`maintainers/requests/to-do/index-json-revalidate.md`).

The probe only reads and appends to the log: it never moves, commits, pushes or fixes anything; the only other thing
it changes is the root's remote-tracking refs, by the `git fetch -q origin` of its `remote` check. A failure it finds
never stops the skill nor changes what the skill does next, and goes only into the log and the probe board, never to
a warnings board: fixing it belongs to `index-json-revalidate`.

## Operations

Run the probe right after the operation completed (its commit pushed, where it has one). Where the item is read
(the "Read at" column):

- `root`: at the root, `bash tests/caw-work.sh index ...`; its files `git ls-files -- <folders>`.
- `clone`: in the clone of the work, `bash tests/caw-work.sh run <work> -- bash tests/caw-work.sh index ...`; its
  files `bash tests/caw-work.sh run <work> -- git ls-files -- <folders>`.
- `ref`: the published branch, after `git fetch -q origin` at the root: the entry from
  `git show origin/<branch>:maintainers/<collection>/index.json` (the item of `items` with its `kind` and `name`); its
  files `git ls-tree -r --name-only origin/<branch> -- <folders>`. A publication pushes from its own clone, so the
  root's checkout does not hold it.

A publication through a pull request (a protected `qa` or `main`) is completed only by the command that tags it after
the merge: its probe runs then, never while the pull request waits.

| Operation | Skill | Item and expected status | Read at | The commit (`<sha>`) and its branch |
| --- | --- | --- | --- | --- |
| `plan-add` | `/caw-draft-prompt`, `/caw-new-request` | the plan, `planning` | `clone` | the commit of the save; the clone's branch |
| `request-add` | `/caw-new-request` | the request, `to-do` | `clone` | the commit of the save; the clone's branch |
| `plan-promote` | `/caw-new-request` | the plan, `promoted`, its `request` the new request | `clone` | the commit of the save; the clone's branch |
| `start` | `/caw-request` | the request, `doing` | `root` | `chore(requests): start <name> ...`; `developer` |
| `convert` | `/caw-request` | the request, its status unchanged (`doing`) | `clone` | `docs(requests): <name> in the format of the index`; the clone's branch |
| `put-back` | `/caw-request` (`close --discard`) | the request, `to-do` | `root` | `chore(requests): put back <name>`; `developer` |
| `drop` | `/caw-request --drop`, `/caw-draft-prompt` "Drop" | the item, `dropped` | `root` | the drop commit; `developer` |
| `merge-dev` | `/caw-merge` | the request of the merge, `dev` | `root`, after phase 2 | `chore(requests): merged <name> into developer`; `developer` |
| `promote-qa` | `/caw-promote qa` | each request it moved, `qa` | `ref` `qa` | the version commit `chore(release): ...`; `qa`, and its tags |
| `promote-main` | `/caw-promote main` | each request it moved, `main` | `ref` `main` | the version commit `chore(release): ...`; `main`, and its tags |
| `bugfix` | `/caw-bugfix qa\|main` | its request when it ran one, else the work; `/caw-bugfix` moves no request | `root` for `index-check`; `ref` `qa` or `main` for `remote` | the version commit `chore(release): ...`; `qa` or `main`, and its tags |
| `archive` | `/caw-archive` | each item it archived, `archived` | `root` | the archive commit; `developer` |

## The checks

Each one is read only; its result is `ok`, `fail` or `skip: <why>`. The `<folders>` of an item are those of its kind
only, since a plan and a request may share a name: a request `maintainers/requests maintainers/archive/requests`, a
plan `maintainers/plans maintainers/archive/plans`, and `maintainers/archive/dropped` too only when the expected
status is `dropped` (one name is unique per kind, so a copy of the same kind is never there otherwise). A file list is
filtered by the name with `grep -E '/<name>\.md$'` (no wildcard in a path: `git ls-tree` does not expand one).

1. `index-check`: at `root` or `clone`, `index check` prints `OK`; at `ref`, `skip: a published ref`.
2. `status`: `index show <kind>:<name> --json` (at `ref`, the entry of the published `index.json`) has the expected
   status in `.item.status` (at `ref`, `.status`); `plan-promote` also its `request`.
3. `file`: the entry's `path` lies in the folder of that status (`requests/<status>/`, `plans/<status>/`,
   `archive/dropped/` for `dropped`, `archive/requests/` or `archive/plans/` for `archived`, under `maintainers/`),
   and the item's `<folders>`, filtered by its name, list exactly that one path.
4. `history`: the last entry of its `history` has `to` the expected status and its `at` is of this run (UTC).
   `convert`: `skip: no status change`.
5. `remote`: always at the root (`caw-work.sh run` refuses `git merge-base`): `git fetch -q origin`, then
   `git merge-base --is-ancestor <sha> origin/<branch>` exits 0; each tag of a publication by
   `git ls-remote --tags origin '<tag>'`, one line. Never `git branch -r --contains`, which lists branches the remote
   no longer has.
6. `only`, judged per commit, since one commit may hold several items (a `/caw-new-request` save: the request and
   its plan's move; an `/caw-archive` of n items): `git show --name-only --format= <sha>` (at the root, after the
   fetch) lists only files of the items this run logged with that `<sha>`: each one's file (both paths of a move),
   a `maintainers/<collection>/index.json`, and for a `drop` or an `archive` the archive's `README.md` when that
   commit created it. `promote-qa`, `promote-main`, `bugfix`: `skip: a version commit, checked by the flow`.
7. `format`: `request-add` and `convert`, `request-format.py --root maintainers --no-focus <name>` exits 0 (in the
   clone: `bash tests/caw-work.sh run <work> -- python3 workspace/scripts/request-format.py ...`); any other
   operation: `skip: not request-add or convert`.

For `bugfix`, `status`, `file` and `history` are `skip: /caw-bugfix moves no request`.

## The log

One JSON line per run of the skill, with every operation and item it performed, appended to `logs/flow-probe.jsonl`
of the root (git-ignored; never committed; earlier lines never changed), by a quoted heredoc, so a quote in a
`detail` cannot break it:

```bash
cat >> logs/flow-probe.jsonl <<'PROBE_EOF'
<the JSON line>
PROBE_EOF
```

The line:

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
