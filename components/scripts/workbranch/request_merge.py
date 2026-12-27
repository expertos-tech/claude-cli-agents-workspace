"""The record of the merge of a work branch: request:<name> moved to delivered with the commit the merge judges, as the
operation of a transition commit of a data root in a repository of its own (merged_operation), or as a commit of the
work branch path itself, made before the merge so the base gets the move with the work it records (merged_in_branch);
the line naming the work in the body of that commit (work_line), and whether this work delivered a request
(merged_by_work).

Used alone, with the folder above ./workbranch/ on sys.path; nothing runs on import:

    from workbranch.request_forms import Statuses
    from workbranch.request_merge import merged_in_branch, work_line

    statuses = Statuses('requests', 'to-do', 'doing', 'dev')
    done = merged_in_branch('/srv/works/billing/acme', 'data', '/opt/index.py', 'billing-api', 'acme', 'developer',
                            statuses=statuses, work=work_line('/srv/works', '/srv', 'billing'))
    print(done['already'], done['sha'])
"""

import json
import os

from . import common, transition
from .request_checks import show
from .request_forms import in_repo
from .request_moves import with_line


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
