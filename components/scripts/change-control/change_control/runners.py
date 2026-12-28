"""The command that runs a test file, and the runner of a package that runs its Python tests.

test_command() is the command of one test file: bash for a shell test; for Python, python3 when it has a __main__,
else its package's own runner (runner_of(): the first shell test script, in its folder or the nearest above, that runs
Python tests), with --only <module>. when that runner runs unittest and takes --only, else pytest or unittest; go test
for Go. stem_key() is the name a source and its test share, with no extension, test affixes or separators.

Alone, with the folder ./change-control/ on sys.path:

    from change_control.runners import stem_key, test_command
    from change_control.tree import Tree
    print(stem_key('test_money.py'), stem_key('money.py'))   # money money
    print(test_command(Tree('/srv/acme', None), 'acme/tests/test_money.py'))
    # bash acme/tests/test-acme.sh --only test_money.   (its runner runs unittest and takes --only)
"""

import posixpath
import re

from .code_lines import accepted_options
from .kinds import TEST_NAME, kind_of


def stem_key(name):
    """The name without extension, test affixes and separators, for matching a source to its test."""
    base = posixpath.splitext(name)[0]
    base = re.sub(r'^test[-_]|[-_.]test$|\.spec$|Tests?$', '', base)
    return re.sub(r'[-_]', '', base).lower()


def runner_of(tree, path):
    """The package's own runner of the Python test file path: the first shell test script, in the folder of path or
    the nearest folder above it, that runs Python tests (it names unittest, pytest or the file name of path); None
    when there is none."""
    name, folder = posixpath.basename(path), posixpath.dirname(path)
    while True:
        for other in tree.files():
            if posixpath.dirname(other) != folder or other == path or not TEST_NAME.match(posixpath.basename(other)):
                continue
            text = tree.read(other) or ''
            if kind_of(other, text) == 'shell' and (re.search(r'\b(unittest|pytest)\b', text) or name in text):
                return other
        if not folder:
            return None
        folder = posixpath.dirname(folder)


def test_command(tree, path):
    """The command that runs the test file path. A Python test with a __main__ runs by itself; else through its
    package's own runner (runner_of), only its own tests when the runner runs unittest and takes --only (the module
    name and a dot: the start of the names of its tests); else with pytest when the test imports pytest or holds no
    unittest test case, with the standard library's unittest otherwise."""
    kind = kind_of(path, tree.read(path))
    text = tree.read(path) or ''
    if kind == 'shell':
        return f'bash {path}'
    if kind == 'python':
        if '__main__' in text:
            return f'python3 {path}'
        runner = runner_of(tree, path)
        if runner:
            body = tree.read(runner) or ''
            picks = re.search(r'\bunittest\b', body) and '--only' in accepted_options('shell', body)
            return f'bash {runner}' + (f' --only {posixpath.splitext(posixpath.basename(path))[0]}.' if picks else '')
        pytest = re.search(r'^\s*(import pytest|from pytest\b)', text, re.MULTILINE)
        unit = re.search(r'\bunittest\b|\bTestCase\b', text)
        return f'python3 -m pytest {path}' if pytest or not unit else f'python3 -m unittest {path}'
    if kind == 'go':
        return f'go test ./{posixpath.dirname(path) or "."}'
    return f'<the project test runner> {path}'
