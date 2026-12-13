# Roadmap: the components of the product

## 1. `change-control`: the core

**What it does:** from the diff of a change, it says the checks of each file, the tests that run and why, the
dependents (sections cited, call sites, importers, readers) and what broke.

**Done:** the script; its tests, 30 scenarios with 85 checks on throwaway repositories, writing only in `./tmp/`;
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

**Done:** the library of 12 modules and its 134 tests (112 test methods, the 22 of `test_transition.py` run for two
layouts) with stand-ins of the external programs.

**Missing:**

- The command-line entry. The layout comes from a profile given as input, never from the caller's name: where the data
  root lives (inside the work repository or in a repository of its own), whether the repository cloned is the root
  itself, and the list of accepted branch types. Callers differ only by the profile they pass. Commands: open (the
  work name optional), status, run, push, close, discard, start over, start a request (also by the person's decision
  when it is held only by its order), mark a request as delivered in its own branch, the index's arguments, drop a
  request with a reason, carry the language setting into the path.
- The list of branch types: a parameter of the profile, applied on top of the flow program's answer. A profile with no
  list keeps the flow's answer alone.
- Running a command with no list of commands; the judge of place decides. Every command of the line stays in the own
  branch's path and reaches nothing remote: it runs with no question, recorded. A wrong place (a permanent branch,
  another session's branch, a path outside the own branch): denied, saying where the right place is. The right place
  but reaching a remote, or a line the judge cannot tell: refused and handed back through the execution record, for
  the caller's permission system to judge.
- The secret scan at push: with the scanner unavailable, the push is refused and the commit stays in the path.
- The "Not met yet" items of `./workbranch/README.md`: the remote branch deletion by a forced push (it must stop and
  give the person the command); what comes from the environment instead of the input; `origin` as a default; the
  request statuses fixed in code; the system temp folder; the copy the test runner leaves behind.

## 3. `flow`: the flow program

**What it does:** holds the table of branch types, bases and permanent branches, and answers: the type of a branch,
whether it may be created, where it starts from, whether a commit is accepted on its recorded base, whether a push is
accepted (only the own branch, never forced).

**Done:** the contract (`./workbranch/common.py`, the guide page of `workbranch`) and the stand-in
`./workbranch/tests/standins/git_flow.py`; the component (`./flow/`): its entry, the table a JSON file given as input,
and `bind`, a launcher bound to a table that `workbranch` is given in place of the stand-in; its README, its guide
page and its tests, 135 checks on a throwaway repository, the same calls given to the stand-in among them.

**Missing:** tests that write only in `./tmp/` (`./flow/README.md` "Not met yet").

## 4. The command-line reader

**What it does:** reads a shell line and says each path it touches and whether it reaches anything remote: quotes and
substitutions, redirections, here-documents, assignments, wrapped commands, text read again as a command, `cd`. The
judge of place of `workbranch` uses it.

**Done:** the component (`./shell-line/`): its entry, a program called with arguments (`--cwd`, `--home`, `--json`)
that is also the module `./workbranch/place.py` loads (`walk(line, cwd, shared=...)` and the helpers and constants it
lists); its README, its guide page and its tests, 14 scenarios with 71 checks, the module's contract among them, on
lines alone. Given in place of the stand-in `./workbranch/tests/standins/bash_guard.py`, the tests of `place.py` and
`run.py` pass unchanged.

**Missing:** `./workbranch/` given this component instead of its stand-in, and `~` taken from an input there too
(`./shell-line/README.md` "Not met yet").

## 5. The execution record

**What it does:** records each command run in a path, with its result, and marks the path as recorded.

**Done:** the contract (`./workbranch/run.py`: `init` and `run`) and the stand-in
`./workbranch/tests/standins/run_record.py`; the component (`./run-record/`): its entry, one record per path under the
root it is given, with no clock, appended under a lock, its marker kept out of git; its README, its guide page and its
tests, 13 scenarios with 57 checks on throwaway repositories, the same calls given to the stand-in among them.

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
guide page and its tests, 70 on throwaway repositories, one file per module.

**Missing:** the merge driver's name, `json-index`, is a constant of the driver library, not an input; the driver git
runs takes the `python3` of the `PATH` (`./index/README.md` "Not met yet").

## 7. The publication of the flow

**What it does:** promotes `developer → qa → main` with the version tags, in one atomic push of branches and tags; a
fix from `qa` or `main` and its way down to the branches below; a fix refused while an earlier fix's way down is
pending; the version taken from the changelog; publishing only a commit whose planned proof passed and was recorded.

**Done:** the component (`./publication/`): its entry, `status`, `prove`, `promote`, `fix` and `down`, the chain,
the tag templates, the changelog and the notes ref of the proofs given in a flow file; its README, its guide page and
its tests, 16 scenarios with 160 checks on throwaway repositories with a throwaway remote, inside `./tmp/`.

**Missing:** nothing.

## 8. `session-env`: the session environment

**What it does:** puts a git facade first on the session's `PATH` through the environment file it is given; with the
facade missing, it writes nothing.

**Done:** the component (`./session-env/`): its entry, once per environment file, never a shell profile; its README,
its guide page and its tests, 10 scenarios with 51 checks in throwaway folders.

**Missing:** tests that write only in `./tmp/` (`./session-env/README.md` "Not met yet").

## 9. `flow-verdict`: the flow's verdict on a git command

**What it does:** judges whether a git command moves a permanent branch or a tag, for the repository kinds it is given.

**Done:** the component (`./flow-verdict/`): its entry, which reads a shell line (several commands, `cd`, `git -C` and
`-c`, aliases, `sh -c`, wrappers, here-documents), lists each move of a permanent branch or a judged tag and says
allowed or refused with the reason; the permanent branches from the flow's table, the file the flow program is given;
the tags judged and the moves allowed per repository kind from rules of its own; its README, its guide page and its
tests, 104 checks on a throwaway repository, written only in `./tmp/`.

**Missing:** nothing.

## Rules of every item

Those of [./docs/architecture.md](architecture.md) and [./docs/components.md](components.md); a new component comes
with its page in [./docs/guide/](guide/README.md); the core says what to test; every item keeps what already worked:
same input, same output, but what was asked.
