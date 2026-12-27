"""The state of one run of the publication, shared by the modules that read it.

Four dicts, each filled in place and never rebound, so every module that imports one sees the same object; each is empty
until a run fills it, and a module used alone works with them empty:

- HALFWAY: record, the publication left halfway this same command finishes; atomic, False once a publication went one
  ref at a time; args and again, this run's arguments and its command line (record.halfway()).
- MESSAGES: the message of each tag made with one (--tag-message, a descent tag, a tag a down program gave), by tag
  name; a tag with none: its name.
- ANSWERS: the answer of a down program for each step of this run's way down, by branch.
- KNOWN: the tags a way down is judged by, {name: commit}.

Alone:

    from publication.state import MESSAGES
    MESSAGES['v1.2.0'] = 'v1.2.0: the rates of 2026'   # the message tags.make_tag() gives the tag v1.2.0
"""

HALFWAY = {}  # set by main: record, the publication left halfway this same command finishes; atomic, False once a
# publication went one ref at a time
MESSAGES = {}  # set by main: the message of each --tag given a --tag-message, by tag name; a tag with none: its name
ANSWERS = {}  # set by down_program: the answer of --down-program for each step of this run's way down, by branch; kept
# in the record of a publication one ref at a time and, for a step that goes by pull request, in its answers file
KNOWN = {}  # the tags a way down is judged by, {name: commit}: the remote's as read last (a rerun of a publication left
# halfway: as before it), with the descent tags a publication makes on a squash merge before its way down is judged
