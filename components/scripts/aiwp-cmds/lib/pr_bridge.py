#!/usr/bin/env python3
"""pr_bridge: the program the publication component runs for a protected branch (publication.py --pull-request),
the same for both sides: it opens the pull request by the program the profile names, caller.publication.pull_request
(an argv with gh's interface; default ["gh"]), as the git flow of today does with gh.

Usage:
  pr_bridge.py --profile <file> <repo> <side branch> <branch> <title>

It runs, in <repo>, with no input: <argv> pr create --base <branch> --head <side branch> --title <title> --body <body>,
the body saying why the pull request is open and that nothing is tagged before its merge. Its output (the pull
request's address) goes to stdout, which publication.py shows on stderr. The time limit is publication.py's.
Exit: the program's own (0 the pull request opened); 1 the program could not start; 2 a usage error.
"""

import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import caller  # noqa: E402

DEFAULT = ['gh']


def body(side, branch, title):
    """The text of the pull request: what it carries and why it is open."""
    return (
        f'{title}, from {side}: opened because the remote refused the direct push of {branch}, a protected branch. '
        'Nothing is tagged before its merge; the same command, run again once it is merged, tags the tree it merged '
        'and deletes the side branch.'
    )


def words_of(profile):
    """The argv of the pull-request program of the profile, its placeholders filled."""
    given = profile.section('publication').get('pull_request') or DEFAULT
    return profile.argv(given)


def parse(argv):
    """(profile file, repo, side branch, branch, title); raises Usage for anything else."""
    if len(argv) != 6 or argv[0] != '--profile' or not all(argv[1:]):
        raise caller.Usage('usage: pr_bridge.py --profile <file> <repo> <side branch> <branch> <title> (--help)')
    if not os.path.isabs(argv[2]) or not os.path.isdir(argv[2]):
        raise caller.Usage(f'<repo> is an absolute path of a folder: {argv[2]}')
    return argv[1], argv[2], argv[3], argv[4], argv[5]


def main(argv):
    """Opens one pull request; returns the exit code."""
    if argv[:1] in (['--help'], ['-h']):
        print(__doc__, end='')
        return 0
    try:
        file, repo, side, branch, title = parse(argv)
        words = words_of(caller.Profile(file))
    except caller.Usage as error:
        print(f'error: {error}', file=sys.stderr)
        return 2
    command = [*words, 'pr', 'create', '--base', branch, '--head', side, '--title', title,
               '--body', body(side, branch, title)]  # fmt: skip
    try:
        return subprocess.run(command, cwd=repo, stdin=subprocess.DEVNULL, check=False).returncode
    except OSError as error:
        print(f'error: cannot run {words[0]}: {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
