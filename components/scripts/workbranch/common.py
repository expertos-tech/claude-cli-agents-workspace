"""Git calls and the errors of the work branch libraries, shared by every module of the package."""

import os
import re
import subprocess
import sys

EXIT_OK, EXIT_REFUSED, EXIT_USAGE = 0, 1, 2
ZERO = re.compile(r'^0+$')
# A git call that would wait on a terminal (a credential, an editor) never does: it fails instead.
GIT_ENV = {'GIT_TERMINAL_PROMPT': '0', 'GIT_EDITOR': 'false', 'GIT_SEQUENCE_EDITOR': 'false'}


class Refused(Exception):
    """A check that failed: the operation stops, nothing more is done, exit 1."""


class Usage(Exception):
    """A call given the wrong arguments, exit 2."""


def git(path, *args, check=True, timeout=120, env=None, stdin=None, during=None):
    """Runs git -C <path> <args> and returns its CompletedProcess (text, stdout and stderr captured). check: a
    non-zero exit raises Refused with git's own message. timeout: seconds, a hung call raising Refused. during: a
    callable run once git has started and before its result is read (a test seam), its errors left to the caller."""
    full = dict(os.environ, **GIT_ENV, **(env or {}))
    try:
        if during is None:
            done = subprocess.run(
                ['git', '-C', path, *args],
                capture_output=True,
                text=True,
                timeout=timeout,
                env=full,
                input=stdin,
                check=False,
            )
        else:
            done = _git_during(['git', '-C', path, *args], full, stdin, timeout, during)
    except subprocess.TimeoutExpired as exc:
        raise Refused(f'git {" ".join(args)} did not end in {timeout}s') from exc
    if check and done.returncode != 0:
        message = (done.stderr or done.stdout).strip() or f'exit {done.returncode}'
        raise Refused(f'git {" ".join(args)}: {message}')
    return done


def _git_during(argv, env, stdin, timeout, during):
    """git started by argv, then during() run, then its result read: a CompletedProcess as subprocess.run gives. A
    git still running at the timeout is killed and subprocess.TimeoutExpired raised."""
    with subprocess.Popen(
        argv,
        stdin=subprocess.PIPE if stdin is not None else None,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env,
    ) as proc:
        try:
            during()
        finally:
            try:
                stdout, stderr = proc.communicate(input=stdin, timeout=timeout)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.communicate()
                raise
    return subprocess.CompletedProcess(argv, proc.returncode, stdout, stderr)


def out(path, *args, **kwargs):
    """The stdout of a git call, stripped."""
    return git(path, *args, **kwargs).stdout.strip()


def rev(path, ref):
    """The sha a ref names in the repository at path, or None when it names nothing."""
    done = git(path, 'rev-parse', '-q', '--verify', f'{ref}^{{commit}}', check=False)
    if done.returncode != 0:
        return None
    return done.stdout.strip() or None


def is_ancestor(path, older, newer):
    """Whether the commit older is reachable from newer (git merge-base --is-ancestor)."""
    return git(path, 'merge-base', '--is-ancestor', older, newer, check=False).returncode == 0


def physical(path):
    """The physical path of a folder (symlinks resolved), or None when it is no folder."""
    real = os.path.realpath(path)
    return real if os.path.isdir(real) else None


def inside(child, parent):
    """Whether the physical path child is parent itself or lies under it (both resolved, never by prefix only)."""
    child, parent = os.path.realpath(child), os.path.realpath(parent)
    return child == parent or child.startswith(parent.rstrip(os.sep) + os.sep)


# An interpreter as the first word of an argv: the program is the file after it. Its options that take the next word.
INTERPRETER = re.compile(r'^(python[0-9.]*|bash|sh)$')
INTERPRETER_VALUED = ('-W', '-X', '-o')


def program_argv(program, *args):
    """The argv that starts an external program with args: a path (a Python file) runs with the interpreter running
    this module, python3 -I -B <path> <args>; a list is the argv itself, args added after it. Every call of a program
    the caller gives as a path or a list goes through it."""
    if isinstance(program, str):
        return [sys.executable or 'python3', '-I', '-B', program, *args]
    return [*program, *args]


def program_at(words):
    """The position of the program's own file in an argv given as a list: 0, or, after an interpreter, its first word
    that is no option; None when there is none (python3 -m, -c)."""
    if not INTERPRETER.match(os.path.basename(words[0])):
        return 0
    at = 1
    while at < len(words) and words[at].startswith('-'):
        if words[at] in ('-m', '-c'):
            return None
        at += 2 if words[at] in INTERPRETER_VALUED else 1
    return at if at < len(words) else None


def flow(git_flow, *args, timeout=120):
    """Asks the git flow (git_flow, the program the caller gives: a path or an argv, program_argv) with args. Returns
    (exit code, stdout stripped, the reason: stderr less its "refused: " or "error: " prefix); a flow that cannot run
    is exit 1 with the reason.

    The git flow answers, exit 0 yes, 1 refused (stderr "refused: <reason>"), 2 a usage error: type <branch>
    (printing permanent or a work type), check-create --by <who> --kind <kind> <branch>, start --repo <repo> --remote
    <remote or ''> --kind <kind> <branch> (printing "<base> <start sha> <from>"), check-commit --repo <repo> <branch>
    <base>, and check-push --repo <repo> [--locks] <branch> <remote ref> <remote sha> <local sha>."""
    try:
        done = subprocess.run(
            program_argv(git_flow, *args),
            capture_output=True,
            text=True,
            timeout=timeout,
            stdin=subprocess.DEVNULL,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return EXIT_REFUSED, '', f'the git flow could not run: {error}'
    reason = done.stderr.strip()
    for prefix in ('refused: ', 'error: '):
        if reason.startswith(prefix):
            reason = reason[len(prefix) :]
    return done.returncode, done.stdout.strip(), reason or f'the git flow exit {done.returncode}'
