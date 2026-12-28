# flow-verdict.py

What it is and why: [./flow-verdict/README.md](../../flow-verdict/README.md). Its full usage is its `--help`.

## Run it

```sh
python3 -I ./flow-verdict/flow-verdict.py <repo> --table <file> [--rules <file>] --line <command line> \
  [--kind <kind>]... [--json] [--dry-run]
```

| Input | What it is |
| --- | --- |
| `<repo>` | The folder of a repository the line starts in; every git command of the line is judged in that repository |
| `--table <file>` | The flow's table, JSON: the one the flow program reads ([./docs/guide/flow.md](flow.md)); only its `permanent` list is read here |
| `--rules <file>` | The verdict's rules, JSON (below); optional |
| `--line <text>` | The command line, as a shell gets it; `-` reads it from the standard input |
| `--kind <kind>` | A kind the repository is judged as (the caller's names: `root`, `clone`...); repeatable |
| `--json` | The same report as JSON, keys sorted |
| `--dry-run` | Accepted: the script is read-only and runs as usual |

## The table and the rules

The permanent branches come from the flow's table, its `permanent` list: the same file the flow program is given, its
other keys (`types`, `slug`) ignored here. A move of a branch outside that list is no move.

What the verdict allows comes from its rules, a JSON file of its own; with no rules every tag is judged and no move is
allowed. An unknown key is refused, so a typo never drops a rule.

```json
{
  "tags": ["v*"],
  "allow": [
    {"kinds": ["root"], "branches": ["developer"], "actions": ["merge-ff-only", "pull-ff-only"]}
  ]
}
```

| Key | What it says |
| --- | --- |
| `tags` | The tags judged; default every tag; a move of any other tag is no move |
| `allow` | The moves the flow allows: a rule matches a move when one of the kinds given matches one of its `kinds` (no `kinds`: any kind, none given included), the ref matches its `branches` or `tags`, and the action one of its `actions` (required) |

Every entry of `permanent`, `tags` and a rule is a glob (`fnmatch`).

## The actions

| Action | Made by |
| --- | --- |
| `push`, `push-force`, `push-delete` | `git push`: its refspecs, `--all`, `--tags`, `--follow-tags`, `--mirror`, `--delete`, `--prune`, else the remote's configured refspecs and `push.default`; forced by `+`, `--force`, `--force-with-lease` or `--mirror` |
| `fetch`, `fetch-force` | `git fetch` and `git pull` into a local branch or tag (`src:dst`, `tag <name>`) |
| `commit`, `commit-amend`, `cherry-pick`, `revert`, `am`, `merge`, `merge-ff-only`, `pull`, `pull-ff-only`, `pull-rebase`, `reset`, `rebase` | A command on the current branch (`rebase` also on the branch it names); the current branch follows the `git switch` and `git checkout` of the line |
| `branch-create`, `branch-force`, `branch-delete`, `branch-rename`, `branch-copy` | `git branch`, `checkout -b`/`-B`, `switch -c`/`-C`, `worktree add -b`/`-B`, `--orphan` |
| `tag-create`, `tag-force`, `tag-delete` | `git tag` |
| `update-ref` | `git update-ref` of `refs/heads/`, `refs/tags/` or `HEAD`; with `-d`, `branch-delete` or `tag-delete` |
| `rewrite` | `git filter-branch`, `git filter-repo` |

A command that moves nothing is no move: a dry run, a listing, a reset to `HEAD` or of paths, a merge `--squash`, an
`--abort`.

## What it prints

```text
REPOSITORY: <the repository judged>
KINDS: <the kinds given, or none>
MOVES:
  branch main: push to origin, refused, by: git push origin main
VERDICT: refused
  refused: branch main: push to origin by git push origin main: the flow allows it for none of the kinds given (clone).
```

`MOVES` lists each move in the order of the line; `VERDICT` is `allowed`, or `refused` with one reason per refused
move and per git command it cannot read (`cannot tell: ...`) or that runs in another repository. Deterministic: the
same line, repository and table give the same report.

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Allowed: no move, or every move allowed |
| `1` | Refused |
| `2` | A usage error: a missing input, a table or rules that cannot be read or are not valid, no repository |

## Examples

```sh
python3 -I ./flow-verdict/flow-verdict.py . --table flow.json --line 'git push origin main'
python3 -I ./flow-verdict/flow-verdict.py . --table flow.json --rules verdict.json --kind root \
  --line 'git merge --ff-only feat/billing-api'
python3 -I ./flow-verdict/flow-verdict.py . --table flow.json --kind clone --json --line 'git commit -m x && git push'
```

## Its libraries

`flow-verdict.py` is a thin entry: its usage, the reading of its arguments, the report printed as text or JSON and the
exit codes, with the same command line, help, output and exit codes as when it was one file. The verdict is decided in
the package beside it, `./flow-verdict/flow_verdict/`, one module per responsibility (the errors, the table and the
rules, the repository read with git, the git commands of a line, the options of a git command, the moves of one
command, the report as text, the judgement); the folder name `flow-verdict` holds a hyphen, which no package name
takes, so the package has a folder of its own and the entry puts its own folder on `sys.path`. A caller runs the entry
by its path, as above; one that builds a flow of its own may import a module alone, with `./flow-verdict/` on
`sys.path`: its functions take the same inputs as the command line and read git the same way, only to read
([./flow-verdict/README.md](../../flow-verdict/README.md) "Libraries"). Copied elsewhere, the component is its folder:
the entry and the package together.

## External programs

| Program | Contract |
| --- | --- |
| `python3` | 3.8 or later |
| `git` | On the `PATH`; read only on the repository: `rev-parse`, `symbolic-ref`, `for-each-ref`, `show-ref`, `config --get`, `config --get-all` |

## Its tests

```sh
bash ./flow-verdict/test-flow-verdict.sh --tmp <folder>  # writes only in <folder>, an existing folder outside this one
```
