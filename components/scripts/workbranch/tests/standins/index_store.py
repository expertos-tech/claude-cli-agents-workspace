"""Stand-in of the index program the work branch libraries are given (index_py). Tests only.

The index of a data root: one <collection>/index.json per collection ({"items": [...]}), each item a file
<collection>/<status>/<name>.md recorded with its kind, name, status, its path relative to the folder above the data
root (<data root name>/<collection>/<status>/<name>.md) and its fields. Two kinds: request (collection requests, first
status to-do) and plan (collection plans, first status planning). Every command takes --root <data root> first.

  add <kind> <name> [<field>=<value>...]   records an item (true and false become booleans)
  show <kind>:<name> --json                prints {"item": {...}}; an unknown item: exit 2
  move <kind>:<name> <status> [--start-anyway]
                                           moves its file and its status; --start-anyway prints "accepted: ..."
  set <kind>:<name> <field>=<value>        sets a field (JSON when it parses as JSON)
  eligible <kind>:<name>                   exit 0 for an item in its first status with ready true, else refused; one
                                           whose field after names a request still in to-do or doing is held only by
                                           the person's decision: exit 3, "ask: <kind>:<name>: after <other> (<status>)"
  shape <commit> <kind>:<name>... [--to <status>] [--set <field>]... [--edited]
                                           the commit, on its parent, is that move alone: only the item's file (a pure
                                           rename unless --edited) and its index.json changed, the index only in the
                                           item's status, path and the fields of --set; prints "shape: ok <sha> (...)"
                                           or one "FAIL shape: ..." line per problem, exit 1
  check                                    every index.json of the data root is a JSON object with a list of items
  merge-driver <base> <ours> <theirs>      no merge of its own: exit 1, a conflict for a person
"""

import json
import os
import subprocess
import sys

KINDS = {'request': ('requests', 'to-do'), 'plan': ('plans', 'planning')}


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
    return f'{os.path.basename(os.path.normpath(root))}/{collection}/{status}/{name}.md'


def add(root, kind, name, fields):
    """Records a new item in the first status of its kind."""
    collection, status = KINDS[kind]
    items = load(root, collection)
    if any(item['name'] == name for item in items):
        raise Failed(1, f'refused: {kind}:{name} is in the index already')
    item = {'kind': kind, 'name': name, 'status': status, 'path': item_path(root, collection, status, name)}
    for field in fields:
        key, _, text = field.partition('=')
        item[key] = value_of(text)
    save(root, collection, items + [item])


def move(root, spec, target, anyway):
    """Moves an item's file and status."""
    items, item = find(root, spec)
    _, name, collection = parse_spec(spec)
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
    if anyway:
        print('accepted: started by the decision given')


def git(repo, *args):
    """git -C repo args: (exit code, stdout)."""
    done = subprocess.run(['git', '-C', repo, *args], capture_output=True, text=True, check=False)
    return done.returncode, done.stdout


def shape(root, commit, words):
    """(the problems of a commit that should be the move of its items alone, its items) (module docstring)."""
    specs, target, sets, edited = [], None, set(), False
    rest = list(words)
    while rest:
        word = rest.pop(0)
        if word == '--to':
            target = rest.pop(0)
        elif word == '--set':
            sets.add(rest.pop(0))
        elif word == '--edited':
            edited = True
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
            before = git(root, 'show', f'{commit}^:{index}')[1]
            after = git(root, 'show', f'{commit}:{index}')[1]
            try:
                indexes[index] = ({i['name']: i for i in json.loads(before)['items']},
                                  {i['name']: i for i in json.loads(after)['items']})  # fmt: skip
            except (ValueError, KeyError, TypeError):
                problems.append(f'FAIL shape: {index} cannot be read on both sides')
                continue
        before, after = indexes[index]
        old, new = before.get(name), after.get(name)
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
    if len(argv) < 3 or argv[0] != '--root':
        print('usage: index_store.py --root <data root> <command> ...', file=sys.stderr)
        return 2
    root, command, args = argv[1], argv[2], argv[3:]
    try:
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
            _, item = find(root, args[0])
            first = KINDS[item['kind']][1]
            if item['status'] != first or item.get('ready') is not True:
                raise Failed(1, f'refused: {args[0]} is not eligible (status {item["status"]}, ready '
                                f'{item.get("ready")})')  # fmt: skip
            if item.get('after'):
                _, before = find(root, f'request:{item["after"]}')
                if before['status'] in ('to-do', 'doing'):
                    print(f'ask: {args[0]}: after {item["after"]} ({before["status"]})')
                    return 3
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
