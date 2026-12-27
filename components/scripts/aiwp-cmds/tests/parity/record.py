"""One recorded call of a scenario. Runs inside the scenario, called by the script under test and by the functions the
harness adds to the suite. The folder of the run (PARITY_RUN) holds run.json, what the harness knows of it, and calls/,
one JSON file per call: argv, cwd, output, exit code, and the state of every repository after it.

PARITY_INSIDE marks what runs below a recorded call: nothing there is recorded again.
"""

import json
import os
import signal
import stat
import subprocess
import sys
import time

from . import newside, owner, profiles, state, store, translate, world

RUN, INSIDE = 'PARITY_RUN', 'PARITY_INSIDE'
HOOK_COMMANDS = tuple(translate.HOOKS)


def load(run):
    """The facts of the run."""
    with open(os.path.join(run, 'run.json'), encoding='utf-8') as handle:
        return json.load(handle)


def ancestors(limit=4):
    """The names of the processes above this one, the nearest first, at most limit."""
    names, pid = [], os.getppid()
    while pid > 1 and len(names) < limit:
        done = subprocess.run(['ps', '-o', 'ppid=,comm=', '-p', str(pid)], capture_output=True, text=True, check=False)
        parent, _, name = done.stdout.strip().partition(' ')
        if done.returncode != 0 or not parent.isdigit():
            break
        names.append(os.path.basename(name.strip()))
        pid = int(parent)
    return names


def by_git(names):
    """Whether git runs this call: the command is a hook's."""
    return any(name == 'git' or name.startswith('git-') for name in names)


def one_output():
    """Whether the caller sends stdout and stderr to the same place (2>&1): their order is kept then."""
    try:
        out, err = os.fstat(1), os.fstat(2)
    except OSError:
        return False
    return (out.st_dev, out.st_ino) == (err.st_dev, err.st_ino) and not stat.S_ISCHR(out.st_mode)


def next_file(folder):
    """The file of the next call, made at once so two calls never share it."""
    os.makedirs(folder, exist_ok=True)
    number = len(os.listdir(folder)) + 1
    while True:
        path = os.path.join(folder, f'{number:04d}.json')
        try:
            os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644))
            return path
        except FileExistsError:
            number += 1


def keep(run, facts, call):
    """Writes a call with the state after it."""
    kept = store.Store(facts['objects'])
    call['state'] = state.Snapshot(kept, facts['path']).take(facts['fixtures'])
    file = next_file(os.path.join(run, 'calls'))
    with open(file + '.part', 'w', encoding='utf-8') as handle:
        json.dump(call, handle)
    os.replace(file + '.part', file)


def performed(words, environment):
    """Runs a command with this process's stdin, its output passed on: (exit code, stdout, stderr, one output)."""
    one = one_output()
    try:
        done = subprocess.run(words, env=environment, stdout=subprocess.PIPE, check=False,
                              stderr=subprocess.STDOUT if one else subprocess.PIPE)  # fmt: skip
        code, out, err = done.returncode, done.stdout, done.stderr or b''
    except OSError as error:
        code, out, err = 127, b'', f'{words[0]}: {error.strerror}\n'.encode()
    sys.stdout.buffer.write(out)
    sys.stdout.buffer.flush()
    sys.stderr.buffer.write(err)
    sys.stderr.buffer.flush()
    return (128 - code if code < 0 else code), out.decode('utf-8', 'replace'), err.decode('utf-8', 'replace'), one


def become(words, environment):
    """Runs a command in the place of this process, with the signals Python changed put back."""
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    sys.stdout.flush()
    os.execvpe(words[0], words, environment)


def called(run, kind, argv, words, environment):
    """Runs and records one call; returns its exit code."""
    facts, started = load(run), time.time()
    code, out, err, one = performed(words, environment)
    keep(run, facts, {
        'kind': kind, 'argv': list(argv), 'cwd': os.getcwd(), 'exit': code, 'stdout': out, 'stderr': err,
        'one_output': one, 'started': started, 'seconds': round(time.time() - started, 3),
    })  # fmt: skip
    return code


def script(args):
    """_record <run> <bash> <script> [<argument>...]: a call of the script under test, run again with the mark set."""
    run, bash, file, argv = args[0], args[1], args[2], args[3:]
    environment = {**os.environ, INSIDE: '1'}
    words = [bash, file, *argv]
    if argv[:1] and argv[0] in HOOK_COMMANDS and by_git(ancestors()):
        become(words, environment)
    return called(run, 'command', argv, words, environment)


def branch_of_record(folder):
    """The branch the record of a path is about: the one with a base in its configuration."""
    out = profiles.git_out(folder, 'config', '--local', '--get-regexp', r'^branch\..*\.base$')
    line = (out or '').split('\n')[0].partition(' ')[0]
    return line[len('branch.') : -len('.base')] if line else ''


def git(args):
    """_git <argument>...: a git line of a scenario on a path of a work. A commit, a push, a merge or a rebase is
    recorded, since the hooks of the path act on it; a question or a change of the old record's keys reads the new
    record in the new variant, and a read of the plan of the proof of a release path or a fix path says PROOF_MARK."""
    run = os.environ[RUN]
    facts = load(run)
    words = ['git', *args]
    if translate.verb_of(args) == 'config':
        if facts['variant'] == 'new':
            folder = translate.folder_of(args, os.getcwd())
            if profiles.git_out(folder, 'config', '--local', '--get', 'release.base'):
                plan = translate.release_config(args, facts['legacy'])
                if plan is not None:
                    print(plan)
                    return 0
                become(['git', *translate.git_config(args, facts['legacy'], '', release=True)], os.environ)
            branch = branch_of_record(folder)
            plan = translate.release_config(args, facts['legacy']) if translate.FIX.match(branch) else None
            if plan is not None:
                print(plan)
                return 0
            if args[-1] == f'{facts["legacy"]["section"]}.branch' and '--unset' not in args:
                print(branch)
                return 0 if branch else 1
            words = ['git', *translate.git_config(args, facts['legacy'], branch)]
        become(words, os.environ)
    return called(run, 'git', args, words, {**os.environ, INSIDE: '1'})


def note(args):
    """_note <exit code> <output> <word>...: a call a helper of the suite made and captured itself."""
    keep(os.environ[RUN], load(os.environ[RUN]), {
        'kind': 'git', 'argv': args[2:], 'cwd': os.getcwd(), 'exit': int(args[0]), 'stdout': args[1], 'stderr': '',
        'one_output': True, 'started': time.time(), 'seconds': 0,
    })  # fmt: skip
    return 0


def end(args):
    """_end: the state the scenario leaves, after its last call."""
    keep(os.environ[RUN], load(os.environ[RUN]), {
        'kind': 'end', 'argv': [], 'cwd': '', 'exit': 0, 'stdout': '', 'stderr': '', 'one_output': True,
        'started': time.time(), 'seconds': 0,
    })  # fmt: skip
    return 0


def new(args):
    """_new <run> <script> [<argument>...]: the new command in the place of the old script."""
    return newside.run(load(args[0]), args[0], args[1], args[2:])


def scan(args):
    """_scan <data repository> <repository> <range>: the secret scan of the new variant."""
    return newside.scan(args[0], args[1], args[2])


def flow_owner(args):
    """_flow-owner <workspace root>: the place of the flow's own scripts given to the new command in that workspace's
    facade (owner.py), in the new variant only: the run of today stays exactly as its suite has it."""
    facts = load(os.environ[RUN])
    if facts.get('variant') != 'new':
        return 0
    return owner.put(args[0], facts['command'], facts['components'])


INTERNAL = {'_record': script, '_git': git, '_note': note, '_end': end, '_new': new, '_scan': scan,
            '_flow-owner': flow_owner, '_world': world.main}  # fmt: skip
