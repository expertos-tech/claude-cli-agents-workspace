"""The flow's verdict on a git command line: one library behind the entry ./flow-verdict/flow-verdict.py.

Whether a line moves a permanent branch or a tag, and whether the flow allows that for the kinds of repository given:
the git commands of the line, the moves of each, each allowed or refused, and the reasons. The entry's docstring is
its full usage (flow-verdict.py --help).

The folder of the component, flow-verdict, holds a hyphen, which no package name takes: the package is this folder,
flow_verdict, beside the entry, imported as `flow_verdict` once ./flow-verdict/ is on sys.path. One module per
responsibility, each taking what it works on as parameters (a line, a folder, a repo.Repo, the table of
table.load_table, the kinds given) and knowing no place: from its own folder it finds only its own code, so the
package runs copied anywhere. A module imports only the modules above it in this table, never the entry:

| Module | Responsibility |
| --- | --- |
| common.py | The errors of a verdict (Usage, Unclear) and the test of a word it cannot read |
| table.py | The permanent branches of the flow's table, the tags judged and the moves the rules allow |
| repo.py | The repository judged, read with git: its folders, configuration, current branch and refs |
| line.py | The git commands of a shell line, and the folder each one runs in |
| options.py | Which git commands may move a ref, and how the options of each read |
| moves.py | The moves of one git command: the branches and tags it creates, moves, forces or deletes |
| report.py | The report as text, and one move in words |
| judgement.py | The verdict on a line: its moves kept when the flow judges them, each allowed or refused |

The commands that call the component run the entry by its path; a user building a flow of their own imports the
modules it needs, each module's docstring saying how.
"""
