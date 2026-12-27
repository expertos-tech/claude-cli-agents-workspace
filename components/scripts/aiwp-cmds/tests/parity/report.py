"""The verdict of a scenario from its recordings, and what a person reads: a file per scenario with every difference
(those a decision admits too), and the summary of a run, per scenario and per row of the plan."""

import difflib
import os
import re

from . import compare, lab

PASSED, FAILED, OLD_FAILED, NOT_RUN = 'passed', 'failed', 'old failed', 'not run'
ORDER = (FAILED, OLD_FAILED, NOT_RUN, PASSED)
CHECK = re.compile(r'FAIL test_\w+: ')


def failures_of(log):
    """The lines of a suite's log that name a failed check."""
    return [line for line in log.splitlines() if line.startswith(('FAIL', 'error:'))]


def checks_lost(old, new, normal):
    """The failed checks of a suite's new log its old one does not have: normal gives a line of each, normalized."""
    before = {normal[0](line) for line in old.splitlines() if CHECK.match(line)}
    return [line for line in new.splitlines() if CHECK.match(line) and normal[1](line) not in before]


def log_of(folder, variant):
    """The log of a variant, the one test name every case of a world runs as written as the scenario's own."""
    try:
        with open(os.path.join(folder, variant, 'log.txt'), encoding='utf-8', errors='replace') as handle:
            text = handle.read()
    except OSError:
        return ''
    run = lab.read_json(os.path.join(folder, variant, 'run.json')) or {}
    if run.get('current') and run.get('function'):
        text = text.replace(run['current'], run['function'])
    return text


def judge(scenario, matrix):
    """{"status", "why", "differences", "runs"} of a recorded scenario."""
    done = lab.read_json(os.path.join(scenario.folder, 'done.json'))
    if done is None:
        return {'status': NOT_RUN, 'why': 'no whole recording', 'differences': []}
    runs = done['runs']
    verdict = {'status': PASSED, 'why': '', 'differences': [], 'runs': runs}
    worlds = [f'{variant}: {runs[variant]["world"]}' for variant in ('old', 'new') if runs[variant].get('world')]
    if worlds:
        return {**verdict, 'status': NOT_RUN, 'why': f'the world of the case: {"; ".join(worlds)}'}
    if runs['old']['timeout'] or runs['old']['exit'] != 0:
        why = 'the time limit' if runs['old']['timeout'] else f'the suite ended with exit {runs["old"]["exit"]}'
        named = failures_of(log_of(scenario.folder, 'old'))[:3]
        return {**verdict, 'status': OLD_FAILED, 'why': '; '.join([why, *named])}
    try:
        judged = compare.Judge(scenario.folder, scenario.entry, scenario.facts, matrix, runs)
        verdict['differences'] = judged.judge()
        verdict['notes'] = judged.notes
        logs = [log_of(scenario.folder, variant) for variant in ('old', 'new')]
        verdict['checks'] = checks_lost(*logs, (judged.old.text, judged.new.text))
        calls = len(judged.old.commands)
    except Exception as error:  # noqa: BLE001 - one recording that cannot be judged never stops the others
        return {**verdict, 'status': FAILED, 'why': f'could not be judged: {type(error).__name__}: {error}'}
    verdict['calls'] = calls
    if calls == 0:
        return {**verdict, 'status': OLD_FAILED, 'why': 'no call of the command was recorded'}
    refused = [one for one in verdict['differences'] if 'decision' not in one]
    whys = ['the new run met the time limit'] if runs['new']['timeout'] else []
    if refused:
        first = refused[0]
        whys.append(f'{len(refused)} differences, the first: {first["what"]} {first["key"]} ({first["argv"]})')
    if whys:
        verdict.update(status=FAILED, why='; '.join(whys))
    return verdict


def written(difference):
    """A difference as text."""
    lines = [f'## {difference["what"]}: {difference["key"]}', f'after call {difference["call"]}: {difference["argv"]}']
    if 'decision' in difference:
        lines.append(f'admitted by {difference["decision"]}: {difference["why"]}')
    old, new = difference['old'], difference['new']
    if '\n' in old and '\n' in new:
        lines += difflib.unified_diff(old.splitlines(), new.splitlines(), 'old', 'new', lineterm='', n=2)
    elif old or new:
        lines += [f'old: {old}', f'new: {new}']
    return '\n'.join([*lines, ''])


def outputs(scenario, numbers):
    """Both outputs of the calls named, as they were."""
    lines = []
    for number in sorted(numbers):
        for variant in ('old', 'new'):
            folder = os.path.join(scenario.folder, variant, 'calls')
            names = sorted(os.listdir(folder)) if os.path.isdir(folder) else []
            call = lab.read_json(os.path.join(folder, names[number - 1])) if number <= len(names) else None
            if call:
                lines += [f'## {variant}, call {number}: {" ".join(call["argv"])} (exit {call["exit"]})',
                          (call['stdout'] + call['stderr']).rstrip('\n'), '']  # fmt: skip
    return '\n'.join(lines)


def scenario_text(scenario, verdict):
    """The file of a scenario."""
    entry, found = scenario.entry, verdict['differences']
    refused = [one for one in found if 'decision' not in one]
    admitted = [one for one in found if 'decision' in one]
    source = entry['sources'][scenario.side]
    parts = [f'{scenario.id}: {verdict["status"]}', verdict['why'], f'source: {source["suite"]}:{source["function"]}',
             f'title: {entry["title"]}', f'rows: {" ".join(entry["rows"])}']  # fmt: skip
    if entry.get('mirror'):
        parts.append("the old record's keys were written beside the new ones, for the programs of today that read them")
    parts += [f'changed in both runs ({change["decision"]}: {change["why"]}):\n'
              f'  - {change["old"]!r}\n  + {change["new"]!r}'
              for change in entry.get('changes', ()) if change['side'] == scenario.side]  # fmt: skip
    if verdict.get('notes'):
        parts += ['', '# More than one secret scan of the same commits by the new command', '', *verdict['notes']]
    if verdict.get('checks'):
        parts += ['', f'# Checks of the suite that fail only in the new run: {len(verdict["checks"])}',
                  'They fail nothing by themselves: the differences do.', '', *verdict['checks']]  # fmt: skip
    parts += ['', f'# Differences no decision admits: {len(refused)}', '', *map(written, refused)]
    parts += [f'# Differences a decision admits: {len(admitted)}', '', *map(written, admitted)]
    if verdict['status'] in (FAILED, OLD_FAILED):
        parts += ['# The outputs of those calls', '', outputs(scenario, {one['call'] for one in refused})]
        for variant in ('old', 'new'):
            log = log_of(scenario.folder, variant).rstrip('\n')
            parts += [f'# The log of the {variant} run ({os.path.join(scenario.folder, variant, "log.txt")})', log, '']
    return '\n'.join(parts) + '\n'


def keep(folder, scenario, verdict):
    """Writes the results of a scenario: <id>.json, its verdict, and <id>.txt, for a person."""
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, f'{scenario.id}.txt'), 'w', encoding='utf-8') as handle:
        handle.write(scenario_text(scenario, verdict))
    admitted = [{field: one[field] for field in ('what', 'key', 'decision', 'why')}
                for one in verdict['differences'] if 'decision' in one]  # fmt: skip
    kept = {name: verdict[name] for name in ('status', 'why', 'runs', 'calls', 'notes', 'checks') if name in verdict}
    kept.update(refused=[one for one in verdict['differences'] if 'decision' not in one], admitted=admitted)
    lab.write_json(os.path.join(folder, f'{scenario.id}.json'), kept)
    return kept


def rows_of(matrix, verdicts):
    """{I-<nnn>: {"status", "scenarios"}}: a row passes when every scenario of it that ran passed; one that proves it
    not run leaves it not run."""
    found = {}
    for name, entry in matrix.entries.items():
        for row in entry['rows']:
            held = found.setdefault(row, {})
            held.update({f'{name}.{side}': verdicts.get(f'{name}.{side}', {}).get('status', NOT_RUN)
                         for side in entry['sources']})  # fmt: skip
    rows = {row: {'status': next(status for status in ORDER if status in held.values()), 'scenarios': held}
            for row, held in found.items()}  # fmt: skip
    for row, why in matrix.elsewhere.items():
        rows.setdefault(row, {'status': 'elsewhere', 'why': why, 'scenarios': {}})
    return rows


def counted(values):
    """{<status>: <how many>}."""
    found = {}
    for value in values:
        found[value] = found.get(value, 0) + 1
    return found


def said(counts):
    """Counts as words."""
    return ', '.join(f'{counts[status]} {status}' for status in (PASSED, FAILED, OLD_FAILED, NOT_RUN, 'elsewhere')
                     if counts.get(status))  # fmt: skip


def summary(folder, matrix, verdicts, facts):
    """Writes summary.json and summary.txt below folder; returns the text. verdicts: {<id>: <what keep returned, or
    {"status", "why"}>}; facts: base, key, started, seconds, sides (the sides asked), and, of a run, asked (what ran,
    was kept or judged again) and worlds (its line of world.summary_line)."""
    rows = rows_of(matrix, verdicts)
    counts = counted(one['status'] for one in verdicts.values())
    lines = [f'parity of aiwp-cmds.sh against {facts["base"][:12]}: {said(counts) or "nothing to run"}']
    for side in facts['sides']:
        mine = counted(one['status'] for name, one in verdicts.items() if name.endswith(f'.{side}'))
        lines.append(f'  side {side}: {said(mine) or "nothing"}')
    lines += [f'rows of the plan: {said(counted(row["status"] for row in rows.values()))}']
    if facts.get('asked'):
        lines.append(facts['asked'])
    lines.append('')
    for status in (FAILED, OLD_FAILED, NOT_RUN):
        names = sorted(name for name, one in verdicts.items() if one['status'] == status)
        if names:
            lines += [f'{status}:', *(f'  {name}  {verdicts[name]["why"]}' for name in names), '']
    decisions = counted(one['decision'] for verdict in verdicts.values() for one in verdict.get('admitted', ()))
    if decisions:
        lines += ['admitted differences, each written in the file of its scenario:',
                  *(f'  {name}: {many}' for name, many in sorted(decisions.items())), '']  # fmt: skip
    again = [f'{name} ({len(one["notes"])})' for name, one in sorted(verdicts.items()) if one.get('notes')]
    if again:
        lines += ['the new command ran more than one secret scan for the same commits (in how many calls), no failure:',
                  f'  {" ".join(again)}', '']  # fmt: skip
    checks = {name: len(one['checks']) for name, one in sorted(verdicts.items()) if one.get('checks')}
    if checks:
        lines += [f'checks of the suites that fail only in the new run, no failure by themselves: '
                  f'{sum(checks.values())} in {len(checks)} scenarios, each written in the file of its scenario:',
                  f'  {" ".join(f"{name} ({many})" for name, many in checks.items())}', '']  # fmt: skip
    mirrored = [name for name, entry in matrix.entries.items() if entry.get('mirror')]
    if mirrored:
        lines += [f"run with the old record's keys mirrored: {' '.join(mirrored)}", '']
    groups = ', '.join(f'{many} {group}' for group, many in matrix.left_groups().items())
    lines += [f'left out of the run list, each with its reason (--list): {groups or "nothing"}', '']
    if facts.get('worlds'):
        lines += [facts['worlds'], '']
    text = '\n'.join(lines)
    lab.write_json(os.path.join(folder, 'summary.json'),
                   {**facts, 'counts': counts, 'scenarios': verdicts, 'rows': rows,
                    'left_out': matrix.left_out})  # fmt: skip
    with open(os.path.join(folder, 'summary.txt'), 'w', encoding='utf-8') as handle:
        handle.write(text)
    return text
