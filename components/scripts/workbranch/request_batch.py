"""The moves of many requests in one transition commit: the archive of the requests and plans in a final status of the
profile (archive_operation), and the release, the moves of the requests a publication reached (reached,
release_operation), or, in a release path where a version commit is made, those moves written and staged alone
(stage_release).

What the index program answers (archive, reached, move): the docstring of ./requests.py.

Used alone, with the folder above ./workbranch/ on sys.path; nothing runs on import:

    from workbranch.request_batch import reached, stage_release

    specs, left = reached('/opt/index.py', '/srv/acme/data', 'qa', 'acme=4f2a9c1')
    print('reached:', specs, 'left:', left)
    moved, left = stage_release('/srv/release/acme', 'data', '/opt/index.py', 'qa', 'acme=4f2a9c1')
"""

import json
import os
import re

from . import common, transition
from .request_checks import show
from .request_forms import collection_of, in_repo
from .request_moves import lines_said, write_readmes

MOVED = re.compile(r'(?:would be )?moved: (?P<spec>\S+) (?P<was>\S+) -> (?P<now>\S+) \((?P<path>[^)]+)\)')


def archive_title(requests_count, plans_count):
    """The title of the transition commit of an archive."""
    return f'chore(archive): archive {requests_count} requests and {plans_count} plans'


def archive_finals(statuses):
    """{kind: the statuses an archive takes it from} as the profile names them: a request in its last released status
    (delivered when none is named after it) or dropped, a plan in promoted or dropped."""
    return {'request': {s for s in (statuses.merged[-1], statuses.dropped) if s},
            'plan': {s for s in (statuses.promoted, statuses.dropped) if s}}  # fmt: skip


def archive_moves(said, finals):
    """[(spec, from, to, path)] of the moved lines of index_py archive (said: its output, its lines "moved: <spec>
    <from> -> <to> (<path>)", or "would be moved: ..."). Raises common.Refused for an item of no kind an archive
    takes, or from a status the profile names no final status of its kind."""
    found = []
    for line in said.splitlines():
        match = MOVED.fullmatch(line.strip())
        if not match:
            continue
        spec, was = match.group('spec'), match.group('was')
        kind = spec.partition(':')[0]
        if kind not in finals:
            raise common.Refused(f'the index archives {spec}: an archive here moves only requests and plans')
        if was not in finals[kind]:
            raise common.Refused(f'the index archives {spec} from {was}, not a final status of the profile '
                                 f'({", ".join(sorted(finals[kind])) or "none"}): its archive rule and the profile '
                                 f'differ')  # fmt: skip
        found.append((spec, was, match.group('now'), match.group('path')))
    return found


def archive_operation(index_py, data, statuses, options=(), days=None, index_args=(), readme=None, told=None):
    """The operation of the transition commit of an archive: index_py archive [options] [--days <days>] on the data
    root, first with --dry-run (its items, so a rollback finds their files; none: nothing to move), then for real,
    each item from a final status of the profile (archive_finals); a README written in each collection of the archive
    that has none (readme: write_readmes' text); the title with the counts, the body listing each item (and each
    README), the shape with the status of each kind (--to <kind>=<status>) and each README (--new-file). told: a
    list that gets the lines the index program printed, for the caller to print. Raises common.Refused with the index
    program's message when it refuses."""
    finals = archive_finals(statuses)
    words = [*options, *(['--days', str(days)] if days is not None else [])]

    def run(*extra):
        """index archive, its output; common.Refused when it fails."""
        done = transition.index_run(index_py, data, *index_args, *extra, 'archive', *words)
        if done.returncode != 0:
            said = (done.stdout + done.stderr).strip().removeprefix('refused: ').removeprefix('error: ')
            raise common.Refused(f'index archive refused: {said}')
        return done.stdout

    def operation(move):
        """index --dry-run archive, then index archive; the READMEs."""
        planned = archive_moves(run('--dry-run'), finals)
        if not planned:
            move.nothing = True
            return
        move.items = [spec for spec, *_ in planned]
        said = run()
        moved = archive_moves(said, finals)
        if [m[:3] for m in moved] != [p[:3] for p in planned]:
            raise common.Refused('index archive moved other items than it said it would')
        if told is not None:
            told[:] = lines_said(said)
        written = write_readmes(data, {collection_of(path) for *_, path in moved} - {None}, readme)
        counts = {kind: sum(1 for spec, *_ in moved if spec.startswith(f'{kind}:')) for kind in ('request', 'plan')}
        move.title = archive_title(counts['request'], counts['plan'])
        lines = [f'- {spec} {was} -> {now}' for spec, was, now, _ in moved]
        lines += [f'- {path} written' for path in written]
        if days is not None:
            lines.append(f'- only the items older than {days} days in their status')
        move.body = '\n'.join(lines)
        targets = sorted({(spec.partition(':')[0], now) for spec, _, now, _ in moved})
        move.shape = [*move.items, *[w for kind, now in targets for w in ('--to', f'{kind}={now}')],
                      *[w for path in written for w in ('--new-file', path)]]  # fmt: skip

    return operation


# A release: the moves of the requests a publication reached (index_py reached <status> --at ... --left --json, the
# requests of the status before <status> whose recorded commits every repository named holds), each with the reason of
# those left.


def release_title(count, status):
    """The title of the transition commit of a release."""
    return f'chore(requests): promote {count} requests to {status}'


def reached(index_py, data, status, at, index_args=(), rev=None):
    """([request:<name> reached], [(request:<name> left, why it stays)]) of index_py reached <status> --at <at> --left
    --json on the data root (rev: --in <rev>, the index as that commit holds it), requests only, each sorted. Raises
    common.Usage when the index program says the call is wrong (exit 2), common.Refused when it fails otherwise."""
    extra = ['--in', rev] if rev else []
    done = transition.index_run(index_py, data, *index_args, 'reached', status, '--at', at, '--left', '--json', *extra)
    said = (done.stdout + done.stderr).strip()
    for prefix in ('error: ', 'refused: '):
        said = said.removeprefix(prefix)
    if done.returncode == 2:
        raise common.Usage(f'index reached: {said}')
    if done.returncode != 0:
        raise common.Refused(f'index reached refused: {said}')
    try:
        found = json.loads(done.stdout)
        items = [common_spec(item) for item in found['items']]
        left = [(entry['item'], entry['why']) for entry in found.get('left') or []]
    except (ValueError, KeyError, TypeError) as error:
        raise common.Refused(f'index reached gave no items and left: {error}') from error
    return (sorted(spec for spec in items if spec.startswith('request:')),
            sorted((spec, why) for spec, why in left if spec.startswith('request:')))  # fmt: skip


def common_spec(item):
    """<kind>:<name> of an item of the index."""
    return f'{item["kind"]}:{item["name"]}'


def release_moves(index_py, data, specs, status, index_args=()):
    """Moves each request of specs to status (index_py move), in order; returns [(spec, from, its path before, its path
    after)], the paths as the index records them. Raises common.Refused with the index program's message, the moves
    made before it named."""
    moved = []
    for spec in specs:
        code, item, said = show(index_py, data, spec, index_args)
        if code != 0:
            raise common.Refused(f'{spec}: {said}')
        done = transition.index_run(index_py, data, *index_args, 'move', spec, status)
        if done.returncode != 0:
            said = (done.stdout + done.stderr).strip().removeprefix('refused: ').removeprefix('error: ')
            raise common.Refused(f'index move {spec} {status} refused: {said}')
        _, now, _ = show(index_py, data, spec, index_args)
        moved.append((spec, item.get('status'), item.get('path', ''), (now or {}).get('path', '')))
    return moved


def release_operation(index_py, data, status, at, told, index_args=(), read=None):
    """The operation of the transition commit of a release: the requests index_py reached gives on the data root
    moved to status, one body line "- request:<name> <from> -> <status>" each, the title with their count, the shape
    those items --to status; none reached: nothing to move. told: a dict the operation fills, "left" with [(spec,
    why)] of the requests that stay and "moved" with [(spec, from)]. read: the data root in its repository, where
    reached reads the index as the commit move.base holds it (reached --in), when data is a copy of it outside any
    work tree (transition.commit_from_head); None: reached reads data as it is. Raises common.Refused with the index
    program's message when it refuses."""

    def operation(move):
        """index reached --left, then index move of each."""
        if read:
            specs, left = reached(index_py, read, status, at, index_args, rev=move.base)
        else:
            specs, left = reached(index_py, data, status, at, index_args)
        told['left'], told['moved'] = left, []
        if not specs:
            move.nothing = True
            return
        move.items = list(specs)
        moved = release_moves(index_py, data, specs, status, index_args)
        told['moved'] = [(spec, was) for spec, was, _, _ in moved]
        move.title = release_title(len(moved), status)
        move.body = '\n'.join(f'- {spec} {was} -> {status}' for spec, was, _, _ in moved)
        move.shape = [*specs, '--to', status]

    return operation


def stage_release(path, data_rel, index_py, status, at, index_args=()):
    """Stages in the repository checkout at path (a release path, where a version commit is made) the moves of the
    requests index_py reached gives on its data root <path>/<data_rel> to status: each moved by index_py move, then
    only their files (before and after) and the index.json of their collections staged (git add), nothing else written
    or staged. Returns ([(spec, from)] moved, [(spec, why)] left); none reached: nothing written. Raises common.Refused
    when the data root holds changes not committed (nothing written), or when a move or the staging fails (what it
    wrote put back)."""
    data = os.path.join(path, data_rel) if data_rel != '.' else path
    where = transition.prefix_of(data_rel) or '.'
    dirty = common.out(path, 'status', '--porcelain', '--untracked-files=all', '--', where, check=False)
    if dirty:
        raise common.Refused(f'the data root of {path} has changes not committed ({"; ".join(dirty.splitlines())}): '
                             f'commit or put them away first; nothing was staged')  # fmt: skip
    specs, left = reached(index_py, data, status, at, index_args)
    if not specs:
        return [], left
    paths = set()

    def undo():
        """Puts the data root back as HEAD holds it: what this run wrote and staged, nothing else (it was clean)."""
        common.git(path, 'reset', '-q', '--', where, check=False)
        common.git(path, 'checkout', '-q', 'HEAD', '--', where, check=False)
        listed = common.out(path, 'ls-files', '--others', '--exclude-standard', '-z', '--', where, check=False)
        for rel in [p for p in listed.split('\0') if p]:
            full = os.path.join(path, rel)
            if os.path.isfile(full) or os.path.islink(full):
                os.remove(full)
                try:
                    os.removedirs(os.path.dirname(full))
                except OSError:
                    pass

    try:
        moved = release_moves(index_py, data, specs, status, index_args)
        for _, _, before, after in moved:
            for item_path in (before, after):
                parts = [part for part in str(item_path).split('/') if part]
                paths.add(in_repo(data_rel, item_path))
                if len(parts) > 2:
                    paths.add(f'{transition.prefix_of(data_rel)}{parts[1]}/index.json')
        common.git(path, 'add', '-A', '--', *sorted(paths))
    except common.Refused:
        undo()
        raise
    return [(spec, was) for spec, was, _, _ in moved], left
