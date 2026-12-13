"""The moves of the requests and plans of a data root that sits inside the repository the work branches are cloned
from: the checks a transition commit reads on a copy of the remote's data root, the operations it runs, and the record
of a merge made in the work branch itself.

When the data root is a folder of the work repository (one repository, its branches the shared base and the work
branches), its index moves on the shared branch only by a transition commit that sits right on what the remote holds
(transition.commit with on='remote'): each check below reads the index of that remote copy, never the local one. The
record of a merge (merged_in_branch) is a commit of the work branch path, made before the merge, so the base gets the
move with the work it records.

Everything comes as a parameter: the index program's path (index_py) and its global options, the data root (or its
copy), the repository, the names; nothing here names a folder. Beyond what transition.py says of it, the index program
answers eligible <kind>:<name> (exit 0 eligible, 3 held only by the person's decision with a line
"ask: request:<name>: <reasons>", 1 refused), move <kind>:<name> <status> [--start-anyway] (printing
"accepted: <reasons>" for a start by the person's decision) and set <kind>:<name> <field>=<value>. Its requests are
<data root>/requests/<status>/<name>.md, recorded in <data root>/requests/index.json.
"""

import json
import os

from . import common, transition

MERGEABLE = ('to-do', 'doing', 'dev')
# index_py eligible's exit when only the person's decision holds a start (its order or its concurrency), and its line.
ASK = 3
ANYWAY = '--start-anyway'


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
    its
    "error: " or "refused: " prefix)."""
    done = transition.index_run(index_py, data, *index_args, 'show', spec, '--json')
    said = (done.stdout + done.stderr).strip()
    if done.returncode != 0:
        for prefix in ('error: ', 'refused: '):
            said = said.removeprefix(prefix)
        return done.returncode, None, said
    try:
        return 0, json.loads(done.stdout)['item'], ''
    except (ValueError, KeyError, TypeError):
        return 1, None, f'index show {spec} gave no item'


def not_on_remote(repo, data_rel, name, where):
    """Why request:<name> is not in the index of <where> (the remote branch), with how to take it there, read from the
    repository's own state of its file."""
    rel = f'{transition.prefix_of(data_rel)}requests/to-do/{name}.md'
    dirty = os.path.exists(os.path.join(repo, rel)) and common.out(
        repo, 'status', '--porcelain', '--', rel, check=False
    )
    if dirty:
        return (f'request:{name} is not on {where}, and {rel} is not committed: a request starts only from {where}. '
                f'Commit it on the branch that wrote it, take that branch into the base through the merge, then run '
                f'start again')  # fmt: skip
    if common.git(repo, 'cat-file', '-e', f'HEAD:{rel}', check=False).returncode == 0:
        return (f'request:{name} is not on {where}: committed here only; a request starts only from {where}. Take its '
                f'commit there through the merge, then run start again')  # fmt: skip
    return (
        f'request:{name} is not in the index of {where}: a request starts only from there. Written in a work '
        f'branch: commit it there and take that branch into the base through the merge, then run start again'
    )


def start_problems(
    index_py, copy, name, *, repo, data_rel, where, run_command, index_args=(), say=None, anyway=False,
    person='person', hint='start',
):  # fmt: skip
    """The checks of a start on the copy of the remote's data root: request:<name> in to-do and eligible (index_py
    eligible). A suggested predecessor out of order is a warning: line given to say, never a problem. One held only
    by the person's decision (eligible exit 3: its order or its concurrency) is a problem naming the reasons, unless
    anyway (--start-anyway: the person decided); a refusal of eligible (exit 1) always is one."""
    code, item, said = show(index_py, copy, f'request:{name}', index_args)
    if code == 2:
        return [not_on_remote(repo, data_rel, name, where)]
    if code != 0:
        return [f'the index of {where} cannot be read: {said}']
    status = item.get('status')
    if status == 'doing':
        return [f'request:{name} is in doing on {where} already: the request is in progress ({run_command} {name} '
                f'resumes it or starts over)']  # fmt: skip
    if status in ('dev', 'qa', 'main'):
        return [f'request:{name} is in {status} on {where}: it was merged and does not run again']
    if status != 'to-do':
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


def put_back_problems(index_py, copy, name, *, where, index_args=()):
    """The checks of a put back on the copy of the remote's data root: request:<name> in doing."""
    code, item, said = show(index_py, copy, f'request:{name}', index_args)
    if code != 0:
        return [f'request:{name} cannot be put back: {said}']
    if item.get('status') != 'doing':
        return [f'request:{name} is in {item.get("status")} on {where}, not doing: nothing to put back']
    return []


def drop_problems(index_py, copy, spec, *, where, close_hint, archive_command, index_args=()):
    """The checks of a drop on the copy of the remote's data root: <spec> a request in to-do or a plan in planning.
    close_hint: the command that discards a work; archive_command: the one that archives a promoted plan."""
    code, item, said = show(index_py, copy, spec, index_args)
    if code != 0:
        return [f'{spec} cannot be dropped: {said} (the index of {where})']
    kind, name, status = item.get('kind'), item.get('name'), item.get('status')
    if (kind, status) in (('request', 'to-do'), ('plan', 'planning')):
        return []
    if kind == 'request' and status == 'doing':
        return [f'request:{name} is in doing: only a request in to-do drops; a drop never deletes the work of a '
                f'session: close its work first ({close_hint} <work> --discard), then drop']  # fmt: skip
    if kind == 'request' and status in ('dev', 'qa', 'main'):
        return [f'request:{name} is in {status}: its code already entered {status}']
    if kind == 'plan' and status == 'promoted':
        return [f'plan:{name} is promoted (its request carries it): it goes to the archive by {archive_command}']
    return [f'{kind}:{name} is {status}, in the archive already']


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


def merged_in_branch(path, data_rel, index_py, name, repo, base, *, index_args=(), agent_marker=False):
    """Records the merge of the work branch at path into base, in the work branch itself, before the merge: request
    <name> of the data root <path>/<data_rel> moves to dev (unless there) with repos <repo> at HEAD, in one commit
    "chore(requests): merged <name> into <base>", checked by index_py shape (that move and its file alone) on a
    probe before it is made. index_py: the index program of that path (the code the merge judges). Returns
    {'already': True, 'sha'} when it is recorded already, else {'already': False, 'commit', 'sha', 'to', 'output'}
    (output: what the commit and its hooks printed). Raises common.Refused with nothing changed (what it wrote put
    back), but for a commit git refused after the check (the move then stays written and staged, said)."""
    data = os.path.join(path, data_rel) if data_rel != '.' else path
    after = 'nothing was changed'
    if not os.path.isfile(os.path.join(data, 'requests', 'index.json')):
        raise common.Refused(f'{path} has no index of requests/ (requests/index.json): nothing to move; {after}')
    code, item, said = show(index_py, data, f'request:{name}', index_args)
    if code != 0:
        raise common.Refused(f'request:{name}: {said}; {after}')
    status, source = item.get('status'), in_repo(data_rel, item.get('path', ''))
    if status not in MERGEABLE:
        raise common.Refused(f'refused: request:{name} is {status}: merged records a request in to-do, doing or dev; '
                             f'{after}')  # fmt: skip
    target = f'{os.path.dirname(os.path.dirname(source))}/dev/{name}.md'.lstrip('/')
    if not os.path.isfile(os.path.join(path, source)):
        raise common.Refused(f'{source} not found (the index check); {after}')
    porcelain = common.git(path, 'status', '--porcelain', '--untracked-files=all').stdout
    dirty = [line for line in porcelain.splitlines() if line.strip() and line[3:] != source]
    if dirty:
        raise common.Refused(f'refused: the work branch has changes not committed besides {source} '
                             f'({";".join(dirty)}): commit them, or put them away, first; {after}')  # fmt: skip
    if common.git(path, 'ls-files', '--error-unmatch', '--', source, check=False).returncode != 0:
        raise common.Refused(f'{source} is not committed: a request is recorded first (the index add, committed '
                             f'with its file); {after}')  # fmt: skip
    sha = common.rev(path, 'HEAD')
    title = f'chore(requests): merged {name} into {base}'
    if (status == 'dev' and common.out(path, 'log', '-1', '--format=%s', 'HEAD') == title
            and recorded_sha(item, repo) == (common.rev(path, 'HEAD^') or '')
            and not common.out(path, 'status', '--porcelain', '--', source)):  # fmt: skip
        return {'already': True, 'sha': common.rev(path, 'HEAD^')}
    index_file = os.path.normpath(os.path.join(data_rel, 'requests', 'index.json')).replace(os.sep, '/')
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

    if status != 'dev':
        done = transition.index_run(index_py, data, *index_args, 'move', f'request:{name}', 'dev')
        if done.returncode != 0:
            said = (done.stdout + done.stderr).strip().removeprefix('refused: ')
            raise common.Refused(f'index move request:{name} dev refused: {said}; {after}')
    done = transition.index_run(index_py, data, *index_args, 'set', f'request:{name}',
                                f'repos={repos_with(item, repo, sha)}')  # fmt: skip
    if done.returncode != 0:
        undo()
        said = (done.stdout + done.stderr).strip().removeprefix('refused: ')
        raise common.Refused(f'index set request:{name} repos= refused: {said}; {after}')
    try:
        common.git(path, 'add', '-A', '--', *paths)
        tree = common.out(path, 'write-tree')
    except common.Refused as error:
        undo()
        raise common.Refused(f'{error}; {after}') from error
    if tree == common.out(path, 'rev-parse', 'HEAD^{tree}'):
        return {'already': True, 'sha': sha}
    message = f'{title}\n\n- {repo} at {sha[:12]}, the commit the merge judges with this one on top'
    held = common.out(path, 'rev-parse', '-q', '--verify', f'HEAD:{target}', check=False)
    was = common.out(path, 'rev-parse', '-q', '--verify', f'HEAD:{source}', check=False)
    staged = common.out(path, 'rev-parse', '-q', '--verify', f':{target}', check=False)
    if staged not in (held, was):
        message += '\n- the request file edited for the merge'
    if agent_marker:
        message += f'\n\n{transition.MARKER}'
    shape = [f'request:{name}'] + ([] if status == 'dev' else ['--to', 'dev']) + ['--set', 'repos', '--edited']
    probe = common.git(path, 'commit-tree', tree, '-p', 'HEAD', stdin=message + '\n', check=False)
    checked = (transition.index_run(index_py, data, *index_args, 'shape', probe.stdout.strip(), *shape)
               if probe.returncode == 0 else None)  # fmt: skip
    if checked is None or checked.returncode != 0:
        undo()
        said = (checked.stdout + checked.stderr).strip() if checked is not None else probe.stderr.strip()
        raise common.Refused(f'{said}\nthe commit of request:{name} into dev is not that move alone (above): nothing '
                             f'was committed or pushed; the move written was put back')  # fmt: skip
    done = common.git(path, 'commit', '-q', '-m', message, check=False)
    output = (done.stdout + done.stderr).strip()
    if done.returncode != 0:
        raise common.Refused(f'{output}\nthe commit of request:{name} into dev failed (above): the move is written and '
                             f'staged, not committed')  # fmt: skip
    return {'already': False, 'commit': common.rev(path, 'HEAD'), 'sha': sha, 'to': target, 'output': output}
