"""The record of a publication left halfway, in the repository's git folder.

A publication that goes one ref at a time, on a remote that takes no atomic push, is recorded first (save_record), so
the same command run again finishes it and any other command is refused (halfway); identity() is what a record belongs
to, record_path() the file of a remote's record, load_record() and drop_record() read and remove it, and as_before()
gives the remote as it was before that publication, so the same command computes the same publication again.

Alone:

    from publication.record import load_record, record_path
    print(record_path('/srv/acme', 'origin'))
    left = load_record('/srv/acme', 'origin')   # None when no publication of origin was left halfway
"""

import contextlib
import hashlib
import json
import os
import shlex
import sys

from .common import Refused, Usage, git
from .state import HALFWAY


def identity():
    """The command a record belongs to: its name and the options that choose what it publishes, as given."""
    args = HALFWAY['args']
    words = [args.command]
    for name in ('to', 'on', 'into', 'ref', 'upper', 'lower', 'carries'):
        value = getattr(args, name, None)
        words += [f'--{name}', value] if value is not None else []
    for word in getattr(args, 'carries_series', None) or []:
        words += ['--carries', word]
    for name in args.tag or []:
        words += ['--tag', name]
    for name in (args.branch or []) if args.command == 'fix' else []:
        words += ['--branch', name]
    words += ['--down-program', args.down_program] if getattr(args, 'down_program', None) else []
    words += ['--merge-attributes', args.merge_attributes] if getattr(args, 'merge_attributes', None) else []
    for value in args.tag_message or []:
        words += ['--tag-message', value]
    for word in getattr(args, 'order_target', None) or []:
        words += ['--order-target', word]
    words += ['--order-work', args.order_work] if getattr(args, 'order_work', None) is not None else []
    return words


def halfway(args, flow, argv):
    """Before promote, fix or down: the publication of the remote left halfway, when there is one. Another command is
    refused, naming the one that finishes it; the same command finishes it (HALFWAY['record'])."""
    HALFWAY['args'] = args
    HALFWAY['again'] = ' '.join(shlex.quote(w) for w in ['python3', '-I', sys.argv[0], *argv])
    record = load_record(args.repo, flow['remote'])
    if record is None:
        return
    if identity() != record['words']:
        raise Refused(
            f'a publication to {flow["remote"]} was left halfway ({" ".join(record["words"])}): finish it first',
            ['rerun it:', '  ' + (record.get('again') or ' '.join(record['words']))],
        )
    HALFWAY['record'] = record


def record_path(repo, remote):
    """The file of the publication of remote left halfway, in the repository's git folder."""
    common = git(repo, 'rev-parse', '--path-format=absolute', '--git-common-dir').stdout.strip()
    return os.path.join(common, 'publication-pending', hashlib.sha256(remote.encode()).hexdigest()[:16] + '.json')


def load_record(repo, remote):
    """The publication of remote left halfway, or None."""
    path = record_path(repo, remote)
    try:
        with open(path, encoding='utf-8') as handle:
            record = json.load(handle)
    except FileNotFoundError:
        return None
    except (OSError, UnicodeDecodeError, ValueError) as err:
        raise Usage(f'{path}: cannot be read as JSON: {err}; it records a publication left halfway') from err
    if not isinstance(record, dict) or not isinstance(record.get('refs'), list) or not record.get('words'):
        raise Usage(f'{path}: not the record of a publication left halfway')
    return record


def save_record(repo, remote, record):
    """Writes the record of the publication of remote, whole or not at all."""
    path = record_path(repo, remote)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    temporary = path + '.tmp'
    with open(temporary, 'w', encoding='utf-8') as handle:
        json.dump(dict(record, remote=remote), handle, indent=1, sort_keys=True)
    os.replace(temporary, path)


def drop_record(repo, remote):
    """The record removed: the publication is on the remote, or it goes by pull request."""
    with contextlib.suppress(FileNotFoundError):
        os.remove(record_path(repo, remote))
    HALFWAY['record'] = None


def as_before(record, heads, tags, objects):
    """The remote as it was before the publication of record: each of its branches at its old commit, its tags
    absent; so the same command computes the same publication again."""
    heads = dict(heads)
    tags, objects = dict(tags), dict(objects)
    for item in record['refs']:
        kind, _, name = item['ref'][len('refs/') :].partition('/')
        if kind == 'heads':
            heads[name] = item['old']
        else:
            tags.pop(name, None)
            objects.pop(name, None)
    return heads, tags, objects
