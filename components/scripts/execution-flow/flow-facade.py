#!/usr/bin/env python3
"""flow-facade: runs a script of the workspace only when the current step of the flow authorizes it.

The script it runs knows nothing of the flow and does not change: the rule lives here. It gets its arguments, its
input and its output untouched, and its exit code is the one returned.

Usage:
  flow-facade.py --data <dir> --token <token> --action <action> [--target <target>] -- <command> [<argument>]...

Inputs:
  --data <dir>         where the runs of the flows are kept
  --token <token>      the token of the current step, or the one of a release the person gave
  --action <action>    what the command does, as the flow names it (run-test, commit, open...)
  --target <target>    on what, when the step limits it (the test)

Exit: the one of the command; 3 refused, the command did not run; 4 the flow could not be read, the command did not
run; 2 a usage error; 127 the command was not found.

Example:
  flow-facade.py --data .work/flow --token a1b2c3-0123456789ab --action run-test --target test_freight -- \
    python3 -m unittest test_freight
"""

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from execution_flow import release  # noqa: E402  the machine is imported only with no release: it may be broken


def judge(options, token):
    """Asks the machine whether the step of the token authorizes the command; it raises when not."""
    from execution_flow.machine import Machine
    from execution_flow.store import Store

    Machine(Store(options.data)).check(token, options.action, options.target or None, strict=True)


def step_token(options):
    """The token of the step a released run is at."""
    from execution_flow.store import Store

    run = Store(options.data).read(options.token.partition('-')[0])
    if run is None:
        raise ValueError('no flow was open')
    return run['token']


def authorize(options):
    """Returns when the command may run; else raises what the machine raises."""
    named = f'{options.action} {options.target}'.strip()
    if options.action not in release.LISTS['neverReleased'] and release.find(options.data, options.token):
        try:
            judge(options, step_token(options))
        except Exception as error:  # allowed all the same: what the flow has to learn
            release.note(options.data, options.token, f'{named}: {error}')
        return
    judge(options, options.token)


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
        authorize(options)
    except Exception as error:  # whatever broke, the command does not run and the person is told the way out
        refused = type(error).__name__ == 'Refused'
        print(f'{"NOT A VALID FLOW" if refused else "THE FLOW IS BROKEN"}: {error}', file=sys.stderr)
        run = getattr(error, 'run', None)
        if run:
            print(f'The flow is at {run["state"]}: execution-flow.py where says what to do.', file=sys.stderr)
        print(release.way_out(options.data, options.token, HERE, run), file=sys.stderr)
        return 3 if refused else 4
    try:
        os.execvp(options.command[0], options.command)
    except OSError as error:
        print(f'error: {options.command[0]}: {error.strerror}', file=sys.stderr)
        return 127


if __name__ == '__main__':
    sys.exit(main())
