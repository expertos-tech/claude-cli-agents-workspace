#!/usr/bin/env python3
"""run-test.py <clone> "<test>": runs one test of the last list, as the list names it, and keeps its result."""

import os
import shlex
import subprocess
import sys

import workspace

if len(sys.argv) != 3:
    sys.exit(__doc__)
line = [sys.executable, workspace.program('flow-tests.py'), 'run', '--repo', os.path.abspath(sys.argv[1])]
line += ['--data', os.path.join(workspace.WORK, 'flow'), '--', *shlex.split(sys.argv[2])]
code = subprocess.run(line, check=False).returncode
workspace.log(f'run-test {sys.argv[2]}: {"passed" if code == 0 else "failed"}')
sys.exit(code)
