"""The references of an item in the after and notWith of the others, moved to its substitute when it is dropped.

An item's after and notWith are objects {"<kind>:<name>" or "<name>" (same kind as the item): "required" or
"suggested"} (eligible.py). When an item is dropped with a substitute, every other item that names it there names the
substitute in its place, with the same kind of link: an item that already names the substitute keeps one entry, the
stronger kind ("required" over "suggested"); the substitute itself never lists itself, so it only loses the entry. The
drop applies it (moves.drop); the shape check of the drop's commit computes it again (shape --references) and accepts
those changes alone.
"""

from . import common, eligible

FIELDS = ('after', 'notWith')


def resolve(key, own_kind):
    """The <kind>:<name> a key of after or notWith names: itself with a kind, else of the item's own kind."""
    return key if ':' in key else f'{own_kind}:{key}'


def substitute_of(dropped, by):
    """The <kind>:<name> of the substitute: by with a kind, else of the dropped item's kind. Raises a usage error when
    it is not an item, or is the dropped item itself."""
    kind = common.parse_spec(dropped)[0]
    spec = resolve(str(by), kind)
    common.parse_spec(spec)
    if spec == dropped:
        raise common.usage(f'{dropped} cannot be its own substitute')
    return spec


def moved_field(value, own, dropped, substitute):
    """(the new value of one after or notWith of the item own (its <kind>:<name>), [(the key of the dropped item, the
    key now naming the substitute, or None when the entry went)]) with the dropped item replaced by the substitute; the
    value itself and [] when it names no dropped item (or is no object)."""
    if not isinstance(value, dict):
        return value, []
    own_kind = own.partition(':')[0]
    gone = [key for key in value if resolve(key, own_kind) == dropped]
    if not gone:
        return value, []
    level = value[gone[0]]
    for key in gone[1:]:
        level = eligible.strongest(level, value[key])
    if own == substitute:
        return {k: v for k, v in value.items() if k not in gone}, [(gone[0], None)]
    there = [key for key in value if resolve(key, own_kind) == substitute]
    if there:
        new_key = there[0]
        new = {k: v for k, v in value.items() if k not in gone}
        new[new_key] = eligible.strongest(value[new_key], level)
        return new, [(gone[0], new_key)]
    sub_kind, sub_name = substitute.split(':', 1)
    new_key = sub_name if ':' not in gone[0] and sub_kind == own_kind else substitute
    new = {}
    for key, text in value.items():
        if key == gone[0]:
            new[new_key] = level
        elif key not in gone:
            new[key] = text
    return new, [(gone[0], new_key)]


def moved(item, dropped, substitute):
    """({field: its new value} of the fields of item that change, [the lines "moved: <kind>:<name> <field> <dropped
    key> -> <substitute key>", "-> none (the substitute itself)" when the substitute loses the entry]). The dropped
    item itself never changes."""
    own = common.spec_of(item)
    if own == dropped:
        return {}, []
    changes, lines = {}, []
    for field in FIELDS:
        if field not in item:
            continue
        new, said = moved_field(item[field], own, dropped, substitute)
        if not said:
            continue
        changes[field] = new
        for was, now in said:
            lines.append(f'moved: {own} {field} {was} -> {now if now else "none (the substitute itself)"}')
    return changes, lines
