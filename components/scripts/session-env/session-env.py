#!/usr/bin/env python3
"""session-env: put a git facade first on a session's PATH, through the environment file the session sources.

Usage:
  session-env.py --facade <folder> --env-file <file> [--dry-run]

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

Examples:
  session-env.py --facade /opt/acme/facade --env-file "$CLAUDE_ENV_FILE"      # at the start of a session
  session-env.py --facade /opt/acme/facade --env-file /tmp/s/env --dry-run   # what it would write
"""

import argparse
import os
import shlex
import sys

USAGE = 'usage: session-env.py --facade <folder> --env-file <file> [--dry-run] (--help)'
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


def main(argv):
    """Parse the arguments and put the facade on the environment file; the exit code says how it went."""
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
