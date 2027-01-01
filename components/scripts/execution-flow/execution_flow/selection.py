"""Which of the tests change-control names have something to do with the change, from the reasons it gives for each.

change-control finds a test by names, so it also names one that only shares a file name with what changed. Here a test
stays when one of its reasons holds, and what is left out keeps why.

Example:
    judge(["its test by name: b/flow.py"], {"b/flow.py": "A"}, "a/test-flow.sh", ["a/flow.sh", "a/test-flow.sh"])
    # ([], ["it tests a/flow.sh, not b/flow.py"])
"""

import os
import re

from .config import any_of, section
from .test_runners import UNKNOWN

BY_NAME = re.compile(r'its test by name: (?P<path>.+?)(?:, with .+)?')
NAMES = re.compile(r'it names (?P<name>.+?)(?: \(line .+| and its changed section .+)?')
LISTS = section('tests')


def path_of(command, repo):
    """The file or folder of the repository a test command runs; '' when it names none."""
    if command.startswith(UNKNOWN):
        return command[len(UNKNOWN) :]
    for word in command.split()[1:]:
        module = word.replace('.', '/') + '.py'  # python3 -m unittest <module>
        for path in (os.path.normpath(word), module):
            if not word.startswith('-') and os.path.exists(os.path.join(repo, path)):
                return path
    return ''


def files_in(command, repo):
    """The paths a test command may name, from the top of the repository or from a folder it names (env -C <folder>):
    some are of no file."""
    words = [word for word in command.split() if not word.startswith('-')]
    folders = ['', *(word for word in words if os.path.isdir(os.path.join(repo, word)))]
    return {path_of(command, repo), *(os.path.normpath(os.path.join(top, word)) for top in folders for word in words)}


def covers(test, files):
    """The folder a test (a file, or a folder of tests) covers: its own, or the one above its tests folder."""
    folder = os.path.dirname(test) if test in files else test
    parts = folder.split('/') if folder else []
    for number, part in enumerate(parts):
        if part in LISTS['folders']:
            return '/'.join(parts[:number])
    return folder


def is_suite(repo, test):
    """Whether a test (its path) is many: a folder, or a script that runs a folder or can run a part of itself."""
    full = os.path.join(repo, test)
    if os.path.isdir(full):
        return True
    if not test.endswith(('.sh', '.bash')):
        return False
    with open(full, encoding='utf-8', errors='replace') as file:
        return bool(any_of(LISTS['suites']).search(file.read()))


def _stem(path):
    """The name of a file with no extension or separator, as change-control compares it."""
    return re.sub(r'[-_]', '', os.path.basename(path).partition('.')[0]).lower()


def own_subject(test, path, files):
    """The file of its own a test is for, when it only shares the name of path; '' when path may be its subject."""
    folder = covers(test, files)
    if not folder or path.startswith(folder + '/'):
        return ''
    inside = (
        name
        for name in files
        if name.startswith(folder + '/') and not any_of(LISTS['files']).search(os.path.basename(name))
    )
    return next((name for name in inside if _stem(name) == _stem(path)), '')


def callers(dependents, changes):
    """The code that calls what changed, tests and changed files apart: {path: the changed paths it calls}."""
    found = {}
    for entry in dependents:
        for path, *_ in entry.get('calls', []):
            if path not in changes and not any_of(LISTS['files']).search(os.path.basename(path)):
                found.setdefault(path, set()).add(entry['path'])
    return {path: sorted(called) for path, called in sorted(found.items())}


def material(path, roles=()):
    """Whether a file is a test, or what a test uses."""
    folders = path.split('/')[:-1]
    named = any_of(LISTS['files']).search(os.path.basename(path)) or any(one in LISTS['folders'] for one in folders)
    return bool(named) or bool({'test', 'fixture'} & set(roles))


def is_test_file(path, files):
    """Whether a file that may hold code is a test: named as one (files of the config), no test material that is none
    (notTests: a conftest, data of a kind nobody knows), and not what a tool keeps beside a test (test_a.gd.uid, with
    test_a.gd in files, those of the repository). A folder of tests alone makes no test, and a name that says only test
    (onlyInFolders) needs one: settings/test.py is how the tests are set up."""
    named, (beside, last) = any_of(LISTS['files']), os.path.splitext(path)
    *folders, name = path.split('/')
    if not named.search(name) or any_of(LISTS['notTests']).search(name):
        return False
    if any_of(LISTS['onlyInFolders']).search(name) and not set(folders) & set(LISTS['folders']):
        return False
    return not (last and named.search(os.path.basename(beside)) and beside in files)


def named_in(reasons, changes):
    """The changed paths these reasons name: a test kept only by doubt proves none of them."""
    found = set()
    for reason in reasons:
        names = NAMES.fullmatch(reason)
        end = '/' + names['name'].lstrip('./') if names else None
        found |= {path for path in changes if path in reason or (end and f'/{path}'.endswith(end))}
    return found


def judge(reasons, changes, test, files):
    """(the changed paths the test is for, why each other reason does not hold). changes: {path: status}; test: its
    path; files: every file of the repository. A reason it does not know keeps the test."""
    kept, left = [], []
    for reason in reasons:
        by_name, names = BY_NAME.fullmatch(reason), NAMES.fullmatch(reason)
        if by_name:
            path = by_name['path']
            own = own_subject(test, path, files)
            if own:
                left.append(f'it tests {own}, not {path}')
            else:
                kept.append(path)
        elif names:
            name = names['name']
            paths = [path for path in changes if path == name or path.endswith('/' + name.lstrip('./'))]
            if paths and test not in changes and all(changes[path] == 'A' for path in paths):
                left.append(f'{name} is new and this test did not change: it names another file')
            else:
                kept += paths or list(changes)  # a name with no path found: every change may be the cause
        else:
            named = [path for path in changes if path in reason] if not reason.endswith(' more') else []
            kept += named or list(changes)
    return sorted(set(kept)), left
