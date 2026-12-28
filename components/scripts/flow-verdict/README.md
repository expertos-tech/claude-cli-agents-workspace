# flow-verdict

The flow's verdict on a git command line: whether it moves a permanent branch or a tag, and whether the flow allows
that for the kinds of repository given. A caller (a guard before a command runs, a git facade) asks it before the line
runs and acts on its exit code.

- The permanent branches come from the flow's table, the file the flow program ([./flow/](../flow/README.md)) is
  given; the tags judged and the moves allowed, from the verdict's rules, a JSON file of its own. Both are inputs: the
  script holds no branch name and no rule of a flow.
- It reads the line as a shell would split it: several commands, `cd`, `git -C` and `-c`, aliases, `sh -c`, wrappers
  and here-documents. It finds each move: a push, a fetch into a local ref, a reset, a branch or tag created, forced,
  deleted or renamed, a commit, merge, pull, rebase, cherry-pick, revert or `am` on a permanent branch, `update-ref`,
  a history rewrite.
- Each move is allowed when a rule allows its action on its ref for one of the kinds given (`root`, `clone`: the
  caller's names); otherwise the line is refused, with one reason per move.
- A git command that may move a ref and that it cannot read (a variable, a substitution, `xargs`, a folder it cannot
  tell, another repository, `--git-dir`) is refused: a guard against mistakes, not against a hostile line.
- Read-only: it runs nothing but `git` reading the repository.
- It sees only the local refs: for a push with `--mirror` or `--prune` it names the local branches and tags and the
  permanent branches the table writes without a wildcard, never a ref that exists only on the remote.

How to run it: [./docs/guide/flow-verdict.md](../docs/guide/flow-verdict.md).

## What it holds

Its entry, `./flow-verdict/flow-verdict.py`, the command line a caller runs by its path, and behind it a Python
package, `flow_verdict`, one module per responsibility ("Libraries"). Standard library only. The package has a folder
of its own beside the entry, `./flow-verdict/flow_verdict/`: the component's folder name holds a hyphen, which no
package name takes, so the entry puts its own folder on `sys.path` and imports `flow_verdict` from there.

| File | What it is |
| --- | --- |
| `./flow-verdict/flow-verdict.py` | The entry: its usage (`--help`), the reading of its arguments, the report printed as text or JSON, the exit codes |
| `./flow-verdict/flow_verdict/` | The libraries, a Python package, each module usable alone ("Libraries") |
| `./flow-verdict/test-flow-verdict.sh` | Its tests: scenarios on a throwaway repository (`acme`, `billing-api`) |

## Libraries

Each module takes what it works on as parameters (a line, the folder it starts in, a `repo.Repo`, the table
`table.load_table` reads, the kinds given) and imports only the modules above it in this table, never the entry. Its
docstring says what it does and how to use it alone, with an example.

| Module | What it does | Main functions |
| --- | --- | --- |
| `common` | The errors of a verdict: a usage error (exit `2`) and a git command it cannot read (refused); the test of a word that holds a variable or a substitution | `Usage`, `Unclear`, `clear`, `UNREADABLE`, `MAX_DEPTH` |
| `table` | The flow's table and the verdict's rules, read and checked; whether a rule allows a move for one of the kinds given | `load_table`, `allowed`, `matches`, `is_glob` |
| `repo` | The repository judged, read with git, each answer read once: its folders, its configuration with the `-c` values first, its current branch, its branches, tags and refs | `Repo`, `git_dir` |
| `line` | The git commands of a shell line in line order, each with the folder it runs in: separators, `( )` groups, `cd` and `pushd`, here-documents skipped, wrappers removed, `sh -c` read again | `walk`, `tokens`, `unwrap`, `drop_heredocs` |
| `options` | Which git commands may move a ref, the options of each that take a value or only list, and the arguments of a command split into flags, operands and paths | `MOVERS`, `VALUED`, `BRANCH_LIST`, `TAG_LIST`, `Options` |
| `moves` | The moves of one git command: each branch or tag it creates, moves, forces or deletes, here or on a remote, the current branch followed along the line | `Command` (`run`, `push`, `refspec`, `fetch`, `pull`, `merge`, `rebase`, `reset`, `branch_command`, `tag`, `update_ref`, `rewrite`...) |
| `report` | The report as the text the command prints, and one move in words | `render`, `describe` |
| `judgement` | The verdict on a line: the moves of each git command (its aliases followed, the global options of git read), kept when the flow judges their ref, each allowed or refused, with the reasons | `judge`, `judge_git`, `git_globals` |

To use one alone, put `./flow-verdict/` on `sys.path` and import the module: only the modules it needs load and
nothing runs on import. Git runs only through `repo` (`moves` and `judgement` read the repository through it), and
only to read; `line`, `options`, `table` and `report` never run it:

```python
import sys

sys.path.insert(0, '/opt/scripts/flow-verdict')  # the folder that holds ./flow_verdict/
from flow_verdict.judgement import judge
from flow_verdict.line import walk
from flow_verdict.repo import Repo
from flow_verdict.report import render
from flow_verdict.table import load_table

for argv, folder, xargs in walk('cd docs && git push origin main', '/srv/acme'):
    print(argv, folder)  # what the line runs, with no repository read
table = load_table('/srv/acme/flow.json', '/srv/acme/verdict.json')
report = judge('git merge --ff-only feat/billing-api', Repo('/srv/acme'), table, ['root'])
print(render(report))
```

A table or rules that are not valid raise `common.Usage`, as does a folder that is no repository (`Repo`); a git
command it cannot read is a reason of the verdict, not an exception of `judge`. Copied elsewhere, the component is its
folder: the entry and `./flow_verdict/` together.

## Not met yet

Nothing: it meets the rules of [./docs/architecture.md](../docs/architecture.md) and
[./docs/components.md](../docs/components.md).
