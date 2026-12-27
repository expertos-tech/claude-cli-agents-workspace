"""The operations of the transition commits that move a request, and their shapes. An operation is given a Move
(transition.Move): it names the items it moves, runs the index program on a data root, may replace the title and body,
and sets the shape index_py shape checks the commit by (move_operation, repair_operation, birth_operation,
drop_operation); the titles that name a transition (TITLES) and the shape of a commit a stopped run left unpushed, read
from its title and body (pending_shape), so the next transition pushes it first (transition.publish_pending).

What the index program answers: the docstring of ./requests.py.

Used alone, with the folder above ./workbranch/ on sys.path; nothing runs on import:

    from workbranch import transition
    from workbranch.request_moves import move_operation

    move = transition.Move('chore(requests): start billing-api')
    move_operation('/opt/index.py', '/srv/acme/data', 'request:billing-api', 'doing')(move)
    print(move.items, move.shape)
"""

import os
import re

from . import common, transition
from .request_checks import ANYWAY, show
from .request_forms import collection_of, draft_title


def accepted_line(said):
    """The body line of a start by the person's decision, from the "accepted: <reasons>" line index_py move printed
    (said: its output); '' for a start that needed none."""
    for line in said.splitlines():
        if line.startswith('accepted: '):
            return f"- started by the person's decision, out of: {line.removeprefix('accepted: ')}"
    return ''


def with_line(body, line):
    """The commit body with one more line (none given: as it was)."""
    if not line:
        return body
    return f'{body}\n{line}' if body else line


def lines_said(said):
    """The lines an index program printed, blank ones out."""
    return [line for line in said.splitlines() if line.strip()]


def repair_shape(spec, target):
    """The shape of a repair: the move to target (the in-progress status), its history entry that of a repair."""
    return [spec, '--to', target, '--repair']


def repair_operation(index_py, data, spec, target, reason, index_args=()):
    """The operation of the transition commit of a repair (index_py move <spec> <target> --repair --reason <reason>):
    the item back to target, "repair": true and the reason kept in that history entry. Raises common.Refused with the
    index program's message when it refuses."""

    def operation(move):
        """index move <spec> <target> --repair --reason <reason>."""
        move.items = [spec]
        done = transition.index_run(index_py, data, *index_args, 'move', spec, target, '--repair', '--reason', reason)
        if done.returncode != 0:
            said = (done.stdout + done.stderr).strip().removeprefix('refused: ').removeprefix('error: ')
            raise common.Refused(f'index move {spec} {target} --repair refused: {said}')
        move.shape = repair_shape(spec, target)

    return operation


def move_operation(index_py, data, spec, target, index_args=(), anyway=False):
    """The operation of a transition commit that moves one item to target (index_py move): its items, then the
    move, then its shape. anyway: a start by the person's decision (index_py move --start-anyway), whose accepted
    reasons become one more line of the commit body. Raises common.Refused with the index program's message when it
    refuses."""

    def operation(move):
        """index move <spec> <target> [--start-anyway]."""
        move.items = [spec]
        extra = [ANYWAY] if anyway else []
        done = transition.index_run(index_py, data, *index_args, 'move', spec, target, *extra)
        if done.returncode != 0:
            said = (done.stdout + done.stderr).strip().removeprefix('refused: ')
            raise common.Refused(f'index move {spec} {target} refused: {said}')
        move.body = with_line(move.body, accepted_line(done.stdout))
        move.shape = [spec, '--to', target]

    return operation


def birth_operation(index_py, data, name, draft, *, files, statuses, index_args=()):
    """The operation of the birth of request:<name> in progress, never through to do: the draft's bytes written as its
    file in to do (files, as birth_problems), index_py add request <name> ready=true summary=<its title>, then move
    <name> <doing>; its shape the addition (--add --to <doing>). Raises common.Refused with the index program's
    message when it refuses, or when the draft cannot be read."""
    spec = f'request:{name}'

    def operation(move):
        """Writes the file, then index add and move."""
        move.items = [spec]
        try:
            with open(draft, 'rb') as handle:
                text = handle.read()
        except OSError as error:
            raise common.Refused(f'the draft cannot be read: {draft}: {error.strerror}') from error
        target = os.path.join(data, files[statuses.to_do].replace('{name}', name))
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, 'wb') as handle:
            handle.write(text)
        summary = draft_title(text.decode('utf-8', 'replace'))
        for words in (('add', 'request', name, 'ready=true', f'summary={summary}'), ('move', spec, statuses.doing)):
            done = transition.index_run(index_py, data, *index_args, *words)
            if done.returncode != 0:
                said = (done.stdout + done.stderr).strip().removeprefix('refused: ').removeprefix('error: ')
                raise common.Refused(f'index {words[0]} {spec} refused: {said}')
        move.shape = [spec, '--add', '--to', statuses.doing]

    return operation


# The line of index_py drop for each reference of the dropped item it moved in another item's after or notWith.
REFERENCE = re.compile(r'moved: \S+ (?:after|notWith) \S+ -> .+')
# The body line of a drop that names its substitute.
SUBSTITUTE = re.compile(r'- substitute: (?P<by>\S+)')
# The README an archive or a drop writes in a collection of the archive that has none.
README = 'README.md'
README_TEXT = """# {collection}

The requests and plans that left the work, each recorded in `index.json` with its history of moves. They move only
through the index program, never by hand.
"""


def drop_shape(spec, target, by='', readmes=()):
    """The shape of a drop: the move to target, the reason and by of its history entry (both optional); with by (the
    substitute), the references of the item in other items' after and notWith moved to it (--references); each README
    it wrote (readmes, relative to the data root), a new file (--new-file)."""
    return [spec, '--to', target, '--set', 'reason', '--set', 'by', *(['--references', by] if by else []),
            *[word for path in readmes for word in ('--new-file', path)]]  # fmt: skip


def write_readmes(data, collections, text=None):
    """Writes text (the caller's bytes, as they are; None: README_TEXT) as the README of each collection of the data
    root given that has none; returns those written, relative to the data root, sorted."""
    written = []
    for collection in sorted(collections):
        file = os.path.join(data, collection, README)
        if not os.path.lexists(file):
            with open(file, 'wb') as handle:
                handle.write(README_TEXT.format(collection=collection).encode() if text is None else text)
            written.append(f'{collection}/{README}')
    return written


def drop_dry_run(index_py, data, spec, reason='', by='', index_args=()):
    """(the lines index_py --dry-run drop prints for the drop of spec on the data root, the problems of one it
    refuses): nothing is written."""
    extra = [*(['--reason', reason] if reason else []), *(['--by', by] if by else [])]
    done = transition.index_run(index_py, data, *index_args, '--dry-run', 'drop', spec, *extra)
    if done.returncode != 0:
        said = (done.stdout + done.stderr).strip().removeprefix('refused: ').removeprefix('error: ')
        return [], [f'index drop {spec} refused: {said}']
    return lines_said(done.stdout), []


def drop_operation(index_py, data, spec, target, reason='', by='', index_args=(), readme=None, told=None):
    """The operation of the transition commit of a drop (index_py drop <spec> [--reason <reason>] [--by <by>]): the
    item moves to its kind's drop status (target, the one the shape checks), its reason and by (both optional, none
    given when empty) kept in that history entry; with by, the references of the item in the after and notWith of the
    others move to it in the same commit, one body line "- moved: ..." each. A drop to another collection (the
    archive) that has no README writes the one an archive writes there (readme: write_readmes' text), one body line
    "- <path> written". told: a list that gets the lines the index program printed (who references the item, among
    them), for the caller to print. Raises common.Refused with the index program's message when it refuses."""

    def operation(move):
        """index drop <spec> [--reason <reason>] [--by <by>]; the README."""
        move.items = [spec]
        was = show(index_py, data, spec, index_args)[1] or {}
        extra = [*(['--reason', reason] if reason else []), *(['--by', by] if by else [])]
        done = transition.index_run(index_py, data, *index_args, 'drop', spec, *extra)
        if done.returncode != 0:
            said = (done.stdout + done.stderr).strip().removeprefix('refused: ').removeprefix('error: ')
            raise common.Refused(f'index drop {spec} refused: {said}')
        if told is not None:
            told[:] = lines_said(done.stdout)
        for line in done.stdout.splitlines():
            if REFERENCE.fullmatch(line.strip()):
                move.body = with_line(move.body, f'- {line.strip()}')
        now = show(index_py, data, spec, index_args)[1] or {}
        entered = {collection_of(now.get('path'))} - {collection_of(was.get('path')), None}
        readmes = write_readmes(data, entered, readme)
        for path in readmes:
            move.body = with_line(move.body, f'- {path} written')
        move.shape = drop_shape(spec, target, by, readmes)

    return operation


# The titles of the transition commits of a request, made by the operations above and the entry's commands: the kind
# of transition, then the name of the request (and, for a merge, the base); the drop of a plan, its name; the title of
# a release, its count and status; and the title of an archive, its counts.
TITLES = re.compile(
    r'chore\(requests\): (?:(?P<kind>start over|start|put back|drop|add|repair) (?P<name>\S+)'
    r'|(?P<merged>merged) (?P<merged_name>\S+) into \S+'
    r'|step \S+ of (?P<step_name>\S+)|steps of (?P<steps_name>\S+)|reset steps of (?P<reset_name>\S+)'
    r'|promote (?P<promoted>\d+) requests to (?P<promoted_to>\S+))'
    r'|chore\(plans\): drop (?P<plan>\S+)'
    r'|chore\(archive\): archive (?P<requests>\d+) requests and (?P<plans>\d+) plans'
)
# The body lines of an archive: each item moved, and each README it wrote (relative to the data root).
ARCHIVED = re.compile(r'- (?P<spec>(?P<kind>request|plan):\S+) (?P<was>\S+) -> (?P<now>\S+)')
WRITTEN = re.compile(r'- (?P<path>\S+/README\.md) written')
# The body line of a transition that carries the request's file as the person edited it.
EDITED = '- the request file edited by hand, scanned for secrets first'


def changed_fields(was, now):
    """The fields of an index entry that differ between was and now, sorted, but status, path and history (a move's)."""
    return sorted(k for k in set(was) | set(now) if was.get(k) != now.get(k) and k not in ('status', 'path', 'history'))


def pending_shape(title, statuses, item_at, parent, sha, body=''):
    """The arguments of index_py shape for a commit whose title names a transition commit of a request, as that
    transition makes it, or None for a title of no transition. item_at(commit, spec): the item of the index at that
    commit (None when it has none); body: the commit's body. The shapes: start --to <doing>, put back --to <to do>, drop
    (of a request, or "chore(plans): drop <name>" of a plan) --to <dropped> --set reason --set by (both optional: a drop
    with no reason or substitute matches too; with a body line "- substitute: <name>", --references <name> too, the
    references it moved, and --new-file for each README its body names), repair --to <doing> --repair, start over
    --edited, add --add (no item at the parent) or
    --edited with --set for each field changed, merged [--to <delivered> unless it was there] --set repos (with the
    body line EDITED, --edited too), a step record
    ("step <id> of <name>") and a reset of steps ("reset steps of <name>") --set steps, the steps set ("steps of
    <name>", its commit with the request's file when that was edited) --set steps --edited; a release ("promote <n>
    requests to <status>"), the requests its body lists, as many as its title counts, all to that status (else None),
    --to <status>; an archive, the items its body lists, as many of each kind as its title counts (else None), --to
    <kind>=<status> of each and --new-file for each README its body names."""
    found = TITLES.fullmatch(title)
    if not found:
        return None
    if found.group('requests') is not None:
        return archived_shape(found, body)
    if found.group('promoted') is not None:
        return released_shape(found, body)
    by = next((m.group('by') for m in (SUBSTITUTE.fullmatch(line.strip()) for line in body.splitlines()) if m), '')
    edited = ['--edited'] if EDITED in [line.strip() for line in body.splitlines()] else []
    if found.group('plan'):
        spec = f'plan:{found.group("plan")}'
        return drop_shape(spec, statuses.dropped, by, readmes_of(body)) if statuses.dropped else None
    stepped = found.group('step_name') or found.group('steps_name') or found.group('reset_name')
    if stepped:
        return [f'request:{stepped}', '--set', 'steps', *(['--edited'] if found.group('steps_name') else [])]
    if found.group('merged'):
        spec = f'request:{found.group("merged_name")}'
        was = item_at(parent, spec)
        moved = [] if was and was.get('status') == statuses.delivered else ['--to', statuses.delivered]
        return [spec, *moved, '--set', 'repos', *edited]
    kind, spec = found.group('kind'), f'request:{found.group("name")}'
    targets = {'start': statuses.doing, 'put back': statuses.to_do}
    if kind == 'drop':
        return drop_shape(spec, statuses.dropped, by, readmes_of(body)) if statuses.dropped else None
    if kind == 'repair':
        return repair_shape(spec, statuses.doing)
    if kind in targets:
        return [spec, '--to', targets[kind]] if targets[kind] else None
    if kind == 'start over':
        return [spec, '--edited']
    was = item_at(parent, spec)
    if was is None:
        return [spec, '--add']
    now = item_at(sha, spec) or {}
    return [spec, '--edited', *[word for field in changed_fields(was, now) for word in ('--set', field)]]


def readmes_of(body):
    """The READMEs the body of a commit says it wrote, relative to the data root."""
    return [m.group('path') for m in (WRITTEN.fullmatch(line.strip()) for line in body.splitlines()) if m]


def archived_shape(found, body):
    """The shape of an archive commit from its title (found: its match of TITLES) and its body, or None when the body
    lists no item, or not as many of each kind as the title counts."""
    moves = [m for m in (ARCHIVED.fullmatch(line.strip()) for line in body.splitlines()) if m]
    counts = {kind: sum(1 for m in moves if m.group('kind') == kind) for kind in ('request', 'plan')}
    if not moves or (counts['request'], counts['plan']) != (int(found.group('requests')), int(found.group('plans'))):
        return None
    targets = sorted({(m.group('kind'), m.group('now')) for m in moves})
    return [*[m.group('spec') for m in moves], *[w for kind, now in targets for w in ('--to', f'{kind}={now}')],
            *[w for path in readmes_of(body) for w in ('--new-file', path)]]  # fmt: skip


def released_shape(found, body):
    """The shape of a release commit from its title (found: its match of TITLES) and its body, or None when the body
    lists no request, not as many as the title counts, or one moved to another status than the title's."""
    moves = [m for m in (ARCHIVED.fullmatch(line.strip()) for line in body.splitlines()) if m]
    status = found.group('promoted_to')
    if (not moves or len(moves) != int(found.group('promoted'))
            or any(m.group('kind') != 'request' or m.group('now') != status for m in moves)):  # fmt: skip
        return None
    return [*[m.group('spec') for m in moves], '--to', status]
