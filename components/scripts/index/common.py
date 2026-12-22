"""The errors and their exit codes, the item specs, field values, and the reading and writing of an index file."""

import json
import os
import re

EXIT_OK, EXIT_REFUSED, EXIT_USAGE, EXIT_ASK = 0, 1, 2, 3
# The fields the index writes itself: never given to add or set.
OWN_FIELDS = ('kind', 'name', 'status', 'path', 'history')
NAME = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]*$')
INDEX = 'index.json'


class Failed(Exception):
    """An operation that stops: its exit code and its message, printed on stderr."""

    def __init__(self, code, message):
        """Keeps the exit code and the message."""
        super().__init__(message)
        self.code = code


def refused(message):
    """A refusal, exit 1, its message prefixed "refused: "."""
    return Failed(EXIT_REFUSED, f'refused: {message}')


def usage(message):
    """A usage or input error, exit 2, its message prefixed "error: "."""
    return Failed(EXIT_USAGE, f'error: {message}')


def valid_name(text):
    """Whether text may be a kind, a name or a status: letters, digits, '.', '_' and '-', not starting with a sign."""
    return isinstance(text, str) and bool(NAME.match(text))


def parse_spec(spec, kinds=None):
    """(kind, name) of <kind>:<name>. kinds: the known kinds, when the caller has them. Raises a usage error."""
    kind, colon, name = str(spec).partition(':')
    if not colon or not valid_name(kind) or not valid_name(name):
        raise usage(f'not an item: {spec} (an item is <kind>:<name>)')
    if kinds is not None and kind not in kinds:
        raise usage(f'unknown kind {kind} in {spec} (the configuration has: {", ".join(sorted(kinds))})')
    return kind, name


def spec_of(item):
    """The <kind>:<name> of an item."""
    return f'{item.get("kind")}:{item.get("name")}'


def value_of(text):
    """A field value: the JSON it parses as (true, 3, ["a"]...), else the text itself."""
    try:
        return json.loads(text)
    except ValueError:
        return text


def parse_fields(words):
    """{field: value} of <field>=<value> words, in order. Raises a usage error for a word with no '=' or an own
    field."""
    fields = {}
    for word in words:
        key, equal, text = word.partition('=')
        if not equal or not valid_name(key):
            raise usage(f'not a field: {word} (a field is <name>=<value>)')
        if key in OWN_FIELDS:
            raise usage(f'{key} is written by the index itself, never given')
        fields[key] = value_of(text)
    return fields


def ordered(item):
    """The item with its keys in a fixed order: kind, name, status, path, history, then its fields sorted."""
    head = {key: item[key] for key in OWN_FIELDS if key in item}
    return {**head, **{key: item[key] for key in sorted(item) if key not in head}}


def sort_key(item):
    """The order of the items in an index file: by name, then kind."""
    return str(item.get('name')), str(item.get('kind'))


def render(data):
    """The text of an index file: its items sorted and ordered, indented by two, a final newline."""
    out = {key: data[key] for key in sorted(data) if key != 'items'}
    out['items'] = [ordered(item) for item in sorted(data.get('items', []), key=sort_key)]
    return json.dumps(out, indent=2, ensure_ascii=False) + '\n'


def parse(text, where):
    """The data of an index file's text: a JSON object with a list of items, each an object with a string kind, name,
    status and path, no two with the same kind and name. Raises a refusal naming where."""
    try:
        data = json.loads(text)
    except ValueError as error:
        raise refused(f'{where}: not JSON ({error})') from error
    if not isinstance(data, dict) or not isinstance(data.get('items'), list):
        raise refused(f'{where}: not an object with a list of items')
    seen = set()
    for number, item in enumerate(data['items'], 1):
        if not isinstance(item, dict):
            raise refused(f'{where}: item {number} is not an object')
        for key in ('kind', 'name', 'status', 'path'):
            if not isinstance(item.get(key), str) or not item[key]:
                raise refused(f'{where}: item {number} has no {key}')
        if (item['kind'], item['name']) in seen:
            raise refused(f'{where}: {spec_of(item)} is recorded twice')
        seen.add((item['kind'], item['name']))
    return data


def read(path):
    """The data of the index file at path; raises a refusal when it cannot be read or is not an index."""
    try:
        with open(path, encoding='utf-8') as handle:
            text = handle.read()
    except OSError as error:
        raise refused(f'{path}: cannot be read ({error.strerror})') from error
    return parse(text, path)


def write(path, data):
    """Writes the data of an index file at path (its folder created), in the form of render."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write(render(data))
