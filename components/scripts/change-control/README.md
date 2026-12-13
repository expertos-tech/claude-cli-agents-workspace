# change-control

The product's central script: from the diff of a change in a git repository, and from it alone, it says the same way
every time what the change needs. Whoever acts on a change acts on what it says, not on its own judgment of what the
change needs ([./docs/testing.md](../docs/testing.md)).

- It names the kind of each changed file and the checks of that kind (Markdown, source code, configuration, and the
  kinds nobody listed).
- It decides which tests run, each with why, and says WRITE A TEST for a changed source no test covers.
- It finds where each addition or change is used: its dependents (sections cited, call sites, importers, readers).
- It finds what the change broke: a reference to a deleted or renamed path, section or option.
- It finds the conflicts to read of a new or changed rule (the other rules on the same subject) and of a new or changed
  script (the other scripts of the same name or that define a function it adds).
- It runs before the tests and before the commit of a change, and once before a merge, against the base branch, for
  all the work of the branch; again after a merge conflict is resolved.

How to run it: [./docs/guide/change-control.md](../docs/guide/change-control.md).

## What it holds

| File | What it is |
| --- | --- |
| `./change-control/change-control.py` | The entry: one file, standard library only |
| `./change-control/test-change-control.sh` | Its tests: scenarios on throwaway repositories (`acme`, `billing-api`) |

## Its requirements

The requirements it was built to, each checked against the code and its tests.

| # | Requirement | Where it is met |
| --- | --- | --- |
| 1 | A logical lock: whoever acts on a change acts on what it says, not on its own judgment | `NOTHING ELSE`; [./docs/testing.md](../docs/testing.md) |
| 2 | The kind of each change and the checks of the platform that run on it: Markdown, source code, configuration, and the kinds nobody listed | `CHANGES` (the kind and roles), `CHECKS` (the checks it runs, the lint command of each kind, `checks` of `--config`) |
| 3 | Which tests run, returned as instructions | `TESTS`, each with why; `WRITE A TEST`; the package's own runner |
| 4 | Where each addition or change is used: its dependents | `DEPENDENTS` |
| 5 | A new or changed rule: its conflicts with the other rules; a new or changed script: the same | `DEPENDENTS`, the conflicts to read: the candidates found by subject, name and function (below) |
| 6 | Deterministic and precise, so that a model neither forgets something nor tests more than it needs | Sorted output with no clock or environment; the scenario `deterministic` |
| 7 | It runs during the work, before the tests and before the commit, and says what to test | The default mode, the working tree against `HEAD` |
| 8 | At a merge it runs first, once, against the base branch, and again after a conflict is resolved | `--base <ref>`; the check of conflict markers |
| 9 | The deterministic intelligence of every session, like an IDE | A program any session calls with one line; nothing wires it into a session from this folder |
| 10 | Built alone, as an external program independent of any workspace, proven by crossing real changes of a repository, as one single script | One file, standard library only; the proof on real changes is not recorded in this folder (below) |
| 11 | Agents are told to call it with one short line | [./docs/testing.md](../docs/testing.md) "The line for agents" |

## Not met yet

What the rules of [./docs/architecture.md](../docs/architecture.md) and
[./docs/components.md](../docs/components.md) and its requirements ask and this component does not do yet:

- Requirement 5: it finds the candidates of a conflict, not the conflict itself. Two rules on the same subject are
  listed, with a mark when one line negates and the other does not; whether they contradict is read by a person or an
  agent. A script's conflicts are only those of a file name and of a top-level function it adds.
- Requirement 10: its proof on real commits of a repository (`--commit <rev>` over a range of a real history, each
  report checked) is not recorded in this folder.
