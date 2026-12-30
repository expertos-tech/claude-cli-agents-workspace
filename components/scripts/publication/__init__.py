"""The publication of a git flow: one library behind the entry ./publication/publication.py.

Promotions up a chain of branches with their version tags, a fix on a branch above the first and its way down, each in
one atomic push, never forced; one ref at a time, each checked, on a remote that takes no atomic push; only a commit
whose planned proof passed and was recorded. The entry's docstring is its full usage (publication.py --help).

One module per responsibility, each taking what it works on as parameters (a repository, a flow read by
flow.load_flow(), the remote's state read by remote.remote_state(), the options of a run as a namespace) and knowing no
place: from its own folder it finds only its own code, so the package runs copied anywhere, imported as `publication`
once its parent folder is on sys.path. A module imports only the modules below it, never the entry:

| Module | Responsibility |
| --- | --- |
| common.py | The errors and their exit codes (Refused 1, Usage 2), git calls, network calls within a time limit |
| state.py | The state of one run the modules share: the publication left halfway, tag messages, answers, known tags |
| flow.py | The inputs: the repository and the flow file, the identity of a plan, a tag template filled |
| record.py | The record of a publication left halfway, so the same command finishes it |
| remote.py | What the remote holds: its branches and tags, read with one ls-remote; a commit fetched from a path |
| merges.py | Merges made from git objects, the caller's merge drivers, a squash merge told, the objects of a dry run |
| local_branches.py | --follow-local: the local branches and tags brought to what was published |
| lock.py | A lock per repository any program can take, held for a body, released whatever ends it |
| log.py | The log of a publication's steps, so a run stopped halfway resumes |
| order.py | The person's order a publication needs, found, checked and spent once |
| tags.py | The tags a caller gives, checked here and on the remote; annotated tag objects made with no ref |
| descent.py | The ways down: what a branch lacks of the branch above it, version and descent tags |
| versions.py | The changelog's version and the tag of a publication; a commit carrying another branch's work refused |
| proofs.py | The proof of a commit: a plan run against a base, its result in git notes, required to publish |
| push.py | One atomic push, or one ref at a time, each checked, on a remote that takes no atomic push |
| waydown.py | The way down the chain: fast-forwards and merges, the version of each step from a caller's program |
| version_commit.py | The version commit under a commit to publish, the fixes made on it and their changelog entries |
| publishing.py | The publication: updates and tags printed, then pushed; a flow with no remote moves its local refs |
| sides.py | The side branches of pull requests and the answers kept for them |
| pull.py | The pull-request route of a protected branch, and the side branches merged and deleted |
| closing_check.py | The closing check: what is missing on the remote, the local branches and the working tree |
| ending.py | The end of a publication: its last lines and log steps, a run resumed, one that waited completed |
| close.py | promote --close: the branches below the last brought to the commit a production holds |
| promote.py | promote |
| fix.py | fix |
| down.py | status and down |
| adopt.py | adopt |
| regularize.py | regularize |
| arguments.py | The command line: the parser and the checks of each command's options |

The commands that call the component run the entry by its path; a user building a flow of their own imports the
modules it needs, each module's docstring saying how.
"""
