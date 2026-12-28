#!/usr/bin/env python3
"""flow: the git flow program. It holds no flow of its own: it reads a table of permanent branches and work branch
types, each type with its base, and answers from it what may happen to a branch.

Usage:
  flow.py --table <file> [--dry-run] <command> [<arguments>]
  flow.py --help

Commands (the contract of the git flow program a work branch is given, ./docs/guide/flow.md):
  type <branch>                  prints "permanent" or the branch's work type; a name of no type: refused
  check-create --by <who> --kind <kind> <branch>
                                 a work branch may be created; a permanent branch or a name of no type: refused
  start --repo <repo> --remote <remote> --kind <kind> <branch>
                                 prints "<base> <start sha> tip": the base of the branch's type and the tip it starts
                                 from, refs/remotes/<remote>/<base> in <repo> (an empty remote: refs/heads/<base>)
  check-commit --repo <repo> <branch> <base>
                                 the branch is a work branch and <base> is the base of its type
  check-push --repo <repo> [--locks] <branch> <remote ref> <remote sha> <local sha>
                                 never a force: the remote sha must be in the local one (either all zeros: a creation
                                 or a deletion); with --locks only refs/heads/<branch>, the branch itself, is pushed;
                                 the one command that reads no table: --table may be left out
  bind <launcher>                writes <launcher>, a Python file that runs this entry with --table <file> and its own
                                 arguments: the program to give a caller that runs the git flow with the five
                                 commands above and no table

The table, JSON, the only place the flow is written (unknown keys are refused):
  {"permanent": ["developer", "qa", "main"],
   "types": {"feat": "developer", "fix": "developer", "hotfix": "main"},
   "slug": "^[a-z0-9][a-z0-9._-]*$"}
  permanent  the branches that are never work branches
  types      each work branch type and its base, a permanent branch; a work branch is named <type>/<slug>
  slug       the regular expression the whole slug matches

--by and --kind are taken as the contract gives them; the table holds no rule on them. --dry-run: every command but
bind only reads and runs as usual; bind prints what it would write and writes nothing.

Exit: 0 yes; 1 refused (stderr "refused: <reason>"); 2 a usage or environment error (stderr "error: <reason>"): a
missing or invalid table, a wrong argument, a repository that is not one.

Examples:
  flow.py --table ~/scratch/flow.json type feat/billing-api        # prints feat
  flow.py --table ~/scratch/flow.json start --repo ~/scratch/acme --remote origin --kind project feat/billing-api
  flow.py --table ~/scratch/flow.json bind ~/scratch/git_flow.py       # then give ~/scratch/git_flow.py as the git flow
"""

import json
import os
import re
import subprocess
import sys

EXIT_OK, EXIT_REFUSED, EXIT_USAGE = 0, 1, 2
TABLE_KEYS = ('permanent', 'slug', 'types')
TYPE_NAME = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]*$')
SHA = re.compile(r'^[0-9a-f]{4,64}$')
ZERO = re.compile(r'^0+$')
# git's rules for a branch name (git check-ref-format), so a name git would refuse never gets a type.
BAD_REF = re.compile(r'(^|/)\.|\.\.|//|@\{|[\x00-\x20\x7f~^:?*\[\\]|\.lock(/|$)|[/.]$|^@$|^-')


class Refused(Exception):
    """A refusal: exit 1 with the reason."""


class Usage(Exception):
    """A usage or environment error: exit 2 with the reason."""


# ---------- The table ----------


def load_table(path):
    """The table at path, checked: {'permanent': [...], 'types': {type: base}, 'slug': compiled}. Raises Usage."""
    try:
        with open(path, encoding='utf-8') as handle:
            table = json.load(handle)
    except OSError as error:
        raise Usage(f'the table {path} cannot be read: {error.strerror or error}') from error
    except ValueError as error:
        raise Usage(f'the table {path} is not JSON: {error}') from error
    if not isinstance(table, dict):
        raise Usage(f'the table {path} is not a JSON object')
    unknown = sorted(set(table) - set(TABLE_KEYS))
    missing = [key for key in TABLE_KEYS if key not in table]
    if unknown or missing:
        said = [f'unknown key {", ".join(unknown)}'] if unknown else []
        said += [f'missing key {", ".join(missing)}'] if missing else []
        raise Usage(f'the table {path}: {"; ".join(said)} (keys: {", ".join(TABLE_KEYS)})')
    permanent, types, slug = table['permanent'], table['types'], table['slug']
    if not isinstance(permanent, list) or not permanent or not all(isinstance(p, str) for p in permanent):
        raise Usage(f'the table {path}: permanent is a non-empty list of branch names')
    if len(set(permanent)) != len(permanent):
        raise Usage(f'the table {path}: a permanent branch is listed twice')
    for name in permanent:
        if BAD_REF.search(name) or not name:
            raise Usage(f'the table {path}: {name!r} is not a branch name git accepts')
    if not isinstance(types, dict) or not types:
        raise Usage(f'the table {path}: types is a non-empty object of type and base')
    for name, base in types.items():
        if not TYPE_NAME.match(name):
            raise Usage(f'the table {path}: the type {name!r} is not a word ({TYPE_NAME.pattern})')
        if base not in permanent:
            raise Usage(f'the table {path}: the base of {name} ({base!r}) is not a permanent branch')
    if not isinstance(slug, str) or not slug:
        raise Usage(f'the table {path}: slug is a regular expression')
    try:
        compiled = re.compile(slug)
    except re.error as error:
        raise Usage(f'the table {path}: slug is not a regular expression: {error}') from error
    for name in permanent:
        if work_kind(types, compiled, name):
            raise Usage(f'the table {path}: the permanent branch {name} is also a work branch name')
    return {'permanent': list(permanent), 'types': dict(types), 'slug': compiled}


def work_kind(types, slug, branch):
    """The work type of branch when it is named <type>/<slug> by types and slug, else None."""
    kind, sep, rest = branch.partition('/')
    if not sep or kind not in types or not slug.fullmatch(rest) or BAD_REF.search(branch):
        return None
    return kind


def kind_of(table, branch):
    """'permanent', the work type of branch, or None for a name of no type."""
    if branch in table['permanent']:
        return 'permanent'
    return work_kind(table['types'], table['slug'], branch)


def work_type(table, branch):
    """The work type of branch; raises Refused for a permanent branch or a name of no type."""
    kind = kind_of(table, branch)
    if kind == 'permanent':
        raise Refused(f'{branch} is a permanent branch, never a work branch')
    if kind is None:
        raise Refused(f'{branch} has no type of the flow: {shape(table)}')
    return kind


def shape(table):
    """The shape of a work branch name, for a refusal."""
    return (
        f'a work branch is <type>/<slug>, type one of {", ".join(sorted(table["types"]))}, slug matching '
        f'{table["slug"].pattern}'
    )


# ---------- Git ----------


def git(repo, *args):
    """git -C repo args: (exit code, stdout stripped). git missing: Usage."""
    try:
        done = subprocess.run(
            ['git', '-C', repo, *args], capture_output=True, text=True, stdin=subprocess.DEVNULL, check=False
        )
    except OSError as error:
        raise Usage(f'git could not run: {error}') from error
    return done.returncode, done.stdout.strip()


def repository(repo):
    """repo, checked to be a git repository; raises Usage."""
    if not repo:
        raise Usage('--repo is required')
    if git(repo, 'rev-parse', '--git-dir')[0] != 0:
        raise Usage(f'{repo} is not a git repository')
    return repo


# ---------- The commands ----------


def options(args, names, flags=()):
    """Splits args into {option: value} for names, {flag: True} for flags, and the positional words. Any other word
    starting with -- is a usage error."""
    found, words, rest = {}, [], list(args)
    while rest:
        word = rest.pop(0)
        if word in flags:
            found[word] = True
        elif word in names:
            if not rest:
                raise Usage(f'{word} needs a value')
            found[word] = rest.pop(0)
        elif word.startswith('--'):
            raise Usage(f'unknown option {word}')
        else:
            words.append(word)
    return found, words


def positional(words, names):
    """The positional words, exactly as many as names; raises Usage."""
    if len(words) != len(names):
        raise Usage(f'expected {" ".join(f"<{n}>" for n in names)}, got {len(words)} word(s)')
    return words


def cmd_type(table, args):
    """type <branch>."""
    _, words = options(args, ())
    (branch,) = positional(words, ('branch',))
    kind = kind_of(table, branch)
    if kind is None:
        raise Refused(f'{branch} has no type of the flow: {shape(table)}')
    return [kind]


def cmd_check_create(table, args):
    """check-create --by <who> --kind <kind> <branch>."""
    _, words = options(args, ('--by', '--kind'))
    (branch,) = positional(words, ('branch',))
    work_type(table, branch)
    return []


def cmd_start(table, args):
    """start --repo <repo> --remote <remote> --kind <kind> <branch>."""
    found, words = options(args, ('--repo', '--remote', '--kind'))
    (branch,) = positional(words, ('branch',))
    base = table['types'][work_type(table, branch)]
    repo = repository(found.get('--repo', ''))
    remote = found.get('--remote', '')
    ref = f'refs/remotes/{remote}/{base}' if remote else f'refs/heads/{base}'
    code, sha = git(repo, 'rev-parse', '-q', '--verify', f'{ref}^{{commit}}')
    if code != 0 or not sha:
        raise Refused(f'no {ref} in {repo} to start {branch} from')
    return [f'{base} {sha} tip']


def cmd_check_commit(table, args):
    """check-commit --repo <repo> <branch> <base>."""
    _, words = options(args, ('--repo',))
    branch, base = positional(words, ('branch', 'base'))
    own = table['types'][work_type(table, branch)]
    if base != own:
        raise Refused(f'{branch} is based on {own}, not {base}')
    return []


def cmd_check_push(table, args):
    """check-push --repo <repo> [--locks] <branch> <remote ref> <remote sha> <local sha>."""
    found, words = options(args, ('--repo',), ('--locks',))
    branch, remote_ref, remote_sha, local_sha = positional(words, ('branch', 'remote ref', 'remote sha', 'local sha'))
    for sha in (remote_sha, local_sha):
        if not SHA.match(sha):
            raise Usage(f'{sha!r} is not a sha')
    repo = repository(found.get('--repo', ''))
    if found.get('--locks') and remote_ref != f'refs/heads/{branch}':
        raise Refused(f'with the locks only refs/heads/{branch} is pushed, never {remote_ref}')
    if not ZERO.match(remote_sha) and not ZERO.match(local_sha):
        code, _ = git(repo, 'merge-base', '--is-ancestor', remote_sha, local_sha)
        if code == 1:
            raise Refused(
                f'{remote_ref} on the remote ({remote_sha[:12]}) is not in what this push sends: a force push'
            )
        if code != 0:
            raise Refused(
                f'{remote_ref} on the remote ({remote_sha[:12]}) is not in {repo}: fetch it first, so the push is '
                f'judged; never pushed over'
            )
    return []


LAUNCHER = '''#!/usr/bin/env python3
"""The git flow program bound to one table, written by flow.py bind: runs the entry with --table and its arguments."""

import os
import sys

ENTRY = {entry!r}
TABLE = {table!r}

os.execv(sys.executable, [sys.executable, '-I', '-B', ENTRY, '--table', TABLE, *sys.argv[1:]])
'''


def cmd_bind(table_path, args, dry_run):
    """bind <launcher>: writes the launcher; returns the lines to print."""
    _, words = options(args, ())
    (target,) = positional(words, ('launcher',))
    text = LAUNCHER.format(entry=os.path.abspath(__file__), table=os.path.abspath(table_path))
    if os.path.lexists(target):
        if not os.path.isfile(target) or os.path.islink(target):
            raise Refused(f'{target} exists and is not a regular file: nothing written')
        with open(target, encoding='utf-8') as handle:
            if handle.read() == text:
                return [f'unchanged: {target}']
        raise Refused(f'{target} exists with other content: nothing written (remove it, or bind another path)')
    if not os.path.isdir(os.path.dirname(os.path.abspath(target))):
        raise Usage(f'the folder of {target} does not exist')
    if dry_run:
        return [f'would write: {target}', *text.rstrip('\n').splitlines()]
    with open(target, 'x', encoding='utf-8') as handle:
        handle.write(text)
    os.chmod(target, 0o755)
    return [f'wrote: {target}']


COMMANDS = {
    'type': cmd_type,
    'check-create': cmd_check_create,
    'start': cmd_start,
    'check-commit': cmd_check_commit,
    'check-push': cmd_check_push,
}


def main(argv):
    """Runs one command; returns its exit code."""
    table_path, dry_run, rest = None, False, list(argv)
    try:
        while rest and rest[0].startswith('-'):
            word = rest.pop(0)
            if word in ('--help', '-h'):
                print(__doc__.strip())
                return EXIT_OK
            if word == '--dry-run':
                dry_run = True
            elif word == '--table':
                if not rest:
                    raise Usage('--table needs a file')
                table_path = rest.pop(0)
            else:
                raise Usage(f'unknown option {word}')
        if not rest:
            raise Usage('a command is required (flow.py --help)')
        command, args = rest[0], rest[1:]
        if table_path is None and command != 'check-push':
            raise Usage('--table <file> is required')
        if command not in COMMANDS and command != 'bind':
            raise Usage(f'unknown command {command} (flow.py --help)')
        table = load_table(table_path) if table_path is not None else None
        lines = cmd_bind(table_path, args, dry_run) if command == 'bind' else COMMANDS[command](table, args)
    except Refused as error:
        print(f'refused: {error}', file=sys.stderr)
        return EXIT_REFUSED
    except Usage as error:
        print(f'error: {error}', file=sys.stderr)
        return EXIT_USAGE
    for line in lines:
        print(line)
    return EXIT_OK


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
