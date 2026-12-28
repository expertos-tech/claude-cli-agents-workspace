"""release_basics: what every module of the publications of aiwp-cmds.sh uses: the end of a call with its exit code
(Exit, refuse), a git call and the run of a program (git, rev, shows, captured), the fetch of a remote and the tip of a
branch there (fetch, remote_tip), the date of a version by the profile's clock (today) and a repository named by an
option (repo_word).

Use alone, with the folder lib/ on sys.path; nothing runs on import:

    import release_basics

    tip = release_basics.remote_tip('/srv/ws/projects/billing-api', 'origin', 'qa')  # '' when there is none
    try:
        release_basics.refuse('nothing to promote')  # says "error: nothing to promote" on stderr
    except release_basics.Exit as done:
        code = done.code  # 1
    day = release_basics.today('local')  # the day of the system's time zone; today() is UTC's
"""

import datetime
import subprocess
import sys

from caller import CLOCKS

TIMEOUT = 120


class Exit(Exception):
    """Ends the call with an exit code, its reason said already."""

    def __init__(self, code):
        """The code."""
        super().__init__(code)
        self.code = code


def git(folder, *words, timeout=None):
    """A git call in folder, captured."""
    try:
        return subprocess.run(['git', '-C', folder, *words], capture_output=True, text=True, stdin=subprocess.DEVNULL,
                              check=False, timeout=timeout)  # fmt: skip
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(words, 124, '', f'git {words[0]}: no answer within {timeout} seconds')


def rev(folder, name):
    """The commit a name gives in folder, or ''."""
    done = git(folder, 'rev-parse', '-q', '--verify', f'{name}^{{commit}}')
    return done.stdout.strip() if done.returncode == 0 else ''


def shows(words, **options):
    """Runs a command, its output passed through; returns its exit code."""
    return subprocess.run(words, stdin=subprocess.DEVNULL, check=False, **options).returncode


def captured(words):
    """Runs a command; returns (exit code, stdout, stderr)."""
    done = subprocess.run(words, capture_output=True, text=True, stdin=subprocess.DEVNULL, check=False)
    return done.returncode, done.stdout, done.stderr


def refuse(text, code=1):
    """Says the error and ends the call."""
    sys.stdout.flush()
    print(f'error: {text}', file=sys.stderr)
    raise Exit(code)


def fetch(src, remote, tags=True):
    """The branches (and tags) of the remote; a repository with none: nothing. Refused when it cannot."""
    if git(src, 'remote', 'get-url', remote).returncode != 0:
        return
    done = git(src, 'fetch', '-q', *(['--tags'] if tags else []), remote, timeout=TIMEOUT)
    if done.returncode != 0:
        first = (done.stderr.strip().splitlines() or ['no answer'])[0]
        refuse(f'could not fetch the branches and tags of {src}: {first}; nothing changed')


def remote_tip(src, remote, branch):
    """The tip of a branch as the remote holds it after the fetch (a repository with no remote: its own branch)."""
    if git(src, 'remote', 'get-url', remote).returncode == 0:
        return rev(src, f'refs/remotes/{remote}/{branch}')
    return rev(src, f'refs/heads/{branch}')


def today(clock='utc', moment=None):
    """The date, <yyyy-mm-dd>, of the versions and of a release path's name by a clock of caller.CLOCKS, the one
    the profile's caller.publication.date names (the call's clock): "utc", the default, or "local", the system's time
    zone as date reads it (TZ). moment: an aware datetime dated in place of now. Raises ValueError for another clock."""
    if clock not in CLOCKS:
        raise ValueError(f'a clock is one of {", ".join(CLOCKS)}, not {clock!r}')
    moment = moment or datetime.datetime.now(datetime.timezone.utc)
    return (moment.astimezone() if clock == 'local' else moment.astimezone(datetime.timezone.utc)).strftime('%Y-%m-%d')


def repo_word(word):
    """A repository of an option, written projects/<path>."""
    return word if word.startswith('projects/') else f'projects/{word}'
