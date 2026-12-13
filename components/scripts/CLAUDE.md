# Standalone scripts

You maintain the standalone scripts of this folder: an external product, independent of any repository that holds
this folder. Its rules:

@README.md

- Only the rules of this folder apply here. A `CLAUDE.md`, rule, skill or hook of a folder above this one belongs to
  another product (the repository that holds this folder): ignore it.
- Read and write only inside this folder, but the throwaway repositories of the tests and, read only, a repository the
  task names.
- End each change with what changed, the tests you ran and their result: `bash <folder>/test-<name>.sh` of each
  script changed (`bash change-control/test-change-control.sh`), `bash workbranch/tests/test-workbranch.sh` for the
  `workbranch/` package.
