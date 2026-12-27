#!/usr/bin/env python3
"""repo-marks: return points of a folder of git repositories, kept by git in a store. The command line over the
library of this folder (marks.py)."""

import argparse
import os
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
# The library is this file's own folder; nothing else is looked up from it.
sys.path[:] = [p for p in sys.path if os.path.realpath(p or os.curdir) != HERE]
sys.path.insert(0, HERE)

import marks  # noqa: E402
from marks_git import Git, MarkError  # noqa: E402

DESCRIPTION = """Return points of a folder of git repositories (the root), kept by git in a store (a bare repository
outside the root). A mark keeps, for each child of the root it covers (its targets): every repository below them (its
refs, symbolic refs, every object, the files of its git folder, its index) and every other path (files with their
modes, symbolic links, folders, empty ones too). back brings the targets back to the mark by git (refs moved and the
mark's missing ones deleted in one update-ref transaction, objects fetched from the store, repositories the mark lacks
removed, a repository gone made again), never by a copied folder, then checks them. Nothing is ever built again."""

EPILOG = """commands:
  init   makes the store (a bare repository, no automatic gc)
  mark   marks the targets of the root under a name; the same name is replaced; makes the store when missing
  back   brings the targets back to the mark, then checks them
  check  says how the targets differ from the mark
  drop   deletes a mark
  list   the names of the marks

exit codes: 0 done, or equal to the mark; 1 a difference left, or no such mark; 2 a usage or environment error
(a git command that fails, a file that cannot be read).

examples:
  python3 -I repo-marks.py mark --store /tmp/w.marks.git --root /tmp/w --name base
  python3 -I repo-marks.py back --store /tmp/w.marks.git --root /tmp/w --name base
  python3 -I repo-marks.py check --store /tmp/w.marks.git --root /tmp/w --name base --only acme
  python3 -I repo-marks.py list --store /tmp/w.marks.git
  python3 -I repo-marks.py drop --store /tmp/w.marks.git --name base --dry-run"""


def parser():
    """The parser of the command line: one subcommand per operation."""
    top = argparse.ArgumentParser(
        prog='repo-marks.py',
        description=DESCRIPTION,
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    subs = top.add_subparsers(dest='command', required=True, metavar='<command>')
    made = {}
    for name, says in (
        ('init', 'make the store'),
        ('mark', 'mark the targets of the root'),
        ('back', 'bring the targets back to a mark, then check'),
        ('check', 'say how the targets differ from a mark'),
        ('drop', 'delete a mark'),
        ('list', 'the names of the marks'),
    ):
        made[name] = subs.add_parser(name, help=says, description=says)
        made[name].add_argument('--store', required=True, help='the store: a bare repository outside the root')
        made[name].add_argument('--git', default='git', help='the git program (default: git on PATH)')
    for name in ('mark', 'back', 'check'):
        made[name].add_argument('--root', required=True, help='the folder that holds the repositories')
        made[name].add_argument('--name', required=True, help='the mark: parts of [A-Za-z0-9._-] joined by /')
        made[name].add_argument('--only', nargs='+', action='extend', default=[], metavar='<child>',
                                help='only these children of the root (mark: else every child)')  # fmt: skip
    made['drop'].add_argument('--name', required=True, help='the mark')
    made['list'].add_argument('--prefix', default='', help='only the names starting with it')
    made['back'].add_argument('--time', type=float, help='the time the paths get (seconds; default: now)')
    for name in ('init', 'mark', 'back', 'drop'):
        made[name].add_argument('--dry-run', action='store_true', help='change nothing; say what it would do')
    for name in ('mark', 'back'):
        made[name].add_argument('--quiet', action='store_true', help='print only what fails')
    return top


def cmd_init(args, git):
    """Makes the store; prints whether it was made."""
    print(f'store: {args.store}: {marks.init(args.store, git, args.dry_run)}')
    return 0


def cmd_mark(args, git):
    """Marks the targets of the root."""
    done = marks.mark(args.store, args.root, args.name, args.only, git, args.dry_run)
    if not args.quiet:
        said = 'would mark' if args.dry_run else 'marked'
        print(f'{said}: {args.name}: {len(done["repositories"])} repositories, {done["paths"]} other paths '
              f'({", ".join(done["targets"]) or "no child"})')  # fmt: skip
        for rel in done['repositories']:
            print(f'  repository: {rel}')
    return 0


def cmd_back(args, git):
    """Brings the targets back to the mark and checks them."""
    left, done = marks.back(args.store, args.root, args.name, args.only, git, args.time, args.dry_run)
    if args.dry_run:
        print(f'would bring back: {args.name}: {len(left)} differences' if left else f'same: {args.name}')
        for line in left:
            print(f'  {line}')
        return 0
    for rel in done['remade']:
        print(f're-made: {rel}')
    if left:
        print(f'back: {args.name}: the targets still differ from the mark:')
        for line in left:
            print(f'  {line}')
        return 1
    if not args.quiet:
        print(f'back: {args.name}: {len(done["repositories"])} repositories, {done["paths"]} other paths as marked')
    return 0


def cmd_check(args, git):
    """Says how the targets differ from the mark."""
    left = marks.check(args.store, args.root, args.name, args.only, git)
    if not left:
        print(f'same: {args.name}')
        return 0
    print(f'differs: {args.name}: {len(left)} differences')
    for line in left:
        print(f'  {line}')
    return 1


def cmd_drop(args, git):
    """Deletes a mark."""
    if not marks.drop(args.store, args.name, git, args.dry_run):
        print(f'repo-marks: no mark {args.name} in {args.store}', file=sys.stderr)
        return 1
    print(f'{"would drop" if args.dry_run else "dropped"}: {args.name}')
    return 0


def cmd_list(args, git):
    """Prints the names of the marks, one per line."""
    for name in marks.names(args.store, args.prefix, git):
        print(name)
    return 0


def main(argv=None):
    """Runs one command; returns its exit code."""
    args = parser().parse_args(argv)
    git = Git(args.git)
    command = globals()[f'cmd_{args.command}']
    try:
        return command(args, git)
    except marks.NoMark as error:
        print(f'repo-marks: {error}', file=sys.stderr)
        return 1
    except ValueError as error:
        print(f'repo-marks: {error}', file=sys.stderr)
        return 2
    except (MarkError, OSError) as error:
        print(f'repo-marks: {error}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
