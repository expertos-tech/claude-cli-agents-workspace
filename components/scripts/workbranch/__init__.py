"""The work branch: a branch of a repository checked out at a path, whose rules the git flow gives.

One module per responsibility, each taking what it works on as parameters (a path, a repository, a remote, a branch,
a file, a data root) and knowing no place: from its own folder it finds only its own code, so the package runs
copied anywhere, imported as `workbranch` once its parent folder is on sys.path.

- common: git calls, the errors and their exit codes.
- record: the record of a work branch in its path's own git configuration (branch.<name>.*).
- place: the judge of place: which work branch a path belongs to and whether a command line stays in it.
- life: open, resume, status, close, discard and start over.
- hooks: the git hooks of a work branch path and what each one does.
- hook_files: the text of each hook of a path, and whether git runs it there unchanged.
- leave: what may not leave the machine in a push.
- push: the push of a work branch, never forced.
- run: a command run in a work branch path through the execution record.
- link: the request a work records.
- inbranch: a move of the index of a data root kept in the work repository, made as a commit of a work branch
  path, and the end of a merge stopped only on the files of indexed items.
- transition: the commit of a move of the index in the repository that holds the data root: its contract, and every
  name of the six modules below.
- data_root: where a data root is in its repository, the paths under it, the index program run on it, its copies.
- work_tree: the working tree around an operation: its status, the paths it wrote, the checks, the rollback.
- one_commit: one transition commit on a base, not pushed: the move, the commit checked by shape, its undo.
- upstream: the remote branch of a transition: the fetch, the push by sha, the commits ahead of it.
- commit_move: a transition commit made on the remote branch and pushed, or on the tip of a branch.
- from_head: a transition commit built from what HEAD holds, and the working tree that follows it.
- requests: the checks and moves of the requests of a data root, and the record of a merge in the work branch: the
  index program's contract for them, and every name of the five modules below.
- request_forms: the statuses of the requests, the names, files and paths of an item.
- request_checks: the checks of each move of a request on a copy of the remote's data root.
- request_moves: the operations of the transition commits of a request and their shapes.
- request_merge: the record of a merge, as a transition or as a commit of the work branch.
- request_batch: the archive, and the moves of the requests a publication reached.
- settings: a "language" setting carried from a settings file into a work branch path.
- points: the programs a caller names at fixed points of a command (after an open, before a close, under a status).
- driver: the merge driver of the index, for an index program given as an argv.
- steps: the steps of a request with several steps: the merge of the base, the record of a step, the range of its
  review.

The entry, ./workbranch.py, reads the command line alone; its parts are modules of the package too:

- usage: the usage its --help prints (HELP).
- profile: the profile file read and checked, every path resolved (Profile).
- entry_shared: the names the parts of the entry share (the entry script, a work name, the refusals of merged).
- entry: one run of the command line (Entry), composed of the mixins below, one per responsibility:
- entry_works: the works, their paths and names, and the name of a request a command is given (Works).
- entry_data: the data root and the transition commits made on it (DataRoot).
- entry_own_clone: the temporary clone of the remote of a data root of its own (OwnClone).
- entry_open: open, the points of a command, and what an open checks, installs and records (Open).
- entry_start: start, and the start of the request of open --request (Start).
- entry_moves: repair, drop and archive, and the path a move is committed in (Moves).
- entry_flow_paths: the path of a way down and a release path (FlowPaths).
- entry_status: status and stop-check (Status).
- entry_paths: run, push, leave, record, language and hook (PathCommands).
- entry_close: close, held, discard and start-over (Close).
- entry_merged: merged (Merged).
- entry_index: index (Index).
- entry_release: release (Release).
- entry_steps: step start, done and range (Steps).

The programs the caller gives, each by its path or, but for index_driver_lib, by the argv it is started with
(common.program_argv); none is part of the package, and the docstring of the module that calls each one says what it
must answer:

- git_flow          the git flow: type, check-create, start, check-commit, check-push (common.flow, place, push,
                    life, hooks).
- guard_bash        a command-line parser loaded as a module (place).
- run_record        the execution record: init and run (run).
- index_py          the index of a data root: show, shape, move, set, set --step, steps-reset, eligible (transition,
                    requests, steps).
- index_driver_lib  a bash library: index_driver_configure, index_driver_require, index_check_changed (life, run,
                    driver).
- session_names     optional: the works JSON on its stdin, the JSON index status is given on its stdout (the entry).
- points            the profile's programs of the points after_open, before_close and status, each an argv (points).

tests/standins/ holds a stand-in of each one but points, whose programs each test writes.
"""
