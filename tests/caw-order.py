"""The old place of a root hook of the maintenance, which moved to scripts/: it runs nothing, so a session started
before the move stops at every prompt and tool and reads the rules again (the owner's decision of 2026-12-29). The
request remove-tests-stubs removes it.
"""

import sys

sys.stderr.write('Scripts moved: read the project rules again in full.\n')
sys.exit(2)
