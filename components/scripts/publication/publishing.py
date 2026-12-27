"""The publication itself: the branch updates and the tags, printed, then pushed in one atomic push.

publish() prints each branch update and tag and, but with dry, pushes them in one atomic push, never forced, then
fetches the remote (a remote that takes no atomic push: one ref at a time, push.one_ref_at_a_time(); a protected branch:
the route the caller gives, or the refusal); a flow with no remote moves the local refs instead (publish_local,
local_trees). PENDING and HELD are the answers of a route that left the publication to a pull request.

Alone:

    from publication.flow import load_flow
    from publication.publishing import publish
    flow = load_flow('/srv/acme', '/srv/acme-flow.json')
    publish('/srv/acme', flow, [('qa', '1a2b3c4...', '3f2a9c1...', 'fast-forward to developer')],
            [('v1.2.0-rc.1', '3f2a9c1...')], True, 120)   # dry: prints what it would publish
"""

import os
import shlex
import sys

from .common import Refused, git, git_network, short
from .flow import LOCAL
from .local_branches import checked_out
from .push import C_LOCALE, NO_ATOMIC, after_push, matched, one_ref_at_a_time, protected
from .record import identity, save_record
from .state import ANSWERS, HALFWAY, MESSAGES
from .tags import make_tag, tag_message
from .waydown import DECIDED


def publish(repo, flow, updates, tags, dry, timeout, pushed=None, present=(), reuse=None, route=None, squashed=()):
    """Prints and, but with dry, pushes the branch updates and the tags in one atomic push, never forced; then fetches
    the branches and writes the local tags; each network call within timeout seconds. pushed: called right after a
    push the remote took, before anything else (the steps of the log). present: tags the remote holds already, only
    printed; reuse: the local tag objects already right, pushed as they are. route (--pull-request): called with the
    protected branches, {name: reason}, when the remote refuses the push of a branch of updates for a reason of its
    own (protected), or at once for the branches of squashed (no fast-forward can reach them); nothing is published
    then and its result is returned. Otherwise None. A flow with no remote: publish_local(), the same lines, the local
    branches and tags moved one per git update-ref, put back when one fails, a branch checked out in a worktree with
    changes refused first. When the remote takes no atomic push, one ref at a time (one_ref_at_a_time), the
    publication recorded first; a rerun of the same command (HALFWAY['record']) finishes it, its refs matched against
    the record first."""
    record = HALFWAY.get('record') if not flow['local'] else None
    kept = matched(repo, flow, record, updates, tags) if record else None
    labels = {}  # a commit a dry run makes, by its id: the word it is shown by (no clock in the output)
    for name, old, new, how in updates:
        made = how.startswith('close of') or (how.startswith('merge of') and not how.endswith('resolved'))
        if dry and how.endswith(DECIDED):
            labels[new] = 'version'
        elif dry and made:
            labels[new] = how.split()[0]
        shown = labels.get(new, short(new)) if dry else short(new)  # a fast-forward onto one: the same word
        print(f'branch {name} {short(old)}..{shown}' + (f' ({how})' if how else ''))
    objects = dict(kept or []) if record else dict(reuse or {})
    for name, sha in tags:
        print(f'tag {name} {short(sha)}')
        if dry:
            text = tag_message(repo, objects[name]) if name in objects else MESSAGES.get(name, name)
            print(f'would tag {name} {sha[:12]}: {text}')
    for name, sha in present:
        print(f'tag {name} {short(sha)} (already on {flow["remote"]})')
    if route and squashed:
        return route(
            {
                name: f'not a fast-forward: {flow["remote"]}/{name} took its last commits by a squash merge'
                for name in squashed
            }
        )
    trees = local_trees(repo, updates) if flow['local'] else []
    if record:
        print(f'resume: the publication to {flow["remote"]} left halfway ({" ".join(record["words"])})')
        return one_ref_at_a_time(repo, flow, record, kept, dry, timeout, pushed, route, updates)
    if dry or not (updates or tags):
        return None
    reuse = reuse or {}
    made = [(name, reuse.get(name) or make_tag(repo, name, sha)) for name, sha in tags]
    if flow['local']:
        return publish_local(repo, updates, made, pushed, trees)
    specs = [f'{new}:refs/heads/{name}' for name, _old, new, _how in updates]
    specs += [f'{obj}:refs/tags/{name}' for name, obj in made]
    try:
        done = git_network(
            repo, timeout, 'push', '--atomic', '--porcelain', flow['remote'], *specs, ok=(0, 1, 128), env=C_LOCALE
        )
    except Refused as err:
        raise Refused(
            f'{err}; the push is atomic: {flow["remote"]} took all of it or nothing',
            ['see which with the status command'] + err.lines,
        ) from err
    if done.returncode and NO_ATOMIC in done.stderr:
        record = {
            'words': identity(),
            'again': HALFWAY.get('again', ''),
            'branches': len(updates),
            'tags': len(tags),
            'refs': [
                {'ref': f'refs/heads/{name}', 'old': old, 'new': new, 'commit': new} for name, old, new, _how in updates
            ]
            + [
                {'ref': f'refs/tags/{name}', 'old': None, 'new': obj, 'commit': sha}
                for (name, obj), (_name, sha) in zip(made, tags)
            ],
        }
        if ANSWERS:
            record['answers'] = dict(ANSWERS)
        save_record(repo, flow['remote'], record)
        print(
            f'no atomic push: {flow["remote"]} does not take one; one ref at a time, the branches first, each '
            f'checked on {flow["remote"]} before the next'
        )
        return one_ref_at_a_time(repo, flow, record, made, False, timeout, pushed, route, updates)
    if done.returncode:
        found = protected(done.stdout, updates, flow['branches'], done.stderr) if route else {}
        if found:
            return route(found)
        said = [line for line in (done.stdout + done.stderr).splitlines() if line.strip()]
        raise Refused(
            f'{flow["remote"]} rejected the push: nothing published (the push is atomic)',
            ['  ' + line for line in said],
        )
    return after_push(repo, flow, made, timeout, pushed)


def local_trees(repo, updates):
    """A flow with no remote: the worktrees of the repository that have a branch of updates checked out, [(path, old,
    new)], so publish_local() brings their files along, as a push to a checked-out branch with updateInstead does. One
    with a change not committed (untracked files included) is refused, nothing published."""
    places = checked_out(repo)
    found = [
        (places[name], old, new) for name, old, new, _how in updates if name in places and os.path.isdir(places[name])
    ]
    for path, _old, _new in found:
        changes = git(path, 'status', '--porcelain=v1', '--untracked-files=all').stdout.splitlines()
        if changes:
            branch = git(path, 'symbolic-ref', '--short', 'HEAD').stdout.strip()
            raise Refused(
                f'{branch} is checked out in {path} with changes not committed: nothing published',
                ['commit or remove them there, or switch that worktree to another branch, then run again']
                + [f'  {line}' for line in sorted(changes)],
            )
    return found


def publish_local(repo, updates, made, pushed, trees):
    """A flow with no remote: the branch updates, each by its own git update-ref with its old value as a lease, then
    the tags made, each created by its own git update-ref only when absent, never forced. When one fails, the refs
    this call moved are put back, in reverse order, and nothing is published; a ref that cannot be put back is named
    with the command that does it. Then pushed() (the steps of the log), and the files of each worktree in trees
    brought from the old commit to the new one."""
    moves = []
    for name, old, new, _how in updates:
        ref = f'refs/heads/{name}'
        moves.append((ref, [ref, new, old], [ref, old, new]))
    for name, obj in made:
        ref = f'refs/tags/{name}'
        moves.append((ref, [ref, obj, ''], ['-d', ref, obj]))
    moved = []
    for ref, forward, back in moves:
        done = git(repo, 'update-ref', *forward, ok=(0, 1, 128))
        if not done.returncode:
            moved.append((ref, back))
            continue
        said = ['  ' + line for line in (done.stdout + done.stderr).splitlines() if line.strip()]
        left = [
            f'  left moved: {ref}; put it back with git -C {shlex.quote(repo)} update-ref {shlex.join(back)}'
            for ref, back in reversed(moved)
            if git(repo, 'update-ref', *back, ok=(0, 1, 128)).returncode
        ]
        if left:
            raise Refused(
                f'{LOCAL} rejected the push, and {len(left)} refs it moved could not be put back', said + left
            )
        raise Refused(f'{LOCAL} rejected the push: nothing published (the push is atomic)', said)
    if pushed:
        pushed()
    for path, old, new in trees:
        tree = git(path, 'read-tree', '-u', '-m', old, new, ok=(0, 1, 128))
        if tree.returncode:
            print(
                f'attention: the files of {path} were not brought to {short(new)}: '
                f'{(tree.stderr or tree.stdout).strip()}',
                file=sys.stderr,
            )
    return None


PENDING = 'pending'
HELD = 'held'  # fix --pull-request: a protected branch below --on, held (fix_held)
