"""How one test file of a project runs, when change-control only says "<the project test runner> <file>".

A runner is one line, "<folder> => <command>": the folder of the repository whose tests it runs ("." is all of it), and
a command with {path} (the file, from the top of the repository), {inside} (from that folder) or {name} (with no folder
and no extension). So a runner always runs one file, never the whole suite. The nearest folder wins. The configuration
of the project keeps them (tests_config.py). A line may also be of a tool, "tool:node => <what comes before each command
of it>" (projects.py).

Example:
    runners = [parse("web => npm --prefix web test -- {inside}")]
    command_of("<the project test runner> web/src/a.spec.ts", runners)  # "npm --prefix web test -- src/a.spec.ts"
"""

import os
import re
import shlex

from .config import any_of, section
from .projects import TOOL

UNKNOWN = '<the project test runner> '
LINE = re.compile(r'(?P<folder>\S+) => (?P<command>\S.*)', re.DOTALL)
FILE = re.compile(r'\{(path|inside|name)\}')
PLACE = re.compile(r'\\\{(path|inside|name|root)\\\}')  # of a command, escaped
SHELL = section('shell')


def parse(line):
    """(folder, command) of a line; ValueError when it is no runner of one file."""
    found = LINE.fullmatch(line.strip())
    if not found:
        raise ValueError(f'"{line}" is not "<folder> => <command>"')
    if found['folder'].startswith(TOOL):
        return found['folder'], found['command']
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


def made_by(command, test, whole=False):
    """What the places of a command hold in a test it made, {} when it has none; None when it did not make it. whole:
    all of the test, not only its beginning."""
    seen = []

    def place(found):
        """A place: a word, inside quotes or not; its name once, since one place is the same everywhere."""
        if found[1] in seen:
            return f'(?P={found[1]})'
        seen.append(found[1])
        return rf"(?P<{found[1]}>'(?:[^']|'\"'\"')*'|[^\s']+?)"

    pattern = re.compile(PLACE.sub(place, re.escape(command)), re.DOTALL)
    found = pattern.fullmatch(test) if whole else pattern.match(test)
    return found and {name: ''.join(shlex.split(value)) for name, value in found.groupdict().items()}


def words_for_a_shell(command):
    """(the words of a command, with an x in the place of each character that only quotes keep from the shell; whether
    its quotes close). Inside double quotes what the shell expands is still there."""
    words, word, quote, begun, at = [], '', '', False, 0
    while at < len(command):
        one, at = command[at], at + 1
        if one == '\\' and quote != "'" and at < len(command):
            word, begun, at = word + 'x', True, at + 1
        elif quote:
            if one == quote:
                quote = ''
                word += SHELL['closed']
            else:
                word += one if quote == '"' and (one in SHELL['expandedInQuotes'] or word[-1:] == '$') else 'x'
        elif one in '"\'':
            quote, begun = one, True
        elif one.isspace():
            words, word, begun = [*words, word] if begun else words, '', False
        else:
            word, begun = word + one, True
    return [*words, word] if begun else words, not quote


def needs_shell(command):
    """Why a command only runs in a shell, which nothing here has, with how to write it; '' when it does not. What is
    given to a shell of its own, bash -c "...", is of that shell."""
    words, closed = words_for_a_shell(command)
    if not closed:
        return f'"{command}": its quotes do not close'
    try:
        given = shlex.split(command)
    except ValueError as error:
        return f'"{command}": {error}'
    for at, word in enumerate(words):
        if (
            at > 1
            and os.path.basename(words[at - 2]) in SHELL['shells']
            and any_of(SHELL['takesAText']).fullmatch(words[at - 1])
        ):
            continue
        for one in SHELL['needs']:
            if (at == 0 or not one.get('first')) and re.search(one['pattern'], word):
                return f'"{given[at]}": the command runs with no shell, so {one["say"]}. {SHELL["instead"]}'
    return ''
