"""What the verdict judges with: the permanent branches of the flow's table, the tags judged and the moves allowed.

load_table(table_path, rules_path=None) reads the flow's table (its "permanent" list; its other keys are the flow
program's, ignored) and the verdict's rules ({"tags": [...], "allow": [...]}, any other key refused) into
{'permanent': [...], 'tags': [...], 'allow': [...]}; an input that is not valid raises common.Usage. allowed(move,
kinds, rules) says whether a rule allows a move for one of the kinds given; matches(name, patterns) and
is_glob(pattern) are the glob tests (fnmatch) they share; read_json and globs read and check one input.

Alone, with the folder ./flow-verdict/ on sys.path:

    from flow_verdict.table import allowed, load_table
    table = load_table('/srv/acme/flow.json', '/srv/acme/verdict.json')
    move = {'type': 'branch', 'ref': 'developer', 'action': 'merge-ff-only', 'where': 'local'}
    print(allowed(move, ['root'], table['allow']))
"""

import fnmatch
import json

from .common import Usage

RULES_KEYS = {'tags', 'allow'}
RULE_KEYS = {'kinds', 'branches', 'tags', 'actions'}


def read_json(path, option):
    """The JSON object of a file; raises Usage when it cannot be read or is no object."""
    try:
        with open(path, encoding='utf-8') as handle:
            data = json.load(handle)
    except (OSError, ValueError) as err:
        raise Usage(f'{option} {path}: {err}') from err
    if not isinstance(data, dict):
        raise Usage(f'{option} {path}: a JSON object is needed')
    return data


def globs(value, where):
    """A list of non-empty strings, or a Usage error naming where it is."""
    if not isinstance(value, list) or not all(isinstance(item, str) and item for item in value):
        raise Usage(f'{where} must be a list of non-empty strings')
    return value


def load_table(table_path, rules_path=None):
    """What the verdict judges with: {'permanent': [...], 'tags': [...], 'allow': [...]}. permanent comes from the
    flow's table (its other keys are the flow program's, ignored here); tags and allow from the rules file, whose
    unknown keys are refused (none: every tag judged, nothing allowed). Raises Usage when an input is not valid."""
    table = read_json(table_path, '--table')
    if 'permanent' not in table:
        raise Usage(f'--table {table_path}: "permanent" is needed')
    found = {'permanent': globs(table['permanent'], f'--table {table_path}: permanent'), 'tags': ['*'], 'allow': []}
    if rules_path is None:
        return found
    rules = read_json(rules_path, '--rules')
    where = f'--rules {rules_path}:'
    if set(rules) - RULES_KEYS:
        raise Usage(
            f'{where} unknown keys {", ".join(sorted(set(rules) - RULES_KEYS))}; only ' + ', '.join(sorted(RULES_KEYS))
        )
    found['tags'] = globs(rules.get('tags', ['*']), f'{where} tags')
    allow = rules.get('allow', [])
    if not isinstance(allow, list):
        raise Usage(f'{where} allow must be a list of rules')
    for number, rule in enumerate(allow, 1):
        if not isinstance(rule, dict) or set(rule) - RULE_KEYS or 'actions' not in rule:
            raise Usage(
                f'{where} allow rule {number} must be an object with "actions" and only ' + ', '.join(sorted(RULE_KEYS))
            )
        found['allow'].append({key: globs(value, f'{where} allow rule {number} {key}') for key, value in rule.items()})
    return found


def matches(name, patterns):
    """Whether name matches one of the glob patterns."""
    return any(fnmatch.fnmatchcase(name, pattern) for pattern in patterns)


def is_glob(pattern):
    """Whether a pattern of the table holds a wildcard."""
    return any(char in pattern for char in '*?[')


def allowed(move, kinds, rules):
    """Whether a rule of the table allows the move for one of the kinds given."""
    for rule in rules:
        if 'kinds' in rule and not any(matches(kind, rule['kinds']) for kind in kinds):
            continue
        if not matches(move['ref'], rule.get('branches' if move['type'] == 'branch' else 'tags', [])):
            continue
        if matches(move['action'], rule['actions']):
            return True
    return False
