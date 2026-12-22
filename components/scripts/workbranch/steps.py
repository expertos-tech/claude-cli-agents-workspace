"""The life of the steps of a request with several steps, in the paths of a work: what a step start checks, the merge
of the base into a path when it has something new, the record of a step in the work branch itself, and the range a
review of a step covers.

A request item may hold "steps": an ordered list of objects, each with an "id", a "status" and, once started or done,
"base" and "sha" (lists of {"name": <path name>, "sha": <commit>}). The statuses of a step (to do, doing, done) and the
words of the messages come from the caller (Words, built from its profile), never from this code. Everything comes as
a parameter: the paths, the remote, the base, the index program and its global options, the data root and its
collection of requests; nothing here names a folder, a branch or a status.

The index program (index_py) answers, beyond what transition.py and requests.py say of it: set <kind>:<name> --step
<id> <field>=<value>... (the fields of one step; an unknown step: exit 2) and shape <commit> <kind>:<name> --set steps
(the commit changed the steps of that item alone).

Three commands of the index program change the steps of a request: set request:<name> --step <id> <field>=<value>...,
set request:<name> steps=<json> and steps-reset request:<name>.... change_of reads one from its words, and
change_operation runs it as the operation of a transition commit (a data root in a repository of its own). That commit
and the record of a step (step_operation) are made from what HEAD holds (transition.commit_from_head).
"""

import dataclasses
import json
import os

from . import common, life, push, record, requests, transition

# The exit code of a conflict to resolve: the merge of the base stopped in a path.
EXIT_CONFLICT = 3


@dataclasses.dataclass(frozen=True)
class Words:
    """What the caller's profile gives the steps: the statuses of a step (to_do, doing, done), the word of a step in
    its messages (unit: "wave", "stage"...), the command that merges a work (merge), and the branch types that run
    with no steps (stepless: a promotion, a fix)."""

    to_do: str
    doing: str
    done: str
    unit: str
    merge: str
    stepless: tuple = ()

    @classmethod
    def of(cls, data):
        """Words from the profile's steps ({"statuses": [<to do>, <doing>, <done>], "unit", "merge", "stepless"});
        raises common.Usage for a field missing, unknown or not a name."""
        known = ('statuses', 'unit', 'merge', 'stepless')
        if not isinstance(data, dict) or set(data) - set(known) or not {'statuses', 'unit', 'merge'} <= set(data):
            raise common.Usage('the profile steps is {"statuses": ["<to do>", "<doing>", "<done>"], "unit": "<word>", '
                               '"merge": "<the command that merges>", "stepless": ["<branch type>"...]} (stepless '
                               'optional)')  # fmt: skip
        statuses = data['statuses']
        if (not isinstance(statuses, list) or len(statuses) != 3 or len(set(statuses)) != 3
                or not all(isinstance(s, str) and s for s in statuses)):  # fmt: skip
            raise common.Usage('the profile steps statuses is a list of three names: to do, doing, done')
        for key in ('unit', 'merge'):
            if not isinstance(data[key], str) or not data[key].strip():
                raise common.Usage(f'the profile steps {key} is a non-empty string')
        stepless = data.get('stepless') or []
        if not isinstance(stepless, list) or not all(isinstance(t, str) and t for t in stepless):
            raise common.Usage('the profile steps stepless is a list of branch types')
        return cls(*statuses, unit=data['unit'], merge=data['merge'], stepless=tuple(stepless))


def steps_of(item):
    """The steps of an item, a list of objects with an id ([] when it has none); common.Refused when malformed."""
    found = item.get('steps') or []
    if not isinstance(found, list) or not all(isinstance(s, dict) and isinstance(s.get('id'), str) for s in found):
        raise common.Refused(f'request:{item.get("name")}: its steps are not a list of objects with an id')
    return found


def multi(item):
    """Whether the item runs in several steps (more than one)."""
    return len(steps_of(item)) > 1


def doing(item, words):
    """The step of the item in doing, or None."""
    return next((s for s in steps_of(item) if s.get('status') == words.doing), None)


def next_step(item, words):
    """The first step of the item not done, or None when every step is done."""
    return next((s for s in steps_of(item) if s.get('status') != words.done), None)


def last_done(item, words, name):
    """(the step done last that records a sha for the path name, that sha), or (None, None)."""
    for step in reversed(steps_of(item)):
        if step.get('status') != words.done:
            continue
        sha = sha_for(step.get('sha'), name)
        if sha:
            return step, sha
    return None, None


def sha_for(pairs, name):
    """The sha a list of {"name", "sha"} gives the path name, or None."""
    for pair in pairs if isinstance(pairs, list) else []:
        if isinstance(pair, dict) and pair.get('name') == name and isinstance(pair.get('sha'), str):
            return pair['sha']
    return None


def pairs(found):
    """The JSON value of a list of (path name, sha), sorted by name, compact."""
    return json.dumps([{'name': n, 'sha': s} for n, s in sorted(found)], separators=(',', ':'))


def body(fields):
    """The body of a step record: one "- <field>=<value>" line per field, in order."""
    return '\n'.join(f'- {key}={value}' for key, value in fields)


def unsettled(path):
    """Why a path may not start or end a step whatever its remote has, one reason each: HEAD not on its work branch,
    changes not committed."""
    problems = []
    branch = record.branch_of(path)
    if common.out(path, 'symbolic-ref', '-q', '--short', 'HEAD', check=False) != branch:
        problems.append(f'HEAD is not on {branch}: git switch {branch} first')
    dirty = [line for line in common.out(path, 'status', '--porcelain', check=False).splitlines() if line.strip()]
    if dirty:
        problems.append(f'{len(dirty)} file(s) not committed: commit them first')
    return problems


def path_problems(path, remote, git_flow, words):
    """Why a path may not start a step, one reason each: a branch of a stepless type, unsettled, commits not on the
    remote (as of its last fetch)."""
    problems = []
    branch = record.branch_of(path)
    kind = push.flow_type(git_flow, branch)
    if kind in words.stepless:
        problems.append(f'{branch} is a {kind} branch: it runs with no {words.unit}s')
    problems += unsettled(path)
    off = life.off_remote(path, remote)
    if off:
        problems.append(f'{len(off)} commit(s) not on {remote}: push them first')
    return problems


def merge_base(path, remote, *, dry_run=False):
    """Brings <remote>/<base> into the path's branch when it has something new (a merge --no-ff, never a rebase), as
    the path last fetched it (the caller fetches). dry_run: nothing merged, says what it would do. Returns (state,
    line, files): state 'merged', 'up to date', 'would merge' or 'conflict' (the merge left in the path for the person
    to resolve, files the paths in conflict; none when a hook refused its commit)."""
    rec = record.read(path)
    branch, base = rec['branch'], rec['base']
    if not base:
        raise common.Refused(f'{path}: {branch} records no base: nothing to bring into it')
    tracking = f'refs/remotes/{remote}/{base}'
    tip = common.rev(path, tracking)
    if tip is None:
        raise common.Refused(f'{path}: {remote} has no {base}')
    if common.is_ancestor(path, tip, 'HEAD'):
        return 'up to date', f'up to date: {path}: {base} has nothing new', []
    if dry_run:
        return 'would merge', f'dry-run: would merge: {path}: {remote}/{base} into {branch}', []
    message = f'Merge {remote}/{base} into {branch}'
    done = common.git(path, 'merge', '-q', '--no-ff', '--no-edit', '-m', message, tracking, check=False)
    if done.returncode != 0:
        files = common.out(path, 'diff', '--name-only', '--diff-filter=U', check=False).split()
        if not files and common.rev(path, 'MERGE_HEAD'):
            why = ' '.join((done.stderr or done.stdout).split())
            return 'conflict', f'conflict: {path}: in no file; the merge is made and its commit was refused: {why}', []
        if not files:
            raise common.Refused(f'{path}: the merge of {remote}/{base} failed: '
                                 f'{(done.stderr or done.stdout).strip()}')  # fmt: skip
        return 'conflict', f'conflict: {path}: {", ".join(sorted(files))}', sorted(files)
    sha = common.rev(path, 'HEAD')
    return 'merged', f'merged: {path}: {remote}/{base} into {branch} ({sha[:12]})', []


def set_step(index_py, data, spec, step_id, fields, index_args=()):
    """index set <spec> --step <id> <field>=<value>... on the data root; common.Refused with its message."""
    words = [f'{key}={value}' for key, value in fields]
    done = transition.index_run(index_py, data, *index_args, 'set', spec, '--step', step_id, *words)
    if done.returncode != 0:
        said = (done.stdout + done.stderr).strip().removeprefix('refused: ').removeprefix('error: ')
        raise common.Refused(f'index set {spec} --step {step_id} refused: {said}')


def step_operation(index_py, data, spec, step_id, fields, index_args=()):
    """The operation of a transition commit that records a step (a data root in a repository of its own): index set
    --step, its shape the steps of that item alone."""

    def operation(move):
        """index set <spec> --step <id> <fields>."""
        move.items = [spec]
        set_step(index_py, data, spec, step_id, fields, index_args)
        move.shape = [spec, '--set', 'steps']

    return operation


def reset_operation(index_py, data, spec, keep, index_args=()):
    """The operation of a transition commit that puts back the steps done a new branch lacks (index steps-reset
    --keep <the others>)."""

    def operation(move):
        """index steps-reset <spec> [--keep <id>...]."""
        move.items = [spec]
        extra = ['--keep', *keep] if keep else []
        done = transition.index_run(index_py, data, *index_args, 'steps-reset', spec, *extra)
        if done.returncode != 0:
            said = (done.stdout + done.stderr).strip().removeprefix('refused: ').removeprefix('error: ')
            raise common.Refused(f'index steps-reset {spec} refused: {said}')
        move.shape = [spec, '--set', 'steps']

    return operation


@dataclasses.dataclass(frozen=True)
class Change:
    """A command of the index program that changes the steps of a request: the command with the item written
    request:<name> (words), that item (spec), the title and body of its commit, and whether it sets the whole list
    (whole: set steps=<json>), which the headings of the request's file give too: the file goes with it."""

    words: tuple
    spec: str
    title: str
    body: str = ''
    whole: bool = False


def change_of(words):
    """The Change a command of the index program makes (words: the command and its arguments), or None for any other
    command: set request:<name> --step <id> <field>=<value>..., set request:<name> steps=<json> (that field alone) and
    steps-reset request:<name> [--keep <id>...]. The request in any form of requests.item_form, a bare <name> too."""
    command, rest = words[0], words[2:]
    try:
        _, name = requests.item_form(words[1] if len(words) > 1 else '')
    except common.Usage:
        return None
    spec = f'request:{name}'
    given = (command, spec, *rest)
    if command == 'steps-reset':
        return Change(given, spec, f'chore(requests): reset steps of {name}')
    if command == 'set' and rest[:1] == ['--step'] and len(rest) > 2:
        fields = [(key, value) for key, _, value in (word.partition('=') for word in rest[2:])]
        return Change(given, spec, f'chore(requests): step {rest[1]} of {name}', body(fields))
    if command == 'set' and len(rest) == 1 and rest[0].startswith('steps='):
        return Change(given, spec, f'chore(requests): steps of {name}', whole=True)
    return None


def change_operation(index_py, data, spec, words, told, index_args=()):
    """The operation of the transition commit of a Change: the index program run with words, its shape the steps of that
    item alone. told: a dict the operation fills, "done" the CompletedProcess of that run and "held" whether the index
    of data held the item before it. Raises common.Refused with the index program's message when it refuses."""

    def operation(move):
        """Runs the command."""
        move.items = [spec]
        told['held'] = transition.item_in(index_py, data, spec, index_args) is not None
        done = told['done'] = transition.index_run(index_py, data, *index_args, *words)
        if done.returncode != 0:
            raise common.Refused((done.stdout + done.stderr).strip() or f'exit {done.returncode}')
        move.shape = [spec, '--set', 'steps']

    return operation


def record_in_branch(path, data_rel, index_py, spec, step_id, fields, title, *, index_args=(), agent_marker=False):
    """Records a step in the work branch at path, whose data root is <path>/<data_rel>: index set --step, then one
    commit of what it wrote under the data root alone, checked first by index_py shape (the steps of that item alone)
    on a probe. Returns the sha of the commit. Raises common.Refused with what it wrote put back."""
    data = os.path.join(path, data_rel) if data_rel != '.' else path
    prefix = transition.prefix_of(data_rel)
    before = transition.status_map(path)
    set_step(index_py, data, spec, step_id, fields, index_args)
    now = transition.status_map(path)
    wrote = sorted(p for p in set(now) | set(before) if transition.under(p, data_rel) and now.get(p) !=
                   before.get(p))  # fmt: skip

    def undo():
        """Puts the files it wrote back as HEAD holds them."""
        for rel in wrote:
            transition.restore(path, 'HEAD', rel)

    if not wrote:
        raise common.Refused(f'index set {spec} --step {step_id} wrote nothing under {prefix or "the data root"}')
    message = f'{title}\n\n{body(fields)}' + (f'\n\n{transition.MARKER}' if agent_marker else '')
    try:
        common.git(path, 'add', '-A', '--', *wrote)
        tree = common.out(path, 'write-tree')
    except common.Refused as error:
        undo()
        raise common.Refused(f'{error}: nothing was recorded') from error
    probe = common.git(path, 'commit-tree', tree, '-p', 'HEAD', stdin=message + '\n', check=False)
    checked = (transition.index_run(index_py, data, *index_args, 'shape', probe.stdout.strip(), spec, '--set', 'steps')
               if probe.returncode == 0 else None)  # fmt: skip
    if checked is None or checked.returncode != 0:
        undo()
        said = (checked.stdout + checked.stderr).strip() if checked is not None else probe.stderr.strip()
        raise common.Refused(f'{said}\nthe record of {spec} {step_id} is not that step alone (above): nothing was '
                             f'recorded')  # fmt: skip
    done = common.git(path, 'commit', '-q', '-m', message, '--', *wrote, check=False)
    if done.returncode != 0:
        undo()
        raise common.Refused(f'{(done.stdout + done.stderr).strip()}\nthe commit of {title} failed (above): nothing '
                             f'was recorded')  # fmt: skip
    return common.rev(path, 'HEAD')


def is_request_record(path, sha, data_rel, collection, name):
    """Whether the commit changes only the request's index and file: <data root>/<collection>/index.json and
    <data root>/<collection>/<status>/<name>.md (a step record, a merge record)."""
    head = f'{transition.prefix_of(data_rel)}{collection}/'
    names = common.out(path, 'diff-tree', '-r', '--no-commit-id', '--name-only', '--no-renames', '-z', f'{sha}^',
                       sha, check=False)  # fmt: skip
    changed = [p for p in names.split('\0') if p]
    if not changed:
        return False
    for rel in changed:
        rest = rel[len(head) :] if rel.startswith(head) else None
        if rest is None:
            return False
        parts = rest.split('/')
        if rest != 'index.json' and not (len(parts) == 2 and parts[1] == f'{name}.md'):
            return False
    return True


def commit_range(path, start, *, record_of=None):
    """The commits of the path from start (excluded) to HEAD, oldest first, each {"sha", "title", "as", "why"}: "as"
    review, resolution (a merge with a change of its own) or skip (a merge with nothing of its own, or a commit
    record_of(sha) says is a record of the request)."""
    listed = common.out(path, 'rev-list', '--reverse', '--topo-order', '--parents', f'{start}..HEAD')
    found = []
    for line in listed.splitlines():
        sha, *parents = line.split()
        title = common.out(path, 'log', '-1', '--format=%s', sha)
        entry = {'sha': sha, 'title': title, 'as': 'review', 'why': ''}
        if len(parents) > 1:
            own = common.out(path, 'diff-tree', '--cc', '--name-only', '--format=', sha, check=False)
            if own:
                entry['as'] = 'resolution'
            else:
                entry.update({'as': 'skip', 'why': 'a merge with nothing of its own'})
        elif record_of is not None and record_of(sha):
            entry.update({'as': 'skip', 'why': 'a step record: only the index and file of the request'})
        found.append(entry)
    return found


def summary(commits):
    """The summary line of a range."""
    count = {kind: sum(1 for c in commits if c['as'] == kind) for kind in ('review', 'resolution', 'skip')}
    return f'summary: {count["review"]} to review, {count["resolution"]} resolutions, {count["skip"]} skipped'


def lines_of(commits):
    """The lines of a range: "review: <sha> <title>", "resolution: <sha> <title>", "skip: <sha> <title> (<why>)"."""
    return [f'{c["as"]}: {c["sha"][:12]} {c["title"]}' + (f' ({c["why"]})' if c['why'] else '') for c in commits]
