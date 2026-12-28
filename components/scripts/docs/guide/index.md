# index.py

What it is and what it holds: [./index/README.md](../../index/README.md). Its full usage is its `--help`.

## Run it

```sh
python3 -I -B ./index/index.py --root <data root> [--config <file>] [--dry-run] <command> [<argument>...]
python3 -I -B ./index/index.py [--dry-run] merge-driver <base> <ours> <theirs> [<path>]
```

A data root is a folder; its collections are the folders right under it that hold an `index.json`
(`{"items": [...]}`). Each item is a file of the data root, recorded with its `kind`, `name`, `status`, `path`
(relative to the folder above the data root: `<data root name>/<file>`), `history` (its moves) and its own fields.

| Command | What it does | Needs |
| --- | --- | --- |
| `add <kind> <name> [<field>=<value>...]` | Records an item in the first status of its kind; a value is the JSON it parses as, else its text | `--config` |
| `show <kind>:<name> [--json]` | Prints the item, its steps included; `--json`: `{"item": {...}}` on one line | |
| `move <kind>:<name> <status> [--start-anyway]` | Moves its file and status, appending `{"from", "to"}` to its history; `--start-anyway`: a start by the person's decision, its reasons printed as `accepted: <reasons>` and kept in that entry | `--config` |
| `move <kind>:<name> <status> --repair --reason <text>` | The kind's `repair` move of an item with a step not done: `repair: <text>`, then the `moved:` line; the entry keeps `"repair": true` and the reason. Another move, or no step left: exit `1`; no reason, or with `--start-anyway`: exit `2` | `--config` |
| `set <kind>:<name> <field>=<value>...` | Sets fields; `kind`, `name`, `status`, `path` and `history` are never given | |
| `set <kind>:<name> --step <id> <field>=<value>...` | Sets fields of that step only: `set: <kind>:<name> step <id> <fields>`; the `id` is never set, a `status` must be a step status; an unknown step: exit `2` | `--config` |
| `steps-left <kind>:<name>` | `<id> <status>` of each step not done, in order: exit `1` when any is left, `0` (nothing printed) when none | `--config` |
| `steps-reset <kind>:<name> [--keep <id>...]` | Puts back to the first step status every done step not kept, its `base` and `sha` removed: `reset: <kind>:<name> <id> <done> -> <first>` each, or `reset: <kind>:<name> nothing`; a kept id that is no step: exit `2` | `--config` |
| `history <kind>:<name>` | One line per move: `<from> -> <to>`, then `; <field>: <value>` of the entry's other fields, sorted | |
| `list [--status <s>] [--kind <k>]` | `<kind>:<name> <status>` of each item, by the configuration's order of kinds and statuses, then name; an unknown kind, or a status of no kind: exit `2` | `--config` |
| `next` | The item to start next: the first item `eligible` passes among those of a kind with `start` rules in its first status, by the start `order`, then kind and name; `held: <kind>:<name>: <reasons>` for each held on the way, then `next: <kind>:<name>` (exit `0`) or `next: none` (exit `1`) | `--config` |
| `status [--works <json>] [--language <l>]` | The board (below) | `--config` |
| `repairs` | `<kind>:<name> <from> -> <to>: <reason>` of each move made by `--repair` | `--config` |
| `archive [--<kind>s]... [--days <n> [--today <yyyy-mm-dd>]]` | Moves to its kind's `archive` status every item in one of the rule's final statuses (`from`), of the kinds named (`--requests`, `--plans`: the configuration's kinds with an `s`) or of every kind with an `archive` rule: one `moved:` line each, then `archived: <kind> <n>, ...`. `--days`: only the items whose file git added at its present path more than `<n>` days before `--today` (default: the current date, UTC); the data root outside git: exit `2`. The commit is the caller's | `--config` |
| `drop <kind>:<name> [--reason <text>] [--by <substitute>]` | Moves the item to its kind's `drop` status, the reason and the substitute (`<name>` of the item's kind, or `<kind>:<name>`; the item itself or not a name: exit `2`) kept in the history entry as `reason` and `by` when given: the `moved:` line. With `--by`, every other item whose `after` or `notWith` names the dropped item names the substitute in its place, with the same kind of link (`required` or `suggested`): an item that already names the substitute keeps one entry, the stronger (`required` over `suggested`), and the substitute itself only loses the entry; one line per field changed, `moved: <kind>:<name> <after\|notWith> <dropped> -> <substitute>` (`-> none (the substitute itself)`), the keys as the item writes them. With no `--by`, the references stay | `--config` |
| `reached <status> --at <repository>=<rev>[,...] [--left] [--in <commit>] [--json]` | The items of the status right before `<status>` (in each kind that has it) that record at least one commit in `repos`, each in a repository named and held by its rev (the rev or an ancestor of it): `<kind>:<name>` lines, or `{"items": [...]}`; a repository is the repository's own name (`--repo-name`) or the path of a git repository, named by its folder. `--left`: after them, each other item of that status with why it stays, `<kind>:<name> stays: <why>` (`it records no commit (repos)`, `--at names no <repository>, where its commit <sha12> is`, `<repository> at <rev12> does not hold its commit <sha12>`), or `"left": [{"item", "why"}]` with `--json`. `--in <commit>`: the index as that commit holds it, read from git objects, not the files on disk (not a commit: exit `2`). Without either, the output is as before | `--config` |
| `eligible <kind>:<name>` | Whether it may start: `eligible: ...` (exit `0`), `ask: <kind>:<name>: <reasons>` (exit `3`), `refused: ...` lines (exit `1`); `warning: ...` lines never hold it | `--config` |
| `shape <commit> <kind>:<name>... [--to <status> \| --to <kind>=<status>]... [--set <field>]... [--edited \| --add] [--new-file <path>]... [--references <substitute>] [--repair] [--root-only]` | Whether the commit, on its one parent, is the move of those items alone: `shape: ok <sha> (<items>)`, or one `FAIL shape: ...` line per problem (exit `1`). `--to <status>`: every item ends there; `--set <field>`: that field may change, in the item or as a text in the history entry of the move (a drop's `reason` and `by`); `--to <kind>=<status>`: every item of that kind does (a move of several kinds, as an archive's); `--edited`: their files' content may change; `--add`: the items are new, in no index before the commit and in one after it with their files, nothing else changed (with `--edited` or `--set`: exit `2`); `--new-file`: a file, relative to the data root, the commit may add besides, absent before it (an archive's README); `--references <substitute>` (one item, a drop `--by <substitute>`; with several items or `--add`: exit `2`): other items, in any index of the data root, may change only in `after` and `notWith`, and exactly as that drop moves the references of the item to the substitute, every item that named it included; without it, any change to another item fails, as before; `--repair` (the commit of a `move --repair`): every item moves, and the history entry of its move holds `"repair": true` and a reason, a non-empty text (with `--add`, or `--set repair` or `--set reason`: exit `2`); without it, an entry holding either fails as any other field, as before; `--root-only`: a path outside the data root the commit changed is not judged (a version commit that carries the moves with other files), everything inside it is judged as without it | |
| `check` | Every index is well formed, each item recorded once; with `--config`, also its kind, status, path and file as the layout says: `check: ok <data root name>`, or `FAIL check: ...` lines on stderr (exit `1`) | |
| `merge-driver <base> <ours> <theirs> [<path>]` | The git merge driver of an index file; `<path>`, the file's path (`%P`), is accepted and ignored | |

| Option | What it does |
| --- | --- |
| `--root <data root>` | The data root; every command but `merge-driver` |
| `--config <file>` | The configuration (below) |
| `--dry-run` | Writes nothing: `add`, `move`, `set`, `steps-reset`, `archive` and `drop` print `would be ...`, `merge-driver` prints the merge; the others run as usual |
| `--hint <key>=<command>` | The command a hint names, `{spec}` and `{name}` replaced, printed as `hint: <command>`: `start` after `next: <kind>:<name>` (of `next` and of the board), `steps` after the lines of `steps-left` with steps left. With no `--hint`, no hint is printed |
| `--group <alias>` | The name the board gives the data root, its first line (default: the data root's folder name) |
| `--repo-name <name>` | The repository's own name, as `reached --at` and the items' `repos` name it (default: the folder name of the git repository holding the data root) |

## The configuration

A JSON file; nothing of it is in the code.

```json
{
  "kinds": {
    "request": {
      "statuses": ["to-do", "doing", "dev", "qa", "main", "dropped"],
      "file": "requests/{status}/{name}.md",
      "files": {"dropped": "archive/requests/{name}.md"},
      "start": {"running": ["doing"], "done": ["dev", "qa", "main"]}
    },
    "plan": {"statuses": ["planning", "promoted", "dropped"], "file": "plans/{status}/{name}.md"}
  }
}
```

| Key | What it says |
| --- | --- |
| `statuses` | The statuses of the kind, in order; the first is where `add` records an item and where a start starts from |
| `file` | Where an item's file lives, relative to the data root, with `{name}` and optionally `{status}`; its first folder, a fixed name, is the collection whose `index.json` records it |
| `files` | The same for given statuses, over `file`: a move there takes the item to that collection's index |
| `start` | The rules of `eligible` (optional): `running`, the statuses of an item at work; `done`, those where a predecessor counts as reached; `order` (optional), the fields that order the candidates of `next`, ascending, an item missing one after those that have it |
| `steps` | The statuses of a step (optional), in order: the first is where `steps-reset` puts a step back, the last is done |
| `repair` | The move of `move --repair` (optional): `from`, the statuses it leaves; `to`, where it goes |
| `archive` | The move of `archive` (optional): `from`, the final statuses; `status`, where it goes |
| `drop` | The status `drop` moves an item to (optional) |
| `labels` | At the top, optional: `{"<language>": {"<word>": "<translation>"}}`, the words of the board (the statuses, `works`, `unknown`, `next`, `none`) for `status --language` |

## Steps

A request item may hold `steps`: an ordered list of objects, each with an `id`, a `status` (one of the kind's `steps`)
and, once started or done, `base` and `sha` (lists of `{"name": <path name>, "sha": <commit>}`). `set --step` sets the
fields of one, `steps-left` lists those not done, `steps-reset` puts done ones back.

## The board

`status` prints the data root's name (or `--group`), then each kind of the configuration and, under it, each of its
statuses with its count, `<status> (<n>)`, and its items, `<name>`, each level indented by two more spaces, followed by `works: <work>, ...` when
`--works` links works to it. `--works` is either a JSON object `{"<work>": "<kind>:<name>"}` or a list, one entry per
work, `[{"work": "<work>", "request": "<kind>:<name>", "clones": ["<path>", ...], "sessions": ["<name>", ...]}]`, as
`workbranch index status` gives it: `work` and `request` required texts, `clones` and `sessions` optional lists of
texts, other keys ignored; anything else is a usage error (exit 2) naming both forms. A work whose entry has sessions
reads `<work> (<session>, ...)`; with none, `<work>`, as in the object form. A work linked to an item not in the index
is the line `unknown <kind>:<name>  works: <work>`. The last line is `next: <kind>:<name>` or `next: none`,
with the `start` hint after it. `--language <l>`: the words in the configuration's `labels` for `<l>`, the others as
they are.

## Whether an item may start

An item starts from the first status of its kind, with `ready` true. Its field `after` names its predecessors and
`notWith` the items it must not run with, each an object `{"<kind>:<name>" or "<name>": "required" | "suggested"}`.

- A `required` predecessor not in a `done` status, or a `required` `notWith` in a `running` status (named in either
  item's `notWith`), holds the start: exit `3`, only the person's decision starts it (`move ... --start-anyway`).
- The same with `suggested`: a `warning: ...` line, never a hold.
- Not in the first status, `ready` not true, a malformed `after` or `notWith`, or one naming an item not in the index:
  refused, exit `1`; `--start-anyway` does not start it either.

## The merge driver

`./index/index-driver.sh` is a bash library its caller sources; its functions take every place and program as
arguments. git merges an index with the driver when a `.gitattributes` line names it
(`requests/index.json merge=json-index`).

Each function takes, before its arguments, an optional `--name <name>`: the name of the driver, the one the
`.gitattributes` lines of the repository use. With none it is `json-index`, and the functions behave as they did before
the name was an input. An empty name, or `--name` with no value: exit `2`, a `usage:` line on stderr.

| Function | What it does |
| --- | --- |
| `index_driver_configure [--name <name>] <path> <index program>` | Sets `merge.<name>.name` and `merge.<name>.driver` in the path's own git configuration: `python3 -I -B '<index program>' merge-driver %O %A %B`; with `--name` given, `... merge-driver %O %A %B %P` |
| `index_driver_require [--name <name>] <path> <how to fix> <rev>...` | With no driver of that name configured: exit `1`, `refused: merge.<name>.driver is not configured: <how to fix>`, when a file merged by the driver changed on either side of a merge of a rev into `HEAD` |
| `index_check_changed [--name <name>] <path> <index program> <before> <after>` | Runs `check` on the data root of each index merged by the driver of that name that changed from `before` to `after`; exit `1` naming each one that fails |

The merge is three-way, by item (kind and name) and, for an item changed on both sides, by field: a side that kept the
base's value takes the other's. The same field changed differently on both sides, or an item deleted on one side and
changed on the other, is a conflict: `<ours>` is left as it was, the conflicts printed on stderr, exit `1`.

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Success |
| `1` | A refusal or a failed check; a conflict of `merge-driver`; `steps-left` with a step left; `next` with none |
| `2` | A usage or input error, an item that is not in the index included |
| `3` | `eligible`: held only by the person's decision |

## Examples

```sh
python3 -I -B ./index/index.py --root ./data --config ./index.json add request billing-export ready=true
python3 -I -B ./index/index.py --root ./data --config ./index.json eligible request:billing-export
python3 -I -B ./index/index.py --root ./data --config ./index.json move request:billing-export doing --start-anyway
python3 -I -B ./index/index.py --root ./data shape 3f2a9c1 request:billing-export --to doing
python3 -I -B ./index/index.py --root ./data --config ./index.json set request:billing-export --step s1 status=done
python3 -I -B ./index/index.py --root ./data --config ./index.json --hint 'start=/request {name}' next
python3 -I -B ./index/index.py --root ./data --config ./index.json reached main --at billing-api=v1.2.0-rc.1
```

## Given to `./workbranch/`

It answers the contract of the programs `index_py` and `index_driver_lib` of
[./docs/guide/workbranch.md](workbranch.md): give `./index/index.py` as `index_py`, its configuration file as the
profile's `index_config` (passed as `--config <file>` before each command), and `./index/index-driver.sh` as
`index_driver_lib`. The scenarios of `./workbranch/` run with them: `bash ./workbranch/tests/test-real-components.sh`.

## External programs

| Program | Contract |
| --- | --- |
| `python3` | 3.9 or later |
| `git` | On the `PATH`; `shape` reads git objects only (`rev-parse`, `rev-list`, `ls-tree`, `show`, `diff-tree`), `reached` reads `rev-parse` and `merge-base --is-ancestor`, `archive --days` reads `log`; the driver library reads `config`, `merge-base`, `diff`, `check-attr` and writes only `merge.<name>.*` (`merge.json-index.*` by default) of the path's own configuration |
| `bash` | On the `PATH`, to source `./index/index-driver.sh` |

## Its tests

```sh
bash ./index/tests/test-index.sh --tmp <folder> [--only <name>]  # <folder>: an existing folder outside this one
TMPDIR=<folder> python3 ./index/tests/test_<module>.py           # the tests of one module
```

The folder is required, with no fallback: with none, `./index/tests/fixtures/support.py` stops with exit 2 naming
`TMPDIR`. git stops at that folder (`GIT_CEILING_DIRECTORIES`, set by the runner and by
`./index/tests/fixtures/support.py`), so a test's git never reaches the repository that holds this folder; stopped by a
signal, the runner ends its tests first ([./docs/testing.md](../testing.md)).
