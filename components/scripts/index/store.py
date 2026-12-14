"""The items of a data root: find, add, move, set, save and check.

The collections of a data root are the folders right under it holding an index.json. An item's path is relative to
the folder above the data root: <data root name>/<file relative to the data root>. Every function takes the data root
(and the configuration, when it needs one) as a parameter; dry_run: nothing is written, the lines say what would be.
"""

import os

from . import common, eligible


def root_name(root):
    """The name of the data root, the first part of every item path."""
    return os.path.basename(os.path.realpath(root))


def collections(root):
    """The collections of the data root: the folders right under it that hold an index.json, sorted."""
    if not os.path.isdir(root):
        raise common.usage(f'the data root is no folder: {root}')
    return sorted(
        name for name in os.listdir(root) if name != '.git' and os.path.isfile(os.path.join(root, name, common.INDEX))
    )


def index_path(root, collection):
    """The index.json of a collection."""
    return os.path.join(root, collection, common.INDEX)


def load_all(root):
    """{collection: its data} of every collection of the data root."""
    return {name: common.read(index_path(root, name)) for name in collections(root)}


def items_of(indexes):
    """Every (collection, item) of loaded indexes, in the order of the collections."""
    return [(name, item) for name in sorted(indexes) for item in indexes[name]['items']]


def lookup(indexes, kind, name):
    """(collection, item) of kind:name in loaded indexes, or (None, None). Raises a usage error when two collections
    record it."""
    found = [(c, i) for c, i in items_of(indexes) if i['kind'] == kind and i['name'] == name]
    if len(found) > 1:
        raise common.usage(f'{kind}:{name} is recorded in {" and ".join(c for c, _ in found)}: fix the index')
    return found[0] if found else (None, None)


def find(root, spec, indexes=None):
    """(indexes, collection, item) of an item; an item that is not in the index: Failed exit 2."""
    kind, name = common.parse_spec(spec)
    indexes = load_all(root) if indexes is None else indexes
    collection, item = lookup(indexes, kind, name)
    if item is None:
        raise common.Failed(common.EXIT_USAGE, f'error: no {kind}:{name} in the index')
    return indexes, collection, item


def file_of(root, item):
    """The absolute path of an item's file, from its recorded path (its first part, the data root's name, dropped)."""
    parts = [part for part in item['path'].split('/') if part]
    return os.path.join(root, *parts[1:])


def record_path(root, rel):
    """The recorded path of a file relative to the data root."""
    return f'{root_name(root)}/{rel}'


def add(root, cfg, kind, name, fields, dry_run=False):
    """Records kind:name in the first status of its kind, with its fields; returns the lines to print."""
    common.parse_spec(f'{kind}:{name}', cfg.kinds)
    values = common.parse_fields(fields)
    indexes = load_all(root)
    if lookup(indexes, kind, name)[1] is not None:
        raise common.refused(f'{kind}:{name} is in the index already')
    status = cfg.first(kind)
    collection = cfg.collection(kind, status)
    item = {'kind': kind, 'name': name, 'status': status, 'path': record_path(root, cfg.file(kind, status, name))}
    item.update(values)
    line = f'added: {kind}:{name} in {status} ({item["path"]})'
    if dry_run:
        return [f'would be {line}']
    data = indexes.get(collection, {'items': []})
    data['items'].append(item)
    common.write(index_path(root, collection), data)
    return [line]


def remove_empty(folder, root):
    """Removes folder and its empty parents, up to the data root (never removed)."""
    stop = os.path.realpath(root)
    folder = os.path.realpath(folder)
    while folder != stop and folder.startswith(stop + os.sep):
        try:
            os.rmdir(folder)
        except OSError:
            return
        folder = os.path.dirname(folder)


def move(root, cfg, spec, target, anyway=False, dry_run=False, extra=None, indexes=None):
    """Moves an item's file and its status to target, appending {from, to} to its history; anyway (--start-anyway): a
    start by the person's decision, the reasons it was held printed as "accepted: <reasons>" and kept in that history
    entry; extra: more fields of that entry (a repair's reason, a drop's reason and author). indexes: loaded already,
    for several moves in a row. Returns the lines to print."""
    kind, name = common.parse_spec(spec, cfg.kinds)
    if target not in cfg.statuses(kind):
        raise common.usage(f'{target} is not a status of {kind} ({", ".join(cfg.statuses(kind))})')
    indexes, collection, item = find(root, spec, indexes)
    old_status = item['status']
    if old_status == target:
        raise common.refused(f'{spec} is in {target} already')
    lines, entry = [], {'from': old_status, 'to': target, **(extra or {})}
    if anyway:
        code, said, reasons = eligible.verdict(root, cfg, spec, indexes)
        if code == common.EXIT_REFUSED:
            raise common.refused(f'{spec} does not start, not even by decision: ' + '; '.join(
                line.removeprefix('refused: ') for line in said if line.startswith('refused: ')))  # fmt: skip
        if code == common.EXIT_ASK:
            entry['accepted'] = '; '.join(reasons)
            lines.append(f'accepted: {entry["accepted"]}')
    old_file = file_of(root, item)
    new_rel = cfg.file(kind, target, name)
    new_file = os.path.join(root, new_rel)
    if not os.path.isfile(old_file):
        raise common.refused(f'{spec} has no file at {item["path"]}')
    if new_file != old_file and os.path.lexists(new_file):
        raise common.refused(f'{record_path(root, new_rel)} exists already: {spec} cannot move there')
    new_collection = cfg.collection(kind, target)
    line = f'moved: {spec} {old_status} -> {target} ({record_path(root, new_rel)})'
    if dry_run:
        return lines + [f'would be {line}']
    if new_file != old_file:
        os.makedirs(os.path.dirname(new_file), exist_ok=True)
        os.rename(old_file, new_file)
        remove_empty(os.path.dirname(old_file), root)
    item['status'], item['path'] = target, record_path(root, new_rel)
    item['history'] = list(item.get('history') or []) + [entry]
    if new_collection != collection:
        indexes[collection]['items'].remove(item)
        common.write(index_path(root, collection), indexes[collection])
        data = indexes.setdefault(new_collection, {'items': []})
        data['items'].append(item)
        common.write(index_path(root, new_collection), data)
    else:
        common.write(index_path(root, collection), indexes[collection])
    return lines + [line]


def save(root, indexes, collection):
    """Writes the index of one collection of loaded indexes."""
    common.write(index_path(root, collection), indexes[collection])


def set_fields(root, spec, fields, dry_run=False):
    """Sets fields of an item (<field>=<value>, JSON when it parses as JSON); returns the lines to print."""
    if not fields:
        raise common.usage('set needs one <field>=<value> or more')
    values = common.parse_fields(fields)
    indexes, collection, item = find(root, spec)
    line = f'set: {spec} {", ".join(sorted(values))}'
    if dry_run:
        return [f'would be {line}']
    item.update(values)
    common.write(index_path(root, collection), indexes[collection])
    return [line]


def check(root, cfg=None):
    """The problems of the indexes of the data root, one "FAIL check: ..." line each: each a JSON object with a list of
    items, each item recorded once in the whole data root, its path under the data root's name. With a configuration,
    also: its kind known, its status one of its kind, its path the layout's, in the collection the layout says, and its
    file there."""
    problems, seen = [], {}
    for collection in collections(root):
        try:
            with open(index_path(root, collection), encoding='utf-8') as handle:
                data = common.parse(handle.read(), f'{collection}/{common.INDEX}')
        except (OSError, UnicodeDecodeError) as error:
            problems.append(f'FAIL check: {collection}/{common.INDEX}: cannot be read ({error})')
            continue
        except common.Failed as error:
            problems.append(f'FAIL check: {str(error).removeprefix("refused: ")}')
            continue
        for item in data['items']:
            spec = common.spec_of(item)
            where = f'{collection}/{common.INDEX}: {spec}'
            if spec in seen:
                problems.append(f'FAIL check: {where} is recorded in {seen[spec]} too')
            seen[spec] = collection
            if item['path'].split('/')[0] != root_name(root):
                problems.append(f'FAIL check: {where}: its path {item["path"]} is not under {root_name(root)}/')
            if cfg is None:
                continue
            if item['kind'] not in cfg.kinds:
                problems.append(f'FAIL check: {where}: unknown kind')
                continue
            if item['status'] not in cfg.statuses(item['kind']):
                problems.append(f'FAIL check: {where}: {item["status"]} is not a status of {item["kind"]}')
                continue
            rel = cfg.file(item['kind'], item['status'], item['name'])
            if item['path'] != record_path(root, rel):
                problems.append(f'FAIL check: {where}: its path is {item["path"]}, the layout says '
                                f'{record_path(root, rel)}')  # fmt: skip
            if cfg.collection(item['kind'], item['status']) != collection:
                problems.append(f'FAIL check: {where}: recorded here, the layout says '
                                f'{cfg.collection(item["kind"], item["status"])}/{common.INDEX}')  # fmt: skip
            if not os.path.isfile(os.path.join(root, rel)):
                problems.append(f'FAIL check: {where}: no file at {record_path(root, rel)}')
    return problems
