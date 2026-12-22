#!/usr/bin/env python3
"""side_facts: the facts of a profile the scripts of one side need beyond the command's own (caller.py settings).

Usage:
  side_facts.py <profile> settings               caller.py's settings, then root, works_label (the works folder from the
                                                 root), work_re (the pattern of a work name), command_name (how messages
                                                 name the command), remote, base_label and base_folder (the base folder
                                                 of the repositories, as the profile writes it and absolute; both empty:
                                                 it names none), named (the repositories the profile names outside it, a
                                                 space between each) and data_repository (the repository holding the
                                                 data root); one <name>=<value> shell assignment per line
  side_facts.py <profile> final <repo>           the absolute path of the repository of a final stack: one below the
                                                 base folder, the top of a git work tree
  side_facts.py <profile> final-name <repo>      the folder name of that repository: its path below the base folder,
                                                 each / written --

Exit: 0 done; 1 a refusal (a repository that is not there); 2 a usage error or a wrong profile.
"""

import os
import shlex
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import caller  # noqa: E402


def base_of(profile):
    """The base folder of the repositories as the profile writes it, '' when it names none."""
    return str(profile.section('repositories').get('base') or '')


def named_of(profile):
    """The names of repositories the profile gives outside the base folder ({name or pattern: hint})."""
    return profile.section('repositories').get('named') or {}


def settings(profile):
    """The shell assignments the scripts of one side read."""
    base, data = base_of(profile), profile.data.get('data_root') or {}
    works = os.path.relpath(profile.works, profile.root)
    values = {
        'root': profile.root,
        'works_label': profile.works if works.startswith('..') else works,
        'work_re': str((profile.data.get('work_name') or {}).get('pattern') or ''),
        'command_name': str(profile.data.get('command') or 'aiwp-cmds.sh'),
        'remote': profile.data['remote'],
        'base_label': base,
        'base_folder': profile.path(base) if base else '',
        'named': ' '.join(name for name in named_of(profile) if '/' not in name),
        'data_repository': profile.path(str(data.get('repository') or '.')),
    }
    return caller.settings(profile) + ''.join(f'{name}={shlex.quote(value)}\n' for name, value in values.items())


def final(profile, given):
    """The repository of a final stack; caller.Usage for one the profile names outside the base folder."""
    base = base_of(profile)
    if not base:
        raise caller.Usage('the profile names no base folder of repositories (caller.repositories.base)')
    if given.rstrip('/').split('/')[0] in {name.split('/')[0] for name in named_of(profile)}:
        raise caller.Usage(f'<repo> is a repo of {base}/ with a compose stack: {given}')
    return os.path.realpath(caller.repository(profile, given))


def final_name(profile, given):
    """The folder name of the repository of a final stack; a link to a folder elsewhere keeps the path given."""
    relative = os.path.relpath(final(profile, given), os.path.realpath(profile.path(base_of(profile))))
    if relative.startswith(os.pardir + os.sep):
        relative = os.path.normpath(given)
    return relative.replace(os.sep, '--')


def main(argv):
    """Runs one query; returns the exit code."""
    if argv[:1] in (['--help'], ['-h']):
        print(__doc__, end='')
        return 0
    try:
        if len(argv) < 2:
            raise caller.Usage('side_facts.py <profile> settings|final|final-name [args] (--help)')
        profile, query, rest = caller.Profile(argv[0]), argv[1], argv[2:]
        if query == 'settings' and not rest:
            sys.stdout.write(settings(profile))
        elif query == 'final' and len(rest) == 1:
            print(final(profile, rest[0]))
        elif query == 'final-name' and len(rest) == 1:
            print(final_name(profile, rest[0]))
        else:
            raise caller.Usage(f'not a query of side_facts.py: {" ".join([query, *rest])}')
    except caller.Usage as error:
        print(f'error: {error}', file=sys.stderr)
        return 2
    except caller.Refused as error:
        print(f'error: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
