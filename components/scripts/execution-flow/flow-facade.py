#!/usr/bin/env python3
"""flow-facade: runs a script of the workspace when the current step of the flow authorizes it. What the step does not
authorize is refused once, and the same again runs outside the flow, with a note of it.

The script it runs knows nothing of the flow and does not change: the rule lives here. It gets its arguments, its
input and its output untouched, and its exit code is the one returned.

Usage:
  flow-facade.py --data <dir> --token <token> --action <action> [--target <target>] -- <command> [<argument>]...

Inputs:
  --data <dir>         where the runs of the flows are kept
  --token <token>      a token of the flow: it names the flow, not the step
  --action <action>    what the command does, as the flow names it (run-test, commit, open...)
  --target <target>    on what, when the step limits it (the test)

Exit: the one of the command; 3 refused, the command did not run; 2 a usage error; 127 the command was not found. A flow
that is broken holds nothing: it says so, and the command runs, but for an action of a merge.

Example:
  flow-facade.py --data .work/flow --token a1b2c3-0123456789ab --action run-test --target test_freight -- \
    python3 -m unittest test_freight
"""

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from execution_flow import outside  # noqa: E402  the machine is imported only to judge: it may be broken


def judge(options):
    """Asks the machine whether the step of the token authorizes the command; it raises when not."""
    from execution_flow.machine import Machine
    from execution_flow.store import Store

    store = Store(options.data)
    Machine(store, os.environ.get('CLAUDE_CODE_SESSION_ID', '')).check(
        options.token, options.action, options.target or None
    )


def main():
    """The command line."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--data', required=True, type=os.path.abspath)
    parser.add_argument('--token', required=True)
    parser.add_argument('--action', required=True)
    parser.add_argument('--target', default='')
    parser.add_argument('command', nargs='+')
    options = parser.parse_args()
    try:
        judge(options)
    except Exception as error:  # whatever broke, the work goes on, but never a merge
        refused, run = type(error).__name__ == 'Refused', getattr(error, 'run', None)
        never = options.action in outside.LISTS['never']
        print(f'{"NOT A VALID FLOW" if refused else "THE FLOW IS BROKEN"}: {error}', file=sys.stderr)
        if run:
            print(f'The flow is at {run["state"]}: where says what to do.', file=sys.stderr)
        if refused or never:
            print(outside.way_on(run, never or getattr(error, 'never', False)), file=sys.stderr)
            return 3
        print('The command runs all the same, outside the flow: say it in your reply.', file=sys.stderr)
    try:
        os.execvp(options.command[0], options.command)
    except OSError as error:
        print(f'error: {options.command[0]}: {error.strerror}', file=sys.stderr)
        return 127


if __name__ == '__main__':
    sys.exit(main())
