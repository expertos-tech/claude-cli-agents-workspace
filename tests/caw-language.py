"""The old place of a root hook of the maintenance, kept so a session started before the move of the maintenance's
scripts to scripts/ keeps its hooks: they run through workspace/scripts/run-cached.py, which exits 2 on a script it
cannot read, and an exit 2 of a UserPromptSubmit or PreToolUse hook blocks the prompt or the tool. It runs the script
of the same name in scripts/ as the main program, with the same arguments and stdin. The request remove-tests-stubs
removes it.
"""

import os
import runpy

runpy.run_path(
    os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts', os.path.basename(__file__)),
    run_name='__main__',
)
