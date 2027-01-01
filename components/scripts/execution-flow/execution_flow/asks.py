"""What the words of a work ask for besides the change: a test to run, or something to publish or deploy, of any kind.

The program finds the sentences (config.json, asks) in the step of the request, else in all of it, in the instructions
after its name, in a typed text, and in what the person types while the flow is open. The session says of each one what
it is, a line "<number, or the words that ask> => <kind>: <what>":

    1 => test: test/contrast.test.ts        a test file that is there, or a command of tests
    2 => deliver: acme-ui 1.4.0-rc.1 in the npm feed
    3 => none: <why it asks for nothing>

A test asked for joins the list of what changed. A delivery asked for holds the end of the work until it is read back
from where it went: the execution record of the clone has the command that read it, on the commit of now, and the line
it printed.

Example:
    find("Publish the candidate in the feed. The freight is free.")  # ["Publish the candidate in the feed."]
"""

import datetime
import json
import os
import re

from . import contradictions
from .config import any_of, section
from .machine import as_list
from .outside import Never
from .several import ASK, HOW, PRINTED, many
from .side import git, not_clean, said
from .test_runners import needs_shell

LISTS = section('asks')
ARROW = ' => '
LINE = re.compile(r'(?P<ask>.+?) => (?P<kind>test|deliver|none): (?P<what>\S.*)', re.DOTALL)
CRITERION = re.compile(r'\bAC-\d+\b')


def plain(text):
    """A text in one line, with one space between words."""
    return ' '.join(str(text).split())


def step_of(text, step):
    """The section of a step in the text of its request; '' when it has none."""
    found = re.search(rf'^###\s+{re.escape(step)}\b.*?(?=^#{{1,3}}\s|^---\s*$|\Z)', text, re.MULTILINE | re.DOTALL)
    return found[0] if found else ''


def part_of(side, data, whole):
    """What of a request its step answers to: its own section; for the last one left, all but the other steps, since
    what the request asks for with no step of its own is done at the end."""
    mine = step_of(whole, data['step']) if data.get('step') else ''
    if not mine:
        return whole
    others = [step for step in side.steps(data['name']) if step['id'] != data['step']]
    if any(step['status'] != 'done' for step in others):
        return mine
    for step in others:
        whole = whole.replace(step_of(whole, step['id']) or '\0', '')
    return whole


def texts(side, run):
    """The words of the person this work answers to."""
    data, found = run['data'], []
    path = data.get('request') if data.get('name') else data.get('file')
    if path and os.path.isfile(side.path(path)):
        with open(side.path(path), encoding='utf-8') as file:
            found.append(part_of(side, data, file.read()))
    elif not data.get('name'):
        found.append(run.get('text', ''))
    return [*found, data.get('instructions', ''), *run.get('said', [])]


def find(text):
    """The sentences that ask for a test or for a delivery."""
    kinds = [any_of(LISTS[kind], flags=re.IGNORECASE) for kind in ('tests', 'deliveries')]
    found = []
    for sentence in map(plain, contradictions.sentences(text)):
        matches = [match for match in (kind.search(sentence) for kind in kinds) if match]
        if any(not contradictions.denied(sentence[: match.start()]) for match in matches):
            found.append(sentence.lstrip('# '))
    return found


def left(side, run):
    """The sentences nobody answered yet."""
    known = run['data'].get('answered', [])
    return list(dict.fromkeys(one for text in texts(side, run) for one in find(text) if one not in known))


def parse(run, lines):
    """(the sentence, the kind, what) of each line; the sentence of a number is the one of asks. A test is
    without the name of its clone, when the work has only one."""
    asks, found, clones = as_list(run['data'].get('asks', [])), [], as_list(run['data'].get('clones', []))
    only = os.path.basename(clones[0]) + ': ' if len(clones) == 1 else ''
    for line in lines:
        match = LINE.fullmatch(str(line).strip())
        if not match:
            raise ValueError(f'"{line}" is not "<number> => test|deliver|none: <what>": {HOW}')
        ask = match['ask'].strip()
        if ask.isdigit():
            if not 0 < int(ask) <= len(asks):
                raise ValueError(f'"{line}": there is no {ask} in asks')
            ask = asks[int(ask) - 1].partition('. ')[2]
        what = plain(match['what'])
        found.append((plain(ask), match['kind'], what.removeprefix(only) if match['kind'] == 'test' else what))
    return found


def test_wrong(clones, what):
    """Why this is no test the program runs; '' when it is: a file that is there, or a command of tests, alone. What
    runs here asks nobody, so nothing else may come in it: that, and what could not run, no second try takes (Never). A
    command no pattern knows as one of tests is taken then."""
    name = what.partition(': ')[2] if len(clones) > 1 else what
    folders = clones if len(clones) == 1 else [one for one in clones if what.startswith(os.path.basename(one) + ': ')]
    if not folders:
        return Never(f'{what}: with more than one clone, "<clone>: <test>"')
    if ' ' not in name:
        whole = os.path.realpath(os.path.join(folders[0], name))
        inside = whole.startswith(os.path.realpath(folders[0]) + os.sep)
        why = f'{name}: no such file in {folders[0]}; a command goes with what it runs, as "pytest tests"'
        return '' if inside and os.path.isfile(whole) else Never(why)
    why = f'{name}: neither a test file nor a command that only runs tests'
    more = any_of(LISTS['notInACommand']).search(name)
    never = f'take "{more[0].strip()}" out of it' if more else needs_shell(name)
    if never:
        return Never(f'{why}: {never}')
    known = any_of(section('hooks')['tests']).match(name.removeprefix('./'))
    return '' if known else f'{why} that is known here: give the command itself, as "npm run e2e", or none: <why>'


def wrong(side, run, of_the_person=False):
    """Why these answers cannot be kept, for every line of them; '' when they can. What no second try takes comes first,
    and makes the whole answer so. of_the_person: a step of the person gave them, so their words are in no text."""
    data = run['data']
    try:
        lines = parse(run, many(data.get('asked', []), ASK))
    except ValueError as error:
        return Never(error)
    every = plain(' '.join(texts(side, run)))
    asks = [one.partition('. ')[2] for one in as_list(data.get('asks', []))]
    whys = [test_wrong(data['clones'], what) for _ask, kind, what in lines if kind == 'test']
    if not of_the_person:
        others = [ask for ask, _kind, _what in lines if ask not in asks and ask not in every]
        whys += [f'"{ask}": these words are not of the request nor of the person' for ask in others]
        silent = [ask for ask in asks if ask not in [one for one, _kind, _what in lines]]
        whys += [f'nothing said of: {"; ".join(silent)}'] if silent else []
    never = [why for why in whys if isinstance(why, Never)]
    said = '\n'.join([*never, *(why for why in whys if why and why not in never)])
    return Never(said) if never else said


def kept(run):
    """What these answers add to the flow: {answered, asked_tests, deliveries}."""
    data, lines = run['data'], parse(run, many(run['data'].get('asked', []), ASK))

    def joined(name, more):
        """What was there, and what is new."""
        return list(dict.fromkeys([*as_list(data.get(name, [])), *more]))

    return {
        'answered': joined('answered', [ask for ask, _kind, _what in lines]),
        'asked_tests': joined('asked_tests', [what for _ask, kind, what in lines if kind == 'test']),
        'deliveries': joined('deliveries', [what for _ask, kind, what in lines if kind == 'deliver']),
    }


# the deliveries


def waiting(data):
    """The deliveries nobody read back yet."""
    proven = [one.partition(ARROW)[0] for one in as_list(data.get('proven', []))]
    return [one for one in as_list(data.get('deliveries', [])) if one not in proven]


def runs_of(side, clone, since):
    """The commands the execution record of a clone has from a time on, each one ended."""
    if not side.config.get('record'):
        return []
    done = side.run(*side.config['record'], 'show', '--root', '.', '--clone', clone, '--json')
    if done.returncode:
        raise ValueError(said(done))
    steps = json.loads(done.stdout).get('steps', [])
    return [one for one in steps if one.get('end') and datetime.datetime.fromisoformat(one['start']) >= since]


def printed(side, run, line):
    """Whether the log of a run has this line."""
    try:
        with open(side.path(run['log']), encoding='utf-8', errors='replace') as file:
            return any(line in plain(one) for one in file)
    except (OSError, KeyError, TypeError):
        return False


def not_read_back(side, run):
    """Why the deliveries of the step are not proven; '' when each one was read back, after the step began, from the
    commit of now. The command that sends is no proof of what arrived."""
    data = run['data']
    dirty = '\n'.join(filter(None, map(not_clean, data['clones'])))
    if dirty:
        return dirty
    given = dict(plain(one).partition(ARROW)[::2] for one in many(data.get('delivered', []), PRINTED))
    # entering the step is the end of the one before; the record keeps whole seconds
    began = run['history'][-1]['at'] if run.get('history') else run['started']
    since = datetime.datetime.fromisoformat(began.replace('Z', '+00:00')).replace(microsecond=0)
    sends = any_of(LISTS['sends'], flags=re.IGNORECASE)
    reads = [
        one
        for clone in data['clones']
        for one in runs_of(side, clone, since)
        if one.get('commit') == git(clone, 'rev-parse', 'HEAD')
        and one.get('result') == 'pass'
        and not sends.search(' '.join(one['command']))
    ]
    for what in waiting(data):
        line = given.get(what, '')
        if not line:
            shown = f'"{what}{ARROW}<the line the command that read it back printed>"'
            return f'nothing shows "{what}": {shown}: {HOW}'
        if len(line) < LISTS['shortestLine'] or not any(printed(side, one, line) for one in reads):
            return f'no command that read "{what}" back, from this commit and since this step began, printed "{line}"'
    return ''


# the criteria


def criteria_open(text, section_of_stop):
    """The criteria a step covers that its Stopped section does not say are proven: (the ones it does not name, the
    ones it says are pending or failed)."""
    covers = ' '.join(re.findall(r'\bCovers:[^\n]*', text))
    silent, still_open = [], []
    for name in dict.fromkeys(CRITERION.findall(covers)):
        said_of = re.findall(rf'\b{name}\b[^\w\n]{{1,4}}(proven|pending|failed)\b', section_of_stop, re.IGNORECASE)
        if not said_of:
            silent.append(name)
        elif said_of[-1].lower() != 'proven':
            still_open.append(name)
    return silent, still_open
