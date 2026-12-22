#!/usr/bin/env python3
"""flow_bridge: the git flow program of a side, answering also the one question of workbranch it does not know.

Usage: flow_bridge.py --profile <file> <command> [args]

Every command goes to the program the profile's caller.programs.git_flow names, its output and exit code as they are;
but a start the program gives from before the adoption of the flow is refused where the profile's caller.pre_adoption is
refuse, naming the branch and the base the repository lacks.

check-push --repo <repo> [--locks] <branch> <remote ref> <remote sha> <local sha>, answered here: a push that would
rewrite what the remote holds is refused (never a force), and so is a remote sha the repository does not have (fetch it
first); with --locks (a session), every ref but refs/heads/<branch>. Zeros stand for no commit on that side.
Exit: the program's; for check-push 0 accepted, 1 refused, 2 a usage error.
"""

import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import caller  # noqa: E402

SHA = re.compile(r'[0-9a-f]{40}([0-9a-f]{24})?')
ZERO = re.compile(r'0+')


def check_push(args):
    """The verdict of one pushed ref: raises caller.Usage or caller.Refused, returns None when it is accepted."""
    words, repo, locks = list(args), None, False
    while words and words[0].startswith('--'):
        option = words.pop(0)
        if option == '--locks':
            locks = True
        elif option == '--repo' and words:
            repo = words.pop(0)
        else:
            raise caller.Usage(f'check-push: unknown option or no value: {option}')
    if repo is None or len(words) != 4:
        raise caller.Usage('check-push --repo <repo> [--locks] <branch> <remote ref> <remote sha> <local sha>')
    branch, ref, remote, local = words
    for sha in (remote, local):
        if not SHA.fullmatch(sha):
            raise caller.Usage(f'not a sha: {sha}')
    if locks and ref != f'refs/heads/{branch}':
        raise caller.Refused(f'only refs/heads/{branch} is pushed from here, never {ref}')
    if ZERO.fullmatch(remote) or ZERO.fullmatch(local):
        return
    done = subprocess.run(['git', '-C', repo, 'merge-base', '--is-ancestor', remote, local], capture_output=True,
                          stdin=subprocess.DEVNULL, check=False)  # fmt: skip
    if done.returncode == 1:
        raise caller.Refused(f'{ref} on the remote ({remote[:12]}) is not in what this push sends: never forced')
    if done.returncode != 0:
        raise caller.Refused(f'{ref} on the remote ({remote[:12]}) is not in {repo}: fetch it first; never pushed over')


def adopted_start(words, args):
    """The program's own answer to start (its words and the args), its exit code returned; raises caller.Refused for
    one that comes from before the adoption."""
    done = subprocess.run([*words, *args], capture_output=True, text=True, stdin=subprocess.DEVNULL, check=False)
    if done.returncode == 0 and done.stdout.split()[2:3] == ['pre-adoption']:
        branch = args[-1]
        asked = subprocess.run([*words, 'base', branch], capture_output=True, text=True, stdin=subprocess.DEVNULL,
                               check=False)  # fmt: skip
        base = asked.stdout.strip() or 'its base'
        raise caller.Refused(f'{branch} starts from {base}, and the repository has no {base}')
    sys.stdout.write(done.stdout)
    sys.stderr.write(done.stderr)
    return done.returncode


def main(argv):
    """Answers check-push and, where the profile refuses it, a start from before the adoption; becomes the side's
    program for any other command."""
    try:
        if len(argv) < 3 or argv[0] != '--profile':
            raise caller.Usage('flow_bridge.py --profile <file> <command> [args]')
        profile = caller.Profile(argv[1])
        words = [sys.executable, '-I', '-B', profile.program('git_flow')]
        if argv[2] == 'check-push':
            check_push(argv[3:])
            return 0
        if argv[2] == 'start' and profile.caller.get('pre_adoption') == 'refuse':
            return adopted_start(words, argv[2:])
    except caller.Usage as error:
        print(f'error: {error}', file=sys.stderr)
        return 2
    except caller.Refused as error:
        print(f'refused: {error}', file=sys.stderr)
        return 1
    sys.stdout.flush()
    os.execv(sys.executable, [*words, *argv[2:]])


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
