"""Paths and the references to them: the name a file is cited by, a name as a whole word, a citation resolved.

unique_suffix() is the shortest tail of a path that names only that file in a tree; boundary() a regex of a name as a
whole name; resolve() the file a citation names from the file that holds it (relative to its folder, then each folder
above; a bare name, any file of that name); token_at() the whole path-like token around a match; windows() each line
joined with the next one, since a citation may wrap; after_token() what follows a file's name up to the next one;
writes_over() whether a line writes a stub over a file; is_comment() whether a code line is only a comment.

Alone, with the folder ./change-control/ on sys.path:

    from change_control.references import boundary, resolve, unique_suffix
    from change_control.tree import Tree
    tree = Tree('/srv/acme', 'HEAD')
    print(unique_suffix(tree, 'bin/deploy.sh'))                  # deploy.sh, when no other file has that name
    print(resolve(tree, 'docs/deploy.md', '../bin/deploy.sh'))   # bin/deploy.sh
    print(bool(boundary('deploy.sh').search('run bin/deploy.sh --dry-run')))   # True
"""

import posixpath
import re

from .patterns import FILE_TOKEN


def unique_suffix(tree, path):
    """The shortest tail of path, in whole components, that names only that file in tree."""
    parts = path.split('/')
    for size in range(1, len(parts) + 1):
        tail = '/'.join(parts[-size:])
        if sum(1 for p in tree.files() if p == tail or p.endswith('/' + tail)) <= 1:
            return tail
    return path


def boundary(token):
    """A regex for token as a whole name: not inside a longer name."""
    return re.compile(r'(?<![\w.-])' + re.escape(token) + r'(?![\w-]|\.\w)')


def resolve(tree, citing, token):
    """The file token names from the file citing: relative to its folder, then to each folder above it; a bare name
    names any file of that name. None when nothing matches."""
    token = token.strip('`\'"()<>,;:')
    if not token:
        return None
    if '/' not in token.rstrip('/'):
        return next((p for p in tree.files() if posixpath.basename(p) == token), None)
    folder = posixpath.dirname(citing)
    while True:
        candidate = posixpath.normpath(posixpath.join(folder, token)) if folder else posixpath.normpath(token)
        if tree.has(candidate) or tree.has_dir(candidate.rstrip('/')):
            return candidate
        if not folder:
            return None
        folder = posixpath.dirname(folder)


def token_at(text, start, end):
    """The whole path-like token of text around [start, end)."""
    chars = re.compile(r'[\w./-]')
    while start > 0 and chars.match(text[start - 1]):
        start -= 1
    while end < len(text) and chars.match(text[end]):
        end += 1
    return text[start:end].rstrip('.')


def windows(text):
    """Each line number with the line and the next one joined: a citation may wrap."""
    lines = (text or '').split('\n')
    for i, line in enumerate(lines):
        yield i + 1, line + ' ' + (lines[i + 1].strip() if i + 1 < len(lines) else '')


def after_token(window, match):
    """The part of window after a match of a file's name, up to the next file name."""
    rest = window[match.end() : match.end() + 160]
    other = FILE_TOKEN.search(rest)
    return rest[: other.start()] if other else rest


def writes_over(text, token):
    """Whether a line writes a stub over the file token names (cat, printf or echo redirected onto it): a test that
    replaces a file does not run it."""
    return bool(re.search(r'\b(cat|printf|echo)\b[^|;&]*>\s*["\']?[^\s"\']*' + re.escape(token) + r'(?![\w-])', text))


def is_comment(path, text):
    """Whether a code line is only a comment."""
    stripped = text.strip()
    return stripped.startswith('#') and not stripped.startswith('#!') or stripped.startswith('//')
