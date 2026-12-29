"""The tests of the clones of a work, by flow-tests.py: what the flows of /request and /merge share."""

import json
import os
import subprocess
import sys

from . import test_runners
from .side import SideError, said

PROGRAM = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'flow-tests.py')


def call(side, command, clone, *arguments):
    """A call of flow-tests.py on a clone."""
    line = [sys.executable, '-I', '-B', PROGRAM, command, '--repo', clone, '--data', side.data, *arguments]
    return subprocess.run(line, cwd=side.root, capture_output=True, text=True, check=False)


def label(clones, clone, test):
    """A test as the flow names it: with its clone in front when the work has more than one."""
    return f'{os.path.basename(clone)}: {test}' if len(clones) > 1 else test


def unlabel(clones, name):
    """(clone, test) of a name the flow gave."""
    if len(clones) == 1:
        return clones[0], name
    folder, _colon, test = name.partition(': ')
    found = [clone for clone in clones if os.path.basename(clone) == folder]
    if not found:
        raise SideError(f'{name}: no clone of this work is named {folder}')
    return found[0], test


def project_of(clone):
    """The project of a clone."""
    return os.path.basename(clone).replace('--', '/')


def with_runners(side, clone):
    """The options with how one test file of the project of a clone runs."""
    return [word for line in test_runners.of(side.data, project_of(clone)) for word in ('--runner', line)]


def list_all(side, clones, bases):
    """The list of every clone, from its base: (verdict, {tests, suites, not_run, no_test_yet, no_runner})."""
    data = {'tests': [], 'suites': [], 'not_run': [], 'no_test_yet': [], 'no_runner': []}
    seconds = 0
    for clone in clones:
        options = ('--change-control', side.path(side.config['changeControl']), '--base', bases[clone], '--json')
        done = call(side, 'list', clone, *options, *with_runners(side, clone))
        if done.returncode:
            raise SideError(said(done))
        plan = json.loads(done.stdout)
        seconds += plan['seconds']
        data['tests'] += [label(clones, clone, item['test']) for item in plan['run']]
        data['suites'] += [
            f'{label(clones, clone, item["test"])}: it runs only with the names of its cases, after it; changed: '
            f'{", ".join(item["suite"]) or "what it tests"}'
            for item in plan['run']
            if 'suite' in item
        ]
        data['not_run'] += [f'{label(clones, clone, item["test"])}: {item["why"]}' for item in plan['skip']]
        data['no_test_yet'] += [label(clones, clone, name) for name in plan['write'] + plan['callers']]
        data['no_runner'] += [label(clones, clone, name) for name in plan['no_runner']]
    if data['no_runner']:
        return 'no-runner', data
    return 'none' if not data['tests'] else 'too-long' if seconds > 15 * 60 else 'some', data


def not_passed(side, clones, names):
    """Why the tests named did not all pass on the content of now; '' when they did."""
    whys = []
    for name in names:
        clone, test = unlabel(clones, name)
        done = call(side, 'passed', clone, '--', test)
        if done.returncode:
            whys.append(said(done))
    return '\n'.join(whys)


def not_barred(side, clones, names, line):
    """Why the tests named were not all kept from running by what this line says; '' when they were."""
    whys = []
    for name in names:
        clone, test = unlabel(clones, name)
        done = call(side, 'barred', clone, '--line', line, '--', test)
        if done.returncode:
            whys.append(said(done))
    return '\n'.join(whys)


def runner_wrong(clones, lines, files):
    """Why these lines are not how one test file of each of these files runs; '' when they are."""
    given = {clone: [] for clone in clones}
    try:
        for line in lines:
            clone, line = unlabel(clones, line)
            given[clone].append(test_runners.parse(line))
    except (ValueError, SideError) as error:
        return str(error)
    left = []
    for name in files:
        clone, path = unlabel(clones, name)
        if test_runners.command_of(test_runners.UNKNOWN + path, given[clone]) is None:
            left.append(name)
    return f'no folder of these holds {", ".join(left)}' if left else ''


def keep_runners(side, clones, lines):
    """Keeps how one test file of each project runs."""
    for line in lines:
        clone, line = unlabel(clones, line)
        test_runners.keep(side.data, project_of(clone), line)
