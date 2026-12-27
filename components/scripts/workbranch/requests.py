"""The moves of the requests and plans of a data root that sits inside the repository the work branches are cloned
from: the checks a transition commit reads on a copy of the remote's data root, the operations it runs (an archive of
the requests and plans in a final status among them), and the record of a merge made in the work branch itself.

When the data root is a folder of the work repository (one repository, its branches the shared base and the work
branches), its index moves on the shared branch only by a transition commit that sits right on what the remote holds
(transition.commit with on='remote'): each check below reads the index of that remote copy, never the local one. The
record of a merge (merged_in_branch) is a commit of the work branch path, made before the merge, so the base gets the
move with the work it records.

Everything comes as a parameter: the index program's path (index_py) and its global options, the data root (or its
copy), the repository, the names, and the statuses of a request and of a plan (Statuses, built by the caller from its
own input); nothing here names a folder or a status. Beyond what transition.py says of it, the index program answers
eligible <kind>:<name> (exit 0 eligible, 3 held only by the person's decision with a line "ask: request:<name>:
<reasons>", 1 refused), move <kind>:<name> <status> [--start-anyway] (printing "accepted: <reasons>" for a start by the
person's decision), move <kind>:<name> <status> --repair --reason <text> (its kind's repair move of an item with a step
not done, "repair": true and the reason kept in that history entry), steps-left <kind>:<name> ("<id> <status>" of each
step not done, exit 1 when any, 0 when none), drop <kind>:<name> [--reason <text>] [--by <name>] (to its kind's drop
status, the reason and by kept in that history entry; with --by, every other item whose after or notWith names it names
the substitute instead, one line "moved: <kind>:<name> <after|notWith> <dropped> -> <substitute>" each), set
<kind>:<name> <field>=<value> and [--dry-run] archive [--requests | --plans] [--days <n>] (one line "moved:
<kind>:<name> <from> -> <to> (<path>)" per item, "would be moved: ..." with --dry-run). Its requests are
<data root>/<requests>/<status>/<name>.md, recorded in <data root>/<requests>/index.json (<requests>: the collection
Statuses names).

The titles of those transition commits name their shape: pending_shape gives it for a commit a stopped run left
unpushed, so the next transition pushes it first (transition.publish_pending).
"""

import dataclasses
import json
import os
import re

from . import common, transition

# index_py eligible's exit when only the person's decision holds a start (its order or its concurrency), and its line.
ASK = 3
ANYWAY = '--start-anyway'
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


def held_by_decision(name, said, *, run_command, person='person', hint='start'):
    """The refusal of a start held only by the person's decision (index_py eligible exit 3), its reasons from the
    "ask: request:<name>: <reasons>" line eligible printed (said: its output). run_command: the command, as the caller
    names it, that asks the person."""
    lines = [line for line in said.splitlines() if line.strip() and not line.startswith('warning: ')]
    reasons = (lines[-1] if lines else '').removeprefix(f'ask: request:{name}: ')
    return (f"request:{name} starts only with the {person}'s decision: {reasons}; {run_command} asks it ({hint} "
            f'{ANYWAY})')  # fmt: skip


def accepted_line(said):
    """The body line of a start by the person's decision, from the "accepted: <reasons>" line index_py move printed
    (said: its output); '' for a start that needed none."""
    for line in said.splitlines():
        if line.startswith('accepted: '):
            return f"- started by the person's decision, out of: {line.removeprefix('accepted: ')}"
    return ''


def with_line(body, line):
    """The commit body with one more line (none given: as it was)."""
    if not line:
        return body
    return f'{body}\n{line}' if body else line


def show(index_py, data, spec, index_args=()):
    """(exit code, the item of index_py show <spec> --json on the data root, or None; the index program's message less
    its "error: " or "refused: " prefix). Exit 2: no such item; 1 with an entry whose file is gone (said so)."""
    done = transition.index_run(index_py, data, *index_args, 'show', spec, '--json')
    said = (done.stdout + done.stderr).strip()
    if done.returncode != 0:
        for prefix in ('error: ', 'refused: '):
            said = said.removeprefix(prefix)
        try:
            said = f'its file is gone: {json.loads(done.stdout)["item"]["path"]}'
        except (ValueError, KeyError, TypeError):
            pass
        return done.returncode, None, said
    try:
        return 0, json.loads(done.stdout)['item'], ''
    except (ValueError, KeyError, TypeError):
        return 1, None, f'index show {spec} gave no item'


def not_on_remote(repo, data_rel, name, where, statuses, again='start'):
    """Why request:<name> is not in the index of <where> (the remote branch), with how to take it there, read from the
    repository's own state of its file (in the to do status of statuses). again: the command a person runs once it is
    there."""
    rel = f'{transition.prefix_of(data_rel)}{statuses.requests}/{statuses.to_do}/{name}.md'
    dirty = os.path.exists(os.path.join(repo, rel)) and common.out(
        repo, 'status', '--porcelain', '--', rel, check=False
    )
    if dirty:
        return (f'request:{name} is not on {where}, and {rel} is not committed: a request starts only from {where}. '
                f'Commit it on the branch that wrote it, take that branch into the base through the merge, then run '
                f'{again} again')  # fmt: skip
    if common.git(repo, 'cat-file', '-e', f'HEAD:{rel}', check=False).returncode == 0:
        return (f'request:{name} is not on {where}: committed here only; a request starts only from {where}. Take its '
                f'commit there through the merge, then run {again} again')  # fmt: skip
    return (
        f'request:{name} is not in the index of {where}: a request starts only from there. Written in a work '
        f'branch: commit it there and take that branch into the base through the merge, then run {again} again'
    )


def start_problems(
    index_py, copy, name, *, repo, data_rel, where, run_command, statuses, index_args=(), say=None, anyway=False,
    person='person', hint='start', again='start',
):  # fmt: skip
    """The checks of a start on the copy of the remote's data root: request:<name> in to do and eligible (index_py
    eligible). A suggested predecessor out of order is a warning: line given to say, never a problem. One held only
    by the person's decision (eligible exit 3: its order or its concurrency) is a problem naming the reasons, unless
    anyway (--start-anyway: the person decided); a refusal of eligible (exit 1) always is one. again: the command a
    person runs again once the request is on the remote branch."""
    code, item, said = show(index_py, copy, f'request:{name}', index_args)
    if code == 2:
        return [not_on_remote(repo, data_rel, name, where, statuses, again)]
    if code != 0:
        return [f'the index of {where} cannot be read: {said}']
    status = item.get('status')
    if status == statuses.doing:
        return [f'request:{name} is in {status} on {where} already: the request is in progress ({run_command} {name} '
                f'resumes it or starts over)']  # fmt: skip
    if status in statuses.merged:
        return [f'request:{name} is in {status} on {where}: it was merged and does not run again']
    if status != statuses.to_do:
        return [f'request:{name} is {status}, in the archive of {where}: it does not run']
    done = transition.index_run(index_py, copy, *index_args, 'eligible', f'request:{name}')
    lines = (done.stdout + done.stderr).splitlines()
    for line in lines:
        if line.startswith('warning: ') and say:
            say(line)
    if done.returncode == 0:
        return []
    if done.returncode == ASK:
        said = done.stdout + done.stderr
        return [] if anyway else [held_by_decision(name, said, person=person, run_command=run_command, hint=hint)]
    return [line for line in lines if line.strip() and not line.startswith('warning: ')] or ['not eligible']


def in_progress_refusal(index_py, copy, name, problems, *, statuses, index_args=()):
    """The problems of a start (start_problems) read on copy, a throwaway copy of a data root that keeps the
    in-progress view: when one of them says request:<name> is in doing there (eligible's view: a work branch of the
    remote holds it in progress), the start itself (index_py move request:<name> <doing>) is tried on the copy and its
    refusal, which names that branch, stands for them, each line's "refused: " left out; the problems as they were
    when the move passes or none of them says so. The move writes into copy: never give it a data root that stays."""
    marker = f'status is {statuses.doing}'
    if not any(marker in line for line in problems):
        return problems
    done = transition.index_run(index_py, copy, *index_args, 'move', f'request:{name}', statuses.doing)
    if done.returncode == 0:
        return problems
    lines = (done.stdout + done.stderr).splitlines()
    said = [line.removeprefix('refused: ') for line in lines if line.strip() and not line.startswith('warning: ')]
    return said or problems


def put_back_problems(index_py, copy, name, *, where, statuses, index_args=()):
    """The checks of a put back on the copy of the remote's data root: request:<name> in doing."""
    code, item, said = show(index_py, copy, f'request:{name}', index_args)
    if code != 0:
        return [f'request:{name} cannot be put back: {said}']
    if item.get('status') != statuses.doing:
        return [f'request:{name} is in {item.get("status")} on {where}, not {statuses.doing}: nothing to put back']
    return []


def drop_problems(index_py, copy, spec, *, where, close_hint, archive_command, statuses, index_args=()):
    """The checks of a drop on the copy of the remote's data root: <spec> a request in to do or a plan in planning.
    close_hint: the command that discards a work; archive_command: the one that archives a promoted plan."""
    code, item, said = show(index_py, copy, spec, index_args)
    if code != 0:
        return [f'{spec} cannot be dropped: {said} (the index of {where})']
    kind, name, status = item.get('kind'), item.get('name'), item.get('status')
    if (kind, status) == ('request', statuses.to_do) or (
        statuses.planning and (kind, status) == ('plan', statuses.planning)
    ):
        return []
    if kind == 'request' and status == statuses.doing:
        return [f'request:{name} is in {status}: only a request in {statuses.to_do} drops; a drop never deletes the '
                f'work of a session: close its work first ({close_hint}), then drop']  # fmt: skip
    if kind == 'request' and status in statuses.merged:
        return [f'request:{name} is in {status}: its code already entered {status}']
    if kind == 'plan' and statuses.promoted and status == statuses.promoted:
        return [f'plan:{name} is promoted (its request carries it): it goes to the archive by {archive_command}']
    return [f'{kind}:{name} is {status}, in the archive already']


def steps_left(index_py, data, spec, index_args=()):
    """(exit code, the "<id> <status>" lines of index_py steps-left <spec> on the data root, its message): exit 1 with
    the steps not done, 0 when none, another code when it cannot tell (the message says why)."""
    done = transition.index_run(index_py, data, *index_args, 'steps-left', spec)
    lines = [line.strip() for line in done.stdout.splitlines() if line.strip()]
    said = (done.stdout + done.stderr).strip()
    for prefix in ('error: ', 'refused: '):
        said = said.removeprefix(prefix)
    return done.returncode, lines, said


def repair_problems(index_py, copy, name, *, where, statuses, index_args=()):
    """The checks of a repair on the copy of the remote's data root: request:<name> in the delivered status with a
    step not done (index_py steps-left exit 1)."""
    spec = f'request:{name}'
    code, item, said = show(index_py, copy, spec, index_args)
    if code != 0:
        return [f'{spec} cannot be repaired: {said} (the index of {where})']
    status = item.get('status')
    if status != statuses.delivered:
        return [f'{spec} is in {status} on {where}, not {statuses.delivered}: only a request in {statuses.delivered} '
                'with a step not done is repaired']  # fmt: skip
    code, _, said = steps_left(index_py, copy, spec, index_args)
    if code == 0:
        return [f'every step of {spec} is done on {where}: nothing to repair']
    if code != 1:
        return [f'the steps of {spec} cannot be read on {where}: {said}']
    return []


def repair_shape(spec, target):
    """The shape of a repair: the move to target (the in-progress status), its history entry that of a repair."""
    return [spec, '--to', target, '--repair']


def repair_operation(index_py, data, spec, target, reason, index_args=()):
    """The operation of the transition commit of a repair (index_py move <spec> <target> --repair --reason <reason>):
    the item back to target, "repair": true and the reason kept in that history entry. Raises common.Refused with the
    index program's message when it refuses."""

    def operation(move):
        """index move <spec> <target> --repair --reason <reason>."""
        move.items = [spec]
        done = transition.index_run(index_py, data, *index_args, 'move', spec, target, '--repair', '--reason', reason)
        if done.returncode != 0:
            said = (done.stdout + done.stderr).strip().removeprefix('refused: ').removeprefix('error: ')
            raise common.Refused(f'index move {spec} {target} --repair refused: {said}')
        move.shape = repair_shape(spec, target)

    return operation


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


def move_operation(index_py, data, spec, target, index_args=(), anyway=False):
    """The operation of a transition commit that moves one item to target (index_py move): its items, then the
    move, then its shape. anyway: a start by the person's decision (index_py move --start-anyway), whose accepted
    reasons become one more line of the commit body. Raises common.Refused with the index program's message when it
    refuses."""

    def operation(move):
        """index move <spec> <target> [--start-anyway]."""
        move.items = [spec]
        extra = [ANYWAY] if anyway else []
        done = transition.index_run(index_py, data, *index_args, 'move', spec, target, *extra)
        if done.returncode != 0:
            said = (done.stdout + done.stderr).strip().removeprefix('refused: ')
            raise common.Refused(f'index move {spec} {target} refused: {said}')
        move.body = with_line(move.body, accepted_line(done.stdout))
        move.shape = [spec, '--to', target]

    return operation


def draft_title(text):
    """The summary of a draft request: the text of its first "# " line, stripped; '' when it has none."""
    for line in text.splitlines():
        if line.startswith('#') and not line.startswith('##'):
            title = line.lstrip('#').strip()
            if title:
                return title
    return ''


def birth_problems(index_py, copy, name, *, where, files, statuses, index_args=()):
    """The checks of the birth of request:<name> in progress on the copy of the data root: no item of that name in its
    index, and no file of its name where a request waits or runs (files: the request kind's file of each status,
    relative to the data root, with {name})."""
    code, item, said = show(index_py, copy, f'request:{name}', index_args)
    if code == 0:
        return [f'request:{name} is in the index of {where} already ({item.get("status")}): name the new request '
                f'otherwise']  # fmt: skip
    if code != 2:
        return [f'the index of {where} cannot be read: {said}']
    taken = [files[status].replace('{name}', name) for status in (statuses.to_do, statuses.doing) if status in files]
    return [f'{path} is in the data root of {where} with no entry in its index' for path in taken
            if os.path.lexists(os.path.join(copy, path))]  # fmt: skip


def birth_operation(index_py, data, name, draft, *, files, statuses, index_args=()):
    """The operation of the birth of request:<name> in progress, never through to do: the draft's bytes written as its
    file in to do (files, as birth_problems), index_py add request <name> ready=true summary=<its title>, then move
    <name> <doing>; its shape the addition (--add --to <doing>). Raises common.Refused with the index program's
    message when it refuses, or when the draft cannot be read."""
    spec = f'request:{name}'

    def operation(move):
        """Writes the file, then index add and move."""
        move.items = [spec]
        try:
            with open(draft, 'rb') as handle:
                text = handle.read()
        except OSError as error:
            raise common.Refused(f'the draft cannot be read: {draft}: {error.strerror}') from error
        target = os.path.join(data, files[statuses.to_do].replace('{name}', name))
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, 'wb') as handle:
            handle.write(text)
        summary = draft_title(text.decode('utf-8', 'replace'))
        for words in (('add', 'request', name, 'ready=true', f'summary={summary}'), ('move', spec, statuses.doing)):
            done = transition.index_run(index_py, data, *index_args, *words)
            if done.returncode != 0:
                said = (done.stdout + done.stderr).strip().removeprefix('refused: ').removeprefix('error: ')
                raise common.Refused(f'index {words[0]} {spec} refused: {said}')
        move.shape = [spec, '--add', '--to', statuses.doing]

    return operation


# The line of index_py drop for each reference of the dropped item it moved in another item's after or notWith.
REFERENCE = re.compile(r'moved: \S+ (?:after|notWith) \S+ -> .+')
# The body line of a drop that names its substitute.
SUBSTITUTE = re.compile(r'- substitute: (?P<by>\S+)')


def drop_shape(spec, target, by='', readmes=()):
    """The shape of a drop: the move to target, the reason and by of its history entry (both optional); with by (the
    substitute), the references of the item in other items' after and notWith moved to it (--references); each README
    it wrote (readmes, relative to the data root), a new file (--new-file)."""
    return [spec, '--to', target, '--set', 'reason', '--set', 'by', *(['--references', by] if by else []),
            *[word for path in readmes for word in ('--new-file', path)]]  # fmt: skip


def write_readmes(data, collections, text=None):
    """Writes text (the caller's bytes, as they are; None: README_TEXT) as the README of each collection of the data
    root given that has none; returns those written, relative to the data root, sorted."""
    written = []
    for collection in sorted(collections):
        file = os.path.join(data, collection, README)
        if not os.path.lexists(file):
            with open(file, 'wb') as handle:
                handle.write(README_TEXT.format(collection=collection).encode() if text is None else text)
            written.append(f'{collection}/{README}')
    return written


def collection_of(path):
    """The collection an item is in, from its index path (<data root name>/<collection>/...), or None."""
    parts = str(path or '').split('/')
    return parts[1] if len(parts) > 2 else None


def lines_said(said):
    """The lines an index program printed, blank ones out."""
    return [line for line in said.splitlines() if line.strip()]


def drop_dry_run(index_py, data, spec, reason='', by='', index_args=()):
    """(the lines index_py --dry-run drop prints for the drop of spec on the data root, the problems of one it
    refuses): nothing is written."""
    extra = [*(['--reason', reason] if reason else []), *(['--by', by] if by else [])]
    done = transition.index_run(index_py, data, *index_args, '--dry-run', 'drop', spec, *extra)
    if done.returncode != 0:
        said = (done.stdout + done.stderr).strip().removeprefix('refused: ').removeprefix('error: ')
        return [], [f'index drop {spec} refused: {said}']
    return lines_said(done.stdout), []


def drop_operation(index_py, data, spec, target, reason='', by='', index_args=(), readme=None, told=None):
    """The operation of the transition commit of a drop (index_py drop <spec> [--reason <reason>] [--by <by>]): the
    item moves to its kind's drop status (target, the one the shape checks), its reason and by (both optional, none
    given when empty) kept in that history entry; with by, the references of the item in the after and notWith of the
    others move to it in the same commit, one body line "- moved: ..." each. A drop to another collection (the
    archive) that has no README writes the one an archive writes there (readme: write_readmes' text), one body line
    "- <path> written". told: a list that gets the lines the index program printed (who references the item, among
    them), for the caller to print. Raises common.Refused with the index program's message when it refuses."""

    def operation(move):
        """index drop <spec> [--reason <reason>] [--by <by>]; the README."""
        move.items = [spec]
        was = show(index_py, data, spec, index_args)[1] or {}
        extra = [*(['--reason', reason] if reason else []), *(['--by', by] if by else [])]
        done = transition.index_run(index_py, data, *index_args, 'drop', spec, *extra)
        if done.returncode != 0:
            said = (done.stdout + done.stderr).strip().removeprefix('refused: ').removeprefix('error: ')
            raise common.Refused(f'index drop {spec} refused: {said}')
        if told is not None:
            told[:] = lines_said(done.stdout)
        for line in done.stdout.splitlines():
            if REFERENCE.fullmatch(line.strip()):
                move.body = with_line(move.body, f'- {line.strip()}')
        now = show(index_py, data, spec, index_args)[1] or {}
        entered = {collection_of(now.get('path'))} - {collection_of(was.get('path')), None}
        readmes = write_readmes(data, entered, readme)
        for path in readmes:
            move.body = with_line(move.body, f'- {path} written')
        move.shape = drop_shape(spec, target, by, readmes)

    return operation


def merged_operation(index_py, data, name, repo, sha, statuses, index_args=()):
    """The operation of a transition commit that records the merge of a work branch when the data root sits in a
    repository of its own (not in the work branch): request:<name> moves to delivered (unless there) with repos
    <repo> at sha. Raises common.Refused when the request is in no status a merge records, or the index program
    refuses."""
    spec = f'request:{name}'

    def operation(move):
        """index move <spec> <delivered>, then index set <spec> repos=..."""
        move.items = [spec]
        code, item, said = show(index_py, data, spec, index_args)
        if code != 0:
            raise common.Refused(f'{spec}: {said}')
        status = item.get('status')
        if status not in statuses.mergeable:
            raise common.Refused(f'{spec} is {status}: a merge records a request in {", ".join(statuses.mergeable)}')
        if status == statuses.delivered and recorded_sha(item, repo) == sha:
            move.nothing = True
            return
        if status != statuses.delivered:
            done = transition.index_run(index_py, data, *index_args, 'move', spec, statuses.delivered)
            if done.returncode != 0:
                said = (done.stdout + done.stderr).strip().removeprefix('refused: ')
                raise common.Refused(f'index move {spec} {statuses.delivered} refused: {said}')
        done = transition.index_run(index_py, data, *index_args, 'set', spec, f'repos={repos_with(item, repo, sha)}')
        if done.returncode != 0:
            said = (done.stdout + done.stderr).strip().removeprefix('refused: ')
            raise common.Refused(f'index set {spec} repos= refused: {said}')
        moved = [] if status == statuses.delivered else ['--to', statuses.delivered]
        move.shape = [spec, *moved, '--set', 'repos']

    return operation


def repos_with(item, repo, sha):
    """The repos field of an item with repo at sha (the others kept), sorted by name, as compact JSON."""
    repos = [r for r in item.get('repos') or [] if isinstance(r, dict) and r.get('name') != repo]
    return json.dumps(sorted(repos + [{'name': repo, 'sha': sha}], key=lambda r: r['name']), separators=(',', ':'))


def recorded_sha(item, repo):
    """The sha the repos of an item record for repo, or ''."""
    return next((r.get('sha', '') for r in item.get('repos') or [] if isinstance(r, dict) and r.get('name') == repo),
                '')  # fmt: skip


def in_repo(data_rel, item_path):
    """The path of an item's file relative to the repository, from its index path (relative to the folder above the
    data root, data_rel the data root relative to the repository)."""
    parts = [part for part in str(item_path).split('/') if part]
    if data_rel == '.':
        return '/'.join(parts[1:])
    return '/'.join([part for part in os.path.dirname(data_rel).split('/') if part] + parts)


def item_in_branch(path, data_rel, index_py, name, collection, index_args=()):
    """The item of request:<name> in the index of the work branch at path, whose data root is <path>/<data_rel>;
    common.Refused, naming the path, when it has no index of the collection or the index cannot show the request."""
    data, after = os.path.normpath(os.path.join(path, data_rel)), 'nothing was changed'
    if not os.path.isfile(os.path.join(data, collection, 'index.json')):
        raise common.Refused(f'{path} has no index of {collection}/ ({collection}/index.json): nothing to move; '
                             f'{after}')  # fmt: skip
    code, item, said = show(index_py, data, f'request:{name}', index_args)
    if code != 0:
        raise common.Refused(f'request:{name} in {path}: {said}; {after}')
    return item


def merged_by_work(repo, rev, name, work_line):
    """Whether this work delivered request:<name>, read from the bodies of the commits of rev in repo whose message
    holds "chore(requests): merged <name> into " (git log -F --grep): True when none has a line starting "- work: "
    (each written before that line existed: as merged was then), or one has the line work_line exactly ("- work:
    <works folder>/<work>", the merged commit's own, work_line); False when they name other works only, another work
    delivered it."""
    done = common.git(repo, 'log', '-F', '--format=%B', '--grep', f'chore(requests): merged {name} into ', rev,
                      check=False)  # fmt: skip
    lines = done.stdout.splitlines() if done.returncode == 0 else []
    if not any(line.startswith('- work: ') for line in lines):
        return True
    return work_line in lines


def work_place(works, root, work):
    """The folder of a work as the bodies of its commits name it: the works folder relative to the root, then the work
    (".work/clones/<work>" for a workspace)."""
    return f'{os.path.relpath(works, root).replace(os.sep, "/")}/{work}'


def work_line(works, root, work):
    """The body line of a merged commit naming the work that made it: "- work: <work_place>"."""
    return f'- work: {work_place(works, root, work)}'


def merged_in_branch(
    path, data_rel, index_py, name, repo, base, *, statuses, index_args=(), agent_marker=False, sha=None, work=''
):
    """Records the merge of the work branch at path into base, in the work branch itself, before the merge: request
    <name> of the data root <path>/<data_rel> moves to delivered (statuses; unless there) with repos <repo> at sha (the
    commit the merge judges; None: HEAD), in one commit "chore(requests): merged <name> into <base>", its body naming
    the work (work: its line, work_line; '' for none), checked by index_py shape (that move and its file alone) on a
    probe before it is made. index_py: the index program of that path (the code the merge judges). Returns
    {'already': True, 'sha'} when it is recorded already, else {'already': False, 'commit', 'sha', 'to', 'output'}
    (output: what the commit and its hooks printed). Raises common.Refused with nothing changed (what it wrote put
    back), but for a commit git refused after the check (the move then stays written and staged, said)."""
    data = os.path.join(path, data_rel) if data_rel != '.' else path
    after = 'nothing was changed'
    collection = statuses.requests
    item = item_in_branch(path, data_rel, index_py, name, collection, index_args)
    status, source = item.get('status'), in_repo(data_rel, item.get('path', ''))
    delivered = statuses.delivered
    if status not in statuses.mergeable:
        raise common.Refused(f'refused: request:{name} is {status}: merged records a request in '
                             f'{", ".join(statuses.mergeable)}; {after}')  # fmt: skip
    target = f'{os.path.dirname(os.path.dirname(source))}/{delivered}/{name}.md'.lstrip('/')
    if not os.path.isfile(os.path.join(path, source)):
        raise common.Refused(f'{path}: {source} not found (the index check); {after}')
    porcelain = common.git(path, 'status', '--porcelain', '--untracked-files=all').stdout
    dirty = [line for line in porcelain.splitlines() if line.strip() and line[3:] != source]
    if dirty:
        raise common.Refused(f'refused: {path} has changes not committed besides {source} '
                             f'({";".join(dirty)}): commit them, or put them away, first; {after}')  # fmt: skip
    if common.git(path, 'ls-files', '--error-unmatch', '--', source, check=False).returncode != 0:
        raise common.Refused(f'{path}: {source} is not committed: a request is recorded first (the index add, '
                             f'committed with its file); {after}')  # fmt: skip
    given = sha
    sha = sha or common.rev(path, 'HEAD')
    title = f'chore(requests): merged {name} into {base}'
    if (status == delivered and common.out(path, 'log', '-1', '--format=%s', 'HEAD') == title
            and recorded_sha(item, repo) == (given or common.rev(path, 'HEAD^') or '')
            and not common.out(path, 'status', '--porcelain', '--', source)):  # fmt: skip
        return {'already': True, 'sha': given or common.rev(path, 'HEAD^')}
    index_file = os.path.normpath(os.path.join(data_rel, collection, 'index.json')).replace(os.sep, '/')
    paths = [index_file, source] + ([target] if target != source else [])

    def undo():
        """Puts back what this run wrote and did not commit: the index as HEAD holds it, the file where it was."""
        common.git(path, 'reset', '-q', '--', *paths, check=False)
        common.git(path, 'checkout', '-q', 'HEAD', '--', index_file, check=False)
        moved = os.path.join(path, target)
        if target != source and os.path.isfile(moved) and not os.path.exists(os.path.join(path, source)):
            os.makedirs(os.path.dirname(os.path.join(path, source)), exist_ok=True)
            os.replace(moved, os.path.join(path, source))
            try:
                os.rmdir(os.path.dirname(moved))
            except OSError:
                pass

    if status != delivered:
        done = transition.index_run(index_py, data, *index_args, 'move', f'request:{name}', delivered)
        if done.returncode != 0:
            said = (done.stdout + done.stderr).strip().removeprefix('refused: ')
            raise common.Refused(f'{path}: index move request:{name} {delivered} refused: {said}; {after}')
    done = transition.index_run(index_py, data, *index_args, 'set', f'request:{name}',
                                f'repos={repos_with(item, repo, sha)}')  # fmt: skip
    if done.returncode != 0:
        undo()
        said = (done.stdout + done.stderr).strip().removeprefix('refused: ')
        raise common.Refused(f'{path}: index set request:{name} repos= refused: {said}; {after}')
    try:
        common.git(path, 'add', '-A', '--', *paths)
        tree = common.out(path, 'write-tree')
    except common.Refused as error:
        undo()
        raise common.Refused(f'{error}; {after}') from error
    if tree == common.out(path, 'rev-parse', 'HEAD^{tree}'):
        return {'already': True, 'sha': sha}
    on_top = ' with this one on top' if sha == common.rev(path, 'HEAD') else ''
    message = with_line(f'{title}\n\n- {repo} at {sha[:12]}, the commit the merge judges{on_top}', work)
    held = common.out(path, 'rev-parse', '-q', '--verify', f'HEAD:{target}', check=False)
    was = common.out(path, 'rev-parse', '-q', '--verify', f'HEAD:{source}', check=False)
    staged = common.out(path, 'rev-parse', '-q', '--verify', f':{target}', check=False)
    if staged not in (held, was):
        message += '\n- the request file edited for the merge'
    if agent_marker:
        message += f'\n\n{transition.MARKER}'
    shape = [f'request:{name}'] + ([] if status == delivered else ['--to', delivered]) + ['--set', 'repos', '--edited']
    probe = common.git(path, 'commit-tree', tree, '-p', 'HEAD', stdin=message + '\n', check=False)
    checked = (transition.index_run(index_py, data, *index_args, 'shape', probe.stdout.strip(), *shape)
               if probe.returncode == 0 else None)  # fmt: skip
    if checked is None or checked.returncode != 0:
        undo()
        said = (checked.stdout + checked.stderr).strip() if checked is not None else probe.stderr.strip()
        raise common.Refused(f'{said}\n{path}: the commit of request:{name} into {delivered} is not that move alone '
                             f'(above): '
                             f'nothing was committed or pushed; the move written was put back')  # fmt: skip
    done = common.git(path, 'commit', '-q', '-m', message, check=False)
    output = (done.stdout + done.stderr).strip()
    if done.returncode != 0:
        raise common.Refused(f'{output}\n{path}: the commit of request:{name} into {delivered} failed (above): the '
                             f'move is written and staged, not committed')  # fmt: skip
    return {'already': False, 'commit': common.rev(path, 'HEAD'), 'sha': sha, 'to': target, 'output': output}


# The titles of the transition commits of a request, made by the operations above and the entry's commands: the kind
# of transition, then the name of the request (and, for a merge, the base); the drop of a plan, its name; the title of
# a release, its count and status; and the title of an archive, its counts.
TITLES = re.compile(
    r'chore\(requests\): (?:(?P<kind>start over|start|put back|drop|add|repair) (?P<name>\S+)'
    r'|(?P<merged>merged) (?P<merged_name>\S+) into \S+'
    r'|step \S+ of (?P<step_name>\S+)|steps of (?P<steps_name>\S+)|reset steps of (?P<reset_name>\S+)'
    r'|promote (?P<promoted>\d+) requests to (?P<promoted_to>\S+))'
    r'|chore\(plans\): drop (?P<plan>\S+)'
    r'|chore\(archive\): archive (?P<requests>\d+) requests and (?P<plans>\d+) plans'
)
# The body lines of an archive: each item moved, and each README it wrote (relative to the data root).
ARCHIVED = re.compile(r'- (?P<spec>(?P<kind>request|plan):\S+) (?P<was>\S+) -> (?P<now>\S+)')
WRITTEN = re.compile(r'- (?P<path>\S+/README\.md) written')
# The body line of a transition that carries the request's file as the person edited it.
EDITED = '- the request file edited by hand, scanned for secrets first'
# The README an archive or a drop writes in a collection of the archive that has none.
README = 'README.md'
README_TEXT = """# {collection}

The requests and plans that left the work, each recorded in `index.json` with its history of moves. They move only
through the index program, never by hand.
"""
MOVED = re.compile(r'(?:would be )?moved: (?P<spec>\S+) (?P<was>\S+) -> (?P<now>\S+) \((?P<path>[^)]+)\)')


def archive_title(requests_count, plans_count):
    """The title of the transition commit of an archive."""
    return f'chore(archive): archive {requests_count} requests and {plans_count} plans'


def archive_finals(statuses):
    """{kind: the statuses an archive takes it from} as the profile names them: a request in its last released status
    (delivered when none is named after it) or dropped, a plan in promoted or dropped."""
    return {'request': {s for s in (statuses.merged[-1], statuses.dropped) if s},
            'plan': {s for s in (statuses.promoted, statuses.dropped) if s}}  # fmt: skip


def archive_moves(said, finals):
    """[(spec, from, to, path)] of the moved lines of index_py archive (said: its output, its lines "moved: <spec>
    <from> -> <to> (<path>)", or "would be moved: ..."). Raises common.Refused for an item of no kind an archive
    takes, or from a status the profile names no final status of its kind."""
    found = []
    for line in said.splitlines():
        match = MOVED.fullmatch(line.strip())
        if not match:
            continue
        spec, was = match.group('spec'), match.group('was')
        kind = spec.partition(':')[0]
        if kind not in finals:
            raise common.Refused(f'the index archives {spec}: an archive here moves only requests and plans')
        if was not in finals[kind]:
            raise common.Refused(f'the index archives {spec} from {was}, not a final status of the profile '
                                 f'({", ".join(sorted(finals[kind])) or "none"}): its archive rule and the profile '
                                 f'differ')  # fmt: skip
        found.append((spec, was, match.group('now'), match.group('path')))
    return found


def archive_operation(index_py, data, statuses, options=(), days=None, index_args=(), readme=None, told=None):
    """The operation of the transition commit of an archive: index_py archive [options] [--days <days>] on the data
    root, first with --dry-run (its items, so a rollback finds their files; none: nothing to move), then for real,
    each item from a final status of the profile (archive_finals); a README written in each collection of the archive
    that has none (readme: write_readmes' text); the title with the counts, the body listing each item (and each
    README), the shape with the status of each kind (--to <kind>=<status>) and each README (--new-file). told: a
    list that gets the lines the index program printed, for the caller to print. Raises common.Refused with the index
    program's message when it refuses."""
    finals = archive_finals(statuses)
    words = [*options, *(['--days', str(days)] if days is not None else [])]

    def run(*extra):
        """index archive, its output; common.Refused when it fails."""
        done = transition.index_run(index_py, data, *index_args, *extra, 'archive', *words)
        if done.returncode != 0:
            said = (done.stdout + done.stderr).strip().removeprefix('refused: ').removeprefix('error: ')
            raise common.Refused(f'index archive refused: {said}')
        return done.stdout

    def operation(move):
        """index --dry-run archive, then index archive; the READMEs."""
        planned = archive_moves(run('--dry-run'), finals)
        if not planned:
            move.nothing = True
            return
        move.items = [spec for spec, *_ in planned]
        said = run()
        moved = archive_moves(said, finals)
        if [m[:3] for m in moved] != [p[:3] for p in planned]:
            raise common.Refused('index archive moved other items than it said it would')
        if told is not None:
            told[:] = lines_said(said)
        written = write_readmes(data, {collection_of(path) for *_, path in moved} - {None}, readme)
        counts = {kind: sum(1 for spec, *_ in moved if spec.startswith(f'{kind}:')) for kind in ('request', 'plan')}
        move.title = archive_title(counts['request'], counts['plan'])
        lines = [f'- {spec} {was} -> {now}' for spec, was, now, _ in moved]
        lines += [f'- {path} written' for path in written]
        if days is not None:
            lines.append(f'- only the items older than {days} days in their status')
        move.body = '\n'.join(lines)
        targets = sorted({(spec.partition(':')[0], now) for spec, _, now, _ in moved})
        move.shape = [*move.items, *[w for kind, now in targets for w in ('--to', f'{kind}={now}')],
                      *[w for path in written for w in ('--new-file', path)]]  # fmt: skip

    return operation


def changed_fields(was, now):
    """The fields of an index entry that differ between was and now, sorted, but status, path and history (a move's)."""
    return sorted(k for k in set(was) | set(now) if was.get(k) != now.get(k) and k not in ('status', 'path', 'history'))


def pending_shape(title, statuses, item_at, parent, sha, body=''):
    """The arguments of index_py shape for a commit whose title names a transition commit of a request, as that
    transition makes it, or None for a title of no transition. item_at(commit, spec): the item of the index at that
    commit (None when it has none); body: the commit's body. The shapes: start --to <doing>, put back --to <to do>, drop
    (of a request, or "chore(plans): drop <name>" of a plan) --to <dropped> --set reason --set by (both optional: a drop
    with no reason or substitute matches too; with a body line "- substitute: <name>", --references <name> too, the
    references it moved, and --new-file for each README its body names), repair --to <doing> --repair, start over
    --edited, add --add (no item at the parent) or
    --edited with --set for each field changed, merged [--to <delivered> unless it was there] --set repos (with the
    body line EDITED, --edited too), a step record
    ("step <id> of <name>") and a reset of steps ("reset steps of <name>") --set steps, the steps set ("steps of
    <name>", its commit with the request's file when that was edited) --set steps --edited; a release ("promote <n>
    requests to <status>"), the requests its body lists, as many as its title counts, all to that status (else None),
    --to <status>; an archive, the items its body lists, as many of each kind as its title counts (else None), --to
    <kind>=<status> of each and --new-file for each README its body names."""
    found = TITLES.fullmatch(title)
    if not found:
        return None
    if found.group('requests') is not None:
        return archived_shape(found, body)
    if found.group('promoted') is not None:
        return released_shape(found, body)
    by = next((m.group('by') for m in (SUBSTITUTE.fullmatch(line.strip()) for line in body.splitlines()) if m), '')
    edited = ['--edited'] if EDITED in [line.strip() for line in body.splitlines()] else []
    if found.group('plan'):
        spec = f'plan:{found.group("plan")}'
        return drop_shape(spec, statuses.dropped, by, readmes_of(body)) if statuses.dropped else None
    stepped = found.group('step_name') or found.group('steps_name') or found.group('reset_name')
    if stepped:
        return [f'request:{stepped}', '--set', 'steps', *(['--edited'] if found.group('steps_name') else [])]
    if found.group('merged'):
        spec = f'request:{found.group("merged_name")}'
        was = item_at(parent, spec)
        moved = [] if was and was.get('status') == statuses.delivered else ['--to', statuses.delivered]
        return [spec, *moved, '--set', 'repos', *edited]
    kind, spec = found.group('kind'), f'request:{found.group("name")}'
    targets = {'start': statuses.doing, 'put back': statuses.to_do}
    if kind == 'drop':
        return drop_shape(spec, statuses.dropped, by, readmes_of(body)) if statuses.dropped else None
    if kind == 'repair':
        return repair_shape(spec, statuses.doing)
    if kind in targets:
        return [spec, '--to', targets[kind]] if targets[kind] else None
    if kind == 'start over':
        return [spec, '--edited']
    was = item_at(parent, spec)
    if was is None:
        return [spec, '--add']
    now = item_at(sha, spec) or {}
    return [spec, '--edited', *[word for field in changed_fields(was, now) for word in ('--set', field)]]


def readmes_of(body):
    """The READMEs the body of a commit says it wrote, relative to the data root."""
    return [m.group('path') for m in (WRITTEN.fullmatch(line.strip()) for line in body.splitlines()) if m]


def archived_shape(found, body):
    """The shape of an archive commit from its title (found: its match of TITLES) and its body, or None when the body
    lists no item, or not as many of each kind as the title counts."""
    moves = [m for m in (ARCHIVED.fullmatch(line.strip()) for line in body.splitlines()) if m]
    counts = {kind: sum(1 for m in moves if m.group('kind') == kind) for kind in ('request', 'plan')}
    if not moves or (counts['request'], counts['plan']) != (int(found.group('requests')), int(found.group('plans'))):
        return None
    targets = sorted({(m.group('kind'), m.group('now')) for m in moves})
    return [*[m.group('spec') for m in moves], *[w for kind, now in targets for w in ('--to', f'{kind}={now}')],
            *[w for path in readmes_of(body) for w in ('--new-file', path)]]  # fmt: skip


def released_shape(found, body):
    """The shape of a release commit from its title (found: its match of TITLES) and its body, or None when the body
    lists no request, not as many as the title counts, or one moved to another status than the title's."""
    moves = [m for m in (ARCHIVED.fullmatch(line.strip()) for line in body.splitlines()) if m]
    status = found.group('promoted_to')
    if (not moves or len(moves) != int(found.group('promoted'))
            or any(m.group('kind') != 'request' or m.group('now') != status for m in moves)):  # fmt: skip
        return None
    return [*[m.group('spec') for m in moves], '--to', status]


# A release: the moves of the requests a publication reached (index_py reached <status> --at ... --left --json, the
# requests of the status before <status> whose recorded commits every repository named holds), each with the reason of
# those left.


def release_title(count, status):
    """The title of the transition commit of a release."""
    return f'chore(requests): promote {count} requests to {status}'


def reached(index_py, data, status, at, index_args=(), rev=None):
    """([request:<name> reached], [(request:<name> left, why it stays)]) of index_py reached <status> --at <at> --left
    --json on the data root (rev: --in <rev>, the index as that commit holds it), requests only, each sorted. Raises
    common.Usage when the index program says the call is wrong (exit 2), common.Refused when it fails otherwise."""
    extra = ['--in', rev] if rev else []
    done = transition.index_run(index_py, data, *index_args, 'reached', status, '--at', at, '--left', '--json', *extra)
    said = (done.stdout + done.stderr).strip()
    for prefix in ('error: ', 'refused: '):
        said = said.removeprefix(prefix)
    if done.returncode == 2:
        raise common.Usage(f'index reached: {said}')
    if done.returncode != 0:
        raise common.Refused(f'index reached refused: {said}')
    try:
        found = json.loads(done.stdout)
        items = [common_spec(item) for item in found['items']]
        left = [(entry['item'], entry['why']) for entry in found.get('left') or []]
    except (ValueError, KeyError, TypeError) as error:
        raise common.Refused(f'index reached gave no items and left: {error}') from error
    return (sorted(spec for spec in items if spec.startswith('request:')),
            sorted((spec, why) for spec, why in left if spec.startswith('request:')))  # fmt: skip


def common_spec(item):
    """<kind>:<name> of an item of the index."""
    return f'{item["kind"]}:{item["name"]}'


def release_moves(index_py, data, specs, status, index_args=()):
    """Moves each request of specs to status (index_py move), in order; returns [(spec, from, its path before, its path
    after)], the paths as the index records them. Raises common.Refused with the index program's message, the moves
    made before it named."""
    moved = []
    for spec in specs:
        code, item, said = show(index_py, data, spec, index_args)
        if code != 0:
            raise common.Refused(f'{spec}: {said}')
        done = transition.index_run(index_py, data, *index_args, 'move', spec, status)
        if done.returncode != 0:
            said = (done.stdout + done.stderr).strip().removeprefix('refused: ').removeprefix('error: ')
            raise common.Refused(f'index move {spec} {status} refused: {said}')
        _, now, _ = show(index_py, data, spec, index_args)
        moved.append((spec, item.get('status'), item.get('path', ''), (now or {}).get('path', '')))
    return moved


def release_operation(index_py, data, status, at, told, index_args=(), read=None):
    """The operation of the transition commit of a release: the requests index_py reached gives on the data root
    moved to status, one body line "- request:<name> <from> -> <status>" each, the title with their count, the shape
    those items --to status; none reached: nothing to move. told: a dict the operation fills, "left" with [(spec,
    why)] of the requests that stay and "moved" with [(spec, from)]. read: the data root in its repository, where
    reached reads the index as the commit move.base holds it (reached --in), when data is a copy of it outside any
    work tree (transition.commit_from_head); None: reached reads data as it is. Raises common.Refused with the index
    program's message when it refuses."""

    def operation(move):
        """index reached --left, then index move of each."""
        if read:
            specs, left = reached(index_py, read, status, at, index_args, rev=move.base)
        else:
            specs, left = reached(index_py, data, status, at, index_args)
        told['left'], told['moved'] = left, []
        if not specs:
            move.nothing = True
            return
        move.items = list(specs)
        moved = release_moves(index_py, data, specs, status, index_args)
        told['moved'] = [(spec, was) for spec, was, _, _ in moved]
        move.title = release_title(len(moved), status)
        move.body = '\n'.join(f'- {spec} {was} -> {status}' for spec, was, _, _ in moved)
        move.shape = [*specs, '--to', status]

    return operation


def stage_release(path, data_rel, index_py, status, at, index_args=()):
    """Stages in the repository checkout at path (a release path, where a version commit is made) the moves of the
    requests index_py reached gives on its data root <path>/<data_rel> to status: each moved by index_py move, then
    only their files (before and after) and the index.json of their collections staged (git add), nothing else written
    or staged. Returns ([(spec, from)] moved, [(spec, why)] left); none reached: nothing written. Raises common.Refused
    when the data root holds changes not committed (nothing written), or when a move or the staging fails (what it
    wrote put back)."""
    data = os.path.join(path, data_rel) if data_rel != '.' else path
    where = transition.prefix_of(data_rel) or '.'
    dirty = common.out(path, 'status', '--porcelain', '--untracked-files=all', '--', where, check=False)
    if dirty:
        raise common.Refused(f'the data root of {path} has changes not committed ({"; ".join(dirty.splitlines())}): '
                             f'commit or put them away first; nothing was staged')  # fmt: skip
    specs, left = reached(index_py, data, status, at, index_args)
    if not specs:
        return [], left
    paths = set()

    def undo():
        """Puts the data root back as HEAD holds it: what this run wrote and staged, nothing else (it was clean)."""
        common.git(path, 'reset', '-q', '--', where, check=False)
        common.git(path, 'checkout', '-q', 'HEAD', '--', where, check=False)
        listed = common.out(path, 'ls-files', '--others', '--exclude-standard', '-z', '--', where, check=False)
        for rel in [p for p in listed.split('\0') if p]:
            full = os.path.join(path, rel)
            if os.path.isfile(full) or os.path.islink(full):
                os.remove(full)
                try:
                    os.removedirs(os.path.dirname(full))
                except OSError:
                    pass

    try:
        moved = release_moves(index_py, data, specs, status, index_args)
        for _, _, before, after in moved:
            for item_path in (before, after):
                parts = [part for part in str(item_path).split('/') if part]
                paths.add(in_repo(data_rel, item_path))
                if len(parts) > 2:
                    paths.add(f'{transition.prefix_of(data_rel)}{parts[1]}/index.json')
        common.git(path, 'add', '-A', '--', *sorted(paths))
    except common.Refused:
        undo()
        raise
    return [(spec, was) for spec, was, _, _ in moved], left
