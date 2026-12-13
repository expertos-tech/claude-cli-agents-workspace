#!/usr/bin/env python3
"""Checks that the pending requests of a data root follow the format of the index (rules/request-writing.md "Request
format" and "Index"): read only, it names what each request still has to change, so a session converts it first."""

import argparse
import json
import re
import sys
from pathlib import Path

USAGE_EPILOG = """\
What it checks, per request of requests/to-do/ and requests/doing/ (or only the names given):
  - the line "**Session:** rq-<a>-<b> | rq-<c>-<d>" right below the title (two words or more each: a loose request
    carries the name its session took, rq-fix-quando-request), then the line "This prompt is a development
    environment; our only concern is the security of the data.";
  - no "**Project:**", "**State:**", "Size:", priority, model or effort line in the file: the index holds them;
  - an adjustment (no "## 11." heading and no "### step<n>:" heading): no "## " heading, a "**What:**" line, a
    "**Effort:** low|medium|high" line, and no steps in the index;
  - any other size: "## 11. Steps and effort" with one "### step<n>:" heading per step and no table in it, and the
    index steps the same ids in the same order, each with its profile, model, effort and status;
  - each required "after" of the index named in a section "Depends on";
  - the index fields summary, keywords and type set, and focus unless --no-focus.

Exit codes: 0 every request checked follows the format; 1 at least one does not (each listed with what it lacks);
2 usage error or an unreadable index.
Examples:
  python3 -I -B scripts/request-format.py --root custom
  python3 -I -B workspace/scripts/request-format.py --root maintainers --no-focus index-json-revalidate
"""

SESSION_RE = re.compile(r'^\*\*Session:\*\* rq-[a-z0-9]+(?:-[a-z0-9]+)+ \| rq-[a-z0-9]+(?:-[a-z0-9]+)+$')
SECURITY_LINE = 'This prompt is a development environment; our only concern is the security of the data.'
FORBIDDEN_RE = re.compile(r'^(\*\*(Project|State|Priority|Model):\*\*|Size:|\*\*Size:\*\*)')
STEP_RE = re.compile(r'^### (step[0-9]+):')
EFFORT_RE = re.compile(r'^\*\*Effort:\*\* (low|medium|high)\s*$')
EFFORT_LINE_RE = re.compile(r'^\*\*Effort:\*\*')
DEPENDS_LINE_RE = re.compile(r'^\*\*Depends on:\*\*\s*(.*)$')
STATUSES = ('to-do', 'doing')


def load_entries(root):
    """{name: entry} of the requests index of a data root; raises ValueError when it cannot be read."""
    path = root / 'requests' / 'index.json'
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f'cannot read {path}: {exc}') from exc
    return {item['name']: item for item in data.get('items', []) if item.get('kind', 'request') == 'request'}


def section(lines, prefix):
    """The lines of the "## " section whose heading starts with prefix, up to the next "## " heading."""
    out, inside = [], False
    for line in lines:
        if line.startswith('## '):
            inside = line.startswith(prefix)
            continue
        if inside:
            out.append(line)
    return out


def head_lines(lines):
    """The first eight non-empty lines after the title."""
    body = [line for line in lines[1:] if line.strip()]
    return body[:8]


def depends_names(lines):
    """The requests named by "Depends on": each "<name>:" line (or "- <name>:") of a "## Depends on" section, and each
    "<name>:" of an adjustment's "**Depends on:** <name>: <why>[; <name>: <why>]" line."""
    names = set()
    for line in section(lines, '## Depends on'):
        match = re.match(r'^\s*(?:[-*]\s+)?`?([a-z0-9][a-z0-9.-]*)`?:', line)
        if match:
            names.add(match.group(1))
    for line in lines:
        match = DEPENDS_LINE_RE.match(line)
        if match:
            names.update(re.findall(r'(?:^|;\s*)`?([a-z0-9][a-z0-9.-]*)`?:', match.group(1)))
    return names


def check_request(text, entry, need_focus):
    """The list of what a request (its file's text and its index entry) lacks of the format; empty: it follows it."""
    lines = text.splitlines()
    gaps = []
    if not lines or not lines[0].startswith('# '):
        gaps.append('no "# " title on the first line')
    head = head_lines(lines)
    if not head or not SESSION_RE.match(head[0]):
        gaps.append('no "**Session:** rq-<a>-<b> | rq-<c>-<d>" line right below the title')
    if SECURITY_LINE not in head[:3]:
        gaps.append('no security line right after the session line')
    for line in lines:
        if FORBIDDEN_RE.match(line.strip()):
            gaps.append(f'a line the index holds: "{line.strip()[:60]}"')
            break
    step_ids = [m.group(1) for m in (STEP_RE.match(line) for line in lines) if m]
    has_steps_section = any(line.startswith('## 11.') for line in lines)
    index_steps = entry.get('steps') or []
    if not has_steps_section and not step_ids:
        if any(line.startswith('## ') for line in lines):
            gaps.append('an adjustment with "## " headings: use the short form (**What:**, **Where:**, **Done when:**)')
        if not any(line.startswith('**What:**') for line in lines):
            gaps.append('an adjustment with no "**What:**" line')
        if not any(EFFORT_RE.match(line) for line in lines):
            if any(EFFORT_LINE_RE.match(line) for line in lines):
                gaps.append('an adjustment whose "**Effort:**" line holds more than the level (low|medium|high)')
            else:
                gaps.append('an adjustment with no "**Effort:** low|medium|high" line')
        if index_steps:
            gaps.append('an adjustment with steps in the index')
    else:
        steps_lines = section(lines, '## 11.')
        if any(line.lstrip().startswith('|') for line in steps_lines):
            gaps.append('a table in "11. Steps and effort": one "### step<n>:" heading per step, effort in the index')
        if not step_ids:
            gaps.append('no "### step<n>:" heading')
        ids = [step.get('id') for step in index_steps]
        if ids != step_ids:
            gaps.append(f'index steps {ids or "none"} differ from the headings {step_ids or "none"}')
        for step in index_steps:
            missing = [key for key in ('profile', 'model', 'effort', 'status') if not step.get(key)]
            if missing:
                gaps.append(f'index step {step.get("id")} without {", ".join(missing)}')
    required = [a['name'] for a in entry.get('after') or [] if a.get('order') == 'required']
    if required:
        named = depends_names(lines)
        absent = [name for name in required if name not in named]
        if absent:
            gaps.append(f'required after not named in "Depends on": {", ".join(absent)}')
    fields = ['summary', 'keywords', 'type'] + (['focus'] if need_focus else [])
    unset = [field for field in fields if not entry.get(field)]
    if unset:
        gaps.append(f'index fields not set: {", ".join(unset)}')
    return gaps


def main(argv=None):
    """Parses the arguments, checks the requests and prints one line per request with gaps, then a summary."""
    parser = argparse.ArgumentParser(
        prog='request-format.py',
        description=__doc__,
        epilog=USAGE_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument('--root', required=True, help='the data root: custom/ in a workspace, maintainers/ here')
    parser.add_argument('--no-focus', action='store_true', help='do not require focus (one project: the maintenance)')
    parser.add_argument('--json', action='store_true', help='print {name: [gaps]} as JSON')
    parser.add_argument('names', nargs='*', help='only these requests (name or name.md); default: to-do and doing')
    args = parser.parse_args(argv)
    root = Path(args.root)
    try:
        entries = load_entries(root)
    except ValueError as exc:
        print(f'error: {exc}', file=sys.stderr)
        return 2
    names = [n.removesuffix('.md').removeprefix('request:') for n in args.names]
    if not names:
        names = sorted(n for n, e in entries.items() if e.get('status') in STATUSES)
    report = {}
    for name in names:
        entry = entries.get(name)
        if entry is None:
            print(f'error: no request {name} in {root}/requests/index.json', file=sys.stderr)
            return 2
        path = root.parent / entry['path']
        try:
            text = path.read_text(encoding='utf-8')
        except OSError as exc:
            print(f'error: cannot read {path}: {exc}', file=sys.stderr)
            return 2
        report[name] = check_request(text, entry, not args.no_focus)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        for name, gaps in report.items():
            if gaps:
                print(f'convert {name}: ' + '; '.join(gaps))
        bad = sum(1 for gaps in report.values() if gaps)
        print(f'summary: {len(report)} requests, {len(report) - bad} in the format, {bad} to convert')
        if bad:
            print(
                'next: convert each in a work branch by rules/request-writing.md "Request format" and "Index"'
                ' (the file, then index set <name> steps=... type=...), then run this again'
            )
    return 1 if any(report.values()) else 0


if __name__ == '__main__':
    sys.exit(main())
