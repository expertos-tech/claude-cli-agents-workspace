"""The three-way merge of an index file, run by git as the merge driver: merge-driver <base> <ours> <theirs>.

The items are merged one by one, by kind and name, and an item changed on both sides field by field: a side that kept
the base's value takes the other side's; both sides with the same value take it. An item or field changed on both
sides to different values, an item deleted on one side and changed on the other, or a file that is not an index is a
conflict: the file of ours is left as it was, the conflicts printed, exit 1, for a person to resolve. A clean merge is
written to ours in the form every command of the index writes (sorted, the same keys in the same order), exit 0.
"""

from . import common

GONE = object()


def three_way(base, ours, theirs):
    """(the merged value, True) of one value on three sides, or (None, False) when both sides changed it
    differently. GONE: absent on that side."""
    if ours == theirs:
        return ours, True
    if ours == base:
        return theirs, True
    if theirs == base:
        return ours, True
    return None, False


def merge_item(spec, base, ours, theirs, conflicts):
    """The merged item (GONE when deleted), its conflicts appended to conflicts."""
    value, clean = three_way(base, ours, theirs)
    if clean:
        return value
    if GONE in (ours, theirs):
        conflicts.append(f'conflict: {spec}: deleted on one side, changed on the other')
        return GONE
    base = {} if base is GONE else base
    merged = {}
    for field in sorted(set(base) | set(ours) | set(theirs)):
        value, clean = three_way(base.get(field, GONE), ours.get(field, GONE), theirs.get(field, GONE))
        if not clean:
            conflicts.append(f'conflict: {spec}: {field} changed on both sides')
        elif value is not GONE:
            merged[field] = value
    return merged


def parse_side(text, side, conflicts):
    """The data of one side's text ({'items': []} for an empty base), or None with a conflict."""
    if side == 'base' and not text.strip():
        return {'items': []}
    try:
        return common.parse(text, side)
    except common.Failed as error:
        conflicts.append(f'conflict: {str(error).removeprefix("refused: ")}')
        return None


def merge(base_text, ours_text, theirs_text):
    """(the merged text or None, the conflict lines) of the three texts of an index file."""
    conflicts = []
    sides = [parse_side(text, side, conflicts) for text, side in
             ((base_text, 'base'), (ours_text, 'ours'), (theirs_text, 'theirs'))]  # fmt: skip
    if conflicts:
        return None, conflicts
    keyed = [{(i['kind'], i['name']): i for i in data['items']} for data in sides]
    items = []
    for key in sorted(set().union(*keyed)):
        merged = merge_item(f'{key[0]}:{key[1]}', *(side.get(key, GONE) for side in keyed), conflicts)
        if merged is not GONE:
            items.append(merged)
    out = {}
    for field in sorted(set().union(*sides) - {'items'}):
        value, clean = three_way(*(data.get(field, GONE) for data in sides))
        if not clean:
            conflicts.append(f'conflict: {field} changed on both sides')
        elif value is not GONE:
            out[field] = value
    if conflicts:
        return None, conflicts
    out['items'] = items
    return common.render(out), []


def read_text(path):
    """The text of a file git gave the driver; raises a usage error when it cannot be read."""
    try:
        with open(path, encoding='utf-8') as handle:
            return handle.read()
    except (OSError, UnicodeDecodeError) as error:
        raise common.usage(f'{path} cannot be read ({error})') from error


def driver(base, ours, theirs, dry_run=False):
    """Runs the merge of the files base, ours and theirs: (exit code, lines for stdout, lines for stderr). The merge is
    written to ours unless dry_run, which prints it."""
    text, conflicts = merge(read_text(base), read_text(ours), read_text(theirs))
    if text is None:
        return common.EXIT_REFUSED, [], conflicts + [f'the index {ours} is left as ours: a person resolves it']
    if dry_run:
        return common.EXIT_OK, [text.rstrip('\n')], []
    with open(ours, 'w', encoding='utf-8') as handle:
        handle.write(text)
    return common.EXIT_OK, [], []
