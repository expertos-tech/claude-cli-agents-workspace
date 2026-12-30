"""release_log: the logs of a publication (JSON lines, publication.py log) as the promotions read them: the newest
entry of a step, the version commit a promotion logged (of qa; of main on its candidate or on a join), the proof of a
commit and whether an untested one is spent, a pass within the cycle still open, the commit a pull request carried, the
branch a commit is proven against, and the refusal of a version whose tag the remote holds on another commit.

Use alone, with the folder lib/ on sys.path:

    import release_log

    log = '/srv/ws/.work/merges/billing-api/promote-qa.log'
    proof = release_log.proven(log, sha)  # its newest proof, or None
    entry = release_log.logged(log, 'version', lambda item: item.get('sha') == sha)
"""

import json
import os
import sys

from release_basics import git, refuse, rev

# The package publication, beside the command's own folder: its last place on the path, so it hides no module here.
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from publication.version_commit import release_chain  # noqa: E402

# The run of a log entry of the production that names a commit whose proof it waits for, published or not.
DUE = 'proof due'


def read_log(path):
    """The entries of a log of JSON lines (other lines left out)."""
    try:
        with open(path, encoding='utf-8') as handle:
            lines = handle.read().splitlines()
    except FileNotFoundError:
        return []
    found = []
    for line in lines:
        try:
            item = json.loads(line)
        except ValueError:
            continue
        if isinstance(item, dict):
            found.append(item)
    return found


def logged(path, step, test):
    """The newest entry of a step in a log for which test holds, or None."""
    return next((item for item in reversed(read_log(path)) if item.get('step') == step and test(item)), None)


def version_under(src, sha):
    """The version commit under a commit (release_chain of the component publication): the commit its fixes, made
    inside the promotion, are on; sha itself for a version commit, or for any other commit."""
    commit = rev(src, sha)
    return release_chain(src, commit)[0] if commit else ''


def built_on(src, sha):
    """The commit a logged version commit was made on, the fixes on it left out; '' when it is gone."""
    made = version_under(src, sha)
    return rev(src, f'{made}^') if made else ''


def newest_version(log):
    """The newest entry of a version commit, or of the fixes on one, a log holds, or None."""
    return logged(log, 'version', lambda item: item.get('sha') and item.get('target'))


def version_logged(log, src, tag, base):
    """The newest version commit the log holds for tag on base (its one parent), with the fixes made on it, still in
    the repository, or None."""
    entry = logged(log, 'version', lambda item: item.get('target') == tag and built_on(src, item.get('sha')) == base)
    return entry['sha'] if entry else None


def opened_version(log, src, base):
    """The newest version commit the log holds on base (its one parent), still in the repository, with the tag its
    --open chose (a --major there names a tag the plan of the publication, which takes no --major, does not), as
    (tag, sha), or None."""
    entry = logged(log, 'version', lambda item: item.get('target') and built_on(src, item.get('sha')) == base)
    return (entry['target'], entry['sha']) if entry else None


def taken_tag(ctx, log, src, base):
    """Refuses a promotion whose logged version commit on base names a tag the remote now holds on another commit (made
    since its --open, by its proof or by anyone): a tag is never moved, so another version is chosen."""
    entry = logged(log, 'version', lambda item: built_on(src, item.get('sha')) == base)
    tag = (entry or {}).get('target') or ''
    held = rev(src, f'refs/tags/{tag}^{{commit}}') if tag else ''
    if held and held != entry.get('sha'):
        refuse(f'{tag} exists on the remote on another commit; a tag is never moved: nothing moved, choose another '
               'version')  # fmt: skip


def proof_target(ctx, src, commit):
    """The branch a commit to prove is published on: main when the log of the production names it (its version
    commit, or a commit whose proof it waits for), else qa."""
    named = logged(ctx.log(src, 'main'), 'version', lambda item: item.get('sha') == commit) or logged(
        ctx.log(src, 'main'), 'recorded', lambda item: item.get('sha') == commit and item.get('run') == DUE
    )
    return 'main' if named else 'qa'


def passed_in_cycle(log, commit, base, plan):
    """Whether the log holds a pass of the commit against base with this plan in the cycle still open: the steps tested
    and recorded of it, no publication tagged after them and the commit itself not tagged since its proof (a cycle
    that ended forgets its evidence, as the command of today forgot it; a proof made after it stays)."""
    items = read_log(log)
    tested = [
        at
        for at, item in enumerate(items)
        if item.get('step') == 'tested' and item.get('sha') == commit and item.get('target') == base
    ]
    recorded = [
        at
        for at, item in enumerate(items)
        if item.get('step') == 'recorded' and item.get('sha') == commit and item.get('target') == plan
    ]
    if not tested or not recorded:
        return False
    since = min(tested[-1], recorded[-1])
    tagged = any(item.get('step') == 'tagged' and item.get('sha') == commit for item in items[recorded[-1] + 1 :])
    return not tagged and not any(item.get('step') == 'tagged' for item in items[since + 1 :])


def main_version_logged(log, src, tag, candidate, main):
    """The newest version commit of main the log holds for tag: its one parent the candidate, or a join of main and
    the candidate with the candidate's tree; None when there is none, or it is gone."""

    def built(item):
        """Whether the logged commit is built on the candidate, or on its join."""
        parent = built_on(src, item.get('sha'))
        if parent == candidate:
            return True
        two = git(src, 'rev-list', '--parents', '-n', '1', parent).stdout.split()[1:] if parent else []
        same_tree = rev(src, f'{parent}^{{tree}}') == rev(src, f'{candidate}^{{tree}}')
        return sorted(two) == sorted([main, candidate]) and same_tree

    entry = logged(log, 'version', lambda item: item.get('target') == tag and built(item))
    return entry['sha'] if entry else None


def merged_ref(log, src, tip, target='main'):
    """The version commit a pull request into target carried, when main's tip is its merge: the newest pr step of the
    log whose commit has the tip's tree (a merge or a squash of it). None otherwise. The publication of that pull
    request goes on from its own --ref, never from the merge."""
    tree = rev(src, f'{tip}^{{tree}}')
    for item in reversed(read_log(log)):
        if item.get('step') == 'pr' and item.get('target') == target and item.get('sha'):
            if item['sha'] != tip and rev(src, f'{item["sha"]}^{{tree}}') == tree:
                return item['sha']
    return None


def proven(log, commit):
    """The newest proof the log holds of a commit (the step recorded, run plan or plan untested), or None. An untested
    one is never passed on to a rerun: once a publication went through its check of that commit (the step tested of
    the publication, after it) or an open named the commit again (the step version, reopened), it is spent, and the
    commit needs prove --untested again."""
    items = read_log(log)
    for at in range(len(items) - 1, -1, -1):
        item = items[at]
        if (
            item.get('step') == 'recorded'
            and item.get('sha') == commit
            and item.get('run') in ('plan', 'plan untested')
        ):
            spent = item['run'] == 'plan untested' and any(
                later.get('step') in ('tested', 'version') and later.get('sha') == commit for later in items[at + 1 :]
            )
            return None if spent else item
    return None
