"""The names the parts of the entry share (entry.Entry and its mixins, profile.Profile, ./workbranch.py): the
path of the entry script (ENTRY), the pattern of a work name and of a path name (NAME), the work types merged refuses
(MERGE_REFUSED), how a point names the HEAD of a release path (RELEASE_HEAD), and the text of a refusal (shown).

Used alone, with the folder above ./workbranch/ on sys.path; nothing runs on import:

    from workbranch import common
    from workbranch.entry_shared import NAME, shown

    print(bool(NAME.fullmatch('invoice-total')), shown(common.Refused('no work invoice-total')))
"""

import os
import re

# The entry script, ./workbranch.py beside the modules of this package: the command the git hooks of a work branch
# path exec (entry_open.Open.hook_command) and, by its file name, the default command of the "next:" lines
# (profile.Profile). Its own code, found from its own folder as the entry finds the package.
ENTRY = os.path.realpath(os.path.join(os.path.dirname(os.path.realpath(__file__)), 'workbranch.py'))
NAME = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]*$')
# What a work type of the flow may be that merged refuses (the profile's merge_refused, a work type to one of these),
# as its refusal names it.
MERGE_REFUSED = {'fix': 'a fix of a permanent branch', 'down': 'a way down',
                 'release': 'a release path (a checkout where a version commit is made)'}  # fmt: skip
# How a point names the HEAD of a release path, which has no branch, in its <path> <branch> pairs.
RELEASE_HEAD = 'HEAD'


def shown(error):
    """The text of a refusal: the library's own prefix kept, refused: added when it has none."""
    text = str(error)
    return text if text.startswith(('refused:', 'denied:')) else f'refused: {text}'
