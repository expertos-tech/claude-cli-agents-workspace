"""adoption: the adoption of qa by a repository (qa <repo> [--at <revision>] [--create]): the plan of the profile's
adopt program after a fetch; with --create, qa created on the remote by publication.py adopt at the commit of the plan,
and the way down it leaves pending recorded as a published fix with no path (lib/fix_record.py), which bugfix down
<work> takes down.

Use alone, with the folder lib/ on sys.path; ctx is release.Context (--create takes the lock of the repository):

    import adoption

    code = adoption.adopt(ctx, ['qa', 'billing-api'], ['billing-api'])  # read only: the plan
"""

import os
import sys

import fix_record
from fix_work import fix_keep, fix_log
from release_basics import captured, git, refuse, shows
from release_log import logged


def adoption_down(ctx, src, target, sha, tag):
    """The way down an adoption leaves pending, recorded once as a published fix of the repository with no path
    (G-125): its record (lib/fix_record.py, an earlier one reused), what it decided (its commit and tag) and the pushed
    step of its log (publication log), which bugfix down reads as for any published fix whose path closed. Returns the
    work."""
    src, locks = os.path.realpath(src), ctx.profile.path(ctx.publication['locks'])
    try:
        work, branch, target = fix_record.record(locks, ctx.shown(src), os.path.basename(ctx.lock_dir(src)), target,
                                                 label=ctx.shown(fix_record.folder(locks)))  # fmt: skip
    except fix_record.Refused as error:
        refuse(str(error))
    fix_keep(ctx, src, work, commit=sha, tag=tag, branch=branch, target=target, adoption=True)
    log, run = fix_log(ctx, src, work), f'fix {target}'
    if not logged(log, 'pushed', lambda e: (e.get('run'), e.get('sha')) == (run, sha)):
        code, _out, err = captured(ctx.pub('log', log, 'pushed', '--repo', src, '--run', run, '--branch', branch,
                                           '--target', target, '--sha', sha))  # fmt: skip
        if code != 0:
            sys.stderr.write(err)
            refuse(f'could not write the log of {ctx.shown(src)}')
    return work


ADOPT_USAGE = 'usage: qa <repo> [--at <revision>] [--create] (qa --help)'


def adopt_source(ctx, repo):
    """The repository of qa <repo>: <repo> under the first base of the profile (projects/); a profile with no base
    holds one repository, its root, and takes no <repo>."""
    bases = [base for base in ctx.profile.data.get('bases') or [] if base not in ('.', '')]
    if not bases:
        if repo:
            refuse(f'qa takes no <repo> here: the repository is {ctx.shown(ctx.root)}', 2)
        return ctx.root
    if not repo:
        refuse(ADOPT_USAGE, 2)
    base = bases[0]
    return os.path.join(ctx.profile.path(base), repo.removeprefix(f'{base}/'))


def adopt(ctx, argv, words):
    """qa <repo> [--at <revision>] [--create]: the adoption of the flow's middle branch (G-33): read only, after a
    fetch, the plan of the profile's adopt program (where qa lands and why, the way down it leaves pending); with
    --create, under the lock of the repository, qa created on the remote by publication adopt at the commit of the plan
    (never moved when present), its local branch following, the plan's way down said, and recorded, when one is left
    pending, as a published fix with no path that bugfix down <work> takes down (adoption_down, G-125). No order: the
    person's confirmation of the plan is the run with --create."""
    repo, at, create = '', '', False
    rest = list(words)
    while rest:
        word = rest.pop(0)
        if word == '--create':
            create = True
        elif word == '--at':
            if not rest or not rest[0]:
                refuse('--at needs a revision', 2)
            at = rest.pop(0)
        elif word.startswith('-'):
            refuse(f'unknown option: {word}', 2)
        elif repo:
            refuse('qa takes one <repo>', 2)
        else:
            repo = word
    src = adopt_source(ctx, repo)
    path = ctx.shown(src)
    if not os.path.isdir(src):
        refuse(f'repo not found: {path}')
    if not os.path.exists(os.path.join(src, '.git')):
        refuse(f'{path} is not a repository')
    if git(src, 'remote', 'get-url', ctx.remote).returncode != 0:
        refuse(f'{path} has no remote: qa is adopted on the remote; create the repository on the git server, add it '
               f'as {ctx.remote}, and run again')  # fmt: skip
    program = ctx.publication.get('adopt')
    if not program:
        refuse('the profile names no adopt program (caller.publication.adopt)', 2)
    if create:
        code = ctx.under_locks([src], 'adopt qa', argv)
        if code is not None:
            return code
    fetched = git(src, 'fetch', '-q', '--prune', ctx.remote, timeout=120)
    if fetched.returncode == 0:
        fetched = git(src, 'fetch', '-q', '--tags', ctx.remote, timeout=120)
    if fetched.returncode != 0:
        sys.stderr.write(fetched.stderr)
        refuse(f'could not fetch the branches and tags of {path}; nothing changed')
    plan = [*ctx.profile.argv(program), 'plan', '--repo', src, '--remote', ctx.remote, *(['--at', at] if at else [])]
    code, out, err = captured(plan)
    print(f'{path}:')
    sys.stdout.write(''.join(f'  {line}\n' for line in out.splitlines()))
    sys.stderr.write(err)
    if code != 0:
        refuse(f'the adoption of {path} stops before anything changes (above)')
    if not create:
        return 0
    code, out, err = captured([*plan, '--tsv'])
    if code != 0:
        sys.stderr.write(err)
        refuse(f'the adoption of {path} stops before anything changes (above)')
    fields = (out.strip().split('\t') + ['-'] * 9)[:9]
    qa = fields[1]
    words = ['adopt', src, '--flow', ctx.flow(src), '--branch', 'qa', '--at', qa, '--follow-local',
             *ctx.lock_words(ctx.lock_dir(src)), '--log', os.path.join(ctx.lock_dir(src), 'adopt-qa.log')]  # fmt: skip
    if ctx.dry_run:
        words.append('--dry-run')
    code = shows(ctx.pub(*words))
    if code != 0:
        refuse(f'the adoption of {path} stops (above)')
    if not ctx.dry_run and fields[4] != '-':
        work = adoption_down(ctx, src, fields[4], fields[5], '' if fields[6] == '-' else fields[6])
        sys.stdout.flush()
        order = ctx.publication['orders']['commands']['bugfix']
        print(f"way down pending: recorded as the fix {work}: under the person's {order} --merge {work}, "
              f'{ctx.command} bugfix down {work} takes it down ({ctx.command} bugfix --help)')  # fmt: skip
    if not ctx.dry_run:
        print(f'adoption done: {path}')
    return 0
