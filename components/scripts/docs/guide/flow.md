# flow.py

What it is and why: [./flow/README.md](../../flow/README.md). Its full usage is its `--help`.

## Run it

```sh
python3 -I ./flow/flow.py --table <file> [--dry-run] <command> [<arguments>]
```

| Command | What it answers |
| --- | --- |
| `type <branch>` | Prints `permanent` or the branch's work type; a name of no type is refused |
| `check-create --by <who> --kind <kind> <branch>` | A work branch may be created; a permanent branch or a name of no type is refused |
| `start --repo <repo> --remote <remote> --kind <kind> <branch>` | Prints `<base> <start sha> tip`: the base of the branch's type and its tip, `refs/remotes/<remote>/<base>` in `<repo>`, or `refs/heads/<base>` for an empty remote |
| `check-commit --repo <repo> <branch> <base>` | The branch is a work branch and `<base>` is the base of its type |
| `check-push --repo <repo> [--locks] <branch> <remote ref> <remote sha> <local sha>` | Never a force: the remote sha is in the local one (all zeros on either side, a creation or a deletion, passes); with `--locks` only `refs/heads/<branch>` is pushed. It reads no table: `--table` may be left out |
| `bind <launcher>` | Writes `<launcher>`, a Python file that runs the entry with `--table <file>` and its own arguments |

The check commands print nothing when they accept. `--by` and `--kind` are taken as the contract gives them; the
table holds no rule on them. `--dry-run`: every command but `bind` only reads and runs as usual; `bind` prints what it
would write and writes nothing. `bind` refuses a path that exists with other content, and says `unchanged` for one
that holds the same launcher.

## The table

A JSON file, the only place a flow is written. Every key is required; an unknown key is refused, so a typo never
drops a rule.

```json
{
  "permanent": ["developer", "qa", "main"],
  "types": {"feat": "developer", "fix": "developer", "hotfix": "main"},
  "slug": "^[a-z0-9][a-z0-9._-]*$"
}
```

| Key | What it holds |
| --- | --- |
| `permanent` | The branches that are never work branches |
| `types` | Each work branch type and its base, a permanent branch; a work branch is named `<type>/<slug>` |
| `slug` | The regular expression the whole slug matches |

A name git refuses as a branch (`git check-ref-format`) has no type, whatever the slug allows.

## Give it to `workbranch`

`./workbranch/` runs its git flow as `python3 -I -B <git_flow> <command> ...`, with no table. Bind a launcher to the
table once and give its path as `git_flow`:

```sh
python3 -I ./flow/flow.py --table ~/scratch/flow.json bind ~/scratch/git_flow.py
python3 -I -B ~/scratch/git_flow.py type feat/billing-api   # prints feat
```

## What it prints

One line for `type` and `start`, nothing for an accepted check; a refusal on stderr as `refused: <reason>`, a usage
or environment error as `error: <reason>`. The same input gives the same output, with no clock and no environment in
it.

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Yes: the answer is printed, or the check accepts |
| `1` | Refused, with the reason |
| `2` | A usage or environment error: a missing or invalid table, a wrong argument, a repository that is not one |

## Examples

```sh
python3 -I ./flow/flow.py --table ~/scratch/flow.json type hotfix/acme                     # prints hotfix
python3 -I ./flow/flow.py --table ~/scratch/flow.json start --repo ~/scratch/billing-api --remote origin --kind project feat/billing-api
python3 -I ./flow/flow.py --table ~/scratch/flow.json check-commit --repo ~/scratch/billing-api feat/billing-api main  # refused
```

## External programs

| Program | Contract |
| --- | --- |
| `python3` | 3.8 or later; a launcher runs the entry with the interpreter that runs the launcher |
| `git` | On the `PATH`; read only on `<repo>`: `rev-parse` (`start`, and whether `<repo>` is a repository), `merge-base --is-ancestor` (`check-push`) |

## Its tests

```sh
bash ./flow/test-flow.sh --tmp <folder>  # <folder>: an existing folder outside this one
```
