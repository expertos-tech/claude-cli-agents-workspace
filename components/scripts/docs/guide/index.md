# index.py

What it is and what it holds: [./index/README.md](../../index/README.md). Its full usage is its `--help`.

## Run it

```sh
python3 -I -B ./index/index.py --root <data root> [--config <file>] [--dry-run] <command> [<argument>...]
python3 -I -B ./index/index.py [--dry-run] merge-driver <base> <ours> <theirs>
```

A data root is a folder; its collections are the folders right under it that hold an `index.json`
(`{"items": [...]}`). Each item is a file of the data root, recorded with its `kind`, `name`, `status`, `path`
(relative to the folder above the data root: `<data root name>/<file>`), `history` (its moves) and its own fields.

| Command | What it does | Needs |
| --- | --- | --- |
| `add <kind> <name> [<field>=<value>...]` | Records an item in the first status of its kind; a value is the JSON it parses as, else its text | `--config` |
| `show <kind>:<name> [--json]` | Prints the item; `--json`: `{"item": {...}}` on one line | |
| `move <kind>:<name> <status> [--start-anyway]` | Moves its file and status, appending `{"from", "to"}` to its history; `--start-anyway`: a start by the person's decision, its reasons printed as `accepted: <reasons>` and kept in that entry | `--config` |
| `set <kind>:<name> <field>=<value>...` | Sets fields; `kind`, `name`, `status`, `path` and `history` are never given | |
| `eligible <kind>:<name>` | Whether it may start: `eligible: ...` (exit `0`), `ask: <kind>:<name>: <reasons>` (exit `3`), `refused: ...` lines (exit `1`); `warning: ...` lines never hold it | `--config` |
| `shape <commit> <kind>:<name>... [--to <status>] [--set <field>]... [--edited]` | Whether the commit, on its one parent, is the move of those items alone: `shape: ok <sha> (<items>)`, or one `FAIL shape: ...` line per problem (exit `1`) | |
| `check` | Every index is well formed, each item recorded once; with `--config`, also its kind, status, path and file as the layout says: `check: ok <data root name>`, or `FAIL check: ...` lines on stderr (exit `1`) | |
| `merge-driver <base> <ours> <theirs>` | The git merge driver of an index file | |

| Option | What it does |
| --- | --- |
| `--root <data root>` | The data root; every command but `merge-driver` |
| `--config <file>` | The configuration (below) |
| `--dry-run` | Writes nothing: `add`, `move` and `set` print `would be ...`, `merge-driver` prints the merge; the others run as usual |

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
| `start` | The rules of `eligible` (optional): `running`, the statuses of an item at work; `done`, those where a predecessor counts as reached |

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
arguments. The driver is named `json-index`: git merges an index with it when a `.gitattributes` line names it
(`requests/index.json merge=json-index`).

| Function | What it does |
| --- | --- |
| `index_driver_configure <path> <index program>` | Sets `merge.json-index.name` and `merge.json-index.driver` (`python3 -I -B '<index program>' merge-driver %O %A %B`) in the path's own git configuration |
| `index_driver_require <path> <how to fix> <rev>...` | With no driver configured: exit `1`, `refused: merge.json-index.driver is not configured: <how to fix>`, when a file merged by the driver changed on either side of a merge of a rev into `HEAD` |
| `index_check_changed <path> <index program> <before> <after>` | Runs `check` on the data root of each index merged by the driver that changed from `before` to `after`; exit `1` naming each one that fails |

The merge is three-way, by item (kind and name) and, for an item changed on both sides, by field: a side that kept the
base's value takes the other's. The same field changed differently on both sides, or an item deleted on one side and
changed on the other, is a conflict: `<ours>` is left as it was, the conflicts printed on stderr, exit `1`.

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Success |
| `1` | A refusal or a failed check; a conflict of `merge-driver` |
| `2` | A usage or input error, an item that is not in the index included |
| `3` | `eligible`: held only by the person's decision |

## Examples

```sh
python3 -I -B ./index/index.py --root ./data --config ./index.json add request billing-export ready=true
python3 -I -B ./index/index.py --root ./data --config ./index.json eligible request:billing-export
python3 -I -B ./index/index.py --root ./data --config ./index.json move request:billing-export doing --start-anyway
python3 -I -B ./index/index.py --root ./data shape 3f2a9c1 request:billing-export --to doing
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
| `git` | On the `PATH`; `shape` reads git objects only (`rev-parse`, `rev-list`, `ls-tree`, `show`, `diff-tree`); the driver library reads `config`, `merge-base`, `diff`, `check-attr` and writes only `merge.json-index.*` of the path's own configuration |
| `bash` | On the `PATH`, to source `./index/index-driver.sh` |

## Its tests

```sh
TMPDIR="$PWD/tmp" bash ./index/tests/test-index.sh [--only <name>]  # from the root of the folder or of a worktree
TMPDIR="$PWD/tmp" python3 ./index/tests/test_<module>.py             # the tests of one module
```

With no `TMPDIR`, the tests write in the product's `./tmp/`.
