"""The conflicts to read of a new or changed rule or script: the other rules on the same subject, the other scripts
that may hold the same logic.

conflicts() takes one change and returns its rows, or None for a change that is neither a rule nor a script:
rule_conflicts() finds, for a rule (an instructions file written as text: is_rule()), the lines of the other rules
that name a subject of its changed lines (rule_subjects(): a code span, an option, a file name), marked when one of
the two lines negates and the other does not; script_conflicts() finds, for a script (is_script()), the other scripts
of the same file name (new or renamed; a generic name such as __init__.py left out) and those that define a top-level
function it adds. It finds candidates; whether two of them conflict is for the reader.

Alone, with the folder ./change-control/ on sys.path:

    from change_control.conflicts import rule_subjects
    print(sorted(rule_subjects('Never run `make deploy` without --dry-run, see docs/deploy.md')))
    # ['--dry-run', 'docs/deploy.md', 'make deploy']
"""

import posixpath
import re

from .code_lines import definitions
from .kinds import CODE_KINDS, kind_of, roles_of
from .mentions import excluded
from .patterns import CODE_SPAN, FILE_TOKEN, NEGATION, OPTION
from .references import boundary

GENERIC_NAMES = {'__init__.py', '__main__.py', 'conftest.py', 'main.go', 'index.ts', 'index.js', 'mod.rs', 'lib.rs'}


def rule_subjects(line):
    """What a rule line is about: its code spans, the options and the file names it names, without a leading ./."""
    found = set(CODE_SPAN.findall(line)) | set(OPTION.findall(line)) | set(FILE_TOKEN.findall(line))
    found = {re.sub(r'^\./', '', s.strip()) for s in found}
    return {s for s in found if len(s) >= 3}


def is_rule(tree, path, config):
    """Whether path is a rule of tree: an instructions file written as text (Markdown or plain text)."""
    if 'instructions' not in roles_of(path, 'text', config):
        return False
    return kind_of(path, tree.read(path)) in ('markdown', 'text')


def is_script(tree, path, config):
    """Whether path is a script of tree: a code file that is neither a test nor a fixture."""
    kind = kind_of(path, tree.read(path))
    return kind in CODE_KINDS and not roles_of(path, kind, config) & {'test', 'fixture'}


def rule_conflicts(change, tree, config, extra):
    """The lines of the other rules on the same subject as the changed lines of a new or changed rule: a sorted list
    of (file, line, subjects, note, text), the note saying when one of the two lines negates and the other does not."""
    lines = (change.new_text or '').split('\n')
    numbers = range(1, len(lines) + 1) if change.status == 'A' else sorted(change.word_new)
    asked = {}
    for number in numbers:
        if number <= len(lines):
            for subject in rule_subjects(lines[number - 1]):
                asked.setdefault(subject, []).append(number)
    patterns = {s: boundary(s) for s in asked}
    rows = {}
    for other in tree.files():
        if other == change.path or excluded(other, config, extra) or not is_rule(tree, other, config):
            continue
        for number, text in enumerate((tree.read(other) or '').split('\n'), 1):
            shared = sorted(s for s, pattern in patterns.items() if pattern.search(text))
            if not shared:
                continue
            mine = {n for s in shared for n in asked[s]}
            opposite = any(bool(NEGATION.search(lines[n - 1])) != bool(NEGATION.search(text)) for n in mine)
            note = 'one line negates, the other does not' if opposite else ''
            rows[(other, number)] = (other, number, ', '.join(f'`{s}`' for s in shared), note, text)
    return [rows[k] for k in sorted(rows)]


def script_conflicts(change, tree, config, extra):
    """The other scripts a new or changed script may duplicate: those of the same file name (for a new or renamed
    one), and those that define a top-level function it adds. A sorted list of (file, line, what, note, text), line 0
    for a whole file."""
    name, rows = posixpath.basename(change.path), set()

    def other_script(path):
        """Whether path is another script, not excluded."""
        return path != change.path and not excluded(path, config, extra) and is_script(tree, path, config)

    if change.status in 'AR' and name not in GENERIC_NAMES:
        rows |= {
            (p, 0, f'same name {name}', '', '')
            for p in tree.files()
            if posixpath.basename(p) == name and other_script(p)
        }
    added = set(definitions(change.kind, change.new_text)) - set(definitions(change.kind, change.old_text))
    for function in sorted(added):
        for other, number, text in tree.grep(function):
            if (
                definitions(change.kind, text).get(function) == 1
                and other_script(other)
                and kind_of(other, tree.read(other)) == change.kind
            ):
                rows.add((other, number, f'defines {function}()', '', text))
    return sorted(rows)


def conflicts(change, tree, config, extra):
    """The conflicts to read of a new or changed rule or script, None for any other change."""
    if 'instructions' in change.roles and change.kind in ('markdown', 'text'):
        what, rows = 'rule', rule_conflicts(change, tree, config, extra)
    elif change.kind in CODE_KINDS and not change.roles & {'test', 'fixture'}:
        what, rows = 'script', script_conflicts(change, tree, config, extra)
        if (
            not rows
            and change.status not in 'AR'
            and not (set(definitions(change.kind, change.new_text)) - set(definitions(change.kind, change.old_text)))
        ):
            return None
    else:
        return None
    return {'path': change.path, 'what': what, 'new': change.status == 'A', 'rows': rows}
