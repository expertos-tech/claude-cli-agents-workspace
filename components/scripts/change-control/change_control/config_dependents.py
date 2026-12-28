"""The dependents of a changed configuration file: the code that reads it, and the keys whose change alters its shape.

config_dependents() takes one change of a configuration file and returns its entry of DEPENDENTS: the keys added,
removed or changed (changed_keys() over the documents parse_config() reads, JSON, and TOML on Python 3.11 or later),
the code that reads the file, the lines of that code that name a key added, removed or retyped, and the other files
that name it.

Alone, with the folder ./change-control/ on sys.path:

    from change_control.config_dependents import changed_keys, parse_config
    old = parse_config('json', '{"a": 1, "b": {"c": 2}}')
    new = parse_config('json', '{"a": 1, "b": {"c": 3}, "d": 4}')
    print(changed_keys(old, new))   # [('b.c', 'changed'), ('d', 'added')]
"""

import json
import re

from .code_lines import prose_lines
from .kinds import CODE_KINDS, kind_of
from .mentions import mentions
from .references import unique_suffix

try:
    import tomllib
except ImportError:  # Python older than 3.11: TOML is not parsed
    tomllib = None


def config_dependents(change, new_tree, config, extra):
    """The code that reads a changed configuration file; its keys added, removed or retyped (which change its shape,
    so each line of that code naming one is listed) and the values changed (which change no reader)."""
    path, token = change.path, unique_suffix(new_tree, change.path)
    keys = []
    if change.kind in ('json', 'toml'):
        keys = changed_keys(parse_config(change.kind, change.old_text), parse_config(change.kind, change.new_text))
    shape = sorted({k.split('.')[-1].split('[')[0] for k, how in keys if how != 'changed'})
    found = mentions(new_tree, path, token, config, extra)
    readers, others = {}, {}
    for other in sorted(found):
        body = new_tree.read(other)
        kind = kind_of(other, body)
        prose = prose_lines(kind, body) if kind in CODE_KINDS else set()
        for number, _ in found[other]:
            if kind in CODE_KINDS and number not in prose:
                readers.setdefault(other, []).append(number)
            else:
                others[other] = others.get(other, 0) + 1
    key_readers = []
    for other in sorted(readers):
        body = new_tree.read(other) or ''
        prose = prose_lines(kind_of(other, body), body)
        for number, text in enumerate(body.split('\n'), 1):
            for name in shape:
                if number not in prose and re.search(r"""["'.\[]""" + re.escape(name) + r"""\b["'\]]?""", text):
                    key_readers.append((other, number, name, text))
    return {'token': token, 'keys': keys, 'readers': readers, 'key_readers': sorted(set(key_readers)), 'others': others}


def parse_config(kind, text):
    """The parsed JSON or TOML text, None when missing or invalid."""
    if text is None:
        return None
    try:
        return json.loads(text) if kind == 'json' else (tomllib.loads(text) if tomllib else None)
    except ValueError:
        return None


def changed_keys(old, new, prefix=''):
    """The key paths added, removed or changed between two parsed documents: a sorted list of (path, how)."""
    if isinstance(old, dict) and isinstance(new, dict):
        out = []
        for key in sorted(set(old) | set(new)):
            here = f'{prefix}.{key}' if prefix else str(key)
            if key not in old:
                out.append((here, 'added'))
            elif key not in new:
                out.append((here, 'removed'))
            else:
                out += changed_keys(old[key], new[key], here)
        return out
    if isinstance(old, list) and isinstance(new, list) and len(old) == len(new):
        out = []
        for i, (a, b) in enumerate(zip(old, new)):
            out += changed_keys(a, b, f'{prefix}[{i}]')
        return out
    return [] if old == new else [(prefix or '(root)', 'changed')]
