"""The steps of an item: set the fields of one, list those not done, put done ones back, and the check of a repair.

An item may hold "steps": an ordered list of objects, each with an "id", a "status" and, once started or done, "base"
and "sha" (lists of {"name": <path name>, "sha": <commit>}). The statuses of a step come from the configuration (the
kind's "steps": the first is where a reset puts a step back, the last is done), never from this code.
"""

from . import common, store


def statuses(cfg, kind):
    """The step statuses of a kind. Raises a usage error when the configuration gives none."""
    listed = cfg.rule(kind, 'steps')
    if not listed:
        raise common.usage(f'the configuration has no steps for {kind}')
    return listed


def steps_of(item):
    """The steps of an item, a list (empty when it has none). Raises a refusal when they are malformed."""
    steps = item.get('steps') or []
    if not isinstance(steps, list) or not all(isinstance(s, dict) and isinstance(s.get('id'), str) for s in steps):
        raise common.refused(f'{common.spec_of(item)}: its steps are not a list of objects with an id')
    return steps


def left(item, cfg):
    """The steps of an item not done, in order: [(id, status)]."""
    done = statuses(cfg, item['kind'])[-1]
    return [(step['id'], str(step.get('status'))) for step in steps_of(item) if step.get('status') != done]


def set_step(root, cfg, spec, step_id, fields, dry_run=False):
    """Sets fields of one step of an item (<field>=<value>, JSON when it parses as JSON); the id is never given, a
    status must be a step status. An unknown step: a usage error. Returns the lines to print."""
    kind, _ = common.parse_spec(spec, cfg.kinds)
    allowed = statuses(cfg, kind)
    if not fields:
        raise common.usage('set --step needs one <field>=<value> or more')
    values = {}
    for word in fields:
        key, equal, text = word.partition('=')
        if not equal or not common.valid_name(key):
            raise common.usage(f'not a field: {word} (a field is <name>=<value>)')
        if key == 'id':
            raise common.usage('the id of a step is never set')
        values[key] = common.value_of(text)
    if 'status' in values and values['status'] not in allowed:
        raise common.usage(f'{values["status"]} is not a step status ({", ".join(allowed)})')
    indexes, collection, item = store.find(root, spec)
    step = next((s for s in steps_of(item) if s['id'] == step_id), None)
    if step is None:
        raise common.usage(f'{spec} has no step {step_id}')
    line = f'set: {spec} step {step_id} {", ".join(sorted(values))}'
    if dry_run:
        return [f'would be {line}']
    step.update(values)
    store.save(root, indexes, collection)
    return [line]


def reset(root, cfg, spec, keep, dry_run=False):
    """Puts back to the first step status every done step of an item whose id is not in keep, its base and sha
    removed. A kept id that is no step: a usage error. Returns the lines to print."""
    kind, _ = common.parse_spec(spec, cfg.kinds)
    allowed = statuses(cfg, kind)
    indexes, collection, item = store.find(root, spec)
    steps = steps_of(item)
    unknown = sorted(set(keep) - {s['id'] for s in steps})
    if unknown:
        raise common.usage(f'{spec} has no step {", ".join(unknown)}')
    back = [s for s in steps if s.get('status') == allowed[-1] and s['id'] not in keep]
    if not back:
        return [f'reset: {spec} nothing']
    lines = [f'reset: {spec} {s["id"]} {allowed[-1]} -> {allowed[0]}' for s in back]
    if dry_run:
        return [f'would be {line}' for line in lines]
    for step in back:
        step['status'] = allowed[0]
        step.pop('base', None)
        step.pop('sha', None)
    store.save(root, indexes, collection)
    return lines


def check_repair(cfg, item, target):
    """Raises a refusal when move --repair may not take the item to target: the kind's repair rule (from, to) and a
    step not done."""
    kind, spec = item['kind'], common.spec_of(item)
    rule = cfg.rule(kind, 'repair')
    if not rule:
        raise common.usage(f'the configuration has no repair for {kind}')
    if item['status'] not in rule['from'] or target != rule['to']:
        raise common.refused(f'a repair moves {kind} from {", ".join(rule["from"])} to {rule["to"]}, not '
                             f'{item["status"]} to {target}')  # fmt: skip
    if not left(item, cfg):
        raise common.refused(f'{spec} has no step left: nothing to repair')
