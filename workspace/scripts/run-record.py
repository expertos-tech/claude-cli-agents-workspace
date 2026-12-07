"""The execution record of a work branch: the identity of the branch, and each command run for it with its log, its
result and the commit it ran on, so a result is read from the record and never produced by running again.

Usage: python3 -I -B scripts/run-record.py init --root <root> --clone <clone> [--base <branch>]
       python3 -I -B scripts/run-record.py run --root <root> --clone <clone> [--script <name>] [--step <name>]
                                               -- <command>...
       python3 -I -B scripts/run-record.py show --root <root> --clone <clone> [--json]
       python3 -I -B scripts/run-record.py last --root <root> --clone <clone> --step <name>
       python3 -I -B scripts/run-record.py --help

<root> is the main root, the folder that keeps the records of every work branch under .work/ (a workspace, or a
maintenance repository); <clone> is the work clone, a git work tree. Both must be existing folders.

The identity is <clone>/.work-branch-hash, written once and never committed:
  line 1         the id: the first 12 hex digits of the SHA-256 of "<branch>\\n<start commit>"
  branch: ...    the branch checked out when init ran (HEAD when detached)
  base: ...      the branch it enters, as --base gave it (empty when not given)
  start: ...     the commit the branch started from: its merge base with origin/<base> (or the local <base>), else
                 the commit HEAD pointed at
  created: ...   when init ran, local time with its UTC offset
The record is <root>/.work/logs/<id>/request-steps.json, written by this script:
  {"id", "branch", "base", "start", "created", "steps": [{"n", "script", "step", "command", "cwd", "start", "end",
   "duration", "exit_code", "result", "log", "commit", "dirty", "end_commit", "end_dirty", "session"}, ...]}
n counts the steps of the record from 1; command is the list of its words; start and end are local times with their
UTC offset, duration is in seconds; result is running until the command ends, then pass (exit code 0) or fail; log
is the path of the step's log under <root>; commit is the commit HEAD pointed at and dirty whether the tree had
uncommitted changes, both as the command started, and end_commit and end_dirty the same as it ended (null until
then), so a reader tells a result of one commit from one of a tree that moved while it ran; each is null where git
cannot tell; session is CLAUDE_CODE_SESSION_ID, present only when that variable is set. A step whose process was
killed before it could write its end stays running, its end_commit and end_dirty null.

init --root <root> --clone <clone> [--base <branch>]
        Writes the identity, keeps it out of git with a line in the clone's .git/info/exclude (the project's tracked
        .gitignore is never edited; nothing is added when git ignores the file already), creates
        <root>/.work/logs/<id>/ and, when <root> is a git work tree that does not ignore .work/, adds /.work/ to its
        .git/info/exclude. A clone that has an identity keeps it: the same id, whatever was committed since. Prints
        id: <id>.
run --root <root> --clone <clone> [--script <name>] [--step <name>] -- <command>...
        Runs the command with the clone as its working folder and no shell, its standard input untouched, and copies
        its output as it comes to the terminal (stdout to stdout, stderr to stderr) and to
        <root>/.work/logs/<id>/<script>/<nnn>-<step>.log, then records the step. The command writes to pipes, never
        to a terminal; when stdout and stderr of this script are one file (a terminal, 2>&1), its lines keep the
        exact order it wrote them in, otherwise the order between the two streams is the order they arrive in. A
        clone with no identity gets one first (as init with no --base). <script> defaults to the command's first
        word; <step> to a short name taken from the command: the script file an interpreter runs, without its
        extension (bash tests/check.sh: check; python3 -m unittest: unittest; sh -c ...: sh), the subcommand of git,
        else the first word. In both names, a character that is not a letter, a digit, a dot, a dash or an
        underscore becomes a dash. Output still held by a process the command left in the background is copied for
        2 seconds after the command ends.
show --root <root> --clone <clone> [--json]
        Prints a short table of the steps (a * after the commit: uncommitted changes), or steps: none; --json prints
        the record as it is ({} when there is none).
last --root <root> --clone <clone> --step <name>
        Prints the last finished record of that step as JSON; exit 1 when there is none.

Writes only the identity, the two exclude lines, and the files under <root>/.work/logs/<id>/. The record is
rewritten whole, under a lock, into a new file that replaces the old one, so several processes may write at once
and a reader never sees half a record.
Exit codes: run: the command's own (127 the command was not found, 126 it could not be run, 128+N it was killed by
signal N); a record that cannot be read or written never changes it and never stops the command: it runs, with one
line on stderr. Otherwise 0 ok; 1 failed (the identity or the record cannot be read or written, or is not of the
shape above; last: no finished record of the step); 2 usage error.
Example: python3 -I -B scripts/run-record.py init --root . --clone .work/clones/2026-12-02-billing/billing-api \\
             --base developer
         python3 -I -B scripts/run-record.py run --root . --clone .work/clones/2026-12-02-billing/billing-api \\
             --script bash --step unit -- bash scripts/test.sh --unit
         python3 -I -B scripts/run-record.py last --root . --clone .work/clones/2026-12-02-billing/billing-api \\
             --step unit
"""

import argparse
import contextlib
import fcntl
import hashlib
import json
import os
import re
import signal
import subprocess
import sys
import threading
import time
from datetime import datetime

EXIT_OK, EXIT_FAILED, EXIT_USAGE = 0, 1, 2
EXIT_NOT_RUNNABLE, EXIT_NOT_FOUND = 126, 127
IDENTITY_FILE = '.work-branch-hash'
WORK_DIR = '.work'
RECORD_FILE = 'request-steps.json'
LOCK_FILE = '.request-steps.lock'
ID_LENGTH = 12
ID_RE = re.compile(r'^[0-9a-f]{12}$')
BASE_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._/-]*$')
NAME_MAX = 60
IDENTITY_KEYS = ('branch', 'base', 'start', 'created')
INTERPRETERS = ('bash', 'sh', 'zsh', 'python3', 'python', 'node')
RUNNING, PASS, FAIL = 'running', 'pass', 'fail'
GRACE_SECONDS = 2
CHUNK = 65536
GIT_ENV_DROPPED = ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_PREFIX')
COLUMNS = ('n', 'script', 'step', 'result', 'exit', 'seconds', 'commit', 'start')
RIGHT = ('n', 'exit', 'seconds')


class Refused(Exception):
    """A usage error: exit 2."""


class Failed(Exception):
    """The identity or the record cannot be read, written or parsed: exit 1."""


class Parser(argparse.ArgumentParser):
    """An argument parser whose errors are Refused, so main prints them in the script's form."""

    def error(self, message):
        """Raises Refused with the message."""
        raise Refused(message)


def now():
    """The current local time with its UTC offset, to the second."""
    return datetime.now().astimezone().isoformat(timespec='seconds')


def safe_name(text, fallback='step'):
    """The text as one folder or file name: every other character than a letter, a digit, a dot, a dash or an
    underscore as a dash, no dot or dash at its ends, at most NAME_MAX characters; the fallback when nothing is left."""
    name = re.sub(r'-{2,}', '-', re.sub(r'[^A-Za-z0-9._-]', '-', text)).strip('.-')[:NAME_MAX].strip('.-')
    return name or fallback


def stem(path):
    """The base name of a path without its last extension."""
    name = os.path.basename(path.rstrip('/'))
    return os.path.splitext(name)[0] or name


def derive_script(command):
    """The script name of a command: its first word, as a name."""
    return safe_name(os.path.basename(command[0]), 'command')


def derive_step(command):
    """The step name of a command: the file an interpreter runs, without its extension (the module of -m; the
    interpreter itself for -c), the subcommand of git, else the first word."""
    program = os.path.basename(command[0])
    rest = command[1:]
    if program in INTERPRETERS:
        for index, arg in enumerate(rest):
            if arg == '-m' and program.startswith('python') and index + 1 < len(rest):
                return safe_name(rest[index + 1])
            if arg == '-c':
                break
            if not arg.startswith('-'):
                return safe_name(stem(arg))
    elif program == 'git':
        for arg in rest:
            if not arg.startswith('-'):
                return safe_name(arg)
    return safe_name(stem(program))


def exit_code_of(returncode):
    """The exit code of a finished process, as a shell gives it: 128+N when signal N killed it."""
    return 128 - returncode if returncode < 0 else returncode


def git(folder, *args):
    """Runs a read-only git command in a folder: (exit code, stdout stripped); (None, '') when git cannot run."""
    env = {k: v for k, v in os.environ.items() if k not in GIT_ENV_DROPPED}
    env['GIT_OPTIONAL_LOCKS'] = '0'
    try:
        done = subprocess.run(
            ['git', '-C', folder, *args],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,
            env=env,
            check=False,
        )
    except OSError:
        return None, ''
    return done.returncode, done.stdout.decode('utf-8', 'replace').strip()


def git_state(clone):
    """The commit HEAD points at and whether the tree has uncommitted changes (untracked files count); None for what
    git cannot tell."""
    code, head = git(clone, 'rev-parse', '--verify', '--quiet', 'HEAD')
    commit = head if code == 0 and head else None
    code, changes = git(clone, 'status', '--porcelain')
    return commit, (bool(changes) if code == 0 else None)


def folders(args):
    """The absolute <root> and <clone> of the command line; refused when one is not an existing folder."""
    found = []
    for option, value in (('--root', args.root), ('--clone', args.clone)):
        if not value or not os.path.isdir(value):
            raise Refused(f'{option} needs an existing folder, got {value!r}')
        found.append(os.path.abspath(value))
    return found[0], found[1]


def logs_dir(root, ident):
    """The folder of the record of an identity: <root>/.work/logs/<id>."""
    return os.path.join(root, WORK_DIR, 'logs', ident['id'])


def parse_identity(text, path):
    """The identity an identity file holds: {"id", "branch", "base", "start", "created"}; Failed when line 1 is no
    id."""
    lines = text.splitlines()
    if not lines or not ID_RE.match(lines[0].strip()):
        raise Failed(f'{path}: not an identity (line 1 is no id): delete it to give the clone a new one')
    ident = {'id': lines[0].strip(), **{key: '' for key in IDENTITY_KEYS}}
    for line in lines[1:]:
        key, colon, value = line.partition(':')
        if colon and key.strip() in IDENTITY_KEYS:
            ident[key.strip()] = value.strip()
    return ident


def read_identity(clone):
    """The identity of a clone, or None when it has none; Failed when its file cannot be read or is no identity."""
    path = os.path.join(clone, IDENTITY_FILE)
    try:
        descriptor = os.open(path, os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0))
        with open(descriptor, encoding='utf-8') as handle:
            return parse_identity(handle.read(), path)
    except FileNotFoundError:
        return None
    except (OSError, UnicodeDecodeError) as error:
        raise Failed(f'cannot read {path}: {error}') from error


def new_identity(clone, base):
    """The identity of the branch a clone has checked out: its id from the branch name and the commit it started
    from. Failed when the clone is no git work tree with a commit."""
    code, head = git(clone, 'rev-parse', '--verify', '--quiet', 'HEAD')
    if code != 0 or not head:
        raise Failed(f'{clone} is not a git work tree with a commit')
    code, branch = git(clone, 'symbolic-ref', '--quiet', '--short', 'HEAD')
    branch = branch if code == 0 and branch else 'HEAD'
    start = head
    if base:
        for ref in (f'refs/remotes/origin/{base}', f'refs/heads/{base}'):
            code, merge_base = git(clone, 'merge-base', 'HEAD', ref)
            if code == 0 and merge_base:
                start = merge_base
                break
    digest = hashlib.sha256(f'{branch}\n{start}'.encode()).hexdigest()
    return {'id': digest[:ID_LENGTH], 'branch': branch, 'base': base, 'start': start, 'created': now()}


def write_identity(clone, ident):
    """Writes the identity file of a clone unless it has one, whole or not at all; returns the identity the clone
    has, another process's when it wrote first."""
    path = os.path.join(clone, IDENTITY_FILE)
    text = ident['id'] + '\n' + ''.join(f'{key}: {ident[key]}\n' for key in IDENTITY_KEYS)
    temp = f'{path}.{os.getpid()}.tmp'
    try:
        with open(temp, 'w', encoding='utf-8') as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        try:
            os.link(temp, path)
        except FileExistsError:
            return read_identity(clone)
        finally:
            os.unlink(temp)
    except OSError as error:
        raise Failed(f'cannot write {path}: {error}') from error
    return ident


def keep_out_of_git(folder, probe, pattern):
    """Adds the pattern to .git/info/exclude of the repository of a folder, unless git ignores the probe path
    already or the folder is no git work tree. Never touches a tracked file."""
    code, _ = git(folder, 'check-ignore', '--quiet', '--', probe)
    if code != 1:
        return
    code, exclude = git(folder, 'rev-parse', '--git-path', 'info/exclude')
    if code != 0 or not exclude:
        return
    path = os.path.join(folder, exclude)
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'a+', encoding='utf-8') as handle:
            fcntl.flock(handle, fcntl.LOCK_EX)
            handle.seek(0)
            text = handle.read()
            if pattern not in text.splitlines():
                handle.write(('' if not text or text.endswith('\n') else '\n') + pattern + '\n')
    except (OSError, UnicodeDecodeError) as error:
        raise Failed(f'cannot write {path}: {error}') from error


def ensure_identity(root, clone, base=''):
    """The identity of a clone, written first when it has none, kept out of git, with its folder under
    <root>/.work/logs/ and .work/ out of the git of the root."""
    ident = read_identity(clone)
    if ident is None:
        ident = write_identity(clone, new_identity(clone, base))
    keep_out_of_git(clone, IDENTITY_FILE, '/' + IDENTITY_FILE)
    try:
        os.makedirs(logs_dir(root, ident), exist_ok=True)
    except OSError as error:
        raise Failed(f'cannot create {logs_dir(root, ident)}: {error}') from error
    keep_out_of_git(root, f'{WORK_DIR}/logs', f'/{WORK_DIR}/')
    return ident


def empty_record(ident):
    """The record of an identity with no step."""
    return {'id': ident['id'], **{key: ident[key] for key in IDENTITY_KEYS}, 'steps': []}


def load_record(path, ident):
    """The record of a file, an empty one of the identity when the file does not exist; Failed when it cannot be
    read or is not a record."""
    try:
        with open(path, encoding='utf-8') as handle:
            data = json.load(handle)
    except FileNotFoundError:
        return empty_record(ident)
    except (OSError, ValueError) as error:
        raise Failed(f'cannot read {path}: {error}') from error
    steps = data.get('steps') if isinstance(data, dict) else None
    if not isinstance(steps, list) or not all(isinstance(s, dict) and isinstance(s.get('n'), int) for s in steps):
        raise Failed(f'{path}: not a record: expected {{"id": ..., "steps": [{{"n": ...}}, ...]}}')
    return data


def update_record(folder, ident, change):
    """Changes the record of a folder under its lock: change(record) alters it and its result is returned; the record
    is written whole to a new file that then replaces the old one."""
    path = os.path.join(folder, RECORD_FILE)
    temp = f'{path}.{os.getpid()}.tmp'
    try:
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, LOCK_FILE), 'a', encoding='utf-8') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            record = load_record(path, ident)
            result = change(record)
            try:
                with open(temp, 'w', encoding='utf-8') as handle:
                    handle.write(json.dumps(record, indent=2, ensure_ascii=False) + '\n')
                    handle.flush()
                    os.fsync(handle.fileno())
                os.replace(temp, path)
            finally:
                with contextlib.suppress(FileNotFoundError):
                    os.unlink(temp)
            return result
    except OSError as error:
        raise Failed(f'cannot write {path}: {error}') from error


def begin_step(root, clone, ident, script, step, command):
    """Records a step as running, with the next number of the record; returns (n, the path of its log)."""
    folder = logs_dir(root, ident)
    commit, dirty = git_state(clone)

    def change(record):
        """Appends the step and creates the folder of its log."""
        number = max((s['n'] for s in record['steps']), default=0) + 1
        log = os.path.join(folder, script, f'{number:03d}-{step}.log')
        os.makedirs(os.path.dirname(log), exist_ok=True)
        entry = {
            'n': number,
            'script': script,
            'step': step,
            'command': list(command),
            'cwd': clone,
            'start': now(),
            'end': None,
            'duration': None,
            'exit_code': None,
            'result': RUNNING,
            'log': os.path.relpath(log, root),
            'commit': commit,
            'dirty': dirty,
            'end_commit': None,
            'end_dirty': None,
        }
        session = os.environ.get('CLAUDE_CODE_SESSION_ID')
        if session:
            entry['session'] = session
        record['steps'].append(entry)
        return number, log

    return update_record(folder, ident, change)


def end_step(root, clone, ident, number, code, seconds):
    """Records the end of a step: its end, duration, exit code and result, and the commit and the state of the tree
    of the clone as the command ended."""
    end_commit, end_dirty = git_state(clone)

    def change(record):
        """Fills the step of that number."""
        for entry in record['steps']:
            if entry['n'] == number:
                entry.update(end=now(), duration=round(seconds, 3), exit_code=code, result=PASS if code == 0 else FAIL)
                entry.update(end_commit=end_commit, end_dirty=end_dirty)

    update_record(logs_dir(root, ident), ident, change)


def emit(stream, chunk):
    """Writes bytes to a terminal stream at once; a stream that is closed or cannot be written is given up."""
    try:
        raw = getattr(stream, 'buffer', None)
        if raw is not None:
            raw.write(chunk)
        else:
            stream.write(chunk.decode('utf-8', 'replace'))
        stream.flush()
    except (OSError, ValueError):
        return False
    return True


def pump(source, stream, log, lock):
    """Copies a pipe of the command, as it comes, to a terminal stream and to the log."""
    alive = True
    while True:
        try:
            chunk = os.read(source.fileno(), CHUNK)
        except (OSError, ValueError):
            break
        if not chunk:
            break
        if alive:
            alive = emit(stream, chunk)
        with lock:
            try:
                log.write(chunk)
                log.flush()
            except (OSError, ValueError):
                pass


def start_failure(command, error):
    """The message and the exit code of a command that could not be started."""
    code = EXIT_NOT_FOUND if isinstance(error, FileNotFoundError) else EXIT_NOT_RUNNABLE
    reason = 'not found' if code == EXIT_NOT_FOUND else (error.strerror or str(error))
    return f'run-record.py: {command[0]}: {reason}\n'.encode(), code


class Forwarding:
    """While the command runs, a TERM or HUP sent to this process goes to the command, one that came before the
    command started included, and an INT is left to the command (the terminal sends it to both), so the end of the
    step is still recorded. Only in the main thread; elsewhere it does nothing."""

    def __init__(self):
        """No command yet, no signal waiting."""
        self.process = None
        self.waiting = []
        self.previous = {}

    def forward(self, number, _frame):
        """Sends the signal on to the command, or keeps it until there is one."""
        if self.process is None:
            self.waiting.append(number)
            return
        with contextlib.suppress(OSError):
            self.process.send_signal(number)

    def attach(self, process):
        """Names the command, and sends it the signals that came before it started."""
        self.process = process
        while self.waiting:
            self.forward(self.waiting.pop(0), None)

    def __enter__(self):
        """Takes the signals."""
        if threading.current_thread() is threading.main_thread():
            for number in (signal.SIGTERM, signal.SIGHUP):
                self.previous[number] = signal.signal(number, self.forward)
            if signal.getsignal(signal.SIGINT) is not signal.SIG_IGN:
                self.previous[signal.SIGINT] = signal.signal(signal.SIGINT, lambda _number, _frame: None)
        return self

    def __exit__(self, *_error):
        """Gives the signals back."""
        for number, handler in self.previous.items():
            signal.signal(number, handler)
        return False


def same_file(first, second):
    """True when two streams are one open file (a terminal, or 2>&1 into one pipe or file): the command then writes
    both to one pipe, so the order of its lines is exactly the one it wrote them in."""
    try:
        a, b = os.fstat(first.fileno()), os.fstat(second.fileno())
    except (OSError, ValueError, AttributeError):
        return False
    return (a.st_dev, a.st_ino) == (b.st_dev, b.st_ino)


def child_env(clone):
    """The environment of the command: this process's, with PWD the clone."""
    return {**os.environ, 'PWD': clone}


def start(command, clone, forwarding, **pipes):
    """Starts the command in the clone, with the signals of this process going to it."""
    process = subprocess.Popen(command, cwd=clone, env=child_env(clone), **pipes)
    forwarding.attach(process)
    return process


def run_logged(command, clone, log):
    """Runs the command in the clone, its output copied to the terminal and to the open log; returns its exit code."""
    sys.stdout.flush()
    sys.stderr.flush()
    merged = same_file(sys.stdout, sys.stderr)
    with Forwarding() as forwarding:
        try:
            pipes = {'stdout': subprocess.PIPE, 'stderr': subprocess.STDOUT if merged else subprocess.PIPE}
            process = start(command, clone, forwarding, **pipes)
        except OSError as error:
            message, code = start_failure(command, error)
            emit(sys.stderr, message)
            with contextlib.suppress(OSError):
                log.write(message)
                log.flush()
            return code
        lock = threading.Lock()
        copies = [(process.stdout, sys.stdout)]
        if not merged:
            copies.append((process.stderr, sys.stderr))
        pumps = [threading.Thread(target=pump, args=(pipe, stream, log, lock), daemon=True) for pipe, stream in copies]
        for thread in pumps:
            thread.start()
        returncode = process.wait()
    deadline = time.monotonic() + GRACE_SECONDS
    for thread, (pipe, _stream) in zip(pumps, copies):
        thread.join(max(0.0, deadline - time.monotonic()))
        if not thread.is_alive():
            pipe.close()
    return exit_code_of(returncode)


def run_plain(command, clone):
    """Runs the command in the clone with no log and no record; returns its exit code."""
    sys.stdout.flush()
    sys.stderr.flush()
    with Forwarding() as forwarding:
        try:
            process = start(command, clone, forwarding)
        except OSError as error:
            message, code = start_failure(command, error)
            emit(sys.stderr, message)
            return code
        return exit_code_of(process.wait())


def not_recorded(error):
    """Says on stderr that the step is not recorded, and why."""
    print(f'run-record.py: the step is not recorded: {error}', file=sys.stderr)


def cmd_init(args, _command):
    """Writes the identity of the clone and creates its folder of logs."""
    root, clone = folders(args)
    base = args.base or ''
    if base and not BASE_RE.match(base):
        raise Refused(f'--base must be a branch name, got {base!r}')
    ident = ensure_identity(root, clone, base)
    print(f'id: {ident["id"]}')
    return EXIT_OK


def cmd_run(args, command):
    """Runs the command in the clone, logs its output and records the step; returns the command's exit code."""
    root, clone = folders(args)
    if not command:
        raise Refused('run needs a command after --')
    script = safe_name(args.script, 'command') if args.script else derive_script(command)
    step = safe_name(args.step) if args.step else derive_step(command)
    try:
        ident = ensure_identity(root, clone)
        number, log_path = begin_step(root, clone, ident, script, step, command)
    except Failed as error:
        not_recorded(error)
        return run_plain(command, clone)
    started = time.monotonic()
    try:
        log = open(log_path, 'wb')
    except OSError as error:
        print(f'run-record.py: the step has no log: {error}', file=sys.stderr)
        code = run_plain(command, clone)
    else:
        try:
            code = run_logged(command, clone, log)
        finally:
            with contextlib.suppress(OSError, ValueError):
                log.close()
    try:
        end_step(root, clone, ident, number, code, time.monotonic() - started)
    except Failed as error:
        not_recorded(error)
    return code


def read_record(args):
    """The record of the clone of the command line, or None when the clone has no identity or no record yet."""
    root, clone = folders(args)
    ident = read_identity(clone)
    if ident is None:
        return None
    path = os.path.join(logs_dir(root, ident), RECORD_FILE)
    return load_record(path, ident) if os.path.exists(path) else None


def table_cells(entry):
    """The cells of one step in the table of show."""
    commit = (entry.get('commit') or '-')[:7] + ('*' if entry.get('dirty') else '')
    code, seconds = entry.get('exit_code'), entry.get('duration')
    return {
        'n': str(entry.get('n', '')),
        'script': str(entry.get('script', '')),
        'step': str(entry.get('step', '')),
        'result': str(entry.get('result', '')),
        'exit': '-' if code is None else str(code),
        'seconds': '-' if seconds is None else f'{seconds:.1f}',
        'commit': commit,
        'start': str(entry.get('start', '')),
    }


def table(record):
    """The table of show: one line naming the branch, then one row per step."""
    rows = [dict(zip(COLUMNS, COLUMNS))] + [table_cells(s) for s in record['steps']]
    widths = {c: max(len(r[c]) for r in rows) for c in COLUMNS}
    lines = [f'id: {record.get("id", "")}  branch: {record.get("branch", "")}  base: {record.get("base", "") or "-"}']
    for row in rows:
        cells = (row[c].rjust(widths[c]) if c in RIGHT else row[c].ljust(widths[c]) for c in COLUMNS)
        lines.append('  '.join(cells).rstrip())
    return '\n'.join(lines) + '\n'


def cmd_show(args, _command):
    """Prints the steps of the record: a table, or the record as JSON."""
    record = read_record(args)
    if args.json:
        print(json.dumps(record or {}, indent=2, ensure_ascii=False))
    elif not record or not record['steps']:
        print('steps: none')
    else:
        sys.stdout.write(table(record))
    return EXIT_OK


def cmd_last(args, _command):
    """Prints the last finished record of a step as JSON; 1 when there is none."""
    record = read_record(args)
    step = safe_name(args.step)
    found = [s for s in (record or {}).get('steps', []) if s.get('step') == step and s.get('result') in (PASS, FAIL)]
    if not found:
        print(f'no finished record of step {step}', file=sys.stderr)
        return EXIT_FAILED
    print(json.dumps(found[-1], indent=2, ensure_ascii=False))
    return EXIT_OK


def parse_args(argv):
    """The parsed command line."""
    parser = Parser(prog='run-record.py', add_help=False)
    commands = parser.add_subparsers(dest='command', required=True, parser_class=Parser)
    for name in ('init', 'run', 'show', 'last'):
        sub = commands.add_parser(name, add_help=False)
        sub.add_argument('--root', required=True)
        sub.add_argument('--clone', required=True)
        if name == 'init':
            sub.add_argument('--base')
        elif name == 'run':
            sub.add_argument('--script')
            sub.add_argument('--step')
        elif name == 'show':
            sub.add_argument('--json', action='store_true')
        else:
            sub.add_argument('--step', required=True)
    return parser.parse_args(argv)


COMMANDS = {'init': cmd_init, 'run': cmd_run, 'show': cmd_show, 'last': cmd_last}


def main(argv=None):
    """Runs one command; returns the exit code."""
    argv = sys.argv[1:] if argv is None else list(argv)
    command = []
    if '--' in argv:
        cut = argv.index('--')
        argv, command = argv[:cut], argv[cut + 1 :]
    if not argv or argv[0] in ('--help', '-h') or '--help' in argv[1:2]:
        print(__doc__, file=sys.stdout if argv else sys.stderr)
        return EXIT_OK if argv else EXIT_USAGE
    try:
        args = parse_args(argv)
        if command and args.command != 'run':
            raise Refused(f'{args.command} takes no command after --')
        return COMMANDS[args.command](args, command)
    except Refused as error:
        print(f'error: {error}', file=sys.stderr)
        return EXIT_USAGE
    except Failed as error:
        print(f'error: {error}', file=sys.stderr)
        return EXIT_FAILED


def close_streams():
    """Flushes stdout and stderr now; one whose reader is gone is pointed at the null device, so the exit code is
    never Python's own for a flush that failed at exit."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.flush()
        except (OSError, ValueError):
            with contextlib.suppress(OSError, ValueError):
                os.dup2(os.open(os.devnull, os.O_WRONLY), stream.fileno())


if __name__ == '__main__':
    STATUS = main()
    close_streams()
    sys.exit(STATUS)
