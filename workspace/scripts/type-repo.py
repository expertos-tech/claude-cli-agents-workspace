"""The repository of a type of the custom layer: custom/pocs/ holds the POCs and custom/tools/ the tools, one repository
per type, one top folder per item (rules/rules.md "Custom layer"). Read only: it reads git and files, and writes
nothing.

Usage: python3 -I -B scripts/type-repo.py items --repo <path> [--rev <commit>]
       python3 -I -B scripts/type-repo.py touched --repo <path> --range <a>..<b>
       python3 -I -B scripts/type-repo.py test-command --readme <file>
       python3 -I -B scripts/type-repo.py type-of <path>
       python3 -I -B scripts/type-repo.py --help

items         The items at <rev> (default HEAD) of the repository <path>: its top folders whose name matches
              ^[A-Za-z0-9][A-Za-z0-9._-]*$ (no dot folder, no file, no link), sorted, one per line.
touched       What the range <a>..<b> changes, one tab-separated line each, sorted: "<item>\\tchanged" (a top folder of
              <b> the range touches), "<item>\\tremoved" (a top folder of <a> that <b> no longer has), "-\\t<path>" (a
              path at the root of the repository: the index README.md, the .gitignore). The gate of a type repository
              (scripts/aiwp-gate.sh) runs the test of each changed item.
test-command  The test command of an item's README: the body of the first fenced block (``` or ~~~) between the
              heading "## How to test" and the next "## " heading, as written (several lines allowed). A block whose
              lines are all blank or comments (#: the placeholder of scripts/init-repo.sh) is no command: exit 1,
              "... holds only the placeholder: no command yet", as an empty block is.
type-of       The type repository of a path: custom/pocs/<name>, custom/tools/<name>, pocs/<name> or tools/<name> (a
              trailing / ignored) -> custom/pocs or custom/tools; a type itself (custom/pocs, pocs...) -> custom/<type>.

Exit codes: 0 printed; 1 not a git repository, a revision or range git cannot read, a README with no "## How to test",
no fenced block under it, or a block that is empty or only the placeholder; 2 a usage error, or (type-of) a path of no
type.

Examples:
  python3 -I -B scripts/type-repo.py items --repo custom/pocs
  python3 -I -B scripts/type-repo.py touched --repo .work/clones/2026-12-27-cache-ttl/custom--pocs --range abc123..HEAD
  python3 -I -B scripts/type-repo.py test-command --readme custom/pocs/cache-test/README.md
  python3 -I -B scripts/type-repo.py type-of custom/pocs/cache-test
"""

import argparse
import re
import subprocess
import sys

TYPES = ('pocs', 'tools')
NAME = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]*$')
FENCE = re.compile(r'^ {0,3}(`{3,}|~{3,})')
# The words of the refusal of a block of comments alone, which the gate reads (scripts/aiwp-gate.sh).
PLACEHOLDER = 'only the placeholder'


class Refused(Exception):
    """A failed check: the message is printed with exit 1."""


class Parser(argparse.ArgumentParser):
    """An argument parser whose errors exit 2 with the usage, and whose --help is this module's docstring."""

    def error(self, message):
        """Prints the usage error and exits 2."""
        print(f'error: {message}', file=sys.stderr)
        sys.exit(2)

    def print_help(self, file=None):
        """Prints the module's docstring."""
        print(__doc__, file=file or sys.stdout)


def git(repo, *args):
    """Runs git in the repository and returns its output; raises Refused with git's message when it fails."""
    done = subprocess.run(['git', '-C', repo, *args], capture_output=True, text=True, check=False)
    if done.returncode != 0:
        raise Refused(done.stderr.strip() or f'git {" ".join(args)} failed in {repo}')
    return done.stdout


def top_trees(repo, rev):
    """The item names at the revision: the top entries that are trees, named as an item, sorted."""
    out = git(repo, 'ls-tree', '-z', f'{rev}^{{tree}}')
    names = []
    for entry in out.split('\0'):
        if not entry:
            continue
        meta, name = entry.split('\t', 1)
        if meta.split()[1] == 'tree' and NAME.match(name):
            names.append(name)
    return sorted(names)


def items(repo, rev='HEAD'):
    """The items of the repository at the revision (top_trees); Refused when it is no repository or no revision."""
    git(repo, 'rev-parse', '--git-dir')
    git(repo, 'rev-parse', '--verify', '--quiet', f'{rev}^{{commit}}')
    return top_trees(repo, rev)


def touched(repo, spec):
    """The lines of what the range a..b changes: (item, 'changed'), (item, 'removed') or ('-', root path), sorted."""
    if '..' not in spec or spec.count('..') != 1 or spec.startswith('..') or spec.endswith('..'):
        raise Refused(f'--range is <a>..<b>: {spec}')
    base, tip = spec.split('..')
    at_tip = set(items(repo, tip))
    at_base = set(items(repo, base))
    out = git(repo, 'diff', '--name-only', '-z', '--no-renames', base, tip)
    rows = set()
    for path in out.split('\0'):
        if not path:
            continue
        first = path.split('/', 1)[0]
        if '/' in path and first in at_tip:
            rows.add((first, 'changed'))
        elif '/' in path and first in at_base:
            rows.add((first, 'removed'))
        else:
            rows.add(('-', path))
    return sorted(rows)


def test_command(text):
    """The body of the first fenced block under "## How to test" of a README's text; Refused when there is none."""
    lines = text.splitlines()
    start = None
    for i, line in enumerate(lines):
        if line.rstrip() == '## How to test':
            start = i + 1
            break
    if start is None:
        raise Refused('no "## How to test" section')
    body = None
    fence = ''
    for line in lines[start:]:
        if body is None:
            if line.startswith('## '):
                break
            found = FENCE.match(line)
            if found:
                fence = found.group(1)
                body = []
            continue
        stripped = line.strip()
        if stripped.startswith(fence[0] * len(fence)) and set(stripped) == {fence[0]}:
            command = '\n'.join(body).strip('\n')
            if not command.strip():
                raise Refused('the fenced block under "## How to test" is empty')
            if all(not line.strip() or line.strip().startswith('#') for line in body):
                raise Refused(f'the fenced block under "## How to test" holds {PLACEHOLDER}: no command yet')
            return command
        body.append(line)
    raise Refused('no fenced block under "## How to test"')


def type_of(path):
    """The type repository of a path (custom/pocs or custom/tools), or None when the path is of no type."""
    parts = path.rstrip('/').split('/')
    if parts and parts[0] == 'custom':
        parts = parts[1:]
    if not parts or parts[0] not in TYPES or len(parts) > 2:
        return None
    if len(parts) == 2 and not NAME.match(parts[1]):
        return None
    return f'custom/{parts[0]}'


def main(argv=None):
    """Parses the command line, runs the command and returns the exit code."""
    parser = Parser(prog='type-repo.py', add_help=True)
    sub = parser.add_subparsers(dest='command', required=True, parser_class=Parser)
    p_items = sub.add_parser('items')
    p_items.add_argument('--repo', required=True)
    p_items.add_argument('--rev', default='HEAD')
    p_touched = sub.add_parser('touched')
    p_touched.add_argument('--repo', required=True)
    p_touched.add_argument('--range', required=True, dest='spec')
    p_test = sub.add_parser('test-command')
    p_test.add_argument('--readme', required=True)
    p_type = sub.add_parser('type-of')
    p_type.add_argument('path')
    args = parser.parse_args(argv)
    try:
        if args.command == 'items':
            for name in items(args.repo, args.rev):
                print(name)
        elif args.command == 'touched':
            for first, second in touched(args.repo, args.spec):
                print(f'{first}\t{second}')
        elif args.command == 'test-command':
            try:
                with open(args.readme, encoding='utf-8') as handle:
                    text = handle.read()
            except OSError as error:
                raise Refused(f'{args.readme}: {error.strerror}') from error
            print(test_command(text))
        else:
            found = type_of(args.path)
            if found is None:
                print(f'error: not a type or an item of custom/pocs or custom/tools: {args.path}', file=sys.stderr)
                return 2
            print(found)
    except Refused as error:
        print(f'error: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
