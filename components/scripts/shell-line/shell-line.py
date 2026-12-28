#!/usr/bin/env python3
"""shell-line: read a shell line and say each path it touches and whether it reaches anything remote.

Usage:
  shell-line.py --cwd <folder> [--home <folder>] [--json] [--dry-run] (<line> | --file <file>)

Inputs:
  <line>             the shell line, one argument (it may hold line breaks: here-documents, several commands)
  --file <file>      the line read from a file instead, - for stdin
  --cwd <folder>     the folder the line runs from; an absolute path
  --home <folder>    the home folder ~ stands for; an absolute path. Without it, ~ is unknown
  --json             the same report as JSON, keys sorted
  --dry-run          accepted: it is read-only and runs as usual

What it reads, from the line alone: it never runs it, never reads a file it names, never looks at the disk.
  quotes         single, double, $'...' and backslashes: a word is its text with the quotes removed
  substitutions  $(...), backticks, <(...) and >(...): their commands are read as commands of their own, run from the
                 folder of the command holding them; $((...)) and ${...} stay whole in their word
  separators     && || ; & | |& and line breaks; ( ) subshells, whose cd stays inside; { }, if, while, until, for,
                 case and function definitions
  redirections   [n]> [n]>> [n]< [n]<> [n]>| [n]>& [n]<& &> &>> {name}>; here-documents << and <<- (a delimiter
                 not quoted runs the substitutions of the body) and here-strings <<<, whose text is no path
  assignments    NAME=value before a command (its environment) or alone (the line's variables)
  wrappers       env (-C, -S), sudo and doas (-D), su, runuser, chroot, nohup, setsid, nice, ionice, time, timeout,
                 command, builtin, exec, stdbuf, xargs, flock, watch, uv run, poetry run, pipenv run, pdm run,
                 bundle exec: removed, so the command they run is the one read
  read again     bash, sh, zsh, dash, ksh -c <text>; eval; su -c, flock -c, watch; a shell fed a here-document, a
                 here-string or a file written on the line; a file written on the line by a here-document, then run
                 or sourced. A text that cannot be read, or one read from a pipe, is NOT READ
  cd             cd, pushd and popd move the folder of the commands after them on the line
  remote         a command that runs on another machine or container (ssh, mosh, docker exec...) or reaches a remote
                 system or acts outside the folder by what it is (git push, curl, npm publish, a global install)

What it prints, in the order the commands run:
  LINE: read in full | NOT READ: <why>
  COMMAND <n>: <the command, wrappers removed>
    from: the line | $(...) | bash -c | eval | ...     where the command was read
    folder: <the folder it runs in> | unknown
    wrappers, assignments: <what was removed before the command> | none
    remote: no | yes, <why>
    paths: one line per word that may name a path: <how> <word> -> <absolute path> | unknown (<why>)
  NOT READ: <the text read again that could not be read>

Loaded as a module (importlib, from its path), it is the command-line parser of the judge of place of workbranch:
walk(line, cwd, shared) and the helpers word_stays, reaches_out, removes_git, plain_words, first_operand,
resolve_folder, with the constants TOKEN_SEPARATORS, URL, UNCLEAR_WRAPPERS, WHOLE_CLONE, SAFE_TARGETS and MAX_TEXTS.

Exit: 0 the line was read in full; 1 the line, or a text in it read again as a command, could not be read; 2 a usage
error (a missing or relative folder, no line, a file that cannot be read).

Examples:
  shell-line.py --cwd /srv/billing-api 'cd src && pytest ../tests > /tmp/out.txt'
  shell-line.py --cwd /srv/billing-api --home /home/acme --json 'git push origin HEAD; cat ~/.netrc'
  shell-line.py --cwd /srv/billing-api --file - < line.txt
"""

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
# The package is the folder shell_line/ beside this file (this folder's name, with its hyphen, is no package name),
# imported from this file's folder, put first on sys.path once: python3 -I leaves it out.
sys.path[:] = [p for p in sys.path if os.path.realpath(p or os.curdir) != HERE]
sys.path.insert(0, HERE)

# Loaded as a module (the judge of place of workbranch loads it from its path), this file answers with every public
# name it held when it was one file, each one from the module of the package that holds it now.
from shell_line.commands import split  # noqa: E402
from shell_line.contract import (  # noqa: E402
    MAX_TEXTS,
    SAFE_TARGETS,
    SECRET,
    TOKEN_SEPARATORS,
    UNCLEAR_WRAPPERS,
    URL,
    WHOLE_CLONE,
    WILDCARDS,
)
from shell_line.grammar import (  # noqa: E402
    ANSI_C,
    ASSIGNMENT,
    CLOSERS,
    EXTGLOB,
    NAME_EQUALS,
    OPENERS,
    PIPES,
    REDIRECT,
    SEPARATORS,
    SHELLS,
    WRITES,
)
from shell_line.lexer import Word, tokens  # noqa: E402
from shell_line.operands import first_operand, plain_words  # noqa: E402
from shell_line.remote import (  # noqa: E402
    GIT_OPTIONS_WITH_VALUE,
    GIT_REMOTE_FORMS,
    GLOBAL_FLAGS,
    REMOTE_COMMANDS,
    REMOTE_RUNNERS,
    REMOTE_SUBCOMMANDS,
    git_reaches,
    reach_reason,
    reaches_out,
    runs_elsewhere,
)
from shell_line.report import describe, paths_of, render, report  # noqa: E402
from shell_line.stays import (  # noqa: E402
    UNKNOWN_HOME,
    in_git,
    inside,
    path_stays,
    removes_git,
    resolve_folder,
    word_stays,
)
from shell_line.walker import environment_home, shell_call, walk  # noqa: E402
from shell_line.wrappers import RUNNERS, WRAPPERS  # noqa: E402

__all__ = [
    'ANSI_C', 'ASSIGNMENT', 'CLOSERS', 'EXTGLOB', 'GIT_OPTIONS_WITH_VALUE', 'GIT_REMOTE_FORMS', 'GLOBAL_FLAGS',
    'MAX_TEXTS', 'NAME_EQUALS', 'OPENERS', 'PIPES', 'REDIRECT', 'REMOTE_COMMANDS', 'REMOTE_RUNNERS',
    'REMOTE_SUBCOMMANDS', 'RUNNERS', 'SAFE_TARGETS', 'SECRET', 'SEPARATORS', 'SHELLS', 'TOKEN_SEPARATORS',
    'UNCLEAR_WRAPPERS', 'UNKNOWN_HOME', 'URL', 'WHOLE_CLONE', 'WILDCARDS', 'WRAPPERS', 'WRITES', 'Word', 'absolute',
    'describe', 'environment_home', 'first_operand', 'git_reaches', 'in_git', 'inside', 'main', 'path_stays',
    'paths_of', 'plain_words', 'reach_reason', 'reaches_out', 'removes_git', 'render', 'report', 'resolve_folder',
    'runs_elsewhere', 'shell_call', 'split', 'tokens', 'walk', 'word_stays',
]  # fmt: skip

USAGE = 'usage: shell-line.py --cwd <folder> [--home <folder>] [--json] [--dry-run] (<line> | --file <file>) (--help)'


def absolute(name, value):
    """A folder input: given, absolute and on one line, normalized; otherwise a usage error."""
    if not value:
        raise ValueError(f'{name} is missing or empty')
    if '\n' in value or '\x00' in value:
        raise ValueError(f'{name} holds a line break or a NUL byte')
    if not os.path.isabs(value):
        raise ValueError(f'{name} is not an absolute path: {value}')
    return os.path.normpath(value)


def main(argv):
    """Parse the arguments, read the line and print its report; the exit code says whether it was read in full."""
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument('line', nargs='?')
    parser.add_argument('--file')
    parser.add_argument('--cwd')
    parser.add_argument('--home')
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('-h', '--help', action='store_true')
    try:
        args = parser.parse_args(argv)
    except SystemExit:
        print(f'shell-line: {USAGE}', file=sys.stderr)
        return 2
    if args.help:
        print(__doc__.strip())
        return 0
    try:
        cwd = absolute('--cwd', args.cwd)
        home = absolute('--home', args.home) if args.home is not None else None
        if (args.line is None) == (args.file is None):
            raise ValueError('give the line or --file, one of them')
        line = args.line
        if args.file is not None:
            try:
                if args.file == '-':
                    line = sys.stdin.read()
                else:
                    with open(args.file, encoding='utf-8') as handle:
                        line = handle.read()
            except (OSError, UnicodeDecodeError) as exc:
                raise ValueError(f'{args.file}: cannot be read: {exc}') from exc
    except ValueError as exc:
        print(f'shell-line: {exc}\n{USAGE}', file=sys.stderr)
        return 2
    found = report(line, cwd, home)
    print(json.dumps(found, sort_keys=True, indent=2) if args.json else render(found))
    return 0 if found['line'] == 'read' and not found['unread'] else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
