#!/usr/bin/env python3
"""diff-proof: proves a change, by itself: it finds the tests of what changed, runs the ones not proven yet and says
what is left for someone to think about. Nothing else runs, and what passed on the same content never runs again.
Before the tests come the dependencies that are not there, the lint of what changed and the build of its project: with
no build, no test starts. By a merge (--by merge), after the tests that passed, small errors are put in the lines
that changed: one that no test sees survived, and needs a better test, or why it does not matter. Nothing else runs,
and what passed on the same content never runs again.

Usage: diff-proof.py --repo <dir> --data <dir> --change-control <file> [--base <ref>] [--config <file>]
                     [--tests-config <file>]... [--project <name>] [--by <who>] [--through <command>] [--long] [--json]
       diff-proof.py --repo <dir> --data <dir> [--through <command>] [--json] --only <test>...

  the first form makes the list (flow-tests.py list, with the same options), then runs it; the second runs only these
  tests of the last list
  --long   runs a list of more than 15 minutes, which the person allowed
  --allowed <test>, --through-allowed <command>
           a test a protection barred and the person said yes to, and what runs it in place of --through

Answer, as JSON with --json:
  passed      [{test, seconds}]
  failed      [{test, message, log}]: message has the lines that say why; log has all it printed
  survived    [{test, put, survivors: [{id, say}], log}]: the errors put in the code that no test failed with
  barred      [{test, line, log}]: a protection kept it from proving anything, and line says so
  suites      the tests that only run with the names of their cases: flow-tests.py run
  not-tested  the changed files no test reaches: the only ones to think about. They stop the tests, as no-runner does
              (test files nobody said how to run), and as checks (what change-control found wrong in a file)
  waiting     what did not start, for what it needs failed: the tests of a project that does not build
  not-mutated the files that got no error, and why: no tool for them, too many lines, or the tool broke
  already     how many tests had passed on this content

Exit: 0 all proven; 1 a test or a check failed, was barred, or an error survived; 3 something is left to decide; 2 an
error.

Example:
  diff-proof.py --repo . --data .work/flow --change-control ../change-control/change-control.py --base origin/developer
"""

import argparse
import json
import os
import shlex
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from execution_flow import projects, proof  # noqa: E402

PROGRAM = os.path.join(HERE, 'flow-tests.py')


def call(command, options, *arguments):
    """A call of flow-tests.py on the repository."""
    line = [sys.executable, '-I', '-B', PROGRAM, command, '--repo', options.repo, '--data', options.data, *arguments]
    return subprocess.run(line, capture_output=True, text=True, errors='replace', check=False)


def listed(options):
    """The list of now; ValueError when it cannot be made."""
    line = ['--json', '--change-control', options.change_control, '--project', options.project]
    line += ['--by', options.by]
    for name in ('base', 'config'):
        line += [f'--{name}', getattr(options, name)] if getattr(options, name) else []
    for path in options.tests_config:
        line += ['--tests-config', path]
    done = call('list', options, *line)
    if done.returncode:
        raise ValueError(done.stderr.strip())
    return json.loads(done.stdout)


def to_run(options, plan, found):
    """What to run of a list, in its order: all of it, or the tests named, less those that passed since, with the
    builds and the dependencies they wait for."""
    if not options.only:
        return plan['run']
    left = []
    for item in plan['run']:
        if item['test'] not in options.only or item.get('step') == 'install':
            continue
        if call('passed', options, '--', item['test']).returncode == 0:
            found['already'] += 1
        else:
            left.append(item['test'])
    old = {one['test'] for one in plan['run'] if one.get('step') == 'install' and projects.stale(options.repo, one)}
    needed = {test for item in plan['run'] if item['test'] in left for test in item.get('after', [])}
    needed |= {test for item in plan['run'] if item['test'] in needed for test in item.get('after', [])}
    # a dependency only for what waits for it, or when it is one of the tests named
    wanted = {*needed, *options.only}
    return [
        item
        for item in plan['run']
        if (
            item['test'] in wanted and (item['test'] in old or old & set(item.get('after', [])))
            if item.get('step') == 'install'
            else item['test'] in {*left, *needed}
        )
    ]


def prove(options):
    """The answer."""
    if options.only:
        plan = {'verdict': 'some', 'run': proof.last_list(options.repo, options.data)['run'], 'skip': []}
        other = sorted(set(options.only) - {item['test'] for item in plan['run']})
        if other:
            raise ValueError(f'{", ".join(other)}: not in the last list')
    else:
        plan = listed(options)
    found = {
        'passed': [],
        'failed': [],
        'barred': [],
        'survived': [],
        'suites': [],
        'waiting': [],
        'not-tested': plan.get('not_tested', []),
        'no-runner': plan.get('no_runner', []),
        'checks': plan.get('checks', []),
        'not-mutated': list(plan.get('not_mutated', [])),
        'already': sum(1 for item in plan['skip'] if item.get('proven')),
        'too-long': plan['verdict'] == 'too-long' and not options.long,
    }
    if plan['verdict'] != 'some' and not (plan['verdict'] == 'too-long' and options.long):
        return found
    broken = set()
    for item in to_run(options, plan, found):
        test = item['test']
        if broken & set(item.get('after', [])):
            found['waiting'].append(test)
            broken.add(test)
            continue
        if 'suite' in item:
            found['suites'].append(test)
            continue
        through = options.through_allowed if test in options.allowed else options.through
        done = call('run', options, '--through', through, '--', *shlex.split(test))
        kind, said = proof.judge(options.repo, options.data, test, done)
        found[kind].append({'test': test, **said})
        if kind != 'passed':
            broken.add(test)
        elif 'broken' in said:
            found['not-mutated'].append(f'{", ".join(item["paths"])}: the tool broke: {said["broken"]}')
        if not options.json:
            print(f'{kind.upper():<9}{test}', flush=True)
    return found


def show(found):
    """What is left to read, as text."""
    seconds = sum(item['seconds'] for item in found['passed'])
    print(f'PASSED {len(found["passed"])} ({seconds:.0f} s), ALREADY PROVEN {found["already"]}')
    for kind in ('failed', 'barred'):
        for item in found[kind]:
            print(f'{kind.upper()} {item["test"]}\n    {item.get("message") or item.get("line")}\n    {item["log"]}')
    for item in found['survived']:
        for one in item['survivors']:
            print(f'SURVIVED {one["id"]} {one["say"]}')
    for kind in ('not-mutated', 'checks', 'waiting', 'suites', 'not-tested', 'no-runner'):
        for name in found[kind]:
            print(f'{kind.upper()} {name}')
    if found['too-long']:
        print('TOO LONG: over the limit; the person decides, then --long')


def main():
    """The command line."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ('--repo', '--data'):
        parser.add_argument(name, required=True, type=os.path.abspath)
    parser.add_argument('--change-control', type=os.path.abspath)
    parser.add_argument('--base')
    parser.add_argument('--config', type=os.path.abspath)
    parser.add_argument('--tests-config', action='append', default=[], type=os.path.abspath)
    parser.add_argument('--project', default='')
    parser.add_argument('--by', default='')
    parser.add_argument('--through', default='')
    parser.add_argument('--allowed', action='append', default=[])
    parser.add_argument('--through-allowed', default='')
    parser.add_argument('--only', nargs='+', default=[])
    for name in ('--long', '--json'):
        parser.add_argument(name, action='store_true')
    options = parser.parse_args()
    if not options.only and not options.change_control:
        parser.error('--change-control, or --only')
    try:
        found = prove(options)
    except (OSError, ValueError) as error:
        print(f'error: {error}', file=sys.stderr)
        return 2
    print(json.dumps(found, ensure_ascii=False, indent=2)) if options.json else show(found)
    if any(found[name] for name in ('failed', 'barred', 'survived', 'checks')):
        return 1
    return 3 if any(found[name] for name in ('suites', 'not-tested', 'no-runner', 'too-long')) else 0


if __name__ == '__main__':
    sys.exit(main())
