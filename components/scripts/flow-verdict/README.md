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

| File | What it is |
| --- | --- |
| `./flow-verdict/flow-verdict.py` | The entry: one file, standard library only |
| `./flow-verdict/test-flow-verdict.sh` | Its tests: scenarios on a throwaway repository (`acme`, `billing-api`) |

## Not met yet

Nothing: it meets the rules of [./docs/architecture.md](../docs/architecture.md) and
[./docs/components.md](../docs/components.md).
