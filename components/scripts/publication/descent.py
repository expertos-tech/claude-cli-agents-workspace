"""The ways down of a flow: which branch still lacks what the branch above it holds, and the descent tags.

A way down brings what a branch holds down the chain. held_down() and pending() judge it (an ancestor, a squash merge,
and with a descent template in the flow, the descent tags that say a version went down); is_version(), is_descent(),
descent_of() and named_by() read the names of version and descent tags; newest_version(), series_newest(),
carried_versions() and lowest_descent() find the versions a way down carries; descents(), squash_descents_of(),
with_descents() and decided_tags() give the descent tags a publication makes.

Alone:

    from publication.descent import pending
    from publication.flow import load_flow
    from publication.remote import remote_state
    flow = load_flow('/srv/acme', '/srv/acme-flow.json')
    heads = remote_state('/srv/acme', flow, True, 120)['heads']
    for line in pending('/srv/acme', flow, heads):
        print(line)   # qa holds 2 commits developer lacks
"""

import re

from .common import Refused, ancestor, attention, commits, count, git, has_commit, short
from .merges import took
from .state import KNOWN, MESSAGES
from .tags import caller_tags


def pending(repo, flow, heads, joined=None):
    """The ways down left to do: each branch that holds commits the branch below it lacks, from the top; a branch that
    took them by a squash merge holds them (held_down: with a descent template, only by its descent tag). joined: the
    branch whose commits the version commit of a promote --ref takes by a join (join_of), not pending."""
    chain, found = flow['branches'], []
    for i in range(len(chain) - 1, 0, -1):
        upper, lower = chain[i], chain[i - 1]
        if upper != joined and not held_down(repo, flow, heads[upper], heads[lower]):
            found.append(f'{upper} holds {commits(count(repo, heads[lower], heads[upper]))} {lower} lacks')
    return found


VERSION_IN = re.compile(r'(\d+)\.(\d+)\.(\d+)(.*)')


def named_by(flow, name):
    """The version tag the descent tag name names (down/v1.4.8-rc.1 names v1.4.8-rc.1), or None when name is no
    descent tag of the flow (or the flow has no descent template)."""
    template = flow.get('descent')
    if not template:
        return None
    head, _, tail = template.partition('{tag}')
    if len(name) <= len(head) + len(tail) or not name.startswith(head) or not name.endswith(tail):
        return None
    inner = name[len(head) : len(name) - len(tail)]
    return inner if VERSION_IN.search(inner) else None


def is_descent(flow, name):
    """True when name is a descent tag of the flow: never a version."""
    return named_by(flow, name) is not None


def is_version(flow, name):
    """True when name is a version tag: a tag whose name holds a version X.Y.Z and that is no descent tag."""
    return not is_descent(flow, name) and VERSION_IN.search(name) is not None


def descent_of(flow, version):
    """The descent tag of the version tag version: the flow's descent template with {tag} replaced."""
    return flow['descent'].replace('{tag}', version)


def held_down(repo, flow, upper, lower, env=None):
    """True when the commit lower holds the commit upper, as a way down is judged. With no descent template: took (an
    ancestor, or a squash merge). With one: upper is lower or one of its ancestors, or lower holds (by ancestry) the
    descent tag of the newest version tag upper holds (newest_tagged), or of another version tag on that same commit;
    a squash merge with no descent tag does not count. The tags read are KNOWN."""
    if not flow.get('descent'):
        return took(repo, upper, lower, env)
    if ancestor(repo, upper, lower, env):
        return True
    tagged, at = newest_tagged(repo, flow, KNOWN, upper, env=env)
    for version in tagged.get(at, []):
        found = KNOWN.get(descent_of(flow, version))
        if found and has_commit(repo, found, env) and ancestor(repo, found, lower, env):
            return True
    return False


def by_commit(flow, tags):
    """{commit: [version tags]} of tags: the version tags on each commit; a commit with no version tag but descent tags
    reads as the versions they name (a version tag on the same commit wins)."""
    own, named = {}, {}
    for name, at in tags.items():
        version = named_by(flow, name)
        if version is not None:
            named.setdefault(at, []).append(version)
        elif is_version(flow, name):
            own.setdefault(at, []).append(name)
    return {at: sorted(own.get(at) or named[at]) for at in set(own) | set(named)}


def templated(flow, name):
    """True when name is a tag one of the flow's templates makes."""
    for template in flow['tags'].values():
        pattern = (
            re.escape(template).replace(re.escape('{version}'), r'\d+\.\d+\.\d+').replace(re.escape('{n}'), r'\d+')
        )
        if re.fullmatch(pattern, name):
            return True
    return False


def rank(name):
    """The order of a version tag among others: its version, a final above its candidates, then its numbers."""
    found = VERSION_IN.search(name)
    rest = found.group(4)
    return tuple(int(p) for p in found.groups()[:3]), rest == '', tuple(int(n) for n in re.findall(r'\d+', rest))


def newest_tagged(repo, flow, tags, sha, lacking=None, made=(), env=None):
    """The tagged commit of the newest version tag the commit sha holds: (by_commit of tags, that commit), the commit
    None when sha holds no version tag. Among the tagged commits sha holds, the newest ones (no other of them holds
    them); of those, the ones the commit lacking lacks, when there are; then the commit of the tag first by a tag of
    made (this publication's), a tag of the flow's templates, the highest version, the name."""
    tagged = by_commit(flow, tags)
    held = set(git(repo, 'rev-list', sha, env=env).stdout.split()) & set(tagged)
    if not held:
        return tagged, None
    tops = sorted(held)
    if len(tops) > 1:
        tops = git(repo, 'merge-base', '--independent', *tops, env=env).stdout.split()
    if lacking:
        tops = [c for c in tops if not ancestor(repo, c, lacking, env)] or tops
    pairs = [(name, at) for at in tops for name in tagged[at]]
    return tagged, max(pairs, key=lambda p: (p[0] in made, templated(flow, p[0]), rank(p[0]), p[0]))[1]


def newest_version(repo, flow, tags, sha, lacking=None, made=(), env=None):
    """The newest version tag the commit sha holds (newest_tagged), or None; of several on that commit, the first by
    a tag of made, a tag of the flow's templates, the highest version, the name."""
    tagged, at = newest_tagged(repo, flow, tags, sha, lacking, made, env)
    if at is None:
        return None
    return max(tagged[at], key=lambda n: (n in made, templated(flow, n), rank(n), n))


def carried_version(args, flow, tags, sha, lacking, made, env):
    """The version a way down of sha carries: --carries, which sha must hold (a version tag of tags on sha or one of
    its ancestors), else the newest version tag sha holds (newest_version), or None."""
    given = getattr(args, 'carries', None)
    if not given:
        return newest_version(args.repo, flow, tags, sha, lacking, made, env)
    at = tags.get(given)
    if at is None or not has_commit(args.repo, at, env) or not ancestor(args.repo, at, sha, env):
        raise Refused(
            f'--carries {given}: not a version tag {short(sha)} holds' + ('' if at else ' (no such tag)'),
            ['give a version tag of the commit the way down brings, or leave --carries out'],
        )
    return given


def series_of(name):
    """The series of a version tag: the part of its name before X.Y.Z (v, vm)."""
    return name[: VERSION_IN.search(name).start()]


def carried_versions(args, flow, tags, sha, lacking, made, env, taken=None):
    """The versions a way down of sha carries, one descent tag each. With --carries <series> (args.carries_series),
    one per series, in the order given: of the version tags taken (the step above took from --down-program) in that
    series, the highest; else the newest version tag of that series sha holds (series_newest); a series with neither:
    an attention line, no descent tag of it. Otherwise one: the first of taken by a tag of the flow's templates, the
    highest version, else carried_version; none when there is no version."""
    series = getattr(args, 'carries_series', None) or []
    if series:
        found = []
        for word in series:
            mine = [t for t in taken or [] if series_of(t) == word]
            held = [t for t in series_newest(args.repo, flow, tags, sha, env) if series_of(t) == word]
            version = max(mine, key=lambda n: (rank(n), n)) if mine else (held[0] if held else None)
            if version is None:
                attention(f'{sha[:12]} holds no version tag of the series {word}: no descent tag of it')
                continue
            found.append(version)
        return found
    if taken:
        return [max(taken, key=lambda n: (templated(flow, n), rank(n), n))]
    version = carried_version(args, flow, tags, sha, lacking, made, env)
    return [version] if version else []


def lowest_descent(args, flow, after, before, tags, made, env, taken=None):
    """The descent tag a way down into the lowest branch of the chain makes, as [(branch, commit, version, note)]:
    the version the commit it brings (the new tip of the branch above it) carries (carried_version), or, when the step
    above it took version tags from --down-program (taken, {branch: [version tags]}), the first of them by a tag of the
    flow's templates, the highest version; none when the way down does not move the lowest branch (after equals before
    there) or the flow has no descent template. A commit that holds no version tag: an attention line, no descent tag,
    the way down goes on."""
    chain = flow['branches']
    low = chain[0]
    if not flow.get('descent') or after[low] == before[low]:
        return []
    brought = after[chain[1]]
    versions = carried_versions(args, flow, tags, brought, before[low], made, env, (taken or {}).get(chain[1]))
    if not versions and not getattr(args, 'carries_series', None):
        attention(f'{brought[:12]} holds no version tag: {low} gets no descent tag')
    return [(low, after[low], version, '') for version in versions]


def squash_descents(args, flow, merged, heads, after, below, tags, made, env):
    """The descent tags of the ways down a pull request took by a squash merge, as [(branch, commit, version, note)],
    from the top: each branch of merged under the index below in the chain whose tip is not the side branch's commit
    and does not hold it gets the descent tag of the version the branch above it carries (its tip in after), on the
    commit the branch took. Each is added to tags, so a branch lower down reads it."""
    chain, found = flow['branches'], []
    if not flow.get('descent'):
        return found
    for _side, branch, sha in sorted(merged, key=lambda item: -chain.index(item[1])):
        at = chain.index(branch)
        tip = heads[branch]
        if at >= below or tip == sha or ancestor(args.repo, sha, tip, env):
            continue
        brought = after[chain[at + 1]]
        version = carried_version(args, flow, tags, brought, tip, made, env)
        if version is None:
            attention(f'{brought[:12]} holds no version tag: {branch} gets no descent tag')
            continue
        tags[descent_of(flow, version)] = tip
        found.append((branch, tip, version, ', its pull request merged by a squash'))
    return found


def descents(args, flow, state, wanted, env=None):
    """The descent tags of wanted ([(branch, commit, version, note)]) checked as any tag of a publication is
    (caller_tags), each made with the message '<descent>: the way down of <version> into <branch><note>'. One that a
    commit the branch holds there already carries (an earlier step for the same version, on the remote or in this
    publication) is kept where it is, never made again: 'kept: <descent> on <sha12>, which <branch> holds now'. Returns
    the tags to push, those the remote holds already, the local objects reused."""
    push, present, reuse, planned = [], [], {}, {}
    for branch, sha, version, note in wanted:
        name = descent_of(flow, version)
        at = planned.get(name) or state['tags'].get(name)
        if planned.get(name) == sha:
            continue
        if at and at != sha and has_commit(args.repo, at, env) and ancestor(args.repo, at, sha, env):
            print(f'kept: {name} on {at[:12]}, which {branch} holds now')
            continue
        MESSAGES[name] = f'{name}: the way down of {version} into {branch}{note}'
        more, there, objects = caller_tags(args.repo, flow, state, [name], sha)
        push += more
        present += there
        reuse.update(objects)
        planned[name] = sha
    return push, present, reuse


def squash_descents_of(args, flow, state, merged, after, below, made, env):
    """squash_descents() for a publication whose pull requests were merged, before its way down is judged: the tags
    read are the remote's and made, the tags of this publication [(name, sha)]; made and each descent tag found are
    added to KNOWN, so the way down counts the branch that took it as holding the branch above."""
    if not flow.get('descent'):
        return []
    known = dict(state['tags'], **dict(made))
    names = {name for name, _sha in made}
    wanted = squash_descents(args, flow, merged, state['heads'], after, below, known, names, env)
    KNOWN.update(dict(made))
    for _branch, sha, version, _note in wanted:
        KNOWN[descent_of(flow, version)] = sha
    return wanted


def with_descents(args, flow, state, heads, updates, tagging, env, squashed=(), decided=()):
    """The tags of a publication (tagging: the tags to push, those the remote holds, the local objects reused) with
    the tags --down-program gave the steps of its way down (decided: [(branch, commit, [(tag, message)])],
    decided_tags) and its descent tags in the same push: those of squashed (squash_descents_of) and the one of a way
    down into the lowest branch (lowest_descent, the version the step above it took from the program first), read
    against the remote's tags and this publication's. With no descent template, the descent tags left out."""
    tagging = decided_tags(args, flow, state, decided, tagging)
    tags, present, reuse = tagging
    if not flow.get('descent'):
        return tagging
    after = dict(heads, **{name: new for name, _old, new, _how in updates})
    known = dict(state['tags'], **dict(tags + present))
    known.update({descent_of(flow, version): sha for _branch, sha, version, _note in squashed})
    made = {name for name, _sha in tags + present}
    taken = {branch: [t for t, _m in given if is_version(flow, t)] for branch, _sha, given in decided}
    wanted = list(squashed) + lowest_descent(args, flow, after, heads, known, made, env, taken)
    more, there, objects = descents(args, flow, state, wanted, env)
    return tags + more, present + there, dict(reuse, **objects)


def decided_tags(args, flow, state, decided, tagging):
    """tagging with the tags --down-program gave the steps of a way down (decided: [(branch, commit, [(tag,
    message)])]), each on the step's final commit with its message (MESSAGES), checked as any tag of a publication is
    (caller_tags); a name given twice in the publication is refused."""
    tags, present, reuse = tagging
    names = {name for name, _sha in tags + present}
    for branch, sha, given in decided:
        for name, message in given:
            if name in names:
                raise Refused(
                    f'the down program gave {branch} the tag {name}, which this publication makes already: '
                    'nothing published',
                    ['a tag is made once: give another tag name'],
                )
            names.add(name)
            MESSAGES[name] = message
            more, there, objects = caller_tags(args.repo, flow, state, [name], sha)
            tags, present, reuse = tags + more, present + there, dict(reuse, **objects)
    return tags, present, reuse


def series_newest(repo, flow, tags, sha, env=None):
    """The newest version tag of each series the commit sha holds (a tag of tags on sha or one of its ancestors), the
    series the part of its name before X.Y.Z (v, vm), sorted by name."""
    held = set(git(repo, 'rev-list', sha, env=env).stdout.split())
    best = {}
    for name, at in tags.items():
        if at not in held or not is_version(flow, name):
            continue
        series = name[: VERSION_IN.search(name).start()]
        if series not in best or (rank(name), name) > (rank(best[series]), best[series]):
            best[series] = name
    return sorted(best.values())
