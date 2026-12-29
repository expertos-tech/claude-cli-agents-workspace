"""How one test file of a project runs, when change-control only says "<the project test runner> <file>".

A runner is one line, "<folder> => <command>": the folder of the repository whose tests it runs ("." is all of it), and
a command with {path} (the file, from the top of the repository), {inside} (from that folder) or {name} (with no folder
and no extension). So a runner always runs one file, never the whole suite. The nearest folder wins. They are kept by
project, in <data>/runners.json, and asked once.

Example:
    runners = [parse("web => npm --prefix web test -- {inside}")]
    command_of("<the project test runner> web/src/a.spec.ts", runners)  # "npm --prefix web test -- src/a.spec.ts"
"""

import json
import os
import re
import shlex

UNKNOWN = '<the project test runner> '
LINE = re.compile(r'(?P<folder>\S+) => (?P<command>\S.*)', re.DOTALL)
FILE = re.compile(r'\{(path|inside|name)\}')


def parse(line):
    """(folder, command) of a line; ValueError when it is no runner of one file."""
    found = LINE.fullmatch(line.strip())
    if not found:
        raise ValueError(f'"{line}" is not "<folder> => <command>"')
    if not FILE.search(found['command']):
        raise ValueError(f'"{line}" runs the whole suite: the command needs {{path}}, {{inside}} or {{name}}')
    return os.path.normpath(found['folder']), found['command']


def command_of(test, runners):
    """The command of a test: as it is, or by its runner; None when no runner has its folder."""
    if not test.startswith(UNKNOWN):
        return test
    path = test[len(UNKNOWN) :]
    held = [one for one in runners if one[0] == '.' or path.startswith(one[0] + '/')]
    if not held:
        return None
    folder, command = max(held, key=lambda one: 0 if one[0] == '.' else len(one[0]))
    values = {
        'path': path,
        'inside': os.path.relpath(path, folder),
        'name': re.sub(r'\.[^/]*$', '', os.path.basename(path)),
    }
    return FILE.sub(lambda found: shlex.quote(values[found[1]]), command)


def _all(data):
    """What is kept: {project: [line]}."""
    try:
        with open(os.path.join(data, 'runners.json'), encoding='utf-8') as file:
            return json.load(file)
    except FileNotFoundError:
        return {}


def of(data, project):
    """The lines of a project."""
    return _all(data).get(project, [])


def keep(data, project, line):
    """Keeps a line of a project, over the one of the same folder."""
    kept, folder = _all(data), parse(line)[0]
    kept[project] = sorted([one for one in kept.get(project, []) if parse(one)[0] != folder] + [line.strip()])
    path = os.path.join(data, 'runners.json')
    with open(f'{path}.new', 'w', encoding='utf-8') as file:
        json.dump(kept, file, ensure_ascii=False, indent=2)
    os.replace(f'{path}.new', path)
