#!/usr/bin/env python3
"""fix_record: the record of a fix with no path, the way down an adoption of qa leaves pending (G-125): a file
<locks>/.fixes/<work> of one line "<repository, its path from the root><TAB>fix-<target>/adoption<TAB><target>", the
format the command of today writes, so a record made by either is read by both. The work is <yyyy-mm-dd>-adopt-<slug>
(UTC), its slug the repository's key in kebab case, then -2, -3... when that name is taken; an earlier adoption's record
of the same repository is reused, never written twice. What makes it a published fix (its commit and tag, the pushed
step of its log) is release.py's.

Usage:
  fix_record.py <locks folder> read <work>                        the record: path, branch and target, one per line;
                                                                  exit 1 when there is none
  fix_record.py <locks folder> record <path> <key> <target>       the work of the repository's record, written when it
                                                                  has none (<key>: its key, the slug; <target>: main or
                                                                  qa); prints <work> <branch> <target>
Exit: 0 done; 1 no record, a record with no target or one that cannot be written; 2 a usage error.
Example: fix_record.py /srv/ws/.work/merges record projects/billing-api billing-api qa
"""

import datetime
import os
import re
import sys

FOLDER = '.fixes'
BRANCHES = ('fix-main/adoption', 'fix-qa/adoption')
TARGETS = ('main', 'qa')


class Refused(Exception):
    """A record that is not there, names no target or cannot be written: exit 1."""


def folder(locks):
    """The folder of the records: <locks>/.fixes."""
    return os.path.join(locks, FOLDER)


def read(locks, work):
    """The record of a work: (path, branch, target), or None when there is none (or it holds no line)."""
    try:
        with open(os.path.join(folder(locks), work), encoding='utf-8') as handle:
            lines = [line.rstrip('\n') for line in handle if line.strip()]
    except (OSError, UnicodeDecodeError):
        return None
    fields = (lines[0].split('\t') + ['', '', ''])[:3] if lines else None
    return tuple(fields) if fields and fields[0] else None


def of_repository(locks, path, label=None):
    """The record of an earlier adoption of the repository at path: (work, branch, target), or None. Raises Refused for
    one that names no target (main or qa). label: how the folder of the records is named in a message."""
    try:
        names = sorted(os.listdir(folder(locks)))
    except OSError:
        return None
    for work in names:
        found = read(locks, work)
        if found and found[0] == path and found[1] in BRANCHES:
            if found[2] not in TARGETS:
                where = label or folder(locks)
                raise Refused(f'the record {where}/{work} names no target (main or qa): tell the human')
            return work, found[1], found[2]
    return None


def slug(key):
    """The slug of a work of a repository's key: lower case, every run of other characters one dash (repo when none)."""
    return re.sub(r'[^a-z0-9]+', '-', key.lower()).strip('-') or 'repo'


def new_work(locks, key, date=None):
    """A free work name for the adoption of a repository: <date>-adopt-<slug>, then -2, -3..."""
    day = date or datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d')
    work, number = f'{day}-adopt-{slug(key)}', 2
    while os.path.lexists(os.path.join(folder(locks), work)):
        work, number = f'{day}-adopt-{slug(key)}-{number}', number + 1
    return work


def record(locks, path, key, target, date=None, label=None):
    """The work of the record of the adoption of the repository at path (its key, the slug): the earlier one, else one
    written now with fix-<target>/adoption. Returns (work, branch, target); raises Refused when it cannot be written.
    label: how the folder of the records is named in a message."""
    label = label or folder(locks)
    found = of_repository(locks, path, label)
    if found:
        return found
    if target not in TARGETS:
        raise Refused(f'the way down of an adoption goes from main or qa, not {target}')
    work, branch = new_work(locks, key, date), f'fix-{target}/adoption'
    try:
        os.makedirs(folder(locks), exist_ok=True)
    except OSError as error:
        raise Refused(f'could not create {label}') from error
    try:
        with open(os.path.join(folder(locks), work), 'x', encoding='utf-8') as handle:
            handle.write(f'{path}\t{branch}\t{target}\n')
    except OSError as error:
        raise Refused(f'could not write {label}/{work}') from error
    return work, branch, target


def main(argv):
    """Runs one command; returns the exit code."""
    if argv[:1] in (['--help'], ['-h']):
        print(__doc__, end='')
        return 0
    try:
        if len(argv) == 3 and argv[1] == 'read':
            found = read(argv[0], argv[2])
            if not found:
                raise Refused(f'no record of {argv[2]}')
            print('\n'.join(found))
        elif len(argv) == 5 and argv[1] == 'record':
            print(' '.join(record(argv[0], argv[2], argv[3], argv[4])))
        else:
            print('usage: fix_record.py <locks folder> read <work> | record <path> <key> <target> (--help)',
                  file=sys.stderr)  # fmt: skip
            return 2
    except Refused as error:
        print(f'error: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
