# Changelog

The version history of the product, written by the product itself. Versions follow SemVer, `MAJOR.MINOR.PATCH`:

- `MAJOR`: a change that breaks a caller (an option, an output or an exit code a caller relies on).
- `MINOR`: a new capability.
- `PATCH`: a fix or an adjustment that does not change how it is used.

Every change someone would notice has an entry under `Unreleased`, written in the commit that makes the change. A
release turns `Unreleased` into its version ([./docs/gitflow.md](docs/gitflow.md)).

## Unreleased

### Added

- The product's own repository, with the branches `developer`, `qa` and `main`, and its git flow.
- The product's documentation: its architecture, its components, who decides what to test, and one guide page per
  script.
- `change-control`: what a change in a git repository needs, from its diff alone.
- `workbranch`: the work branch component and its command line, `./workbranch/workbranch.py`, on the layout a
  profile gives (where the data root lives, whether the root itself is cloned, the branch types accepted): open,
  status, run (the judge of place decides, the execution record keeps it), push, close, discard, start over, start a
  request (also by the person's decision), merged, drop with a reason, the index's arguments, the language setting
  and the git hooks, each with `--help`, `--dry-run` and the exit codes `0`, `1`, `2`.

### Changed

- `workbranch`: a start over never deletes the branch on the remote: that is a forced push, given as the exact
  command for a person; the deletion of a merged branch is a plain push, only while the remote holds the tip judged
  merged.
- `workbranch`: the remote's name, the request statuses, the home folder and the interpreter of the programs come
  from the input, never from a default, the code or the environment; the copy of the remote's data root goes into the
  repository's own git folder, never the system's temporary folder.
- `workbranch`: its tests write only in `./tmp/` of the product, with no `TMPDIR` to set, and remove what they wrote.
