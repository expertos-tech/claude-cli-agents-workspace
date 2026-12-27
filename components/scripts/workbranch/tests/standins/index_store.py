"""Stand-in of the index program the work branch libraries are given (index_py). Tests only.

The index of a data root: one <collection>/index.json per collection ({"items": [...]}), each item a file of the data
root recorded with its kind, name, status, its path relative to the folder above the data root (<data root
name>/<file>) and its fields. The global options come before the command: --root <data root> (every command),
--config <file>, the configuration of ./index/ (its kinds: the statuses, the first one where add records an item, the
file of each status, "file" and "files", whose first folder is the item's collection, "start" with its "done"
statuses, "archive" with its "from" and "status", "steps", the statuses of a step, the last done, and "repair" with its
"from" and "to"), which add, move, eligible, archive, steps-left, steps-reset, set --step and reached need (exit 2
without it), as the real index program does, and --dry-run (archive and drop write nothing).

  add <kind> <name> [<field>=<value>...]   records an item (true and false become booleans)
  show <kind>:<name> --json                prints {"item": {...}}; an unknown item: exit 2
  move <kind>:<name> <status> [--start-anyway | --repair --reason <text>]
                                           moves its file and its status; --start-anyway: the reasons of a start held
                                           by the person's decision printed as "accepted: <reasons>"; --repair: the
                                           kind's "repair" move of an item with a step not done, "repair: <text>"
                                           printed (another move, or no step left: exit 1; no reason: exit 2; the
                                           stand-in keeps no history)
  steps-left <kind>:<name>                 "<id> <status>" of each step not done: exit 1 when any, 0 when none
  set <kind>:<name> <field>=<value>        sets a field (JSON when it parses as JSON)
  set <kind>:<name> --step <id> <field>=<value>...
                                           sets fields of one step of the item; an unknown step: exit 2
  steps-reset <kind>:<name> [--keep <id>...]
                                           puts back to the first step status every done step not kept, its base and
                                           sha removed
  drop <kind>:<name> [--reason <text>] [--by <name>]
                                           moves it to its kind's "drop" status of the configuration (none: exit 2),
                                           as move does; the reason and by are not kept (the stand-in keeps no
                                           history); with --by, each other item whose after or notWith names it
                                           names the substitute instead (the stronger link when it named both; the
                                           substitute itself only loses it), one line "moved: <kind>:<name>
                                           <after|notWith> <dropped> -> <substitute>" each ("-> none (the substitute
                                           itself)")
  eligible <kind>:<name>                   exit 0 "eligible: <kind>:<name>" for an item in its first status with ready
                                           true, else refused (exit 1); one whose field after ({"<name>": "required"})
                                           names an item not in a done status is held only by the person's decision:
                                           exit 3, "ask: <kind>:<name>: after <kind>:<other> (in <status>)"; a
                                           "suggested" one prints a "warning: ..." line, never a hold
  archive [--<kind>s]... [--days <n> [--today <yyyy-mm-dd>]]
                                           moves to its kind's archive status every item in one of its "from"
                                           statuses (of the kinds given, else of every kind with an archive rule),
                                           sorted by kind and name; --days: only those whose file git added at its
                                           path more than <n> days before today; one line "moved: <spec> <from> ->
                                           <to> (<path>)" each ("would be moved: ..." with --dry-run), then
                                           "archived: <kind> <n>, ..." ("would be archived: ...")
  shape <commit> <kind>:<name>... [--to <status> | --to <kind>=<status>]... [--set <field>]... [--edited | --add]
        [--new-file <path>]... [--references <substitute>] [--repair] [--root-only]
                                           the commit, on its parent, is that move alone: only the items' files (a
                                           pure rename unless --edited) and their index.json files changed, the
                                           indexes only in the items' status, path and the fields of --set; --to
                                           <kind>=<status>: the status of the items of that kind; --add: the items
                                           are new, in the index after the commit only; --new-file: a file of the
                                           data root the commit may add, absent before; --references: other items
                                           may change, in any index, only by the drop's moved references; --repair:
                                           each item moves (the stand-in keeps no history to judge); --root-only:
                                           a path outside the data root is not judged; prints
                                           "shape: ok <sha>
                                           (...)" or one "FAIL shape: ..." line per problem, exit 1
  reached <status> --at <repository>=<rev>[,...] [--left] [--in <commit>] [--json]
                                           the items of the status before <status> whose recorded commits (repos)
                                           every repository named holds (the own repository by its folder's name,
                                           another by its path); --left: "<kind>:<name> stays: <why>" of the others
                                           ("left" with --json); --in: the index as that commit holds it
  check                                    every index.json of the data root is a JSON object with a list of items
  merge-driver <base> <ours> <theirs>      merges three index files into <ours>, item by item, an item both sides
                                           changed field by field; a field both changed differently, or an item one
                                           deleted: <ours> as it was, one line "conflict: ..." each, exit 1
"""

import datetime
import json
import os
import subprocess
import sys


class Failed(Exception):
    """A refusal: exit code and the message."""

    def __init__(self, code, message):
        """Keeps the exit code and the message."""
        super().__init__(message)
        self.code = code


def index_file(root, collection):
    """The index.json of a collection of the data root."""
    return os.path.join(root, collection, 'index.json')


def load(root, collection):
    """The items of a collection ([] when it has no index yet)."""
    path = index_file(root, collection)
    if not os.path.isfile(path):
        return []
    with open(path, encoding='utf-8') as handle:
        return json.load(handle)['items']


def save(root, collection, items):
    """Writes the items of a collection, sorted by name."""
    os.makedirs(os.path.join(root, collection), exist_ok=True)
    with open(index_file(root, collection), 'w', encoding='utf-8') as handle:
        json.dump({'items': sorted(items, key=lambda item: item['name'])}, handle, indent=2)
        handle.write('\n')


def read_config(path):
    """{kind: its rules (file, files, statuses, done, archive, drop)} of the configuration file; Failed exit 2 when it
    cannot be read."""
    try:
        with open(path, encoding='utf-8') as handle:
            kinds = json.load(handle)['kinds']
        return {kind: {'file': rules['file'], 'files': rules.get('files') or {}, 'statuses': rules['statuses'],
                       'done': (rules.get('start') or {}).get('done', []), 'archive': rules.get('archive'),
                       'drop': rules.get('drop'), 'steps': rules.get('steps'), 'repair': rules.get('repair')}
                for kind, rules in kinds.items()}  # fmt: skip
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        raise Failed(2, f'error: the configuration {path} cannot be read: {error}') from error


# The layout with no configuration given: enough to find an item; add, move, eligible and archive read the
# configuration's.
KINDS = {
    'request': {'file': 'requests/{status}/{name}.md', 'files': {}, 'statuses': None, 'done': None, 'archive': None},
    'plan': {'file': 'plans/{status}/{name}.md', 'files': {}, 'statuses': None, 'done': None, 'archive': None},
}


def parse_spec(spec):
    """(kind, name) of <kind>:<name>."""
    kind, _, name = spec.partition(':')
    if kind not in KINDS or not name:
        raise Failed(2, f'error: not an item: {spec}')
    return kind, name


def file_rel(kind, status, name):
    """The file of an item of kind in status, relative to the data root (the configuration's layout)."""
    rules = KINDS[kind]
    return rules['files'].get(status, rules['file']).replace('{status}', status).replace('{name}', name)


def collections(root):
    """The collections of the data root: the folders right under it holding an index.json, sorted."""
    return sorted(name for name in os.listdir(root) if os.path.isfile(index_file(root, name)))


def find(root, spec):
    """(its collection, the items of its collection, the item) of a spec; an unknown item: Failed exit 2."""
    kind, name = parse_spec(spec)
    for collection in collections(root):
        items = load(root, collection)
        for item in items:
            if item['kind'] == kind and item['name'] == name:
                return collection, items, item
    raise Failed(2, f'error: no {spec} in the index')


def value_of(text):
    """A field value: JSON when it parses, else the text."""
    try:
        return json.loads(text)
    except ValueError:
        return text


def item_path(root, rel):
    """The path of an item relative to the folder above the data root, from its file relative to the data root."""
    return f'{os.path.basename(os.path.realpath(root))}/{rel}'


def add(root, kind, name, fields):
    """Records a new item in the first status of its kind."""
    status = KINDS[kind]['statuses'][0]
    rel = file_rel(kind, status, name)
    collection = rel.split('/')[0]
    items = load(root, collection)
    if any(item['kind'] == kind and item['name'] == name for item in items):
        raise Failed(1, f'refused: {kind}:{name} is in the index already')
    item = {'kind': kind, 'name': name, 'status': status, 'path': item_path(root, rel)}
    for field in fields:
        key, _, text = field.partition('=')
        item[key] = value_of(text)
    save(root, collection, items + [item])


def eligible(root, spec):
    """(exit code, the lines eligible prints) of an item: 0 eligible, 1 refused, 3 held only by the person's
    decision (module docstring)."""
    _, _, item = find(root, spec)
    statuses, done = KINDS[item['kind']]['statuses'], KINDS[item['kind']]['done']
    if item['status'] != statuses[0] or item.get('ready') is not True:
        return 1, [f'refused: {spec} is not eligible (status {item["status"]}, ready {item.get("ready")})']
    after = item.get('after') or {}
    if not isinstance(after, dict):
        return 1, ['refused: after is not an object of "<item>": "required" or "suggested"']
    holds, lines = [], []
    for key in sorted(after):
        target = key if ':' in key else f'{item["kind"]}:{key}'
        try:
            _, _, before = find(root, target)
        except Failed:
            return 1, [f'refused: after names {target}, which is not in the index']
        if before['status'] in done:
            continue
        if after[key] == 'required':
            holds.append(f'after {target} (in {before["status"]})')
        else:
            lines.append(f'warning: {spec}: its suggested predecessor {target} is in {before["status"]}, not done')
    if holds:
        return 3, lines + [f'ask: {spec}: {"; ".join(holds)}']
    return 0, lines + [f'eligible: {spec}']


def move(root, spec, target, anyway, dry_run=False):
    """Moves an item's file and status; returns the line of the move."""
    collection, items, item = find(root, spec)
    kind, name = parse_spec(spec)
    if target not in KINDS[kind]['statuses']:
        raise Failed(2, f'error: {target} is not a status of {kind}')
    if target == item['status']:
        raise Failed(1, f'refused: {spec} is in {target} already')
    accepted = []
    if anyway:
        code, lines = eligible(root, spec)
        if code == 1:
            raise Failed(1, f'refused: {spec} does not start, not even by decision')
        if code == 3:
            accepted = [lines[-1].removeprefix(f'ask: {spec}: ')]
    old = os.path.join(root, *item['path'].split('/')[1:])
    rel = file_rel(kind, target, name)
    new = os.path.join(root, rel)
    if not os.path.isfile(old):
        raise Failed(1, f'refused: {spec} has no file at {old}')
    line = f'moved: {spec} {item["status"]} -> {target} ({item_path(root, rel)})'
    if dry_run:
        return f'would be {line}'
    os.makedirs(os.path.dirname(new), exist_ok=True)
    os.rename(old, new)
    try:
        os.rmdir(os.path.dirname(old))
    except OSError:
        pass
    item['status'], item['path'] = target, item_path(root, rel)
    new_collection = rel.split('/')[0]
    if new_collection != collection:
        items.remove(item)
        save(root, collection, items)
        save(root, new_collection, load(root, new_collection) + [item])
    else:
        save(root, collection, items)
    for reasons in accepted:
        print(f'accepted: {reasons}')
    return line


def steps_not_done(item):
    """The steps of an item not in the last step status of its kind; Failed exit 2 when the configuration has none."""
    statuses = KINDS[item['kind']].get('steps')
    if not statuses:
        raise Failed(2, f'error: the configuration has no steps for {item["kind"]}')
    return [step for step in item.get('steps') or [] if step.get('status') != statuses[-1]]


def step_statuses(kind):
    """The step statuses of a kind; Failed exit 2 when the configuration gives none."""
    statuses = KINDS[kind].get('steps')
    if not statuses:
        raise Failed(2, f'error: the configuration has no steps for {kind}')
    return statuses


def set_step(root, spec, step_id, fields):
    """Sets fields of one step of an item; an unknown step: Failed exit 2."""
    collection, items, item = find(root, spec)
    allowed = step_statuses(item['kind'])
    step = next((s for s in item.get('steps') or [] if s.get('id') == step_id), None)
    if step is None:
        raise Failed(2, f'error: {spec} has no step {step_id}')
    for field in fields:
        key, _, text = field.partition('=')
        step[key] = value_of(text)
    if step.get('status') not in allowed:
        raise Failed(2, f'error: {step.get("status")} is not a step status')
    save(root, collection, items)
    print(f'set: {spec} step {step_id}')


def steps_reset(root, spec, keep):
    """Puts back every done step not kept."""
    collection, items, item = find(root, spec)
    allowed = step_statuses(item['kind'])
    for step in item.get('steps') or []:
        if step.get('status') == allowed[-1] and step['id'] not in keep:
            step['status'] = allowed[0]
            step.pop('base', None)
            step.pop('sha', None)
            print(f'reset: {spec} {step["id"]} {allowed[-1]} -> {allowed[0]}')
    save(root, collection, items)


def repair(root, spec, target, args):
    """move <spec> <target> --repair --reason <text>: the kind's repair move of an item with a step not done."""
    reason = args[args.index('--reason') + 1].strip() if '--reason' in args[:-1] else ''
    if not reason:
        raise Failed(2, 'error: move --repair needs --reason <text>')
    _, _, item = find(root, spec)
    rule = KINDS[item['kind']].get('repair')
    if not rule:
        raise Failed(2, f'error: the configuration has no repair for {item["kind"]}')
    if item['status'] not in rule['from'] or target != rule['to']:
        raise Failed(1, f'refused: a repair moves {item["kind"]} from {", ".join(rule["from"])} to {rule["to"]}, not '
                        f'{item["status"]} to {target}')  # fmt: skip
    if not steps_not_done(item):
        raise Failed(1, f'refused: {spec} has no step left: nothing to repair')
    print(f'repair: {reason}')
    print(move(root, spec, target, False))


def entered(root, item):
    """The time (epoch seconds) git added the file of an item at its path, or None."""
    path = os.path.realpath(os.path.join(root, *item['path'].split('/')[1:]))
    done = subprocess.run(['git', '-C', root, 'log', '-1', '--diff-filter=A', '--format=%ct', '--', path],
                          capture_output=True, text=True, check=False)  # fmt: skip
    text = done.stdout.strip()
    return int(text) if done.returncode == 0 and text.isdigit() else None


def archive(root, args, dry_run):
    """The lines of archive (module docstring)."""
    plural = {f'--{kind}s': kind for kind in KINDS}
    given, days, today, rest = [], None, None, list(args)
    while rest:
        word = rest.pop(0)
        if word in plural:
            given.append(plural[word])
        elif word in ('--days', '--today') and rest:
            if word == '--days':
                days = rest.pop(0)
            else:
                today = rest.pop(0)
        else:
            raise Failed(2, f'error: unknown option of archive: {word}')
    kinds = [kind for kind in KINDS if kind in given] or [kind for kind in KINDS if KINDS[kind]['archive']]
    for kind in kinds:
        if not KINDS[kind]['archive']:
            raise Failed(2, f'error: the configuration has no archive for {kind}')
    limit = None
    if days is not None:
        if not days.isdigit():
            raise Failed(2, f'error: archive --days: a whole number of days: {days}')
        when = (datetime.datetime.strptime(today, '%Y-%m-%d').replace(tzinfo=datetime.timezone.utc) if today
                else datetime.datetime.now(datetime.timezone.utc))  # fmt: skip
        limit = int(when.timestamp()) - int(days) * 86400
    found = [item for collection in collections(root) for item in load(root, collection)
             if item['kind'] in kinds and item['status'] in KINDS[item['kind']]['archive']['from']]  # fmt: skip
    lines, counts = [], {kind: 0 for kind in kinds}
    for item in sorted(found, key=lambda i: (i['kind'], i['name'])):
        if limit is not None:
            when = entered(root, item)
            if when is None or when > limit:
                continue
        spec = f'{item["kind"]}:{item["name"]}'
        lines.append(move(root, spec, KINDS[item['kind']]['archive']['status'], False, dry_run))
        counts[item['kind']] += 1
    verb = 'would be archived' if dry_run else 'archived'
    return lines + [f'{verb}: {", ".join(f"{kind} {counts[kind]}" for kind in kinds)}']


def strongest(one, other):
    """required when either is, else suggested."""
    return 'required' if 'required' in (one, other) else 'suggested'


def moved_references(item, dropped, substitute):
    """(the item with the references of dropped in its after and notWith moved to substitute, the lines said)."""
    own, new, lines = f'{item["kind"]}:{item["name"]}', dict(item), []
    if own == dropped:
        return new, lines
    for field in ('after', 'notWith'):
        value = item.get(field)
        if not isinstance(value, dict):
            continue
        spec = lambda key: key if ':' in key else f'{item["kind"]}:{key}'  # noqa: E731
        gone = [key for key in value if spec(key) == dropped]
        if not gone:
            continue
        level = value[gone[0]]
        for key in gone[1:]:
            level = strongest(level, value[key])
        there = [key for key in value if spec(key) == substitute]
        sub_kind, sub_name = substitute.split(':', 1)
        if own == substitute:
            new_key = None
        elif there:
            new_key = there[0]
        else:
            new_key = sub_name if ':' not in gone[0] and sub_kind == item['kind'] else substitute
        result = {}
        for key, text in value.items():
            if key == gone[0] and new_key and not there:
                result[new_key] = level
            elif key not in gone:
                result[key] = strongest(text, level) if key == new_key else text
        new[field] = result
        lines.append(f'moved: {own} {field} {gone[0]} -> {new_key or "none (the substitute itself)"}')
    return new, lines


def substitute_of(dropped, by):
    """The <kind>:<name> of a drop's substitute: by with a kind, else of the dropped item's kind."""
    spec = by if ':' in by else f'{dropped.partition(":")[0]}:{by}'
    parse_spec(spec)
    if spec == dropped:
        raise Failed(2, f'error: {dropped} cannot be its own substitute')
    return spec


def drop_references(root, dropped, substitute, dry_run=False):
    """Moves the references of dropped to substitute in every other item (dry_run: nothing written); the lines
    said."""
    lines = []
    for collection in collections(root):
        items, changed = load(root, collection), False
        for number, item in enumerate(items):
            new, said = moved_references(item, dropped, substitute)
            if said:
                items[number], changed = new, True
                lines += [f'would be {line}' for line in said] if dry_run else said
        if changed and not dry_run:
            save(root, collection, items)
    return lines


def git(repo, *args):
    """git -C repo args: (exit code, stdout)."""
    done = subprocess.run(['git', '-C', repo, *args], capture_output=True, text=True, check=False)
    return done.returncode, done.stdout


def indexes_at(root, rev, prefix):
    """{index file relative to the repository: {(kind, name): item}} of the collections of the data root at rev."""
    _, listing = git(root, 'ls-tree', '-r', '--name-only', rev, '--', prefix or '.')
    found = {}
    for path in listing.splitlines():
        parts = path[len(prefix) :].split('/')
        if len(parts) == 2 and parts[1] == 'index.json':
            text = git(root, 'show', f'{rev}:{path}')[1]
            try:
                found[path] = {(i['kind'], i['name']): i for i in json.loads(text)['items']}
            except (ValueError, KeyError, TypeError):
                found[path] = None
    return found


def locate(indexes, kind, name):
    """(index file, item) of kind:name in indexes_at, or (None, None)."""
    for path, items in sorted(indexes.items()):
        if items and (kind, name) in items:
            return path, items[(kind, name)]
    return None, None


def shape_options(words):
    """The words of shape after its commit: (specs, targets, sets, edited, add, new_files, substitute, repairs,
    root_only), each option as the module docstring says it."""
    specs, targets, sets, edited, add, new_files, substitute = [], {}, set(), False, False, set(), None
    repairs, root_only = False, False
    rest = list(words)
    while rest:
        word = rest.pop(0)
        if word == '--to':
            kind, equal, status = rest.pop(0).rpartition('=')
            targets[kind if equal else None] = status
        elif word == '--set':
            sets.add(rest.pop(0))
        elif word == '--new-file':
            new_files.add(rest.pop(0))
        elif word == '--references':
            substitute = rest.pop(0)
        elif word == '--edited':
            edited = True
        elif word == '--add':
            add = True
        elif word == '--repair':
            repairs = True
        elif word == '--root-only':
            root_only = True
        else:
            specs.append(word)
    return specs, targets, sets, edited, add, new_files, substitute, repairs, root_only


def shape(root, commit, words):
    """(the problems of a commit that should be the move of its items alone, its items) (module docstring)."""
    specs, targets, sets, edited, add, new_files, substitute, repairs, root_only = shape_options(words)
    _, prefix = git(root, 'rev-parse', '--show-prefix')
    prefix, root = prefix.strip(), git(root, 'rev-parse', '--show-toplevel')[1].strip()
    code, _ = git(root, 'rev-parse', '-q', '--verify', f'{commit}^')
    if code != 0:
        return [f'FAIL shape: {commit[:12]} has no parent'], specs
    before, after = indexes_at(root, f'{commit}^', prefix), indexes_at(root, commit, prefix)
    problems, allowed, touched = [], {prefix + path for path in new_files}, set()
    for path in sorted(new_files):
        if git(root, 'rev-parse', '-q', '--verify', f'{commit}^:{prefix}{path}')[0] == 0:
            problems.append(f'FAIL shape: {prefix}{path} is there before the commit')
    judged = (targets, sets, edited, add, repairs)
    problems += shape_items(root, commit, prefix, specs, judged, (before, after), allowed, touched)
    own = {parse_spec(spec) for spec in specs}
    if substitute is not None:
        substitute = substitute_of(specs[0], substitute)
        problems += shape_references(specs, substitute, own, (before, after), allowed, touched)
    problems += shape_others(specs, substitute, own, (before, after), touched)
    problems += shape_paths(root, commit, prefix, allowed, root_only)
    return problems, specs


def shape_items(root, commit, prefix, specs, judged, sides, allowed, touched):
    """The problems of each item of shape (judged: its targets, sets, edited, add and repairs; sides: the indexes
    before and after the commit, as indexes_at reads them), in the order of specs; the files and indexes the commit may
    change for them added to allowed, the indexes of the items to touched."""
    targets, sets, edited, add, repairs = judged
    before, after = sides
    problems = []
    for spec in specs:
        kind, name = parse_spec(spec)
        target = targets.get(kind, targets.get(None))
        old_index, old = locate(before, kind, name)
        new_index, new = locate(after, kind, name)
        if add:
            if old is not None or new is None:
                problems.append(f'FAIL shape: {spec} is not new in the index')
                continue
            touched.add(new_index)
            allowed |= {new_index, prefix + '/'.join(new['path'].split('/')[1:])}
            continue
        if old is None or new is None:
            problems.append(f'FAIL shape: {spec} is not in the index on both sides')
            continue
        touched |= {old_index, new_index}
        old_file = prefix + '/'.join(old['path'].split('/')[1:])
        new_file = prefix + '/'.join(new['path'].split('/')[1:])
        allowed |= {old_index, new_index, old_file, new_file}
        if target is not None and new['status'] != target:
            problems.append(f'FAIL shape: {spec} is in {new["status"]}, not {target}')
        if repairs and new['status'] == old['status']:
            problems.append(f'FAIL shape: {spec}: a repair moves it, and it stayed in {new["status"]}')
        if old_file != new_file and not edited:
            was = git(root, 'rev-parse', f'{commit}^:{old_file}')[1].strip()
            now = git(root, 'rev-parse', f'{commit}:{new_file}')[1].strip()
            if was != now:
                problems.append(f'FAIL shape: {new_file} is not a pure rename: its content changed')
        changed = {key for key in set(old) | set(new) if old.get(key) != new.get(key)}
        beyond = sorted(changed - {'status', 'path', 'history'} - sets)
        if beyond:
            problems.append(f'FAIL shape: {spec} changed beyond the move: {", ".join(beyond)}')
    return problems


def shape_references(specs, substitute, own, sides, allowed, touched):
    """The problems of the other items of a drop with a substitute (--references): each one whose after or notWith
    named the dropped item (specs[0]) must name the substitute instead, as the drop moves them; its index added to
    allowed and touched."""
    before, after = sides
    problems = []
    for index in sorted(set(before) & set(after)):
        olds, news = before.get(index) or {}, after.get(index) or {}
        for key in sorted(set(olds) & set(news) - own):
            want, said = moved_references(olds[key], specs[0], substitute)
            if said:
                touched.add(index)
                allowed.add(index)
                if want != news[key]:
                    problems.append(f'FAIL shape: {key[0]}:{key[1]}: its after and notWith are not those of the '
                                    'drop')  # fmt: skip
    return problems


def moved_as_said(key, olds, news, specs, substitute):
    """Whether the item is what the drop makes of it, its references moved."""
    if substitute is None or key not in olds or key not in news:
        return False
    want, said = moved_references(olds[key], specs[0], substitute)
    return bool(said) and want == news[key]


def shape_others(specs, substitute, own, sides, touched):
    """The problems of the indexes the items are in (touched): an item of no spec changed, but for one a drop with a
    substitute moved as it says (moved_as_said)."""
    before, after = sides
    problems = []
    for index in sorted(touched):
        olds, news = before.get(index) or {}, after.get(index) or {}
        others = sorted(f'{k}:{n}' for k, n in set(olds) | set(news)
                        if (k, n) not in own and olds.get((k, n)) != news.get((k, n))
                        and not moved_as_said((k, n), olds, news, specs, substitute))  # fmt: skip
        if others:
            problems.append(f'FAIL shape: {index} changed other items: {", ".join(others)}')
    return problems


def shape_paths(root, commit, prefix, allowed, root_only):
    """The problems of the paths the commit changed: each one not in allowed, but for a path outside the data root
    with root_only."""
    problems = []
    _, names = git(root, 'diff-tree', '-r', '-z', '--name-only', '--no-renames', '--no-commit-id', f'{commit}^', commit)
    for path in sorted(p for p in names.split('\0') if p):
        if path not in allowed and not (root_only and not path.startswith(prefix)):
            problems.append(f'FAIL shape: {path}: changed by the commit, and not a file of this operation')
    return problems


def stays(item, at):
    """Why an item is not reached by at ({name: (path, sha)}), or None when every commit it records is held."""
    repos = item.get('repos')
    if not isinstance(repos, list) or not repos:
        return 'it records no commit (repos)'
    for entry in repos:
        if (
            not isinstance(entry, dict)
            or not isinstance(entry.get('name'), str)
            or not isinstance(entry.get('sha'), str)
        ):
            return 'its repos are not {name, sha} entries'
        if entry['name'] not in at:
            return f'--at names no {entry["name"]}, where its commit {entry["sha"][:12]} is'
        path, rev = at[entry['name']]
        if git(path, 'merge-base', '--is-ancestor', entry['sha'], rev)[0] != 0:
            return f'{entry["name"]} at {rev[:12]} does not hold its commit {entry["sha"][:12]}'
    return None


def reached(root, args):
    """(exit code, lines) of reached <status> --at <repository>=<rev>[,...] [--left] [--in <commit>] [--json]."""
    status, at_text, rev = None, '', None
    rest, flags = list(args), set()
    while rest:
        word = rest.pop(0)
        if word in ('--at', '--in'):
            if word == '--at':
                at_text = rest.pop(0)
            else:
                rev = rest.pop(0)
        elif word in ('--left', '--json'):
            flags.add(word)
        else:
            status = word
    below = {kind: rules['statuses'][rules['statuses'].index(status) - 1] for kind, rules in KINDS.items()
             if rules['statuses'] and status in rules['statuses'][1:]}  # fmt: skip
    if not below:
        raise Failed(2, f'error: {status} is no status after another of any kind')
    top = git(root, 'rev-parse', '--show-toplevel')[1].strip()
    at = {}
    for pair in [p for p in at_text.split(',') if p]:
        repo, _, given = pair.partition('=')
        path = top if repo == os.path.basename(top) else git(repo, 'rev-parse', '--show-toplevel')[1].strip()
        if not path:
            raise Failed(2, f'error: --at: {repo} is no repository')
        code, sha = git(path, 'rev-parse', '--verify', '--quiet', f'{given}^{{commit}}')
        if code != 0:
            raise Failed(2, f'error: --at: {repo} has no commit {given}')
        at[os.path.basename(path)] = (path, sha.strip())
    if rev:
        if git(root, 'rev-parse', '--verify', '--quiet', f'{rev}^{{commit}}')[0] != 0:
            raise Failed(2, f'error: --in: not a commit: {rev}')
        prefix = git(root, 'rev-parse', '--show-prefix')[1].strip()
        items = [i for found in indexes_at(top, rev, prefix).values() for i in (found or {}).values()]
    else:
        items = [i for collection in collections(root) for i in load(root, collection)]
    found, left = [], []
    for item in sorted(items, key=lambda i: (i['kind'], i['name'])):
        if below.get(item['kind']) != item['status']:
            continue
        why = stays(item, at)
        if why is None:
            found.append(item)
        else:
            left.append((f'{item["kind"]}:{item["name"]}', why))
    if '--json' in flags:
        data = {'items': found}
        if '--left' in flags:
            data['left'] = [{'item': spec, 'why': why} for spec, why in left]
        return [json.dumps(data)]
    lines = [f'{i["kind"]}:{i["name"]}' for i in found]
    return lines + ([f'{spec} stays: {why}' for spec, why in left] if '--left' in flags else [])


def check(root):
    """The problems of the index files of the data root."""
    problems = []
    for name in sorted(os.listdir(root)):
        path = index_file(root, name)
        if not os.path.isfile(path):
            continue
        try:
            with open(path, encoding='utf-8') as handle:
                data = json.load(handle)
            if not isinstance(data, dict) or not isinstance(data.get('items'), list):
                raise ValueError('no list of items')
        except ValueError as error:
            problems.append(f'FAIL check: {name}/index.json: {error}')
    return problems


def merge_sides(base, ours, theirs, fields, at, conflicts):
    """The three-way merge of three objects, key by key; with fields, the object of a key both sides changed is merged
    key by key too. A key changed on both sides differently goes to conflicts, named after at."""
    out = {}
    for key in sorted({*base, *ours, *theirs}):
        was, mine, other = base.get(key), ours.get(key), theirs.get(key)
        if mine in (other, was):
            value = other
        elif other == was:
            value = mine
        elif fields and mine and other:
            value = merge_sides(was or {}, mine, other, False, f'{at}{key}: ', conflicts)
        else:
            conflicts.append(f'conflict: {at}{key} changed on both sides')
            continue
        if value is not None:
            out[key] = value
    return out


def merge_driver(base, ours, theirs):
    """The conflicts of the merge of three index files, written to ours when there is none."""
    sides, conflicts = [], []
    for path in (base, ours, theirs):
        with open(path, encoding='utf-8') as handle:
            sides.append({f'{item["kind"]}:{item["name"]}': item for item in json.load(handle)['items']})
    merged = merge_sides(*sides, True, '', conflicts)
    if not conflicts:
        with open(ours, 'w', encoding='utf-8') as handle:
            json.dump({'items': sorted(merged.values(), key=lambda item: item['name'])}, handle, indent=2)
            handle.write('\n')
    return conflicts


def main(argv):
    """Runs one command; returns its exit code."""
    options, rest = {}, list(argv)
    while rest and (rest[0] == '--dry-run' or (len(rest) > 1 and rest[0] in ('--root', '--config'))):
        if rest[0] == '--dry-run':
            options['--dry-run'] = True
            rest = rest[1:]
            continue
        options[rest[0]] = rest[1]
        rest = rest[2:]
    if '--root' not in options or not rest:
        print('usage: index_store.py --root <data root> [--config <file>] [--dry-run] <command> ...', file=sys.stderr)
        return 2
    root, command, args = options['--root'], rest[0], rest[1:]
    try:
        stepped = command == 'steps-reset' or (command == 'set' and '--step' in args)
        if command in ('add', 'move', 'eligible', 'archive', 'drop', 'steps-left', 'reached') or stepped:
            if '--config' not in options:
                raise Failed(2, f'error: {command} needs --config <file>, the configuration: the kinds, statuses and '
                                'layout')  # fmt: skip
            KINDS.update(read_config(options['--config']))
        if command == 'add':
            add(root, args[0], args[1], args[2:])
        elif command == 'show':
            _, _, item = find(root, args[0])
            print(json.dumps({'item': item}))
        elif command == 'move' and '--repair' in args[2:]:
            repair(root, args[0], args[1], args[2:])
        elif command == 'move':
            move(root, args[0], args[1], '--start-anyway' in args[2:])
        elif command == 'steps-left':
            left = steps_not_done(find(root, args[0])[2])
            for step in left:
                print(f'{step["id"]} {step.get("status")}')
            return 1 if left else 0
        elif command == 'drop':
            kind, _ = parse_spec(args[0])
            target = KINDS[kind].get('drop')
            if not target:
                raise Failed(2, f'error: the configuration has no drop for {kind}')
            by = args[args.index('--by') + 1] if '--by' in args else ''
            substitute = substitute_of(args[0], by) if by else None
            dry_run = options.get('--dry-run', False)
            print(move(root, args[0], target, False, dry_run))
            if substitute:
                for line in drop_references(root, args[0], substitute, dry_run):
                    print(line)
        elif command == 'set' and '--step' in args:
            set_step(root, args[0], args[2], args[3:])
        elif command == 'steps-reset':
            steps_reset(root, args[0], args[2:] if args[1:2] == ['--keep'] else [])
        elif command == 'set':
            collection, items, item = find(root, args[0])
            key, _, text = args[1].partition('=')
            item[key] = value_of(text)
            save(root, collection, items)
        elif command == 'eligible':
            code, lines = eligible(root, args[0])
            for line in lines:
                print(line, file=sys.stderr if line.startswith('refused: ') else sys.stdout)
            return code
        elif command == 'archive':
            print('\n'.join(archive(root, args, options.get('--dry-run', False))))
        elif command == 'reached':
            for line in reached(root, args):
                print(line)
        elif command == 'shape':
            problems, specs = shape(root, args[0], args[1:])
            if problems:
                print('\n'.join(problems))
                return 1
            print(f'shape: ok {args[0][:12]} ({", ".join(specs)})')
        elif command == 'check':
            problems = check(root)
            if problems:
                print('\n'.join(problems), file=sys.stderr)
                return 1
        elif command == 'merge-driver':
            conflicts = merge_driver(*args[:3])
            if conflicts:
                print('\n'.join(conflicts), file=sys.stderr)
                return 1
        else:
            raise Failed(2, f'error: unknown command: {command}')
    except Failed as error:
        print(str(error), file=sys.stderr)
        return error.code
    except (IndexError, KeyError, ValueError, OSError) as error:
        print(f'error: {error}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
