"""The index of requests and plans of a data root: one library behind the entry ./index/index.py.

A data root is a folder given as input. Its collections are the folders right under it that hold an index.json
({"items": [...]}); each item is a file of the data root recorded with its kind, name, status, path (relative to the
folder above the data root: <data root name>/<file>) and its own fields. Which kinds exist, their statuses, where the
file of each status lives and the rules of a start come from a configuration file given as input (config.py), never
from this code.

| Module | Responsibility |
| --- | --- |
| common.py | The errors and their exit codes, the item specs, field values, the reading and writing of an index file |
| config.py | The configuration: the kinds, their statuses, the layout of their files, the rules of a start |
| store.py | The items of a data root: find, add, move, set, check |
| eligible.py | Whether an item may start, held only by the person's decision, or refused |
| steps.py | The steps of an item: set one, those left, reset the done ones, the check of a repair |
| board.py | Read only: list, next, history, repairs and the status board |
| moves.py | archive and drop |
| references.py | The references of a dropped item in the after and notWith of the others, moved to its substitute |
| reached.py | The items whose recorded commits the repositories named hold |
| shape.py | Whether a commit is the move of given items and nothing else |
| merge.py | The three-way merge of an index file (the merge driver) |

The package is never imported from outside the component: callers run the entry by its path.
"""
