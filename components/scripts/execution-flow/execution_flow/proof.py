"""What a run of a test says, for who has to act on it: passed, barred by a protection, or failed and why.

Example:
    judge("/w/acme", "/w/.work/flow", "bash a.sh", done)  # ("failed", {"message": "expected 0, got 20", "log": ...})
"""

import json
import os
import re

from .config import any_of, section
from .ledger import Ledger, content_of

COLORS = re.compile(r'\x1b\[[0-9;]*m')


def list_path(repo, data):
    """The last list of tests of a repository."""
    return os.path.join(data, 'tests', f'list-{os.path.realpath(repo).strip("/").replace("/", "-")}.json')


def of_list(repo, data, test):
    """What the last list says of a test; None when it has none like it."""
    with open(list_path(repo, data), encoding='utf-8') as file:
        return next((item for item in json.load(file)['run'] if item['test'] == test), None)


def lines_of(path):
    """The lines a run printed, with no color, none empty."""
    with open(path, encoding='utf-8', errors='replace') as file:
        return [line for line in (COLORS.sub('', one).strip() for one in file) if line]


def why_failed(lines):
    """The lines that say why a test failed; the last ones when none of them does."""
    lists = section('tests')
    hints = [one['say'] for one in lists['hints'] if any(any_of(one['when']).search(line) for line in lines)]
    telling = [line for line in lines if any_of(lists['linesOfFailure']).search(line)]
    return ' | '.join([*hints, *(telling or lines[-lists['mostLines'] :])[: lists['mostLines']]])


def judge(repo, data, test, done):
    """(passed, barred or failed, what to know of it) of a run of flow-tests.py."""
    if done.returncode == 0:
        return 'passed', {'seconds': Ledger(data).of(test)[0]['seconds']}
    outputs = Ledger(data).outputs(test, lambda name: content_of(repo, name))
    if not outputs or not os.path.isfile(outputs[0]):
        return 'failed', {'message': (done.stderr or done.stdout).strip()[-400:], 'log': ''}
    lines = lines_of(outputs[0])
    refusal = next((line for line in lines if any_of(section('tests')['refusals']).search(line)), '')
    if refusal:
        return 'barred', {'line': refusal, 'log': outputs[0]}
    return 'failed', {'message': why_failed(lines), 'log': outputs[0]}
