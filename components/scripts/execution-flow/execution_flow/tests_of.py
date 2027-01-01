"""The tests of the clones of a work, by flow-tests.py: what the flows of /request and /merge share."""

import functools
import json
import os
import subprocess
import sys

from . import proof, test_runners, tests_config
from .config import section
from .ledger import Ledger, content_of
from .projects import TOOL
from .several import HOW
from .side import SideError, said

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROGRAM, PROOF = os.path.join(HERE, 'flow-tests.py'), os.path.join(HERE, 'diff-proof.py')


def call(side, command, clone, *arguments):
    """A call of flow-tests.py on a clone."""
    line = [sys.executable, '-I', '-B', PROGRAM, command, '--repo', clone, '--data', side.data, *arguments]
    return subprocess.run(line, cwd=side.root, capture_output=True, text=True, check=False)


def label(clones, clone, test):
    """A test as the flow names it: with its clone in front when the work has more than one."""
    return f'{os.path.basename(clone)}: {test}' if len(clones) > 1 else test


def unlabel(clones, name):
    """(clone, test) of a name the flow gave."""
    if len(clones) == 1:
        return clones[0], name
    folder, _colon, test = name.partition(': ')
    found = [clone for clone in clones if os.path.basename(clone) == folder]
    if not found:
        raise SideError(f'{name}: no clone of this work is named {folder}')
    return found[0], test


def project_of(clone):
    """The project of a clone."""
    return os.path.basename(clone).replace('--', '/')


def learned(side, clone):
    """The file with what a work learned of the tests of its projects, until its merge."""
    return os.path.join(side.data, 'tests-config', f'{os.path.basename(os.path.dirname(clone))}.json')


def with_config(side, clone):
    """The options with what is said of the tests of the project of a clone."""
    files = (side.path(side.config['testsConfig']), learned(side, clone))
    return [*(word for path in files for word in ('--tests-config', path)), '--project', project_of(clone)]


def wherever(clones, name):
    """[(clone, test)] of a name the flow kept: of its clone, or of each one when it names none of them."""
    try:
        return [unlabel(clones, name)]
    except SideError:
        return [(clone, name) for clone in clones]


def of_clone(clones, clone, names):
    """The tests named that are of a clone, as its own list has them."""
    return [test for at, test in (unlabel(clones, name) for name in names) if at == clone]


def plan_of(side, clones, clone, base, by, asked=(), without=()):
    """The list of a clone, from its base, for who asks, the skill, as flow-tests.py makes it."""
    options = ['--change-control', side.path(side.config['changeControl']), '--base', base, '--by', by, '--json']
    for option, names in (('--asked', asked), ('--without', without)):
        options += [word for test in of_clone(clones, clone, names) for word in (option, test)]
    done = call(side, 'list', clone, *options, *with_config(side, clone))
    if done.returncode:
        raise SideError(said(done))
    return json.loads(done.stdout)


def answers_of_now(side, clones, bases, by, said_here):
    """Why each error that survived in a file of these clones does not matter: what was said here, then what was before,
    whoever said it, while the result of its file holds."""
    kept = [line for clone in clones for line in plan_of(side, clones, clone, bases[clone], by)['explained']]
    return list(dict.fromkeys([*said_here, *kept]))


def about(seconds, unknown):
    """How long some tests take, as said to a person."""
    return f'about {seconds:.0f} s' + (f', and {unknown} never timed' if unknown else '')


def list_all(side, clones, bases, by, asked=(), without=()):
    """The list of every clone, from its base, for who asks, the skill, with the tests the person asked for and without
    the ones they went on without, or that a step left with no proof, a file or a line of a check too: (verdict, {tests,
    suites, not_run, no_runner, not_tested, not_mutated, gone, message, time}). The errors put in the code that a list
    keeps apart are out of the minutes after which the person is asked, and time says them after the rest."""
    of_plan_too = ('no_runner', 'not_tested', 'not_mutated', 'gone')
    data = {name: [] for name in ('tests', 'suites', 'not_run', 'message', *of_plan_too)}
    seconds, unknown = 0, 0
    apart = {'tests': 0, 'seconds': 0, 'unknown': 0}
    for clone in clones:
        plan = plan_of(side, clones, clone, bases[clone], by, asked, without)
        seconds, unknown = seconds + plan['seconds'], unknown + len(plan['unknown'])
        apart = {name: apart[name] + plan['apart'][name] for name in apart}
        data['tests'] += [label(clones, clone, item['test']) for item in plan['run']]
        data['suites'] += [
            f'{label(clones, clone, item["test"])}: it runs only with the names of its cases, after it; changed: '
            f'{", ".join(item["suite"]) or "what it tests"}'
            for item in plan['run']
            if 'suite' in item
        ]
        data['not_run'] += [f'{label(clones, clone, item["test"])}: {item["why"]}' for item in plan['skip']]
        data['not_run'] += [label(clones, clone, line) for line in plan['only_judged']]
        for name, of_plan in (('message', 'checks'), *((one, one) for one in of_plan_too)):
            lines = [label(clones, clone, line) for line in plan[of_plan]]
            data[name] += [line for line in lines if line not in without]
    data['time'] = about(seconds, unknown)
    if apart['tests']:
        errors = about(apart['seconds'], apart['unknown'])
        data['time'] += f'; then the errors put in the code, {errors}, out of that time'
    for name, verdict in (('no_runner', 'no-runner'), ('message', 'failed'), ('not_tested', 'not-tested')):
        if data[name]:
            return verdict, data
    long = seconds > section('tests')['askAfterMinutes'] * 60
    return 'none' if not data['tests'] else 'too-long' if long else 'some', data


def prove(side, clones, names, through, allowed=(), by_record=None):
    """Runs the tests named; through(clone): what runs each; by_record(clone): what runs the allowed ones, which a
    protection barred and the person said yes to. {passed, failed, barred, survived,
    waiting, suites, not-mutated}, as diff-proof.py."""
    found = {name: [] for name in ('passed', 'failed', 'barred', 'survived', 'waiting', 'suites', 'not-mutated')}
    for clone in clones:
        mine = [test for at, test in (unlabel(clones, name) for name in names) if at == clone]
        if not mine:
            continue
        line = [sys.executable, '-I', '-B', PROOF, '--repo', clone, '--data', side.data, '--through', through(clone)]
        for test in of_clone(clones, clone, allowed):
            line += ['--allowed', test, '--through-allowed', by_record(clone)]
        done = subprocess.run(
            [*line, '--json', '--only', *mine], cwd=side.root, capture_output=True, text=True, check=False
        )
        if done.returncode not in (0, 1, 3):
            raise SideError(said(done))
        answer = json.loads(done.stdout)
        for kind in ('passed', 'failed', 'barred', 'survived'):
            found[kind] += [{**item, 'test': label(clones, clone, item['test'])} for item in answer[kind]]
        for kind in ('waiting', 'suites', 'not-mutated'):
            found[kind] += [label(clones, clone, test) for test in answer[kind]]
    return found


def not_passed(side, clones, names):
    """Why the tests named did not all pass on the content of now; '' when they did."""
    whys = []
    for name in names:
        clone, test = unlabel(clones, name)
        done = call(side, 'passed', clone, '--', test)
        if done.returncode:
            whys.append(said(done))
    return '\n'.join(whys)


def not_barred(side, clones, names, lines):
    """Why the tests named were not all kept from running by what one of these lines says; '' when they were."""
    whys = []
    for name in names:
        clone, test = unlabel(clones, name)
        tries = [call(side, 'barred', clone, '--line', line, '--', test) for line in lines]
        if all(done.returncode for done in tries):
            whys.append(said(tries[0]))
    return '\n'.join(whys)


def answers_wrong(lines, survivors):
    """Why these lines do not answer each of these survivors, "<id> <place>", and no other; '' when they do."""
    given = [line.partition(' => ') for line in lines]
    for name, _arrow, what in given:
        if what.strip() != 'test' and not what.startswith('none:'):
            return f'"{name}": "<id> => test", once a test was made better, or "<id> => none: <why>": {HOW}'
        if what.startswith('none') and not what.partition(':')[2].strip():
            return f'"{name}": say why it does not matter'
    names, mine = {one.split()[0] for one in survivors}, {name.strip() for name, _arrow, _what in given}
    if mine - names:
        return f'no survivor of this step: {", ".join(sorted(mine - names))}'
    return f'nothing said of {", ".join(sorted(names - mine))}' if names - mine else ''


def keep_answers(side, lines, survivors):
    """Keeps why the survivors of a line with none do not matter: they are never asked again. Each one, as said."""
    places = {one.split()[0]: one.partition(' ')[2] for one in survivors}
    whys = {
        name.strip(): what.partition(':')[2].strip()
        for name, _arrow, what in (line.partition(' => ') for line in lines)
        if what.startswith('none')
    }
    Ledger(side.data).answer({name: {'what': places[name], 'why': why} for name, why in whys.items()})
    return [f'{places[name]}: {why}' for name, why in whys.items()]


def last_items(side, clone):
    """What the last list of a clone runs: {test: what it says of it}."""
    try:
        return {item['test']: item for item in proof.last_list(clone, side.data)['run']}
    except FileNotFoundError:
        return {}


def waiting_for(side, clones, names):
    """The tests that wait for one of these to pass, by the last list, however many are between them."""
    found = []
    for clone in clones:
        held = {*of_clone(clones, clone, names)}
        for test, item in last_items(side, clone).items():  # in the order they run: what a test waits for comes first
            if test not in held and held & {*item.get('after', [])}:
                held.add(test)
                found.append(label(clones, clone, test))
    return found


def errors_of(side, clones):
    """The runs of errors put in the code of the last lists, as the flow names them."""
    return [
        label(clones, clone, test)
        for clone in clones
        for test, item in last_items(side, clone).items()
        if item.get('step') == 'mutation'
    ]


def still_listed(side, clones, names):
    """Whether each of these tests is in the last list, with every file it is for still there."""
    for name in names:
        clone, test = unlabel(clones, name)
        item = last_items(side, clone).get(test)
        if item is None or not all(
            os.path.exists(os.path.join(clone, path)) for path in item['paths'] if ':' not in path
        ):
            return False
    return True


def ran_and_failed(side, clones, names):
    """The tests of these that ran on the content of now and did not pass."""
    ledger, found = Ledger(side.data), []
    for name in names:
        clone, test = unlabel(clones, name)
        now = functools.partial(content_of, clone)
        paths = last_items(side, clone).get(test, {}).get('paths', [])
        if ledger.outputs(test, now) and not ledger.holding(test, paths, now):
            found.append(name)
    return found


def saved_of(side, clone):
    """({folder: command}, the folder as its line writes it, {tool: command}) of what is said of a project."""
    files = (side.path(side.config['testsConfig']), learned(side, clone))
    config = tests_config.of_project(files, project_of(clone))
    written = {os.path.normpath(folder): folder for folder in config['runners']}
    return {folder: config['runners'][written[folder]] for folder in written}, written, config['tools']


def files_of(item):
    """The test files an item of a list runs, as far as it says."""
    return item.get('files') or [path for path in [item.get('path')] if path]


def lines_that_failed(side, clones, failures):
    """(what may need another line, as no_runner names it; the lines as they are; the commands guessed, "<file> =>
    <command>") of these failed tests, by the last list: of each one, only the line of the project that made it, or,
    when the flows guessed its command (no line holds its file), its files."""
    names, lines, guessed = [], [], []
    for name in failures:
        clone, test = unlabel(clones, name)
        item = last_items(side, clone).get(test, {})
        runners, written, tools = saved_of(side, clone)
        tool = item.get('tool', '')
        if tool in tools:
            names.append(label(clones, clone, TOOL + tool))
            lines.append(label(clones, clone, f'{TOOL}{tool} => {tools[tool]}'))
            continue
        for path in files_of(item):
            made = test_runners.nearest(path, [*runners.items()])
            names.append(label(clones, clone, path))
            if made and test_runners.command_of(test_runners.UNKNOWN + path, [made]) == test:
                lines.append(label(clones, clone, f'{written[made[0]]} => {made[1]}'))
            else:
                guessed.append(label(clones, clone, f'{path} => {test}'))
    return list(dict.fromkeys(names)), list(dict.fromkeys(lines)), list(dict.fromkeys(guessed))


def runner_wrong(clones, lines, files):
    """Why these lines are not how one test file of each of these files runs; '' when they are."""
    given = {clone: [] for clone in clones}
    try:
        for line in lines:
            clone, line = unlabel(clones, line)
            given[clone].append(test_runners.parse(line))
    except (ValueError, SideError) as error:
        return str(error)
    for _folder, command in (one for mine in given.values() for one in mine):
        why = test_runners.needs_shell(command)
        if why:
            return why
    left = []
    for name in files:
        clone, path = unlabel(clones, name)
        if path.startswith(TOOL):
            held = path in dict(given[clone])
        else:
            held = test_runners.command_of(test_runners.UNKNOWN + path, given[clone]) is not None
        if not held:
            left.append(name)
    return f'no line of these is for {", ".join(left)} ({HOW})' if left else ''


def same_way(side, clones, lines, failures):
    """Why one of these lines gives no failed test another command; '' when each one does, for one of them at least:
    the others may have failed for the code. A line counts for a test when it is the one of the nearest folder, with
    what is said of the project already."""
    wrong = runner_wrong(clones, lines, [])
    if wrong:
        return wrong
    given = {clone: {} for clone in clones}
    for line in lines:
        clone, its = unlabel(clones, line)
        given[clone].update([test_runners.parse(its)])
    for line in lines:
        clone, its = unlabel(clones, line)
        folder, command = test_runners.parse(its)
        runners, _written, tools = saved_of(side, clone)
        runners = [*{**runners, **given[clone]}.items()]
        same, nearer = [], []
        for name in failures:
            at, test = unlabel(clones, name)
            item = last_items(side, clone).get(test, {}) if at == clone else {}
            tool = item.get('tool', '')
            if tool and folder == TOOL + tool:
                same.append(tools.get(tool) == command)
            for path in files_of(item):
                wins = test_runners.nearest(path, runners)
                if wins and wins[0] == folder:
                    same.append(test_runners.command_of(test_runners.UNKNOWN + path, [wins]) == test)
                elif test_runners.nearest(path, [(folder, command)]):
                    nearer.append(wins[0])
        if same and all(same):
            return f'"{line}" is how it ran when it failed: give another command'
        if not same and nearer:
            return f'"{line}" changes nothing: the line of a nearer folder wins, "{nearer[0]} => "'
        if not same:
            return f'"{line}" is for none of the tests that failed: {", ".join(failures)}'
    return ''


def keep_runners(side, clones, lines):
    """Keeps how one test file of each project runs."""
    for line in lines:
        clone, line = unlabel(clones, line)
        folder, command = test_runners.parse(line)
        files = (side.path(side.config['testsConfig']), learned(side, clone))
        saved = tests_config.of_project(files, project_of(clone))['runners']
        folder = next(
            (one for one in saved if os.path.normpath(one) == folder), folder
        )  # as written: it takes its place
        part = {'tools': {folder[len(TOOL) :]: command}} if folder.startswith(TOOL) else {'runners': {folder: command}}
        tests_config.keep(learned(side, clone), project_of(clone), part)


def read_proof(clones, line):
    """(clone, file, its test, '') or (clone, file, '', why it needs none) of "<file> => <test file>" or "<file> =>
    none: <why>"; SideError when the line is neither, or its test is not in the clone."""
    clone, line = unlabel(clones, line)
    path, arrow, test = (part.strip() for part in line.partition(' => '))
    if not arrow or not test:
        raise SideError(f'"{line}" is not "<file> => <test file>" nor "<file> => none: <why>": {HOW}')
    if test.startswith('none'):
        why = test.partition(':')[2].strip()
        if not why:
            raise SideError(f'"{line}": say why it needs no test')
        return clone, path, '', why
    inside = os.path.normpath(test)
    if inside.startswith(('/', '..')) or not os.path.isfile(os.path.join(clone, inside)):
        raise SideError(f'"{line}": {test} is no file of the clone')
    return clone, path, inside, ''


def proofs_wrong(clones, lines, files):
    """Why these lines do not say how each of these files, and no other, is proven; '' when they do."""
    try:
        said_of = {
            label(clones, clone, path) for clone, path, _test, _why in (read_proof(clones, one) for one in lines)
        }
    except SideError as error:
        return str(error)
    other, left = sorted(said_of - set(files)), [name for name in files if name not in said_of]
    if other:
        return f'not in not_tested: {", ".join(other)}'
    return f'nothing said of {", ".join(left)}' if left else ''


def keep_proofs(side, clones, lines):
    """Keeps how each of these files is proven, for the project."""
    for line in lines:
        clone, path, test, why = read_proof(clones, line)
        part = {'paths': {path: [test]}} if test else {'none': {path: why}}
        tests_config.keep(learned(side, clone), project_of(clone), part)
