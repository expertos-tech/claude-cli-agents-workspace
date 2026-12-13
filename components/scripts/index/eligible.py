"""Whether an item may start: eligible, held only by the person's decision, or refused.

An item starts from the first status of its kind, with its field ready true; its kind has start rules in the
configuration. Its field after names its predecessors and its field notWith the items it must not run with, each an
object {"<kind>:<name>" or "<name>" (same kind): "required" or "suggested"}.

- A required predecessor not in a done status of its kind, or a required notWith in a running status of its kind (in
  either item's notWith: the relation goes both ways), holds the start: only the person's decision starts it (exit 3,
  the line "ask: <spec>: <reasons>").
- The same with "suggested" is a warning line ("warning: ..."), never a hold.
- Not in the first status, ready not true, a malformed after or notWith, or one that names an item not in the index:
  refused (exit 1).
"""

from . import common

LEVELS = ('required', 'suggested')


def relations(item, field, own_kind):
    """([(target spec, level)], problems) of an item's after or notWith field, sorted."""
    value = item.get(field)
    if value is None:
        return [], []
    if not isinstance(value, dict):
        return [], [f'{field} is not an object of "<item>": "required" or "suggested"']
    found, problems = [], []
    for key in sorted(value):
        spec = key if ':' in key else f'{own_kind}:{key}'
        if value[key] not in LEVELS:
            problems.append(f'{field} {key}: "{value[key]}" is neither required nor suggested')
            continue
        found.append((spec, value[key]))
    return found, problems


def strongest(one, other):
    """required when either level is, else suggested (one may be None)."""
    return 'required' if 'required' in (one, other) else 'suggested'


def verdict(root, cfg, spec, indexes=None):
    """(exit code, the lines to print, the reasons of a hold) of eligible <spec> on the data root. Exit 0 eligible, 1
    refused, 3 held only by the person's decision."""
    from . import store

    indexes, _, item = store.find(root, spec, indexes)
    kind = item['kind']
    if kind not in cfg.kinds:
        raise common.usage(f'{spec}: unknown kind {kind}')
    if cfg.start(kind) is None:
        raise common.usage(f'the configuration has no start rules for {kind}')
    refusals, holds, warnings = [], [], []
    first = cfg.first(kind)
    if item['status'] != first:
        refusals.append(f'{spec} is in {item["status"]}, not {first}: only an item in {first} starts')
    if item.get('ready') is not True:
        refusals.append(f'{spec} is not ready (ready {str(item.get("ready")).lower()})')

    def other(target, field):
        """The item target names, or None with a refusal."""
        try:
            target_kind, target_name = common.parse_spec(target)
        except common.Failed:
            refusals.append(f'{field} names {target}, not an item')
            return None
        found = store.lookup(indexes, target_kind, target_name)[1]
        if found is None:
            refusals.append(f'{field} names {target}, which is not in the index')
            return None
        if found['kind'] not in cfg.kinds or cfg.start(found['kind']) is None:
            refusals.append(f'{field} names {target}, whose kind has no start rules')
            return None
        return found

    after, problems = relations(item, 'after', kind)
    refusals.extend(problems)
    for target, level in after:
        found = other(target, 'after')
        if found is None or found['status'] in cfg.start(found['kind'])['done']:
            continue
        reason = f'after {target} (in {found["status"]})'
        if level == 'required':
            holds.append(reason)
        else:
            warnings.append(f'warning: {spec}: its suggested predecessor {target} is in {found["status"]}, not done')
    together, problems = relations(item, 'notWith', kind)
    refusals.extend(problems)
    pairs = dict(together)
    for _, someone in store.items_of(indexes):
        theirs, _ = relations(someone, 'notWith', someone['kind'])
        for target, level in theirs:
            if target == spec and common.spec_of(someone) != spec:
                pairs[common.spec_of(someone)] = strongest(pairs.get(common.spec_of(someone)), level)
    for target in sorted(pairs):
        if target == spec:
            continue
        found = other(target, 'notWith')
        if found is None or found['status'] not in cfg.start(found['kind'])['running']:
            continue
        reason = f'not with {target} (in {found["status"]})'
        if pairs[target] == 'required':
            holds.append(reason)
        else:
            warnings.append(f'warning: {spec}: {target} is in {found["status"]}, suggested not to run with it')
    if refusals:
        return common.EXIT_REFUSED, warnings + [f'refused: {r}' for r in refusals], holds
    if holds:
        return common.EXIT_ASK, warnings + [f'ask: {spec}: {"; ".join(holds)}'], holds
    return common.EXIT_OK, warnings + [f'eligible: {spec}'], holds
