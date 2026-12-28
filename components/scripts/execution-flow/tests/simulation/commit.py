#!/usr/bin/env python3
"""commit.py <token> <message>: commits everything in the clone and pushes it, when the current step is the commit."""

import sys

import workspace

if len(sys.argv) != 3:
    sys.exit(__doc__)
clone = workspace.authorized(sys.argv[1], "commit")["data"]["clone"]
workspace.git(clone, "add", "-A")
workspace.git(clone, "commit", "-q", "-m", sys.argv[2])
workspace.git(clone, "push", "-q")
print(workspace.git(clone, "log", "-1", "--stat", "--format=%h %s"))
