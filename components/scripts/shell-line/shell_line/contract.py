"""The constants of the contract of the judge of place: what the judge of place of workbranch reuses of the reading.

TOKEN_SEPARATORS finds what splits a word into pieces of text (a word holding one is a text, not one path); URL
matches a word that is a URL; WILDCARDS are the characters of a pattern; MAX_TEXTS is the budget of texts read again
as commands in one line; SAFE_TARGETS are the targets that are no place (/dev/null, -); UNCLEAR_WRAPPERS run the
command as another user, under another root, under a lock, repeatedly, or on arguments the line does not show;
WHOLE_CLONE delete or move a whole folder; SECRET matches the name of a local secret file.

Alone, with the folder ./shell-line/ on sys.path:

    from shell_line.contract import SECRET, TOKEN_SEPARATORS, URL
    print(bool(TOKEN_SEPARATORS.search('a b')), bool(URL.match('https://example.com')), bool(SECRET.match('.env')))
"""

import re

# What splits a word into pieces of text: a word holding one is a text, not one path.
TOKEN_SEPARATORS = re.compile(r'[\s;&|<>()]')
URL = re.compile(r'^[A-Za-z][A-Za-z0-9+.-]*://')
WILDCARDS = '*?['
# The budget of texts read again as commands (bash -c, eval...) in one line, nested ones included.
MAX_TEXTS = 8
SAFE_TARGETS = frozenset({'/dev/null', '/dev/stdout', '/dev/stderr', '/dev/tty', '-'})
# Wrappers that run the command as another user, under another root, under a lock, repeatedly, or on arguments the
# line does not show.
UNCLEAR_WRAPPERS = frozenset({'sudo', 'doas', 'su', 'runuser', 'chroot', 'xargs', 'flock', 'parallel', 'watch'})
# Commands that delete or move a whole folder.
WHOLE_CLONE = frozenset({'rm', 'mv', 'rmdir'})
SECRET = re.compile(r'^(\.env(\..*)?|.*\.pem|id_[a-z0-9]+|\.netrc|local\.settings\.json)$')
