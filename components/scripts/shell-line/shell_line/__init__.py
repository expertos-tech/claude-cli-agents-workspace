"""The reading of a shell line: one library behind the entry ./shell-line/shell-line.py.

Each command of a line, the folder it runs in, each path it touches and whether it reaches anything remote, read from
the line alone: nothing is run, no file the line names is read, the disk is never looked at. The entry's docstring is
its full usage (shell-line.py --help); loaded as a module, the entry is the command-line parser of the judge of place
of workbranch, and answers with the names of these modules.

The folder of the component, shell-line, holds a hyphen, which no package name takes: the package is this folder,
shell_line, beside the entry, imported as `shell_line` once ./shell-line/ is on sys.path. One module per
responsibility, each taking what it works on as parameters (a line, a folder, the home folder ~ stands for, the shared
dict of a reading) and knowing no place: from its own folder it finds only its own code, so the package runs copied
anywhere. A module imports only the modules above it in this table, never the entry:

| Module | Responsibility |
| --- | --- |
| contract.py | The constants the judge of place reuses: what splits a word, a URL, the budget of texts read again |
| grammar.py | The grammar read: separators, redirections, assignments, reserved words, shells |
| operands.py | The words of a command that are no option, and the first of them |
| lexer.py | The tokens of a text: words with their quotes and substitutions, separators, redirections, here-documents |
| commands.py | The simple commands of a token list, with the subshells around them |
| wrappers.py | The wrappers removed before a command, the options of each, and how leading options are read |
| remote.py | Whether a command runs elsewhere or reaches a remote system by what it is, and why |
| walker.py | One reading of a line: the entries of its commands, in the order they run |
| stays.py | Whether a word, a path or a folder stays in a place, out of its .git and of a local secret file |
| report.py | The report of a line: the paths of each command, as data and as text |

The commands that call the component run the entry by its path (or load it, as the judge of place does); a user
building a flow of their own imports the modules it needs, each module's docstring saying how.
"""
