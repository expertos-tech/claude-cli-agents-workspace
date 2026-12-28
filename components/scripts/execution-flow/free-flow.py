#!/usr/bin/env python3
"""free-flow: the person releases a flow that is wrong, so it never holds the work. Only a person runs it, in a
terminal of their own: called from a Claude Code session, or with no terminal, it refuses.

Usage:
  free-flow.py --data <dir>                       choose a flow and release it up to its end
  free-flow.py --data <dir> --all [--hours <n>]   release every flow of the folder, for 24 hours or the ones given
  free-flow.py --data <dir> --lock                end every release

It asks the reason and a confirmation, then prints one token, "<run>-all-<hash>" ("all-<hash>" for everything). That
token authorizes every script to the end, with no other token. The session finds it by itself (execution-flow.py
where), or it can be pasted there. What is done under it is kept in <dir>/free/log.jsonl: what the flow has to learn.

It frees only the flow: what protects a merge, a promotion or a secret stays as it is.

Exit: 0 done; 2 a usage error; 3 refused: a session, no terminal, or not confirmed.
"""

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from execution_flow import release  # noqa: E402  never the machine: it may be what is broken
from execution_flow.store import Store  # noqa: E402

SESSION = ('CLAUDECODE', 'CLAUDE_CODE_SESSION_ID')


class Stop(Exception):
    """Nothing is released; its text says why."""


def open_flows(data):
    """(run, line to show) of each run not ended, the ones that cannot be read included."""
    folder = os.path.join(data, 'runs')
    names = sorted(name[:-5] for name in os.listdir(folder) if name.endswith('.json')) if os.path.isdir(folder) else []
    found = []
    for name in names:
        try:
            run = Store(data).read(name)
            if run and run['state'] != 'end':
                found.append((name, f'{run["skill"]} {name}  at {run["state"]}  {run["text"][:60]}'))
        except (ValueError, KeyError, TypeError):
            found.append((name, f'{name}  its file cannot be read'))
    return found


def choose(data, ask, say):
    """The run the person chooses."""
    flows = open_flows(data)
    if not flows:
        raise Stop('no open flow here; --all releases the scripts with no flow')
    for number, (_, line) in enumerate(flows, 1):
        say(f'  {number}  {line}')
    answer = ask('Release which one? ')
    if not answer.isdigit() or not 1 <= int(answer) <= len(flows):
        raise Stop(f'{answer or "nothing"} is not one of them')
    return flows[int(answer) - 1][0]


def free(options, ask, say):
    """Asks what is needed and gives the release."""
    name = release.WORKSPACE if options.all else choose(options.data, ask, say)
    reason = ask('Why? ')
    if not reason:
        raise Stop('a release needs its reason: it is what the flow has to learn')
    word = 'all' if options.all else name
    if ask(f'Type {word} to confirm: ') != word:
        raise Stop('not confirmed')
    given = release.grant(options.data, name, reason, options.hours if options.all else None)
    say(f'Released {"every flow until " + given["until"] if options.all else "to its end"}. Token: {given["token"]}')
    say('Tell the session "go on", or paste the token there.')


def lock(data, say):
    """Ends every release of the folder."""
    folder = os.path.join(data, 'free')
    names = [name[:-5] for name in os.listdir(folder) if name.endswith('.json')] if os.path.isdir(folder) else []
    ended = [name for name in names if release.end(data, name)]
    say(f'Releases ended: {", ".join(sorted(ended)) or "none"}')


def main():
    """The command line."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--data', required=True, type=os.path.abspath)
    parser.add_argument('--all', action='store_true')
    parser.add_argument('--hours', type=int, default=24)
    parser.add_argument('--lock', action='store_true')
    options = parser.parse_args()
    if options.hours < 1:
        parser.error('--hours: at least 1')
    try:
        if any(os.environ.get(name) for name in SESSION):
            raise Stop('this is a Claude Code session: only the person releases a flow, in a terminal of their own')
        try:
            read, write = open('/dev/tty', encoding='utf-8'), open('/dev/tty', 'w', encoding='utf-8')
        except OSError as error:
            raise Stop('there is no terminal here: only the person releases a flow, in one of their own') from error
        with read, write:

            def say(line):
                """Shows a line in the terminal."""
                print(line, file=write, flush=True)

            def ask(question):
                """The answer typed in the terminal."""
                print(question, end='', file=write, flush=True)
                return read.readline().strip()

            if options.lock:
                lock(options.data, say)
            else:
                free(options, ask, say)
    except Stop as stop:
        print(f'refused: {stop}', file=sys.stderr)
        return 3
    return 0


if __name__ == '__main__':
    sys.exit(main())
