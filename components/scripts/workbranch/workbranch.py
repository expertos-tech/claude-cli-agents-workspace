#!/usr/bin/env python3
"""The command line of the work branch component: open, status, run, push, leave, close, held, discard, start over,
start, repair, merged, index, drop, archive, release, language, the stop check of a session and the git hooks of a work
branch path, on the layout a profile gives.

Every place and program comes from the profile given (--profile, a JSON file) and from the arguments, never from the
caller's name, the current folder or the environment (but for a variable the profile itself names: agent_env, locks):
callers differ only by the profile they pass. From its own folder it finds only its own code: the workbranch
package beside it. Its full usage is HELP of usage.py, beside it (--help).

This file is the command line alone: it reads the global options and the arguments of the command (parse), then runs
the command on the package: profile.Profile reads the profile and entry.Entry runs the command, its methods in the
entry_* modules, each usable alone (README.md beside it, "Libraries").
"""

import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
# The package is this file's own folder, imported from the folder above it; the entry's own folder never shadows it.
sys.path[:] = [p for p in sys.path if os.path.realpath(p or os.curdir) != HERE]
sys.path.insert(0, os.path.dirname(HERE))

from workbranch import common  # noqa: E402
from workbranch.entry import Entry  # noqa: E402
from workbranch.entry_shared import shown  # noqa: E402
from workbranch.profile import Profile  # noqa: E402
from workbranch.usage import HELP  # noqa: E402

GLOBAL = {'--profile': 'profile', '--session': 'session'}
# The commands whose transitions, with a data root of its own, are made in a temporary clone of its remote (own_clone);
# start, open, discard, start-over, index, step and release do it where they commit.
IN_CLONE = ('repair', 'merged', 'drop', 'archive')


class UsageError(Exception):
    """A command line that cannot be read: exit 2."""


class Parser(argparse.ArgumentParser):
    """An argument parser that raises UsageError instead of printing and exiting."""

    def error(self, message):
        """Raises UsageError with argparse's message."""
        raise UsageError(message)


def level_of(text):
    """The --level of run as it was given: a whole number of 1 or more, or production; argparse.ArgumentTypeError for
    anything else."""
    if text != 'production' and not re.fullmatch(r'0*[1-9][0-9]*', text):
        raise argparse.ArgumentTypeError(f'a whole number of 1 or more, or production: {text!r}')
    return text


def command_parser(name):
    """The parser of the arguments of a command, before any pass-through words."""
    sub = Parser(prog=f'workbranch.py {name}', add_help=False)
    if name == 'open':
        sub.add_argument('branch', nargs='?')
        sub.add_argument('--release')
        sub.add_argument('--at')
        sub.add_argument('--set', dest='fields', action='append')
        sub.add_argument('--work')
        sub.add_argument('--repo')
        sub.add_argument('--repos')
        sub.add_argument('--resume', action='store_true')
        sub.add_argument('--request')
        sub.add_argument('--start-anyway', action='store_true')
        sub.add_argument('--new')
        sub.add_argument('--local-start', action='store_true')
        sub.add_argument('--by')
        sub.add_argument('--fix')
        sub.add_argument('--carry')
    elif name == 'status':
        sub.add_argument('work', nargs='?')
        sub.add_argument('--json', action='store_true')
    elif name == 'stop-check':
        pass
    elif name == 'run':
        sub.add_argument('work')
        sub.add_argument('--level', type=level_of)
        sub.add_argument('--class', dest='klass')
    elif name == 'leave':
        sub.add_argument('target')
        sub.add_argument('sha')
        sub.add_argument('--not', dest='refs', nargs='+', required=True)
    elif name in ('push', 'close', 'discard', 'start-over', 'language'):
        sub.add_argument('work')
    elif name == 'held':
        sub.add_argument('work')
        sub.add_argument('sha')
    elif name == 'merged':
        sub.add_argument('work')
        sub.add_argument('--request')
        sub.add_argument('--sha')
    elif name == 'record':
        sub.add_argument('work')
        sub.add_argument('pairs', nargs='*')
    elif name == 'start':
        sub.add_argument('name')
        sub.add_argument('--start-anyway', action='store_true')
        sub.add_argument('--branch')
    elif name == 'repair':
        sub.add_argument('name')
        sub.add_argument('--reason')
        sub.add_argument('--work')
    elif name.startswith('step '):
        sub.add_argument('work')
        sub.add_argument('--request')
        if name == 'step done':
            sub.add_argument('--at')
        if name == 'step range':
            sub.add_argument('--json', action='store_true')
    elif name == 'drop':
        sub.add_argument('name')
        sub.add_argument('--reason')
        substitute = sub.add_mutually_exclusive_group()
        substitute.add_argument('--substitute')
        substitute.add_argument('--by', dest='substitute')
        sub.add_argument('--work')
    elif name == 'release':
        sub.add_argument('status')
        sub.add_argument('--at', required=True)
        sub.add_argument('--stage')
        sub.add_argument('--check')
    elif name == 'archive':
        only = sub.add_mutually_exclusive_group()
        only.add_argument('--plans', action='store_true')
        only.add_argument('--requests', action='store_true')
        sub.add_argument('--days', type=int)
        sub.add_argument('--work')
    else:
        raise UsageError(f'unknown command: {name}')
    return sub


def parse(argv):
    """The global options, the command and its arguments: an argparse.Namespace with profile, session, dry_run,
    help, command, and the command's own fields (run: argv, the words after --; index: work and arguments; hook:
    name, path and arguments). Raises UsageError."""
    found = {'profile': None, 'session': None, 'dry_run': False, 'help': False}
    rest = list(argv)
    while rest and rest[0].startswith('-'):
        word = rest.pop(0)
        if word in GLOBAL:
            if not rest:
                raise UsageError(f'{word} needs a value')
            found[GLOBAL[word]] = rest.pop(0)
        elif word == '--dry-run':
            found['dry_run'] = True
        elif word in ('--help', '-h'):
            found['help'] = True
        else:
            raise UsageError(f'unknown option: {word}')
    args = argparse.Namespace(**found, command=rest.pop(0) if rest else None)
    if args.help or args.command is None:
        return args
    if args.command == 'index':
        args.work = None
        if rest[:1] == ['--work']:
            if len(rest) < 2:
                raise UsageError('--work needs a value')
            args.work, rest = rest[1], rest[2:]
        args.arguments = rest[1:] if rest[:1] == ['--'] else rest
        return args
    if args.command == 'hook':
        if len(rest) < 2:
            raise UsageError('hook needs <name> <path>')
        args.name, args.path, args.arguments = rest[0], rest[1], rest[2:]
        return args
    if args.command == 'step':
        if not rest or rest[0] not in ('start', 'done', 'range'):
            raise UsageError('step needs start, done or range')
        args.action = rest.pop(0)
        vars(args).update(vars(command_parser(f'step {args.action}').parse_args(rest)))
        return args
    if args.command == 'run':
        if '--' not in rest:
            raise UsageError('run needs the command after --')
        cut = rest.index('--')
        rest, args.argv = rest[:cut], rest[cut + 1 :]
    vars(args).update(vars(command_parser(args.command).parse_args(rest)))
    return args


def main(argv):
    """Runs the command line; returns the exit code."""
    try:
        args = parse(argv)
    except UsageError as error:
        print(f'error: {error} (--help)', file=sys.stderr)
        return common.EXIT_OK if 'stop-check' in argv else common.EXIT_USAGE
    if args.command == 'stop-check' and not args.help:
        return stop_check(args)
    if args.help:
        print(HELP, end='')
        return common.EXIT_OK
    if not args.command:
        print('error: no command given (--help)', file=sys.stderr)
        return common.EXIT_USAGE
    if not args.profile:
        print('error: --profile <file> is required (--help)', file=sys.stderr)
        return common.EXIT_USAGE
    try:
        entry = Entry(Profile(args.profile), args.session, args.dry_run)
        entry.given_work(args)
        if args.command in IN_CLONE or args.command == 'release' and args.stage is None and args.check is None:
            with entry.own_clone():
                return getattr(entry, args.command.replace('-', '_'))(args)
        return getattr(entry, args.command.replace('-', '_'))(args)
    except common.Usage as error:
        print(f'error: {error}', file=sys.stderr)
        return common.EXIT_USAGE
    except common.Refused as error:
        print(shown(error), file=sys.stderr)
        return common.EXIT_REFUSED


def stop_check(args):
    """Runs stop-check: exit 0 whatever happens (a Stop hook's exit 2 would block the stop with its stderr), an
    error said on stderr only."""
    try:
        if not args.profile:
            raise common.Usage('--profile <file> is required')
        return Entry(Profile(args.profile), args.session, args.dry_run).stop_check(args)
    except (common.Usage, common.Refused) as error:
        print(f'stop-check: {error}', file=sys.stderr)
        return common.EXIT_OK


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
