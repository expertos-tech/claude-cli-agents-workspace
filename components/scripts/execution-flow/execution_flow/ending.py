"""The end of a flow, made by the program: the name the session takes, the closing board with what the program knows
already in it, and the telemetry of the work. The session fills only what it alone knows, the parts between < and >.

What a workspace does not have (no command in its side file) is left out: nothing here stops a flow.

Example:
    named(side, "summary", "frete gratis")  # {"renamed": "Launch now ..."}
"""

import json
import os
import re

from .config import read
from .side import git, said
from .store import Store

HELD = 3  # the exit of the rename for a name another session still open holds
BOARDS = read('boards.json')


def language(side):
    """The language of the person, as the settings of Claude Code have it."""
    home = os.path.join(os.path.expanduser('~'), '.claude', 'settings.json')
    for path in (*map(side.path, side.config.get('settings', [])), home):
        try:
            with open(path, encoding='utf-8') as file:
                found = json.load(file).get('language')
        except (OSError, ValueError, AttributeError):
            continue
        if found:
            return found
    return 'english'


def named(side, *arguments):
    """The name of the session recorded: {"renamed": what applies it}, {"held": the name}, or {} for no name."""
    if not side.config.get('sessionName'):
        return {}
    done = side.run(*side.config['sessionName'], *arguments)
    found = re.search(r'^(?:wanted|held): (?P<name>\S+)', done.stdout, re.MULTILINE)
    if not found or done.returncode not in (0, HELD):
        return {}
    if done.returncode == HELD:
        return {'held': found['name']}
    return {'renamed': BOARDS['trigger'].replace('{name}', found['name'])}


def renamed(side, run, *arguments):
    """The last name of the session; with the suffix once the person chose it, when another one holds it."""
    suffix = ['--suffix'] if run['history'] and run['history'][-1]['result'] == 'suffix' else []
    return named(side, *arguments, *suffix)


def footer(side, *selection):
    """What ran for a work, with its times, as the execution record prints it."""
    if not side.config.get('record'):
        return ''
    done = side.run(*side.config['record'], 'footer', '--root', '.', *selection, '--language', language(side))
    return said(done)


def of_work(side, work, *more):
    """The footer of the clones of a work, read before the work closes."""
    return footer(side, '--work', os.path.join(side.config['clones'], work), *more)


def agent_lines(side):
    """How an agent goes into the telemetry, as it starts and as it ends."""
    if not side.config.get('record'):
        return ''
    line = f'{" ".join(side.config["record"])} agent'
    kind = '--clone <clone> --type <reviewer or qa> --model <model> --effort <effort> --task "<a few words>"'
    return f'{line} --root . {kind} --id <id>, as it starts; {line}-end --root . --clone <clone> --id <id>, as it ends'


def probe(side, skill, operation, item, root, *place):
    """The board that checks one move of the index, by the commit that made it."""
    if not side.config.get('probe'):
        return ''
    line = [*side.config['probe'], '--root', root, '--skill', f'/{skill}', '--op', operation, item, *place]
    return said(side.run(*line))


def moved(side, skill, operation, name, title):
    """The same, for a move already on the remote of the custom layer; '' when no commit has that title."""
    custom, branch = side.path(side.config['custom']), 'origin/developer'
    if not side.config.get('probe') or not os.path.isdir(custom):
        return ''
    git(custom, 'fetch', '-q', 'origin', check=False)
    sha = git(custom, 'log', branch, '-1', '--format=%H', '--fixed-strings', f'--grep={title}', check=False)
    place = ['--ref', 'developer', '--sha', sha]
    return probe(side, skill, operation, f'request:{name}', side.config['custom'], *place) if sha else ''


def prompts_kept(side):
    """The prompts of the session recorded, with any secret taken out."""
    if side.config.get('promptLog'):
        side.run(*side.config['promptLog'])


def made(clone, base):
    """The titles of the commits of a clone from its base, the oldest first: what was done, for the summary."""
    return git(clone, 'log', '--reverse', '--no-merges', '--format=%s', f'{base}..HEAD', check=False).splitlines()


def earlier(side, run):
    """What the other flows of this session did, for a summary of all of it: one line each."""
    others = [one for one in Store(side.data).all() if run['session'] and one['session'] == run['session']]
    return [
        f'/{one["skill"]} {" ".join(one["text"].split())[:200]}: {"; ".join(one["data"]["made"])}'
        for one in others
        if one['id'] != run['id'] and one['data'].get('made')
    ]


def flows_of(side, works):
    """The flows that made these works, the oldest first."""
    return [one for one in Store(side.data).all() if one['skill'] != 'merge' and one['data'].get('work') in works]


def outside_of(side, works):
    """What the flows that made these works did outside their steps, or left with no proof."""
    return list(dict.fromkeys(line for one in flows_of(side, works) for line in one.get('outside', [])))


def board(name, values, *telemetry):
    """A board filled, with no line the program has nothing for, and the telemetry closing it."""
    line, lines = '━' * BOARDS['width'], []
    for one in BOARDS[name]:
        empty = [key for key, value in values.items() if f'{{{key}}}' in one and not value]
        for key, value in values.items():
            one = one.replace(f'{{{key}}}', str(value))
        lines += [] if empty else [one]
    text = '\n'.join(lines)
    return '\n\n'.join(filter(None, [f'{line}\n{text}', *telemetry, *([] if any(telemetry) else [line])]))
