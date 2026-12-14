"""Stand-in of the index program the work branch libraries are given (index_py). Tests only.

The index of a data root: one <collection>/index.json per collection ({"items": [...]}), each item a file
<collection>/<status>/<name>.md recorded with its kind, name, status, its path relative to the folder above the data
root (<data root name>/<collection>/<status>/<name>.md) and its fields. The global options come before the command:
--root <data root> (every command) and --config <file>, the configuration of ./index/ (its kinds: the statuses, the
first one where add records an item, the collection the first folder of "file", and "start" with its "done"
statuses), which add, move and eligible need (exit 2 without it), as the real index program does.

  add <kind> <name> [<field>=<value>...]   records an item (true and false become booleans)
  show <kind>:<name> --json                prints {"item": {...}}; an unknown item: exit 2
  move <kind>:<name> <status> [--start-anyway]
                                           moves its file and its status; --start-anyway: the reasons of a start held
                                           by the person's decision printed as "accepted: <reasons>"
  set <kind>:<name> <field>=<value>        sets a field (JSON when it parses as JSON)
  eligible <kind>:<name>                   exit 0 "eligible: <kind>:<name>" for an item in its first status with ready
                                           true, else refused (exit 1); one whose field after ({"<name>": "required"})
                                           names an item not in a done status is held only by the person's decision:
                                           exit 3, "ask: <kind>:<name>: after <kind>:<other> (in <status>)"; a
                                           "suggested" one prints a "warning: ..." line, never a hold
  shape <commit> <kind>:<name>... [--to <status>] [--set <field>]... [--edited | --add]
                                           the commit, on its parent, is that move alone: only the item's file (a pure
                                           rename unless --edited) and its index.json changed, the index only in the
                                           item's status, path and the fields of --set; --add: the item is new, in the
                                           index after the commit only; prints "shape: ok <sha> (...)" or one
                                           "FAIL shape: ..." line per problem, exit 1
  check                                    every index.json of the data root is a JSON object with a list of items
  merge-driver <base> <ours> <theirs>      no merge of its own: exit 1, a conflict for a person
"""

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
    """{kind: (collection, statuses, done statuses)} of the configuration file; Failed exit 2 when it cannot be read."""
    try:
        with open(path, encoding='utf-8') as handle:
            kinds = json.load(handle)['kinds']
        return {kind: (rules['file'].split('/')[0], rules['statuses'], (rules.get('start') or {}).get('done', []))
                for kind, rules in kinds.items()}  # fmt: skip
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        raise Failed(2, f'error: the configuration {path} cannot be read: {error}') from error


KINDS = {'request': ('requests', None, None), 'plan': ('plans', None, None)}


def parse_spec(spec):
    """(kind, name, collection) of <kind>:<name>."""
    kind, _, name = spec.partition(':')
    if kind not in KINDS or not name:
        raise Failed(2, f'error: not an item: {spec}')
    return kind, name, KINDS[kind][0]


def find(root, spec):
    """(items of its collection, the item) of a spec; an unknown item: Failed exit 2."""
    kind, name, collection = parse_spec(spec)
    items = load(root, collection)
    for item in items:
        if item['kind'] == kind and item['name'] == name:
            return items, item
    raise Failed(2, f'error: no {spec} in the index')


def value_of(text):
    """A field value: JSON when it parses, else the text."""
    try:
        return json.loads(text)
    except ValueError:
        return text


def item_path(root, collection, status, name):
    """The path of an item relative to the folder above the data root."""
    return f'{os.path.basename(os.path.realpath(root))}/{collection}/{status}/{name}.md'


def add(root, kind, name, fields):
    """Records a new item in the first status of its kind."""
    collection, status = KINDS[kind][0], KINDS[kind][1][0]
    items = load(root, collection)
    if any(item['name'] == name for item in items):
        raise Failed(1, f'refused: {kind}:{name} is in the index already')
    item = {'kind': kind, 'name': name, 'status': status, 'path': item_path(root, collection, status, name)}
    for field in fields:
        key, _, text = field.partition('=')
        item[key] = value_of(text)
    save(root, collection, items + [item])


def eligible(root, spec):
    """(exit code, the lines eligible prints) of an item: 0 eligible, 1 refused, 3 held only by the person's
    decision (module docstring)."""
    _, item = find(root, spec)
    _, statuses, done = KINDS[item['kind']]
    if item['status'] != statuses[0] or item.get('ready') is not True:
        return 1, [f'refused: {spec} is not eligible (status {item["status"]}, ready {item.get("ready")})']
    after = item.get('after') or {}
    if not isinstance(after, dict):
        return 1, ['refused: after is not an object of "<item>": "required" or "suggested"']
    holds, lines = [], []
    for key in sorted(after):
        target = key if ':' in key else f'{item["kind"]}:{key}'
        try:
            _, before = find(root, target)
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


def move(root, spec, target, anyway):
    """Moves an item's file and status."""
    items, item = find(root, spec)
    _, name, collection = parse_spec(spec)
    if target not in KINDS[item['kind']][1]:
        raise Failed(2, f'error: {target} is not a status of {item["kind"]}')
    if target == item['status']:
        raise Failed(1, f'refused: {spec} is in {target} already')
    accepted = []
    if anyway:
        code, lines = eligible(root, spec)
        if code == 1:
            raise Failed(1, f'refused: {spec} does not start, not even by decision')
        if code == 3:
            accepted = [lines[-1].removeprefix(f'ask: {spec}: ')]
    old = os.path.join(root, collection, item['status'], f'{name}.md')
    new = os.path.join(root, collection, target, f'{name}.md')
    if not os.path.isfile(old):
        raise Failed(1, f'refused: {spec} has no file at {old}')
    os.makedirs(os.path.dirname(new), exist_ok=True)
    os.rename(old, new)
    try:
        os.rmdir(os.path.dirname(old))
    except OSError:
        pass
    item['status'], item['path'] = target, item_path(root, collection, target, name)
    save(root, collection, items)
    for reasons in accepted:
        print(f'accepted: {reasons}')


def git(repo, *args):
    """git -C repo args: (exit code, stdout)."""
    done = subprocess.run(['git', '-C', repo, *args], capture_output=True, text=True, check=False)
    return done.returncode, done.stdout


def shape(root, commit, words):
    """(the problems of a commit that should be the move of its items alone, its items) (module docstring)."""
    specs, target, sets, edited, add = [], None, set(), False, False
    rest = list(words)
    while rest:
        word = rest.pop(0)
        if word == '--to':
            target = rest.pop(0)
        elif word == '--set':
            sets.add(rest.pop(0))
        elif word == '--edited':
            edited = True
        elif word == '--add':
            add = True
        else:
            specs.append(word)
    _, prefix = git(root, 'rev-parse', '--show-prefix')
    prefix = prefix.strip()
    code, _ = git(root, 'rev-parse', '-q', '--verify', f'{commit}^')
    if code != 0:
        return [f'FAIL shape: {commit[:12]} has no parent'], specs
    problems, allowed = [], set()
    indexes = {}
    for spec in specs:
        kind, name, collection = parse_spec(spec)
        index = f'{prefix}{collection}/index.json'
        if index not in indexes:
            before = git(root, 'show', f'{commit}^:{index}')[1] or ('{"items": []}' if add else '')
            after = git(root, 'show', f'{commit}:{index}')[1]
            try:
                indexes[index] = ({i['name']: i for i in json.loads(before)['items']},
                                  {i['name']: i for i in json.loads(after)['items']})  # fmt: skip
            except (ValueError, KeyError, TypeError):
                problems.append(f'FAIL shape: {index} cannot be read on both sides')
                continue
        before, after = indexes[index]
        old, new = before.get(name), after.get(name)
        if add:
            if old is not None or new is None:
                problems.append(f'FAIL shape: {spec} is not new in {index}')
                continue
            allowed |= {index, f'{prefix}{collection}/{new["status"]}/{name}.md'}
            continue
        if old is None or new is None:
            problems.append(f'FAIL shape: {spec} is not in {index} on both sides')
            continue
        allowed.add(index)
        old_file = f'{prefix}{collection}/{old["status"]}/{name}.md'
        new_file = f'{prefix}{collection}/{new["status"]}/{name}.md'
        allowed |= {old_file, new_file}
        if target is not None and new['status'] != target:
            problems.append(f'FAIL shape: {spec} is in {new["status"]}, not {target}')
        if old_file != new_file and not edited:
            was = git(root, 'rev-parse', f'{commit}^:{old_file}')[1].strip()
            now = git(root, 'rev-parse', f'{commit}:{new_file}')[1].strip()
            if was != now:
                problems.append(f'FAIL shape: {new_file} is not a pure rename: its content changed')
        changed = {key for key in set(old) | set(new) if old.get(key) != new.get(key)}
        beyond = sorted(changed - {'status', 'path'} - sets)
        if beyond:
            problems.append(f'FAIL shape: {spec} changed beyond the move: {", ".join(beyond)}')
    for index, (before, after) in indexes.items():
        names = {spec.partition(':')[2] for spec in specs}
        others = sorted(n for n in set(before) | set(after) if n not in names and before.get(n) != after.get(n))
        if others:
            problems.append(f'FAIL shape: {index} changed other items: {", ".join(others)}')
    _, names = git(root, 'diff-tree', '-r', '-z', '--name-only', '--no-renames', '--no-commit-id', f'{commit}^', commit)
    for path in sorted(p for p in names.split('\0') if p):
        if path not in allowed:
            problems.append(f'FAIL shape: {path}: changed by the commit, and not a file of this operation')
    return problems, specs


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


def main(argv):
    """Runs one command; returns its exit code."""
    options, rest = {}, list(argv)
    while len(rest) > 1 and rest[0] in ('--root', '--config'):
        options[rest[0]] = rest[1]
        rest = rest[2:]
    if '--root' not in options or not rest:
        print('usage: index_store.py --root <data root> [--config <file>] <command> ...', file=sys.stderr)
        return 2
    root, command, args = options['--root'], rest[0], rest[1:]
    try:
        if command in ('add', 'move', 'eligible'):
            if '--config' not in options:
                raise Failed(2, f'error: {command} needs --config <file>, the configuration: the kinds, statuses and '
                                'layout')  # fmt: skip
            KINDS.update(read_config(options['--config']))
        if command == 'add':
            add(root, args[0], args[1], args[2:])
        elif command == 'show':
            _, item = find(root, args[0])
            print(json.dumps({'item': item}))
        elif command == 'move':
            move(root, args[0], args[1], '--start-anyway' in args[2:])
        elif command == 'set':
            items, item = find(root, args[0])
            key, _, text = args[1].partition('=')
            item[key] = value_of(text)
            save(root, parse_spec(args[0])[2], items)
        elif command == 'eligible':
            code, lines = eligible(root, args[0])
            for line in lines:
                print(line, file=sys.stderr if line.startswith('refused: ') else sys.stdout)
            return code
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
