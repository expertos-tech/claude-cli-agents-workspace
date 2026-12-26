#!/usr/bin/env python3
"""session-env: put a git facade first on a session's PATH, through the environment file the session sources; and
answer whether a session runs and which id it has, from the variables a caller names.

Usage:
  session-env.py --facade <folder> --env-file <file> [--dry-run]
  session-env.py query [--env <VAR>] [--program <argv>...]    does a session run?
  session-env.py query --id-env <VAR>                         the session id

What it does:
  A git facade is a folder holding an executable named git, a wrapper that stands in for git. This script appends one
  line to the environment file, a file the session sources before each command, so the facade comes first on its PATH:
    export PATH=<facade>:"$PATH"
  Once per environment file: when the file already holds that line, it writes nothing.
  With the facade missing (no folder, or no executable git in it), it writes nothing and says so.
  It writes only the environment file it is given, never anything else: a file named as a shell profile (.bashrc,
  .bash_profile, .bash_login, .profile, .zshrc, .zshenv, .zprofile, .zlogin, .zlogout, .bash_logout, .cshrc,
  .tcshrc, .login, bash.bashrc, profile, zshrc, zshenv, zprofile, zlogin), after links are followed, is refused.

Inputs, both absolute paths:
  --facade <folder>  the folder of the git facade
  --env-file <file>  the session's environment file; created when missing, its folder must exist
  --dry-run          says what it would write, writes nothing

What it prints, one line on stdout:
  written: <file>: <line>      the line was appended
  already: <file>: <line>      the file already held the line: nothing written
  would write: <file>: <line>  --dry-run, the line is not in the file yet
  A refusal or an error goes to stderr, prefixed refused: or session-env:.

Exit: 0 the line is in the file (written or already there; with --dry-run, would be); 1 refused, nothing written
(the facade missing, a shell profile as the file); 2 a usage or environment error (a missing or relative path, a
newline in a path, a folder that does not exist, a file that cannot be read or written).

The query, two questions; it reads no variable but the ones it is named, and writes nothing:
  Does a session run? (--env, --program, or both)
    --env <VAR>          set and not empty: a session runs, and the program is not run
    --program <argv>...  else this program runs, every word after --program its argv (so it comes last; a leading
                         -- is dropped), found on PATH, its input, output and errors closed: its exit 1 alone means no
                         session; any other exit, or a program that cannot run, means a session runs
    With --env alone, the variable unset or empty means no session.
    Prints one line on stdout: runs: <why>, or no session: <why>.
    Exit: 0 a session runs; 1 no session; 2 a usage error.
  The session id? (--id-env, alone)
    --id-env <VAR>       prints the value of VAR on stdout, only when it matches [A-Za-z0-9][A-Za-z0-9._-]{0,127};
                         unset, empty or not matching: exit 1, the reason on stderr, prefixed refused:.
    Exit: 0 the id printed; 1 no valid id; 2 a usage error.
  A variable name matches [A-Za-z_][A-Za-z0-9_]*; the two questions are asked in two calls, never mixed (exit 2).

Examples:
  session-env.py --facade /opt/acme/facade --env-file "$CLAUDE_ENV_FILE"      # at the start of a session
  session-env.py --facade /opt/acme/facade --env-file /tmp/s/env --dry-run   # what it would write
  session-env.py query --env ACME_SESSION --program acme-session --check     # does a session run?
  session-env.py query --id-env ACME_SESSION_ID                              # the session id
"""

import argparse
import os
import re
import shlex
import subprocess
import sys

USAGE = 'usage: session-env.py --facade <folder> --env-file <file> [--dry-run] (--help)'
QUERY_USAGE = (
    'usage: session-env.py query [--env <VAR>] [--program <argv>...] | session-env.py query --id-env <VAR> (--help)'
)
NAME = re.compile(r'[A-Za-z_][A-Za-z0-9_]*')
SESSION_ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,127}')
BASH_PROFILES = {'.bashrc', '.bash_profile', '.bash_login', '.bash_logout', '.profile', 'bash.bashrc', 'profile'}
ZSH_PROFILES = {'.zshrc', '.zshenv', '.zprofile', '.zlogin', '.zlogout', 'zshrc', 'zshenv', 'zprofile', 'zlogin'}
CSH_PROFILES = {'.cshrc', '.tcshrc', '.login'}
PROFILES = frozenset(BASH_PROFILES | ZSH_PROFILES | CSH_PROFILES)


class Refused(Exception):
    """Nothing written, by rule: exit 1."""


class Usage(Exception):
    """A wrong call or an environment that cannot be used: exit 2."""


def line_for(facade):
    """The line that puts the facade first on PATH, the facade quoted for the shell."""
    return f'export PATH={shlex.quote(facade)}:"$PATH"'


def check_path(name, value):
    """A path input: given, absolute and on one line; otherwise a usage error."""
    if not value:
        raise Usage(f'{name} is missing or empty')
    if '\n' in value or '\r' in value:
        raise Usage(f'{name} holds a line break: {value!r}')
    if not os.path.isabs(value):
        raise Usage(f'{name} is not an absolute path: {value}')
    return os.path.normpath(value)


def check_facade(facade):
    """The facade is a folder holding an executable file named git; otherwise refused."""
    wrapper = os.path.join(facade, 'git')
    if not os.path.isdir(facade):
        raise Refused(f'the facade {facade} is not a folder: nothing written')
    if not os.path.isfile(wrapper) or not os.access(wrapper, os.X_OK):
        raise Refused(f'the facade {facade} holds no executable git: nothing written')


def check_env_file(env_file):
    """The environment file: never a shell profile, its folder present, a file or nothing yet."""
    for path in (env_file, os.path.realpath(env_file)):
        if os.path.basename(path) in PROFILES:
            raise Refused(f'{env_file} is a shell profile, not a session environment file: nothing written')
    folder = os.path.dirname(env_file)
    if not os.path.isdir(folder):
        raise Usage(f'the folder of {env_file} does not exist: {folder}')
    if os.path.lexists(env_file) and not os.path.isfile(env_file):
        raise Usage(f'{env_file} is not a file')


def read(env_file):
    """The text of the environment file, empty when it does not exist yet."""
    if not os.path.exists(env_file):
        return ''
    try:
        with open(env_file, encoding='utf-8', newline='') as handle:
            return handle.read()
    except (OSError, UnicodeDecodeError) as err:
        raise Usage(f'{env_file}: cannot be read: {err}') from err


def apply(facade, env_file, dry_run):
    """Append the facade's line to the environment file once; return the line to print."""
    check_facade(facade)
    check_env_file(env_file)
    line = line_for(facade)
    text = read(env_file)
    if line in text.splitlines():
        return f'already: {env_file}: {line}'
    if dry_run:
        return f'would write: {env_file}: {line}'
    prefix = '\n' if text and not text.endswith('\n') else ''
    try:
        with open(env_file, 'a', encoding='utf-8', newline='') as handle:
            handle.write(f'{prefix}{line}\n')
    except OSError as err:
        raise Usage(f'{env_file}: cannot be written: {err}') from err
    return f'written: {env_file}: {line}'


def check_name(option, value):
    """A variable name given to an option: a shell name; otherwise a usage error."""
    if value is None:
        return None
    if not NAME.fullmatch(value):
        raise Usage(f'{option} is not a variable name: {value!r}')
    return value


def session_runs(env, program):
    """Whether a session runs, with the reason: the variable env set and not empty, else the program's exit (1 alone
    means no session; any other exit, or a program that cannot run, means a session runs)."""
    if env and os.environ.get(env, ''):
        return True, f'{env} is set'
    if not program:
        return False, f'{env} is not set'
    shown = shlex.join(program)
    try:
        done = subprocess.run(program, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL, check=False)  # fmt: skip
    except (OSError, ValueError) as err:
        return True, f'{shown} cannot run ({err.__class__.__name__}): taken as a session'
    if done.returncode == 1:
        return False, f'{shown} exited 1'
    return True, f'{shown} exited {done.returncode}'


def session_id(variable):
    """The session id held by the variable, when it is one; otherwise refused."""
    value = os.environ.get(variable, '')
    if not value:
        raise Refused(f'{variable} is not set: no session id')
    if not SESSION_ID.fullmatch(value):
        raise Refused(f'{variable} is not a session id: it must match [A-Za-z0-9][A-Za-z0-9._-]{{0,127}}')
    return value


def query(argv):
    """The query: does a session run, or the session id; the exit code is the answer (0, 1) or a usage error (2)."""
    program = None
    if '--program' in argv:
        at = argv.index('--program')
        argv, program = argv[:at], argv[at + 1 :]
        if program[:1] == ['--']:
            program = program[1:]
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument('--env')
    parser.add_argument('--id-env')
    parser.add_argument('-h', '--help', action='store_true')
    try:
        args = parser.parse_args(argv)
    except SystemExit:
        print(f'session-env: {QUERY_USAGE}', file=sys.stderr)
        return 2
    if args.help:
        print(__doc__.strip())
        return 0
    try:
        env = check_name('--env', args.env)
        id_env = check_name('--id-env', args.id_env)
        if program is not None and not program:
            raise Usage('--program has no argv')
        if id_env and (env or program is not None):
            raise Usage('--id-env is asked alone, never with --env or --program')
        if id_env:
            print(session_id(id_env))
            return 0
        if not env and program is None:
            raise Usage('give --env, --program or --id-env')
        runs, why = session_runs(env, program)
    except Refused as err:
        print(f'refused: {err}', file=sys.stderr)
        return 1
    except Usage as err:
        print(f'session-env: {err}\n{QUERY_USAGE}', file=sys.stderr)
        return 2
    print(f'runs: {why}' if runs else f'no session: {why}')
    return 0 if runs else 1


def main(argv):
    """Parse the arguments and put the facade on the environment file, or run the query; the exit code says how it
    went."""
    if argv[:1] == ['query']:
        return query(argv[1:])
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument('--facade')
    parser.add_argument('--env-file')
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('-h', '--help', action='store_true')
    try:
        args = parser.parse_args(argv)
    except SystemExit:
        print(f'session-env: {USAGE}', file=sys.stderr)
        return 2
    if args.help:
        print(__doc__.strip())
        return 0
    try:
        facade = check_path('--facade', args.facade)
        env_file = check_path('--env-file', args.env_file)
        print(apply(facade, env_file, args.dry_run))
    except Refused as err:
        print(f'refused: {err}', file=sys.stderr)
        return 1
    except Usage as err:
        print(f'session-env: {err}\n{USAGE}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
