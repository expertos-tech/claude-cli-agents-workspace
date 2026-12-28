"""The releases the person gives when the flow itself is wrong: one token for everything, up to the end of a run, or of
every flow of the data folder for 24 hours. The session asks for it; the person says yes or no.

It reads and writes only its own files, <data>/free/, and never the machine: a release holds when the machine is broken.
    asks/<run>.json what a session asked: {"name": ..., "about": ..., "why": ..., "at": ...}
    <run>.json      the release of a run: {"token": "<run>-all-<hash>", "reason": ..., "at": ...}
    workspace.json  the release of everything: the same, with "until"
    log.jsonl       what was done under a release, one line each: what the flow has to learn

Example:
    given = grant("/tmp/data", "a1b2c3", "the flow has no step for a migration")
    find("/tmp/data", given["token"])  # the release
"""

import contextlib
import datetime
import json
import os
import re
import secrets

WORKSPACE = 'workspace'
LOCKED = ('gate', 'gate-merge', 'merged', 'close-work')  # the actions of a merge: no release reaches them
HOURS = 24  # how long the release of everything lasts
WAY_OUT = (
    'Refused again for the same reason, or the flow itself is wrong: stop trying and ask for its '
    'release:\n  {ask} '
    '"<what is wrong, in the language of the person>"'
)
NO_WAY_OUT = (
    'Refused again for the same reason, or the flow itself is wrong: stop trying and tell the person what failed. This '
    'flow takes no release: only the person goes on from here, with the commands of the workspace, in a terminal.'
)
NAME = re.compile(r'[0-9a-f]{6}|workspace')
FORMAT = '%Y-%m-%dT%H:%M:%SZ'


def now():
    """The time, in UTC."""
    return datetime.datetime.now(datetime.timezone.utc)


def way_out(data, token, folder, run=None):
    """What a session does when it is refused again. run: the flow, when it is known."""
    if run and run.get('locked'):
        return NO_WAY_OUT
    entry = run.get('entry') if run else ''
    ask_it = f'{entry} ask {token}' if entry else f'python3 {folder}/ask-free.py --data {data} --token {token}'
    return WAY_OUT.format(ask=ask_it)


def _path(data, name):
    """A file of the releases."""
    return os.path.join(data, 'free', name)


def _write(path, value):
    """Keeps a JSON file, replaced in one move."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    temporary = f'{path}.{os.getpid()}.tmp'
    with open(temporary, 'w', encoding='utf-8') as file:
        json.dump(value, file, ensure_ascii=False, indent=2)
    os.replace(temporary, path)


def _run(data, name):
    """The run, read here and not by the machine; empty when it cannot be read."""
    try:
        with open(os.path.join(data, 'runs', f'{name}.json'), encoding='utf-8') as file:
            run = json.load(file)
        return run if isinstance(run, dict) else {}
    except (OSError, ValueError):
        return {}


def ask(data, name, why):
    """The request of a session to release a run, or everything (name "workspace"). A new one replaces the last."""
    if name != WORKSPACE and not (NAME.fullmatch(name) and os.path.exists(os.path.join(data, 'runs', f'{name}.json'))):
        raise ValueError(f'{name} is no flow of {data}')
    if name != WORKSPACE and _run(data, name).get('locked'):
        raise ValueError(f'{name} takes no release: tell the person what failed, only they go on from here')
    if not why.strip():
        raise ValueError('say what is wrong: it is what the person reads')
    run = _run(data, name)
    about = 'every flow, for 24 hours' if name == WORKSPACE else f'{run.get("skill", "flow")} {name}'
    if run.get('state'):
        about += f' at {run["state"]}: {str(run.get("text", ""))[:60]}'
    _write(_path(data, f'asks/{name}.json'), {'name': name, 'about': about, 'why': why, 'at': now().strftime(FORMAT)})


def asked(data):
    """The requests not answered yet, the oldest first; the ones of a flow that ended are left out."""
    folder = _path(data, 'asks')
    names = [name for name in os.listdir(folder) if name.endswith('.json')] if os.path.isdir(folder) else []
    found = []
    for name in names:
        with open(os.path.join(folder, name), encoding='utf-8') as file:
            found.append(json.load(file))
    found = [request for request in found if _run(data, request['name']).get('state') != 'end']
    return sorted(found, key=lambda request: (request['at'], request['name']))


def drop_ask(data, name):
    """A request answered."""
    with contextlib.suppress(FileNotFoundError):
        os.remove(_path(data, f'asks/{name}.json'))


def grant(data, name, reason):
    """The release of a run, or of everything (name "workspace") for 24 hours."""
    if not NAME.fullmatch(name):
        raise ValueError(f'{name} is no run')
    prefix = 'all' if name == WORKSPACE else f'{name}-all'
    given = {'token': f'{prefix}-{secrets.token_hex(6)}', 'reason': reason, 'at': now().strftime(FORMAT)}
    if name == WORKSPACE:
        given['until'] = (now() + datetime.timedelta(hours=HOURS)).strftime(FORMAT)
    _write(_path(data, f'{name}.json'), given)
    drop_ask(data, name)
    return given


def of(data, name):
    """The release in force for a run or for everything, or None."""
    if not NAME.fullmatch(name):
        return None
    try:
        with open(_path(data, f'{name}.json'), encoding='utf-8') as file:
            given = json.load(file)
    except FileNotFoundError:
        return None
    if 'until' in given and given['until'] <= now().strftime(FORMAT):
        return None
    return given


def find(data, token):
    """The release this token belongs to, or None."""
    name = WORKSPACE if token.startswith('all-') else token.partition('-')[0]
    given = of(data, name)
    return given if given and given['token'] == token else None


def end(data, name):
    """Ends a release; True when there was one."""
    if not NAME.fullmatch(name):
        return False
    try:
        os.remove(_path(data, f'{name}.json'))
    except FileNotFoundError:
        return False
    return True


def end_all(data):
    """Ends every release; their names."""
    folder = os.path.join(data, 'free')
    names = [name[:-5] for name in os.listdir(folder) if name.endswith('.json')] if os.path.isdir(folder) else []
    return sorted(name for name in names if end(data, name))


def note(data, token, what):
    """Keeps what was done under a release."""
    line = json.dumps({'at': now().strftime(FORMAT), 'token': token, 'what': what}, ensure_ascii=False)
    with open(_path(data, 'log.jsonl'), 'a', encoding='utf-8') as file:
        file.write(line + '\n')


def notes(data, token):
    """What was done under a release, in order."""
    try:
        with open(_path(data, 'log.jsonl'), encoding='utf-8') as file:
            lines = [json.loads(line) for line in file]
    except FileNotFoundError:
        return []
    return [line['what'] for line in lines if line['token'] == token]
