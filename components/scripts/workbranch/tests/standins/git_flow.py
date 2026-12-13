"""Stand-in of the git flow program the work branch libraries are given (git_flow): it answers the five commands the
package asks, with a small flow of its own. Tests only; it is no git flow of any repository.

The flow of the stand-in: developer, qa, main and master are permanent; a work branch is <type>/<slug>, type one of
WORK_TYPES and slug lowercase; every work branch starts from developer. Exit codes: 0 yes, 1 refused (stderr
"refused: <reason>"), 2 a usage error.

  type <branch>                                         prints permanent or the work type; no type: refused
  check-create --by <who> --kind <kind> <branch>        a work branch may be created; a permanent or no type: refused
  start --repo <repo> --remote <remote> --kind <kind> <branch>
                                                        prints "<base> <start sha> tip": the base, its tip on the
                                                        remote's tracking ref (no remote: the local base branch)
  check-commit --repo <repo> <branch> <base>            the branch is a work branch and base is its base
  check-push --repo <repo> [--locks] <branch> <remote ref> <remote sha> <local sha>
                                                        never a force (a remote sha not in the local one); with
                                                        --locks only refs/heads/<branch>
"""

import re
import subprocess
import sys

PERMANENT = ('developer', 'qa', 'main', 'master')
WORK_TYPES = ('feat', 'fix', 'docs', 'chore', 'refactor', 'test', 'perf', 'build', 'ci', 'style')
WORK = re.compile(r'^(' + '|'.join(WORK_TYPES) + r')/[a-z0-9][a-z0-9._/-]*$')
BASE = 'developer'
ZERO = re.compile(r'^0+$')


class Refused(Exception):
    """A refusal: exit 1 with the reason."""


def kind_of(branch):
    """'permanent', the work type, or None for a name of no type."""
    if branch in PERMANENT:
        return 'permanent'
    found = WORK.match(branch)
    return found.group(1) if found else None


def work_type(branch):
    """The work type of the branch; raises Refused for a permanent branch or a name of no type."""
    kind = kind_of(branch)
    if kind == 'permanent':
        raise Refused(f'{branch} is a permanent branch, never a work branch')
    if kind is None:
        raise Refused(f'{branch} has no type of the flow (<type>/<slug>, type one of {", ".join(WORK_TYPES)})')
    return kind


def git(repo, *args):
    """git -C repo args: (exit code, stdout stripped)."""
    done = subprocess.run(['git', '-C', repo, *args], capture_output=True, text=True, check=False)
    return done.returncode, done.stdout.strip()


def options(args, names, flags=()):
    """Splits args into {option: value} for names, {flag: True} for flags, and the positional words."""
    found, words, rest = {}, [], list(args)
    while rest:
        word = rest.pop(0)
        if word in flags:
            found[word] = True
        elif word in names:
            if not rest:
                raise ValueError(f'{word} needs a value')
            found[word] = rest.pop(0)
        else:
            words.append(word)
    return found, words


def main(argv):
    """Runs one command; returns its exit code."""
    if not argv:
        print('usage: git_flow.py <command> ...', file=sys.stderr)
        return 2
    command, args = argv[0], argv[1:]
    try:
        if command == 'type':
            kind = kind_of(args[0]) if len(args) == 1 else ''
            if kind == '':
                raise ValueError('type takes one branch')
            if kind is None:
                raise Refused(f'{args[0]} has no type of the flow')
            print(kind)
        elif command == 'check-create':
            _, words = options(args, ('--by', '--kind'))
            work_type(words[0])
        elif command == 'start':
            found, words = options(args, ('--repo', '--remote', '--kind'))
            work_type(words[0])
            remote = found.get('--remote', '')
            ref = f'refs/remotes/{remote}/{BASE}' if remote else f'refs/heads/{BASE}'
            code, sha = git(found['--repo'], 'rev-parse', '-q', '--verify', f'{ref}^{{commit}}')
            if code != 0 or not sha:
                raise Refused(f'no {ref} to start {words[0]} from')
            print(f'{BASE} {sha} tip')
        elif command == 'check-commit':
            _, words = options(args, ('--repo',))
            branch, base = words
            work_type(branch)
            if base != BASE:
                raise Refused(f'{branch} is based on {BASE}, not {base}')
        elif command == 'check-push':
            found, words = options(args, ('--repo',), ('--locks',))
            branch, remote_ref, remote_sha, local_sha = words
            if found.get('--locks') and remote_ref != f'refs/heads/{branch}':
                raise Refused(f'with the locks only refs/heads/{branch} is pushed, never {remote_ref}')
            if not ZERO.match(remote_sha) and not ZERO.match(local_sha):
                code, _ = git(found['--repo'], 'merge-base', '--is-ancestor', remote_sha, local_sha)
                if code != 0:
                    raise Refused(f'{remote_ref} on the remote is not in what this push sends: a force push')
        else:
            raise ValueError(f'unknown command: {command}')
    except Refused as error:
        print(f'refused: {error}', file=sys.stderr)
        return 1
    except (ValueError, IndexError, KeyError) as error:
        print(f'error: {error or "wrong arguments"}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
