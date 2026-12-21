# Testing

What a change in this folder needs is decided as for any change of the repository that holds it, by that
repository's own rules. `./change-control/` is one of the scripts of this folder and decides nothing here.

## A test keeps its git inside its own repositories

A runner's temporary folder lies inside the git work tree of the repository that holds this folder, so a git command
a test runs in a folder that is no repository would find that repository and commit there. Every test prevents it:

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
