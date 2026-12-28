"""The releases the person gives when the flow itself is wrong: one token for everything, up to the end of a run, or of
every flow of the data folder for some hours.

It reads and writes only its own files, <data>/free/, and never the machine: a release holds when the machine is broken.
    <run>.json      the release of a run: {"token": "<run>-all-<hash>", "reason": ..., "at": ...}
    workspace.json  the release of everything: the same, with "until"
    log.jsonl       what was done under a release, one line each: what the flow has to learn

Example:
    given = grant("/tmp/data", "a1b2c3", "the flow has no step for a migration")
    find("/tmp/data", given["token"])  # the release
"""

import datetime
import json
import os
import re
import secrets

WORKSPACE = 'workspace'
WAY_OUT = (
    'Refused again for the same reason, or the flow itself is wrong: stop trying. Ask the person to run, in a terminal '
    'of their own, never you:\n  python3 {program} --data {data}\n'
    'It asks which flow, why, and a confirmation. Tell them what failed, for the why. Then the person says "go on".'
)
NAME = re.compile(r'[0-9a-f]{6}|workspace')
FORMAT = '%Y-%m-%dT%H:%M:%SZ'


def now():
    return datetime.datetime.now(datetime.timezone.utc)


def _path(data, name):
    return os.path.join(data, 'free', name)


def grant(data, name, reason, hours=None):
    """The release of a run, or of everything (name "workspace", with its hours)."""
    if not NAME.fullmatch(name):
        raise ValueError(f'{name} is no run')
    prefix = 'all' if name == WORKSPACE else f'{name}-all'
    given = {'token': f'{prefix}-{secrets.token_hex(6)}', 'reason': reason, 'at': now().strftime(FORMAT)}
    if hours:
        given['until'] = (now() + datetime.timedelta(hours=hours)).strftime(FORMAT)
    os.makedirs(os.path.join(data, 'free'), exist_ok=True)
    temporary = _path(data, f'{name}.{os.getpid()}.tmp')
    with open(temporary, 'w', encoding='utf-8') as file:
        json.dump(given, file, ensure_ascii=False, indent=2)
    os.replace(temporary, _path(data, f'{name}.json'))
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
