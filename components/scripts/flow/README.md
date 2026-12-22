# flow

The git flow program: it holds the table of a flow (its permanent branches, its work branch types and the base of
each) and answers from it what may happen to a branch. The table is an input, a JSON file given by its path: the
program holds no flow of its own.

- The type of a branch: `permanent`, its work type, or refused for a name of no type.
- Whether a work branch may be created: never a permanent branch or a name of no type.
- Where a work branch starts: the base of its type and that base's tip, on the remote's tracking ref or locally.
- Whether a commit is accepted: the branch is a work branch and its recorded base is the base of its type.
- Whether a push is accepted: never forced, and with the locks only the branch itself.

It answers the contract of the git flow program [./workbranch/](../workbranch/README.md) is given
(`common.flow` there, played in its tests by `./workbranch/tests/standins/git_flow.py`). A caller that runs the
program with the five commands of that contract and no table is given a launcher: `bind` writes one, bound to a
table.

How to run it: [./docs/guide/flow.md](../docs/guide/flow.md).

## What it holds

| File | What it is |
| --- | --- |
| `./flow/flow.py` | The entry: one file, standard library only |
| `./flow/test-flow.sh` | Its tests: scenarios on a throwaway repository (`billing-api`), and the same calls given to a bound launcher and to the stand-in of `./workbranch/` |

## Not met yet

What the rules of [./docs/architecture.md](../docs/architecture.md) and
[./docs/components.md](../docs/components.md) ask and this component does not do yet:

- A launcher written by `bind` holds the absolute paths of the entry and of the table: moved, either one is no longer
  found, and the launcher is bound again.
- `--by` and `--kind` are taken because the contract gives them; the table holds no rule on them.
- Its tests create their throwaway repositories with `mktemp -d` in `${TMPDIR:-/tmp}`: they stay inside `./tmp/` only
  when the caller sets `TMPDIR` to a folder there. Its last scenario reads the stand-in of `./workbranch/` beside it,
  so it fails when the component is copied without it.
