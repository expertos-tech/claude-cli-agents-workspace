#!/usr/bin/env python3
"""ask-free: the session asks the person to release a flow that is wrong. It only leaves the request; the person answers
it with free-flow.py. It never uses the machine, which may be what is broken.

Usage:
  ask-free.py --data <dir> [--token <token>] "<what is wrong, in one line, in the person's language>"

  --token <token>   any token of the flow; with none, the request is for every flow (no flow opens at all)
  --command <line>  the command of the workspace the person runs, in place of free-flow.py

Exit: 0 asked; 2 a usage error.
"""

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from execution_flow import release  # noqa: E402


def main():
    """The command line."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--data', required=True, type=os.path.abspath)
    parser.add_argument('--token', default='')
    parser.add_argument(
        '--command', default='', help='what the person runs, when the workspace has a command of its own'
    )
    parser.add_argument('why')
    options = parser.parse_args()
    name = options.token.partition('-')[0] if options.token else release.WORKSPACE
    try:
        release.ask(options.data, name, options.why)
    except ValueError as error:
        print(f'error: {error}', file=sys.stderr)
        return 2
    print('Asked. Now end your turn asking the person to run, in a terminal of their own, never you:')
    print(f'  {options.command or "python3 " + os.path.join(HERE, "free-flow.py") + " --data " + options.data}')
    print('When they say "go on", ask where the flow is.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
