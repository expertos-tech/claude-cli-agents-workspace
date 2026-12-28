#!/usr/bin/env python3
"""commit.py <clone> <message>: commits everything in the clone and pushes it. It knows nothing of the flow."""

import sys

import workspace

if len(sys.argv) != 3:
    sys.exit(__doc__)
clone = sys.argv[1]
workspace.git(clone, 'add', '-A')
workspace.git(clone, 'commit', '-q', '-m', sys.argv[2])
workspace.git(clone, 'push', '-q')
workspace.log('commit')
print(workspace.git(clone, 'log', '-1', '--stat', '--format=%h %s'))
