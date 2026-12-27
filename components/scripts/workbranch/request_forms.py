"""The forms of the requests of a data root: their statuses (Statuses, built by the caller from its own input), the
name of an item as a command line gives it (item_form, is_path), the file of a request in each status (file_templates,
request_at), the paths of an item's file and of its collection from the index's paths (in_repo, collection_of), the
title of a draft (draft_title), and the line a start over writes in a request's file (awaits_discarded_line,
add_discarded_line).

Nothing here runs a program or git: each function reads only its arguments, or the file it is given.

Used alone, with the folder above ./workbranch/ on sys.path; nothing runs on import:

    from workbranch.request_forms import Statuses, file_templates, item_form

    statuses = Statuses.of({'requests': 'requests', 'to_do': 'to-do', 'doing': 'doing', 'delivered': 'dev'})
    kind, name = item_form('request:billing-api.md')
    print(kind, name, file_templates(statuses)[statuses.doing].format(name=name))
"""

import dataclasses
import json
import os
import re

from . import common

DISCARDED = re.compile(r'Discarded on [0-9-]+: started over\.')
FIELDS = ('requests', 'to_do', 'doing', 'delivered', 'released', 'dropped', 'planning', 'promoted')


@dataclasses.dataclass(frozen=True)
class Statuses:
    """The collection of the requests and the statuses an item goes through, as the caller gives them:

    - requests   the collection of the requests (the folder <data root>/<requests>/ and its index.json)
    - to_do      where a request waits to start
    - doing      a request in progress, from its start until its merge
    - delivered  a request merged into its base (the move a merge records)
    - released   the statuses after delivered, in order (a tuple)
    - dropped    where a drop moves a request (None: no drop)
    - planning   where a plan waits (None: plans are not dropped)
    - promoted   a plan carried by a request (None: none)
    """

    requests: str
    to_do: str
    doing: str
    delivered: str
    released: tuple = ()
    dropped: str = None
    planning: str = None
    promoted: str = None

    @property
    def mergeable(self):
        """The statuses a merge records a request from: to do, doing and delivered."""
        return (self.to_do, self.doing, self.delivered)

    @property
    def merged(self):
        """The statuses of a request whose code entered its base: delivered and those after it."""
        return (self.delivered, *self.released)

    @classmethod
    def of(cls, data):
        """Statuses from a mapping of FIELDS (released a list); raises common.Usage for a field missing, unknown or
        not a name."""
        if not isinstance(data, dict):
            raise common.Usage('the statuses of the requests are an object')
        unknown = sorted(set(data) - set(FIELDS))
        if unknown:
            raise common.Usage(f'not a field of the statuses of the requests: {", ".join(unknown)}')
        missing = [name for name in FIELDS[:4] if name not in data]
        if missing:
            raise common.Usage(f'the statuses of the requests need: {", ".join(missing)}')
        values = dict(data)
        values['released'] = tuple(values.get('released') or ())
        for name in FIELDS:
            value = values.get(name)
            names = value if name == 'released' else ([] if value is None and name in FIELDS[5:] else [value])
            if any(not isinstance(part, str) or not part or '/' in part for part in names):
                raise common.Usage(f'the status {name} of the requests is not a name: {value!r}')
        return cls(**values)


# The name of a request or a plan: a file name of its collection, less its .md.
NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]*')
SUFFIX = '.md'


def item_form(text, kinds=('request',), unknown=None):
    """(kind, name) of an item as a command line gives it: <name>, <name>.md, <kind>:<name> or <kind>:<name>.md, a
    bare one of kinds[0]. kinds: the kinds taken; unknown: the message for a kind not taken (default: not a <kinds[0]>
    name). Raises common.Usage for anything else: a name that is no file name, or holds .md before another suffix
    (request:x.md.txt)."""
    text = text or ''
    kind, colon, name = text.partition(':')
    if not colon:
        kind, name = kinds[0], text
    elif kind not in kinds:
        raise common.Usage(unknown or f'not a {kinds[0]} name: {text!r}')
    name = name.removesuffix(SUFFIX)
    if not NAME.fullmatch(name) or SUFFIX[1:] in name.split('.')[1:]:
        raise common.Usage(f'not a {kind} name: {text!r}')
    return kind, name


def is_path(text):
    """Whether a request given on a command line is a path (it holds a folder separator), not a name."""
    return '/' in (text or '') or os.sep in (text or '')


def file_templates(statuses, config=None):
    """{status: the template of a request's file in it, relative to the data root, with {name}} for the to do and
    doing statuses: from the index configuration (config: its path; the request kind's "files" over its "file", as
    the index program places files), else <requests>/<status>/{name}.md. Raises common.Usage when the configuration
    cannot be read or has no file for requests."""
    wanted = (statuses.to_do, statuses.doing)
    if config is None:
        return {status: f'{statuses.requests}/{status}/{{name}}{SUFFIX}' for status in wanted}
    try:
        with open(config, encoding='utf-8') as handle:
            rules = json.load(handle)['kinds']['request']
        found = {status: rules.get('files', {}).get(status, rules['file']) for status in wanted}
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        raise common.Usage(f'the index configuration {config} gives no file of a request: {error}') from error
    if not all(isinstance(template, str) and '{name}' in template for template in found.values()):
        raise common.Usage(f'the index configuration {config} gives no file of a request')
    return {status: template.replace('{status}', status) for status, template in found.items()}


def request_at(path, data, templates):
    """(name, status, folder) of the request file at path (absolute) under the data root data, its folder in the
    form of the index's paths (<data root name>/<folder>), or None when path is in no folder of templates (or names
    no request)."""
    real = os.path.realpath(path)
    root = os.path.realpath(data)
    for status, template in sorted(templates.items()):
        before, _, after = os.path.normpath(os.path.join(root, template)).partition('{name}')
        found = re.fullmatch(re.escape(before) + r'(?P<name>[^/]+)' + re.escape(after), real)
        if found and NAME.fullmatch(found.group('name')) and SUFFIX[1:] not in found.group('name').split('.')[1:]:
            folder = os.path.dirname(os.path.join(os.path.basename(data), template))
            return found.group('name'), status, folder
    return None


def in_repo(data_rel, item_path):
    """The path of an item's file relative to the repository, from its index path (relative to the folder above the
    data root, data_rel the data root relative to the repository)."""
    parts = [part for part in str(item_path).split('/') if part]
    if data_rel == '.':
        return '/'.join(parts[1:])
    return '/'.join([part for part in os.path.dirname(data_rel).split('/') if part] + parts)


def collection_of(path):
    """The collection an item is in, from its index path (<data root name>/<collection>/...), or None."""
    parts = str(path or '').split('/')
    return parts[1] if len(parts) > 2 else None


def draft_title(text):
    """The summary of a draft request: the text of its first "# " line, stripped; '' when it has none."""
    for line in text.splitlines():
        if line.startswith('#') and not line.startswith('##'):
            title = line.lstrip('#').strip()
            if title:
                return title
    return ''


def awaits_discarded_line(file):
    """Whether the request file has a "## Stopped" section with no line "Discarded on <date>: started over." after it:
    the next reader must not resume from it. Raises common.Refused when the file cannot be read."""
    try:
        with open(file, encoding='utf-8') as handle:
            lines = handle.read().splitlines()
    except OSError as error:
        raise common.Refused(f'the request file cannot be read: {error}') from error
    stopped = max((i for i, text in enumerate(lines) if text.startswith('## Stopped')), default=-1)
    marked = max((i for i, text in enumerate(lines) if DISCARDED.fullmatch(text)), default=-1)
    return stopped > marked


def add_discarded_line(file, line):
    """Writes line into the request file after its last "## Stopped" section (before the next "## " heading, or at
    the end of the file), or at the end of the file when it has none, with a blank line before it. Raises
    common.Refused when the file cannot be read or written."""
    try:
        with open(file, encoding='utf-8') as handle:
            lines = handle.read().splitlines()
    except OSError as error:
        raise common.Refused(f'the request file cannot be read: {error}') from error
    stopped = [i for i, text in enumerate(lines) if text.startswith('## Stopped')]
    end = len(lines)
    if stopped:
        end = next((i for i in range(stopped[-1] + 1, len(lines)) if lines[i].startswith('## ')), len(lines))
    head = lines[:end]
    while head and not head[-1].strip():
        head.pop()
    tail = lines[end:]
    text = head + ([''] if head else []) + [line] + ([''] + tail if tail else [])
    try:
        with open(file, 'w', encoding='utf-8') as handle:
            handle.write('\n'.join(text) + '\n')
    except OSError as error:
        raise common.Refused(f'the request file cannot be written: {error}') from error
