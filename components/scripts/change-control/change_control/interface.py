"""What a change of a code file touched, as its callers see it: its options and functions, and its scope.

interface() takes one change of a shell or Python file (or of any code kind) and returns the options added, removed
and changed, the functions whose code changed, and the scope: options (every changed code line runs only for one of
those options), general (some changed code line runs for every caller) or prose (only comments and help text
changed).

Alone, with the folder ./change-control/ on sys.path:

    from argparse import Namespace
    from change_control.changes import read_changes
    from change_control.interface import interface
    label, old, new, changes = read_changes('/srv/acme', Namespace(commit='HEAD', base=None), {})
    for change in changes:
        if change.kind in ('shell', 'python'):
            print(change.path, interface(change))
            # {'added': [], 'removed': [], 'changed': ['--region'], 'functions': [], 'scope': 'options'}
"""

from .code_lines import (
    accepted_options,
    enclosing_conditions,
    enclosing_functions,
    is_guard,
    option_refs,
    prose_lines,
    subject_options,
)
from .patterns import OPTION


def interface(change):
    """What a change of a code file touched, as its callers see it: the options added, removed and changed, the
    functions changed, and whether every changed code line runs only for one of those options (scoped: it is a
    condition or an assignment of the option, or it sits in a branch that tests it) or not (general: every caller
    may see it). A change of comments and help text alone changes no behavior."""
    new_opts = accepted_options(change.kind, change.new_text)
    old_opts = accepted_options(change.kind, change.old_text)
    known, moved = new_opts | old_opts, new_opts ^ old_opts
    changed, general, code_changed = set(), False, False
    for numbers, text, differ in (
        (change.word_new, change.new_text, change.hunk_options_new),
        (change.word_old, change.old_text, change.hunk_options_old),
    ):
        lines, prose = (text or '').split('\n'), prose_lines(change.kind, text)
        conditions = enclosing_conditions(change.kind, text)
        for number in sorted(numbers):
            if number > len(lines) or not lines[number - 1].strip():
                continue
            line = lines[number - 1]
            on_line = set(OPTION.findall(line)) & known
            own = subject_options(change.kind, text, number) & known
            own |= (on_line & moved) if on_line & moved else (on_line & differ.get(number, set()))
            if number not in prose:
                if is_guard(change.kind, line):
                    own |= option_refs(line, known)
                for condition in conditions.get(number, ()):
                    own |= option_refs(condition, known)
            changed |= own
            if number in prose or line.strip() in ('fi', 'done', 'esac', ';;', '}', 'else', 'then', 'do'):
                continue
            code_changed = True
            if not own:
                general = True
    return {
        'added': sorted(new_opts - old_opts),
        'removed': sorted(old_opts - new_opts),
        'changed': sorted(changed - moved),
        'functions': sorted(enclosing_functions(change)),
        'scope': 'general' if general else ('options' if code_changed else 'prose'),
    }
