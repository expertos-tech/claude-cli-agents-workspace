"""A lock per repository, which any program can take: a folder made with mkdir, holding one owner line.

take() takes <folder>/lock (a lock held by a live process refuses; one whose process is gone is taken over, with an
attention line), release() removes it while it still holds this run's line, and holding() holds the locks of a run for
its body, released whatever ends it (SIGTERM and SIGHUP turned into Stopped); run_lock() runs any command under a lock
(publication.py lock).

Alone:

    from publication.lock import holding
    with holding([('/srv/locks/acme', '/srv/acme')], 'deploy acme', 'session-1', False):
        ...   # the body runs while it holds /srv/locks/acme/lock
"""

import contextlib
import datetime
import os
import re
import shlex
import shutil
import signal
import socket
import subprocess
import sys

from .common import Refused, Usage

LOCK_LINE = re.compile(r'^pid=(\d+) host=(\S*) session=(\S*) what=(.+) since=(\S+)$')


def lock_line(what, session):
    """The line of a lock this process takes: its pid, host, session, what it runs and since when (UTC)."""
    since = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    return f'pid={os.getpid()} host={socket.gethostname()} session={session} what={what} since={since}\n'


def read_owner(lock):
    """The owner of the lock folder lock: its raw line and its fields, or None when it has no readable line (being
    taken, or broken)."""
    try:
        with open(os.path.join(lock, 'owner'), encoding='utf-8') as handle:
            raw = handle.read()
    except (OSError, UnicodeDecodeError):
        return None
    match = LOCK_LINE.match(raw.strip())
    if not match:
        return None
    pid, host, session, what, since = match.groups()
    return {'raw': raw, 'pid': int(pid), 'host': host, 'session': session, 'what': what, 'since': since}


def alive(owner):
    """True when the owner's process may still run: on this host, a pid that exists; on another host, always, since
    it cannot be told from here."""
    if owner['host'] != socket.gethostname():
        return True
    if owner['pid'] <= 0:
        return False
    try:
        os.kill(owner['pid'], 0)
    except ProcessLookupError:
        return False
    except OSError:
        return True
    return True


def held_by(owner, place):
    """The refusal of a lock held by a live process."""
    return Refused(
        f'{owner["what"]} is running in {place} since {owner["since"]} (pid {owner["pid"]})',
        [
            f'it runs on {owner["host"]}'
            + (f', session {owner["session"]}' if owner['session'] else '')
            + ': wait for it to end, then run again'
        ],
    )


def take(folder, place, what, session, dry):
    """Takes the lock <folder>/lock for place (the repository, named in a refusal): a folder made with mkdir, atomic,
    holding the file owner with the lock line. Held by a live process: refused. Held by a process that is gone: moved
    aside atomically, removed, taken, with an attention line on stderr. A dry run only checks it and takes nothing.
    Returns the (lock, line) taken, or None."""
    lock = os.path.join(folder, 'lock')
    if not os.path.isdir(folder):
        raise Usage(f'--lock {folder}: not a folder')
    for _ in range(5):
        if dry:
            if not os.path.isdir(lock):
                return None
        else:
            try:
                os.mkdir(lock)
            except FileExistsError:
                pass
            except OSError as err:
                raise Usage(f'--lock {folder}: cannot make {lock}: {err}') from err
            else:
                line = lock_line(what, session)
                with open(os.path.join(lock, 'owner'), 'w', encoding='utf-8') as handle:
                    handle.write(line)
                return lock, line
        owner = read_owner(lock)
        if owner is None:
            raise Refused(
                f'the lock {lock} is held and has no owner line: a run is taking it, or one stopped while taking it',
                [f'when no run is going, remove it: rm -r {shlex.quote(lock)}'],
            )
        if alive(owner):
            raise held_by(owner, place)
        gone = (
            f'attention: the lock of {place} was held by {owner["what"]} since {owner["since"]} (pid '
            f'{owner["pid"]}), a process that is gone'
        )
        if dry:
            print(f'{gone}: a run would take it over', file=sys.stderr)
            return None
        aside = f'{lock}.gone.{os.getpid()}'
        try:
            os.rename(lock, aside)
        except OSError:
            continue
        if (read_owner(aside) or {}).get('raw') != owner['raw']:
            with contextlib.suppress(OSError):
                os.rename(aside, lock)
            continue
        shutil.rmtree(aside, ignore_errors=True)
        print(f'{gone}: taken over', file=sys.stderr)
    raise Refused(f'the lock {lock} kept changing while it was taken: run again')


def release(held):
    """Removes each lock taken, last first, only while it still holds this run's own line."""
    for lock, line in reversed(held):
        owner = read_owner(lock)
        if owner and owner['raw'] == line:
            with contextlib.suppress(OSError):
                os.remove(os.path.join(lock, 'owner'))
                os.rmdir(lock)


class Stopped(Exception):
    """A signal that stops the run while it holds a lock: exit 1, the lock released on the way out."""


def stop(signum, _frame):
    """Turns SIGTERM and SIGHUP into Stopped, so the locks are released whatever ends the run."""
    raise Stopped(f'stopped by {signal.Signals(signum).name}')


@contextlib.contextmanager
def holding(locks, what, session, dry):
    """Holds a lock per repository for the body: locks, a list of (folder, place) pairs, all taken before anything
    moves, in their order; a lock refused releases those taken. Every lock is released at the end, whatever the exit.
    Any command that runs over one repository or several takes its locks through here."""
    held, saved = [], {}
    try:
        for name in ('SIGTERM', 'SIGHUP'):
            number = getattr(signal, name, None)
            if number is not None:
                saved[number] = signal.signal(number, stop)
        seen = set()
        for folder, place in locks:
            if folder in seen:
                continue
            seen.add(folder)
            got = take(folder, place, what, session, dry)
            if got:
                held.append(got)
        yield
    finally:
        release(held)
        for number, handler in saved.items():
            signal.signal(number, handler)


def locks_of(args):
    """The locks a run of args takes: one (folder, repository) pair per repository; adopt, over several, gives one
    per repository the same way."""
    return [(args.lock, args.repo)] if args.lock else []


def what_of(args):
    """What a run of args is, as the lock line and a refusal name it."""
    target = {
        'promote': args.to,
        'fix': args.on,
        'down': args.into,
        'prove': args.commit,
        'adopt': (args.branch or [None])[0],
        'regularize': args.lower,
    }.get(args.command)
    return f'publication {args.command}' + (f' {target}' if target else '')


def run_lock(args):
    """Runs the command under the lock of the folder; its exit code, or 1 when the lock is held."""
    if args.dry_run:
        with holding([(args.folder, args.folder)], args.what, args.session, True):
            print('dry run: would run under the lock of ' + args.folder + ': ' + shlex.join(args.argv))
        return 0
    with holding([(args.folder, args.folder)], args.what, args.session, False):
        try:
            return subprocess.run(args.argv, check=False).returncode
        except OSError as err:
            raise Usage(f'lock: {args.argv[0]} cannot run: {err}') from err
