"""The programs a caller names at fixed points of a command: after an open, before a close, under a work's status; and
the test points of a transition commit, a shell command line a test gives at each of its moments.

A point is a name (POINTS) and an argv the caller gives (its first word a path or a name on the PATH). It is run once
per work, with the options of its point first, then the work, then each path of the work and its branch as pairs:
<argv> [<options>] <work> <path> <branch> [<path> <branch>...], from the work's folder, stdin closed; its stdout is
captured and returned, its stderr left to the caller's stderr. Every place comes as a parameter: the folder, the
work, the paths and their branches.

A test point (TEST_POINTS, the moments of a transition commit) is a shell command line run by sh -c from a folder the
caller gives, stdin closed, its output discarded and its exit code ignored (run_line).
"""

import subprocess

POINTS = ('after_open', 'before_close', 'status')
TEST_POINTS = ('after_checks', 'after_operation', 'before_commit', 'before_push', 'at_push')
LINE_TIMEOUT = 300


def argv(command, work, pairs, options=()):
    """The full argv of a point: command, then the options, the work and each (path, branch) pair."""
    words = [*command, *options, work]
    for path, branch in pairs:
        words += [path, branch]
    return words


def run(words, folder):
    """Runs a point's argv from folder, stdin closed, stdout captured. Returns (exit code, stdout); a program that
    cannot be started is (None, the reason)."""
    try:
        done = subprocess.run(words, cwd=folder, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, text=True,
                              errors='replace', check=False)  # fmt: skip
    except OSError as error:
        return None, str(error)
    return done.returncode, done.stdout


def run_line(line, folder):
    """Runs a test point's shell command line (sh -c <line>) from folder, stdin closed, its stdout and stderr
    discarded, at most LINE_TIMEOUT seconds; its exit code, a program that cannot start and a timeout are ignored."""
    try:
        subprocess.run(['sh', '-c', line], cwd=folder, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=LINE_TIMEOUT, check=False)  # fmt: skip
    except (OSError, subprocess.SubprocessError):
        pass
