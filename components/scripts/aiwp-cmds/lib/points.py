#!/usr/bin/env python3
"""points: the programs a side runs at a fixed point of a command, one after the other.

Usage: points.py --profile <file> <after_open|before_close|status> [<options>] <work> [<path> <branch>]...
       points.py --profile <file> status_all      (aiwp-cmds.sh runs it after a status of every work)

Runs each argv of the profile's caller.points.<point>, in order, with the words given after the point, from
the folder it was started in, their output as it is. One that fails never stops the next.
Exit: 0 every program passed (or none is named); 1 one failed; 2 a usage error.
"""

import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import caller  # noqa: E402


def main(argv):
    """Runs the programs of one point; returns the exit code."""
    try:
        if len(argv) < 3 or argv[0] != '--profile' or argv[2] not in caller.POINTS:
            raise caller.Usage(f'points.py --profile <file> <{"|".join(caller.POINTS)}> [args]')
        profile = caller.Profile(argv[1])
        programs = [profile.argv(words) for words in profile.section('points').get(argv[2]) or []]
    except caller.Usage as error:
        print(f'error: {error}', file=sys.stderr)
        return 2
    failed = False
    for words in programs:
        try:
            done = subprocess.run([*words, *argv[3:]], stdin=subprocess.DEVNULL, check=False)
            failed = failed or done.returncode != 0
        except OSError as error:
            print(f'attention: {words[0]} could not run: {error}', file=sys.stderr)
            failed = True
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
