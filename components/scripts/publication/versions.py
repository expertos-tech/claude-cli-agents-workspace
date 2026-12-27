"""The version of a publication and its tag: the changelog's version and the flow's tag templates.

version_at() reads the version of the changelog at a commit (refused while entries wait under an Unreleased heading);
next_tag() is the tag of a publication of that version on a branch, refused for a version not newer than the last
released one; tags_of() gives the tags of a publication, the caller's (--tag) or the template's; carried() refuses a
commit that carries another branch's work.

Alone:

    from publication.flow import load_flow
    from publication.remote import remote_state
    from publication.versions import dotted, next_tag, version_at
    flow = load_flow('/srv/acme', '/srv/acme-flow.json')
    state = remote_state('/srv/acme', flow, True, 120)
    version = version_at('/srv/acme', flow, state['heads']['developer'])
    print(dotted(version), next_tag(flow, state['tags'], 'qa', version))   # 1.2.0 v1.2.0-rc.1
"""

import re

from .common import Refused, commits, git, short
from .descent import is_descent
from .flow import tag_name
from .merges import took
from .tags import caller_tags

VERSION_HEADING = re.compile(r'^##\s+\[?v?(\d+)\.(\d+)\.(\d+)\]?(?:\s|$)')
UNRELEASED_HEADING = re.compile(r'^##\s+\[?unreleased\]?\s*$', re.I)


def carried(repo, flow, heads, sha, target, above=()):
    """Refuses a --ref sha that carries another branch's work: a commit of a branch below target on the chain that
    target lacks (a commit target took by a squash merge is not lacked, took); above: the branches whose commits the
    ref may hold (down --into: the branches above it). The lowest such branch is named."""
    chain = flow['branches']
    lacked = set(git(repo, 'rev-list', sha, '--not', heads[target], *[heads[b] for b in above]).stdout.split())
    for lower in chain[: chain.index(target)] if lacked else []:
        theirs = lacked & set(git(repo, 'rev-list', heads[lower], '--not', heads[target]).stdout.split())
        found = [c for c in sorted(theirs) if not took(repo, c, heads[target])]
        if found:
            raise Refused(
                f'--ref carries {commits(len(found))} of {lower} that {target} lacks; nothing published',
                [
                    f'build --ref on {flow["remote"]}/{target} ({short(heads[target])}) with its own commits '
                    f'only, prove it and run {"fix" if not above else "down"} again'
                ],
            )


def version_at(repo, flow, sha):
    """The version of the changelog at sha: its first version heading. Entries under an Unreleased section above it are
    refused: the version must be cut first."""
    path = flow['changelog']
    done = git(repo, 'show', f'{sha}:{path}', ok=(0, 128))
    if done.returncode:
        raise Refused(f'{path} does not exist at {short(sha)}: the version is taken from it')
    unreleased, entries = False, False
    for line in done.stdout.splitlines():
        match = VERSION_HEADING.match(line)
        if match:
            if entries:
                raise Refused(f'{path} at {short(sha)} has entries under Unreleased: cut its version first')
            return tuple(int(part) for part in match.groups())
        if UNRELEASED_HEADING.match(line):
            unreleased = True
        elif line.startswith('## '):
            unreleased = False
        elif unreleased and line.strip() and not line.startswith('#'):
            entries = True
    if entries:
        raise Refused(f'{path} at {short(sha)} has entries under Unreleased: cut its version first')
    raise Refused(f'{path} at {short(sha)} has no version heading (## X.Y.Z)')


def dotted(version):
    """'1.2.3'."""
    return '.'.join(map(str, version))


def released(flow, tags):
    """The released versions: the tags of the last branch's template, when it has no {n}; a descent tag never."""
    template = flow['tags'].get(flow['branches'][-1])
    if not template or '{n}' in template:
        return []
    pattern = re.compile('^' + re.escape(template).replace(re.escape('{version}'), r'(\d+)\.(\d+)\.(\d+)') + '$')
    names = [name for name in tags if not is_descent(flow, name)]
    return sorted(tuple(int(p) for p in m.groups()) for m in map(pattern.match, names) if m)


def next_tag(flow, tags, branch, version):
    """The tag of a publication of version on branch, or None when the branch has no template. A version not newer
    than the last released one is refused."""
    done = released(flow, tags)
    if done and version <= done[-1]:
        raise Refused(
            f'version {dotted(version)} is not newer than the released {dotted(done[-1])}: '
            f'cut a new version in {flow["changelog"]}'
        )
    template = flow['tags'].get(branch)
    if not template:
        return None
    if '{n}' not in template:
        name = tag_name(template, dotted(version), 0)
        if name in tags and not is_descent(flow, name):
            raise Refused(
                f'the tag {name} already exists on {flow["remote"]}: cut a new version in {flow["changelog"]}'
            )
        return name
    head = re.escape(template.replace('{version}', dotted(version))).replace(re.escape('{n}'), r'(\d+)')
    names = [name for name in tags if not is_descent(flow, name)]
    used = [int(m.group(1)) for m in map(re.compile(f'^{head}$').match, names) if m]
    return tag_name(template, dotted(version), max(used, default=0) + 1)


def tags_of(args, flow, state, branch, sha):
    """The tags of a publication of sha on branch: with --tag, the caller's, checked (caller_tags), and no version
    read; otherwise the template's of branch for the version of the changelog at sha. Returns the tags to push, those
    the remote holds already, the local tag objects reused, and the words of the publication's line (its version, or
    its tags)."""
    if args.tag:
        push, present, reuse = caller_tags(args.repo, flow, state, args.tag, sha)
        return push, present, reuse, 'tags ' + ' '.join(args.tag)
    version = version_at(args.repo, flow, sha)
    tag = next_tag(flow, state['tags'], branch, version)
    return ([(tag, sha)] if tag else []), [], {}, f'version {dotted(version)}'
