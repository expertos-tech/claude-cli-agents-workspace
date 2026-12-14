"""Which items of a status reached the next one: those whose recorded commits every repository named holds.

An item records its commits in its field "repos": [{"name": <repository name>, "sha": <commit>}]. reached <status>
--at <repository>=<rev>,... answers, for each kind with that status, the items of the status right before it in the
kind's statuses (the configuration's order) that record at least one commit, every one of them in a repository named
by --at, and each held by the rev given (an ancestor of it, or the rev itself).

A repository is named by its name or its path: the repository's own name (the global --repo-name, else the name of
the folder of the git repository holding the data root) stands for that repository; any other value is the path of a
git repository, named by its folder's name.
"""

import os
import subprocess

from . import common, store


def git(path, *args):
    """git -C path args: (exit code, stdout stripped)."""
    done = subprocess.run(['git', '-C', path, *args], capture_output=True, text=True, check=False)
    return done.returncode, done.stdout.strip()


def own_repository(root, own_name=None):
    """(name, path) of the git repository holding the data root; None when it is in none."""
    code, top = git(root, 'rev-parse', '--show-toplevel')
    if code != 0 or not top:
        return None
    return own_name or os.path.basename(top), top


def parse_at(text, root, own_name=None):
    """{repository name: (its path, the full sha of its rev)} of --at <repository>=<rev>[,...]. Raises a usage error
    for a malformed pair, a repository that is not one, a rev it does not have, a name given twice."""
    own = own_repository(root, own_name)
    found = {}
    for pair in [p for p in text.split(',') if p]:
        repo, equal, rev = pair.partition('=')
        if not equal or not repo or not rev:
            raise common.usage(f'--at: not <repository>=<rev>: {pair}')
        if own and repo == own[0]:
            name, path = own
        else:
            path = repo
            code, top = git(path, 'rev-parse', '--show-toplevel') if os.path.isdir(path) else (1, '')
            if code != 0:
                raise common.usage(f'--at: {repo} is neither {own[0] if own else "the own repository"} nor a git '
                                   'repository')  # fmt: skip
            name = own_name if own and top == own[1] and own_name else os.path.basename(top)
            path = top
        code, sha = git(path, 'rev-parse', '--verify', '--quiet', f'{rev}^{{commit}}')
        if code != 0:
            raise common.usage(f'--at: {name} has no commit {rev}')
        if name in found:
            raise common.usage(f'--at: {name} is given twice')
        found[name] = (path, sha)
    if not found:
        raise common.usage('reached needs --at <repository>=<rev>[,...]')
    return found


def holds(path, sha, rev):
    """Whether the commit sha is rev or an ancestor of it in the repository at path."""
    return git(path, 'merge-base', '--is-ancestor', sha, rev)[0] == 0


def covered(item, at):
    """Whether every commit the item records is held by the rev of its repository in at (at least one recorded)."""
    repos = item.get('repos')
    if not isinstance(repos, list) or not repos:
        return False
    for entry in repos:
        if not isinstance(entry, dict) or entry.get('name') not in at or not isinstance(entry.get('sha'), str):
            return False
        path, rev = at[entry['name']]
        if not holds(path, entry['sha'], rev):
            return False
    return True


def reached(root, cfg, status, at):
    """The items of the status right before status, in each kind that has it, covered by at; sorted by kind and
    name. A status of no kind, or only the first of each: a usage error."""
    below = {}
    for kind in cfg.kinds:
        statuses = cfg.statuses(kind)
        if status in statuses and statuses.index(status) > 0:
            below[kind] = statuses[statuses.index(status) - 1]
    if not below:
        raise common.usage(f'{status} is no status after another of any kind')
    items = [i for _, i in store.items_of(store.load_all(root)) if below.get(i['kind']) == i['status']]
    return [i for i in sorted(items, key=lambda i: (i['kind'], i['name'])) if covered(i, at)]
