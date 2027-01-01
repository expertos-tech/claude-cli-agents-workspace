"""Everything the report of a change holds, as plain data: the analysis the command prints.

analyse() reads the changes (changes.read_changes), runs the checks of each changed file, finds the conflicts to read,
what a deleted or renamed path broke, the dependents of each Markdown, code and configuration file, the lint commands
and the tests to run, and returns the report as a dict: compared, changes, checks_ran, checks_to_run, tests,
test_files (each test file chosen, with its command and its reasons: one command may run many), write_a_test, no_test,
dependents, conflicts, broken and blocking (true when a check failed or a reference is broken).
args carries the options of the command line: commit, base and exclude.

Alone, with the folder ./change-control/ on sys.path (repo: the top folder of the repository):

    from argparse import Namespace
    from change_control.analysis import analyse
    report = analyse('/srv/acme', Namespace(commit=None, base='origin/main', exclude=None), {})
    print(report['tests'], report['broken'], report['blocking'])
"""

from .changes import read_changes
from .checks import builtin_checks, lint_commands
from .code_dependents import code_dependents
from .config_dependents import config_dependents
from .conflicts import conflicts
from .kinds import CODE_KINDS, CONFIG_KINDS
from .markdown_dependents import markdown_dependents
from .mentions import gone_dependents
from .selection import select_tests


def analyse(repo, args, config):
    """Everything the report holds, as plain data."""
    label, old_tree, new_tree, changes = read_changes(repo, args, config)
    extra = args.exclude or []
    report = {
        'compared': label,
        'changes': [],
        'checks_ran': [],
        'checks_to_run': [],
        'tests': {},
        'test_files': {},
        'write_a_test': [],
        'no_test': [],
        'dependents': [],
        'conflicts': [],
        'broken': [],
    }
    entries = {}
    for change in changes:
        report['changes'].append(
            {
                'status': change.status,
                'path': change.path,
                'old_path': change.old_path if change.status in 'RC' else None,
                'kind': change.kind,
                'roles': sorted(change.roles),
                'mode': change.mode,
            }
        )
        report['checks_ran'] += builtin_checks(change, new_tree)
        if change.status != 'D' and 'history' not in change.roles:
            conflict = conflicts(change, new_tree, config, extra)
            if conflict:
                report['conflicts'].append(conflict)
        if change.status in 'DR':
            broken, kept = gone_dependents(change, old_tree, new_tree, config, extra)
            report['broken'] += broken
            if kept:
                report['dependents'].append({'path': change.old_path, 'history_mentions': kept})
        if change.status in 'DA' or 'history' in change.roles:
            continue
        entry = None
        if change.kind == 'markdown':
            entry = markdown_dependents(change, new_tree, config, extra)
        elif change.kind in CODE_KINDS and 'test' not in change.roles:
            entry = code_dependents(change, new_tree, old_tree, config, extra)
        elif change.kind in CONFIG_KINDS:
            entry = config_dependents(change, new_tree, config, extra)
        if entry is not None:
            report['broken'] += entry.pop('broken', [])
            entry['path'] = change.path
            entry['kind'] = change.kind
            entry['instructions'] = 'instructions' in change.roles
            entries[change.path] = entry
            report['dependents'].append(entry)
    report['checks_to_run'] = lint_commands(changes, config)
    by_file = {}
    report['tests'], report['write_a_test'], report['no_test'] = select_tests(
        changes, new_tree, old_tree, config, entries, by_file
    )
    report['test_files'] = {
        test: {'command': command, 'reasons': sorted(reasons)} for test, (command, reasons) in sorted(by_file.items())
    }
    report['broken'] = sorted(set(report['broken']))
    report['blocking'] = bool(report['broken'] or any(c[0] == 'FAIL' for c in report['checks_ran']))
    return report
