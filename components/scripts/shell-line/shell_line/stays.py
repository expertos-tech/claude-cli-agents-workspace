"""Whether what a command names stays in a place: a word, a path, the folder a cd leads to, the .git it removes.

word_stays(word, folder, place, home) says whether every path a word may name stays in the place, out of its .git (in
any case: .GIT too) and of a local secret file: a text word by word, an option by its value, NAME=value by both;
path_stays(text, folder, place, home) answers for one path. resolve_folder(folder, target, variables, home) is the
folder a cd to target leads to, None when it cannot be told; removes_git(entry, place) whether a command (an entry of
walker.walk) deletes or moves the .git of the place; inside(path, top) and in_git(path, place) the tests they share.
home is the folder ~ stands for: None unknown, not given (UNKNOWN_HOME) the HOME of the environment. path_stays and
removes_git follow links (os.path.realpath); resolve_folder only normalizes.

Alone, with the folder ./shell-line/ on sys.path:

    from shell_line.stays import resolve_folder, word_stays
    print(word_stays('src/a.py', '/srv/billing-api', '/srv/billing-api', home=None))       # True
    print(word_stays('--out=/etc/x', '/srv/billing-api', '/srv/billing-api', home=None))   # False
    print(resolve_folder('/srv/billing-api', 'src/../lib', {}, home=None))                 # /srv/billing-api/lib
"""

import os
import re

from .contract import SECRET, TOKEN_SEPARATORS, URL, WHOLE_CLONE, WILDCARDS
from .operands import plain_words
from .walker import _Walker, environment_home

UNKNOWN_HOME = object()


def resolve_folder(folder, target, variables, home=UNKNOWN_HOME):
    """The folder target names from folder (~ expanded), or None when it holds a wildcard, a brace, a variable or a
    substitution, or names another user's home. variables is kept for the contract: nothing is expanded. home: the
    folder ~ stands for (None: unknown; not given: the HOME of the environment)."""
    del variables
    home = environment_home() if home is UNKNOWN_HOME else home
    return _Walker({}, home).moved_folder(folder, target)


def removes_git(entry, place):
    """Whether the command deletes or moves the .git of the place."""
    argv = entry['argv']
    if os.path.basename(argv[0]) not in WHOLE_CLONE or entry['folder'] is None:
        return False
    return any(in_git(os.path.realpath(os.path.join(entry['folder'], word)), place) for word in plain_words(argv[1:]))


def inside(path, top):
    """Whether path is top or lies under it."""
    return path == top or path.startswith(top.rstrip(os.sep) + os.sep)


def in_git(path, place):
    """Whether path is the .git of the place or lies under it, whatever the case it is written in: .GIT is the same
    folder on a disk that ignores the case."""
    return inside(path.casefold(), os.path.join(place, '.git').casefold())


def path_stays(text, folder, place, home=UNKNOWN_HOME):
    """Whether one path read from a word stays in the place, out of its .git and of a local secret file."""
    if not text or URL.match(text):
        return True
    if '{' in text and (',' in text or '..' in text):
        return False
    parts = text.split('/')
    if any(char in text for char in WILDCARDS):
        fixed = []
        for part in parts:
            if any(char in part for char in WILDCARDS):
                if part.startswith('.'):
                    return False
                break
            fixed.append(part)
        if fixed == ['']:
            return False  # a pattern at the root of the system
        text = '/'.join(fixed) or '.'
    if text.startswith('~'):
        home = environment_home() if home is UNKNOWN_HOME else home
        head, slash, tail = text.partition('/')
        if head != '~' or home is None:
            return False
        text = os.path.join(home, tail) if slash else home
    path = os.path.realpath(os.path.join(folder, text))
    place = os.path.realpath(place)
    if not inside(path, place) or in_git(path, place):
        return False
    return not SECRET.match(os.path.basename(path))


def word_stays(word, folder, place, home=UNKNOWN_HOME):
    """Whether every path a word may name stays in the place: a text (spaces, quotes, code) word by word; an option
    by its value; NAME=value by both."""
    if '\x00' in word or '$' in word or '`' in word:
        return False
    if TOKEN_SEPARATORS.search(word) or "'" in word or '"' in word:
        pieces = [piece for piece in re.split(r'[\s\'"();,|&<>=]+', word) if piece]
        return all(word_stays(piece, folder, place, home) for piece in pieces)
    if word.startswith('-'):
        _, equal, value = word.partition('=')
        if equal:
            return path_stays(value, folder, place, home)
        return '/' not in word and '~' not in word
    if '=' in word:
        return path_stays(word, folder, place, home) and path_stays(word.partition('=')[2], folder, place, home)
    return path_stays(word, folder, place, home)
