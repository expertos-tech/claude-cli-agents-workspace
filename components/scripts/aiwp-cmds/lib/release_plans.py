"""release_plans: the plans of a publication: the plan of a proof made from a --test command alone (a file named by
the sha256 of its text), or the program the profile names (caller.publication.plans); the commands a plan program runs;
the rows of a release plan (the version program's TSV) and the key=value lines of the version program's plan.

Use alone, with the folder lib/ on sys.path:

    import release_plans

    plan = release_plans.write_plan('/srv/ws/.work/merges/billing-api', 'make test')  # .../plans/<sha256>.sh
    rows = release_plans.plan_rows(tsv, 'qa')  # one dict per row: path, project, role, action, tag, label, sha...
    found = release_plans.version_lines(out)  # the key=value lines of the version program's plan, as a dict
"""

import hashlib
import os

from release_basics import refuse


def plan_text(command):
    """The plan of a proof made from a --test command alone (None: --untested): the same command, the same file."""
    if command is None:
        return '#!/usr/bin/env bash\n# The plan of a proof given --untested: no build nor unit tests run.\nexit 0\n'
    return ('#!/usr/bin/env bash\n# The plan of a proof of aiwp-cmds.sh prove: the --test command, in the worktree of '
            f'the commit.\ncd "$1" || exit 2\n{command}\n')  # fmt: skip


def write_plan(folder, command):
    """Writes the plan file of a command under <folder>/plans/ (its name the sha256 of its text); returns its path."""
    text = plan_text(command)
    plans = os.path.join(folder, 'plans')
    os.makedirs(plans, exist_ok=True)
    path = os.path.join(plans, f'{hashlib.sha256(text.encode()).hexdigest()}.sh')
    if not os.path.isfile(path):
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(text)
    os.chmod(path, 0o755)
    return path


COLUMNS = {
    'qa': ('path', 'project', 'role', 'action', 'tag', 'label', 'sha', 'components', 'why'),
    'main': ('path', 'project', 'role', 'action', 'tag', 'label', 'sha', 'rc', 'main', 'proof', 'maps', 'lock', 'why'),
}


def plan_rows(text, target='qa'):
    """The rows of a release plan in TSV, dicts of its columns: qa, path, project, role, action, tag, label, sha,
    components, why; main, path, project, role, action, tag, label, sha, rc, main, proof, maps, lock, why."""
    names = COLUMNS[target]
    rows = []
    for line in text.splitlines():
        if line.strip():
            fields = line.split('\t') + [''] * len(names)
            rows.append(dict(zip(names, fields[: len(names)])))
    return rows


def plan_commands(plan, base):
    """The commands a plan program runs, as its exec lines say, its base argument named: what a refusal for a missing
    proof shows, as the command of today showed the commands of its plan; none when the program says none."""
    try:
        with open(plan, encoding='utf-8') as handle:
            lines = handle.read().splitlines()
    except OSError:
        return []
    return [
        line.strip().removeprefix('exec ').replace('"$2"', base) for line in lines if line.strip().startswith('exec ')
    ]


def plan_program(ctx, target):
    """The plan of the proof of a promotion to target, the program the profile names (plans.<target>)."""
    words = (ctx.publication.get('plans') or {}).get(target)
    if not words:
        refuse(f'the profile names no plan of the proof of a promotion to {target} (caller.publication.plans)', 2)
    plan = ctx.profile.argv(words)
    if len(plan) != 1 or not os.access(plan[0], os.X_OK):
        refuse(f'the plan of the proof of {target} is one executable, an absolute path: {" ".join(plan)}', 2)
    return plan[0]


def version_lines(out):
    """The key=value lines of the version program's plan."""
    return dict(line.split('=', 1) for line in out.splitlines() if '=' in line and not line.startswith(' '))


def fix_plan_program(ctx, target):
    """The plan of the proof of a fix of target, the program the profile names (plans.fix-<target>)."""
    return plan_program(ctx, f'fix-{target}')
