"""The proofs of a publication: a plan run on a commit against a base, its result recorded in git notes.

run_prove() runs the plan in a temporary worktree and records pass, fail or untested on the commit (publication.py
prove); records() reads the records of a commit; require_proof() refuses a publication whose commit has no recorded pass
of the plan, naming the command that records one; command() is the command line of this script for a person to run, the
inputs of the run kept.

Alone (args holds plan, untested, repo and flow, as the command line gives them):

    from types import SimpleNamespace
    from publication.flow import load_flow
    from publication.proofs import records, require_proof
    flow = load_flow('/srv/acme', '/srv/acme-flow.json')
    print(records('/srv/acme', flow, '3f2a9c1...'))
    args = SimpleNamespace(repo='/srv/acme', flow='/srv/acme-flow.json', plan='/srv/plan.sh', untested=False)
    require_proof('/srv/acme', flow, args, '3f2a9c1...', None)   # refused with no recorded pass
"""

import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile

from .common import Refused, Usage, ancestor, git, resolve, short
from .flow import plan_identity
from .log import logged

FOLLOWED = ('promote', 'fix', 'down', 'adopt')  # the commands that take --follow-local


def records(repo, flow, sha):
    """The proof records on sha, oldest first: JSON objects, one a line, in the notes of the proofs ref."""
    done = git(repo, 'notes', '--ref', flow['proofs'], 'show', sha, ok=(0, 1))
    found = []
    for line in done.stdout.splitlines() if done.returncode == 0 else []:
        try:
            item = json.loads(line)
        except ValueError:
            continue
        if isinstance(item, dict):
            found.append(item)
    return found


def require_proof(repo, flow, args, sha, base, hint=None):
    """A recorded pass of the plan for sha against base; otherwise refused, with the command that records one. base
    None: against any base (a commit already on its branch, the tip it was published over gone); hint, the base of the
    command then."""
    identity = plan_identity(args.plan)
    mine = [r for r in records(repo, flow, sha) if base in (None, r.get('base')) and r.get('plan') == identity]
    if mine and mine[-1].get('result') == 'pass':
        return
    against = f'against {short(base)}' if base else 'against any base'
    if mine and mine[-1].get('result') == 'untested' and args.untested:
        print(f'untested, not run: {short(sha)} {against}, plan {args.plan}; never counted passed')
        return
    state = f'its last proof {mine[-1].get("result")}' if mine else 'no proof recorded'
    lines = ['record it first:', '  ' + command(args, 'prove', '--commit', sha, '--base', base or hint, plan=True)]
    if mine and mine[-1].get('result') == 'untested':
        lines.append('an untested record is published only with --untested, never counted passed')
    raise Refused(f'{short(sha)} has no recorded pass of the plan {args.plan} {against} ({state})', lines)


def command(args, name, *extra, plan=False):
    """The command line of this script for the person to run, the inputs of this run kept."""
    words = ['python3', '-I', sys.argv[0], name, args.repo, '--flow', args.flow]
    words += ['--plan', args.plan] if plan and args.plan else []
    keep = getattr(args, 'merge_config', None) and name != 'prove'  # prove merges nothing
    words += ['--merge-config', args.merge_config] if keep else []
    words += ['--merge-attributes', args.merge_attributes] if keep and args.merge_attributes else []
    words += ['--follow-local'] if getattr(args, 'follow_local', False) and name in FOLLOWED else []
    words += ['--untested'] if getattr(args, 'untested', False) and name in ('promote', 'fix') else []
    down = getattr(args, 'down_program', None) and name in ('fix', 'down')
    words += ['--down-program', args.down_program] if down else []
    return ' '.join(shlex.quote(w) for w in [*words, *extra])


def run_prove(args, flow):
    """Runs the plan on --commit against --base in a temporary worktree and records the result on the commit."""
    repo = args.repo
    sha = resolve(repo, args.commit, '--commit')
    base = resolve(repo, args.base, '--base')
    identity = plan_identity(args.plan)
    if not ancestor(repo, base, sha):
        raise Refused(
            f'--base {short(base)} is not an ancestor of --commit {short(sha)}: the proof is of the '
            'difference from the base'
        )
    if args.dry_run:
        would = 'would record untested (not run)' if args.untested else 'would prove'
        print(f'{would}: {short(sha)} against {short(base)}, plan {args.plan} ({identity[:12]})')
        print(f'dry run: nothing run, nothing recorded in {flow["proofs"]}')
        return 0
    if args.untested:
        entry = json.dumps({'base': base, 'commit': sha, 'plan': identity, 'result': 'untested'}, sort_keys=True)
        git(repo, 'notes', '--ref', flow['proofs'], 'append', '-m', entry, sha)
        print(
            f'proof untested: {short(sha)} against {short(base)}, plan {args.plan} ({identity[:12]}), not run, '
            'never counted passed'
        )
        print(f'recorded: {flow["proofs"]} on {short(sha)}')
        return 0
    folder = tempfile.mkdtemp(prefix='publication-')
    tree = os.path.join(folder, 'tree')
    try:
        git(repo, 'worktree', 'add', '--quiet', '--detach', tree, sha)
        try:
            code = subprocess.run([args.plan, tree, base, sha], cwd=tree, stdout=sys.stderr, check=False).returncode
        except OSError as err:
            raise Usage(f'--plan {args.plan}: cannot run: {err}') from err
        changed = git(tree, 'status', '--short', '--untracked-files=no').stdout.splitlines()
    finally:
        git(repo, 'worktree', 'remove', '--force', tree, ok=(0, 128))
        shutil.rmtree(folder, ignore_errors=True)
        git(repo, 'worktree', 'prune')
    result = 'pass' if code == 0 and not changed else 'fail'
    record = {'base': base, 'commit': sha, 'exit': code, 'plan': identity, 'result': result}
    if changed:
        record['changed'] = changed
        print('plan changed tracked files in the worktree:')
        for line in changed:
            print(f'  {line}')
    entry = json.dumps(record, sort_keys=True)
    git(repo, 'notes', '--ref', flow['proofs'], 'append', '-m', entry, sha)
    print(f'proof {result}: {short(sha)} against {short(base)}, plan {args.plan} ({identity[:12]}), exit {code}')
    print(f'recorded: {flow["proofs"]} on {short(sha)}')
    if result == 'pass':
        logged(args, 'tested', 'prove', args.commit, base, sha)
    return 0 if result == 'pass' else 1
