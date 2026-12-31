"""A command run in a work branch path through the execution record.

The command is judged first by the judge of place (place.judge), as one command line, from the work branch path:

- run: the execution record of the path is started when it has none (run_record init, with the base its record
  holds), then the command runs through run_record run in the path, its output and exit code passed through.
- deny: Denied, nothing run; the reason names the path, its branch and where the session's own branch is.
- ask: Asked, nothing run; the message gives the exact command that runs it through the execution record, for the
  caller to run itself so the permission mode judges it.

The execution record is a path, run with the interpreter running this module, or an argv (common.program_argv), and
so is the index program. With no execution record program at the path given, the judge still decides first, and the
command runs (or is given) as it is, in the path, with no record.

The execution record program (run_record, a Python file) answers two commands:
init --root <main root> --clone <path> --base <base>, which starts the record of the path and writes its marker
<path>/.work-branch-hash; and run --root <main root> --clone <path> [--script <s>] [--level <n>|production]
[--class <k>] -- <command...>, which runs the command in the path and records it, passing its output and exit code
through.

A line with docker commands that stays (containers.py) runs the same way, what it makes kept as the work's, and a
container that may write in the .git of the path leaves its hooks and its configuration as they were (kept_git.py).

A git merge (not --abort) keeps the protection of the index: refused before it, merging nothing, when an index.json
merged by the index's merge driver changed on either side and the path has no driver configured; after a merge that
moved HEAD, the index check of the indexes it changed, a failure refused. Both are shell functions of the index
driver library (index_driver_lib, a bash file, its path given), called through bash:
index_driver_require <path> <how to fix> <rev>... and index_check_changed <path> <index_py> <before> <after>, each
exit 0 when it passes, else its reason on stderr. An index program given as an argv is checked here instead of by
index_check_changed, which takes one path (driver.check_changed). A merge that stops is completed only by what the
caller gives (resolve, a callable: the caller knows the data root and the merge driver), when the merge has a message,
its lines printed and its code then 0; with none, one attention line, the merge left stopped. Every program and folder
comes as a parameter.
"""

import os
import shlex
import subprocess
import sys

from . import common, containers, driver, kept_git, place, record

# How the merge driver of the index is configured in a path, {branch} its branch.
DRIVER_FIX = 'open {branch} again, which configures a path open already'


class Denied(common.Refused):
    """The wrong place: the command must not run there, by any way."""


class Asked(common.Refused):
    """The right place, but the line reaches a remote system or the judge cannot tell: the caller runs the command
    given (command, its argv) itself, through the execution record, and the permission mode judges it."""

    def __init__(self, message, command):
        """Keeps the message and the argv of the command to run instead."""
        super().__init__(message)
        self.command = command


def record_argv(run_record, main_root, path, argv, level=None, klass=None, script=None):
    """The argv of the execution record's run for a command in a path: the record kept under the main root."""
    command = common.program_argv(run_record, 'run', '--root', main_root, '--clone', path)
    if script:
        command += ['--script', script]
    if level is not None:
        command += ['--level', str(level)]
    if klass:
        command += ['--class', klass]
    return command + ['--', *argv]


def start_record(run_record, main_root, path, base, stderr=None):
    """Starts the execution record of a path that has none (no .work-branch-hash): the execution record's init with
    the base given. A failure only warns: the run records the step anyway."""
    if os.path.isfile(os.path.join(path, '.work-branch-hash')):
        return
    command = common.program_argv(run_record, 'init', '--root', main_root, '--clone', path, '--base', base or '')
    done = subprocess.run(command, capture_output=True, text=True, check=False)
    if done.returncode != 0:
        why = (done.stderr or done.stdout).strip()
        print(f'attention: the execution record of {path} was not started: {why}', file=stderr or sys.stderr)


def merge_revs(args):
    """The revisions a git merge names (its arguments after merge): the words that are no option nor the value of -m
    or --message (a group of short flags ending in m takes the next word)."""
    revs, skip = [], False
    for word in args:
        if skip:
            skip = False
        elif word == '--message':
            skip = True
        elif word.startswith('--'):
            continue
        elif word.startswith('-') and len(word) > 1:
            skip = 'm' in word[1:] and word[1:].index('m') == len(word) - 2
        else:
            revs.append(word)
    return revs


def merge_message(args):
    """The message a git merge is given (its arguments after merge), the last one when several, or None: the value of
    -m <v>, -m<v>, a group of short flags whose m comes last (-am <v>: the next word) or not (-amv: the rest of the
    group), --message <v> and --message=<v>."""
    message, skip = None, False
    for word in args:
        if skip:
            message, skip = word, False
        elif word == '--message':
            skip = True
        elif word.startswith('--message='):
            message = word.removeprefix('--message=')
        elif word.startswith('--'):
            continue
        elif word.startswith('-') and 'm' in word[1:]:
            at = word.index('m', 1)
            if at == len(word) - 1:
                skip = True
            else:
                message = word[at + 1 :]
    return message


def merge_label(rev):
    """How a revision a merge names is called in the lines of its resolution: less refs/remotes/, then refs/heads/
    (the caller takes the remote's name off)."""
    return rev.removeprefix('refs/remotes/').removeprefix('refs/heads/')


def index_lib(index_driver_lib, function, *args):
    """Calls a function of the index driver library (its path given) through bash; returns (exit code, what
    it printed: its stdout, then its stderr)."""
    script = 'source "$1" && shift && "$@"'
    done = subprocess.run(
        ['bash', '-c', script, 'index-driver', index_driver_lib, function, *args],
        capture_output=True,
        text=True,
        check=False,
    )
    return done.returncode, '\n'.join(said.strip() for said in (done.stdout, done.stderr) if said.strip())


def launch(argv, command, path, stdout=None, stderr=None):
    """Runs the command (argv, alone or through the execution record) in the path; returns its exit code. One that
    cannot be started says so and gives 127 (not found) or 126 (not executable), as a shell and the record do."""
    try:
        return subprocess.run(command, cwd=path, stdout=stdout, stderr=stderr, check=False).returncode
    except OSError as error:
        print(f'error: cannot run {argv[0]}: {error.strerror}; nothing was run', file=stderr or sys.stderr)
        return 127 if isinstance(error, FileNotFoundError) else 126


def run_merge(path, argv, command, index_py, index_driver_lib, stdout=None, stderr=None, resolve=None):
    """Runs the git merge argv in the path through the execution record (command: the argv that runs it), with the
    index's protection when the index programs are given: the driver required before, the changed indexes checked
    after a merge that moved HEAD. resolve: a callable (path, message, theirs) -> (done, lines) that completes a merge
    stopped on the files of the index (the caller's, None: none), called after a merge that stopped (a code not 0, a
    MERGE_HEAD left) when the merge was given a message (merge_message), theirs the first revision it names
    (merge_label); its lines printed (on stdout when done, else on stderr), its code then 0 when done. With no message,
    one attention line instead, the merge left stopped. Returns the merge's exit code; Refused before or after."""
    if '--abort' in argv[2:] or not index_driver_lib:
        return launch(argv, command, path, stdout, stderr)
    revs = merge_revs(argv[2:])
    if revs:
        fix = DRIVER_FIX.format(branch=record.branch_of(path) or 'the path')
        code, message = index_lib(index_driver_lib, 'index_driver_require', path, fix, *revs)
        if code != 0:
            raise common.Refused(message or 'refused before merging: the merge driver of the index is not configured')
    before = common.rev(path, 'HEAD')
    code = launch(argv, command, path, stdout, stderr)
    if code != 0 and resolve is not None and common.rev(path, 'MERGE_HEAD') is not None:
        code = resolved(path, argv, code, resolve, stdout, stderr)
    after = common.rev(path, 'HEAD')
    if code == 0 and before and after != before and index_py:
        if isinstance(index_py, str):
            failed, message = index_lib(index_driver_lib, 'index_check_changed', path, index_py, before, after)
        else:
            message = driver.check_changed(path, index_driver_lib, index_py, before, after)
            failed = bool(message)
        if failed:
            raise common.Refused(
                f'{message}\nthe index check failed after the merge (above); the merge stands: a person, never the '
                f'model, fixes the index in {path} (the index program) and commits'
            )
    return code


def resolved(path, argv, code, resolve, stdout=None, stderr=None):
    """After the merge argv stopped in the path (code, its exit): with a message (merge_message), the resolution
    resolve gives (run_merge), its lines printed, 0 when it completed the merge, else code; with none, the attention
    line saying how the conflicts of the files of the index get completed, code."""
    message = merge_message(argv[2:])
    if not message:
        print('attention: the merge stopped; with -m <message> the conflicts of the files of the index are completed '
              'by the command, else resolve them by hand', file=stderr or sys.stderr)  # fmt: skip
        return code
    revs = merge_revs(argv[2:])
    done, lines = resolve(path, message, merge_label(revs[0]) if revs else 'the branch merged in')
    for line in lines:
        print(line, file=(stdout or sys.stdout) if done else (stderr or sys.stderr))
    return 0 if done else code


def run(
    path, argv, session, branch_paths, main_root, run_record, git_flow, guard_bash, level=None, klass=None,
    index_py=None, index_driver_lib=None, own_path=None, stdout=None, stderr=None, home=None, resolve=None,
):  # fmt: skip
    """Runs argv in the work branch path through the execution record kept under main_root, once the judge of place
    says run (module docstring); returns its exit code. session: the session id (None: a terminal). branch_paths: the
    work branch paths known (path counts among them); own_path: the session's own path, for the refusals. run_record,
    git_flow, guard_bash, index_py: the execution record, the git flow, the command-line parser and the index program,
    each a path or an argv; index_driver_lib: the path of the index driver library (the last two: the merge's index
    protection, skipped when not given). level, klass: --level and --class of the record. stdout, stderr: where the
    output goes (None: this process's). home: the folder a word starting with ~ names, for the judge (None: such a
    word asks). resolve: what completes a git merge stopped on the files of the index (run_merge), None for nothing.
    Raises Denied, Asked or common.Usage."""
    if not argv:
        raise common.Usage('run needs a command')
    real, main = common.physical(path), common.physical(main_root)
    if real is None or main is None:
        raise common.Usage(f'no such folder: {path if real is None else main_root}')
    top = common.git(real, 'rev-parse', '--show-toplevel', check=False).stdout.strip()
    if top and os.path.realpath(top) != real:
        raise common.Usage(f'give the work branch path itself, not a folder inside it: {top}')
    verdict = place.judge(shlex.join(argv), real, own_path, [*branch_paths, real], session, git_flow, guard_bash,
                          home=home)  # fmt: skip
    for warning in verdict.warnings:
        print(f'warning: {warning}', file=stderr or sys.stderr)
    if verdict.outcome == place.DENY:
        raise Denied(verdict.reason)
    recorded = bool(run_record) and (not isinstance(run_record, str) or os.path.isfile(run_record))
    if recorded:
        start_record(run_record, main, real, record.read(real).get('base'), stderr)
    if verdict.outcome == place.ASK:
        command = record_argv(run_record, main, real, argv, level, klass) if recorded else list(argv)
        raise Asked(
            f'refused: {verdict.reason}. Nothing was run. A test of a flow: end its step with barred, and the flow '
            f'asks the person. Any other command: run it yourself '
            f'{"through the execution record" if recorded else f"in {real}"}, and the permission mode judges it:\n'
            f'{shlex.join(command)}',
            command,
        )
    command = record_argv(run_record, main, real, argv, level, klass, script=argv[0]) if recorded else list(argv)
    if argv[:2] == ['git', 'merge']:
        return run_merge(real, argv, command, index_py, index_driver_lib, stdout, stderr, resolve)
    if verdict.containers:
        return run_containers(real, argv, command, verdict.containers, stdout, stderr)
    return launch(argv, command, real, stdout, stderr)


def run_containers(path, argv, command, plan, stdout=None, stderr=None):
    """Runs a line with docker commands in the path (plan: containers.Plan): what it is about to make is kept as the
    work's first, and, when a container may write in the .git of the path, its hooks and its configuration are the ones
    of before when it ends: what changed is put back and said, and the run fails (exit 1 when it had passed)."""
    containers.remember(path, plan)
    kept = kept_git.take(path) if plan.git else None
    changed = []
    try:
        code = launch(argv, command, path, stdout, stderr)
    finally:
        if kept:
            changed = kept_git.put_back(kept)
            if changed:
                print(f'error: the container changed the .git of {path}: {", ".join(changed)}; it was put back as it '
                      'was, and the run failed: run it with nothing that writes the git hooks or the git configuration',
                      file=stderr or sys.stderr)  # fmt: skip
    return code or (1 if changed else 0)
