"""The work branch: a branch of a repository checked out at a path, whose rules the git flow gives.

One module per responsibility, each taking what it works on as parameters (a path, a repository, a remote, a branch,
a file, a data root) and knowing no place: from its own folder it finds only its own code, so the package runs
copied anywhere, imported as `workbranch` once its parent folder is on sys.path.

- common: git calls, the errors and their exit codes.
- record: the record of a work branch in its path's own git configuration (branch.<name>.*).
- place: the judge of place: which work branch a path belongs to and whether a command line stays in it.
- life: open, resume, status, close, discard and start over.
- hooks: the git hooks of a work branch path and what each one does.
- leave: what may not leave the machine in a push.
- push: the push of a work branch, never forced.
- run: a command run in a work branch path through the execution record.
- link: the request a work records.
- transition: the commit of a move of the index in the repository that holds the data root.
"""
