"""The checks of a move of a request, each read on a copy of the remote's data root (the checks a transition commit
reads, transition.commit), and the answers of the index program they read (show, steps_left; eligible in
start_problems): a start, with the in-progress view (start_problems, in_progress_refusal), a put back, a drop, a
repair, the birth of a request in progress. Each returns its problems, one line each, [] when the move may go.

What the index program answers: the docstring of ./requests.py.

Used alone, with the folder above ./workbranch/ on sys.path; nothing runs on import:

    from workbranch.request_checks import show, start_problems
    from workbranch.request_forms import Statuses

    statuses = Statuses('requests', 'to-do', 'doing', 'dev')
    code, item, said = show('/opt/index.py', '/srv/copy/data', 'request:billing-api')
    problems = start_problems('/opt/index.py', '/srv/copy/data', 'billing-api', repo='/srv/acme', data_rel='data',
                              where='origin/developer', run_command='workbranch.py open', statuses=statuses)
"""

import json
import os

from . import common, transition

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


def steps_left(index_py, data, spec, index_args=()):
    """(exit code, the "<id> <status>" lines of index_py steps-left <spec> on the data root, its message): exit 1 with
    the steps not done, 0 when none, another code when it cannot tell (the message says why)."""
    done = transition.index_run(index_py, data, *index_args, 'steps-left', spec)
    lines = [line.strip() for line in done.stdout.splitlines() if line.strip()]
    said = (done.stdout + done.stderr).strip()
    for prefix in ('error: ', 'refused: '):
        said = said.removeprefix(prefix)
    return done.returncode, lines, said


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
