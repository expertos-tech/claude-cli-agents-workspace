"""The configuration of an index, a JSON file given as input: the kinds, their statuses, the layout of their files and
the rules of a start. Nothing of it is written in the code.

    {
      "kinds": {
        "request": {
          "statuses": ["to-do", "doing", "dev", "qa", "main", "dropped"],
          "file": "requests/{status}/{name}.md",
          "files": {"dropped": "archive/requests/{name}.md"},
          "start": {"running": ["doing"], "done": ["dev", "qa", "main"]}
        },
        "plan": {"statuses": ["planning", "promoted", "dropped"], "file": "plans/{status}/{name}.md"}
      }
    }

- statuses: the statuses of the kind, in order; the first is where add records an item, and where a start starts from.
- file: where the file of an item lives, relative to the data root, with {name} and optionally {status}; its first
  folder is the item's collection, whose index.json records it. files: the same for given statuses, over file.
- start (optional): the rules of eligible. running: the statuses of an item at work (a notWith in one holds a start);
  done: the statuses where a predecessor counts as reached (an after in another holds a start); order (optional): the
  fields that order the candidates of next, ascending, an item missing one after those that have it.
- steps (optional): the statuses of a step of an item of the kind, in order; the first is where steps-reset puts a step
  back, the last is done.
- repair (optional): the move move --repair makes: from, the statuses it leaves; to, the status it goes to; only an
  item with a step not done.
- archive (optional): the move archive makes: from, the final statuses it leaves; status, where it goes.
- drop (optional): the status drop moves an item to.
- labels (optional, at the top): {"<language>": {"<word>": "<translation>"}}, the words of the status board (the
  statuses, "works", "none", "next") in a language given by status --language.
"""

import json

from . import common

PLACEHOLDERS = ('{name}', '{status}')


class Config:
    """A checked configuration: kinds {kind: {'statuses', 'file', 'files', 'start'}}."""

    def __init__(self, kinds, labels=None):
        """Keeps the kinds and the labels, already checked."""
        self.kinds = kinds
        self.labels = labels or {}

    def statuses(self, kind):
        """The statuses of a kind, in order."""
        return self.kinds[kind]['statuses']

    def first(self, kind):
        """The first status of a kind: where add records an item and a start starts from."""
        return self.kinds[kind]['statuses'][0]

    def file(self, kind, status, name):
        """The file of an item of kind in status, relative to the data root."""
        rules = self.kinds[kind]
        template = rules['files'].get(status, rules['file'])
        return template.replace('{status}', status).replace('{name}', name)

    def collection(self, kind, status):
        """The collection (the first folder of its file) of an item of kind in status."""
        return self.file(kind, status, 'x').split('/')[0]

    def start(self, kind):
        """The start rules of a kind ({'running', 'done'} and 'order' when given), or None."""
        return self.kinds[kind]['start']

    def rule(self, kind, key):
        """An optional rule of a kind (steps, repair, archive, drop), or None."""
        return self.kinds[kind].get(key)

    def label(self, language, word):
        """The word of the status board in language, the word itself when the configuration has no label for it."""
        return self.labels.get(language or '', {}).get(word, word)


def check_template(where, template):
    """The problem of a file template, or None: relative, at least one folder, {name} in its last part, only the
    placeholders {name} and {status}, no '.' or '..' part."""
    if not isinstance(template, str) or not template:
        return f'{where}: not a text'
    rest = template
    for placeholder in PLACEHOLDERS:
        rest = rest.replace(placeholder, '')
    if '{' in rest or '}' in rest:
        return f'{where}: only {{name}} and {{status}} may be used: {template}'
    parts = template.split('/')
    if template.startswith('/') or len(parts) < 2 or any(p in ('', '.', '..') for p in parts):
        return f'{where}: a relative path with at least one folder, no empty, "." or ".." part: {template}'
    if '{name}' not in parts[-1]:
        return f'{where}: {{name}} must be in its file name: {template}'
    if '{' in parts[0]:
        return f'{where}: its first folder is the collection, a fixed name: {template}'
    return None


def check_kind(kind, rules):
    """The problems of the rules of one kind."""
    where = f'kinds.{kind}'
    if not common.valid_name(kind):
        return [f'{where}: not a valid kind name']
    if not isinstance(rules, dict):
        return [f'{where}: not an object']
    problems = []
    unknown = sorted(set(rules) - {'statuses', 'file', 'files', 'start', 'steps', 'repair', 'archive', 'drop'})
    if unknown:
        problems.append(f'{where}: unknown keys: {", ".join(unknown)}')
    statuses = rules.get('statuses')
    if not isinstance(statuses, list) or not statuses or not all(common.valid_name(s) for s in statuses):
        return problems + [f'{where}.statuses: a list of one or more status names']
    if len(set(statuses)) != len(statuses):
        problems.append(f'{where}.statuses: a status is listed twice')
    problem = check_template(f'{where}.file', rules.get('file'))
    if problem:
        problems.append(problem)
    files = rules.get('files', {})
    if not isinstance(files, dict):
        problems.append(f'{where}.files: not an object')
    else:
        for status in sorted(files):
            if status not in statuses:
                problems.append(f'{where}.files: {status} is not a status of {kind}')
            problem = check_template(f'{where}.files.{status}', files[status])
            if problem:
                problems.append(problem)
    start = rules.get('start')
    if start is not None:
        if not isinstance(start, dict) or set(start) - {'running', 'done', 'order'}:
            problems.append(f'{where}.start: an object with running and done, and optionally order')
        else:
            for key in ('running', 'done'):
                listed = start.get(key)
                if not isinstance(listed, list) or not all(s in statuses for s in listed):
                    problems.append(f'{where}.start.{key}: a list of statuses of {kind}')
            order = start.get('order', [])
            if not isinstance(order, list) or not all(common.valid_name(f) for f in order):
                problems.append(f'{where}.start.order: a list of field names')
    return problems + check_moves(where, kind, rules, statuses)


def check_moves(where, kind, rules, statuses):
    """The problems of the optional rules steps, repair, archive and drop of one kind."""
    problems = []
    steps = rules.get('steps')
    if steps is not None and (not isinstance(steps, list) or len(steps) < 2 or len(set(steps)) != len(steps)
                              or not all(common.valid_name(s) for s in steps)):  # fmt: skip
        problems.append(f'{where}.steps: a list of two or more step statuses, each once')
    for key, keys in (('repair', ('from', 'to')), ('archive', ('from', 'status'))):
        value = rules.get(key)
        if value is None:
            continue
        if not isinstance(value, dict) or set(value) != set(keys):
            problems.append(f'{where}.{key}: an object with {" and ".join(keys)}')
            continue
        if not isinstance(value['from'], list) or not value['from'] or not all(s in statuses for s in value['from']):
            problems.append(f'{where}.{key}.from: a list of statuses of {kind}')
        target = keys[1]
        if value[target] not in statuses:
            problems.append(f'{where}.{key}.{target}: a status of {kind}')
    drop = rules.get('drop')
    if drop is not None and drop not in statuses:
        problems.append(f'{where}.drop: a status of {kind}')
    return problems


def check_labels(labels):
    """The problems of the labels: {"<language>": {"<word>": "<translation>"}}."""
    if not isinstance(labels, dict):
        return ['labels: an object of languages']
    problems = []
    for language in sorted(labels):
        words = labels[language]
        if not isinstance(words, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in words.items()):
            problems.append(f'labels.{language}: an object of words and their translations')
    return problems


def load(path):
    """The Config of the JSON file at path. Raises a usage error naming every problem."""
    try:
        with open(path, encoding='utf-8') as handle:
            data = json.load(handle)
    except OSError as error:
        raise common.usage(f'the configuration {path} cannot be read ({error.strerror})') from error
    except ValueError as error:
        raise common.usage(f'the configuration {path} is not JSON ({error})') from error
    return from_data(data, path)


def from_data(data, where):
    """The Config of parsed data (where: its name in messages). Raises a usage error naming every problem."""
    if not isinstance(data, dict) or not isinstance(data.get('kinds'), dict) or not data['kinds']:
        raise common.usage(f'the configuration {where}: an object with "kinds", one or more')
    problems = [f'{key}: unknown key' for key in sorted(set(data) - {'kinds', 'labels'})]
    problems.extend(check_labels(data.get('labels', {})))
    for kind in sorted(data['kinds']):
        problems.extend(check_kind(kind, data['kinds'][kind]))
    if problems:
        raise common.usage(f'the configuration {where}:\n' + '\n'.join(f'  {p}' for p in problems))
    kinds = {}
    for kind, rules in data['kinds'].items():
        start = rules.get('start')
        kinds[kind] = {
            'statuses': list(rules['statuses']),
            'file': rules['file'],
            'files': dict(rules.get('files', {})),
            'start': {'running': list(start['running']), 'done': list(start['done'])} if start else None,
        }
        if start and 'order' in start:
            kinds[kind]['start']['order'] = list(start['order'])
        for key in ('steps', 'repair', 'archive', 'drop'):
            if key in rules:
                kinds[kind][key] = rules[key]
    return Config(kinds, {lang: dict(words) for lang, words in data.get('labels', {}).items()})
