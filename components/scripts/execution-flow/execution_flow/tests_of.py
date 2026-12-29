"""The tests of the clones of a work, by flow-tests.py: what the flows of /request and /merge share."""

import json
import os
import subprocess
import sys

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


def list_all(side, clones, bases):
    """The list of every clone, from its base: (verdict, {tests, suites, not_run, no_test_yet})."""
    data = {'tests': [], 'suites': [], 'not_run': [], 'no_test_yet': []}
    seconds = 0
    for clone in clones:
        options = ('--change-control', side.path(side.config['changeControl']), '--base', bases[clone], '--json')
        done = call(side, 'list', clone, *options)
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
