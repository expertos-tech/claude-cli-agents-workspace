"""The actions of /new-request on a real workspace (see request_actions.py): it writes a request in to-do, in a clone of
the custom layer, and never starts one."""

import datetime
import json
import os
import sys

from . import contradictions
from .machine import as_list
from .request_actions import NAME, result
from .side import SideError, git, said, slug_of

FIELDS = ('summary', 'keywords', 'focus', 'type', 'steps', 'criticality', 'priority')


def named(found):
    """Each contradiction as a line for the person."""
    return [f'"{sentence}" — {rule}' for sentence, rule in found]


def index_of(side, run, *arguments):
    """The index of the clone of the request."""
    line = [sys.executable, '-I', '-B', side.path(side.config['index']), '--root', run['data']['clones'][0]]
    return side.run(*line, *arguments)


def identify(side, run):
    """What was given: an option, nothing, a plan, a file, or the ideas."""
    words = run['text'].split()
    if not words:
        return result('empty')
    if words[0] == '--status':
        return result('status', view=' '.join(words[1:]))
    if len(words) > 1:
        found = contradictions.find(run['text'], contradictions.load())
        return result('against-rules', contradictions=named(found)) if found else result('ideas')
    if '/' in words[0]:
        found = os.path.isfile(side.path(words[0]))
        return result('file', file=words[0]) if found else result('not-found', name=words[0])
    if NAME.fullmatch(words[0]):
        plan = side.item('plan', words[0].removesuffix('.md'))
        if plan:
            return result('plan', plan=plan['item']['name'], file=plan['item']['path'])
    return result('ideas')


def open_clone(side, run):
    """A clone of the custom layer for the request, with no request started."""
    slug = slug_of(run['data']['words'])
    verdict, given = side.open(f'docs/{slug}', [side.config['custom']])
    if verdict == 'opened':
        given['request'] = f'{given["clones"][0]}/requests/to-do/{datetime.date.today()}-{slug}.md'
    return result(verdict, **given)


def fields_of(run):
    """The fields of the entry of the request, as the index takes them."""
    data, fields = run['data'], ['ready=true']
    for name in FIELDS:
        if data.get(name):
            value = json.dumps(as_list(data[name])) if name == 'keywords' else data[name]
            fields.append(f'{name}={value}')
    return fields + ([f'plan={data["plan"]}'] if data.get('plan') else [])


def check_request(side, run):
    """The entry in the index of the clone, the format, and what contradicts the rules."""
    name = os.path.basename(run['data']['request'])[:-3]
    known = index_of(side, run, 'show', f'request:{name}').returncode == 0
    fields = [field for field in fields_of(run) if not (known and field.startswith('ready='))]
    line = ['set', f'request:{name}'] if known else ['add', 'request', name]
    done = index_of(side, run, *line, *fields)
    if done.returncode:
        return result('format', problems=said(done).splitlines())
    clone, program = run['data']['clones'][0], side.path(side.config['requestFormat'])
    done = side.run(sys.executable, '-I', '-B', program, '--root', clone, '--json', name)
    if done.returncode == 1:
        return result('format', problems=[gap for gaps in json.loads(done.stdout).values() for gap in gaps])
    if done.returncode:
        raise SideError(said(done))
    rules = contradictions.load()
    with open(run['data']['request'], encoding='utf-8') as file:
        found = contradictions.find(file.read(), rules)
    if found:
        return result('contradictions', contradictions=named(found))
    return result('ok', name=name, rules=[rule['rule'] for rule in rules])


def record_request(side, run):
    """The request and its entry committed; the hooks of the clone push it. A plan it came from is promoted."""
    data, clone = run['data'], run['data']['clones'][0]
    paths = ['requests']
    if data.get('plan'):
        done = index_of(side, run, 'move', f'plan:{data["plan"]}', 'promoted', '--request', data['name'])
        if done.returncode:
            return result('refused', problems=said(done).splitlines())
        paths.append('plans')
    others = [
        path
        for path in git(clone, 'status', '--porcelain', '-uall').splitlines()
        if not path[3:].startswith(tuple(paths))
    ]
    if others:
        return result(
            'refused', problems=[f'only the request is written here, and this changed too: {", ".join(others)}']
        )
    git(clone, 'add', '-A', '--', *paths)
    git(clone, 'commit', '-q', '-m', f'docs(requests): {data["name"]}', '--', *paths)
    return result('recorded')


def request_exists(_side, run):
    """The request is written."""
    path = run['data']['request']
    return '' if os.path.isfile(path) else f'{path} does not exist'


ACTS = {
    'identify': identify,
    'open-clone': open_clone,
    'check-request': check_request,
    'record-request': record_request,
}
PROOFS = {'request-exists': request_exists}


def commands(_side):
    """What to run or write for each action a step authorizes."""
    return {'write-request': 'the file at request, and no other'}
