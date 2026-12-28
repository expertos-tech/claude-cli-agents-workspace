"""The dependents of a changed code file: the code that runs or imports it, the documents that use its options.

code_dependents() takes one change of a code file and returns its entry of DEPENDENTS: its interface (interface.py),
the code lines that run it with a changed option (uses) or with none (quiet), the calls of a changed function, the
documents that use a changed option, the other mentions, and the uses of an option now gone (broken). Importers are
found by name for Python, by relative path for TypeScript and JavaScript, by import path for Go (go_import_path(),
from the nearest go.mod).

Alone, with the folder ./change-control/ on sys.path:

    from argparse import Namespace
    from change_control.changes import read_changes
    from change_control.code_dependents import code_dependents, go_import_path
    label, old, new, changes = read_changes('/srv/acme', Namespace(commit=None, base=None), {})
    for change in changes:
        if change.kind == 'shell' and change.status not in 'DA':
            entry = code_dependents(change, new, old, {}, [])
            print(change.path, entry['interface']['scope'], entry['uses'], entry['broken'])
    print(go_import_path(new, 'internal/billing/tax.go'))   # example.com/acme/internal/billing
"""

import posixpath
import re

from .code_lines import prose_lines
from .interface import interface
from .kinds import CODE_KINDS, kind_of
from .mentions import excluded, history, mentions
from .patterns import OPTION
from .references import unique_suffix


def code_dependents(change, new_tree, old_tree, config, extra):
    """The code that runs or imports a changed file, the documents that use one of its changed options, and the
    options removed while still used."""
    path, token = change.path, unique_suffix(new_tree, change.path)
    face = interface(change)
    changed = set(face['added'] + face['removed'] + face['changed'])
    found = mentions(new_tree, path, token, config, extra)
    module = posixpath.splitext(posixpath.basename(path))[0]
    if change.kind == 'python' and module.isidentifier():
        importer = re.compile(r'^\s*(?:from\s+[\w.]*\b' + module + r'\b|import\s+[\w.]*\b' + module + r'\b)')
        for other, number, text in new_tree.grep(module):
            if other != path and importer.match(text) and not excluded(other, config, extra):
                found.setdefault(other, []).append((number, text))
    if change.kind in ('typescript', 'javascript'):
        for other, number, text in new_tree.grep(module):
            for spec in re.findall(r"""(?:from\s+|import\s*\(|require\s*\()\s*['"](\.{1,2}/[^'"]+)['"]""", text):
                base = posixpath.normpath(posixpath.join(posixpath.dirname(other), spec))
                if path in {
                    base,
                    *(base + e for e in ('.ts', '.tsx', '.js', '.jsx', '.mjs')),
                    *(base + '/index' + e for e in ('.ts', '.tsx', '.js')),
                }:
                    found.setdefault(other, []).append((number, text))
    if change.kind == 'go':
        module_path = go_import_path(new_tree, path)
        if module_path:
            for other, number, text in new_tree.grep(f'"{module_path}"'):
                if posixpath.dirname(other) != posixpath.dirname(path):
                    found.setdefault(other, []).append((number, text))
    uses, quiet, docs, others, broken = [], {}, [], {}, []
    for other in sorted(found):
        text_of = new_tree.read(other)
        kind = kind_of(other, text_of)
        prose = prose_lines(kind, text_of) if kind in CODE_KINDS else set()
        for number, text in sorted(set(found[other])):
            used = sorted(set(OPTION.findall(text)) & changed)
            gone = [o for o in face['removed'] if o in used]
            if gone and not history(other, config):
                broken.append((other, number, f'uses {", ".join(gone)}, gone from {path}'))
            if kind in CODE_KINDS and number not in prose:
                if used:
                    uses.append((other, number, ', '.join(used), text))
                else:
                    quiet.setdefault(other, []).append(number)
            elif used:
                docs.append((other, number, ', '.join(used), text))
            else:
                others[other] = others.get(other, 0) + 1
    calls = []
    if face['functions']:
        for other in sorted(set(quiet) | {u[0] for u in uses}):
            body = new_tree.read(other) or ''
            prose = prose_lines(kind_of(other, body), body)
            for number, text in enumerate(body.split('\n'), 1):
                for name in face['functions']:
                    if number not in prose and re.search(r'(?<![\w-])' + re.escape(name) + r'(?![\w-])', text):
                        calls.append((other, number, name, text))
    return {
        'token': token,
        'interface': face,
        'uses': sorted(set(uses)),
        'quiet': quiet,
        'calls': sorted(set(calls)),
        'documents': sorted(set(docs)),
        'others': others,
        'broken': broken,
    }


def go_import_path(tree, path):
    """The Go import path of the package of path, from the nearest go.mod above it; None when there is none."""
    folder = probe = posixpath.dirname(path)
    while True:
        mod = tree.read(posixpath.join(probe, 'go.mod') if probe else 'go.mod')
        if mod:
            m = re.search(r'^module\s+(\S+)', mod, re.M)
            if not m:
                return None
            rel = posixpath.relpath(folder or '.', probe or '.')
            return m.group(1) + ('' if rel == '.' else '/' + rel)
        if not probe:
            return None
        probe = posixpath.dirname(probe)
