"""The way down of a publication: what a branch holds brought down the chain, each branch taking the one above.

way_down() computes the moves of a way down from a branch (a fast-forward, or a merge commit made from git objects),
stopping at a conflict; down_program() asks a caller's program (--down-program) for the version of each step; forced()
is the refusal of anything that would need a forced push; one_line() checks a text of one line.

Alone (args as the command line gives them, flow from flow.load_flow(), heads from remote.remote_state()):

    from publication.merges import Quarantine
    from publication.waydown import way_down
    with Quarantine(args.repo, True) as env:
        moves, conflict = way_down(args, flow, heads, flow['branches'].index('main'), None, env)
"""

import json
import re
import shlex
import subprocess

from .common import Refused, ancestor, git, network, ref_ok, short, tree_of
from .descent import held_down, is_version, series_newest
from .merges import merge
from .state import ANSWERS, HALFWAY, KNOWN


def forced(args, flow, branch, old, new, reason, instead):
    """The refusal of anything that would need a forced push: why, the command for the person, and the way that needs
    none; with no remote, the update-ref that moves the local branch, its old value the lease."""
    remote = flow['remote']
    run = (
        f'  git -C {shlex.quote(args.repo)} update-ref refs/heads/{branch} {new} {old}'
        if flow['local']
        else f'  git -C {shlex.quote(args.repo)} push --force-with-lease=refs/heads/{branch}:{old} {remote} '
        f'{new}:refs/heads/{branch}'
    )
    return Refused(
        reason,
        [
            f'publishing it would need a forced push, which rewrites the published history of {remote}/{branch}: '
            'this script never does it.',
            'if you decide to rewrite it, run it yourself:',
            run,
            f'otherwise: {instead}',
        ],
    )


DECIDED = ', its version decided'  # the end of the how of a step whose commit the down program made again
DOWN_KEYS = ('say', 'tags', 'tree')


def one_line(text):
    """True when text is a string of one line, not blank."""
    return isinstance(text, str) and bool(text.strip()) and '\n' not in text


def down_program(args, flow, name, new, how, above, carries, env):
    """The version of the step of a way down into name, decided by --down-program, run as <program> --repo <repo>
    --branch <name> --commit <new> [--carries <tag>]... within --timeout (env: the objects of a dry run's Quarantine),
    after the step's fast-forward or merge is made and before anything is pushed. It prints one JSON object
    {"tags": [{"name", "message"}...], "tree": <tree id> or null, "say": [<line>...]}: each line of say printed as
    given; a tree other than the commit's: the commit made again with it (a merge or a resolved commit keeps its parents
    and its message; a fast-forward becomes one commit on top of the tip it took, its message the first line of say or
    'chore(release): the version of <name>'). Returns the step's final commit, its how, and its tags [(name, message)].
    A program that fails, prints no such object or a tree that is not one is refused: nothing has moved. A rerun of a
    publication left halfway takes the answer of name from its record (HALFWAY['record']['answers']) and runs no
    program for it. Each answer is kept in ANSWERS, by branch, for the record and the pull-request route."""
    program, repo = args.down_program, args.repo
    recorded = (HALFWAY.get('record') or {}).get('answers') or {}
    if name in recorded:
        done = subprocess.CompletedProcess([program], 0, json.dumps(recorded[name]), '')
    else:
        argv = [program, '--repo', repo, '--branch', name, '--commit', new]
        for tag in carries:
            argv += ['--carries', tag]
        done = network(argv, args.timeout, f'the down program for {name}', env=env, ok=ANY_EXIT)
    errors = [line for line in done.stderr.splitlines() if line.strip()]

    def refuse(reason):
        raise Refused(
            f'the version of {name} on the way down could not be decided: {errors[0] if errors else reason}',
            [f'the down program {program}: {reason}; nothing published', 'give it what it needs, then run again']
            + ['  ' + line for line in errors[1:]],
        )

    if done.returncode:
        refuse(f'exit {done.returncode}')
    try:
        given = json.loads(done.stdout)
    except ValueError:
        given = None
    if not isinstance(given, dict) or set(given) - set(DOWN_KEYS):
        refuse('it printed no JSON object {"tags": [...], "tree": ..., "say": [...]}')
    tags, tree, say = given.get('tags') or [], given.get('tree'), given.get('say') or []
    if not isinstance(say, list) or not all(isinstance(line, str) and '\n' not in line for line in say):
        refuse('"say" is not a list of lines')
    if not isinstance(tags, list) or not all(
        isinstance(t, dict)
        and not set(t) - {'name', 'message'}
        and one_line(t.get('name'))
        and not t['name'].startswith('-')
        and ref_ok(repo, f'refs/tags/{t["name"]}')
        and one_line(t.get('message', t['name']))
        for t in tags
    ):
        refuse('"tags" is not a list of {"name": <tag name>, "message": <one line>}')
    if tree is not None and not (
        isinstance(tree, str)
        and re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}', tree)
        and git(repo, 'cat-file', '-t', tree, env=env, ok=(0, 1, 128)).stdout.strip() == 'tree'
    ):
        refuse(f'"tree" is not a tree of the repository: {tree!r}')
    ANSWERS[name] = {'tags': tags, 'tree': tree, 'say': say}
    for line in say:
        print(line)
    if tree and tree != tree_of(repo, new, env):
        if how.startswith('fast-forward'):
            parents, message = [above], (say[0] if say else f'{RELEASE} the version of {name}') + '\n'
        else:
            parents = git(repo, 'rev-list', '--no-walk', '--parents', new, env=env).stdout.split()[1:]
            message = git(repo, 'cat-file', 'commit', new, env=env).stdout.partition('\n\n')[2]
        options = [word for parent in parents for word in ('-p', parent)]
        new = git(repo, 'commit-tree', tree, *options, data=message, env=env).stdout.strip()
        how += DECIDED
    return new, how, [(t['name'], t.get('message', t['name'])) for t in tags]


def way_down(args, flow, heads, start, resolved, env, carries=None, decided=None):
    """Brings what branch start holds down the chain, each branch taking the new tip of the one above it: nothing when
    it holds it already, a fast-forward when it has nothing of its own, a merge commit otherwise. resolved: the
    (branch, commit) a person resolved. With --down-program and decided (a list): each step's version decided by the
    program (down_program), the step taking its final commit, and (branch, commit, tags) appended to decided (a branch
    already in decided, a step a pull request took (kept_answers), is not asked again: held, it carries its tags);
    carries:
    the version tags the first step carries (None: the newest of each series the commit it brings holds, of KNOWN),
    each next step carrying the version tags the step above got, else what it carried. A step that fast-forwards onto
    the commit the step above made again with the program's tree (its how ends with DECIDED) takes that commit as it
    is: the program is not asked for it, so no commit of its own goes on top. Returns the updates (branch, old, new,
    how) and the conflict that stopped it."""
    repo, chain, updates = args.repo, flow['branches'], []
    decide = decided is not None and getattr(args, 'down_program', None)
    above_name, above = chain[start], heads[chain[start]]
    for i in range(start - 1, -1, -1):
        name, tip = chain[i], heads[chain[i]]
        if resolved and resolved[0] == name:
            ref = resolved[1]
            if held_down(repo, flow, above, tip, env):
                raise Refused(f'{name} already holds {above_name}: there is nothing to bring down into it')
            if not ancestor(repo, tip, ref, env):
                raise forced(
                    args,
                    flow,
                    name,
                    tip,
                    ref,
                    f'--ref {short(ref)} is not built on {flow["remote"]}/'
                    f'{name} ({short(tip)}): publishing it would drop the commits of {name} it lacks',
                    f'merge {above_name} into {flow["remote"]}/{name} ({short(tip)}) and run down again',
                )
            if not ancestor(repo, above, ref, env):
                raise Refused(f'--ref {short(ref)} does not hold {above_name} ({short(above)}): merge it first')
            new, how = ref, f'merge of {above_name}, resolved'
        elif held_down(repo, flow, above, tip, env):
            kept = [given for branch, _sha, given in decided or [] if branch == name]
            if decide and kept:  # a step a pull request took: the answer it kept, carried down
                carries = sorted(t for t, _m in kept[-1] if is_version(flow, t)) or carries
            above_name, above = name, tip
            continue
        elif ancestor(repo, tip, above, env):
            new, how = above, f'fast-forward to {above_name}'
        else:
            new, conflict = merge(repo, tip, above, f"Merge branch '{above_name}' into {name}", env)
            if new is None:
                return updates, {'branch': name, 'tip': tip, 'from': above_name, 'sha': above, 'paths': conflict}
            how = f'merge of {above_name}'
        remade = bool(updates) and updates[-1][2] == above == new and updates[-1][3].endswith(DECIDED)
        if decide and not remade:
            if carries is None:
                carries = series_newest(repo, flow, KNOWN, above, env)
            new, how, given = down_program(args, flow, name, new, how, above, carries, env)
            decided.append((name, new, given))
            carries = sorted(t for t, _m in given if is_version(flow, t)) or carries
        updates.append((name, tip, new, how))
        above_name, above = name, new
    if resolved and resolved[0] not in [u[0] for u in updates]:
        raise Refused(f'--into {resolved[0]}: it is not below a branch that holds what it lacks')
    return updates, None


ANY_EXIT = range(-255, 256)


RELEASE = 'chore(release):'
