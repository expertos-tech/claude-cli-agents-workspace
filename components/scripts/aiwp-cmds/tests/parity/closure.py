"""The closure of a shell function in a text: the definitions of every function it reaches by name, and the code outside
every function. Words, not a parse: a word of a body equal to the name of a defined function reaches it, whether it is
called there or only named; that can take in more than runs, never less. Used for the key of a builder (world.py)."""

import hashlib
import re

DEFINITION = re.compile(r'^([A-Za-z_][A-Za-z0-9_:.-]*)\(\) *([{(])', re.M)
WORD = re.compile(r'[A-Za-z_][A-Za-z0-9_]*')


def regions(text):
    """[(name, start, end)] of each function definition of the text, in order: from its line to its closing brace (or
    parenthesis) alone on a line, or to the end of its own line for a definition written on one line."""
    found, at = [], 0
    while True:
        start = DEFINITION.search(text, at)
        if not start:
            return found
        line_end = text.find('\n', start.start())
        line_end = len(text) if line_end < 0 else line_end + 1
        line = text[start.start() : line_end].rstrip()
        closer = '}' if start.group(2) == '{' else ')'
        opener = start.group(2)
        if line.endswith(closer) and line.count(closer) >= line.count(opener):
            end = line_end
        else:
            stop = re.compile(rf'^\{closer}$', re.M).search(text, line_end)
            end = len(text) if not stop else min(len(text), stop.end() + 1)
        found.append((start.group(1), start.start(), end))
        at = end


def functions(text):
    """{name: the texts of its definitions, joined in order} of a shell text: a function defined twice (a wrapper of the
    harness over a suite's own) is both its definitions."""
    defined = {}
    for name, start, end in regions(text):
        defined[name] = defined.get(name, '') + text[start:end]
    return defined


def top_level(text):
    """The text outside every function definition."""
    parts, at = [], 0
    for _name, start, end in regions(text):
        parts.append(text[at:start])
        at = end
    parts.append(text[at:])
    return ''.join(parts)


def words(text):
    """The set of the shell words (names) of a text."""
    return set(WORD.findall(text))


def reachable(defined, roots):
    """The names of the functions of defined reached from roots by name, roots included when defined, sorted."""
    seen, waiting = set(), [name for name in roots if name in defined]
    while waiting:
        name = waiting.pop()
        if name in seen:
            continue
        seen.add(name)
        waiting += [word for word in words(defined[name]) if word in defined and word not in seen]
    return sorted(seen)


def of(text, root):
    """(digest, words) of the closure of root in text: the digest of the code outside every function and of the
    definitions root reaches; the words of those definitions alone (what root may read when it runs)."""
    defined = functions(text)
    names = reachable(defined, [root])
    bodies = ''.join(f'{name}\0{defined[name]}\0' for name in names)
    made = hashlib.sha256()
    made.update(top_level(text).encode())
    made.update(b'\1')
    made.update(bodies.encode())
    found = set()
    for name in names:
        found |= words(defined[name])
    return made.hexdigest()[:16], sorted(found)
