#!/usr/bin/env python3
"""flow-tests: what to test in a change, and only that. It asks change-control, which does not change, and leaves out
the tests that only share a name with what changed and the ones that already passed on this same content. It adds the
test of a file that calls what changed, one level only, and those the languages and the project give
(execution_flow/tests_config.py), and what comes before the tests: the dependencies, the lint of what changed and the
build of its project (execution_flow/projects.py). For a merge and a step of a request (--by, config.json), the last
items put small errors in the lines that changed, to see whether those tests fail (execution_flow/mutation.py), but in
a file whose result of before still holds for its content, its tests and those lines; for a request, their time is out
of the 15 minutes (APART). A changed file no test reaches is said: NOT TESTED.

Usage:
  flow-tests.py list   --repo <dir> --data <dir> --change-control <file> [--base <ref>] [--config <file>]
                       [--tests-config <file>]... [--project <name>] [--by <who>] [--json]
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
  --tests-config <file>    what the project says of its tests, over tests-config.json; the last one given wins
  --by <who>               who asks: request, merge
  --asked <test>           a test the person asked for: it joins the list
  --without <test>         one a protection barred, which the person went on without: out of the list, and nothing of it
                           waits for it
  --project <name>         the part of those files that is read, beside "*"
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
import shlex
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from execution_flow import mutation, projects, proof, selection, test_runners, tests_config  # noqa: E402
from execution_flow.config import any_of, section  # noqa: E402
from execution_flow.ledger import BUILD, Ledger, content_of  # noqa: E402

LISTS = section('tests')
NONE = ([], set(), [], [])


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


def of_change_control(options):
    """(its functions on test files, its functions on how one runs, the tree of now)."""
    sys.path.insert(0, os.path.dirname(options.change_control))
    from change_control import runners, tree
    from change_control import selection as base

    return base, runners, tree.Tree(options.repo, None)


def of_the_project(report, lines):
    """The tests of change-control, {test: reasons}, each file a runner line holds in the place of the command it
    guessed, with its own reasons: one command may run many files. The command stays for the files no line holds, and
    for what is of no file."""
    tests, held, others = {test: [*reasons] for test, reasons in report['tests'].items()}, {}, {}
    for path, one in report['test_files'].items():
        command = one['command'] if one['command'] in tests else one['command'].split(' --only ')[0]  # one folded
        if test_runners.nearest(path, lines):
            held.setdefault(command, {})[test_runners.UNKNOWN + path] = one['reasons']
        else:
            others.setdefault(command, set()).update(one['reasons'])
    for command, mine in held.items():
        of_files = {reason for reasons in mine.values() for reason in reasons} - others.get(command, set())
        left = [reason for reason in tests.pop(command) if reason not in of_files]
        tests.update({**({command: left} if left else {}), **mine})
    return tests


def command_for(options, lines):
    """how(path): the command of a test file: by the line of the project that holds it, as command_of reads it, else
    the one change-control guesses."""
    _base, runners, now = of_change_control(options)
    return lambda path: (
        test_runners.UNKNOWN + path if test_runners.nearest(path, lines) else runners.test_command(now, path)
    )


def unlisted(options, report, tests, config, files):
    """The changed test files no test of the list runs, each as a test of a file of no kind the flows know: it runs by
    the line of its folder or by its project, else its runner is asked (no_runner), and never leaves in silence. tests:
    the tests of the list; a file is run by one that names it, never by one of its folder. Only a file of code may be a test,
    or one of an extension change-control does not know."""
    code = of_change_control(options)[0].CODE_KINDS
    listed = {*report['test_files'], *(path for test in tests for path in selection.files_in(test, options.repo))}
    return {
        test_runners.UNKNOWN + one['path']
        for one in report['changes']
        if one['status'][0] != 'D'
        and one['path'] not in listed
        and (one['kind'] in code or (one['kind'] == 'text' and os.path.splitext(one['path'])[1]))
        and 'fixture' not in one['roles']
        and selection.is_test_file(one['path'], files)
        and not tests_config.never_a_test(one['path'], config)
    }


def tests_of_callers(options, report, changes, files, how):
    """The tests of the code that calls what changed, which change-control names and does not list: ({test: (its path,
    the paths it is for, why)}, the callers with no test). how: command_for()."""
    callers = selection.callers(report['dependents'], changes)
    if not callers:
        return {}, []
    base, runners, now = of_change_control(options)
    by_stem, found, bare = base.tests_by_stem(base.test_files(now)), {}, []
    for caller, called in callers.items():
        tests = by_stem.get(runners.stem_key(os.path.basename(caller)), [])
        tests = [test for test in tests if not selection.own_subject(test, caller, files)]
        for test in tests:
            why = f'{caller}, which calls {", ".join(called)}'
            found.setdefault(how(test), (test, [caller, *called], why))
        if not tests:
            bare.append(caller)
    return found, bare


def holding(repo, pattern):
    """The files with a line of this pattern, the ones not committed too."""
    return git(repo, 'grep', '-lIE', '--untracked', '-e', pattern).splitlines()


def tests_of_config(options, config, changed, files, how):
    """The tests the languages and the project give to what changed: ({test: (its path, the paths it is for, why)},
    the changed files they are for, the tests of the project that are not there). The one of a folder is a rule of all
    of it: no proof of each file, unless it is given them, {files}. how: command_for()."""
    now = of_change_control(options)[2]
    found, proven, gone = {}, set(), []

    def add(test, path, paths, why):
        """A test, for more paths each time."""
        _path, before, whys = found.get(test, (path, [], ''))
        whys = whys if why in whys else f'{whys}, {why}'.strip(', ')
        found[test] = (path, sorted({*before, *paths}), whys)

    for path in changed:
        for test in tests_config.by_language(path, config, files):
            add(how(test), test, [path], f'{path}, by its name')
            proven.add(path)
        for where, test in tests_config.by_project(path, config):
            if ' ' in test:
                mine = [one for one in changed if (where, test) in tests_config.by_project(one, config)]
                add(test.replace('{files}', shlex.join(mine)), '', mine, where)
            elif test in files:
                add(how(test), test, [where], where)
            else:
                gone.append(f'{where}: {test}')
                continue
            if not where.endswith('/') or '{files}' in test:
                proven.add(path)
        for test in tests_config.by_holes(path, functools.partial(holding, options.repo), now.read):
            add(how(test), test, [path], f'{path}, by a name it puts together')
            proven.add(path)
        if path in proven:
            continue
        for test in tests_config.by_use(path, config, files, functools.partial(holding, options.repo), now.read):
            add(how(test), test, [path], f'{path}, which it uses')
            proven.add(path)
    for language in config['languages']:
        mine = [path for path in changed if tests_config.language_of(path, config) is language]
        if mine and language.get('script'):
            add(language['script'].replace('{files}', shlex.join(mine)), '', mine, ', '.join(language['files']))
            proven |= set(mine)
    return found, proven, sorted(set(gone))


def tests_asked(options, how):
    """The tests the person asked for: {test: (its path, what it is for, why)}. Each one is for all of the repository:
    it runs again when anything changed, since nobody said what it reads. how: command_for()."""
    found = {}
    for asked in options.asked:
        path = '' if ' ' in asked else os.path.normpath(asked)
        if path and not os.path.isfile(os.path.join(options.repo, path)):
            raise Failed(f'{asked}: the test asked for is not there')
        found[how(path) if path else asked] = (path, ['.'], 'asked for')
    return found


def plan_path(options):
    """The last list of a repository."""
    return proof.list_path(options.repo, options.data)


@functools.cache
def commit_of(repo, path):
    """The commit of the last change of a path."""
    dirty = git(repo, 'status', '--porcelain', '--', path)
    return 'not committed' if dirty else git(repo, 'log', '-1', '--format=%h', '--', path)


def choose(options):
    """The list: {"verdict", "run": [...], "skip": [...], "seconds", "unknown", "apart", "no_runner", "not_tested",
    "gone", "checks", "callers", "not_mutated", "explained"}. explained: why each error that survived a result that
    still holds does not matter, as it was answered then. seconds and unknown leave out what apart counts: the errors
    put in the code, for who asks to have them out of the minutes after which the person is asked (config.json,
    mutation)."""
    report, ledger = ask(options), Ledger(options.data)
    config = tests_config.of_project(options.tests_config, options.project)
    changes = {change['path']: change['status'][0] for change in report['changes']}
    material = {one['path'] for one in report['changes'] if selection.material(one['path'], one['roles'])}
    changed = [path for path, status in changes.items() if status != 'D' and path not in material]
    now = functools.cache(lambda name: content_of(options.repo, name))
    files = git(options.repo, 'ls-files', '--cached', '--others', '--exclude-standard').splitlines()
    run, skip, no_runner, tools, tests_of, gone_past = [], [], [], set(), {}, {}
    known = projects.Projects(config, options.repo, files, of_change_control(options)[2].read)
    runners = [test_runners.parse(f'{folder} => {command}') for folder, command in config['runners'].items()]
    how, named_by = command_for(options, runners), of_the_project(report, runners)
    called, bare = tests_of_callers(options, report, changes, files, how)
    given, proven, gone = tests_of_config(options, config, changed, files, how)
    asked = tests_asked(options, how) if options.asked else {}
    alone = unlisted(options, report, {*named_by, *called, *given, *asked}, config, files)
    lines = [test for test in {*named_by, *called, *given, *alone} if test.startswith(test_runners.UNKNOWN)]
    for test in lines:  # the very command a line makes, asked for: one test, never two
        for_all = asked.pop(test_runners.command_of(test, runners), None)
        if for_all:
            asked[test] = (selection.path_of(test, options.repo), *for_all[1:])
    for test in sorted({*named_by, *called, *given, *asked, *alone}):
        path, reasons = selection.path_of(test, options.repo), named_by.get(test, [])
        kept, left = ([path], []) if test in alone else selection.judge(reasons, changes, path, files)
        why = ', '.join(f'{name} ({commit_of(options.repo, name)})' for name in kept)
        proven |= selection.named_in(reasons, changes) & set(kept)
        if not kept and test in called:
            path, kept, why = called[test]
            proven |= set(kept)
        if test in given:
            path, more, by = given[test]
            kept, why = [*kept, *more], why or by
        by_ask = test in asked
        if by_ask:
            path, more, by = asked[test]
            kept, why = [*kept, *more], f'{why}, {by}'.strip(', ')
        if not kept:
            skip.append({'test': test_runners.command_of(test, runners) or test, 'why': '; '.join(left)})
            continue
        named, test, tool = test, test_runners.command_of(test, runners), ''
        if test is None:
            of_kind, missing = known.test(named[len(test_runners.UNKNOWN) :])
            tools |= missing
            if not of_kind:
                no_runner += [] if missing else [path]
                continue
            test, tool = of_kind[0]['test'], of_kind[0]['tool']
        paths = sorted({*kept, path} - {''})
        for source in {*paths} & {*changed} if path else ():
            (gone_past if test in options.without else tests_of).setdefault(source, set()).add(path)
        held = ledger.holding(test, paths, now)
        if held:
            with_what = f' ({held["arguments"]})' if held['arguments'] else ''
            skip.append(
                {
                    'test': test,
                    'proven': True,
                    'why': f'passed on this content at {held["at"]}, {held["commit"]}{with_what}',
                }
            )
            continue
        item = {'test': test, 'path': path, 'paths': paths, 'why': why, 'seconds': ledger.seconds(test), 'tool': tool}
        by_command = ((one, its['command']) for one, its in report['test_files'].items())
        guessed = [one for one, command in by_command if test in (command, command.split(' --only ')[0])]
        if guessed and not tool:  # the files one command runs, for who gives them another
            item['files'] = guessed
        # a suite that is all new changed whole, and one asked for is asked for whole: it runs whole
        if path and not by_ask and changes.get(path) != 'A' and selection.is_suite(options.repo, path):
            item['suite'] = [name for name in kept if any_of(LISTS['files']).search(os.path.basename(name))]
        run.append(item)
    # a command that was asked for names no file: it needs what the projects of the top of the repository make
    top = [name for name in files if '/' not in name] if any(not path for path, _for, _why in asked.values()) else []
    before, missing = steps_before(known, ledger, [*changes], changes, run, now, top)
    errors, more, not_mutated, held = NONE
    if by_mutation(options):
        errors, more, not_mutated, held = steps_after(known, options, tests_of, [*before, *run], ledger, now)
        not_mutated += [
            f'{path}: a protection barred its only test, and the person went on with no proof of it'
            for path, barred_ones in sorted(gone_past.items())
            if path not in tests_of and barred_ones != {path}
        ]
    held = [result for result in held if result['lines']]  # one over the limit got none: not_mutated says it
    answered = ledger.answered()
    explained = sorted(
        {f'{answered[one]["what"]}: {answered[one]["why"]}' for result in held for one in result['survived']}
    )
    for test, at in sorted({(result['test'], result['at']) for result in held}):
        files = sorted(result['file'] for result in held if (result['test'], result['at']) == (test, at))
        skip.append({'test': test, 'proven': True, 'why': f'its errors were seen at {at}, in {", ".join(files)}'})
    for item in errors:
        ran = item['step'] == 'mutation' and ledger.holding(item['test'], item['paths'], now)
        if ran and 'broken' in ran:  # it holds no work, and is said each time, whoever asks
            not_mutated.append(proof.broken(item['paths'], ran['broken']))
            skip.append({'test': item['test'], 'proven': True, 'why': f'its tool broke at {ran["at"]}'})
        elif ran:
            skip.append({'test': item['test'], 'proven': True, 'why': f'its errors were seen at {ran["at"]}'})
    proven_ones = {item['test'] for item in skip}
    left = [item for item in errors if item['test'] not in proven_ones]
    needed = {test for item in left for test in item.get('after', [])}
    errors = [item for item in left if item['step'] == 'mutation' or item['test'] in needed]
    for item in errors:
        item['seconds'] = ledger.seconds(item['test'])
    before, run, errors = (less(items, options.without, skip) for items in (before, run, errors))
    timed = [*before, *run] if options.by in section('mutation')['outOfTheTime'] else [*before, *run, *errors]
    apart = [item for item in errors if item not in timed]
    run, no_runner = [*before, *run, *errors], [*sorted(tools | missing | more), *no_runner]
    plan = {
        'verdict': '',
        'run': run,
        'skip': skip,
        'seconds': sum(item['seconds'] or 0 for item in timed),
        'unknown': [item['test'] for item in timed if item['seconds'] is None],
        'apart': {
            'tests': len(apart),
            'seconds': sum(item['seconds'] or 0 for item in apart),
            'unknown': sum(1 for item in apart if item['seconds'] is None),
        },
        'no_runner': no_runner,
        'not_tested': [path for path in changed if path not in proven and not tests_config.needs_none(path, config)],
        'gone': gone,
        'only_judged': [
            f'{path}: no test names it; {why}'
            for path, why in ((path, tests_config.only_judged(path, config)) for path in changed if path not in proven)
            if why
        ],
        'checks': wrong_in(report),
        'callers': bare,
        'not_mutated': not_mutated,
        'explained': explained,
    }
    plan['verdict'] = verdict_of(plan)
    return plan


def less(items, without, skip):
    """The items of a part of the list, less the ones the person went on without, which go to skip; no other waits for
    them."""
    skip += [
        {
            'test': item['test'],
            'why': 'a protection barred it, or what it waits for; the person went on with no proof of it',
        }
        for item in items
        if item['test'] in without
    ]
    return [
        {**item, 'after': [test for test in item.get('after', []) if test not in without]}
        for item in items
        if item['test'] not in without
    ]


def by_mutation(options):
    """Whether who asks wants the errors put in the code."""
    return options.by in section('mutation')['by']


def steps_after(known, options, tests_of, before, ledger, now):
    """(the errors put in the lines that changed, after everything of before; the tools nobody said how to run; the
    files left out, and why; the results of before that still hold, whose files get no error)."""

    def raw(path):
        """A file with its line ends as they are, and no mark of its encoding: the tools count its characters."""
        with open(os.path.join(options.repo, path), encoding='utf-8-sig', errors='replace', newline='') as file:
            return file.read()

    start = mutation.start_of(options.repo, options.base)
    tests = {path: sorted(mine) for path, mine in tests_of.items() if mine != {path}}
    lines = {path: mutation.changed_lines(options.repo, start, path, raw(path)) for path in tests}
    items, missing, left, held = mutation.items_of(
        known, tests, lines, raw, lambda path, its, numbers: ledger.seen(path, its, numbers, now)
    )
    installs = [item['test'] for item in before if item.get('step') == 'install']
    for item in items:
        mine = item['step'] == 'mutation'
        item['after'] = [*([one['test'] for one in before] if mine else installs), *item.get('after', [])]
        item['why'] = f'errors put in {", ".join(item["paths"])}' if mine else 'the tool that puts errors in the code'
    # the install of the dependencies empties the folder this tool is in
    items = [item for item in items if item['step'] == 'mutation' or installs or projects.stale(options.repo, item)]
    return items, missing, left, held


def steps_before(known, ledger, changed, changes, tests, now, top=()):
    """(what runs before these tests: the dependencies, the lint of what changed and the build, each less what passed on
    this content; the tools nobody said how to run). A build of a test that will run always runs: the test needs what it
    makes, in this clone. Each item, and each test, gets what it waits for: after. top: files whose project has to be
    ready too, whatever changed."""
    there = [path for path in changed if changes[path] != 'D']
    of_tests = {*(item['path'] for item in tests), *top} - {''}
    lint, missing = known.lint(there)
    lint = [item for item in lint if not ledger.holding(item['test'], item['paths'], now)]
    build, more = known.build([*changed, *of_tests])
    needed = {item['test'] for item in (known.build(of_tests)[0] if all(item['path'] for item in tests) else build)}
    build = [item for item in build if item['test'] in needed or not ledger.holding(item['test'], item['paths'], now)]
    # a test of no kind of project (a script of the project, on a folder) waits for every build
    install, last = known.install([*changed, *of_tests]) if lint or build or tests else ([], set())
    installs, builds = [item['test'] for item in install], [item['test'] for item in build]
    for item in [*lint, *build]:
        item['after'] = installs
    for item in tests:
        mine = [one['test'] for one in known.build([item['path']])[0]] if item['path'] else builds
        item['after'] = [*installs, *(one for one in mine if one in builds)]
    found = [*install, *lint, *build]
    for item in found:
        item.update(
            seconds=ledger.seconds(item['test']),
            why=f'{item["step"]} of {", ".join(path.removeprefix(BUILD) for path in item["paths"])}',
        )
    return found, missing | more | last


def wrong_in(report):
    """What change-control found wrong in a file, less what is right there: a tsconfig with comments, a link to a route
    of the site."""
    found = [f'{name}: {what}' for status, name, what in report['checks_ran'] if status == 'FAIL']
    return [line for line in found if not any_of(LISTS['notWrong']).search(line)]


def verdict_of(plan):
    """What comes first in a list: what stops it, else its tests."""
    for name, verdict in (('no_runner', 'no-runner'), ('checks', 'failed'), ('not_tested', 'not-tested')):
        if plan[name]:
            return verdict
    if plan['run'] and plan['seconds'] > LISTS['askAfterMinutes'] * 60:
        return 'too-long'
    return 'some' if plan['run'] else 'none'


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
        print(f'NO RUNNER: {name}: the configuration of the project does not say how one test file of it runs')
    for name in plan['callers']:
        print(f'CALLS WHAT CHANGED, WITH NO TEST: {name}')
    for name in plan['not_tested']:
        print(f'NOT TESTED: {name}: no pattern and no test reaches it')
    for line in plan['only_judged']:
        print(f'NO TEST NAMES: {line}')
    for name in plan['gone']:
        print(f'NOT THERE: {name}: the configuration of the project names it')
    for name in plan['checks']:
        print(f'FAILED: {name}')
    for name in plan['not_mutated']:
        print(f'NO ERRORS PUT IN: {name}')
    if plan['apart']['tests']:
        print(
            f'APART: {plan["apart"]["tests"]} of RUN, the errors put in the code, about'
            f' {plan["apart"]["seconds"]:.0f} s, and {plan["apart"]["unknown"]} never timed, out of the minutes after'
            ' which the person is asked: they run last, in the background'
        )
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

    errors = listed[test] if listed[test].get('step') == 'mutation' else None
    before, start, why = content(), time.monotonic(), ''
    if errors:
        try:
            mutation.prepare(options.repo, errors)
        except OSError as error:
            why = str(error)
    line = [*shlex.split(options.through), *options.command]
    name = hashlib.sha256(f'{options.repo} {shlex.join(options.command)}'.encode()).hexdigest()[:16]
    output = os.path.join(options.data, 'tests', 'output', f'{name}.log')
    code = 0 if why else shown(line, None if options.through else options.repo, output)
    if code == 0 and listed[test].get('step') == 'build' and content() != before:
        print('flow-tests: the build wrote files of the repository, part of the change now: built again', flush=True)
        before = content()
        code = shown(line, None if options.through else options.repo, output)
    if code == 0 and not why and any(any_of(LISTS['ranNothing']).search(one) for one in proof.lines_of(output)):
        print('flow-tests: it ran no test: that proves nothing', file=sys.stderr)
        code = 1
    more, found = {}, None
    if errors:
        other = None if why or refused(output) else mutation.by_command(options.repo, errors)
        if other:
            print('flow-tests: no report: the errors are put again, each with the command of the tests', flush=True)
            mutation.prepare(options.repo, other)
            code = shown(line, None if options.through else options.repo, output)
        mutation.clean(options.repo, errors)
        more, code, found = broke(why) if why else seen_by(options, errors, output, code)
    seconds = round(time.monotonic() - start, 1)
    after = content()
    if code == 0 and after != before:
        print('flow-tests: what it tests changed while it ran: the pass was not kept', file=sys.stderr)
        return 1
    record = {
        'test': test,
        'arguments': shlex.join(options.command[len(shlex.split(test)) :]),
        'passed': code == 0,
        'seconds': seconds,
        'at': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'commit': git(options.repo, 'rev-parse', '--short', 'HEAD'),
        'content': after,
        'output': output,
        **more,
    }
    Ledger(options.data).add(record)
    if found is not None and after == before:  # a result of the content it ran on only
        kept = mutation.results(errors, found, after, record['at'], record['commit'])
        Ledger(options.data).add_all(kept, Ledger(options.data).results)
    return code


def refused(output):
    """Whether a protection refused what printed this."""
    return any(any_of(LISTS['refusals']).search(line) for line in proof.lines_of(output))


def broke(why):
    """The answer of a run of errors that says nothing of the tests, for the tool broke or could not be prepared: what
    its record keeps, its exit code, and no result of the errors."""
    print(f'flow-tests: the tool that puts errors in the code broke: {why}', file=sys.stderr)
    return {'broken': why}, 0, None


def seen_by(options, item, output, code):
    """(what a run of errors leaves in its record, its exit code: 1 with one that no test saw and nobody answered, the
    errors that survived; None when the tool broke). A tool that breaks says nothing of the tests: it holds no work, and
    is said."""
    try:
        found, put = mutation.survivors(options.repo, item)
    except mutation.BrokenTool as error:
        if refused(output):
            return {}, code or 1, None
        return broke(proof.why_failed(proof.lines_of(output)) or str(error))
    answered = Ledger(options.data).answered()
    left = [one for one in found if one['id'] not in answered]
    print(f'flow-tests: {put} errors put in the code, {put - len(found)} seen by the tests', flush=True)
    for one in left:
        print(f'SURVIVED {one["id"]} {one["say"]}')
    return {'put': put, 'survived': [one['id'] for one in found], 'survivors': left}, 1 if left else 0, found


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
    return ' '.join(proof.COLORS.sub('', text).split())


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
            sub.add_argument('--tests-config', action='append', default=[], type=os.path.abspath)
            sub.add_argument('--project', default='')
            sub.add_argument('--by', default='')
            sub.add_argument('--asked', action='append', default=[])
            sub.add_argument('--without', action='append', default=[])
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
            return 1 if any(plan[name] for name in ('run', 'no_runner', 'not_tested', 'checks')) else 0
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
