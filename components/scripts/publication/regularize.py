"""regularize: a way down a person made by hand ended by its descent tag, with no branch moved.

run_regularize() is publication.py regularize: when --lower holds the changes of --upper already (a squash merge a
person made outside the flow: their merge gives the tree of --lower), the descent tag of the version --upper carries is
made on the tip of --lower and pushed alone, so every judgment of a way down counts it done; a way down done already
moves nothing; anything else is refused.

Alone (args as the command line gives them, flow from flow.load_flow()):

    from publication.regularize import run_regularize
    raise SystemExit(run_regularize(args, flow))
"""

from .closing_check import closing
from .common import Refused, Usage, git, tree_of
from .descent import carried_versions, descent_of, descents, held_down
from .log import logged
from .merges import Quarantine, merge_tree
from .order import order_by, order_spend, order_take
from .proofs import command
from .publishing import publish
from .remote import remote_state


def run_regularize(args, flow):
    """Ends a way down a person made by hand (a squash merge outside the flow): when <lower> holds the changes of
    <upper> already (their merge gives the tree of <lower>), the descent tag of the version <upper> carries is made on
    the tip of <lower> and pushed alone; a way down done already moves nothing; anything else is refused."""
    repo, chain, remote = args.repo, flow['branches'], flow['remote']
    if not flow.get('descent'):
        raise Usage('regularize needs a descent template in the flow ("descent": "down/{tag}")')
    upper, lower = args.upper, args.lower
    if upper not in chain or lower not in chain or chain.index(upper) != chain.index(lower) + 1:
        raise Usage(
            f'--upper {upper} --lower {lower}: two adjacent branches of the chain, --lower right below --upper '
            f'({", ".join(chain)})'
        )
    run = f'regularize {lower}'
    state = remote_state(repo, flow, not args.dry_run, args.timeout)
    heads = state['heads']
    top, low = heads[upper], heads[lower]
    if held_down(repo, flow, top, low):
        print(f'regularized already: {lower} holds {upper} ({top[:12]}); nothing moved')
        return 0
    order = order_take(args, 'bugfix', upper)
    versions = carried_versions(args, flow, state['tags'], top, None, (), None)
    if not versions:
        raise Refused(f'{remote}/{upper} ({top[:12]}) holds no version tag: there is no version to regularize')
    with Quarantine(repo, True) as env:
        done = merge_tree(repo, low, top, '--name-only', '--no-messages', env=env)
        tree = done.stdout.split('\n', 1)[0].strip()
        changed = (
            []
            if done.returncode
            else git(repo, 'diff', '--name-only', tree_of(repo, low, env), tree, env=env).stdout.split()
        )
    if done.returncode or changed:
        what = (
            'is a conflict'
            if done.returncode
            else f'would change {len(changed)} file'
            + ('' if len(changed) == 1 else 's')
            + ': '
            + ', '.join(changed[:10])
        )
        raise Refused(
            f'{lower} does not hold the changes of {upper}: the merge of {upper} ({top[:12]}) into {lower} '
            f'({low[:12]}) {what}; nothing moved',
            ['bring the way down with: ' + command(args, 'down')],
        )
    tags, present, reuse = descents(
        args,
        flow,
        state,
        [
            (lower, low, version, f', regularized (made outside the flow; its changes already in {lower})')
            for version in versions
        ],
    )
    publish(
        repo,
        flow,
        [],
        tags,
        args.dry_run,
        args.timeout,
        pushed=lambda: [logged(args, 'tagged', run, upper, name, at) for name, at in tags],
        present=present,
        reuse=reuse,
    )
    name = ' '.join(descent_of(flow, version) for version in versions)
    if args.dry_run:
        print(f'dry run: would regularize: {name} on {lower} at {low[:12]}; nothing published')
        return 0
    print(f'regularized: {name} on {lower} at {low[:12]}')
    code = closing(args, flow, [(lower, low, low, '')], tags + present, False)
    return order_spend(args, order, code, order_by(args, [], tags))
