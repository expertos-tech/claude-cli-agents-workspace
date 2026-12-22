"""The record of a work branch, kept in its path's own git configuration file, in the branch's native section.

The work branch of a path is the one local branch whose record holds a base (open writes it, and deletes every other
local branch it found); other local branches made there later (side work merged into it) are allowed. When the base was
lost, it is the one local branch holding any other key below, its base unknown. A path with no recorded branch and one
local branch: that branch. Its record is branch.<name>.<key> of that path's .git/config (git
config --local), so whoever has the path reads it, with no prefix of its own:

- base      the permanent branch it starts from and enters, as the git flow gave it at open.
- pushed    the sha this path pushed last: the lease of a start over.
- session   the session that owns it, as the caller gives it at open.
- leave     the checks of what may not leave in a push (leave.CHECKS), as a JSON list.
- scanner   the command of the secret scan, as a JSON list (argv); leave runs it with the path and the range.
- kind      the kind of its repository, as the caller gives it to the git flow (--kind).
- source    the repository it was cloned from, as the caller gave it (a path), when the caller records it.
- start     the sha the git flow gave as the start of the branch at open (a new path and a resume alike).
- held      the commit of the base that holds the branch's change through another commit (a squash merge), as the
            caller names it (held); close counts the branch in its base while it is still at held-tip.
- held-tip  the commit the branch was at when held was recorded.

A release path (a checkout of a commit to publish, where a version commit is made) has HEAD detached and no local
branch recording a base: its record is release.<key> of its path's own .git/config, the same keys and the
caller's, plus flow (the permanent branch the publication moves) and kind=release; branch_of gives None for it.

A caller may keep keys of its own in the same section (configure(extra=...)), and may have its paths adopted from a
record kept under other keys (configure(legacy=...)): a path whose local branches record no base but whose
configuration holds <section>.<old key> values gets them written under branch.<branch>.<new key> by the first read, the
old keys left as they are. A value the new section already holds is kept, the difference said. An adopted record with
no scanner takes the caller's (configure(scanner=...)), so what it pushes is still scanned. Until the path is opened
again its hooks are the old ones, which write their own key: pushed is read from there when it is ahead. A path holding
the key the legacy record names as its release (a checkout the old command opened to publish) is read as a release
path, its base, flow (that base) and other keys the old ones, nothing written. With no configure call the record is the
fixed keys alone and nothing is adopted.
"""

import json
import os
import re
import sys

from . import common

KEYS = ('base', 'pushed', 'session', 'leave', 'scanner', 'kind', 'source', 'start', 'held', 'held-tip')
JSON_KEYS = ('leave', 'scanner')
KEY_NAME = re.compile(r'^[A-Za-z][A-Za-z0-9-]*$')
SECTION_NAME = re.compile(r'^[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*$')
# The section of the record of a release path (no local branch, HEAD detached), the key that marks it (its base, as
# every record's), the kind it records and the key it adds: the permanent branch its publication moves.
RELEASE_SECTION = 'release'
RELEASE_KIND = 'release'
RELEASE_KEYS = ('flow',)


def _stderr(line):
    """The default sink of the adoption lines: stderr."""
    print(line, file=sys.stderr, flush=True)


# What configure set: the caller's own keys, the legacy record, whether an adoption is written (False: dry-run, kept
# in memory only), where its lines go, and the scanner of an adopted record that holds none. _ADOPTED: per physical
# path adopted in this process, (branch, the values not written to the configuration: a dry-run's).
_CONFIG = {'extra': (), 'legacy': None, 'write': True, 'say': _stderr, 'scanner': None}
_ADOPTED = {}


def configure(extra=(), legacy=None, *, write=True, say=None, scanner=None):
    """Sets the caller's own keys (extra, a list of key names kept beside KEYS) and the legacy record (legacy: None,
    or {'section': <prefix>, 'keys': {<old key>: <new key>}, 'default_base': <base or None>, 'release': <old key or
    None>}, a new key one of KEYS, extra, or 'branch' for the name of the branch; release the old key only a checkout
    opened to publish holds). write False: an adoption is said and held in memory, nothing
    written (--dry-run). say: where the adoption lines go (default stderr). scanner: the argv of the secret scan an
    adopted record takes when it holds none (None: it stays without one). Raises common.Usage for a wrong name."""
    extra = tuple(dict.fromkeys(extra or ()))
    for key in extra:
        if not isinstance(key, str) or not KEY_NAME.fullmatch(key) or key == 'branch':
            raise common.Usage(f'not a key name for the record: {key!r}')
    if legacy is not None:
        section, mapping = legacy.get('section'), legacy.get('keys')
        if not isinstance(section, str) or not SECTION_NAME.fullmatch(section):
            raise common.Usage(f'not a section of a legacy record: {section!r}')
        if not isinstance(mapping, dict) or not mapping:
            raise common.Usage('a legacy record maps its old keys to new keys: {"<old key>": "<new key>"}')
        known = (*KEYS, *extra, 'branch')
        for old, new in mapping.items():
            if not isinstance(old, str) or not KEY_NAME.fullmatch(old):
                raise common.Usage(f'not a key name of a legacy record: {old!r}')
            if new not in known:
                raise common.Usage(f'not a key of the record: {new!r} (legacy {section}.{old})')
        if len(set(mapping.values())) != len(mapping):
            raise common.Usage(f'two old keys of {section} map to the same key of the record')
        default = legacy.get('default_base')
        if default is not None and (not isinstance(default, str) or not default):
            raise common.Usage('the default_base of a legacy record is a non-empty string')
        release = legacy.get('release')
        if release is not None and (not isinstance(release, str) or not KEY_NAME.fullmatch(release)):
            raise common.Usage(f'not a key name of a legacy record: {release!r}')
        legacy = {'section': section, 'keys': dict(mapping), 'default_base': default, 'release': release}
    _CONFIG.update(extra=extra, legacy=legacy, write=write, say=say or _stderr, scanner=scanner)
    _ADOPTED.clear()


def keys():
    """The keys of the record: KEYS, then the caller's own keys."""
    return KEYS + tuple(k for k in _CONFIG['extra'] if k not in KEYS)


def _get(path, name):
    """The value of a key of the path's own configuration, or None."""
    done = common.git(path, 'config', '--local', '--get', name, check=False)
    return done.stdout.strip() if done.returncode == 0 else None


def adopt(path, names):
    """Adopts the legacy record of a path whose local branches (names) record no base: returns the branch it belongs
    to, or None when there is nothing to adopt (no legacy record configured, no <section>.<old key> value, or no
    branch to tell: its legacy branch not a local branch, and not exactly one local branch)."""
    legacy = _CONFIG['legacy']
    if not legacy:
        return None
    real = os.path.realpath(path)
    if real in _ADOPTED:
        return _ADOPTED[real][0]
    section = legacy['section']
    found = {}
    for old, new in legacy['keys'].items():
        value = _get(path, f'{section}.{old}')
        if value is not None:
            found[new] = (old, value)
    if not found:
        return None
    branch = found.pop('branch', (None, None))[1]
    if branch not in names:
        branch = names[0] if len(names) == 1 else None
    if branch is None:
        return None
    if 'base' not in found and legacy['default_base']:
        found['base'] = (None, legacy['default_base'])
    written, lines = {}, []
    if _CONFIG['scanner'] and 'scanner' not in found and _get(path, f'branch.{branch}.scanner') is None:
        written['scanner'] = json.dumps(_CONFIG['scanner'])
    for key in keys():
        if key not in found:
            continue
        old, value = found[key]
        have = _get(path, f'branch.{branch}.{key}')
        if have is None:
            written[key] = value
        elif have != value:
            source = f'{section}.{old}={value}' if old else f'the default base {value}'
            lines.append(f'adopted: {path}: kept branch.{branch}.{key}={have}, not {source}')
    write = _CONFIG['write']
    if write:
        for key, value in written.items():
            common.git(path, 'config', '--local', f'branch.{branch}.{key}', value)
    _ADOPTED[real] = (branch, {} if write else written)
    if written:
        prefix = 'adopted: ' if write else 'dry-run: would adopt: '
        lines.insert(0, f'{prefix}{path}: {section}.* -> branch.{branch}.*')
    for line in lines:
        _CONFIG['say'](line)
    return branch


def legacy_release(path):
    """The keys of the record of a release path the old command opened ({<key>: <value>}: the old keys, flow the base,
    the kind of a release path), or None for any other path. Never written."""
    legacy = _CONFIG['legacy']
    if not legacy or not legacy['release'] or _get(path, f'{legacy["section"]}.{legacy["release"]}') is None:
        return None
    held = {new: _get(path, f'{legacy["section"]}.{old}') for old, new in legacy['keys'].items() if new != 'branch'}
    return {**held, 'flow': held.get('base'), 'kind': RELEASE_KIND}


class NotAWorkBranch(common.Refused):
    """A path that is no work branch path: no repository, two local branches recording a base, or none recording any
    key of the record among several local branches (or no local branch at all)."""


def recorded_branches(path, names):
    """The local branches among names whose record holds a base (branch.<name>.base of the path's own config)."""
    done = common.git(path, 'config', '--local', '--get-regexp', r'^branch\..*\.base$', check=False)
    keys = [line.split(' ', 1)[0] for line in done.stdout.splitlines() if line] if done.returncode == 0 else []
    found = {key[len('branch.') : -len('.base')] for key in keys}
    return [name for name in names if name in found]


def keyed_branches(path, names):
    """The local branches among names whose section of the path's own config holds any key of the record (keys()): a
    record that lost its base, too."""
    done = common.git(path, 'config', '--local', '--name-only', '--get-regexp', r'^branch\.', check=False)
    wanted = {key.lower() for key in keys()}  # git gives the last part of a name in lower case
    found = set()
    for name in done.stdout.splitlines() if done.returncode == 0 else []:
        branch, _, key = name[len('branch.') :].rpartition('.')
        if key in wanted:
            found.add(branch)
    return [name for name in names if name in found]


def judged(path):
    """branch_of for a command that deletes a path: NotAWorkBranch too for a path of several local branches where none
    records a base, though one holds other keys of the record (what the others hold cannot be judged)."""
    branch = branch_of(path)
    if branch is None or read(path)['base']:
        return branch
    names = common.out(path, 'for-each-ref', '--format=%(refname:short)', 'refs/heads').split()
    if len(names) > 1:
        raise NotAWorkBranch(no_record(names, path))
    return branch


def no_record(names, path):
    """The text of a path with no branch recording a base, among names, its local branches."""
    return (f'not a work branch path (no local branch records a base, and one local branch is expected, found: '
            f'{", ".join(names) or "none"}): {path}')  # fmt: skip


def branch_of(path):
    """The work branch of a path: the one local branch whose record holds a base; with none, the one local branch
    holding any other key of the record (keyed_branches: its base was lost, read gives None); with none, its one local
    branch; None for a release path (its release section records a base, and no local branch records one: a branch
    made there later does not make it a work branch path; or the old command opened it, legacy_release). Raises
    NotAWorkBranch for a folder that is no repository,
    two recorded branches (two with a base, or two with other keys and none with a base), or none recorded among
    several local branches (or none at all)."""
    done = common.git(path, 'for-each-ref', '--format=%(refname:short)', 'refs/heads', check=False)
    if done.returncode != 0:
        raise NotAWorkBranch(f'not a repository: {path}')
    if legacy_release(path):
        return None
    names = [line for line in done.stdout.splitlines() if line]
    held = recorded_branches(path, names)
    if not held and _get(path, f'{RELEASE_SECTION}.base'):
        return None
    if not held:
        adopted = adopt(path, names)
        if adopted:
            return adopted
    if len(held) == 1:
        return held[0]
    if len(held) > 1:
        raise NotAWorkBranch(f'not a work branch path (two local branches record a base: {", ".join(held)}): {path}')
    keyed = keyed_branches(path, names)
    if len(keyed) == 1:
        return keyed[0]
    if len(names) != 1:
        raise NotAWorkBranch(no_record(names, path))
    return names[0]


def section(branch):
    """The configuration section of a record: branch.<name>, or the release section for a release path (None)."""
    return RELEASE_SECTION if branch is None else f'branch.{branch}'


def keys_of(branch):
    """The keys of a record: keys(), and RELEASE_KEYS for a release path (branch None)."""
    return keys() + tuple(k for k in RELEASE_KEYS if k not in keys()) if branch is None else keys()


def read(path):
    """The record of the work branch at path: {'branch': <name, None for a release path>, <key>: <value or
    None>...}, the JSON keys decoded (an unreadable one is None)."""
    branch = branch_of(path)
    record = {'branch': branch}
    held = _ADOPTED.get(os.path.realpath(path), (None, {}))
    overlay = held[1] if held[0] == branch and branch is not None else {}
    if branch is None:
        overlay = legacy_release(path) or {}
    for key in keys_of(branch):
        value = _get(path, f'{section(branch)}.{key}')
        if value is None:
            value = overlay.get(key)
        if value is not None and key in JSON_KEYS:
            try:
                value = json.loads(value)
            except ValueError:
                value = None
        record[key] = value
    if branch is not None:
        record['pushed'] = _pushed(path, branch, record['pushed'])
    return record


def _pushed(path, branch, pushed):
    """The sha the path pushed last: pushed, or the one under the legacy record's key when it is ahead of it or there
    is no other (a hook of the old command pushed after the adoption)."""
    legacy = _CONFIG['legacy']
    if not legacy:
        return pushed
    names = {new: f'{legacy["section"]}.{old}' for old, new in legacy['keys'].items()}
    old = _get(path, names['pushed']) if 'pushed' in names else None
    if not old or old == pushed or ('branch' in names and _get(path, names['branch']) not in (None, branch)):
        return pushed
    return old if not pushed or common.is_ancestor(path, pushed, old) else pushed


def write(path, **fields):
    """Writes the given keys of the record of the work branch at path (a value None removes the key). Raises
    common.Usage for a key outside keys() (KEYS and the caller's own; RELEASE_KEYS too for a release path)."""
    for key in fields:
        if key not in keys_of(None):
            raise common.Usage(f'not a key of the record: {key}')
    branch = branch_of(path)
    for key in fields:
        if key not in keys_of(branch):
            raise common.Usage(f'not a key of the record: {key}')
    for key, value in fields.items():
        name = f'{section(branch)}.{key}'
        if value is None:
            common.git(path, 'config', '--local', '--unset-all', name, check=False)
            continue
        text = json.dumps(value) if key in JSON_KEYS else str(value)
        common.git(path, 'config', '--local', name, text)


def write_release(path, **fields):
    """Writes the first record of a release path (no local branch yet recorded as one): base first, so the path
    becomes a release path, then the other keys through write. Raises common.Usage for a field with no base, or a key
    outside the keys of a release path."""
    base = fields.pop('base', None)
    if not base:
        raise common.Usage('the record of a release path needs its base')
    common.git(path, 'config', '--local', f'{RELEASE_SECTION}.base', str(base))
    write(path, **fields)
