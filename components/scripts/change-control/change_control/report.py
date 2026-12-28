"""The report of a change as text, in a fixed order: CHANGES, CHECKS, TESTS, DEPENDENTS, BROKEN, NOTHING ELSE.

render() turns the report analysis.analyse() returns into the text the command prints; wide lists every other mention
and every conflict row in place of their count. Each section is a step of its own, in the order render() joins them,
each returning its lines: changes_lines() (with the title), checks_lines(), tests_lines(), dependents_lines() (each
entry through entry_lines(): markdown_entry_lines(), config_entry_lines() or code_entry_lines(), then
conflict_lines()), broken_lines() and closing_lines() (with the exit line). snippet() cuts a quoted line to SNIPPET
characters.

Alone, with the folder ./change-control/ on sys.path (repo: the top folder of the repository):

    from argparse import Namespace
    from change_control.analysis import analyse
    from change_control.report import render, tests_lines
    report = analyse('/srv/acme', Namespace(commit=None, base=None, exclude=None), {})
    print(render(report, False))
    print('\\n'.join(tests_lines(report)))   # the TESTS section alone
"""

from .kinds import CONFIG_KINDS

CONFLICT_ROWS = 30
SNIPPET = 110


def snippet(text):
    """The line text, stripped and cut to SNIPPET characters."""
    text = text.strip()
    return text if len(text) <= SNIPPET else text[: SNIPPET - 3] + '...'


def changes_lines(report):
    """The title of the report and its CHANGES section: each path with its status, kind, roles and mode change."""
    out = [f'# change-control: {report["compared"]}', '', f'## CHANGES ({len(report["changes"])})']
    for c in report['changes']:
        name = f'{c["old_path"]} -> {c["path"]}' if c['old_path'] else c['path']
        what = ', '.join([c['kind']] + c['roles'] + ([f'mode {c["mode"]}'] if c['mode'] else []))
        out.append(f'  {c["status"]}  {name}  [{what}]')
    return out


def checks_lines(report):
    """The CHECKS section: the checks run here on the changed lines, then the commands to run on the changed files."""
    out = ['', '## CHECKS', '  Ran here, on the changed lines:']
    out += [f'    {s} {n}: {m}' for s, n, m in report['checks_ran']] or ['    (none for these kinds)']
    out.append('  Run, on the changed files only:')
    out += [f'    {k}: {cmd}' for k, cmd in report['checks_to_run']] or ['    (none)']
    return out


def tests_lines(report):
    """The TESTS section: each command with its reasons, the sources to write a test for, the tests not run."""
    out = ['', '## TESTS']
    for command, reasons in report['tests'].items():
        out.append(f'  {command}')
        out += [f'      because {r}' for r in reasons]
    if not report['tests']:
        out.append('  (none: no test covers or names what changed)')
    out += [
        f'  WRITE A TEST: {p}' + ('' if ':' in p else ' (no test covers it by name or names it)')
        for p in report['write_a_test']
    ]
    out += [f'  NOT RUN: {why}' for why in report['no_test']]
    return out


def markdown_entry_lines(d, wide):
    """The lines of a changed Markdown file's entry: its sections and steps changed, who cites them, the files its
    changed lines cite, who imports it whole, and the other files that name it (listed with wide)."""
    out = [
        f'    sections changed: {", ".join(chr(34) + s + chr(34) for s in d["sections"]) or "none"}'
        + (f'; steps {", ".join(map(str, d["steps"]))}' if d['steps'] else '')
        + (f'; sections gone: {", ".join(d["removed_sections"])}' if d['removed_sections'] else '')
    ]
    out.append(f'    cite a changed section or step ({len(d["cites"])}):')
    out += [f'      {p}:{n}  {what}  | {snippet(t)}' for p, n, what, t in d['cites']] or ['      (none)']
    if d['upstream']:
        out.append(f'    cited by the changed lines, to read for agreement ({len(d["upstream"])}):')
        out += [f'      line {n} -> {t}{"  " + w if w else ""}' for n, t, w in d['upstream']]
    if d['pointers']:
        out.append(f'    import the whole file with @ ({len(d["pointers"])}):')
        out += [f'      {p}:{n}' for p, n in d['pointers']]
    out.append(
        f'    name the file elsewhere, no changed section cited: {len(d["others"])} file(s)'
        + ('' if wide or not d['others'] else ' (--wide lists them)')
    )
    if wide:
        out += [f'      {p}' for p in d['others']]
    return out


def config_entry_lines(d, wide):
    """The lines of a changed configuration file's entry: its keys changed, the code that reads it and the lines of
    that code naming a key whose change alters its shape, and the documents that name it (listed with wide)."""
    out = [
        f'    keys changed: {", ".join(f"{k} ({h})" for k, h in d["keys"][:30]) or "none parsed"}'
        + (f' and {len(d["keys"]) - 30} more' if len(d['keys']) > 30 else '')
    ]
    shape = [k for k, h in d['keys'] if h != 'changed']
    out.append(
        f'    code that reads it ({len(d["readers"])} file(s))'
        + (': its shape is the same, only values changed' if d['keys'] and not shape else ':')
    )
    out += [
        f'      {p}: lines {", ".join(map(str, n[:8]))}{" ..." if len(n) > 8 else ""}'
        for p, n in sorted(d['readers'].items())
    ] or ['      (none)']
    if d['key_readers']:
        out.append(f'    lines of that code naming a key added, removed or retyped ({len(d["key_readers"])}):')
        out += [f'      {p}:{n}  {k}  | {snippet(t)}' for p, n, k, t in d['key_readers']]
    out.append(
        f'    documents that name it: {len(d["others"])} file(s)'
        + ('' if wide or not d['others'] else ' (--wide lists them)')
    )
    if wide:
        out += [f'      {p} ({n})' for p, n in sorted(d['others'].items())]
    return out


def code_entry_lines(d, wide):
    """The lines of a changed code file's entry: what changed of its interface and its scope, the code that runs it
    with a changed option or calls a changed function, the code that runs it with none, the documents that use a
    changed option, and the other mentions (listed with wide)."""
    face = d['interface']
    parts = [
        f'new {", ".join(face["added"])}' if face['added'] else '',
        f'gone {", ".join(face["removed"])}' if face['removed'] else '',
        f'changed {", ".join(face["changed"])}' if face['changed'] else '',
        f'functions {", ".join(face["functions"])}' if face['functions'] else '',
    ]
    scope = {
        'options': 'only through these options',
        'general': 'in code no option scopes: every caller',
        'prose': 'only comments or help text: no behavior',
    }[face['scope']]
    out = [f'    changed: {"; ".join(p for p in parts if p) or "no option or function"} ({scope})']
    out.append(
        f'    code that runs it with a changed option or calls a changed function ({len(d["uses"]) + len(d["calls"])}):'
    )
    rows = [(p, n, u, t) for p, n, u, t in d['uses']] + [(p, n, f + '()', t) for p, n, f, t in d['calls']]
    out += [f'      {p}:{n}  {u}  | {snippet(t)}' for p, n, u, t in sorted(set(rows))] or ['      (none)']
    quiet = d['quiet']
    out.append(
        f'    code that runs or imports it, no changed option: {len(quiet)} file(s)'
        + (
            ' (affected too: the change is not scoped to options)'
            if face['scope'] == 'general'
            else ' (not affected: the change is scoped to its options)'
        )
    )
    out += [
        f'      {p}: lines {", ".join(map(str, n[:8]))}{" ..." if len(n) > 8 else ""}' for p, n in sorted(quiet.items())
    ]
    out.append(f'    documents that use a changed option ({len(d["documents"])}):')
    out += [f'      {p}:{n}  {u}  | {snippet(t)}' for p, n, u, t in d['documents']] or ['      (none)']
    total = sum(d['others'].values())
    out.append(
        f'    other mentions, no changed option: {total} line(s) in {len(d["others"])} file(s)'
        + ('' if wide or not d['others'] else ' (--wide lists them)')
    )
    if wide:
        out += [f'      {p} ({n})' for p, n in sorted(d['others'].items())]
    return out


def entry_lines(d, wide):
    """The lines of one entry of DEPENDENTS: the history mentions of a gone path, or a changed file with its
    dependents, by its kind: Markdown, configuration, or code."""
    if 'history_mentions' in d:
        return [f'  {d["path"]}: named by {d["history_mentions"]} line(s) of history, left as they are']
    out = [f'  {d["path"]}' + (' (instructions: read each dependent for a conflict)' if d.get('instructions') else '')]
    if d['kind'] == 'markdown':
        out += markdown_entry_lines(d, wide)
    elif d['kind'] in CONFIG_KINDS:
        out += config_entry_lines(d, wide)
    else:
        out += code_entry_lines(d, wide)
    return out


def conflict_lines(c, wide):
    """The lines of the conflicts to read of a new or changed rule or script: its rows, the first CONFLICT_ROWS
    unless wide, and how many more."""
    state = 'a new' if c['new'] else 'a changed'
    head = (
        'other rules on the same subject, read each for a conflict'
        if c['what'] == 'rule'
        else 'other scripts that may hold the same logic, read each for a conflict'
    )
    out = [f'  {c["path"]} ({state} {c["what"]}): {head} ({len(c["rows"])}):']
    rows = c['rows'] if wide else c['rows'][:CONFLICT_ROWS]
    out += [
        f'      {p}'
        + (f':{n}' if n else '')
        + f'  {w}'
        + (f'; {note}' if note else '')
        + (f'  | {snippet(t)}' if t else '')
        for p, n, w, note, t in rows
    ] or ['      (none)']
    if len(rows) < len(c['rows']):
        out.append(f'      and {len(c["rows"]) - len(rows)} more (--wide lists them)')
    return out


def dependents_lines(report, wide):
    """The DEPENDENTS section: the entry of each changed file, then the conflicts to read; (none) when it has
    neither."""
    out = ['', '## DEPENDENTS']
    for d in report['dependents']:
        out += entry_lines(d, wide)
    for c in report['conflicts']:
        out += conflict_lines(c, wide)
    if not report['dependents'] and not report['conflicts']:
        out.append('  (none)')
    return out


def broken_lines(report):
    """The BROKEN section: each reference that no longer resolves, with where it is."""
    out = ['', f'## BROKEN ({len(report["broken"])})']
    out += [f'  {p}:{n}  {why}' for p, n, why in report['broken']] or ['  (none)']
    return out


def closing_lines(report):
    """The NOTHING ELSE section, what not to run and when to run this again, and the exit line."""
    return [
        '',
        '## NOTHING ELSE',
        '  Run only the checks and tests above, once each, on this change; no whole suite, no lint of other files.',
        '  Read only the dependents above: each must still agree with the change. Fix BROKEN and FAIL first.',
        '  A dependent you change is a change too: run this again before testing it.',
        '  Each test above runs on its own, in any order: a partial run for the files above, no suite beyond it.',
        '  Run this before any test of a change, and before the commit if anything changed since the last test.',
        '  Once its tests and the build pass, commit it at once: the next work starts from a green commit.',
        '',
        f'exit {1 if report["blocking"] else 0}: '
        + ('blocked: a FAIL or BROKEN above' if report['blocking'] else 'nothing blocks'),
    ]


def render(report, wide):
    """The report as text, in a fixed order."""
    out = changes_lines(report)
    out += checks_lines(report)
    out += tests_lines(report)
    out += dependents_lines(report, wide)
    out += broken_lines(report)
    out += closing_lines(report)
    return '\n'.join(out)
