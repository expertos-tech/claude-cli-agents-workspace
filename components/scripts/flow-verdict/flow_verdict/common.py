"""The errors of a verdict and the test of a word it cannot read.

Usage is a usage or environment error (the command exits 2 with its message); Unclear a git command that may move a
ref and cannot be read (refused with its reason). clear(word, what) returns the word, or raises Unclear when it holds
a variable or a substitution (UNREADABLE: $ and `). MAX_DEPTH bounds how deep commands and aliases nest.

Alone, with the folder ./flow-verdict/ on sys.path:

    from flow_verdict.common import Unclear, clear
    print(clear('main', 'the branch'))
    try:
        clear('$BRANCH', 'the branch')
    except Unclear as err:
        print('refused:', err)   # the branch '$BRANCH' holds a variable or a substitution
"""

UNREADABLE = ('$', '`')
MAX_DEPTH = 10


class Usage(Exception):
    """A usage or environment error: exit 2 with the message."""


class Unclear(Exception):
    """A git command that may move a ref and cannot be read: refused with the reason."""


def clear(word, what):
    """The word, or Unclear when it holds a variable or a substitution."""
    if word is not None and any(mark in word for mark in UNREADABLE):
        raise Unclear(f'{what} {word!r} holds a variable or a substitution')
    return word
