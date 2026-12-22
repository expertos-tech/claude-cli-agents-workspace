#!/usr/bin/env python3
"""run-record: the execution record of a path. It runs each command given in the path, its output and exit code
passed through, records the command with its result under a root, and marks the path as recorded.

Usage:
  run-record.py init --root <root> --clone <path> [--base <base>] [--dry-run]
  run-record.py run --root <root> --clone <path> [--script <s>] [--level <n>] [--class <k>] [--dry-run] -- <command...>
  run-record.py --help

Commands:
  init  marks the path as recorded: writes <path>/.work-branch-hash ("base: <base>" and "record: <file name>"), keeps
        it out of git (the path's info/exclude, when the path is in a git repository and nothing ignores it yet), and
        starts its record with the base. Run again, it writes the marker and the base again and keeps the steps.
  run   runs the command in the path, its output and exit code passed through, then appends one step to the record
        of the path: the command, its exit code, the --level (an integer), --class and --script given (null when not),
        and the commit and the dirty state of the path before it ran (null outside git). The path needs no init.

Where the record is: <root>/run-record/<the path's folder name>-<12 hex of the sha256 of its real path>.json, a JSON
object {"base", "clone", "steps"}, keys sorted; one record per path, its steps in the order they ran, appended under
a lock so runs at the same time all land. No clock and no environment in it: the same runs give the same record.

Options:
  --root <root>    the folder that holds the records: an existing folder
  --clone <path>   the path the command runs in and that is recorded: an existing folder
  --base <base>    init: the base of the path, kept in the marker and the record (empty when not given)
  --script <s>     run: the script the step runs, as the caller names it
  --level <n>      run: the level of the step, an integer
  --class <k>      run: the class of the step
  --dry-run        writes nothing and runs nothing: prints what it would do

Exit codes:
  init  0 done; 2 a usage error or a file that cannot be written
  run   the command's own exit code, passed through (126 it cannot be executed, 127 not found, 128+N killed by
        signal N); 2 a usage error, or the command passed but its step could not be recorded

Examples:
  run-record.py init --root ~/acme --clone ~/acme/.work/clones/billing-api --base developer
  run-record.py run --root ~/acme --clone ~/acme/.work/clones/billing-api --level 1 -- bash tests/test-api.sh
  run-record.py run --root ~/acme --clone ~/acme/.work/clones/billing-api --dry-run -- make test
"""

import errno
import fcntl
import hashlib
import json
import os
import subprocess
import sys

MARKER = '.work-branch-hash'
FOLDER = 'run-record'
VALUED = {
    'init': ('--root', '--clone', '--base'),
    'run': ('--root', '--clone', '--script', '--level', '--class'),
}


class Usage(Exception):
    """A usage error: exit 2 with the message."""


class NotARecord(Exception):
    """A record file that holds no record."""


def parse(command, args):
    """{option: value} of the options before --, whether --dry-run was given, and the command after --."""
    found, dry, rest = {}, False, list(args)
    while rest and rest[0] != '--':
        name = rest.pop(0)
        if name == '--dry-run':
            dry = True
            continue
        if name not in VALUED[command]:
            raise Usage(f'{command} takes no {name}')
        if not rest or rest[0] == '--':
            raise Usage(f'{name} needs a value')
        if name in found:
            raise Usage(f'{name} given twice')
        found[name] = rest.pop(0)
    rest = rest[1:]
    if command == 'init' and rest:
        raise Usage('init takes no command')
    if command == 'run' and not rest:
        raise Usage('run needs a command after --')
    for name in ('--root', '--clone'):
        if name not in found:
            raise Usage(f'{command} needs {name}')
        if not os.path.isdir(found[name]):
            raise Usage(f'{name}: no such folder: {found[name]}')
    if '--level' in found:
        try:
            found['--level'] = int(found['--level'])
        except ValueError:
            raise Usage(f'--level must be an integer: {found["--level"]}') from None
    return found, dry, rest


def real(path):
    """The real path of a folder: links resolved, no trailing separator."""
    return os.path.realpath(path)


def record_name(clone):
    """The file name of the record of a path: its folder name and 12 hex of the sha256 of its real path."""
    path = real(clone)
    digest = hashlib.sha256(path.encode('utf-8', 'surrogateescape')).hexdigest()[:12]
    return f'{os.path.basename(path) or "root"}-{digest}.json'


def record_file(root, clone):
    """The record of a path under root."""
    return os.path.join(real(root), FOLDER, record_name(clone))


def git(path, *args):
    """git -C path args: its stdout stripped, or None when git fails or is missing."""
    try:
        done = subprocess.run(['git', '-C', path, *args], capture_output=True, text=True, check=False)
    except OSError:
        return None
    return done.stdout.strip() if done.returncode == 0 else None


def state(clone):
    """(commit, dirty) of the path before a command: HEAD's sha and whether git sees a change; None outside git or
    with no commit."""
    if git(clone, 'rev-parse', '--is-inside-work-tree') != 'true':
        return None, None
    commit = git(clone, 'rev-parse', '--verify', '-q', 'HEAD')
    status = git(clone, 'status', '--porcelain', '--untracked-files=normal')
    return commit or None, (bool(status) if status is not None else None)


def exclude_marker(clone):
    """Keeps the marker out of git: appends it, anchored to the path, to the info/exclude of the repository the
    path is in, when nothing ignores it yet. Returns the file written, or None."""
    if git(clone, 'rev-parse', '--is-inside-work-tree') != 'true':
        return None
    done = subprocess.run(['git', '-C', clone, 'check-ignore', '-q', MARKER], capture_output=True, check=False)
    if done.returncode == 0:
        return None
    exclude, prefix = git(clone, 'rev-parse', '--git-path', 'info/exclude'), git(clone, 'rev-parse', '--show-prefix')
    if not exclude or prefix is None:
        return None
    exclude = os.path.join(clone, exclude)
    os.makedirs(os.path.dirname(exclude), exist_ok=True)
    text = ''
    if os.path.isfile(exclude):
        with open(exclude, encoding='utf-8') as handle:
            text = handle.read()
    with open(exclude, 'a', encoding='utf-8') as handle:
        handle.write(('' if not text or text.endswith('\n') else '\n') + f'/{prefix}{MARKER}\n')
    return exclude


def update(file, clone, change):
    """Reads the record file under an exclusive lock (a new one when missing), applies change to it and writes it
    back, keys sorted."""
    os.makedirs(os.path.dirname(file), exist_ok=True)
    descriptor = os.open(file, os.O_RDWR | os.O_CREAT, 0o644)
    with os.fdopen(descriptor, 'r+', encoding='utf-8') as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        text = handle.read()
        data = json.loads(text) if text.strip() else {}
        if not isinstance(data, dict) or not isinstance(data.get('steps', []), list):
            raise NotARecord(f'not a record: {file}')
        data.setdefault('base', None)
        data.setdefault('steps', [])
        data['clone'] = real(clone)
        change(data)
        handle.seek(0)
        handle.truncate()
        handle.write(json.dumps(data, indent=2, sort_keys=True) + '\n')
        handle.flush()
        os.fsync(handle.fileno())


def init(found, dry):
    """Marks the path as recorded and starts its record; returns the exit code."""
    clone, base = found['--clone'], found.get('--base', '')
    file, marker = record_file(found['--root'], clone), os.path.join(real(clone), MARKER)
    text = f'base: {base}\nrecord: {os.path.basename(file)}\n'
    if dry:
        print(f'would write {marker}:')
        print(''.join(f'  {line}\n' for line in text.splitlines()), end='')
        print(f'would keep {MARKER} out of git in {real(clone)}, when it is in a git repository')
        print(f'would start the record {file} with base {base!r}')
        return 0
    try:
        with open(marker, 'w', encoding='utf-8') as handle:
            handle.write(text)
        exclude_marker(clone)
        update(file, clone, lambda data: data.update(base=base))
    except (OSError, ValueError, NotARecord) as error:
        print(f'error: {error}', file=sys.stderr)
        return 2
    return 0


def execute(command, cwd):
    """Runs the command in cwd, its output and input passed through; returns its exit code as a shell gives it."""
    try:
        code = subprocess.run(command, cwd=cwd, check=False).returncode
    except OSError as error:
        print(f'error: cannot run {command[0]}: {error.strerror}', file=sys.stderr)
        return 127 if error.errno == errno.ENOENT else 126
    return 128 - code if code < 0 else code


def run(found, dry, command):
    """Runs the command in the path and appends its step to the record; returns the command's exit code."""
    clone = real(found['--clone'])
    file = record_file(found['--root'], clone)
    if dry:
        print(f'would run in {clone}: {json.dumps(command)}')
        print(f'would append its step to {file}')
        return 0
    commit, dirty = state(clone)
    code = execute(command, clone)
    step = {
        'class': found.get('--class'),
        'command': command,
        'commit': commit,
        'dirty': dirty,
        'exit_code': code,
        'level': found.get('--level'),
        'script': found.get('--script'),
    }
    try:
        update(file, clone, lambda data: data['steps'].append(step))
    except (OSError, ValueError, NotARecord) as error:
        print(f'error: the step was not recorded: {error}', file=sys.stderr)
        return code or 2
    return code


def main(argv):
    """Runs init or run; returns the exit code."""
    if argv[:1] in (['--help'], ['-h']):
        print(__doc__.strip())
        return 0
    if not argv or argv[0] not in VALUED:
        print('usage: run-record.py init|run --root <root> --clone <path> ... (--help)', file=sys.stderr)
        return 2
    try:
        if '--help' in argv[1 : argv.index('--') if '--' in argv else len(argv)]:
            print(__doc__.strip())
            return 0
        found, dry, command = parse(argv[0], argv[1:])
    except Usage as error:
        print(f'error: {error}', file=sys.stderr)
        return 2
    if argv[0] == 'init':
        return init(found, dry)
    return run(found, dry, command)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
