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
- transition: the commit of a move of the index in the repository that holds the data root.
- requests: the checks and moves of the requests of a data root, and the record of a merge in the work branch.
- settings: a "language" setting carried from a settings file into a work branch path.
- points: the programs a caller names at fixed points of a command (after an open, before a close, under a status).
- driver: the merge driver of the index, for an index program given as an argv.
- steps: the steps of a request with several steps: the merge of the base, the record of a step, the range of its
  review.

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
