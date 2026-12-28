"""Where a path is named: the mentions of a file in the others, the paths never listed, the mentions of a gone path.

mentions() finds the lines of other files that name a token as a whole name, leaving out the excluded paths (the
config's "exclude" and "history" globs, and the caller's extra globs: excluded()) and the lines that write a stub over
it; history() says whether a path records the past, so its mentions never break; gone_dependents() finds the
references to a deleted or renamed path that no longer resolve from the file that holds them, and counts those of
history files.

Alone, with the folder ./change-control/ on sys.path:

    from change_control.mentions import mentions
    from change_control.tree import Tree
    tree = Tree('/srv/acme', None)
    for path, lines in mentions(tree, 'bin/deploy.sh', 'deploy.sh', {'exclude': ['vendor/*']}, []).items():
        print(path, [number for number, _ in lines])
"""

import fnmatch
import posixpath

from .kinds import HISTORY_NAME
from .references import boundary, resolve, token_at, unique_suffix, writes_over


def excluded(path, config, extra):
    """Whether path is never listed as a dependent: an exclude glob, or a history file (its mentions record the
    past)."""
    return any(fnmatch.fnmatch(path, g) for g in list(config.get('exclude', [])) + list(extra)) or any(
        fnmatch.fnmatch(path, g) for g in config.get('history', [])
    )


def history(path, config):
    """Whether path records the past: its mentions never break."""
    return bool(HISTORY_NAME.match(posixpath.basename(path))) or any(
        fnmatch.fnmatch(path, g) for g in config.get('history', [])
    )


def mentions(tree, path, token, config, extra):
    """The lines of other files that name token as a whole name: {file: [(line, text)]}."""
    pattern, found = boundary(token), {}
    for other, number, text in tree.grep(token):
        if (
            other != path
            and not excluded(other, config, extra)
            and pattern.search(text)
            and not writes_over(text, token)
        ):
            found.setdefault(other, []).append((number, text))
    return found


def gone_dependents(change, old_tree, new_tree, config, extra):
    """The references to a deleted or renamed path that no longer resolve from the file that holds them."""
    old = change.old_path
    token = unique_suffix(old_tree, old)
    pattern, broken, kept = boundary(token), [], 0
    for other, number, text in new_tree.grep(token):
        if other in (change.path, old) or excluded(other, config, extra):
            continue
        for match in pattern.finditer(text):
            whole = token_at(text, match.start(), match.end())
            if resolve(new_tree, other, whole) is None:
                if history(other, config):
                    kept += 1
                else:
                    target = f' (now {change.path})' if change.status == 'R' else ''
                    broken.append((other, number, f'names {whole}, gone{target}'))
    return sorted(set(broken)), kept
