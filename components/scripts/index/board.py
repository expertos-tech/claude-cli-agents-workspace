"""What the index says of its items, read only: list, next, history, repairs and the status board.

Every status, kind and word comes from the configuration; every line is sorted, so the same index gives the same
output.
"""

import json

from . import common, eligible, store


def kind_order(cfg):
    """{kind: its place in the configuration}."""
    return {kind: number for number, kind in enumerate(cfg.kinds)}


def by_config(cfg, items):
    """Items sorted by their kind's place in the configuration, then their status's place in it, then name."""
    places = kind_order(cfg)

    def key(item):
        """The sort key of one item; unknown kinds and statuses last."""
        kind = item['kind']
        statuses = cfg.statuses(kind) if kind in cfg.kinds else []
        place = statuses.index(item['status']) if item['status'] in statuses else len(statuses)
        return places.get(kind, len(places)), kind, place, item['status'], item['name']

    return sorted(items, key=key)


def listed(root, cfg, status=None, kind=None):
    """The lines of list: "<kind>:<name> <status>" of each item, filtered by status and kind. An unknown kind or a
    status of no kind (of the kind given): a usage error."""
    if kind is not None and kind not in cfg.kinds:
        raise common.usage(f'unknown kind {kind} (the configuration has: {", ".join(sorted(cfg.kinds))})')
    if status is not None:
        kinds = [kind] if kind else list(cfg.kinds)
        if not any(status in cfg.statuses(k) for k in kinds):
            raise common.usage(f'{status} is not a status of {kind or "any kind"}')
    items = [i for _, i in store.items_of(store.load_all(root))
             if (kind is None or i['kind'] == kind) and (status is None or i['status'] == status)]  # fmt: skip
    return [f'{common.spec_of(i)} {i["status"]}' for i in by_config(cfg, items)]


def rank(value):
    """A sort key of a field value that compares across types: numbers, then texts, then anything else; missing
    last."""
    if isinstance(value, bool) or value is None:
        return (3, 0, json.dumps(value))
    if isinstance(value, (int, float)):
        return (0, value, '')
    if isinstance(value, str):
        return (1, 0, value)
    return (2, 0, json.dumps(value, sort_keys=True))


def candidates(cfg, indexes):
    """The items that may be the next one, in order: of a kind with start rules, in its first status, sorted by the
    kind's start order fields, then kind and name."""
    found = []
    for _, item in store.items_of(indexes):
        kind = item['kind']
        if kind not in cfg.kinds or cfg.start(kind) is None or item['status'] != cfg.first(kind):
            continue
        order = cfg.start(kind).get('order', [])
        found.append(([rank(item[f]) if f in item else (4, 0, '') for f in order], kind, item['name'], item))
    return [entry[3] for entry in sorted(found, key=lambda e: (e[0], e[1], e[2]))]


def next_item(root, cfg, indexes=None):
    """(the spec of the item to start next or None, the lines of the items held on the way). The next item is the
    first candidate eligible (exit 0 of eligible); a held one is named ("held: <spec>: <reasons>"), a refused one
    (not ready, a malformed relation) skipped."""
    indexes = store.load_all(root) if indexes is None else indexes
    held = []
    for item in candidates(cfg, indexes):
        spec = common.spec_of(item)
        code, _, reasons = eligible.verdict(root, cfg, spec, indexes)
        if code == common.EXIT_OK:
            return spec, held
        if code == common.EXIT_ASK:
            held.append(f'held: {spec}: {"; ".join(reasons)}')
    return None, held


def entry_line(entry):
    """One history entry: "<from> -> <to>", then "; <field>: <value>" of its other fields, sorted."""
    if not isinstance(entry, dict):
        return json.dumps(entry, ensure_ascii=False)
    rest = [f'; {k}: {v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)}'
            for k, v in sorted(entry.items()) if k not in ('from', 'to')]  # fmt: skip
    return f'{entry.get("from")} -> {entry.get("to")}' + ''.join(rest)


def history(root, spec):
    """The lines of history: one per move of the item, in order."""
    _, _, item = store.find(root, spec)
    return [entry_line(entry) for entry in item.get('history') or []]


def repairs(root, cfg):
    """The lines of repairs: "<spec> <from> -> <to>: <reason>" of each move made by move --repair, items in the order
    of the configuration, moves in order."""
    lines = []
    for item in by_config(cfg, [i for _, i in store.items_of(store.load_all(root))]):
        for entry in item.get('history') or []:
            if isinstance(entry, dict) and entry.get('repair') is True:
                lines.append(f'{common.spec_of(item)} {entry.get("from")} -> {entry.get("to")}: {entry.get("reason")}')
    return lines


WORKS_FORMS = (
    'an object {"<work>": "<kind>:<name>"} or a list [{"work": "<work>", "request": "<kind>:<name>", '
    '"clones": ["<path>", ...], "sessions": ["<name>", ...]}] (clones and sessions optional)'
)


def strings(value):
    """True when value is a list of strings."""
    return isinstance(value, list) and all(isinstance(v, str) for v in value)


def work_entries(works):
    """[(work, spec text, sessions)] of the --works value, in work order, or None when it is neither form: the object
    {"<work>": "<kind>:<name>"} (no sessions), or the list of {"work", "request", "clones" and "sessions" optional,
    other keys ignored}."""
    if isinstance(works, dict):
        if not all(isinstance(k, str) and isinstance(v, str) for k, v in works.items()):
            return None
        return [(work, works[work], []) for work in sorted(works)]
    if not isinstance(works, list):
        return None
    entries = []
    for entry in works:
        if (
            not isinstance(entry, dict)
            or not isinstance(entry.get('work'), str)
            or not isinstance(entry.get('request'), str)
            or not all(strings(entry[key]) for key in ('clones', 'sessions') if key in entry)
        ):
            return None
        entries.append((entry['work'], entry['request'], list(entry.get('sessions') or [])))
    return sorted(entries, key=lambda e: e[0])


def parse_works(text):
    """{spec: [works]} of the --works JSON, either form of work_entries; a work with sessions reads
    "<work> (<session>, ...)". Raises a usage error."""
    try:
        works = json.loads(text)
    except ValueError as error:
        raise common.usage(f'--works is not JSON ({error})') from error
    entries = work_entries(works)
    if entries is None:
        raise common.usage(f'--works: {WORKS_FORMS}')
    linked = {}
    for work, request, sessions in entries:
        kind, name = common.parse_spec(request)
        shown = f'{work} ({", ".join(sessions)})' if sessions else work
        linked.setdefault(f'{kind}:{name}', []).append(shown)
    return linked


def board(root, cfg, works=None, language=None, group=None, hint=None):
    """The lines of the status board: a heading (group, else the data root's name), then for each kind of the
    configuration, each of its statuses with its count and its items, each with the works linked to it; the works
    linked to an item not in the index ("unknown <spec>  works: ..."); the next item. Words in language when the
    configuration has labels for it. hint: the command
    printed after the next item ({spec}, {name} replaced)."""
    linked = dict(works or {})
    indexes = store.load_all(root)
    items = [i for _, i in store.items_of(indexes)]
    word = lambda w: cfg.label(language, w)  # noqa: E731
    lines = [group or store.root_name(root)]
    for kind in cfg.kinds:
        lines.append(kind)
        for status in cfg.statuses(kind):
            here = sorted((i for i in items if i['kind'] == kind and i['status'] == status), key=lambda i: i['name'])
            lines.append(f'  {word(status)} ({len(here)})')
            for item in here:
                spec = common.spec_of(item)
                tail = f'  {word("works")}: {", ".join(linked.pop(spec))}' if spec in linked else ''
                lines.append(f'    {item["name"]}{tail}')
    for spec in sorted(linked):
        lines.append(f'{word("unknown")} {spec}  {word("works")}: {", ".join(linked[spec])}')
    spec, _ = next_item(root, cfg, indexes) if any(cfg.start(k) for k in cfg.kinds) else (None, [])
    lines.append(f'{word("next")}: {spec or word("none")}')
    if spec and hint:
        lines.append(f'hint: {fill(hint, spec)}')
    return lines


def fill(template, spec):
    """A hint command with {spec} and {name} replaced."""
    return template.replace('{spec}', spec).replace('{name}', spec.partition(':')[2])
