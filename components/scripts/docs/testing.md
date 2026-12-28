# Testing

What a change in this folder needs is decided as for any change of the repository that holds it, by that
repository's own rules. `./change-control/` is one of the scripts of this folder and decides nothing here.

## A runner writes only in the folder it is given

Every runner takes the folder it writes in as an input, `--tmp <folder>`, with no fallback: an existing folder outside
this one (`bash ./<component>/test-<name>.sh --tmp <folder>`, or `./<component>/tests/test-<name>.sh`). With none, a
folder that does not exist, or one inside this folder, it stops with exit 2 and writes nothing. It makes a folder of its
own there, sets `TMPDIR` to a folder inside it for everything the tests run, and removes it when it ends. The fixture
modules that create repositories (`./index/tests/fixtures/support.py`, `./workbranch/tests/helpers.py`,
`./repo-marks/tests/support.py`) and the Python tests of `./aiwp-cmds/`, run by themselves
(`./aiwp-cmds/tests/scratch.py`), take `TMPDIR` the same way: required, an existing folder outside the folder of their
code, else exit 2 naming it. Nothing is ever written inside this folder.

## A test keeps its git inside its own repositories

The folder a runner is given may lie inside a git work tree, so a git command a test runs in a folder that is no
repository would find that repository and commit there. Every test prevents it:

- Its runner sets `GIT_CEILING_DIRECTORIES` to the folder it is given (`--tmp`), which holds the run's temporary
  folder, an absolute and real path (`cd <folder> && pwd -P`), and a fixture module that creates repositories (`./index/tests/fixtures/support.py`,
  `./workbranch/tests/helpers.py`) adds the folder holding its throwaway folders: git then fails with "not a git
  repository" outside the test's own repositories.
- Its git identity comes from the environment (`GIT_AUTHOR_NAME`...) or from `-c user.name=...` on the command, and
  its configuration is written with `git -C <its repository> config`; `GIT_CONFIG_GLOBAL=/dev/null` and
  `GIT_CONFIG_NOSYSTEM=1`, so no global or system configuration is read or written.
- A runner stopped by a signal (`INT`, `TERM`, `HUP`) ends the tests it started, with everything they run, before its
  `EXIT` trap removes its folder: a runner of shell scenarios stops between two of its commands; a runner of Python
  tests runs them in a process group of its own and ends that group.
- Never stop a running suite: let it end.

## One world of repositories per suite, brought back by git

A test never makes a repository of its own: the repositories a suite needs (a local repository and its bare remote,
say) are built once, marked by [repo-marks](guide/repo-marks.md), and brought back to that mark by git before or after
every case, whatever the case did to them (its commits, pushes, branches, tags, configuration and files).

- A bash suite sources `./repo-marks/pair.sh`: `pair_case <root> <name> <builder>` builds and marks the world the
  first time and brings it back later; the paths a case uses are set before it, never by the builder.
  `./change-control/test-change-control.sh` does so in its `fresh`, and `./publication/test-publication.sh` in the
  `fresh` of `./publication/tests/helpers.sh`, which its cases (`./publication/tests/*.sh`) call.
- A Python test uses `marks.Pair` and `marks.case` of `./repo-marks/marks.py`, or, in workbranch,
  `RepoCase.repo()` and `helpers.enclosing()` (`./workbranch/tests/helpers.py`): repositories kept per process and
  per kind, lent to one test at a time at the paths it always had, and brought back when it ends.
- A new test starts its own branch from the saved sha and pushes it to the world's bare remote
  (`pair_branch`, `Pair.branch`); `pair_back` or the end of the case deletes it, local and remote, and puts every ref
  back.
- A second clone "of another machine" is written as a commit on the remote, by `git commit-tree` and
  `git update-ref`, never as a new repository.
