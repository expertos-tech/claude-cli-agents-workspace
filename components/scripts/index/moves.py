"""The moves of several items or with a meaning of their own: archive and drop.

The statuses they move to and from come from the configuration (a kind's "archive" and "drop"), never from this code.
The commit of what they change is the caller's.
"""

import datetime
import os
import subprocess

from . import common, references, store


def entered(root, item):
    """The time (epoch seconds) the file of an item was added at its path, from git; None when git has no commit of
    it there."""
    path = store.file_of(root, item)
    done = subprocess.run(['git', '-C', root, 'log', '-1', '--diff-filter=A', '--format=%ct', '--',
                           os.path.realpath(path)], capture_output=True, text=True, check=False)  # fmt: skip
    text = done.stdout.strip()
    return int(text) if done.returncode == 0 and text.isdigit() else None


def day(text):
    """The epoch seconds of a date yyyy-mm-dd, at midnight UTC. Raises a usage error."""
    try:
        when = datetime.datetime.strptime(text, '%Y-%m-%d').replace(tzinfo=datetime.timezone.utc)
    except ValueError as error:
        raise common.usage(f'not a date yyyy-mm-dd: {text}') from error
    return int(when.timestamp())


def in_git(root):
    """Raises a usage error when the data root is not in a git work tree (archive --days reads the dates from git)."""
    done = subprocess.run(['git', '-C', root, 'rev-parse', '--is-inside-work-tree'], capture_output=True, text=True,
                          check=False)  # fmt: skip
    if done.returncode != 0 or done.stdout.strip() != 'true':
        raise common.usage(f'archive --days reads the dates from git: the data root is in no git repository: {root}')


def archive(root, cfg, kinds, days=None, today=None, dry_run=False):
    """Moves to its kind's archive status every item of kinds in one of the kind's final statuses (its archive
    "from"); with days, only those whose file was added at its path more than days days before today (yyyy-mm-dd;
    None: the current date). Returns the lines to print: one per move, then "archived: <kind> <n>, ..."."""
    for kind in kinds:
        if not cfg.rule(kind, 'archive'):
            raise common.usage(f'the configuration has no archive for {kind}')
    limit = None
    if days is not None:
        in_git(root)
        now = day(today) if today else int(datetime.datetime.now(datetime.timezone.utc).timestamp())
        limit = now - days * 86400
    indexes = store.load_all(root)
    lines, counts = [], {kind: 0 for kind in kinds}
    final = [i for _, i in store.items_of(indexes) if i['kind'] in kinds]
    final = [i for i in final if i['status'] in cfg.rule(i['kind'], 'archive')['from']]
    chosen = sorted(final, key=lambda i: (i['kind'], i['name']))
    for item in chosen:
        if limit is not None:
            when = entered(root, item)
            if when is None or when > limit:
                continue
        target = cfg.rule(item['kind'], 'archive')['status']
        lines.extend(store.move(root, cfg, common.spec_of(item), target, dry_run=dry_run, indexes=indexes))
        counts[item['kind']] += 1
    verb = 'would be archived' if dry_run else 'archived'
    return lines + [f'{verb}: {", ".join(f"{kind} {counts[kind]}" for kind in kinds)}']


def drop(root, cfg, spec, reason=None, by=None, dry_run=False):
    """Moves an item to its kind's drop status, the reason and who dropped it (both optional) kept in that history
    entry. With by (the substitute: <name> of the dropped item's kind, or <kind>:<name>), every other item whose after
    or notWith names the dropped item names the substitute in its place (references.py), one line "moved: <kind>:<name>
    <after|notWith> <dropped> -> <substitute>" each; with no by, they stay. Returns the lines to print."""
    kind, _ = common.parse_spec(spec, cfg.kinds)
    target = cfg.rule(kind, 'drop')
    if not target:
        raise common.usage(f'the configuration has no drop for {kind}')
    substitute = references.substitute_of(spec, by) if by else None
    extra = {key: value for key, value in (('reason', reason), ('by', by)) if value}
    lines = store.move(root, cfg, spec, target, dry_run=dry_run, extra=extra)
    if substitute is None:
        return lines
    indexes, changed = store.load_all(root), set()
    for collection, item in store.items_of(indexes):
        changes, said = references.moved(item, spec, substitute)
        if not said:
            continue
        item.update(changes)
        changed.add(collection)
        lines.extend(f'would be {line}' if dry_run else line for line in said)
    if not dry_run:
        for collection in sorted(changed):
            store.save(root, indexes, collection)
    return lines
