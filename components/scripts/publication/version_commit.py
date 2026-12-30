"""The version commit of a publication and the fixes made on it.

A promotion publishes the version commit its caller made, or that commit followed by fix commits in one line, made
inside the promotion by a person's decision: the branches and the tags go to the last of them. release_chain() tells
the version commit under a commit; released_entries() and require_entries() judge that the fixes are in the changelog,
in the section of the version published.

Alone:

    from publication.version_commit import release_chain, require_entries
    made, fixes = release_chain('/srv/acme', 'HEAD', 'origin/developer')   # the version commit, its fixes in order
    if fixes:
        require_entries('/srv/acme', 'CHANGELOG.md', made, fixes[-1])      # Refused when no entry was added
"""

import re

from .common import Refused, git, short
from .waydown import RELEASE

HEADING = re.compile(r'^##\s')
UNRELEASED = re.compile(r'^##\s+\[?unreleased\]?\s*$', re.I)


def release_chain(repo, sha, below=None):
    """(version commit, [fix commits, oldest first]) of sha: the nearest commit under it, itself included, whose subject
    is chore(release): ..., every commit after it with one parent; below, a commit whose history is left out. With no
    such commit, or a merge on the way: (sha, []), so sha is judged as the version commit it should be."""
    words = ['log', '--first-parent', '--format=%H%x00%P%x00%s', sha, *([f'^{below}'] if below else []), '--']
    fixes = []
    for line in git(repo, *words).stdout.splitlines():
        commit, parents, subject = line.split('\0', 2)
        if subject.startswith(RELEASE):
            return commit, fixes[::-1]
        if len(parents.split()) != 1:
            break
        fixes.append(commit)
    return sha, []


def newest_section(text):
    """The entry lines (- ...) of the newest section of a changelog, the first that is not Unreleased."""
    entries, inside = [], False
    for line in text.splitlines():
        if HEADING.match(line):
            if inside:
                break
            inside = not UNRELEASED.match(line)
        elif inside and line.lstrip().startswith('- '):
            entries.append(line.strip())
    return entries


def released_entries(repo, path, made, sha):
    """The entries the commits after the version commit made, up to sha, add to the newest section of a changelog."""

    def entries(at):
        """The entries of that section at a commit; none when the file is not there."""
        done = git(repo, 'show', f'{at}:{path}', ok=(0, 128))
        return newest_section(done.stdout) if done.returncode == 0 else []

    before = entries(made)
    return [entry for entry in entries(sha) if entry not in before]


def require_entries(repo, path, made, sha):
    """Refuses fixes made on a version commit with no entry of their own in the version the changelog releases."""
    if not released_entries(repo, path, made, sha):
        raise Refused(
            f'the fixes on the version commit {short(made)} are not in {path}: each fix of a promotion has its entry '
            'in the section of the version published, the newest one',
            [f'add the entry of each fix to that section of {path}, commit it on {short(sha)} and prove it again'],
        )
