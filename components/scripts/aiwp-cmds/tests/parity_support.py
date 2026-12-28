"""What the tests of parity.py and parity/ (test_parity_*.py) share: the places of the command, the runner, the
guide and the plan, the canned shas and work, the writing of a file, the run of parity.py as a command and
Temporary, a test with a temporary folder. It holds no test, and its name does not start with test_, so
discovery never takes it for tests."""

import json
import os
import subprocess
import sys
import tempfile
import unittest

import scratch  # noqa: F401  (TMPDIR, required: scratch.py)

HERE = os.path.dirname(os.path.abspath(__file__))
COMMAND = os.path.dirname(HERE)
SCRIPT = os.path.join(HERE, 'parity.py')
REPOSITORY = os.path.normpath(os.path.join(COMMAND, '..', '..', '..'))
GUIDE = os.path.join(REPOSITORY, 'components', 'scripts', 'docs', 'guide', 'aiwp-cmds.md')
PLAN = os.path.join(REPOSITORY, 'maintainers', 'plans', 'planning', 'aiwp-cmds-unified-inventory.md')

A, B = 'a1' * 20, 'b2' * 20
WORK = '2026-12-07-add-export'


def read_json(path):
    """A JSON file."""
    with open(path, encoding='utf-8') as handle:
        return json.load(handle)


def write(path, text, mode=0o644):
    """Writes a file and its folders."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write(text)
    os.chmod(path, mode)


def call_parity(*words, **options):
    """parity.py run as a command."""
    return subprocess.run([sys.executable, '-I', '-B', SCRIPT, *words], capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, check=False, **options)  # fmt: skip


class Temporary(unittest.TestCase):
    """A test with a temporary folder."""

    def setUp(self):
        """Makes the folder."""
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.top = os.path.realpath(holder.name)
