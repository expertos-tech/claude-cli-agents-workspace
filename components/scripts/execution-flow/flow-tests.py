#!/usr/bin/env python3
"""flow-tests: what to test in a change, and only that. It asks change-control, which does not change, and leaves out
the tests that only share a name with what changed and the ones that already passed on this same content. The test of
a file that calls what changed is added, one level only.

Usage:
  flow-tests.py list   --repo <dir> --data <dir> --change-control <file> [--base <ref>] [--config <file>]
                       [--runner "<folder> => <command>"]... [--json]
  flow-tests.py run    --repo <dir> --data <dir> [--through <command>] -- <test> [<argument>]...
  flow-tests.py left   (the options of list)
  flow-tests.py passed --repo <dir> --data <dir> <test>...
  flow-tests.py barred --repo <dir> --data <dir> --line <text> <test>...

Commands:
  list    RUN: each test to run, for what change and the time it took last; DOES NOT RUN: each one left out, and why
  run     runs one test of the last list and keeps its result; a suite only with the names of its cases. Arguments may
          follow it: a folder to write in, or the names of the cases of the function that changed (they are kept with
          the result)
  left    whether no test of the list is left to run: what a merge asks, with no test run again
  passed  whether each of these tests of the last list passed on the content of now
  barred  whether each of these tests ran on the content of now, did not pass, and printed that line: the one of the
          protection that kept it from proving anything

Inputs:
  --repo <dir>             the top of the git work tree
  --data <dir>             where the results are kept, the same for every clone: a pass holds in all of them
  --through <command>      what runs the test in place of the shell, as the execution record of a workspace; it gets
                           the test after its own words
  --runner <line>          how one test file of a folder runs, when only the project knows it: "web => npm --prefix web
                           test -- {inside}" (execution_flow/test_runners.py); a test with none is said, never run
  --change-control <file>  its entry, called as it is; --base and --config are given to it

Exit: list: 0, "too-long" over 15 minutes, for the person to decide; run: the one of the test; passed, barred: 0 all, 1
not all; left: 0 none, 1 some; 2 a usage error or change-control failed.

Example:
  flow-tests.py list --repo . --data .work/flow --change-control ../change-control/change-control.py
"""

import argparse
import datetime
import functools
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from execution_flow import selection, test_runners  # noqa: E402
from execution_flow.config import any_of, section  # noqa: E402
from execution_flow.ledger import Ledger, content_of  # noqa: E402

LISTS = section('tests')
COLORS = re.compile(r'\x1b\[[0-9;]*m')


class Failed(Exception):
    """What the call needs is not there."""


def git(repo, *arguments):
    """What a git command prints; '' when it fails."""
    done = subprocess.run(['git', '-C', repo, *arguments], capture_output=True, text=True, check=False)
    return done.stdout.strip() if done.returncode == 0 else ''


def ask(options):
    """The report of change-control on the change."""
    line = [sys.executable, '-I', options.change_control, options.repo, '--json']
    for name in ('base', 'config'):
        if getattr(options, name):
            line += [f'--{name}', getattr(options, name)]
    done = subprocess.run(line, capture_output=True, text=True, check=False)
    if done.returncode not in (0, 1):  # 1: a check of its own failed, the list is there
        raise Failed(f'change-control: {done.stderr.strip() or done.returncode}')
    return json.loads(done.stdout)


def tests_of_callers(options, report, changes, files):
    """The tests of the code that calls what changed, which change-control names and does not list: ({test: (its path,
    the paths it is for, why)}, the callers with no test)."""
    callers = selection.callers(report['dependents'], changes)
    if not callers:
        return {}, []
    sys.path.insert(0, os.path.dirname(options.change_control))
    from change_control import runners, tree
    from change_control import selection as base

    now = tree.Tree(options.repo, None)
    by_stem, found, bare = base.tests_by_stem(base.test_files(now)), {}, []
    for caller, called in callers.items():
        tests = by_stem.get(runners.stem_key(os.path.basename(caller)), [])
        tests = [test for test in tests if not selection.own_subject(test, caller, files)]
        for test in tests:
            why = f'{caller}, which calls {", ".join(called)}'
            found.setdefault(runners.test_command(now, test), (test, [caller, *called], why))
        if not tests:
            bare.append(caller)
    return found, bare


def plan_path(options):
    """The last list of a repository."""
    name = os.path.realpath(options.repo).strip('/').replace('/', '-')
    return os.path.join(options.data, 'tests', f'list-{name}.json')


@functools.cache
def commit_of(repo, path):
    """The commit of the last change of a path."""
    dirty = git(repo, 'status', '--porcelain', '--', path)
    return 'not committed' if dirty else git(repo, 'log', '-1', '--format=%h', '--', path)


def choose(options):
    """The list: {"verdict", "run": [...], "skip": [...], "seconds", "unknown", "no_runner", "write",
    "callers"}."""
    report, ledger = ask(options), Ledger(options.data)
    changes = {change['path']: change['status'][0] for change in report['changes']}
    now = functools.cache(lambda name: content_of(options.repo, name))
    files = git(options.repo, 'ls-files', '--cached', '--others', '--exclude-standard').splitlines()
    run, skip, no_runner = [], [], []
    runners = [test_runners.parse(line) for line in options.runner]
    called, bare = tests_of_callers(options, report, changes, files)
    for test in sorted({*report['tests'], *called}):
        path = selection.path_of(test, options.repo)
        kept, left = selection.judge(report['tests'].get(test, []), changes, path, files)
        why = ', '.join(f'{name} ({commit_of(options.repo, name)})' for name in kept)
        if not kept and test in called:
            path, kept, why = called[test]
        if not kept:
            skip.append({'test': test, 'why': '; '.join(left)})
            continue
        test = test_runners.command_of(test, runners)
        if test is None:
            no_runner.append(path)
            continue
        paths = sorted({*kept, path} - {''})
        held = ledger.holding(test, paths, now)
        if held:
            with_what = f' ({held["arguments"]})' if held['arguments'] else ''
            skip.append({'test': test, 'why': f'passed on this content at {held["at"]}, {held["commit"]}{with_what}'})
            continue
        item = {'test': test, 'paths': paths, 'why': why, 'seconds': ledger.seconds(test)}
        # a suite that is all new changed whole: it runs whole
        if path and changes.get(path) != 'A' and selection.is_suite(options.repo, path):
            item['suite'] = [name for name in kept if any_of(LISTS['files']).search(os.path.basename(name))]
        run.append(item)
    seconds = sum(item['seconds'] or 0 for item in run)
    verdict = (
        'no-runner'
        if no_runner
        else 'none'
        if not run
        else 'too-long'
        if seconds > LISTS['askAfterMinutes'] * 60
        else 'some'
    )
    unknown = [item['test'] for item in run if item['seconds'] is None]
    return {
        'verdict': verdict,
        'run': run,
        'skip': skip,
        'seconds': seconds,
        'unknown': unknown,
        'no_runner': no_runner,
        'write': report['write_a_test'],
        'callers': bare,
    }


def of_suite(item):
    """How a suite runs: never whole."""
    changed = f'; its test files that changed: {", ".join(item["suite"])}' if item['suite'] else ''
    return f'a suite: it runs only with the names of the cases of what changed, after it{changed}'


def show(plan):
    """The list as text."""
    print(f'RUN ({len(plan["run"])})')
    for item in plan['run']:
        took = 'time unknown' if item['seconds'] is None else f'{item["seconds"]:.0f} s'
        print(f'  {item["test"]}\n      for {item["why"]}; {took}')
        if 'suite' in item:
            print(f'      {of_suite(item)}')
    print(f'DOES NOT RUN ({len(plan["skip"])})')
    for item in plan['skip']:
        print(f'  {item["test"]}\n      {item["why"]}')
    for name in plan['no_runner']:
        print(f'NO RUNNER: {name}: give the command that runs one test file of the project, --runner')
    for name in plan['callers']:
        print(f'CALLS WHAT CHANGED, WITH NO TEST: {name}')
    for name in plan['write']:
        print(f'NO TEST YET: {name}')
    if plan['verdict'] == 'too-long':
        print(
            f'TOO LONG: about {plan["seconds"] / 60:.0f} minutes. Show both lists to the person and ask before running.'
        )


def last_plan(options):
    """The tests of the last list, run or not: {test: what the list says of it}."""
    try:
        with open(plan_path(options), encoding='utf-8') as file:
            return {item['test']: item for item in json.load(file)['run']}
    except FileNotFoundError as error:
        raise Failed('no list of this repository yet: flow-tests.py list') from error


def shown(line, cwd, path):
    """Runs a command, showing what it prints and keeping it in a file; its exit code."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with (
        open(path, 'wb') as file,
        subprocess.Popen(line, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT) as process,
    ):
        while part := process.stdout.read1():
            sys.stdout.buffer.write(part)
            sys.stdout.buffer.flush()
            file.write(part)
    return process.returncode


def run(options):
    """Runs a test of the last list and keeps what it did; its exit code."""
    listed = last_plan(options)
    found = [test for test in listed if options.command[: len(shlex.split(test))] == shlex.split(test)]
    if not found:
        raise Failed(f'{shlex.join(options.command)}: not in the last list')
    test = max(found, key=len)
    names = [word for word in options.command[len(shlex.split(test)) :] if not word.startswith('-')]
    if 'suite' in listed[test] and not names:
        raise Failed(f'{test}: {of_suite(listed[test])}')

    def content():
        """The content of what the test is for."""
        return {path: content_of(options.repo, path) for path in listed[test]['paths']}

    before, start = content(), time.monotonic()
    line = [*shlex.split(options.through), *options.command]
    name = hashlib.sha256(f'{options.repo} {shlex.join(options.command)}'.encode()).hexdigest()[:16]
    output = os.path.join(options.data, 'tests', 'output', f'{name}.log')
    code = shown(line, None if options.through else options.repo, output)
    seconds = round(time.monotonic() - start, 1)
    if content() != before:
        print('flow-tests: what it tests changed while it ran: the result was not kept', file=sys.stderr)
        return code or 1
    record = {
        'test': test,
        'arguments': shlex.join(options.command[len(shlex.split(test)) :]),
        'passed': code == 0,
        'seconds': seconds,
        'at': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'commit': git(options.repo, 'rev-parse', '--short', 'HEAD'),
        'content': before,
        'output': output,
    }
    Ledger(options.data).add(record)
    return code


def passed(options):
    """Whether the tests given passed on the content of now."""
    listed, ledger, left = last_plan(options), Ledger(options.data), []
    for test in options.tests:
        item = listed.get(test)
        if item is None or not ledger.holding(test, item['paths'], lambda name: content_of(options.repo, name)):
            left.append(test)
    print('\n'.join(f'no pass on this content: {test}' for test in left) or 'all passed')
    return 1 if left else 0


def plain(text):
    """A text with no color and one space between words."""
    return ' '.join(COLORS.sub('', text).split())


def printed(path, line):
    """Whether a line of a file holds this one."""
    try:
        with open(path, encoding='utf-8', errors='replace') as file:
            return any(line in plain(one) for one in file)
    except OSError:
        return False


def barred(options):
    """Whether the tests given ran, did not pass, and printed the line."""
    line, left = plain(options.line), []
    if len(line) < LISTS['shortestLine']:
        raise Failed(f'"{line}" says nothing: give the whole line of the protection')
    ledger = Ledger(options.data)
    for test in options.tests:
        outputs = ledger.outputs(test, lambda name: content_of(options.repo, name))
        if not any(printed(path, line) for path in outputs):
            left.append(test)
    print('\n'.join(f'its last run did not print that line: {test}' for test in left) or 'all barred')
    return 1 if left else 0


def main():
    """The command line."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest='command_name', required=True)
    for name in ('list', 'left', 'run', 'passed', 'barred'):
        sub = commands.add_parser(name, description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
        sub.add_argument('--repo', required=True, type=os.path.abspath)
        sub.add_argument('--data', required=True, type=os.path.abspath)
        if name in ('list', 'left'):
            sub.add_argument('--change-control', required=True, type=os.path.abspath)
            sub.add_argument('--base')
            sub.add_argument('--config', type=os.path.abspath)
            sub.add_argument('--runner', action='append', default=[])
            sub.add_argument('--json', action='store_true')
        else:
            if name == 'run':
                sub.add_argument('--through', default='')
            if name == 'barred':
                sub.add_argument('--line', required=True)
            sub.add_argument('command' if name == 'run' else 'tests', nargs='+')
    options = parser.parse_args()
    try:
        if options.command_name in ('run', 'passed', 'barred'):
            return {'run': run, 'passed': passed, 'barred': barred}[options.command_name](options)
        plan = choose(options)
        if options.command_name == 'left':
            show(plan)
            return 1 if plan['run'] or plan['no_runner'] else 0
        os.makedirs(os.path.dirname(plan_path(options)), exist_ok=True)
        with open(plan_path(options), 'w', encoding='utf-8') as file:
            json.dump(plan, file, ensure_ascii=False, indent=2)
        print(json.dumps(plan, ensure_ascii=False, indent=2)) if options.json else show(plan)
        return 0
    except (Failed, OSError, ValueError) as error:
        print(f'error: {error}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
