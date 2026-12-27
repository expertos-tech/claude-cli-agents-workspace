# repo-marks

Return points of a folder of git repositories, kept by git. A test, a rehearsal or a harness builds its repositories
once, marks them, and after every case brings them back to the mark by git: no repository is built again, no folder is
copied.

- A **mark** covers children of a folder (the root): its **targets**, the children given, else every child. It keeps,
  in a **store** (one bare repository outside the root, where no gc runs by itself), for every repository below the
  targets: every ref with its sha, the symbolic refs, every object (reachable or not), the files of its git folder
  (config, `HEAD`, hooks, `info/`, reflogs, a merge left half done), its index; and every other path below the targets:
  files with their content and mode, symbolic links, folders with their mode, empty ones too.
- **back** brings the targets back to a mark by git: the repositories the mark lacks (a case's clones, a nested clone,
  a worktree) removed; in each marked repository the objects a case wrote removed and those it lost (a `gc --prune`)
  fetched from the store, every ref moved back to its saved sha and every ref the mark lacks deleted (the case's
  branches and tags, in the local repository and in its remote) in `update-ref` transactions, a ref lock a case left
  removed first, the git folder's files and the index as marked; a repository gone made again from the store; then every other path made equal to the mark.
  It ends with the check.
- **check** says how the targets differ from a mark: refs, symbolic refs, the git folder's files, status, index,
  marked objects missing, and every other path (kind, mode, content).
- A mark of the whole root also owns the root: a child the mark lacks is removed by back and named by check.
- Every restore runs git with no hook (`core.hooksPath=/dev/null`), no automatic gc and no global configuration, and
  names each repository by its git folder: a broken one fails, git never walks up to a repository holding it.

How to run it: [./docs/guide/repo-marks.md](../docs/guide/repo-marks.md).

## What it holds

| File | What it is |
| --- | --- |
| `./repo-marks/repo-marks.py` | The entry: `init`, `mark`, `back`, `check`, `drop`, `list` |
| `./repo-marks/marks.py` | The operations the entry runs, and `Pair` / `case()`, the pattern of a Python test |
| `./repo-marks/marks_git.py` | How git runs: one program, no hook, no gc, no global configuration |
| `./repo-marks/marks_store.py` | The store: init, blobs in and out, the state commit, the refs of a mark, drop, list, objects copied between two repositories |
| `./repo-marks/marks_repo.py` | One repository: what is kept of it, and how it is brought back by git |
| `./repo-marks/marks_files.py` | The paths outside git: what a folder holds and how it is made equal again; no git needed |
| `./repo-marks/marks_check.py` | The fingerprint of the targets and the lines of its differences |
| `./repo-marks/pair.sh` | The pattern of a bash test: `pair_case`, `pair_branch`, `pair_back` |
| `./repo-marks/test-repo-marks.sh` | Its tests: `tests/test_units.py` (no git) and `tests/test_marks.py`, one pair of repositories per test class |

## The pattern of every new test

A test never builds a repository per case. It builds its world once (a local repository and its bare remote, or what
it needs), marks it, and runs each case on it:

1. **Built once**: the first case builds the world and marks it; every later case finds it at the mark.
2. **Saved sha, new branch**: the case keeps the sha it starts from and works on a new branch from it, committing and
   pushing into the local remote as it needs.
3. **Back by git**: after the case, every ref goes back to its saved sha and the case's branches are deleted, local and
   remote; files, config and hooks as marked; then the check. A difference left fails the case.
4. **Another machine** is a commit written on the remote by `commit-tree` and `update-ref`, never a second clone.
5. One world per test class (Python) or per suite (bash), never one per test.

In a bash suite, with `./repo-marks/pair.sh` (the store is `<root>.marks.git`, beside the root):

```bash
. components/scripts/repo-marks/pair.sh
W="$WORK/world" R="$WORK/world/acme" O="$WORK/world/acme.git"   # constants: the builder only builds
build_pair() {
  git init -q --bare -b main "$O" && git init -q -b main "$R" && echo one >"$R/a.txt" &&
    git -C "$R" add a.txt && git -C "$R" commit -qm one &&
    git -C "$R" remote add origin "$O" && git -C "$R" push -q -u origin main
}
pair_case "$W" base build_pair     # built and marked the first time; later, back by git to the mark
pair_branch "$R" "case-$CASE"      # PAIR_SHA: the saved sha; the case's branch, pushed with its upstream
# ... the case
pair_back "$W" base                # every ref to its saved sha, the case's branches gone, checked
```

In a Python test, with `marks.Pair` and `marks.case()` (this folder on `sys.path`):

```python
import marks

class BillingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pair = marks.Pair(os.path.join(cls.base, 'world'), build)  # build(root) makes acme and acme.git

    def test_push(self):
        marks.case(self, self.pair)   # at the mark; brought back when the test ends, passed or failed
        saved = self.pair.branch(os.path.join(self.pair.root, 'acme'), 'case-push')
        ...                           # the case
```

## The libraries, each usable alone

Put this folder on `sys.path` and import the module; each takes its places and programs as arguments.

| Module | Use it alone for | Functions |
| --- | --- | --- |
| `marks` | The operations, as the entry runs them | `init`, `mark`, `back`, `check`, `drop`, `names`; `Pair` (`ready`, `branch`, `back`), `case` |
| `marks_files` | Snapshots of plain folders, no git: read a folder into entries, make it equal to them again with the blobs kept anywhere (a dict will do) | `blob_id`, `scan`, `listing`, `describe`, `apply`, `remove_tree`, `touch` |
| `marks_store` | A store of blobs and refs in a bare repository; objects copied from one repository to another | `init_store`, `write_blobs`, `blobs`, `write_state`, `read_state`, `names`, `drop`, `copy_objects`, `lacking` |
| `marks_repo` | Reading one repository (refs, objects, the git folder's files, index, status) and bringing its refs back in one transaction | `find_repos`, `read_refs`, `read_repo`, `observe`, `restore_refs`, `restore`, `remake` |
| `marks_check` | Comparing two fingerprints, no git | `fingerprint`, `differences` |
| `marks_git` | Running git with no hook, no gc, no global configuration | `Git` (`run`, `out`, `ok`), `MarkError` |

```python
import marks_files

entries = marks_files.describe(top, marks_files.listing(top))           # a folder read
data = {e[2]: marks_files.content(f'{top}/{r}', e[0]) for r, e in entries.items() if e[2]}
...                                                                      # the folder changed
now = marks_files.describe(top, marks_files.listing(top))
marks_files.apply(top, entries, now, lambda ids: {i: data[i] for i in ids})  # equal again
```

## Not met yet

What the rules of [./docs/architecture.md](../docs/architecture.md) and
[./docs/components.md](../docs/components.md) ask and this component does not do yet, and its limits:

- Its libraries are meant to be imported alone, as above; [./docs/components.md](../docs/components.md) says a
  component's library is never imported from outside it.
- A folder holding a `.git` file (a linked worktree, a submodule's work tree) is not a repository for a mark: its files,
  the `.git` file among them, are kept as plain files.
- A symbolic ref whose target does not exist is not seen (`for-each-ref` leaves it out). Repositories in the reftable
  format are not supported; a sha256 world needs a sha256 store.
- The object files of a repository are not kept exactly: back removes those the mark lacks and brings the marked
  objects the repository lacks in a new pack, so after a `gc` the files differ while every marked object is there.
- A path holding a newline cannot be marked.
