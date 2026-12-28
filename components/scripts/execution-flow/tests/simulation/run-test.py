#!/usr/bin/env python3
"""run-test.py <token> <test>: runs one test of the project, when the current step of the flow lists it."""

import json
import subprocess
import sys

import workspace

if len(sys.argv) != 3:
    sys.exit(__doc__)
run = workspace.authorized(sys.argv[1], "run-test", sys.argv[2])
clone = run["data"]["clone"]
before = workspace.content(clone)
code = subprocess.run([sys.executable, "-B", "-m", "unittest", sys.argv[2]], cwd=clone, check=False).returncode
if code == 0:
    known = workspace.passes()
    known[sys.argv[2]] = before
    with open(workspace.PASSES, "w", encoding="utf-8") as file:
        json.dump(known, file)
sys.exit(code)
