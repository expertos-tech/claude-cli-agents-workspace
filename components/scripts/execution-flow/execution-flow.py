#!/usr/bin/env python3
"""execution-flow: the state machine of a skill. Tell it what you will do and it answers with the next step; give it the
result of that step and it answers with the one after, up to the end.

Usage:
  execution-flow.py start --data <dir> --flow <file> --actions <program> [--session <id>] [--json] -- <text>
  execution-flow.py done  --data <dir> <token> <result> [--set <name>=<value>]... [--given] [--json]
                          --given: a program answers, so the answer shows what it gave
  execution-flow.py done  --data <dir> <token> --goto <state> [--set <name>=<value>]... [--json]
  execution-flow.py where --data <dir> [<token> | --session <id>] [--json]
  execution-flow.py again --data <dir> <token> [--json]
  execution-flow.py check --data <dir> <token> <action> [<target>]
  execution-flow.py verify --flow <file>

Commands:
  start   a new run of the flow with what the person typed; prints the first step
  done    the result of the current step, one of those it lists; prints the next step. --set gives what the result
          needs; the same name twice makes a list
  where   the current step again, changing nothing: after the context was lost, or when in doubt. With no token, the
          runs not ended, of one session or of all
  again   runs once more a step of the program that failed (exit 4)
  check   for a script, before it acts: exit 0 when the current step authorizes the action, on that target
  verify  whether a flow file can be used

The token of each step comes only from the answer of this program, and is valid only while the flow is at that step.
Pass it to the scripts the step authorizes. Never invent one, never reuse an old one.

A flow that is wrong never holds the work: the person releases it (free-flow.py, never run by a session). Its token
then is one, "<run>-all-<hash>", good for every script up to the end; any result is taken, and --goto goes to any
step.

Inputs:
  --data <dir>         where the runs are kept (<dir>/runs/<run>.json); created when missing
  --flow <file>        the flow, JSON (./flows/)
  --actions <program>  does the steps of the program and proves results: <program> act <state>, <program> proof <name>,
                       <program> commands; the run as JSON on its standard input, a JSON object on its output

Exit: 0 done; 2 a usage error or a flow that cannot be used; 3 refused: not valid at this step, nothing changed;
      4 the actions program failed: the flow stays at that step (again).

Examples:
  execution-flow.py start --data .work/flow --flow flows/request.json --actions ./actions -- "fix the freight"
  execution-flow.py done --data .work/flow a1b2c3-0123456789ab failed --set failures=test_freight
  execution-flow.py check --data .work/flow a1b2c3-0123456789ab run-test test_freight
"""

import argparse
import json
import os
import shlex
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from execution_flow import flow as flows  # noqa: E402
from execution_flow import release  # noqa: E402
from execution_flow.config import section  # noqa: E402
from execution_flow.machine import ActionError, Machine, Refused  # noqa: E402
from execution_flow.store import Store  # noqa: E402

LINE = '\n         '


def given(data):
    """What a result gave, for a line of the past."""
    kept = [f'{name}={value}'[:120] for name, value in data.items() if value != []]
    return f' ({", ".join(kept)})' if kept else ''


def view(run, data_dir):
    """What the caller needs to know of a run: its step, what it may do, and the call that answers it."""
    flow = flows.load(run['flow'])
    state = flow['states'][run['state']]
    free = None if run.get('locked') else release.of(data_dir, run['id'])
    token = free['token'] if free else run['token']
    failed = not free and state['who'] == 'program' and run['state'] != flows.END
    stuck = failed and run.get('broken', 0) > 1
    by_hand = bool(free) and state['who'] == 'program' and run['state'] != flows.END
    answers = {}
    for result in [] if failed else state.get('results', {}):
        needs = state.get('saves', []) if by_hand else state.get('needs', {}).get(result, [])
        answers[result] = ' '.join(f'--set {name}=<{name}>' for name in needs)
    allows = {}
    for action, source in ({} if failed else state.get('allows', {})).items():
        only = None if source is None else run['data'].get(source, [])
        command = run['commands'].get(action, '')
        for name, value in {**run['data'], 'token': token}.items():
            command = command.replace(f'{{{name}}}', shlex.quote(value) if isinstance(value, str) else '')
        allows[action] = {'command': command, 'only': [only] if isinstance(only, str) else only}
    by_program, new = [], {}
    for past in reversed(run['history']):
        if past['who'] != 'program':
            break
        by_program.insert(0, f'{past["state"]}: {past["result"]}')
        new = {**past['data'], **new}
    entry = f'python3 {shlex.quote(os.path.abspath(__file__))}'
    where_it_is = '' if run.get('entry') else f'--data {shlex.quote(data_dir)} '
    call = f'{run.get("entry") or entry} {"again" if failed else "done"} {where_it_is}{token}'
    return {
        'skill': run['skill'],
        'run': run['id'],
        'step': run['step'],
        'state': run['state'],
        'who': 'by hand' if by_hand else state['who'],
        'do': state['do'],
        'text': run['text'],
        'doneByProgram': by_program,
        'data': run['data'],
        'new': [name for name in new if name in run['data']],
        'past': [f'{past["state"]}: {past["result"]}{given(past["data"])}' for past in run['history']],
        'allows': allows,
        'token': token,
        'free': free['reason'] if free else '',
        'outside': run.get('outside', []),
        'call': '' if run['state'] == flows.END or stuck else call,
        'stuck': stuck,
        'results': answers,
        'never': [rule['what'] for rule in flow.get('never', [])],
        'mayEndTurn': stuck or bool(free) or state['who'] == 'person' or run['state'] == flows.END,
    }


def show(seen, whole):
    """The view as text; whole: with what each step does not repeat, the text of the person, what is never
    done and the last steps."""
    for past in seen['doneByProgram']:
        print(f'DONE   by the program: {past}')
    print(f'FLOW   {seen["skill"]} {seen["run"]}, step {seen["step"]}: {seen["state"]}')
    who = {
        'ai': '',
        'person': 'Ask the person, then give the answer: ',
        'program': 'The program itself failed at this step, not you; what you gave before was kept: ',
        'by hand': 'The program should do this step. Do it yourself, then give its result and what it leaves: ',
    }
    print(f'DO     {"" if seen["state"] == flows.END else who[seen["who"]]}{seen["do"]}')
    if seen['stuck']:
        print('STOP   It failed twice: do not repair it, do not go around it. Only the person goes on from here.')
    for done in seen['outside']:
        print(f'OUTSIDE THE FLOW: {done}')
    if seen['outside']:
        print('Say it in your reply: the flow is wrong there, and stays so until it is fixed.')
    if seen['free']:
        print(f'FREE   the person released this flow to its end: {seen["free"]}')
    if seen['free'] and whole:
        print(
            '       The step is a suggestion: any result is taken, --goto <state> goes to any step, and this token is'
        )
        print(f'       good for every script: {seen["token"]}')
    if whole:
        print(f'TEXT   {seen["text"]}')
        for rule in seen['never']:
            print(f'NEVER  {rule}')
        for past in seen['past'][-section('stepsShown') :]:
            print(f'PAST   {past}')
    for name, value in seen['data'].items():
        if value in ([], '') or not (whole or name in seen['new']):
            continue
        said = list(map(str, value)) if isinstance(value, list) else [str(value)]
        long = len(said) > 1 and any(' ' in one for one in said)
        print(f'DATA   {name} = {(LINE if long else ", ").join(["", *said] if long else said)}')
    for action, may in seen['allows'].items():
        print(f'MAY    {action}' + (f': {may["command"]}' if may['command'] else ''))
        if may['only'] is not None:
            print(f'       only: {", ".join(may["only"])}')
    if not seen['call']:
        return
    print(f'THEN   {seen["call"]}' + (' <result>, one of:' if seen['results'] else ''))
    for result, needs in seen['results'].items():
        print(f'       {result} {needs}'.rstrip())
    if not seen['mayEndTurn']:
        print('Do not end your turn at this step: do it, then make that call.')


def answer(run, options, whole=False):
    """Prints where the run is; under --given, what the answer itself gave too: a program gave it, and nobody saw it."""
    seen = view(run, options.data)
    if getattr(options, 'given', False):
        seen['new'] += [name for name in settings(options.set) if name in run['data'] and name not in seen['new']]
    print(json.dumps(seen, ensure_ascii=False, indent=2)) if options.json else show(seen, whole)


def settings(pairs):
    """name=value pairs; a name given twice makes a list."""
    data = {}
    for pair in pairs:
        name, equal, value = pair.partition('=')
        if not name or not equal:
            raise ValueError(f'--set {pair}: not <name>=<value>')
        if name in data:
            data[name] = (data[name] if isinstance(data[name], list) else [data[name]]) + [value]
        else:
            data[name] = value
    return data


def actions_of(options):
    """The actions of a call: the absolute path of a file, or a command line as given."""
    return os.path.abspath(options.actions) if os.path.exists(options.actions) else options.actions


def where(machine, options):
    """The command where."""
    if options.token:
        run = machine.store.read(options.token.partition('-')[0])
        if run is None:
            raise Refused(f'{options.token} is not a token of any flow')
        return answer(run, options, whole=True)
    runs = [run for run in machine.store.all() if run['state'] != flows.END]
    if options.session:
        runs = [run for run in runs if run['session'] == options.session] or runs
    if len(runs) == 1:
        return answer(runs[0], options, whole=True)
    everything = release.of(options.data, release.WORKSPACE)
    if everything and not options.json:
        print(f'FREE   every script until {everything["until"]}, token {everything["token"]}: {everything["reason"]}')
    if options.json:
        return print(json.dumps([view(run, options.data) for run in runs], ensure_ascii=False, indent=2))
    print(f'{len(runs)} flows not ended' + (': where <token> shows one' if runs else ''))
    for run in runs:
        print(f'  {run["token"]}  {run["skill"]}  {run["state"]}  {run["text"][:60]}')


def parser():
    """The arguments of each command."""
    top = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = top.add_subparsers(dest='command', required=True)

    def command(name, data=True, as_json=True):
        """A command with the options most of them share."""
        sub = commands.add_parser(name, description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
        if data:
            sub.add_argument('--data', required=True, type=os.path.abspath)
        if as_json:
            sub.add_argument('--json', action='store_true')
        return sub

    sub = command('start')
    sub.add_argument('--flow', required=True, type=os.path.abspath)
    sub.add_argument('--actions', required=True)
    sub.add_argument('--session', default='')
    sub.add_argument('--entry', default='')
    sub.add_argument('text', nargs='+')
    sub = command('done')
    sub.add_argument('token')
    sub.add_argument('result', nargs='?')
    sub.add_argument('--goto', metavar='STATE')
    sub.add_argument('--set', action='append', default=[], metavar='NAME=VALUE')
    sub.add_argument('--given', action='store_true')
    sub = command('where')
    sub.add_argument('token', nargs='?')
    sub.add_argument('--session', default='')
    command('again').add_argument('token')
    sub = command('check', as_json=False)
    sub.add_argument('token')
    sub.add_argument('action')
    sub.add_argument('target', nargs='?')
    command('verify', data=False, as_json=False).add_argument('--flow', required=True, type=os.path.abspath)
    return top


def run_command(options):
    """Does what the command line asks."""
    if options.command == 'verify':
        flows.load(options.flow)
        return print('ok')
    machine = Machine(Store(options.data))
    if options.command == 'start':
        answer(
            machine.start(options.flow, actions_of(options), ' '.join(options.text), options.session, options.entry),
            options,
            whole=True,
        )
    elif options.command == 'done':
        if bool(options.result) == bool(options.goto):
            raise ValueError('done takes a result, or --goto')
        answer(machine.done(options.token, options.result, settings(options.set), options.goto), options)
    elif options.command == 'again':
        answer(machine.again(options.token), options)
    elif options.command == 'check':
        run = machine.check(options.token, options.action, options.target)
        print(f'authorized: {options.action} at {run["state"]}')
    else:
        where(machine, options)


def way_out(options, run=None):
    """What to do when the flow itself is wrong."""
    token = run['token'] if run else getattr(options, 'token', None) or '<token>'
    print(release.way_out(options.data, token, HERE, run), file=sys.stderr)


def main():
    """The command line."""
    options = parser().parse_args()
    try:
        run_command(options)
    except json.JSONDecodeError as error:
        print(f'failed: a run cannot be read: {error}', file=sys.stderr)
        way_out(options)
        return 4
    except (flows.FlowError, ValueError) as error:
        print(f'error: {error}', file=sys.stderr)
        return 2
    except (Refused, ActionError) as error:
        failed = isinstance(error, ActionError)
        print(f'{"failed" if failed else "NOT A VALID FLOW"}: {error}', file=sys.stderr)
        if error.run:
            print('The flow is here:', file=sys.stderr)
            sys.stdout, out = sys.stderr, sys.stdout
            show(view(error.run, options.data), whole=True)
            sys.stdout = out
        way_out(options, error.run)
        return 4 if failed else 3
    return 0


if __name__ == '__main__':
    sys.exit(main())
