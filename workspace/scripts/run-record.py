"""The execution record of a work branch: the identity of the branch, and each command run for it with its log, its
result and the commit it ran on, so a result is read from the record and never produced by running again.

Usage: python3 -I -B scripts/run-record.py init --root <root> --clone <clone> [--base <branch>]
       python3 -I -B scripts/run-record.py run --root <root> --clone <clone> [--script <name>] [--step <name>]
                                               [--level 1|2|3|4|production] [--class <class>]
                                               -- <command>...
       python3 -I -B scripts/run-record.py classify --root <root> --clone <clone> --class <class> [--n <n>]
       python3 -I -B scripts/run-record.py agent --root <root> [--clone <clone>] --type <type> --model <model>
                                                 --effort <effort> [--request-step <name>]
       python3 -I -B scripts/run-record.py footer --root <root> [--clone <clone>]... [--work <folder>]...
                                                  [--since <time>] [--until <time>] [--this-session] [--json]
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
   "duration", "exit_code", "result", "log", "commit", "dirty", "end_commit", "end_dirty", "session", "level",
   "class", "signature"}, ...]}
n counts the steps of the record from 1; command is the list of its words; start and end are local times with their
UTC offset, duration is in seconds; result is running until the command ends, then pass (exit code 0) or fail; log
is the path of the step's log under <root>; commit is the commit HEAD pointed at and dirty whether the tree had
uncommitted changes, both as the command started, and end_commit and end_dirty the same as it ended (null until
then), so a reader tells a result of one commit from one of a tree that moved while it ran; each is null where git
cannot tell; session is CLAUDE_CODE_SESSION_ID, present only when that variable is set. A step whose process was
killed before it could write its end stays running, its end_commit and end_dirty null. level is the test level the
session gave (1, 2 or 3), present only when given: a step with none is no test. class and signature are present only
on a fail: class is the class of the failure (code, environment, infrastructure, unstable-test), as --class or
classify gave it, else unclassified; signature is "<test>: <error>", the same for the same failure of the same test:
<test> the command with each path argument (a word with a / and no blank) reduced to its file name, <error> the
first line of the log that names an error or a failure (error, fail, failed, failure, traceback, exception, assert,
fatal, panic, denied, refused, not found; none: the last line that is not blank; an empty log: "exit <code>") with
its colours, hex ids (7 hex digits or more, a digit among them), long tokens (24 characters or more), paths and
numbers replaced by <hex>, <token>, <path> and <n>. Records
written before these fields read as they are: a step with no level is no test, a fail with no class unclassified,
with no signature its test and "exit <code>".
The subagents are <root>/.work/logs/agents.jsonl, one JSON line each, appended by agent (the file 600):
  {"at", "session", "record", "type", "model", "effort", "request_step"}: record is the id of the clone given (absent
  with no --clone), session and request_step only when known.

init --root <root> --clone <clone> [--base <branch>]
        Writes the identity, keeps it out of git with a line in the clone's .git/info/exclude (the project's tracked
        .gitignore is never edited; nothing is added when git ignores the file already), creates
        <root>/.work/logs/<id>/ and, when <root> is a git work tree that does not ignore .work/, adds /.work/ to its
        .git/info/exclude. A clone that has an identity keeps it: the same id, whatever was committed since. Prints
        id: <id>.
run --root <root> --clone <clone> [--script <name>] [--step <name>] [--level 1|2|3|4|production]
    [--class <class>] -- <command>...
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
        2 seconds after the command ends. --level records the test level of the command (rules/quality.md
        "Test levels": 1 the work, 2 the matrix, 3 the merge, 4 the integration, production the production); none:
        the command is no test. --class records the class of its failure when it fails (a run that
        passes keeps none): the session that already classified the failure it runs again for.
classify --root <root> --clone <clone> --class <class> [--n <n>]
        Gives a failed step its class: step n, else the last failed step of the record. Exit 1: no such failed step.
agent --root <root> [--clone <clone>] --type <type> --model <model> --effort <effort> [--request-step <name>]
        Records a subagent as the skill launches it: its type (the agent), model and effort, the step of the request
        it works for, the clone it works in (its identity, written first when it has none) and the session. Each
        value is a short name (letters, digits and . _ : -, at most 80).
footer --root <root> [--clone <clone>]... [--work <folder>]... [--since <time>] [--until <time>] [--this-session]
       [--json]
        Prints the footer a skill ends with, built from the record only (product-urgent-fixes BR-19): the runs per test
        level, each with its result, duration and test, the commands that are no test only counted ("not a test"), and
        the total of each level and of all (--json lists every run); the attempts of each failure signature of a test (a
        run with a level), in the order the runs started, until a run of the same test passed ("then passed") or not
        ("still failing"); the failures of the tests by class; the subagents with their type, model, effort and request
        step. The records read: each --clone, and each folder of each --work (a work: .work/clones/<work>; --work may
        repeat, as the work of a fix and each of its ways down) that has an identity; none given: every record under
        <root>/.work/logs/; a --clone or --work folder that does not exist: refused. The header (EXECUTION RECORD:)
        and the records of --json name only the records with at least one run or one subagent in the scope; none: no
        record. --since and --until (ISO 8601, a time with no
        offset is local, a date alone its midnight; or epoch seconds) keep the runs that started and the subagents
        launched in that window; --this-session only those of CLAUDE_CODE_SESSION_ID (refused when it is not set). With
        no --clone, --work, --since or --this-session: refused, so a footer never mixes every work by mistake. --json
        prints the same as one JSON object. A record that cannot be read: exit 1.
show --root <root> --clone <clone> [--json]
        Prints a short table of the steps (a * after the commit: uncommitted changes), or steps: none; --json prints
        the record as it is ({} when there is none).
last --root <root> --clone <clone> --step <name>
        Prints the last finished record of that step as JSON; exit 1 when there is none.

Writes only the identity, the two exclude lines, the files under <root>/.work/logs/<id>/ and
<root>/.work/logs/agents.jsonl. The record is
rewritten whole, under a lock, into a new file that replaces the old one, so several processes may write at once
and a reader never sees half a record.
Exit codes: run: the command's own (127 the command was not found, 126 it could not be run, 128+N it was killed by
signal N); a record that cannot be read or written never changes it and never stops the command: it runs, with one
line on stderr. Otherwise 0 ok; 1 failed (the identity or the record cannot be read or written, or is not of the
shape above; last: no finished record of the step; classify: no such failed step); 2 usage error (a --level or
--class off its list included).
Example: python3 -I -B scripts/run-record.py init --root . --clone .work/clones/2026-12-02-billing/billing-api \\
             --base developer
         python3 -I -B scripts/run-record.py run --root . --clone .work/clones/2026-12-02-billing/billing-api \\
             --script bash --step unit -- bash scripts/test.sh --unit
         python3 -I -B scripts/run-record.py run --root . --clone .work/clones/2026-12-02-billing/billing-api \\
             --level 1 -- python3 -m unittest tests/test_invoice.py
         python3 -I -B scripts/run-record.py agent --root . --clone .work/clones/2026-12-02-billing/billing-api \\
             --type developer --model claude-opus-5-5 --effort high --request-step step2
         python3 -I -B scripts/run-record.py footer --root . --work .work/clones/2026-12-02-billing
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
LEVELS = (1, 2, 3, 4, 'production')
# The footer's name of each level, those of rules/quality.md "Test levels".
LEVEL_NAMES = {
    1: 'level 1, the work',
    2: 'level 2, the matrix',
    3: 'level 3, the merge',
    4: 'level 4, the integration',
    'production': 'the production',
    'none': 'not a test',
}
CLASSES = ('code', 'environment', 'infrastructure', 'unstable-test')
UNCLASSIFIED = 'unclassified'
AGENTS_FILE = 'agents.jsonl'
VALUE_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._:-]{0,79}$')
# The first line of a log that names an error or a failure; its colours, then what changes from run to run.
ERROR_LINE_RE = re.compile(
    r'(?i)(error|\bfail(ed|ure|s)?\b|traceback|exception|assert|\bfatal\b|\bpanic|denied|refused|not found)'
)
HEX_RE = re.compile(r'\b(?:0x)?[0-9A-Fa-f]{7,}\b')
NORMALIZE = (
    (re.compile(r'\x1b\[[0-9;?]*[A-Za-z]'), ''),
    (re.compile(r'[A-Za-z0-9_+=-]{24,}'), '<token>'),
    (re.compile(r'(?:[A-Za-z]:)?(?:~|\.{1,2})?(?:/[^\s:\'"(),]+)+|\b[\w.-]+(?:/[\w.-]+)+'), '<path>'),
    (re.compile(r'\d+(?:\.\d+)?'), '<n>'),
    (re.compile(r'\s+'), ' '),
)
SIGNATURE_MAX = 160
LOG_TAIL = 1 << 20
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


def test_name(command):
    """The name of the test a command runs: its words, each path argument (a word with a / and no blank) reduced to
    its file name."""
    words = [
        os.path.basename(word.rstrip('/')) or word if '/' in word and not re.search(r'\s', word) else word
        for word in command or []
    ]
    return ' '.join(words)[:SIGNATURE_MAX]


def hex_id(found):
    """<hex> for a run of 7 or more hex digits that holds a digit (an id, a sha), else the word as it is."""
    word = found.group(0)
    return '<hex>' if any(c.isdigit() for c in word) else word


def normalize(line):
    """The line with its colours taken out and the hex ids, long tokens, paths and numbers replaced, so the same
    failure gives the same text from run to run."""
    text = NORMALIZE[0][0].sub('', line)
    text = HEX_RE.sub(hex_id, text)
    for pattern, replacement in NORMALIZE[1:]:
        text = pattern.sub(replacement, text)
    return text.strip()[:SIGNATURE_MAX]


def error_line(text, code):
    """The first line of an output that names an error or a failure, else its last line that is not blank, else
    "exit <code>"; normalized."""
    lines = [line for line in text.splitlines() if line.strip()]
    for line in lines:
        if ERROR_LINE_RE.search(NORMALIZE[0][0].sub('', line)):
            return normalize(line) or f'exit {code}'
    return (normalize(lines[-1]) if lines else '') or f'exit {code}'


def read_log(path):
    """The text of a log, its first LOG_TAIL bytes; empty when it cannot be read."""
    try:
        with open(path, 'rb') as handle:
            return handle.read(LOG_TAIL).decode('utf-8', 'replace')
    except OSError:
        return ''


def signature(command, text, code):
    """The failure signature of a failed run: "<test>: <error>"."""
    return f'{test_name(command)}: {error_line(text, code)}'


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


def begin_step(root, clone, ident, script, step, command, level=None):
    """Records a step as running, with the next number of the record and its test level when given; returns (n, the
    path of its log)."""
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
        if level is not None:
            entry['level'] = level
        record['steps'].append(entry)
        return number, log

    return update_record(folder, ident, change)


def end_step(root, clone, ident, number, code, seconds, failure=None):
    """Records the end of a step: its end, duration, exit code and result, and the commit and the state of the tree
    of the clone as the command ended; on a fail, the class and the signature of failure ({'class', 'signature'})."""
    end_commit, end_dirty = git_state(clone)

    def change(record):
        """Fills the step of that number."""
        for entry in record['steps']:
            if entry['n'] == number:
                entry.update(end=now(), duration=round(seconds, 3), exit_code=code, result=PASS if code == 0 else FAIL)
                entry.update(end_commit=end_commit, end_dirty=end_dirty)
                if code != 0 and failure:
                    entry.update(failure)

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
        number, log_path = begin_step(root, clone, ident, script, step, command, args.level)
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
    failure = {'class': args.failure_class or UNCLASSIFIED, 'signature': signature(command, read_log(log_path), code)}
    try:
        end_step(root, clone, ident, number, code, time.monotonic() - started, failure)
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


def cmd_classify(args, _command):
    """Gives a failed step of the record its class: step --n, else the last failed one; 1 when there is none."""
    root, clone = folders(args)
    ident = read_identity(clone)
    if ident is None:
        raise Failed(f'{clone} has no execution record')

    def change(record):
        """Sets the class of the step; returns its number, or None when there is no such failed step."""
        failed = [s for s in record['steps'] if s.get('result') == FAIL and (args.n is None or s['n'] == args.n)]
        if not failed:
            return None
        failed[-1]['class'] = args.failure_class
        return failed[-1]['n']

    number = update_record(logs_dir(root, ident), ident, change)
    if number is None:
        print('error: no such failed step in the record', file=sys.stderr)
        return EXIT_FAILED
    print(f'step {number}: {args.failure_class}')
    return EXIT_OK


def value(option, text):
    """The text of an option that must be a short name; Refused otherwise."""
    if not isinstance(text, str) or not VALUE_RE.match(text):
        raise Refused(f'{option} needs a short name (letters, digits and . _ : -), got {text!r}')
    return text


def append_line(path, entry):
    """Appends one JSON line to a file in one write, the file 600 and opened with no link followed."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    descriptor = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, 'O_NOFOLLOW', 0), 0o600)
    try:
        if os.fstat(descriptor).st_mode & 0o077:
            os.fchmod(descriptor, 0o600)
        os.write(descriptor, (json.dumps(entry, ensure_ascii=False, separators=(',', ':')) + '\n').encode('utf-8'))
    finally:
        os.close(descriptor)


def cmd_agent(args, _command):
    """Records a subagent the skill launches in <root>/.work/logs/agents.jsonl."""
    if not args.root or not os.path.isdir(args.root):
        raise Refused(f'--root needs an existing folder, got {args.root!r}')
    root = os.path.abspath(args.root)
    entry = {'at': now()}
    session = os.environ.get('CLAUDE_CODE_SESSION_ID')
    if session and VALUE_RE.match(session):
        entry['session'] = session
    fields = (('--type', 'type', args.type), ('--model', 'model', args.model), ('--effort', 'effort', args.effort))
    for option, key, text in fields:
        entry[key] = value(option, text)
    if args.request_step is not None:
        entry['request_step'] = value('--request-step', args.request_step)
    if args.clone is not None:
        _root, clone = folders(args)
        entry['record'] = ensure_identity(root, clone)['id']
    path = os.path.join(root, WORK_DIR, 'logs', AGENTS_FILE)
    try:
        append_line(path, entry)
    except OSError as error:
        raise Failed(f'cannot write {path}: {error}') from error
    print(f'agent: {entry["type"]} {entry["model"]} {entry["effort"]}')
    return EXIT_OK


def moment(text, end=False):
    """Epoch seconds of a time: ISO 8601 (no offset: local time; a date alone: its midnight, or the end of that day
    when end is True) or epoch digits; None when it is none of them."""
    if not isinstance(text, str) or not text.strip():
        return None
    text = text.strip()
    if re.fullmatch(r'\d+(\.\d+)?', text):
        return float(text)
    try:
        when = datetime.fromisoformat(text.replace('Z', '+00:00'))
    except ValueError:
        return None
    if re.fullmatch(r'\d{4}-\d\d-\d\d', text) and end:
        return when.astimezone().timestamp() + 86400
    return (when if when.tzinfo else when.astimezone()).timestamp()


def footer_records(args, root):
    """The records the footer reads: [(record, path)]: those of each --clone and of the clones of each --work, else
    every record under <root>/.work/logs/. A --clone or --work folder that does not exist is refused."""
    clones = [os.path.abspath(c) for c in args.clone or []]
    works = [os.path.abspath(w) for w in args.work or []]
    for option, folder in [('--clone', c) for c in clones] + [('--work', w) for w in works]:
        if not os.path.isdir(folder):
            raise Refused(f'{option} needs an existing folder, got {folder!r}')
    for work in works:
        clones += [
            os.path.join(work, n)
            for n in sorted(os.listdir(work))
            if os.path.isfile(os.path.join(work, n, IDENTITY_FILE))
        ]
    paths = []
    if clones or works:
        for clone in clones:
            ident = read_identity(clone)
            if ident is not None:
                paths.append((os.path.join(logs_dir(root, ident), RECORD_FILE), ident))
    else:
        folder = os.path.join(root, WORK_DIR, 'logs')
        for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
            if ID_RE.match(name):
                paths.append(
                    (os.path.join(folder, name, RECORD_FILE), {'id': name, **dict.fromkeys(IDENTITY_KEYS, '')})
                )
    found, seen = [], set()
    for path, ident in paths:  # a folder with no steps yet may hold the subagents of its record
        if path not in seen and os.path.isdir(os.path.dirname(path)):
            seen.add(path)
            found.append(load_record(path, ident))
    return found, bool(clones or works)


def in_scope(at, session, scope):
    """True when a run or a subagent started at that time (epoch, None unknown) in that session falls in the scope:
    {'since', 'until', 'session'}, each None for no limit."""
    if scope['since'] is not None and (at is None or at < scope['since']):
        return False
    if scope['until'] is not None and (at is None or at > scope['until']):
        return False
    return scope['session'] is None or session == scope['session']


def level_value(text):
    """The value of --level: a digit as a number (the levels 1 to 4), else the text itself (production)."""
    return int(text) if text.isdigit() else text


def footer_runs(records, scope):
    """The runs of the records in the scope, in the order they started: dicts with record, n, level, result,
    seconds, test, class and signature (the last two on a fail only)."""
    runs = []
    for record in records:
        for step in record['steps']:
            at = moment(step.get('start'))
            if not in_scope(at, step.get('session'), scope):
                continue
            level = step.get('level')
            run = {
                'record': record.get('id', ''),
                'n': step['n'],
                'at': at,
                'level': level if level in LEVELS else None,
                'result': step.get('result'),
                'seconds': step.get('duration'),
                'test': test_name(step.get('command')),
            }
            if step.get('result') == FAIL:
                run['class'] = step.get('class') if step.get('class') in CLASSES else UNCLASSIFIED
                code = step.get('exit_code')
                run['signature'] = step.get('signature') or f'{run["test"]}: exit {code}'
            runs.append(run)
    return sorted(runs, key=lambda r: (r['at'] if r['at'] is not None else 0.0, r['record'], r['n']))


def attempts(runs):
    """The attempts of each failure signature, in the order the runs started: the failed runs of that signature
    until a run of the same test passed. Returns [{'signature', 'test', 'attempts', 'outcome'}], outcome passed or
    still failing."""
    found, open_by_test = [], {}
    for run in runs:
        if run['result'] == FAIL:
            current = open_by_test.setdefault(run['test'], {})
            if run['signature'] not in current:
                current[run['signature']] = {'signature': run['signature'], 'test': run['test'], 'attempts': 0}
                found.append(current[run['signature']])
            current[run['signature']]['attempts'] += 1
        elif run['result'] == PASS:
            for item in open_by_test.pop(run['test'], {}).values():
                item['outcome'] = 'passed'
    for item in found:
        item.setdefault('outcome', 'still failing')
    return found


def footer_agents(root, ids, scope):
    """The subagents of <root>/.work/logs/agents.jsonl in the scope, of the records of ids when ids is not None, in
    the order they were launched; a line that is no JSON object is skipped."""
    path = os.path.join(root, WORK_DIR, 'logs', AGENTS_FILE)
    try:
        with open(path, encoding='utf-8') as handle:
            lines = handle.read().splitlines()
    except FileNotFoundError:
        return []
    except (OSError, UnicodeDecodeError) as error:
        raise Failed(f'cannot read {path}: {error}') from error
    found = []
    for line in lines:
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if not isinstance(entry, dict) or (ids is not None and entry.get('record') not in ids):
            continue
        if in_scope(moment(entry.get('at')), entry.get('session'), scope):
            found.append({k: entry.get(k) for k in ('type', 'model', 'effort', 'request_step', 'record', 'at')})
    return found


def footer_data(records, agents_found, scope):
    """The footer as one object: runs, levels (each with its runs, count and seconds), total, attempts, classes,
    subagents. The attempts and the classes are of the tests only, the runs with a level: a command that is no test
    (git, the index, a lint) is counted in its level and never an attempt. The records named are only those with at
    least one run or one subagent in the scope."""
    runs = footer_runs(records, scope)
    used = {r['record'] for r in runs} | {a.get('record') for a in agents_found}
    records = [r for r in records if r.get('id', '') in used]
    tests = [r for r in runs if r['level'] is not None]
    levels = {}
    for key in [str(level) for level in LEVELS] + ['none']:
        items = [r for r in runs if str(r['level'] if r['level'] is not None else 'none') == key]
        if items:
            levels[key] = {'runs': len(items), 'seconds': round(sum(r['seconds'] or 0 for r in items), 3)}
    classes = {}
    for run in tests:
        if run['result'] == FAIL:
            classes[run['class']] = classes.get(run['class'], 0) + 1
    return {
        'records': [{'id': r.get('id', ''), 'branch': r.get('branch', '')} for r in records],
        'runs': runs,
        'levels': levels,
        'total': {'runs': len(runs), 'seconds': round(sum(r['seconds'] or 0 for r in runs), 3)},
        'attempts': attempts(tests),
        'classes': dict(sorted(classes.items())),
        'subagents': agents_found,
    }


def plural(count, word):
    """The count and the word, with an s when it is not one."""
    return f'{count} {word}{"" if count == 1 else "s"}'


def footer_text(data):
    """The footer as the skills show it, one block of plain lines: each run of a test level on a line of its own; the
    commands that are no test only counted, since a long work runs hundreds of them (git, the index, the record)."""
    names = ', '.join(f'{r["branch"] or "-"} {r["id"]}' for r in data['records']) or 'no record'
    lines = [f'EXECUTION RECORD: {names}', 'Runs by level:' + ('' if data['runs'] else ' none')]
    for key, total in data['levels'].items():
        title = LEVEL_NAMES.get(int(key) if key.isdigit() else key, key)
        lines.append(f'  {title}: {plural(total["runs"], "run")}, {total["seconds"]:.1f} s')
        if key == 'none':
            continue
        for run in (r for r in data['runs'] if str(r['level'] if r['level'] is not None else 'none') == key):
            seconds = '-' if run['seconds'] is None else f'{run["seconds"]:.1f} s'
            lines.append(f'    {run["result"]:<7} {seconds:>8}  {run["test"]}')
    if data['runs']:
        lines.append(f'  total: {plural(data["total"]["runs"], "run")}, {data["total"]["seconds"]:.1f} s')
    lines.append('Attempts:' + ('' if data['attempts'] else ' none'))
    for item in data['attempts']:
        then = 'then passed' if item['outcome'] == 'passed' else 'still failing'
        lines.append(f'  {plural(item["attempts"], "failed attempt")}, {then}: {item["signature"]}')
    classes = ', '.join(f'{name} {count}' for name, count in data['classes'].items())
    lines.append(f'Failures by class: {classes or "none"}')
    lines.append('Subagents:' + ('' if data['subagents'] else ' none'))
    for agent in data['subagents']:
        step = f' ({agent["request_step"]})' if agent.get('request_step') else ''
        lines.append(f'  {agent["type"]}  {agent["model"]}  {agent["effort"]}{step}')
    return '\n'.join(lines) + '\n'


def cmd_footer(args, _command):
    """Prints the footer of a skill from the record: the runs per level, the attempts, the classes, the subagents."""
    if not args.root or not os.path.isdir(args.root):
        raise Refused(f'--root needs an existing folder, got {args.root!r}')
    if not (args.clone or args.work or args.since or args.this_session):
        raise Refused('footer needs --clone, --work, --since or --this-session')
    root = os.path.abspath(args.root)
    scope = {'since': None, 'until': None, 'session': None}
    for key, text in (('since', args.since), ('until', args.until)):
        if text is not None:
            scope[key] = moment(text, end=key == 'until')
            if scope[key] is None:
                raise Refused(f'--{key} needs an ISO 8601 time or epoch seconds, got {text!r}')
    if args.this_session:
        scope['session'] = os.environ.get('CLAUDE_CODE_SESSION_ID') or None
        if scope['session'] is None:
            raise Refused('--this-session needs CLAUDE_CODE_SESSION_ID')
    records, chosen = footer_records(args, root)
    ids = {r.get('id') for r in records} if chosen else None
    data = footer_data(records, footer_agents(root, ids, scope), scope)
    if args.json:
        print(json.dumps(data, indent=2, ensure_ascii=False))
    else:
        sys.stdout.write(footer_text(data))
    return EXIT_OK


def parse_args(argv):
    """The parsed command line."""
    parser = Parser(prog='run-record.py', add_help=False)
    commands = parser.add_subparsers(dest='command', required=True, parser_class=Parser)
    for name in ('init', 'run', 'show', 'last', 'classify'):
        sub = commands.add_parser(name, add_help=False)
        sub.add_argument('--root', required=True)
        sub.add_argument('--clone', required=True)
        if name == 'init':
            sub.add_argument('--base')
        elif name == 'run':
            sub.add_argument('--script')
            sub.add_argument('--step')
            sub.add_argument('--level', type=level_value, choices=LEVELS)
            sub.add_argument('--class', dest='failure_class', choices=CLASSES)
        elif name == 'show':
            sub.add_argument('--json', action='store_true')
        elif name == 'classify':
            sub.add_argument('--class', dest='failure_class', choices=CLASSES, required=True)
            sub.add_argument('--n', type=int)
        else:
            sub.add_argument('--step', required=True)
    sub = commands.add_parser('agent', add_help=False)
    sub.add_argument('--root', required=True)
    sub.add_argument('--clone')
    sub.add_argument('--type', required=True)
    sub.add_argument('--model', required=True)
    sub.add_argument('--effort', required=True)
    sub.add_argument('--request-step')
    sub = commands.add_parser('footer', add_help=False)
    sub.add_argument('--root', required=True)
    sub.add_argument('--clone', action='append')
    sub.add_argument('--work', action='append')
    sub.add_argument('--since')
    sub.add_argument('--until')
    sub.add_argument('--this-session', action='store_true')
    sub.add_argument('--json', action='store_true')
    return parser.parse_args(argv)


COMMANDS = {
    'init': cmd_init,
    'run': cmd_run,
    'classify': cmd_classify,
    'agent': cmd_agent,
    'footer': cmd_footer,
    'show': cmd_show,
    'last': cmd_last,
}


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
