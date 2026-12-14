# Testing

Who decides what to test is always the product's central script, `./change-control/change-control.py`, from the
files it finds in the change. Run what it says, nothing more and nothing less. How to run it:
[./docs/guide/change-control.md](guide/change-control.md).

## When

- Before testing a change and before committing it: `python3 -I ./change-control/change-control.py .` in the
  worktree of the change.
- Before merging a work branch into `developer`, once, for all the work of the branch:
  `python3 -I ./change-control/change-control.py . --base developer`; again after a merge conflict is resolved.
- After changing a dependent it listed: that is a change too, so run it again before testing it.

## What to do with its report

- `CHECKS`: run each command it gives, on the files it names, once.
- `TESTS`: run each command it gives, once, from the root of the worktree, with `TMPDIR` set to a folder of `./tmp/`
  (`TMPDIR="$PWD/tmp"`), so no test writes outside it.
- `WRITE A TEST`: write the test it asks for, then run the script again.
- `DEPENDENTS`: read each one; each must still agree with the change.
- `BROKEN` or a `FAIL`: fix it first.
- `NOTHING ELSE`: no whole suite, no other test, no lint of other files.
- A command it gives that cannot run, or a test it misses: report it as a defect of `./change-control/`; never
  replace it with a test of your own choice.

## A test keeps its git inside its own repositories

`TMPDIR` lies in `./tmp/` of the product, inside the product's own git work tree, so a git command a test runs in a
folder that is no repository would find the product's repository, or the worktree's, and commit there. Every test
prevents it:

- Its runner sets `GIT_CEILING_DIRECTORIES` to the folder holding the run's temporary folder, an absolute and real
  path (`cd <folder> && pwd -P`), and a fixture module that creates repositories (`./index/tests/fixtures/support.py`,
  `./workbranch/tests/helpers.py`) adds the folder holding its throwaway folders: git then fails with "not a git
  repository" outside the test's own repositories.
- Its git identity comes from the environment (`GIT_AUTHOR_NAME`...) or from `-c user.name=...` on the command, and
  its configuration is written with `git -C <its repository> config`; `GIT_CONFIG_GLOBAL=/dev/null` and
  `GIT_CONFIG_NOSYSTEM=1`, so no global or system configuration is read or written.
- A runner stopped by a signal (`INT`, `TERM`, `HUP`) ends the tests it started, with everything they run, before its
  `EXIT` trap removes its folder: a runner of shell scenarios stops between two of its commands; a runner of Python
  tests runs them in a process group of its own and ends that group.
- Never stop a running suite: let it end.

## The line for agents

An agent is told to run it with one short line:

```text
Mandatory: before <tasks>, run ./change-control/change-control.py for the instructions.
```
