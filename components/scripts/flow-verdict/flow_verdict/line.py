"""The git commands of a shell line, and the folder each one runs in.

walk(line, folder) returns [(argv, folder or None, through_xargs)] in line order: the commands are split at ; && || |
& ( ) and new lines, here-documents skipped (drop_heredocs), wrappers, assignments and keywords removed (unwrap), and
sh -c or bash -c read again; the folder follows cd and pushd (None once it cannot be told) and comes back at the end
of a ( ) group. tokens(line) are the words and operators of the line. A line it cannot read (an open quote, commands
nested deeper than common.MAX_DEPTH) raises common.Unclear.

Alone, with the folder ./flow-verdict/ on sys.path:

    from flow_verdict.line import walk
    for argv, folder, xargs in walk('cd docs && git -C .. push origin main; echo done', '/srv/acme'):
        print(argv, folder, xargs)   # ['git', '-C', '..', 'push', 'origin', 'main'] /srv/acme/docs False
"""

import os
import re
import shlex

from .common import MAX_DEPTH, UNREADABLE, Unclear

SEPARATOR_CHARS = set(';&|\n')
KEYWORDS = {'if', 'then', 'else', 'elif', 'do', 'while', 'until', '!', '{', '}', 'time'}
SHELLS = {'sh', 'bash', 'zsh', 'dash', 'ksh'}
ASSIGNMENT = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*=')
HEREDOC = re.compile(r'<<(-?)\s*([\'"]?)([A-Za-z_][\w.-]*)\2')


def drop_heredocs(line):
    """The line without the bodies of its here-documents."""
    kept, waiting = [], []
    for text in line.split('\n'):
        if waiting:
            strip, delimiter = waiting[0]
            if (text.lstrip('\t') if strip else text) == delimiter:
                waiting.pop(0)
            continue
        kept.append(text)
        for match in HEREDOC.finditer(text):
            if text[match.start() : match.start() + 3] != '<<<':
                waiting.append((match.group(1) == '-', match.group(3)))
    return '\n'.join(kept)


def tokens(line):
    """The words and operators of a shell line; raises Unclear when it cannot be read (an open quote)."""
    lexer = shlex.shlex(drop_heredocs(line), posix=True, punctuation_chars=';&|()<>\n')
    lexer.whitespace = ' \t\r'
    lexer.whitespace_split = True
    lexer.commenters = ''
    try:
        return list(lexer)
    except ValueError as err:
        raise Unclear(f'the line cannot be read: {err}') from err


def unwrap(words):
    """The command a list of words runs, wrappers, assignments and keywords skipped: (argv, through_xargs)."""
    words, xargs = list(words), False
    while words:
        head = os.path.basename(words[0])
        if ASSIGNMENT.match(words[0]) or words[0] in KEYWORDS:
            words.pop(0)
        elif head in ('command', 'exec', 'nohup', 'builtin', 'env', 'sudo', 'doas', 'nice', 'timeout', 'xargs'):
            xargs = xargs or head == 'xargs'
            words.pop(0)
            valued = {
                'env': {'-u', '-C', '-S'},
                'sudo': {'-u', '-g', '-h', '-p', '-C', '-D', '-U'},
                'nice': {'-n'},
                'timeout': {'-s', '-k'},
                'xargs': {'-I', '-n', '-L', '-P', '-s', '-d', '-E', '-a'},
            }.get(head, set())
            while words and (words[0].startswith('-') or (head == 'env' and ASSIGNMENT.match(words[0]))):
                if words.pop(0) in valued and words:
                    words.pop(0)
            if head == 'timeout' and words:
                words.pop(0)  # the duration
        else:
            break
    return words, xargs


def walk(line, folder, depth=0):
    """The git commands of a shell line run from folder: [(argv, folder or None, through_xargs)], in line order.
    folder follows cd and pushd (None once it cannot be told) and comes back at the end of a ( ) group."""
    if depth > MAX_DEPTH:
        raise Unclear('the line nests commands too deep to be read')
    found, stack, words, skip = [], [], [], False
    state = {'folder': folder}

    def finish():
        """Reads the words gathered as one command."""
        argv, xargs = unwrap(words)
        words.clear()
        if not argv:
            return
        name = os.path.basename(argv[0])
        if name in ('cd', 'pushd', 'popd'):
            target = next((word for word in argv[1:] if not word.startswith('-')), None)
            here = state['folder']
            if (
                name == 'popd'
                or target is None
                or target == '-'
                or target.startswith('~')
                or here is None
                or any(mark in target for mark in UNREADABLE)
            ):
                state['folder'] = None
            else:
                state['folder'] = os.path.normpath(os.path.join(here, target))
        elif name in SHELLS and '-c' in argv[1:]:
            index = argv.index('-c')
            if index + 1 < len(argv):
                found.extend(walk(argv[index + 1], state['folder'], depth + 1))
        elif name == 'git':
            found.append((argv, state['folder'], xargs))

    for token in tokens(line):
        if skip:
            skip = False
            continue
        if token == '(':
            finish()
            stack.append(state['folder'])
        elif token == ')':
            finish()
            if stack:
                state['folder'] = stack.pop()
        elif set(token) <= SEPARATOR_CHARS:
            finish()
        elif '<' in token or '>' in token:
            if words and words[-1].isdigit():
                words.pop()  # the file descriptor of the redirection
            skip = True  # its target
        else:
            words.append(token)
    finish()
    return found
