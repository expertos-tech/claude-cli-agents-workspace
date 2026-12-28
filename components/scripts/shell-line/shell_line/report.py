"""The report of a line: each command with its folder, its wrappers and assignments, whether it reaches anything
remote, and each word that may name a path, as data and as text.

report(line, cwd, home) reads the line and returns {'line': 'read' | 'not read', 'why', 'commands': [...], 'unread'},
the JSON of the command line; render(found) is that report as the text the command prints. paths_of(entry, home)
lists the words of one entry of walker.walk that may name a path, [(how, word, path or None, why or None)];
describe(word, folder, home) the absolute path one word names, or why it cannot be told.

Alone, with the folder ./shell-line/ on sys.path:

    import json
    from shell_line.report import render, report
    found = report('cd src && pytest ../tests', '/srv/billing-api', '/home/acme')
    print(render(found))
    print(json.dumps(found, sort_keys=True, indent=2))
"""

import os
import shlex

from .contract import TOKEN_SEPARATORS, URL, WILDCARDS
from .operands import first_operand
from .remote import reach_reason
from .walker import _Walker, walk


def describe(word, folder, home):
    """(the absolute path a word names, None) or (None, why it cannot be told)."""
    if '\x00' in word:
        return None, 'a NUL byte'
    if '$' in word or '`' in word:
        return None, 'a variable or a substitution, known only when it runs'
    if URL.match(word):
        return None, 'a URL'
    if TOKEN_SEPARATORS.search(word) or "'" in word or '"' in word:
        return None, 'a text, not one path'
    if word.startswith('~'):
        if word.partition('/')[0] != '~':
            return None, "another user's home"
        if home is None:
            return None, 'the home folder is not given (--home)'
    if folder is None and not os.path.isabs(word) and not word.startswith('~'):
        return None, 'the folder it runs in is unknown'
    if any(char in word for char in WILDCARDS + '{'):
        fixed = []
        for part in word.split('/'):
            if any(char in part for char in WILDCARDS + '{'):
                break
            fixed.append(part)
        under = _Walker({}, home).resolve('/'.join(fixed) or '.', folder) if fixed != [''] else '/'
        return None, f'a pattern, under {under}'
    return _Walker({}, home).resolve(word, folder), None


def paths_of(entry, home):
    """The words of an entry that may name a path: [(how, word, path or None, why or None)], in the order written."""
    argv, folder = entry['argv'], entry['folder']
    name = os.path.basename(argv[0])
    words = []
    if entry['bare']:
        pass
    elif name in ('cd', 'pushd'):
        target = first_operand(argv[1:])
        if target is not None:
            words.append(('folder', target))
    else:
        if '/' in argv[0]:
            words.append(('command', argv[0]))
        for word in argv[1:]:
            if word.startswith('-'):
                option, equal, value = word.partition('=')
                if equal:
                    words.append((f'option {option}', value))
                elif '/' in word or '~' in word:
                    words.append(('option', word))
            else:
                words.append(('operand', word))
    words += [(f'assignment {key}', value) for key, value in entry['env'].items() if value]
    words += [(f'redirect {operator}', target) for operator, target in entry['redirections']
              if not (operator.endswith('&') and (target.isdigit() or target == '-'))]  # fmt: skip
    words += [(how, word) for _, word, how in entry['opened']]
    found = []
    for how, word in words:
        if how == 'option' and not word.partition('=')[1]:
            found.append((how, word, None, 'an option joined to its value'))
            continue
        path, why = describe(word, folder, home)
        found.append((how, word, path, why))
    return found


def report(line, cwd, home):
    """The report of a line: {'line': 'read' or 'not read', 'why', 'commands': [...], 'unread': bool}."""
    shared = {'home': home}
    try:
        entries = list(walk(line, cwd, shared))
    except ValueError as exc:
        return {'line': 'not read', 'why': str(exc), 'commands': [], 'unread': False}
    commands = []
    for entry in entries:
        reason = reach_reason(entry['argv'])
        commands.append({
            'argv': entry['argv'], 'folder': entry['folder'], 'from': entry['from'], 'bare': entry['bare'],
            'wrappers': sorted(entry['wrappers']), 'env': entry['env'], 'vars': entry['vars'],
            'redirects': [list(pair) for pair in entry['redirects']], 'remote': entry['remote'], 'reaches': reason,
            'paths': [{'how': how, 'word': word, 'path': path, 'why': why}
                      for how, word, path, why in paths_of(entry, home)],
        })  # fmt: skip
    return {'line': 'read', 'why': None, 'commands': commands, 'unread': bool(shared.get('unread'))}


def render(found):
    """The report as text (the module docstring)."""
    if found['line'] != 'read':
        return f'LINE: NOT READ: {found["why"]}'
    out = ['LINE: read in full' if not found['unread'] else 'LINE: read, but for a text read again as a command']
    for number, command in enumerate(found['commands'], 1):
        shown = ' '.join(shlex.quote(word) for word in command['argv'])
        assignments = ' '.join(f'{key}={shlex.quote(value)}' for key, value in command['env'].items())
        out += [
            f'COMMAND {number}: {shown}',
            f'  from: {"the line" if command["from"] == "line" else command["from"]}',
            f'  folder: {command["folder"] or "unknown"}',
            f'  wrappers: {", ".join(command["wrappers"]) or "none"}',
            f'  assignments: {assignments or "none"}',
            f'  remote: {"yes, " + command["reaches"] if command["reaches"] else "no"}',
        ]
        if command['paths']:
            out.append('  paths:')
        for item in command['paths']:
            where = item['path'] if item['path'] else f'unknown ({item["why"]})'
            out.append(f'    {item["how"]} {shlex.quote(item["word"])} -> {where}')
    if found['unread']:
        out.append('NOT READ: a text read again as a command (bash -c, eval, a pipe into a shell...) cannot be read')
    return '\n'.join(out)
