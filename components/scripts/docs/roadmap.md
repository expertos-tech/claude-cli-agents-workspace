# Roadmap: the components of this folder

## 1. `change-control`: the core

**What it does:** from the diff of a change, it says the checks of each file, the tests that run and why, the
dependents (sections cited, call sites, importers, readers) and what broke.

**Done:** the script, its entry (`./change-control/change-control.py`) the command line alone over a package of 19
small libraries, each usable alone ([./change-control/README.md](../change-control/README.md) "Libraries"); its tests,
92 checks on one repository built once and brought back by git, writing only in `./tmp/`;
`--dry-run`; the test command of a package, its own runner; its 11 requirements checked against the code, in its
README, with the conflicts to read of a new or changed rule or script (requirement 5).

**Missing:**

- Requirement 5 finds the candidates of a conflict (same subject, same name, same function), not the contradiction
  itself ([./change-control/README.md](../change-control/README.md) "Not met yet").
- Requirement 10: its proof on real commits of a repository, recorded in this folder.

## 2. `workbranch`: the work branch

**What it does:** a work branch is a branch of a repository with a path where it is checked out; a clone is only how it
is made. The component covers: open (new, or resumed from the remote), status, close, discard and start over; the git
hooks of the path; what may not leave the machine; the push, never forced; running a command in the path, recorded;
the link of a work and its request; the transition commit of an index in the repository that holds the data root.

**Done:** the library of 46 modules, the transition commit, the moves of the requests and the commands of the entry
each in small libraries usable alone ([./workbranch/README.md](../workbranch/README.md) "Libraries"); its entry
(`./workbranch/workbranch.py`, the command line alone, each command a method of `entry.Entry`), on the
layout a profile gives as input (where the data root lives, whether the root itself is cloned, the branch types accepted
on top of the flow's answer, the request statuses): open, status, run (the judge of place decides, recorded), push,
close, discard, start over, start (also by the person's decision), repair (a request delivered with a step not done,
back to work), merged, the steps of a request (start, done, range), archive, release (the moves of the requests a
publication reached, and a release path, a checkout with no branch), leave (the checks of what may not leave on a range
a caller gives), the index's arguments, drop with a reason, the language setting and the git hooks, with `--help`,
`--dry-run` and the exit codes; a work of several repositories (`open --repos`, every repository checked first, each
command acting on each path); a push refused with the scanner unavailable; no forced push but the deletion of a work
branch under a lease on a known sha (a start over, a close); every place, status and program from the input, the index's
configuration (`index_config`) and the home folder given to the command-line parser among them; its tests with stand-ins
of the external programs that answer as the real components do, written only in `./tmp/`; the same scenarios run once
with the four real components (`./flow/` through its bound launcher, `./shell-line/`, `./run-record/`, `./index/`), all
passing (`./workbranch/tests/test-real-components.sh`).

**Missing:** nothing.

## 3. `flow`: the flow program

**What it does:** holds the table of branch types, bases and permanent branches, and answers: the type of a branch,
whether it may be created, where it starts from, whether a commit is accepted on its recorded base, whether a push is
accepted (only the own branch, never forced).

**Done:** the contract (`./workbranch/common.py`, the guide page of `workbranch`) and the stand-in
`./workbranch/tests/standins/git_flow.py`; the component (`./flow/`): its entry, the table a JSON file given as input,
and `bind`, a launcher bound to a table that `workbranch` is given in place of the stand-in; its README, its guide
page and its tests, 135 checks on a throwaway repository, the same calls given to the stand-in among them; the
scenarios of `./workbranch/` pass with it through a bound launcher.

**Missing:** tests that write only in `./tmp/` (`./flow/README.md` "Not met yet").

## 4. The command-line reader

**What it does:** reads a shell line and says each path it touches and whether it reaches anything remote: quotes and
substitutions, redirections, here-documents, assignments, wrapped commands, text read again as a command, `cd`. The
judge of place of `workbranch` uses it.

**Done:** the component (`./shell-line/`): its entry, a program called with arguments (`--cwd`, `--home`, `--json`)
that is also the module `./workbranch/place.py` loads (`walk(line, cwd, shared=...)` and the helpers and constants it
lists), the command line alone over a package of 10 small libraries, each usable alone
([./shell-line/README.md](../shell-line/README.md) "Libraries"); its README, its guide page and its tests, 14
scenarios with 71 checks, the module's contract among them, on lines alone. Given in place of the stand-in
`./workbranch/tests/standins/bash_guard.py`, every scenario of `./workbranch/` passes, the home folder given by its
profile.

**Missing:** loaded as a module with no home given, `~` is still the `HOME` of the environment; `./workbranch/` always
gives it (`./shell-line/README.md` "Not met yet").

## 5. The execution record

**What it does:** records each command run in a path, with its result, and marks the path as recorded.

**Done:** the contract (`./workbranch/run.py`: `init` and `run`) and the stand-in
`./workbranch/tests/standins/run_record.py`; the component (`./run-record/`): its entry, one record per path under the
root it is given, with no clock, appended under a lock, its marker kept out of git; its README, its guide page and its
tests, 13 scenarios with 57 checks on throwaway repositories, the same calls given to the stand-in among them; the
scenarios of `./workbranch/` pass with it.

**Missing:** tests that write only in `./tmp/` (`./run-record/README.md` "Not met yet").

## 6. The index of requests and plans

**What it does:** an index with statuses: add, show, move, set; whether an item is eligible to start; the shape check
of a transition commit (only the moves of the operation's files, their content equal); the merge driver of the index
file.

**Done:** the contract the package relies on (`show`, `shape`, `move`, `set`, `eligible`; the bash library of the
merge driver) and the stand-ins `./workbranch/tests/standins/index_store.py` and `index_driver.sh`, whose docstrings
also hold `add`, `check` and `merge-driver`; the component (`./index/`): its entry and library, the kinds, statuses,
file layout and start rules given by a configuration file (`--config`), `eligible` with its exit 3 held only by the
person's decision, `move --start-anyway` keeping the accepted reasons in the item's history, the shape check read from
git objects, a three-way merge by item and field, and its driver library `./index/index-driver.sh`; its README, its
guide page and its tests, 70 on throwaway repositories, one file per module; `./workbranch/` gives it its
configuration (`index_config`) and its scenarios pass with it and its driver library; the commands both of its callers
use (`status`, `list`, `next`, `history`, `set --step`, `steps-left`, `steps-reset`, `move --repair`, `repairs`,
`archive`, `drop`, `reached`; the global options `--hint`, `--group`, `--repo-name`), each with tests of its output and
exit codes.

**Missing:** the driver git runs takes the `python3` of the `PATH` (`./index/README.md` "Not met yet").

## 7. The publication of the flow

**What it does:** promotes `developer → qa → main` with the version tags, in one atomic push of branches and tags; a
fix from `qa` or `main` and its way down to the branches below; a fix refused while an earlier fix's way down is
pending; the version taken from the changelog; publishing only a commit whose planned proof passed and was recorded.

**Done:** the component (`./publication/`): its entry, `status`, `prove`, `promote`, `fix` and `down`, the chain,
the tag templates, the changelog and the notes ref of the proofs given in a flow file; behind the entry, a package of
28 small libraries, each usable alone ([./publication/README.md](../publication/README.md) "Libraries"); its README,
its guide page and its tests, 157 cases in 11 group files, 1872 checks at the last whole run, on one repository and
its remote built once and brought back by git, inside `./tmp/`.

**Missing:** nothing.

## 8. `session-env`: the session environment

**What it does:** puts a git facade first on the session's `PATH` through the environment file it is given; with the
facade missing, it writes nothing.

**Done:** the component (`./session-env/`): its entry, once per environment file, never a shell profile; its README,
its guide page and its tests, 19 scenarios with 110 checks in throwaway folders.

**Missing:** tests that write only in `./tmp/` (`./session-env/README.md` "Not met yet").

## 9. `flow-verdict`: the flow's verdict on a git command

**What it does:** judges whether a git command moves a permanent branch or a tag, for the repository kinds it is given.

**Done:** the component (`./flow-verdict/`): its entry, the command line alone over a package of 8 small libraries,
each usable alone ([./flow-verdict/README.md](../flow-verdict/README.md) "Libraries"), which reads a shell line
(several commands, `cd`, `git -C` and `-c`, aliases, `sh -c`, wrappers, here-documents), lists each move of a
permanent branch or a judged tag and says allowed or refused with the reason; the permanent branches from the flow's
table, the file the flow program is given; the tags judged and the moves allowed per repository kind from rules of its
own; its README, its guide page and its tests, 104 checks on a throwaway repository, written only in `./tmp/`.

**Missing:** nothing.

## 10. `aiwp-cmds`: the work-branch command

**What it does:** one command line over the components above, the same for every layout: it opens, runs, pushes, closes
and records work branches, starts and drops requests, and asks the index; what differs between two callers is a fact of
the profile it is given.

**Done:** the component (`./aiwp-cmds/`): its entry, the profiles `product` and `maintenance`, the bridges to the
programs of a side, the scripts only one side has (Docker copies, playgrounds, the deploy and rollback of a final
stack, publish); the publications of the flow (`promote`, `prove`, `bugfix` with its way down, `migration` and
`regularize`, `qa`), whose entry `lib/release.py` keeps their command line alone over 17 small libraries, each usable
alone ([./aiwp-cmds/README.md](../aiwp-cmds/README.md) "Libraries"); its README, its guide page and its tests, the
parity runner among them, which runs each scenario with the command of today and with this one and compares the two.

**Missing:** what [./aiwp-cmds/README.md](../aiwp-cmds/README.md) lists in "Not done here". Nobody uses it until its
owner authorizes it.

## 11. `repo-marks`: return points by git

**What it does:** marks a folder of git repositories into a store and brings it back to the mark by git (refs moved
back and the case's branches deleted, local and remote, objects fetched from the store, the git folders' files, the
index and every other path as marked), then checks it; the pattern of a test: a world built once, each case on a new
branch from its saved sha, back by git after it.

**Done:** the component (`./repo-marks/`): its entry, its libraries, `pair.sh` and `marks.Pair` for bash and Python
tests, its README, its guide page and its tests, one pair of repositories per test class; its use by the parity runner
of `./aiwp-cmds/` (each fixture world built once and brought back by git) and by the suites of `./change-control/`,
`./publication/` and `./workbranch/` (their repositories built once and brought back by git).

**Missing:** what [./repo-marks/README.md](../repo-marks/README.md) lists in "Not met yet".

## Rules of every item

Those of [./docs/architecture.md](architecture.md) and [./docs/components.md](components.md); a new component comes
with its page in [./docs/guide/](guide/README.md); every item keeps what already worked:
same input, same output, but what was asked.
