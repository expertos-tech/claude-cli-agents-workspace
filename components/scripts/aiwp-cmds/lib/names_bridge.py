#!/usr/bin/env python3
"""names_bridge: the session names of the open works, asked to the program of a side.

Usage: names_bridge.py --profile <file>     (the JSON of the works on stdin, the same JSON named on stdout)

workbranch gives the works on stdin, each request as request:<name>; the program the profile's
caller.programs.session_names names takes them as its argument, each request by its name: <program> works <json>. Its
output goes to stdout as it is. Exit: the program's; 2 a usage error.
"""

import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import caller  # noqa: E402
import index_bridge  # noqa: E402


def main(argv):
    """Runs the side's program with the works read from stdin."""
    try:
        if len(argv) != 2 or argv[0] != '--profile':
            raise caller.Usage('names_bridge.py --profile <file>')
        program = caller.Profile(argv[1]).program('session_names')
    except caller.Usage as error:
        print(f'error: {error}', file=sys.stderr)
        return 2
    return subprocess.run([sys.executable, '-I', '-B', program, 'works', index_bridge.plain_works(sys.stdin.read())],
                          stdin=subprocess.DEVNULL, check=False).returncode  # fmt: skip


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
