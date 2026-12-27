"""The push of a publication: one atomic push, or one ref at a time on a remote that takes no atomic push.

push_specs() pushes refs in one atomic push, never forced, and one at a time, each checked on the remote, when the
remote takes none; push_alone() pushes and checks one ref; one_ref_at_a_time() pushes the refs of a record in its order,
the branches then the tags, a rerun finishing what a stop left; protected() reads the protected branches of a rejected
push; after_push() is what follows a push the remote took whole; matched() judges a publication computed again against
the record of the one left halfway.

Alone:

    from publication.push import push_specs
    done = push_specs('/srv/acme', 120, 'origin', ['3f2a9c1...:refs/heads/qa', ':refs/heads/fix-qa/v1.2.0-rc.2'])
    print(done.returncode)
"""

import os
import re
import shlex
import subprocess

from .common import Refused, git, git_network, short, tree_of
from .record import drop_record, record_path
from .remote import remote_objects
from .state import HALFWAY

NO_ATOMIC = 'the receiving end does not support --atomic push'
C_LOCALE = dict(os.environ, LC_ALL='C', LANGUAGE='')


def after_push(repo, flow, made, timeout, pushed):
    """What follows a push the remote took whole: pushed() (the steps of the log), the local tags written (made: the
    tags and the objects pushed), the branches fetched; None."""
    if pushed:
        pushed()
    for name, obj in made:
        git(repo, 'update-ref', f'refs/tags/{name}', obj, '', ok=(0, 128))
    try:
        git_network(
            repo,
            timeout,
            'fetch',
            '--quiet',
            '--no-tags',
            flow['remote'],
            *[f'refs/heads/{b}' for b in flow['branches']],
        )
    except Refused as err:
        raise Refused(
            f'{err}, after the push: published, the remote-tracking refs not updated',
            [f'run git -C {shlex.quote(repo)} fetch {flow["remote"]}'],
        ) from err
    return None


ATOMIC = re.compile(r'atomic (push|transaction) fail', re.I)


def protected(output, updates, chain, said=''):
    """The protected branches of a rejected atomic push, from its porcelain output: {branch: reason} for each branch of
    updates whose line is [remote rejected] with a reason of its own (not the atomic failure the other refs share). A
    remote that declines the whole push (a hook) rejects every ref with one same reason: then the branches of updates
    its "remote:" lines of said (the push's stderr) name as refs/heads/<branch>, else the last branch of chain when
    updates move it, with that reason; the other branches wait for its merge. Empty when no such branch, or when the
    reasons differ and a ref that is not a branch of updates (a tag) gives a reason of its own: then the refusal is
    not a protection."""
    reasons, rows = {}, 0
    for line in output.splitlines():
        parts = line.split('\t')
        if len(parts) != 3 or parts[0] not in ' +-*=!':
            continue
        rows += 1
        match = re.fullmatch(r'\[remote rejected\] \((.*)\)', parts[2].strip())
        if parts[0] == '!' and match and not ATOMIC.search(match.group(1)):
            reasons[parts[1].rpartition(':')[2]] = match.group(1)
    names = {f'refs/heads/{name}': name for name, _old, _new, _how in updates}
    if reasons and len(reasons) == rows and len(set(reasons.values())) == 1:  # the whole push declined
        reason = next(iter(reasons.values()))
        named = {
            ref.rstrip('.,;:)\'"')
            for line in said.splitlines()
            if line.startswith('remote:')
            for ref in re.findall(r'refs/heads/\S+', line)
        }
        found = {names[ref]: reason for ref in sorted(named) if ref in names and ref in reasons}
        if not found and f'refs/heads/{chain[-1]}' in reasons and f'refs/heads/{chain[-1]}' in names:
            found = {chain[-1]: reason}
        return found
    if not reasons or any(ref not in names for ref in reasons):
        return {}
    return {names[ref]: reason for ref, reason in sorted(reasons.items())}


def same_commit(repo, recorded, made, swap=None):
    """True when the recorded commit is in the repository with the tree and the parents of the commit made again;
    swap: the commits made again already matched, {made: recorded}, a parent of made read as its recorded commit (a
    close commit made onto the close commit of the branch above)."""
    if git(repo, 'cat-file', '-e', f'{recorded}^{{commit}}', ok=(0, 1, 128)).returncode:
        return False
    swap = swap or {}
    shape = [git(repo, 'rev-list', '--no-walk', '--parents', sha).stdout.split()[1:] for sha in (recorded, made)]
    return shape[0] == [swap.get(p, p) for p in shape[1]] and tree_of(repo, recorded) == tree_of(repo, made)


def matched(repo, flow, record, updates, tags):
    """The publication computed again against the record of the one left halfway: the same refs, each branch from the
    same commit to the same commit (a merge or close commit made again: the recorded one, same tree and parents, its
    parents made again read as their recorded commits, put in updates in its place), each tag on the same commit (one
    on a commit made again: on the recorded one, put in tags in its place). Returns the tags with their recorded
    objects; anything else is refused, nothing moved."""
    remote, refs = flow['remote'], {item['ref']: item for item in record['refs']}
    wanted = [f'refs/heads/{name}' for name, _old, _new, _how in updates] + [f'refs/tags/{name}' for name, _sha in tags]
    differ = [] if sorted(wanted) == sorted(refs) else [f'refs now: {" ".join(sorted(wanted)) or "none"}']
    swap = {}
    for i, (name, old, new, how) in enumerate(updates):
        item = refs.get(f'refs/heads/{name}')
        if item is None:
            continue
        if item['old'] != old or (item['new'] != swap.get(new, new) and not same_commit(repo, item['new'], new, swap)):
            differ.append(f'{name} {short(old)}..{short(new)} now, {short(item["old"])}..{short(item["new"])} recorded')
        else:
            swap[new] = item['new']
            updates[i] = (name, old, item['new'], how)
    for i, (name, sha) in enumerate(tags):
        item = refs.get(f'refs/tags/{name}')
        if item is not None and item['commit'] != swap.get(sha, sha):
            differ.append(f'tag {name} on {short(sha)} now, on {short(item["commit"])} recorded')
        elif item is not None:
            tags[i] = (name, item['commit'])  # a tag on a commit made again: on the recorded one
    if differ:
        raise Refused(
            f'the publication to {remote} left halfway ({" ".join(record["words"])}) is not what this command '
            'publishes now: nothing moved',
            [
                *differ,
                f'recorded: {" ".join(sorted(refs))}',
                'find out what changed; to give up on finishing it, remove its record:',
                f'  rm {shlex.quote(record_path(repo, remote))}',
            ],
        )
    return [(name, refs[f'refs/tags/{name}']['new']) for name, _sha in tags]


def push_alone(repo, timeout, remote, spec):
    """One ref pushed alone (never forced) and checked on the remote: the push's result, its return code 1 when the
    remote does not hold the ref as the spec says (a deletion: the ref absent)."""
    done = git_network(repo, timeout, 'push', '--porcelain', remote, spec, ok=(0, 1, 128), env=C_LOCALE)
    if done.returncode:
        return done
    obj, _, ref = spec.partition(':')
    if remote_objects(repo, remote, timeout).get(ref) != (obj or None):
        return subprocess.CompletedProcess(done.args, 1, done.stdout, f'{ref} is not as pushed on {remote}')
    return done


def push_specs(repo, timeout, remote, specs):
    """The refs of specs in one atomic push, never forced; when the remote takes no atomic push, one at a time, each
    checked on the remote before the next, stopping at the first that fails. The result of the atomic push, or of the
    last push alone."""
    done = git_network(repo, timeout, 'push', '--atomic', '--porcelain', remote, *specs, ok=(0, 1, 128), env=C_LOCALE)
    if not (done.returncode and NO_ATOMIC in done.stderr):
        return done
    print(f'no atomic push: {remote} does not take one; one ref at a time, each checked on {remote} before the next')
    for spec in specs:
        done = push_alone(repo, timeout, remote, spec)
        if done.returncode:
            return done
        print(f'pushed {spec.partition(":")[2]}: checked on {remote}')
    return done


def one_ref_at_a_time(repo, flow, record, made, dry, timeout, pushed, route, updates):
    """Pushes the refs of a record one at a time, in its order (the branches, then the tags), each checked on the
    remote before the next, never forced. A ref already on the remote at its new sha is skipped; a ref on the remote
    at a sha that is neither its old nor its new one stops it before anything moves. A branch refused as protected
    before any ref moved goes to route (--pull-request), the record removed. Once all are there: the record removed,
    then what follows a push (after_push). Returns what publish() returns."""
    remote = flow['remote']
    HALFWAY['atomic'] = False
    there = remote_objects(repo, remote, timeout)
    todo, other = [], []
    for item in record['refs']:
        now = there.get(item['ref'])
        if now == item['new']:
            print(f'skip {item["ref"]} {short(item["commit"])}: already on {remote}')
        elif now == item['old']:
            todo.append(item)
        else:
            other.append(
                f'{item["ref"]} is on {remote} at {short(now) if now else "nothing"}, not at '
                f'{short(item["old"]) if item["old"] else "nothing"} (before) or {short(item["new"])} (this '
                'publication)'
            )
    if other:
        raise Refused(
            f'a ref is on {remote} at another sha: stopped, nothing moved',
            [
                *other,
                'find out who moved it; to give up on finishing this publication, remove its record:',
                f'  rm {shlex.quote(record_path(repo, remote))}',
            ],
        )
    for done, item in enumerate(todo):
        if dry:
            print(f'would push {item["ref"]} {short(item["commit"])}')
            continue
        result = push_alone(repo, timeout, remote, f'{item["new"]}:{item["ref"]}')
        if result.returncode:
            found = protected(result.stdout, updates, flow['branches'], result.stderr) if route else {}
            if found and done == 0 and len(todo) == len(record['refs']):
                drop_record(repo, remote)
                return route(found)
            said = [line for line in (result.stdout + result.stderr).splitlines() if line.strip()]
            raise Refused(
                f'{item["ref"]} {short(item["commit"])} is not on {remote}: the publication stopped after '
                f'{done} of {len(todo)} refs',
                ['  ' + line for line in said]
                + [
                    'rerun the same command to finish it; it skips what is on the remote already:',
                    '  ' + (record.get('again') or ' '.join(record['words'])),
                ],
            )
        print(f'pushed {item["ref"]} {short(item["commit"])}: checked on {remote}')
    if dry:
        return None
    drop_record(repo, remote)
    return after_push(repo, flow, made, timeout, pushed)
