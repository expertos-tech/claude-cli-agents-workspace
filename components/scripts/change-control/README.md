# change-control

The product's central script: from the diff of a change in a git repository, and from it alone, it says the same way
every time what the change needs. Whoever acts on a change acts on what it says, not on its own judgment of what the
change needs ([./docs/testing.md](../docs/testing.md)).

- It names the kind of each changed file and the checks of that kind (Markdown, source code, configuration, and the
  kinds nobody listed).
- It decides which tests run, each with why, and says WRITE A TEST for a changed source no test covers.
- It finds where each addition or change is used: its dependents (sections cited, call sites, importers, readers).
- It finds what the change broke: a reference to a deleted or renamed path, section or option.
- It runs before the tests and before the commit of a change, and once before a merge, against the base branch, for
  all the work of the branch; again after a merge conflict is resolved.

How to run it: [./docs/guide/change-control.md](../docs/guide/change-control.md).

## What it holds

| File | What it is |
| --- | --- |
| `./change-control/change-control.py` | The entry: one file, standard library only |
| `./change-control/test-change-control.sh` | Its tests: scenarios on throwaway repositories (`acme`, `billing-api`) |

## Not met yet

What the rules of [./docs/architecture.md](../docs/architecture.md) and
[./docs/components.md](../docs/components.md) ask and this component does not do yet:

- No `--dry-run` option: it is read-only, but the option is refused as a usage error.
- Its tests create their throwaway repositories with `mktemp -d`, in the system's temporary folder: they stay inside
  `./tmp/` only when the caller sets `TMPDIR` to a folder there.
- For a changed module of a package whose tests live in a `tests/` folder (`./workbranch/`), it names
  `python3 -m pytest <tests>/test_<module>.py`: a command that needs pytest, which is not a standard library module,
  and that skips the package's own runner. A `tests` rule of `--config` adds a command but cannot replace that one.
