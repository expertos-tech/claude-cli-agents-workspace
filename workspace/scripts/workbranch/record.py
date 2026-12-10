"""The record of a work branch, kept in its path's own git configuration file, in the branch's native section.

A work branch path holds one local branch, the work branch: open deletes every other one. Its record is
branch.<name>.<key> of that path's .git/config (git config --local), so whoever has the path reads it, with no
prefix of a workspace or of a maintenance:

- base      the permanent branch it starts from and enters, as the git flow gave it at open.
- pushed    the sha this path pushed last: the lease of a start over.
- session   the Claude Code session that owns it (CLAUDE_CODE_SESSION_ID at open or resume).
- leave     the checks of what may not leave in a push (leave.CHECKS), as a JSON list.
- scanner   the command of the secret scan, as a JSON list (argv); leave runs it with the path and the range.
- kind      the kind of its repository in the git flow (project or custom).
- source    the repository it was cloned from, as the caller gave it (a path), when the caller records it.
"""

import json

from . import common

KEYS = ('base', 'pushed', 'session', 'leave', 'scanner', 'kind', 'source')
JSON_KEYS = ('leave', 'scanner')


class NotAWorkBranch(common.Refused):
    """A path that is no work branch path: no repository, or not exactly one local branch."""


def branch_of(path):
    """The work branch of a path: its one local branch. Raises NotAWorkBranch for a folder that is no repository or
    holds no branch, or more than one."""
    done = common.git(path, 'for-each-ref', '--format=%(refname:short)', 'refs/heads', check=False)
    if done.returncode != 0:
        raise NotAWorkBranch(f'not a repository: {path}')
    names = [line for line in done.stdout.splitlines() if line]
    if len(names) != 1:
        found = ', '.join(names) or 'none'
        raise NotAWorkBranch(f'not a work branch path (one local branch expected, found: {found}): {path}')
    return names[0]


def read(path):
    """The record of the work branch at path: {'branch': <name>, <key>: <value or None>...}, the JSON keys decoded
    (an unreadable one is None)."""
    branch = branch_of(path)
    record = {'branch': branch}
    for key in KEYS:
        done = common.git(path, 'config', '--local', '--get', f'branch.{branch}.{key}', check=False)
        value = done.stdout.strip() if done.returncode == 0 else None
        if value is not None and key in JSON_KEYS:
            try:
                value = json.loads(value)
            except ValueError:
                value = None
        record[key] = value
    return record


def write(path, **fields):
    """Writes the given keys of the record of the work branch at path (a value None removes the key). Raises
    common.Usage for a key outside KEYS."""
    branch = branch_of(path)
    for key, value in fields.items():
        if key not in KEYS:
            raise common.Usage(f'not a key of the record: {key}')
        name = f'branch.{branch}.{key}'
        if value is None:
            common.git(path, 'config', '--local', '--unset-all', name, check=False)
            continue
        text = json.dumps(value) if key in JSON_KEYS else str(value)
        common.git(path, 'config', '--local', name, text)
