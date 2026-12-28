"""What a change in a git repository needs, from its diff alone: one library behind the entry
./change-control/change-control.py.

The checks of each changed file, the tests to run and why, the dependents of each change (sections cited, call sites,
importers, readers), the conflicts to read of a new or changed rule or script, and what the change broke. The entry's
docstring is its full usage (change-control.py --help).

The folder of the component, change-control, holds a hyphen, which no package name takes: the package is this folder,
change_control, beside the entry, imported as `change_control` once ./change-control/ is on sys.path. One module per
responsibility, each taking what it works on as parameters (a repository, a tree.Tree, the changes read by
changes.read_changes(), a config dict, the options of a run as a namespace) and knowing no place: from its own folder
it finds only its own code, so the package runs copied anywhere. A module imports only the modules below it, never
the entry:

| Module | Responsibility |
| --- | --- |
| common.py | The stop on an error (exit 2) and the git calls |
| patterns.py | The regular expressions of what a line names: options, file names, quoted titles, code spans |
| kinds.py | The kind of a path and its roles (test, fixture, instructions, manifest, ci, history) |
| tree.py | One side of a change: the working tree, or the tree of a commit read with no checkout |
| code_lines.py | What the lines of a shell or Python text are: prose, conditions, options, functions |
| changes.py | The changes of a diff, each with its texts, its changed lines and its changed words |
| markdown.py | The structure of a Markdown text: headings, sections, steps, anchors |
| references.py | Paths and the references to them: the name a file is cited by, a citation resolved |
| checks.py | The checks run here on a changed file, and the lint command of each kind |
| runners.py | The command that runs a test file, and a package's own runner |
| selection.py | The tests a change needs, a source no test covers, the changes that need none |
| mentions.py | Where a path is named, the paths never listed, the mentions of a gone path |
| markdown_dependents.py | Who cites a changed section or step of a Markdown file, who imports it whole |
| interface.py | What a change of a code file touched, as its callers see it, and its scope |
| code_dependents.py | The code that runs or imports a changed code file, the documents that use its options |
| config_dependents.py | The code that reads a changed configuration file, and its keys changed |
| conflicts.py | The conflicts to read of a new or changed rule or script |
| analysis.py | Everything the report holds, as plain data |
| report.py | The report as text, in a fixed order |

The commands that call the component run the entry by its path; a user building a flow of their own imports the
modules it needs, each module's docstring saying how.
"""
