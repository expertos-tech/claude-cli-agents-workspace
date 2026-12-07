"""The developer's effort-ladder counter, one per item, and the next step of the ladder (rules/models.md "Effort
ladder"), so the ladder never depends on the model remembering it.

Usage: python3 -I -B scripts/attempts.py record <work> <item> --effort <effort> --cause <text> --approach <text>
                                               --result failed|fixed [--class <class>]
       python3 -I -B scripts/attempts.py next <work> <item> [--start <effort>]
       python3 -I -B scripts/attempts.py grant <work> <item> xhigh
       python3 -I -B scripts/attempts.py show <work> [<item>]
       python3 -I -B scripts/attempts.py --help

--root <dir>, before the command, takes <dir> in place of the workspace root (the folder above scripts/): the root of
a checkout whose work folders live elsewhere, such as a maintenance repository. It must be an existing folder.

<effort> is low, medium, high or xhigh; max is always refused. <class> is code (the default), infrastructure,
service-down, resources or contradictory. An item is one failing check, test or finding.

The counter is .work/clones/<work>/attempts.json under the workspace root (the folder above scripts/), written and read
only by this script: {"attempts": [{"item", "effort", "class", "cause", "approach", "result"}, ...]}, one object per
attempt, in order. It survives sessions; deleting the work folder (a start over) resets it, and close <work> deletes
it with the folder. <work> must be an existing folder of .work/clones/. Spaces and line breaks in <item> and the texts
are collapsed to one space; a | is kept (show escapes it as \\|, so each attempt stays one row of the table).

record <work> <item> --effort <effort> --cause <text> --approach <text> --result failed|fixed [--class <class>]
        Appends one attempt, after it was made. Refused (exit 2): an approach already recorded for the item in a code
        attempt (the same text, case and spaces aside: each attempt changes its approach), --effort max, an item already
        fixed (a new failure is a new item).
next <work> <item> [--start <effort>]
        Prints one line, step: <step>. <start> is the effort in effect (default medium); one the human gave
        (--start xhigh) is respected. Only the failed attempts of class code count:
          continue at <start>              0 or 1 failed
          subagent developer at high       2 or 3 failed, started below high
          ask the human for xhigh          4 failed (2 when started at high), xhigh not granted
          continue at xhigh                xhigh granted, 0 or 1 failed since
          stop: write ## Stopped           2 failed since xhigh was granted, or 2 when started at xhigh (exit 3)
          fixed                            the item has a fixed attempt
        Never prints max.
grant <work> <item> xhigh
        Records that the human granted xhigh for the item (a row with the result granted); once per item.
show <work> [<item>]
        Prints the table, every row or only the item's, to copy into the request's ## Stopped section;
        attempts: none when there is no row.

Writes only the counter file, under a lock, so two sessions never lose a row.
Exit codes: 0 ok; 1 failed (the counter file cannot be read or written, or is not JSON of the shape above: nothing
is written then); 2 usage error or refused;
3 the stop of the ladder reached (next).
Example: python3 -I -B scripts/attempts.py record 2026-12-02-billing test_invoice_total --effort medium \\
             --cause "rounding in tax" --approach "round per line" --result failed
         python3 -I -B scripts/attempts.py next 2026-12-02-billing test_invoice_total
"""

import argparse
import fcntl
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EXIT_OK, EXIT_FAILED, EXIT_USAGE, EXIT_STOP = 0, 1, 2, 3
FILE_NAME = 'attempts.json'
EFFORTS = ('low', 'medium', 'high', 'xhigh')
CLASSES = ('code', 'infrastructure', 'service-down', 'resources', 'contradictory')
RESULTS = ('failed', 'fixed')
GRANTED = 'granted'
GRANT_ROW = ('xhigh', '-', 'the human', 'xhigh granted', GRANTED)
COLUMNS = ('Item', 'Effort', 'Class', 'Cause', 'Approach', 'Result')
KEYS = ('item', 'effort', 'class', 'cause', 'approach', 'result')
HEADER = '| ' + ' | '.join(COLUMNS) + ' |\n| ' + ' | '.join('---' for _ in COLUMNS) + ' |\n'
DEFAULT_START = 'medium'
PER_STEP = 2


class Refused(Exception):
    """A usage error or a refused attempt: exit 2."""


class Failed(Exception):
    """The counter file cannot be read, written or parsed: exit 1."""


class Parser(argparse.ArgumentParser):
    """An argument parser whose errors are Refused, so main prints them in the script's form."""

    def error(self, message):
        """Raises Refused with the message."""
        raise Refused(message)


def clean(text, what):
    """The text with its spaces and line breaks collapsed to one space; refused when empty."""
    collapsed = ' '.join(text.split())
    if not collapsed:
        raise Refused(f'{what} is empty')
    return collapsed


def same_text(a, b):
    """True when two texts are the same, case and spaces aside."""
    return ' '.join(a.split()).casefold() == ' '.join(b.split()).casefold()


def effort(value, what):
    """The effort, refused when it is max or unknown."""
    if value == 'max':
        raise Refused(f'{what} max is never through the ladder')
    if value not in EFFORTS:
        raise Refused(f'{what} must be one of {", ".join(EFFORTS)}, got {value!r}')
    return value


def counter_path(root, work):
    """The counter file of the work; refused when <work> is not an existing folder of .work/clones/."""
    if not work or work in ('.', '..') or '/' in work or '\\' in work or work.startswith('.'):
        raise Refused(f'work {work!r} must be the name of a folder of .work/clones/')
    folder = os.path.join(root, '.work', 'clones', work)
    if os.path.islink(folder) or not os.path.isdir(folder):
        raise Refused(f'no work folder .work/clones/{work}')
    path = os.path.join(folder, FILE_NAME)
    if os.path.islink(path):
        raise Refused(f'.work/clones/{work}/{FILE_NAME} is a link')
    return path


def shown(path):
    """The counter file's path as the messages name it: .work/clones/<work>/attempts.json."""
    return '/'.join(path.split(os.sep)[-4:])


def parse(text, path):
    """The attempts of a counter file as 6-tuples, in order; an empty file has none. Not JSON of the shape
    {"attempts": [{<KEYS>: <text>}, ...]}, or an attempt that is not valid: Failed."""
    if not text.strip():
        return []
    try:
        data = json.loads(text)
    except ValueError as error:
        raise Failed(f'{shown(path)}: not valid JSON: {error}') from error
    if not isinstance(data, dict) or set(data) != {'attempts'} or not isinstance(data['attempts'], list):
        raise Failed(f'{shown(path)}: not a counter: expected {{"attempts": [...]}}')
    rows = []
    for number, entry in enumerate(data['attempts'], 1):
        if not isinstance(entry, dict) or set(entry) != set(KEYS) or not all(isinstance(entry[k], str) for k in KEYS):
            raise Failed(f'{shown(path)}: attempt {number}: expected the texts {", ".join(KEYS)}')
        cells = tuple(entry[k] for k in KEYS)
        item, row_effort, row_class, _cause, _approach, result = cells
        if cells[1:] != GRANT_ROW and (
            row_effort not in EFFORTS or row_class not in CLASSES or result not in RESULTS or not item.strip()
        ):
            raise Failed(f'{shown(path)}: attempt {number}: not a valid attempt: {json.dumps(entry)}')
        rows.append(cells)
    return rows


def dump(rows):
    """The text of a counter file holding the rows."""
    attempts = [dict(zip(KEYS, r)) for r in rows]
    return json.dumps({'attempts': attempts}, indent=2, ensure_ascii=False) + '\n'


def read_rows(path):
    """The rows of the counter file, read under a shared lock; none when it does not exist."""
    try:
        with open(path, encoding='utf-8') as handle:
            fcntl.flock(handle, fcntl.LOCK_SH)
            return parse(handle.read(), path)
    except FileNotFoundError:
        return []
    except (OSError, UnicodeDecodeError) as error:
        raise Failed(f'cannot read {shown(path)}: {error}') from error


def item_rows(rows, item):
    """The rows of one item."""
    return [r for r in rows if r[0] == item]


def append_row(path, item, check, cells):
    """Adds one attempt under an exclusive lock, after the file parses and check(rows of the item) passes; the file
    is rewritten in place only then, so a broken or refused counter is left as it was."""
    try:
        descriptor = os.open(path, os.O_RDWR | os.O_CREAT | getattr(os, 'O_NOFOLLOW', 0), 0o644)
        with open(descriptor, 'r+', encoding='utf-8') as handle:
            fcntl.flock(handle, fcntl.LOCK_EX)
            rows = parse(handle.read(), path)
            check(item_rows(rows, item))
            handle.seek(0)
            handle.truncate()
            handle.write(dump([*rows, (item, *cells)]))
            handle.flush()
            os.fsync(handle.fileno())
    except (OSError, UnicodeDecodeError) as error:
        raise Failed(f'cannot write {shown(path)}: {error}') from error


def is_fixed(rows):
    """True when one of the item's rows is fixed."""
    return any(r[5] == 'fixed' for r in rows)


def cmd_record(root, args):
    """Records one attempt of an item."""
    path = counter_path(root, args.work)
    item = clean(args.item, 'item')
    row_effort = effort(args.effort, '--effort')
    if args.result not in RESULTS:
        raise Refused(f'--result must be failed or fixed, got {args.result!r}')
    if args.row_class not in CLASSES:
        raise Refused(f'--class must be one of {", ".join(CLASSES)}, got {args.row_class!r}')
    cause = clean(args.cause, '--cause')
    approach = clean(args.approach, '--approach')

    def check(rows):
        """Refuses an attempt on a fixed item or one that repeats the approach of a code attempt."""
        if is_fixed(rows):
            raise Refused(f'{item} is already fixed: a new failure is a new item')
        if args.row_class == 'code':
            for r in rows:
                if r[2] == 'code' and same_text(r[4], approach):
                    raise Refused(f'approach already tried for {item}: {r[4]} (each attempt changes its approach)')

    append_row(path, item, check, (row_effort, args.row_class, cause, approach, args.result))
    print(f'recorded: {item} {row_effort} {args.row_class} {args.result}')
    return EXIT_OK


def cmd_grant(root, args):
    """Records that the human granted xhigh for an item."""
    path = counter_path(root, args.work)
    item = clean(args.item, 'item')
    if effort(args.level, 'grant') != 'xhigh':
        raise Refused(f'only xhigh is granted, got {args.level!r}')

    def check(rows):
        """Refuses a grant on a fixed item or a second grant."""
        if is_fixed(rows):
            raise Refused(f'{item} is already fixed')
        if any(r[5] == GRANTED for r in rows):
            raise Refused(f'xhigh already granted for {item}')

    append_row(path, item, check, GRANT_ROW)
    print(f'granted: {item} xhigh')
    return EXIT_OK


def step(rows, start):
    """The next step of the ladder for the item's rows and the effort in effect: (text, exit code)."""
    if is_fixed(rows):
        return 'fixed', EXIT_OK
    failed = 0
    granted = None
    for r in rows:
        if r[5] == GRANTED:
            granted = 0 if granted is None else granted
        elif r[2] == 'code' and r[5] == 'failed':
            failed += 1
            if granted is not None:
                granted += 1
    if start == 'xhigh' or granted is not None:
        tried = failed if start == 'xhigh' else granted
        if tried >= PER_STEP:
            return 'stop: write ## Stopped', EXIT_STOP
        return 'continue at xhigh', EXIT_OK
    climbs = 0 if start == 'high' else PER_STEP
    if failed < PER_STEP and climbs:
        return f'continue at {start}', EXIT_OK
    if failed < climbs + PER_STEP:
        return ('subagent developer at high' if climbs else 'continue at high'), EXIT_OK
    return 'ask the human for xhigh', EXIT_OK


def cmd_next(root, args):
    """Prints the next step of the ladder for an item."""
    path = counter_path(root, args.work)
    item = clean(args.item, 'item')
    start = effort(args.start, '--start')
    text, code = step(item_rows(read_rows(path), item), start)
    print(f'step: {text}')
    return code


def cell(text):
    """One cell of the table: line breaks and runs of spaces as one space, a | escaped as \\|."""
    return ' '.join(text.split()).replace('|', '\\|')


def table_row(row):
    """One line of the table for one attempt."""
    return '| ' + ' | '.join(cell(c) for c in row) + ' |\n'


def cmd_show(root, args):
    """Prints the table of the work, or of one item."""
    path = counter_path(root, args.work)
    rows = read_rows(path)
    if args.item is not None:
        rows = item_rows(rows, clean(args.item, 'item'))
    if not rows:
        print('attempts: none')
        return EXIT_OK
    sys.stdout.write(HEADER + ''.join(table_row(r) for r in rows))
    return EXIT_OK


def parse_args(argv):
    """The parsed command line."""
    parser = Parser(prog='attempts.py', add_help=False)
    commands = parser.add_subparsers(dest='command', required=True, parser_class=Parser)
    record = commands.add_parser('record', add_help=False)
    record.add_argument('work')
    record.add_argument('item')
    record.add_argument('--effort', required=True)
    record.add_argument('--cause', required=True)
    record.add_argument('--approach', required=True)
    record.add_argument('--result', required=True)
    record.add_argument('--class', dest='row_class', default='code')
    following = commands.add_parser('next', add_help=False)
    following.add_argument('work')
    following.add_argument('item')
    following.add_argument('--start', default=DEFAULT_START)
    grant = commands.add_parser('grant', add_help=False)
    grant.add_argument('work')
    grant.add_argument('item')
    grant.add_argument('level')
    show = commands.add_parser('show', add_help=False)
    show.add_argument('work')
    show.add_argument('item', nargs='?')
    return parser.parse_args(argv)


COMMANDS = {'record': cmd_record, 'next': cmd_next, 'grant': cmd_grant, 'show': cmd_show}


def main(argv=None, root=ROOT):
    """Runs one command; returns the exit code."""
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ['--root']:
        if len(argv) < 2 or not os.path.isdir(argv[1]):
            print('error: --root needs an existing folder', file=sys.stderr)
            return EXIT_USAGE
        root, argv = argv[1], argv[2:]
    if not argv or argv[0] in ('--help', '-h') or '--help' in argv[1:3]:
        print(__doc__, file=sys.stdout if argv else sys.stderr)
        return EXIT_OK if argv else EXIT_USAGE
    try:
        args = parse_args(argv)
        return COMMANDS[args.command](root, args)
    except Refused as error:
        print(f'error: {error}', file=sys.stderr)
        return EXIT_USAGE
    except Failed as error:
        print(f'error: {error}', file=sys.stderr)
        return EXIT_FAILED


if __name__ == '__main__':
    sys.exit(main())
