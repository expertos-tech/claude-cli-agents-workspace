"""Whether a commit is the move of given items and nothing else: the shape check of a transition commit.

shape <commit> <kind>:<name>... [--to <status> | --to <kind>=<status>]... [--set <field>]... [--edited | --add]
[--new-file <path>]... [--references <substitute>] [--repair] [--root-only], run on a data root inside a git
repository: the commit, on its one parent, changed only the files of the items (a pure rename, the content equal,
unless --edited) and the index.json of their collections on both sides; in those indexes only the items' status, path
and history changed (the history only by the one entry {from, to[, accepted]} of the move, which may also hold a text
for each field of --set: a drop's reason and by), besides the fields of --set; --to <status>: each item ends in that
status; --to <kind>=<status>: each item of that kind does (a move of several kinds, an archive). --add: each item is
new, in no index before the commit
and in one after it, with its file; the commit changed only those files and the index.json of their collections, in
which no other item changed. --new-file: a file, relative to the data root, the commit may add besides (absent before
it: an archive's README). --references <substitute> (one item, a drop): the commit may also change the after and
notWith of other items, in any index of the data root, exactly as the drop moves the references of the item to the
substitute (references.py, the substitute <name> of the item's kind or <kind>:<name>), nothing else of those items.
--repair (a move --repair): each item moves, and the history entry of its move holds "repair": true and its reason, a
non-empty text, as move --repair writes them; without it, an entry holding either fails as any other field.
--root-only: a path outside the data root the commit changed is not judged (a version commit that carries the moves
with other files); inside it, everything is judged as without it. It reads git objects only: no
checkout, nothing written, and no configuration: an item's files are the paths its index records.
"""

import subprocess

from . import common, references

MOVE_FIELDS = ('status', 'path', 'history')
# The fields of the history entry of a repair (move --repair): "repair": true and the reason, a text.
REPAIR_FIELDS = ('repair', 'reason')


def git(repo, *args):
    """git -C repo args: (exit code, stdout)."""
    done = subprocess.run(['git', '-C', repo, *args], capture_output=True, text=True, check=False)
    return done.returncode, done.stdout


def parse_words(words):
    """(specs, targets, set fields, edited, add, new files, substitute, repair, root only) of the words after the
    commit: targets {kind or None (every kind): status}, the last --to of each winning; new files, relative to the data
    root; substitute: the value of --references, or None; repair: --repair given; root only: --root-only given. Raises
    a usage error."""
    specs, targets, sets, edited, add, new_files, substitute, repair = [], {}, set(), False, False, set(), None, False
    root_only = False
    rest = list(words)
    while rest:
        word = rest.pop(0)
        if word in ('--to', '--set', '--new-file', '--references'):
            if not rest:
                raise common.usage(f'{word} needs a value')
            value = rest.pop(0)
            if word == '--to':
                kind, equal, status = value.rpartition('=')
                if equal and not (common.valid_name(kind) and common.valid_name(status)):
                    raise common.usage(f'--to: <status> or <kind>=<status>: {value}')
                targets[kind if equal else None] = status
            elif word == '--new-file':
                parts = value.split('/')
                if value.startswith('/') or any(part in ('', '.', '..') for part in parts):
                    raise common.usage(f'--new-file: a path relative to the data root: {value}')
                new_files.add(value)
            elif word == '--references':
                substitute = value
            else:
                sets.add(value)
        elif word == '--edited':
            edited = True
        elif word == '--add':
            add = True
        elif word == '--repair':
            repair = True
        elif word == '--root-only':
            root_only = True
        elif word.startswith('-'):
            raise common.usage(f'unknown option of shape: {word}')
        else:
            common.parse_spec(word)
            specs.append(word)
    if not specs:
        raise common.usage('shape needs one <kind>:<name> or more')
    if add and (edited or sets):
        raise common.usage('--add takes no --edited or --set: a new item is checked whole')
    if repair and (add or sets & set(REPAIR_FIELDS)):
        raise common.usage('--repair takes no --add, nor --set of repair or reason: it checks them itself')
    if substitute is not None:
        if add or len(specs) != 1:
            raise common.usage('--references goes with the one item a drop moves, never with --add')
        substitute = references.substitute_of(specs[0], substitute)
    return specs, targets, sets, edited, add, new_files, substitute, repair, root_only


def target_of(targets, spec):
    """The status --to gives the item of spec (its kind's, else the one of every kind), or None."""
    kind = spec.partition(':')[0]
    return targets.get(kind, targets.get(None))


def indexes_at(repo, rev, prefix):
    """({index file path relative to the repository: parsed data}, problems) of the collections of the data root at
    rev."""
    code, listing = git(repo, 'ls-tree', '-r', '-z', '--name-only', rev, '--', prefix or '.')
    found, problems = {}, []
    if code != 0:
        return found, problems
    for path in sorted(p for p in listing.split('\0') if p):
        rest = path[len(prefix) :]
        parts = rest.split('/')
        if len(parts) != 2 or parts[1] != common.INDEX:
            continue
        text = git(repo, 'show', f'{rev}:{path}')[1]
        try:
            found[path] = common.parse(text, f'{path} at {rev[:12]}')
        except common.Failed as error:
            problems.append(f'FAIL shape: {str(error).removeprefix("refused: ")}')
    return found, problems


def locate(indexes, spec):
    """(index file, item) of spec in parsed indexes, or (None, None)."""
    kind, name = common.parse_spec(spec)
    for path in sorted(indexes):
        for item in indexes[path]['items']:
            if item['kind'] == kind and item['name'] == name:
                return path, item
    return None, None


def file_in_repo(prefix, item):
    """The path relative to the repository of an item's file, from its recorded path."""
    return prefix + '/'.join(part for part in item['path'].split('/')[1:] if part)


def blob(repo, rev, path):
    """The blob sha of path at rev, or '' when there is none."""
    code, sha = git(repo, 'rev-parse', '-q', '--verify', f'{rev}:{path}')
    return sha.strip() if code == 0 else ''


def history_problem(spec, old, new, sets=(), repair=False):
    """The problem of a move's history, or None: unchanged when the status is, else one entry {from, to[, accepted]}
    appended, which may also hold a text for each field of sets (--set: a drop's reason and by); repair (--repair):
    the move is there, its entry holding "repair": true and a reason that is a non-empty text."""
    before, after = old.get('history') or [], new.get('history') or []
    if old['status'] == new['status']:
        if repair:
            return f'FAIL shape: {spec}: a repair moves it, and it stayed in {new["status"]}'
        return None if before == after else f'FAIL shape: {spec}: its history changed with no move'
    if not isinstance(before, list) or not isinstance(after, list) or after[: len(before)] != before:
        return f'FAIL shape: {spec}: its history was rewritten, not appended to'
    added = after[len(before) :]
    entry = added[0] if len(added) == 1 else None
    if repair:
        sets = {*sets, *REPAIR_FIELDS}
    if not isinstance(entry, dict) or set(entry) - {'from', 'to', 'accepted', *sets}:
        return f'FAIL shape: {spec}: its history must gain one entry of the move'
    if entry.get('from') != old['status'] or entry.get('to') != new['status']:
        return f'FAIL shape: {spec}: its history entry is not the move {old["status"]} -> {new["status"]}'
    if repair:
        if entry.get('repair') is not True:
            return f'FAIL shape: {spec}: its history entry is not a repair ("repair": true)'
        if not isinstance(entry.get('reason'), str) or not entry['reason'].strip():
            return f'FAIL shape: {spec}: the history entry of its repair has no reason'
    for key in sorted(({'accepted', *sets} - ({'repair'} if repair else set())) & set(entry)):
        if not isinstance(entry[key], str):
            return f'FAIL shape: {spec}: the {key} of its history entry is not a text'
    return None


def added_problems(root, prefix, sha, spec, old, new, target):
    """The problems of an item the commit should add (--add): in no index before it, in one after it with its file,
    in the status of --to when given."""
    if old is not None:
        return [f'FAIL shape: {spec} is in the index before the commit: --add takes a new item']
    if new is None:
        return [f'FAIL shape: {spec} is not in the index after the commit']
    problems = []
    file = file_in_repo(prefix, new)
    if not blob(root, sha, file):
        problems.append(f'FAIL shape: {spec}: no file at {file} after the commit')
    if target is not None and new['status'] != target:
        problems.append(f'FAIL shape: {spec} is in {new["status"]}, not {target}')
    return problems


def moved_as_said(old, new, dropped, substitute):
    """Whether new is old with the references of the dropped item moved to the substitute, and nothing else changed
    (both present, and old named it)."""
    if old is None or new is None:
        return False
    changes, said = references.moved(old, dropped, substitute)
    return bool(said) and {**old, **changes} == new


def referring(before, after, dropped, substitute, own):
    """(the index files where another item had its references moved, the problems) of --references: every other item
    in an index on both sides must be what the drop makes of it (its references moved, or unchanged when it named
    none of them); an index file whose other changes are beyond that is judged as any other."""
    files, problems = set(), []
    for index in sorted(set(before) & set(after)):
        olds = {(i['kind'], i['name']): i for i in before[index]['items']}
        news = {(i['kind'], i['name']): i for i in after[index]['items']}
        for key in sorted(set(olds) & set(news)):
            if key in own:
                continue
            spec = f'{key[0]}:{key[1]}'
            changes, said = references.moved(olds[key], dropped, substitute)
            if not said:
                continue
            files.add(index)
            if {**olds[key], **changes} != news[key]:
                problems.append(f'FAIL shape: {spec}: its after and notWith are not those of the drop: {dropped} moved '
                                f'to {substitute}, nothing else')  # fmt: skip
    return files, problems


def check(root, commit, words):
    """(the problems, one "FAIL shape: ..." line each, the specs, the commit's sha) of shape on the data root."""
    specs, targets, sets, edited, add, new_files, substitute, repair, root_only = parse_words(words)
    code, prefix = git(root, 'rev-parse', '--show-prefix')
    top = git(root, 'rev-parse', '--show-toplevel')[1].strip()
    if code != 0 or not top:
        raise common.usage(f'the data root is not in a git work tree: {root}')
    prefix, root = prefix.strip(), top
    code, sha = git(root, 'rev-parse', '-q', '--verify', f'{commit}^{{commit}}')
    if code != 0:
        raise common.usage(f'not a commit: {commit}')
    sha = sha.strip()
    parents = git(root, 'rev-list', '--parents', '-n', '1', sha)[1].split()[1:]
    if len(parents) != 1:
        what = 'has no parent' if not parents else 'is a merge'
        return [f'FAIL shape: {sha[:12]} {what}: a move is one commit on one parent'], specs, sha
    parent = parents[0]
    before, problems = indexes_at(root, parent, prefix)
    after, more = indexes_at(root, sha, prefix)
    problems += more
    allowed, touched = set(), set()
    for path in sorted(new_files):
        if blob(root, parent, prefix + path):
            problems.append(f'FAIL shape: {prefix}{path} is there before the commit: --new-file takes a new file')
        allowed.add(prefix + path)
    for spec in specs:
        target = target_of(targets, spec)
        old_index, old = locate(before, spec)
        new_index, new = locate(after, spec)
        if add:
            problems += added_problems(root, prefix, sha, spec, old, new, target)
            if new is not None:
                touched.add(new_index)
                allowed |= {new_index, file_in_repo(prefix, new)}
            continue
        if old is None or new is None:
            problems.append(f'FAIL shape: {spec} is not in the index on both sides')
            continue
        touched |= {old_index, new_index}
        old_file, new_file = file_in_repo(prefix, old), file_in_repo(prefix, new)
        allowed |= {old_index, new_index, old_file, new_file}
        if target is not None and new['status'] != target:
            problems.append(f'FAIL shape: {spec} is in {new["status"]}, not {target}')
        was, now = blob(root, parent, old_file), blob(root, sha, new_file)
        if not was:
            problems.append(f'FAIL shape: {spec}: no file at {old_file} before the commit')
        if not now:
            problems.append(f'FAIL shape: {spec}: no file at {new_file} after the commit')
        if was and now and was != now and not edited:
            what = 'a pure rename' if old_file != new_file else 'unchanged'
            problems.append(f'FAIL shape: {new_file} is not {what}: its content changed')
        changed = {key for key in set(old) | set(new) if old.get(key) != new.get(key)}
        beyond = sorted(changed - set(MOVE_FIELDS) - sets)
        if beyond:
            problems.append(f'FAIL shape: {spec} changed beyond the move: {", ".join(beyond)}')
        problem = history_problem(spec, old, new, sets, repair)
        if problem:
            problems.append(problem)
    own = {common.parse_spec(spec) for spec in specs}
    referred = set()
    if substitute is not None:
        referred, more = referring(before, after, specs[0], substitute, own)
        problems += more
        allowed |= referred
    for index in sorted(touched | referred):
        old_data, new_data = before.get(index, {'items': []}), after.get(index, {'items': []})
        olds = {(i['kind'], i['name']): i for i in old_data['items']}
        news = {(i['kind'], i['name']): i for i in new_data['items']}
        others = sorted(
            f'{kind}:{name}'
            for kind, name in set(olds) | set(news)
            if (kind, name) not in own
            and olds.get((kind, name)) != news.get((kind, name))
            and not (substitute and moved_as_said(olds.get((kind, name)), news.get((kind, name)), specs[0], substitute))
        )
        if others:
            problems.append(f'FAIL shape: {index} changed other items: {", ".join(others)}')
        if add and index not in before:
            continue
        if {k: v for k, v in old_data.items() if k != 'items'} != {k: v for k, v in new_data.items() if k != 'items'}:
            problems.append(f'FAIL shape: {index} changed beyond its items')
    listing = git(root, 'diff-tree', '-r', '-z', '--name-only', '--no-renames', '--no-commit-id', parent, sha)[1]
    for path in sorted(p for p in listing.split('\0') if p):
        if root_only and not path.startswith(prefix):
            continue
        if path not in allowed:
            problems.append(f'FAIL shape: {path}: changed by the commit, and not a file of this operation')
    return problems, specs, sha
