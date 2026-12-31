"""What a run of a test says, for who has to act on it: passed, barred by a protection, failed and why, or, of the
errors put in the code, the ones that survived.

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


def last_list(repo, data):
    """The last list of tests of a repository, as flow-tests.py made it."""
    with open(list_path(repo, data), encoding='utf-8') as file:
        return json.load(file)


def lines_of(path):
    """The lines a run printed, with no color, none empty."""
    with open(path, encoding='utf-8', errors='replace') as file:
        return [line for line in (COLORS.sub('', one).strip() for one in file) if line]


def why_failed(lines):
    """The lines that say why a test failed; the last ones when none of them does."""
    lists = section('tests')
    hints = [one['say'] for one in lists['hints'] if any(any_of(one['when']).search(line) for line in lines)]
    telling = list(dict.fromkeys(line for line in lines if any_of(lists['linesOfFailure']).search(line)))
    return ' | '.join([*hints, *(telling or lines[-lists['mostLines'] :])[: lists['mostLines']]])


def broken(paths, why):
    """What is said of the files a tool that broke put no error in."""
    return f'{", ".join(paths)}: the tool broke: {why}'


def judge(repo, data, test, done):
    """(passed, barred, survived or failed, what to know of it) of a run of flow-tests.py."""
    last = next(iter(Ledger(data).of(test)), {})
    if done.returncode == 0:
        return 'passed', {name: last[name] for name in ('seconds', 'put', 'broken') if name in last}
    own = done.stderr.strip().rpartition('\n')[2]  # what a test prints is never here: it is in its output
    if done.returncode == 2 and own.startswith('error: ') or 'Traceback (most recent call last)' in done.stderr:
        return 'failed', {'message': f'{section("tests")["ownFailure"]} {own}', 'log': ''}
    outputs = Ledger(data).outputs(test, lambda name: content_of(repo, name))
    if not outputs or not os.path.isfile(outputs[0]):
        return 'failed', {'message': (done.stderr or done.stdout).strip()[-400:], 'log': ''}
    if last.get('survivors'):
        return 'survived', {**{name: last[name] for name in ('put', 'survivors')}, 'log': outputs[0]}
    lines = lines_of(outputs[0])
    refusal = next((line for line in lines if any_of(section('tests')['refusals']).search(line)), '')
    if refusal:
        return 'barred', {'line': refusal, 'log': outputs[0]}
    return 'failed', {'message': why_failed(lines), 'log': outputs[0]}
