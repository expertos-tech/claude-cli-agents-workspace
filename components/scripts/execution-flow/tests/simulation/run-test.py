#!/usr/bin/env python3
"""run-test.py <clone> <test>: runs one test of the project. It knows nothing of the flow."""

import json
import subprocess
import sys

import workspace

if len(sys.argv) != 3:
    sys.exit(__doc__)
clone = sys.argv[1]
before = workspace.content(clone)
code = subprocess.run([sys.executable, '-B', '-m', 'unittest', sys.argv[2]], cwd=clone, check=False).returncode
workspace.log(f'run-test {sys.argv[2]}: {"passed" if code == 0 else "failed"}')
if code == 0:
    known = workspace.passes()
    known[sys.argv[2]] = before
    with open(workspace.PASSES, 'w', encoding='utf-8') as file:
        json.dump(known, file)
sys.exit(code)
