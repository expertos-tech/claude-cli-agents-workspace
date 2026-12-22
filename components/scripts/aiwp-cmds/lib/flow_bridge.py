#!/usr/bin/env python3
"""flow_bridge: the git flow program of a side; the one question of workbranch it does not know, check-push, goes to
the flow component.

Usage: flow_bridge.py --profile <file> <command> [args]

Every command goes to the program the profile's caller.programs.git_flow names, its output and exit code as they are;
but a start the program gives from before the adoption of the flow is refused where the profile's caller.pre_adoption is
refuse, naming the branch and the base the repository lacks.

check-push goes, as it is given, to <the profile's caller.scripts>/flow/flow.py: never a force, and with --locks (a
session) only the branch itself.
Exit: the program's.
"""

import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import caller  # noqa: E402


def adopted_start(words, args):
    """The program's own answer to start (its words and the args), its exit code returned; raises caller.Refused for
    one that comes from before the adoption."""
    done = subprocess.run([*words, *args], capture_output=True, text=True, stdin=subprocess.DEVNULL, check=False)
    if done.returncode == 0 and done.stdout.split()[2:3] == ['pre-adoption']:
        branch = args[-1]
        asked = subprocess.run([*words, 'base', branch], capture_output=True, text=True, stdin=subprocess.DEVNULL,
                               check=False)  # fmt: skip
        base = asked.stdout.strip() or 'its base'
        raise caller.Refused(f'{branch} starts from {base}, and the repository has no {base}')
    sys.stdout.write(done.stdout)
    sys.stderr.write(done.stderr)
    return done.returncode


def main(argv):
    """Answers a start from before the adoption where the profile refuses it; becomes the flow component for check-push
    and the side's program for any other command."""
    try:
        if len(argv) < 3 or argv[0] != '--profile':
            raise caller.Usage('flow_bridge.py --profile <file> <command> [args]')
        profile = caller.Profile(argv[1])
        words = [sys.executable, '-I', '-B', profile.program('git_flow')]
        if argv[2] == 'check-push':
            words = [sys.executable, '-I', '-B', os.path.join(profile.scripts, 'flow', 'flow.py')]
        elif argv[2] == 'start' and profile.caller.get('pre_adoption') == 'refuse':
            return adopted_start(words, argv[2:])
    except caller.Usage as error:
        print(f'error: {error}', file=sys.stderr)
        return 2
    except caller.Refused as error:
        print(f'refused: {error}', file=sys.stderr)
        return 1
    sys.stdout.flush()
    os.execv(sys.executable, [*words, *argv[2:]])


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
