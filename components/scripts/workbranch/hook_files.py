"""The files of the git hooks of a work branch path: what each one holds, and whether git runs it unchanged.

A hook is a one-line bash script that execs a command the caller gives (an argv) with the hook name, the path and git's
own arguments. hooks.install writes them; push asks in_force whether the pre-push one judges what leaves.
"""

import os
import shlex

from . import common

HOOKS = {
    'pre-commit': 'the commit lock of the git flow',
    'post-commit': 'pushes the work branch after each commit',
    'post-merge': 'pushes the work branch after a merge or a pull',
    'post-rewrite': 'pushes the work branch at the end of a rebase',
    'pre-push': 'refuses a force and, in a session, any ref but the own branch; checks what leaves',
}


def text(name, command):
    """The whole text of the hook name (one of HOOKS) that execs command (an argv list)."""
    quoted = ' '.join(shlex.quote(part) for part in command)
    return (f'#!/usr/bin/env bash\n# Written by workbranch.hooks.install: {HOOKS[name]}.\n'
            f'exec {quoted} {name} "$(git rev-parse --show-toplevel)" "$@"\n')  # fmt: skip


def in_force(path, name, command):
    """Whether git, in path, runs for the hook name a file with exactly the text of that hook for command: the file git
    itself names (rev-parse --git-path, which follows core.hooksPath wherever it is set), executable, not one byte
    changed. False when anything differs or cannot be read."""
    if not command:
        return False
    file = common.out(path, 'rev-parse', '--git-path', f'hooks/{name}', check=False)
    if not file:
        return False
    file = os.path.join(path, file)
    try:
        with open(file, 'rb') as handle:
            held = handle.read()
    except OSError:
        return False
    return held == text(name, command).encode() and os.access(file, os.X_OK)
