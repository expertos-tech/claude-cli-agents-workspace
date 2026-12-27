"""What the remote holds: its branches and its tags, read with one ls-remote within a time limit.

remote_refs() and read_remote() read every branch tip and tag (a flow with no remote: the local ones, with no network);
remote_state() reads the tips of the chain's branches and the tags, fetching their objects first when asked, and gives
the remote as it was before a publication left halfway (state.HALFWAY); remote_objects() reads every ref with the object
it holds; fetch_from() fetches the commit of --ref from another path (--from).

Alone:

    from publication.flow import load_flow
    from publication.remote import remote_state
    flow = load_flow('/srv/acme', '/srv/acme-flow.json')
    state = remote_state('/srv/acme', flow, True, 120)
    print(state['heads'], sorted(state['tags']))
"""

import shlex

from .common import Usage, git, git_network, has_commit, short
from .record import as_before
from .state import HALFWAY, KNOWN


def local_refs(repo):
    """The lines ls-remote would give for the repository itself: every local branch and tag, an annotated tag twice
    (its object, then the commit it points to, as <tag>^{})."""
    out = git(repo, 'for-each-ref', '--format=%(objectname) %(refname) %(*objectname)', 'refs/heads', 'refs/tags')
    lines = []
    for row in out.stdout.splitlines():
        sha, ref, peeled = (row.split(' ') + [''])[:3]
        lines.append(f'{sha}\t{ref}')
        if peeled:
            lines.append(f'{peeled}\t{ref}^{{}}')
    return lines


def remote_refs(repo, flow, timeout):
    """Every branch tip and every tag of the remote, read with one ls-remote within timeout seconds (a flow with no
    remote: the local branches and tags, read with no network call): the heads and the tags, two dicts of a name and
    its commit (an annotated tag given by the commit it points to), and the tag refs as they are, a dict of a name and
    (the object the ref holds, whether it is annotated)."""
    heads, tags, peeled = {}, {}, {}
    lines = (
        local_refs(repo)
        if flow['local']
        else git_network(repo, timeout, 'ls-remote', '--heads', '--tags', flow['remote']).stdout.splitlines()
    )
    for line in lines:
        sha, _, ref = line.partition('\t')
        if ref.startswith('refs/heads/'):
            heads[ref[len('refs/heads/') :]] = sha
        elif ref.startswith('refs/tags/') and ref.endswith('^{}'):
            peeled[ref[len('refs/tags/') : -3]] = sha
        elif ref.startswith('refs/tags/'):
            tags[ref[len('refs/tags/') :]] = sha
    objects = {name: (obj, name in peeled) for name, obj in tags.items()}
    tags.update(peeled)
    KNOWN.clear()
    KNOWN.update(tags)
    return heads, tags, objects


def read_remote(repo, flow, timeout):
    """Every branch tip and every tag of the remote, read with one ls-remote within timeout seconds (no remote: the
    local ones): two dicts of a name and its commit, an annotated tag given by the commit it points to."""
    heads, tags, _objects = remote_refs(repo, flow, timeout)
    return heads, tags


def remote_state(repo, flow, fetch, timeout):
    """The tips of the chain's branches and the tags on the remote, read with ls-remote; with fetch, the branches'
    objects are fetched first, otherwise they must be in the repository already; each call within timeout seconds. No
    remote: the local branches and tags, nothing fetched."""
    remote, branches = flow['remote'], flow['branches']
    if fetch and not flow['local']:
        git_network(repo, timeout, 'fetch', '--quiet', '--no-tags', remote, *[f'refs/heads/{b}' for b in branches])
    heads, tags, objects = remote_refs(repo, flow, timeout)
    if HALFWAY.get('record') and not flow['local']:
        heads, tags, objects = as_before(HALFWAY['record'], heads, tags, objects)
        KNOWN.clear()
        KNOWN.update(tags)
    missing = [b for b in branches if b not in heads]
    if missing:
        raise Usage(f'the remote {remote} holds no branch {", ".join(missing)}')
    for branch in branches:
        if git(repo, 'cat-file', '-e', f'{heads[branch]}^{{commit}}', ok=(0, 1, 128)).returncode:
            raise Usage(
                f'{remote}/{branch} {short(heads[branch])} is not in the repository: '
                f'run git -C {shlex.quote(repo)} fetch {remote} first'
            )
    return {'heads': {b: heads[b] for b in branches}, 'tags': tags, 'objects': objects, 'all': heads}


def remote_objects(repo, remote, timeout):
    """Every branch and tag on the remote, by full ref name, each with the object it holds (a tag: the tag object),
    read with one ls-remote within timeout seconds."""
    found = {}
    for line in git_network(repo, timeout, 'ls-remote', '--heads', '--tags', remote).stdout.splitlines():
        sha, _, ref = line.partition('\t')
        if not ref.endswith('^{}'):
            found[ref] = sha
    return found


def fetch_from(args):
    """--from: the commit --ref names in that path, fetched into <repo> through git_network() (a local fetch, within
    --timeout) unless <repo> holds it already; its id. A dry run fetches nothing: the commit must be in <repo>."""
    path, repo = args.from_path, args.repo
    found = git(path, 'rev-parse', '--verify', '--quiet', f'{args.ref}^{{commit}}', ok=(0, 1, 128))
    if found.returncode:
        raise Usage(f'--ref {args.ref}: no such commit in --from {path}')
    sha = found.stdout.strip()
    if has_commit(repo, sha):
        return sha
    if args.dry_run:
        raise Usage(
            f'--ref {short(sha)} of --from {path} is not in the repository and a dry run fetches nothing: '
            f'run git -C {shlex.quote(repo)} fetch {shlex.quote(path)} {sha} first'
        )
    git_network(repo, args.timeout, 'fetch', '--quiet', '--no-tags', path, sha)
    if not has_commit(repo, sha):
        raise Usage(f'--from {path}: the fetch did not bring {short(sha)} into the repository')
    print(f'fetched {short(sha)} from {path}')
    return sha
