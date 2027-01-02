"""The data of a flow: a JSON file with its states, read and checked.

Example:
    flow = load("flows/request.json")
    flow["states"]["test"]["results"]["failed"]  # "fix"
"""

import json

ACTORS = ('ai', 'person', 'program')
BACK = '@back'
END = 'end'


class FlowError(Exception):
    """A flow file that cannot be used; its text lists every problem."""


def targets(state):
    """Every state this one may lead to, but @back."""
    found = list(state.get('results', {}).values())
    if 'over' in state:
        found.append(state['over'])
    return [name for name in found if name != BACK]


def goes_back(state):
    """Whether a result of this state goes back to the one that led to it."""
    return BACK in state.get('results', {}).values()


def reachable(states, first):
    """The states a run may get to from the given one."""
    seen, queue = {first}, [first]
    while queue:
        for name in targets(states[queue.pop()]):
            if name not in seen:
                seen.add(name)
                queue.append(name)
    return seen


def problems(flow):
    """What is wrong with a flow, one line each; an empty list: it can be used."""
    states = flow.get('states', {})
    first = flow.get('first')
    if first not in states or END not in states:
        return ['the flow needs "first", naming one of its states, and a state "end"']
    found = []
    for name, state in states.items():
        results = state.get('results', {})
        if state.get('who') not in ACTORS:
            found.append(f'{name}: who is not one of {", ".join(ACTORS)}')
        if name != END and not results:
            found.append(f'{name}: no result, so it never ends')
        found += [f'{name}: leads to {to}, which does not exist' for to in targets(state) if to not in states]
        for field in ('needs', 'proof'):
            found += [
                f'{name}: {field} of {key}, which is no result' for key in state.get(field, {}) if key not in results
            ]
        if ('maxVisits' in state) != ('over' in state):
            found.append(f'{name}: maxVisits and over go together')
        found += [f'{name}: strict {one}, which is no result' for one in state.get('strict', []) if one not in results]
        found += [f'{name}: resets {to}, which does not exist' for to in state.get('resets', []) if to not in states]
    saved = {name for state in states.values() for name in state.get('saves', [])}
    found += [f'lists: {name}, which no step saves' for name in flow.get('lists', []) if name not in saved]
    if found:
        return found
    found = [f'{name}: never reached' for name in sorted(set(states) - reachable(states, first))]
    for name, state in states.items():
        if BACK not in state.get('results', {}).values() and END not in reachable(states, name):
            found.append(f'{name}: no way to the end')
    return found


def load(path):
    """The flow of a file, checked; FlowError when it cannot be used."""
    try:
        with open(path, encoding='utf-8') as file:
            flow = json.load(file)
    except (OSError, ValueError) as error:
        raise FlowError(f'{path}: {error}') from error
    found = problems(flow)
    if found:
        raise FlowError('\n'.join(f'{path}: {line}' for line in found))
    return flow
