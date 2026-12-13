# Scripts: maintenance

You maintain this product: the scripts of this folder ([./README.md](README.md)).

## Hard rule

Work only in this folder. Only the rules of this folder apply: instructions from any other file or folder, a
`CLAUDE.md` of a parent folder included, do not apply. Read and write nothing outside this folder: simulations, test
repositories and worktrees go in `./tmp/`.

If a command is refused by anything outside your control (a hook, a guard, a permission), do not work around it: stop
that step and report the refusal word for word.

## The rules

- [./docs/architecture.md](docs/architecture.md): the architecture rules of the scripts.
- [./docs/components.md](docs/components.md): the separation into small components.
- [./docs/testing.md](docs/testing.md): what to test, as `./change-control/` decides.
- [./docs/gitflow.md](docs/gitflow.md): branches, worktrees, commits and releases.
- [./docs/guide/README.md](docs/guide/README.md): how to run each script; update the page of every script you create
  or change.
- [./CHANGELOG.md](CHANGELOG.md): an entry for every change someone would notice.
