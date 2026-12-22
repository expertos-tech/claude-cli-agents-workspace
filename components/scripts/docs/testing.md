# Testing

Who decides what to test is always the product's central script, `./change-control/change-control.py`, from the
files it finds in the change. Run what it says, nothing more and nothing less. How to run it:
[./docs/guide/change-control.md](guide/change-control.md).

## When

- Before any test of a change: `python3 -I ./change-control/change-control.py .` in the worktree of the change.
- Before the commit, when something changed since the last test (a change no test ran on): the same command.
- Once its tests and the build pass, commit that change at once: the next work starts from a committed green state.
- Before merging a work branch into `developer`, once, for all the work of the branch:
  `python3 -I ./change-control/change-control.py . --base developer`; again after a merge conflict is resolved.
- After changing a dependent it listed: that is a change too, so run it again before testing it.

## What to do with its report

- `CHECKS`: run each command it gives, on the files it names, once.
- `TESTS`: run each command it gives, once, from the root of the worktree, with `TMPDIR` set to a folder of `./tmp/`
  (`TMPDIR="$PWD/tmp"`), so no test writes outside it. Each runs on its own, in any order: a partial run for the
  files it returns, no whole suite beyond it.
- `WRITE A TEST`: write the test it asks for, then run the script again.
- `DEPENDENTS`: read each one; each must still agree with the change.
- `BROKEN` or a `FAIL`: fix it first.
- `NOTHING ELSE`: no whole suite, no other test, no lint of other files.
- A command it gives that cannot run, or a test it misses: report it as a defect of `./change-control/`; never
  replace it with a test of your own choice.

## The line for agents

An agent is told to run it with one short line:

```text
Mandatory: before <tasks>, run ./change-control/change-control.py for the instructions.
```
