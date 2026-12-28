#!/usr/bin/env python3
"""free-flow: the person answers the requests of the sessions to release a flow that is wrong. Only a person runs it, in
a terminal of their own: called from a Claude Code session, or with no terminal, it refuses.

Usage:
  free-flow.py --data <dir>          shows the requests (ask-free.py); choose one, then y or n
  free-flow.py --data <dir> --all    releases every flow for 24 hours, with no request: only y or n
  free-flow.py --data <dir> --lock   ends every release

y gives one token, good for every script to the end of that flow; the session finds it by itself. What is done under
it is kept in <dir>/free/log.jsonl: what the flow has to learn. It frees only the flow: what protects a merge, a
promotion or a secret stays as it is.

Exit: 0 done, or nothing to answer; 2 a usage error; 3 refused: a session, or no terminal.
"""

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from execution_flow import release  # noqa: E402  never the machine: it may be what is broken

SESSION = ('CLAUDECODE', 'CLAUDE_CODE_SESSION_ID')


def answer(data, name, why, ask, say):
    """y or n for one release; anything but y is n."""
    if ask('Release it? (y/n) ').lower() not in ('y', 'yes', 's', 'sim'):
        release.drop_ask(data, name)
        return say('Not released.')
    release.grant(data, name, why)
    return say('Released. Tell the session to go on.')


def requests(data, ask, say):
    """Shows the requests and answers the one chosen."""
    asked = release.asked(data)
    if not asked:
        return say('No request.')
    for number, request in enumerate(asked, 1):
        say(f'  {number}  {request["about"]}\n     {request["why"]}')
    chosen = ask('Which one? ')
    if not chosen.isdigit() or not 1 <= int(chosen) <= len(asked):
        return say('None chosen.')
    request = asked[int(chosen) - 1]
    return answer(data, request['name'], request['why'], ask, say)


def main():
    """The command line."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--data', required=True, type=os.path.abspath)
    parser.add_argument('--all', action='store_true')
    parser.add_argument('--lock', action='store_true')
    options = parser.parse_args()
    if any(os.environ.get(name) for name in SESSION):
        print('refused: this is a Claude Code session: only the person releases a flow, in a terminal', file=sys.stderr)
        return 3
    try:
        read, write = open('/dev/tty', encoding='utf-8'), open('/dev/tty', 'w', encoding='utf-8')
    except OSError:
        print('refused: there is no terminal here: only the person releases a flow, in one', file=sys.stderr)
        return 3
    with read, write:

        def say(line):
            """Shows a line in the terminal."""
            print(line, file=write, flush=True)

        def ask(question):
            """The answer typed in the terminal."""
            print(question, end='', file=write, flush=True)
            return read.readline().strip()

        if options.lock:
            say(f'Releases ended: {", ".join(release.end_all(options.data)) or "none"}')
        elif options.all:
            say('Every flow, for 24 hours.')
            answer(options.data, release.WORKSPACE, 'released by the person, with no request', ask, say)
        else:
            requests(options.data, ask, say)
    return 0


if __name__ == '__main__':
    sys.exit(main())
