"""The verdict on a line: the moves of each git command of it, kept when they touch what the flow judges, each
allowed or refused for the kinds given.

judge(line, repo, table, kinds) returns the report the command prints as JSON: {'repository', 'kinds', 'moves' (in
line order, each with its command and allowed), 'verdict': 'allowed' | 'refused', 'reasons'}. judge_git(argv, folder,
xargs, repo, table, state) gives the moves and the problems of one git command: its aliases followed (a shell alias
read as a line), a command it cannot read or that runs in another repository refused; git_globals(argv, folder) reads
the global options of git before its command (-C, -c, --git-dir, --work-tree, --namespace).

Alone, with the folder ./flow-verdict/ on sys.path:

    from flow_verdict.judgement import judge
    from flow_verdict.repo import Repo
    from flow_verdict.table import load_table
    report = judge('git push origin main', Repo('/srv/acme'), load_table('/srv/acme/flow.json'), ['clone'])
    print(report['verdict'], report['reasons'])
"""

import os
import shlex

from .common import MAX_DEPTH, UNREADABLE, Unclear, clear
from .line import walk
from .moves import Command
from .options import MOVERS
from .repo import git_dir
from .report import describe
from .table import allowed, matches


def git_globals(argv, folder):
    """The global options of a git argv: (index of the subcommand, folder after -C or None, -c values, whether
    --git-dir, --work-tree or --namespace points it elsewhere, the -C path that cannot be read or None)."""
    index, inline, elsewhere, unread = 1, {}, False, None
    while index < len(argv) and argv[index].startswith('-'):
        word = argv[index]
        index += 1
        if word in ('-C', '-c', '--git-dir', '--work-tree', '--namespace', '--config-env') and index < len(argv):
            value = argv[index]
            index += 1
        else:
            word, _, value = word.partition('=')
        if word == '-C':
            if any(mark in value for mark in UNREADABLE) or value.startswith('~'):
                unread = value
            elif folder is not None:
                folder = os.path.normpath(os.path.join(folder, value))
        elif word == '-c':
            key, _, setting = value.partition('=')
            inline[key.lower()] = setting if _ else 'true'
        elif word in ('--git-dir', '--work-tree', '--namespace'):
            elsewhere = True
    return index, folder, inline, elsewhere, unread


def judge_git(argv, folder, xargs, repo, table, state, depth=0):
    """The moves of one git command run from folder: (moves, problems); each move carries the command."""
    if depth > MAX_DEPTH:
        return [], [f'cannot tell: {shlex.join(argv)}: its aliases nest too deep']
    shown = shlex.join(argv)
    index, folder, inline, elsewhere, unread = git_globals(argv, folder)
    if index >= len(argv):
        return [], []
    sub, args = argv[index], argv[index + 1 :]
    try:
        clear(sub, 'the git command')
        if sub not in MOVERS:
            alias = repo.config(f'alias.{sub}', inline)
            if not alias:
                return [], []
            if alias.startswith('!'):
                moves, problems = [], []
                for inner, where, through in walk(alias[1:] + ' ' + shlex.join(args), folder, depth + 1):
                    found, issues = judge_git(inner, where, through or xargs, repo, table, state, depth + 1)
                    moves += found
                    problems += issues
                return moves, problems
            expanded = argv[:index] + shlex.split(alias) + args
            moves, problems = judge_git(expanded, folder, xargs, repo, table, state, depth + 1)
            return [dict(move, command=shown) for move in moves], problems
        if xargs:
            raise Unclear('xargs gives it arguments the line does not show')
        if unread is not None:
            raise Unclear(f'the folder of -C {unread!r} cannot be told')
        if elsewhere:
            raise Unclear('--git-dir, --work-tree or --namespace point it at refs the verdict does not judge')
        if folder is None:
            raise Unclear('the folder it runs in cannot be told')
        if git_dir(folder) != repo.gitdir:
            if sub in ('checkout', 'switch') and not any(
                word.startswith(('-b', '-B', '-c', '-C', '--orphan', '--create', '--force-create')) for word in args
            ):
                return [], []  # a switch in another repository moves no ref
            return [], [f'refused: {shown} runs in {folder}, not in the repository judged ({repo.top}).']
        command = Command(repo, inline, table, state)
        command.run(sub, args)
    except Unclear as err:
        return [], [f'cannot tell: {shown}: {err}.']
    moves = []
    for move in command.moves:
        judged = table['permanent'] if move['type'] == 'branch' else table['tags']
        if matches(move['ref'], judged):
            moves.append(dict(move, command=shown))
    return moves, []


def judge(line, repo, table, kinds):
    """The report of a line: the moves in line order, each allowed or refused, the verdict and its reasons."""
    try:
        commands = walk(line, repo.start)
    except Unclear as err:
        commands, problems = [], [f'cannot tell: {err}.']
    else:
        problems = []
    moves, state = [], {}
    for argv, folder, xargs in commands:
        found, issues = judge_git(argv, folder, xargs, repo, table, state)
        problems += issues
        for move in found:
            entry = dict(move, allowed=allowed(move, kinds, table['allow']))
            if entry not in moves:
                moves.append(entry)
    given = ', '.join(kinds) if kinds else 'no kind was given'
    for move in moves:
        if not move['allowed']:
            problems.append(
                f'refused: {describe(move)} by {move["command"]}: the flow allows it for none of the '
                f'kinds given ({given}).'
            )
    return {
        'repository': repo.top,
        'kinds': list(kinds),
        'moves': moves,
        'verdict': 'refused' if problems else 'allowed',
        'reasons': problems,
    }
