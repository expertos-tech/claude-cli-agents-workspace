#!/usr/bin/env python3
"""workspace-flow: the flows on one workspace, by one short command. The workspace has a script of its own that calls it
with its root and its side file; every answer names that script, never this one.

Usage: workspace-flow.py --root <dir> --side <file> <command>

Commands of a session:
  start <skill> -- <what the person typed after it>   the first step
  done <token> <result> [--set <name>=<value>]...     the next step
  where [<token>]                                     the current step again, after the context was lost
  again <token>                                       once more a step of the program that failed
  done <token> --goto <state>                         another step, when none of the results leads where the work is
  run <token> commit|commit-request -- <command>      git add or git commit
  prove <token>                                       runs the tests of the step, then goes to the next one
  copy <token>                                        publishes the Docker copy of the work, then goes to the next step
  test <token> "<test>" [<argument>]...               a test of the list, alone: one of a suite, with its cases
  diff <token> [<path>]...                            what the work changed, from its base: only read
Command of the hooks: hook prompt|session|stop|write|bash (execution_flow/hooks.py)

The flow is tried first and never stops the work: what a step does not authorize is refused once, and the same again
runs outside the flow, with a note of it. Any token of a flow names it, whatever the step.

Exit: the one of the program behind each command (execution-flow.py, flow-facade.py, flow-tests.py); 2 a usage error.
"""

import argparse
import json
import os
import shlex
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from execution_flow import commit_message  # noqa: E402
from execution_flow.config import section  # noqa: E402
from execution_flow.side import Side, SideError, git, quoted  # noqa: E402

PYTHON = [sys.executable, '-I', '-B']


def go(program, *arguments):
    """Becomes another program of this folder."""
    os.execv(sys.executable, [*PYTHON, os.path.join(HERE, program), *arguments])


def myself(side):
    """This program with its workspace, as a command line."""
    return [*PYTHON, os.path.abspath(__file__), '--root', side.root, '--side', side.config_path]


def run_of(side, token):
    """The flow a token names, or the open one of the session."""
    from execution_flow.store import Store

    run = Store(side.data).named(token, os.environ.get('CLAUDE_CODE_SESSION_ID', ''))
    if run is None:
        raise SideError(f'{token} names no flow, and this session has none open: {side.entry} start opens one')
    return run


def actions_of(skill):
    """The actions of the flow of a skill."""
    from execution_flow import merge_actions, new_request_actions, request_actions

    return {'request': request_actions, 'merge': merge_actions, 'new-request': new_request_actions}[skill]


def start(side, words):
    """The first step of a skill."""
    skill, text = words[0], ' '.join(words[2:] if words[1:2] == ['--'] else words[1:])
    if skill not in side.config['flows']:
        raise SideError(f'{skill} has no flow: {", ".join(side.config["flows"])}')
    session = os.environ.get('CLAUDE_CODE_SESSION_ID', '')
    flow = os.path.join(HERE, side.config['flows'][skill])
    line = ['--data', side.data, '--flow', flow, '--actions', quoted(*myself(side), '_actions', skill)]
    go('execution-flow.py', 'start', *line, '--entry', side.entry, '--session', session, '--', text)


def run_script(side, words):
    """A script behind the facade."""
    cut = words.index('--')
    target = words[words.index('--target') + 1] if '--target' in words[:cut] else ''
    if words[1] not in section('commit')['actions']:
        raise SideError(f'run is only for a commit, not for {words[1]}')
    why = commit_message.not_a_commit(words[cut + 1 :])
    if why:
        raise SideError(f'it did not run: {why}')
    why = commit_message.wrong(words[cut + 1 :], side.config['commit'])
    if why:
        raise SideError(f'the commit did not run, its message breaks the format of the workspace:\n{why}')
    line = ['--data', side.data, '--token', words[0], '--action', words[1], '--target', target]
    go('flow-facade.py', *line, '--', *words[cut + 1 :])


def listed(side, token, given):
    """A test as the step lists it, then the arguments given with it; as given when the list has none like it."""
    from execution_flow.machine import as_list

    data = run_of(side, token)['data']
    names = [name for key in ('tests', 'failures') for name in as_list(data.get(key, []))]
    found = [name for name in names if given == name or given.startswith(name + ' ')]
    if not found:
        return [given]
    name = max(found, key=len)
    return [name, *shlex.split(given[len(name) :])]


def test(side, words):
    """A test of the list, behind the facade. What follows it may come inside its quotes: --only <case> goes on as one
    argument each."""
    from execution_flow.asks import test_wrong
    from execution_flow.machine import as_list

    words, run = [words[0], *listed(side, words[0], words[1]), *words[2:]], run_of(side, words[0])
    known = [name for key in ('tests', 'failures', 'barred') for name in as_list(run['data'].get(key, []))]
    # out of the list it may run outside the flow, where nobody is asked: only a test does
    why = '' if words[1] in known else test_wrong(run['data'].get('clones', []), ' '.join(words[1:]))
    if why:
        raise SideError(f'it did not run: {why}')
    line = ['--data', side.data, '--token', words[0], '--action', 'run-test', '--target', words[1]]
    go('flow-facade.py', *line, '--', *myself(side), '_test', run['id'], *words[1:])


def level_of(run):
    """The level a test of a flow is recorded with."""
    return '3' if run['skill'] == 'merge' else '1'


def through(side, run, clone):
    """What runs a test: the command of the workspace, which judges where it goes, and its execution record."""
    return quoted(*side.config['command'], 'run', side.name_of(clone), '--level', level_of(run), '--')


def by_record(side, run, clone):
    """What runs a test a protection barred and the person said yes to: the execution record alone, with no judge
    left to ask them again."""
    return quoted(*side.config['record'], 'run', '--root', '.', '--clone', clone, '--level', level_of(run), '--')


def prove(side, words):
    """All the tests of the step, behind the facade."""
    line = ['--data', side.data, '--token', words[0], '--action', 'prove']
    go('flow-facade.py', *line, '--', *myself(side), '_prove', words[0])


def run_prove(side, words):
    """The tests themselves, then the answer of the step by what they did; it stays there when a suite is left."""
    from execution_flow import tests_of
    from execution_flow.request_actions import tests_of_step

    run = run_of(side, words[0])
    found = tests_of.prove(
        side,
        run['data']['clones'],
        tests_of_step(run),
        lambda clone: through(side, run, clone),
        run['data'].get('allowed', []),
        lambda clone: by_record(side, run, clone),
    )
    for item in found['passed']:
        print(f'{"BROKE" if "broken" in item else "PASSED"} {item["test"]} ({item["seconds"]:.0f} s)')
    if found['waiting']:
        print(f'NOT STARTED {len(found["waiting"])}: what they need did not pass')
    for line in found['not-mutated']:
        print(f'NO ERRORS PUT IN {line}')
    failed, barred, survived = found['failed'], found['barred'], found['survived']
    if failed:
        say = [f'failures={item["test"]}' for item in failed]
        say += [f'message={item["test"]}: {item["message"]}; log: {item["log"]}' for item in failed]
        answer = 'failed'
    elif survived and not barred:
        say = [f'survivors={one["id"]} {one["say"]}' for item in survived for one in item['survivors']]
        answer = 'survived'
    elif found['suites']:
        print(
            '\n'.join(
                f'LEFT {test}: by run-test, with the names of its cases; then prove again' for test in found['suites']
            )
        )
        return 1
    else:
        say = [f'barred={item["test"]}' for item in barred] + [f'refusal={item["line"]}' for item in barred]
        answer = 'barred' if barred else 'passed'
    say += [f'broken={line}' for line in found['not-mutated']]
    sys.stdout.flush()
    given = [word for one in say for word in ('--set', one)]
    go('execution-flow.py', 'done', '--given', '--data', side.data, words[0], answer, *given)


def copy(side, words):
    """The Docker copy of the work, behind the facade."""
    line = ['--data', side.data, '--token', words[0], '--action', 'publish']
    go('flow-facade.py', *line, '--', *myself(side), '_copy', words[0])


def run_copy(side, words):
    """The copy itself, then the answer of the step by what it did."""
    from execution_flow.request_actions import publish

    answer, gave = publish(side, run_of(side, words[0]))
    given = [word for name, value in gave.items() for word in ('--set', f'{name}={value}')]
    go('execution-flow.py', 'done', '--given', '--data', side.data, words[0], answer, *given)


def run_test(side, words):
    """The test itself, through the execution record of the workspace."""
    from execution_flow.tests_of import unlabel

    run = run_of(side, words[0])
    clone, command = unlabel(run['data']['clones'], words[1])
    runs = by_record if words[1] in run['data'].get('allowed', []) else through
    line = ['--repo', clone, '--data', side.data, '--through', runs(side, run, clone)]
    os.chdir(side.root)
    go('flow-tests.py', 'run', *line, '--', *shlex.split(command), *words[2:])


def diff(side, words):
    """What the clones of a run changed, from the base of the step or of the merge, for who reviews it."""
    run = run_of(side, words[0])
    if not run['data'].get('clones'):
        raise SideError(f'{run["token"]}: this flow has no clone yet')
    for clone, base in actions_of(run['skill']).bases(side, run).items():
        start = git(clone, 'merge-base', base, 'HEAD')
        print(f'{side.name_of(clone)}: {start}..')
        print(git(clone, 'diff', '--no-ext-diff', '--no-textconv', '--stat', '--patch', start, '--', *words[1:]))
        new = git(clone, 'ls-files', '--others', '--exclude-standard', '--', *words[1:])
        if new:
            print(f'New files, not added yet:\n{new}')


def actions(side, words):
    """What the machine asks: act <state>, proof <name>, commands."""
    from execution_flow.outside import Never

    program, kind = actions_of(words[0]), words[1]
    given = json.load(sys.stdin)
    if kind == 'commands':
        return print(json.dumps(program.commands(side)))
    if kind == 'act':
        return print(json.dumps(program.ACTS[words[2]](side, given)))
    why = program.PROOFS[words[2]](side, given)
    if not isinstance(why, str):
        raise SideError(f'the proof {words[2]} answered {why!r}: a proof answers why it is not proven, or nothing')
    return print(json.dumps({'ok': not why, 'why': why, 'never': isinstance(why, Never)}))


def main():
    """The command line."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--root', required=True)
    parser.add_argument('--side', required=True)
    parser.add_argument('command')
    parser.add_argument('words', nargs=argparse.REMAINDER)
    options = parser.parse_args()
    side, words = Side(options.root, options.side), options.words
    # a terminal of the person has no environment of a session: the scripts of the workspace find the components here
    os.environ.setdefault('AIWP_COMPONENTS', os.path.dirname(HERE))
    inside = {
        'start': start,
        'run': run_script,
        'test': test,
        '_test': run_test,
        'prove': prove,
        '_prove': run_prove,
        'copy': copy,
        '_copy': run_copy,
        'diff': diff,
        '_actions': actions,
    }
    try:
        if options.command in inside:
            return inside[options.command](side, words) or 0
        if options.command in ('done', 'where', 'again'):
            session = ['--session', os.environ.get('CLAUDE_CODE_SESSION_ID', '')] if options.command == 'where' else []
            go('execution-flow.py', options.command, '--data', side.data, *session, *words)
        elif options.command == 'hook':
            from execution_flow import hooks

            hooks.main(side, words[0])
            return 0
        parser.error(f'{options.command}: no such command: {side.entry} where says the step and its call')
    except (IndexError, ValueError):
        parser.error(f'{options.command}: see --help')
    except (SideError, KeyError, OSError) as error:
        print(error if isinstance(error, SideError) else f'{type(error).__name__}: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
