"""The lines "<x> => <y>" a step takes (proofs, runner, answers, asked, delivered): the same name given once for each
line, or one value that holds several, one per line or separated by "; ". A break or a "; " starts a line only where the
one before it is whole and what follows reads as another; anywhere else it is text of the line it is in. How a line
begins, after a break and after a "; ": FILE, ASK, PRINTED.

Example:
    many("a.ts => a.spec.ts; b.ts => none: a sample; nobody reads it")
    # ["a.ts => a.spec.ts", "b.ts => none: a sample; nobody reads it"]
"""

import re

from .machine import as_list

ARROW = ' => '
FILE = (r'(\S+: )?\S+ => ',) * 2  # of a file, a folder or an id, with its clone in front when there are several
ASK = (r'[^\n]+ => (test|deliver|none): ', r'[^;\n]+ => (test|deliver|none): ')
PRINTED = (r'[^\n]* => ', r'(?!)')  # what a command printed: a "; " in it is its own
HOW = 'one --set of the same name for each line, or one value with a line each'


def many(value, starts=FILE):
    """The lines of a value, or of each value of a list; starts: how a line begins."""
    cut = re.compile(rf'\s*\n\s*(?={starts[0]})|; *(?={starts[1]})')
    found = []
    for text in map(str, as_list(value)):
        begin = 0
        for at in cut.finditer(text):
            if ARROW in text[begin : at.start()]:
                found.append(text[begin : at.start()].strip())
                begin = at.end()
        found.append(text[begin:].strip())
    return found
