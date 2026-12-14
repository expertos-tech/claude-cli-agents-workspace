"""Which items of a status reached the next one: those whose recorded commits every repository named holds.

An item records its commits in its field "repos": [{"name": <repository name>, "sha": <commit>}]. reached <status>
--at <repository>=<rev>,... answers, for each kind with that status, the items of the status right before it in the
kind's statuses (the configuration's order) that record at least one commit, every one of them in a repository named
by --at, and each held by the rev given (an ancestor of it, or the rev itself).

A repository is named by its name or its path: the repository's own name (the global --repo-name, else the name of
the folder of the git repository holding the data root) stands for that repository; any other value is the path of a
git repository, named by its folder's name.

--left: each item of the status before it that is not reached is told too, with why it stays (stays). --in <commit>:
the index as that commit holds it (its index.json files read from git objects), not the files on disk.
"""

import os
import subprocess

from . import common, shape, store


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
    return stays(item, at) is None


def stays(item, at):
    """Why an item is not covered by at (covered), or None when it is: no commit recorded, a recorded entry that is
    not {name, sha}, a repository --at does not name, or a rev that does not hold the recorded commit."""
    repos = item.get('repos')
    if not isinstance(repos, list) or not repos:
        return 'it records no commit (repos)'
    for entry in repos:
        if not isinstance(entry, dict) or not isinstance(entry.get('name'), str) or not isinstance(entry.get('sha'),
                                                                                                   str):
            return 'its repos are not {name, sha} entries'
        if entry['name'] not in at:
            return f'--at names no {entry["name"]}, where its commit {entry["sha"][:12]} is'
        path, rev = at[entry['name']]
        if not holds(path, entry['sha'], rev):
            return f'{entry["name"]} at {rev[:12]} does not hold its commit {entry["sha"][:12]}'
    return None


def indexes_in(root, rev):
    """{collection index path: its data} of the data root as the commit rev holds it (git objects only). Raises a
    usage error when the data root is in no git work tree, rev names no commit, or an index there is not well
    formed."""
    code, prefix = git(root, 'rev-parse', '--show-prefix')
    top = git(root, 'rev-parse', '--show-toplevel')[1]
    if code != 0 or not top:
        raise common.usage(f'--in reads the index from git: the data root is in no git work tree: {root}')
    code, sha = git(top, 'rev-parse', '--verify', '--quiet', f'{rev}^{{commit}}')
    if code != 0:
        raise common.usage(f'--in: not a commit: {rev}')
    found, problems = shape.indexes_at(top, sha, prefix)
    if problems:
        raise common.usage('; '.join(p.removeprefix('FAIL shape: ') for p in problems))
    return found


def below_of(cfg, status):
    """{kind: the status right before status} of each kind that has status after another. A usage error when none
    has."""
    below = {}
    for kind in cfg.kinds:
        statuses = cfg.statuses(kind)
        if status in statuses and statuses.index(status) > 0:
            below[kind] = statuses[statuses.index(status) - 1]
    if not below:
        raise common.usage(f'{status} is no status after another of any kind')
    return below


def reached(root, cfg, status, at):
    """The items of the status right before status, in each kind that has it, covered by at; sorted by kind and
    name. A status of no kind, or only the first of each: a usage error."""
    return judged(root, cfg, status, at)[0]


def judged(root, cfg, status, at, rev=None):
    """(the items reached, [(an item left, why it stays)]) of the status right before status, each sorted by kind and
    name; rev: the index as that commit holds it (indexes_in), else the files of the data root."""
    below = below_of(cfg, status)
    indexes = indexes_in(root, rev) if rev else store.load_all(root)
    items = [i for _, i in store.items_of(indexes) if below.get(i['kind']) == i['status']]
    found, left = [], []
    for item in sorted(items, key=lambda i: (i['kind'], i['name'])):
        why = stays(item, at)
        if why is None:
            found.append(item)
        else:
            left.append((item, why))
    return found, left
