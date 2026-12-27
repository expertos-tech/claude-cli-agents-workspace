"""The errors and the git calls every module of the publication package shares.

Refused (exit 1: nothing published, by rule) and Usage (exit 2: a wrong call or an environment that cannot be used) are
the two errors of the package; git() runs git -C <repo> and turns a failure into Usage; network() and git_network() run
a call that reaches the network within a time limit, refused past it; the rest are small reads of a repository (resolve,
ancestor, count, tree_of, has_commit, holds, ref_ok) and of the inputs (absolute, pairs), the short form of a commit
(short) and the attention line on stderr (attention).

Alone, with the folder above publication/ on sys.path:

    from publication.common import Usage, ancestor, resolve
    try:
        tip = resolve('/srv/acme', 'origin/main', '--ref')
        print(ancestor('/srv/acme', tip, 'HEAD'))
    except Usage as err:
        print(err)
"""

import os
import subprocess
import sys

SHORT = 7


class Refused(Exception):
    """Nothing published, by rule: exit 1. lines: what to do, printed under the reason."""

    def __init__(self, message, lines=()):
        super().__init__(message)
        self.lines = list(lines)


class Usage(Exception):
    """A wrong call or an environment that cannot be used: exit 2."""


def git(repo, *args, data=None, env=None, ok=(0,)):
    """Runs git -C <repo> <args>; a return code outside ok is a Usage error with git's message."""
    try:
        done = subprocess.run(
            ['git', '-C', repo, *args], input=data, capture_output=True, text=True, env=env, check=False
        )
    except OSError as err:
        raise Usage(f'git cannot run: {err}') from err
    if done.returncode not in ok:
        message = (done.stderr or done.stdout).strip().splitlines()
        raise Usage(f'git {subcommand(args)}: {message[-1] if message else f"exit {done.returncode}"}')
    return done


def subcommand(args):
    """The git command of args, named in an error: the first argument that is not an option, the value of a -c taken
    with it (the -c options of --merge-config come first)."""
    words = iter(args)
    for word in words:
        if word == '-c':
            next(words, None)
        elif not word.startswith('-'):
            return word
    return args[0] if args else ''


def network(argv, timeout, call, data=None, env=None, ok=(0,), label=None):
    """Runs argv, a call that reaches the network (a fetch, an ls-remote, a push, a pull-request program), with a time
    limit of timeout seconds: past it, the call is stopped and the run is refused, naming the call. It keeps the
    terminal and the standard input of the caller, so a prompt for a password still reaches the person, within the
    limit. A return code outside ok is a Usage error with the program's message, after label (call when none). Every
    network call goes through here, so none waits forever on a remote that never answers."""
    try:
        process = subprocess.Popen(
            argv,
            stdin=subprocess.PIPE if data is not None else None,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=env,
        )
    except OSError as err:
        raise Usage(f'{call} cannot run: {err}') from err
    try:
        out, err_out = process.communicate(data, timeout=timeout)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()
        raise Refused(
            f'{call} did not answer within {timeout} s: stopped',
            ['retry when the remote answers, or give a longer --timeout'],
        ) from None
    done = subprocess.CompletedProcess(argv, process.returncode, out, err_out)
    if done.returncode not in ok:
        message = (done.stderr or done.stdout).strip().splitlines()
        raise Usage(f'{label or call}: {message[-1] if message else f"exit {done.returncode}"}')
    return done


def git_network(repo, timeout, *args, ok=(0,), env=None):
    """git -C <repo> <args>, a call to the remote, through network() with its time limit; the call is named by its
    command and its remote, the first argument that is not an option. env: its environment (C_LOCALE for a push, so
    git's own message about atomic pushes can be read)."""
    target = next((arg for arg in args[1:] if not arg.startswith('-')), '')
    return network(
        ['git', '-C', repo, *args], timeout, f'git {args[0]} {target}'.strip(), env=env, ok=ok, label=f'git {args[0]}'
    )


def short(sha):
    """The short form of a commit id, fixed length."""
    return sha[:SHORT]


def resolve(repo, rev, name):
    """The commit id of rev in repo; a rev that names no commit is a usage error."""
    done = git(repo, 'rev-parse', '--verify', '--quiet', f'{rev}^{{commit}}', ok=(0, 1, 128))
    if done.returncode != 0:
        raise Usage(f'{name} {rev}: no such commit in the repository')
    return done.stdout.strip()


def ancestor(repo, older, newer, env=None):
    """True when older is newer or one of its ancestors; env: the objects of a Quarantine."""
    return git(repo, 'merge-base', '--is-ancestor', older, newer, env=env, ok=(0, 1)).returncode == 0


def count(repo, lower, upper):
    """The number of commits upper holds and lower lacks."""
    return int(git(repo, 'rev-list', '--count', f'{lower}..{upper}').stdout.strip())


def commits(number):
    """'1 commit', '2 commits'."""
    return f'{number} commit' + ('' if number == 1 else 's')


def absolute(name, value):
    """A path input: given, absolute, on one line."""
    if not value:
        raise Usage(f'{name} is missing or empty')
    if '\n' in value or '\r' in value:
        raise Usage(f'{name} holds a line break: {value!r}')
    if not os.path.isabs(value):
        raise Usage(f'{name} is not an absolute path: {value}')
    return os.path.normpath(value)


def ref_ok(repo, ref):
    """True when ref is a valid full ref name."""
    return git(repo, 'check-ref-format', ref, ok=(0, 1)).returncode == 0


def tree_of(repo, rev, env=None):
    """The tree id of the commit rev."""
    return git(repo, 'rev-parse', f'{rev}^{{tree}}', env=env).stdout.strip()


def attention(line, *next_lines):
    """An attention line and the commands for a person, on stderr: never fatal."""
    sys.stdout.flush()
    print(f'attention: {line}', file=sys.stderr)
    for text in next_lines:
        print(f'  {text}', file=sys.stderr)


def has_commit(repo, sha, env=None):
    """True when the repository holds the commit sha; env: the objects of a Quarantine."""
    return git(repo, 'cat-file', '-e', f'{sha}^{{commit}}', env=env, ok=(0, 1, 128)).returncode == 0


def holds(repo, tip, sha):
    """True when the commit tip is sha or holds it; a tip the repository lacks holds nothing it can tell."""
    return tip == sha or (has_commit(repo, tip) and ancestor(repo, sha, tip))


def pairs(repo, option, values, kind):
    """The <name>=<rev> values of a repeated option: each name a valid branch or tag name, each rev a commit of the
    repository, given as its full id."""
    found = []
    for value in values or []:
        name, sep, rev = value.partition('=')
        if not sep or not name or not rev or not ref_ok(repo, f'refs/{kind}/{name}'):
            raise Usage(f'{option}: not <name>=<sha>: {value!r}')
        found.append((name, resolve(repo, rev, option)))
    return found
