"""The bug reports of /bug-report (product-urgent-fixes BR-12, AC-12): what the person says happened, with the time, the
session, the operation running, the exact version, the last errors and the operating system, in a Markdown report of
the custom layer ready to send to the product; and one document of the reports of a period, ordered by severity, ready
to become a plan. It works with the usage log on or off.

Usage: python3 -I -B scripts/bug-report.py write --text <text> [--severity <severity>] [--operation </skill>]
                                                [--root <dir>]
       python3 -I -B scripts/bug-report.py context <report> --line <text> [--root <dir>]
       python3 -I -B scripts/bug-report.py gather --since <date> [--until <date>] [--root <dir>]
       python3 -I -B scripts/bug-report.py --help

write --text <text> [--severity critical|high|medium|low] [--operation </skill>]
        Writes custom/bug-reports/<yyyy-mm-dd>-<words>.md (the folder made when missing; the file 600; -2, -3... when
        the name is taken) and prints its path. It holds: the person's text; the severity (default medium); the time
        (UTC); the session (CLAUDE_CODE_SESSION_ID, else none); the operation (--operation, else with the usage log on
        the last skill or command of the session in the last 2 hours, else unknown); the version (bash
        scripts/aiwp.sh version --exact, else unknown); the operating system and Python; whether the usage log is on;
        the last 5 failed runs of the execution records under .work/logs/ (scripts/run-record.py: the time, the test,
        the exit code, the class and the failure signature; those of the session when it is known), the failed
        command being the test of the last one; with the usage log on, the refusals, the tool calls with no end and
        the hooks that failed in the last 2 hours (scripts/usage-log.py). A section "Context" is left for the
        subagent of /bug-report.
context <report> --line <text>
        Appends one line to the section "Context" of a report of custom/bug-reports/ (the subagent of /bug-report:
        what the session was doing, the error it saw).
gather --since <date> [--until <date>]
        Writes custom/bug-reports/gathered-<since>-to-<until>.md (600) with every report of that period (by its
        time; --until included, default today), ordered by severity (critical, high, medium, low), then by time: a
        table, then each report. Prints its path; no report in the period: says so, writes nothing.

Before anything is written, every text (the person's, each context line and the whole report) is cleaned: the known
secret patterns are removed (scripts/prompt-log.py), the home folder becomes ~ and the workspace root <workspace>, and
each match of the terms list (AIWP_TERMS_FILE, else custom/core-terms.txt: one extended regex per line, any case, the
format scripts/check-workspace.sh reads, matched by grep -i -E as it does) is replaced by [company term removed]. The
choice is to remove, never to refuse, so a report always reaches the person; only a text that still matches after
cleaning (or a terms list that cannot be read) is refused, writing nothing. A report holds no prompt other than the
person's text, and no tool output but the normalized failure signatures.
<date>: YYYY-MM-DD or an ISO 8601 time (UTC when it has no offset). --root: the workspace root, default the parent of
this script's folder.
Exit codes: 0 done; 1 a report that cannot be cleaned, read or written, or a report outside custom/bug-reports/;
2 a usage error.
Example: python3 -I -B scripts/bug-report.py write --text 'the merge stopped with no message' --operation /merge
         python3 -I -B scripts/bug-report.py context custom/bug-reports/2026-12-08-the-merge-stopped.md \\
             --line 'the session was running the review of /merge'
         python3 -I -B scripts/bug-report.py gather --since 2026-12-01
"""

import datetime
import importlib.util
import os
import platform
import re
import subprocess
import sys
import tempfile
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FOLDER = os.path.join('custom', 'bug-reports')
TERMS = os.path.join('custom', 'core-terms.txt')
SEVERITIES = ('critical', 'high', 'medium', 'low')
TERM_REMOVED = '[company term removed]'
RECENT_SECONDS = 2 * 3600
LAST_FAILURES = 5
LAST_EVENTS = 10
SLUG_WORDS = 6
SLUG_MAX = 50
TITLE_MAX = 80
LINE_MAX = 500
EXIT_OK, EXIT_FAIL, EXIT_USAGE = 0, 1, 2


def load(name, file_name):
    """Returns a script of this folder as a module (its file name has a dash)."""
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, file_name))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


log = load('usage_log_of_bug_report', 'usage-log.py')
record = load('run_record_of_bug_report', 'run-record.py')


class Problem(Exception):
    """A failure that exits 1, with a message for the person."""


def utc_now():
    """Returns the current time, UTC, to the second."""
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)


def terms_patterns(root):
    """Returns the patterns of the terms list as check-workspace.sh reads them (a BOM and the blanks around a line
    dropped, blank and # lines ignored), or [] when there is no list; Problem when AIWP_TERMS_FILE names no file."""
    named = os.environ.get('AIWP_TERMS_FILE')
    path = named or os.path.join(root, TERMS)
    if named and not os.path.isfile(named):
        raise Problem('AIWP_TERMS_FILE names no file: the terms were not checked')
    try:
        with open(path, encoding='utf-8-sig') as handle:
            lines = handle.read().splitlines()
    except FileNotFoundError:
        return []
    except (OSError, UnicodeDecodeError) as error:
        raise Problem(f'the terms list cannot be read: {error}') from error
    return [line.strip() for line in lines if line.strip() and not line.strip().startswith('#')]


def grep_terms(patterns, text, only=True):
    """Runs grep -i -E (-o) with the patterns on the text; returns the matched parts (only) or whether any line
    matches. Problem when grep fails."""
    with tempfile.TemporaryDirectory() as folder:
        listed, target = os.path.join(folder, 'patterns'), os.path.join(folder, 'text')
        for path, content in ((listed, '\n'.join(patterns) + '\n'), (target, text)):
            with open(path, 'w', encoding='utf-8') as handle:
                handle.write(content)
        flags = ['-o', '-i', '-E'] if only else ['-q', '-i', '-E']
        try:
            done = subprocess.run(['grep', *flags, '-f', listed, '--', target], capture_output=True, check=False)
        except OSError as error:
            raise Problem(f'grep cannot run: the terms were not checked ({error})') from error
    if done.returncode > 1:
        raise Problem(f'the search of the terms failed (grep {done.returncode}): nothing was written')
    if not only:
        return done.returncode == 0
    return sorted({part for part in done.stdout.decode('utf-8', 'replace').splitlines() if part}, key=len, reverse=True)


def clean(text, root, patterns):
    """Returns the text with the secrets, the home folder, the workspace root and the terms of the list removed;
    Problem when a term still matches after."""
    scrub = load('prompt_log_of_bug_report', 'prompt-log.py').scrub
    cleaned = scrub(text)
    for folder, name in ((os.path.realpath(root), '<workspace>'), (root, '<workspace>')):
        cleaned = cleaned.replace(folder, name)
    home = os.path.expanduser('~')
    if home and home != os.sep:
        cleaned = cleaned.replace(home, '~')
    if patterns:
        for _round in range(3):
            parts = grep_terms(patterns, cleaned)
            if not parts:
                break
            for part in parts:
                cleaned = re.sub(re.escape(part), TERM_REMOVED, cleaned, flags=re.IGNORECASE)
        if grep_terms(patterns, cleaned, only=False):
            raise Problem('a term of the terms list is still in the text after cleaning: nothing was written')
    return cleaned


def one_line(text):
    """Returns the text as one line, at most LINE_MAX characters."""
    return ' '.join(str(text).split())[:LINE_MAX]


def slug(text):
    """Returns the first words of the text as a file name: lower case, no accents, joined by dashes."""
    plain = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode().lower()
    words = re.findall(r'[a-z0-9]+', plain)[:SLUG_WORDS]
    return '-'.join(words)[:SLUG_MAX].strip('-') or 'report'


def failed_runs(root, session):
    """Returns the last failed runs of the execution records under .work/logs/ (of the session when it is known and
    has any), newest last."""
    folder = os.path.join(root, '.work', 'logs')
    records = []
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        path = os.path.join(folder, name, record.RECORD_FILE)
        if record.ID_RE.match(name) and os.path.isfile(path):
            try:
                records.append(record.load_record(path, {'id': name, **dict.fromkeys(record.IDENTITY_KEYS, '')}))
            except record.Failed:
                continue
    scope = {'since': None, 'until': None, 'session': None}
    runs = [r for r in record.footer_runs(records, scope) if r['result'] == record.FAIL]
    if session:
        steps = {(rec.get('id'), s['n']): s.get('session') for rec in records for s in rec['steps']}
        own = [r for r in runs if steps.get((r['record'], r['n'])) == session]
        runs = own or runs
    return runs[-LAST_FAILURES:]


def recent_events(root, session, now):
    """Returns (refusals, unfinished tools, failed hooks, the last operation) of the usage log in the last 2 hours,
    of the session when it is known."""
    found = log.window(root, now - RECENT_SECONDS, now)
    mine = [e for e in found['events'] if not session or e.get('session') == session]
    refusals = [e for e in mine if e.get('event') == 'refusal'][-LAST_EVENTS:]
    tools = [t for t in found['tools'] if t.get('ms') is None and (not session or t.get('session') == session)]
    hooks = [e for e in mine if e.get('event') == 'hook' and e.get('exit') not in (0, None)][-LAST_EVENTS:]
    operation = None
    for event in mine:
        if event.get('event') == 'prompt' and event.get('command'):
            operation = '/' + str(event['command']).lstrip('/')
        elif event.get('event') == 'tool-start' and event.get('skill'):
            operation = '/' + str(event['skill']).lstrip('/')
    return refusals, tools[-LAST_EVENTS:], hooks, operation


def when(epoch):
    """Returns epoch seconds as a UTC ISO time, to the second."""
    moment = datetime.datetime.fromtimestamp(epoch, datetime.timezone.utc).replace(microsecond=0)
    return moment.isoformat().replace('+00:00', 'Z')


def report_text(root, text, severity, operation, now):
    """Returns the Markdown of a new report, not yet cleaned."""
    session = log.session_of({})
    on = log.is_on(root)
    failures = failed_runs(root, session)
    refusals, unfinished, hooks, logged = recent_events(root, session, now.timestamp()) if on else ([], [], [], None)
    system = f'{platform.system()} {platform.release()} {platform.machine()}, Python {platform.python_version()}'
    title = text.strip().splitlines()[0][:TITLE_MAX]
    lines = [
        f'# Bug report: {title}',
        '',
        f'- Severity: {severity}',
        f'- Time: {now.isoformat().replace("+00:00", "Z")}',
        f'- Session: {session or "none"}',
        f'- Operation: {operation or logged or "unknown"}',
        f'- Version: {log.version(root) or "unknown"}',
        f'- Operating system: {system}',
        f'- Usage log: {"on" if on else "off"}',
        f'- Failed command: {"`" + failures[-1]["test"] + "`" if failures else "none recorded"}',
        '',
        '## What happened',
        '',
        text.strip(),
        '',
        '## Last errors',
        '',
    ]
    lines += [
        f'- {when(r["at"]) if r["at"] else "?"} `{r["test"]}` failed ({r["class"]}): {r["signature"]}' for r in failures
    ] or ['- none recorded in the execution records']
    if on:
        lines += ['', '## Usage log (last 2 hours)', '']
        lines += [f'- {when(e["at"])} refused by {e.get("guard")} ({e.get("decision")})' for e in refusals]
        lines += [f'- a call of {t.get("tool")} with no end (refused or interrupted)' for t in unfinished]
        lines += [f'- {when(e["at"])} hook {e.get("hook")} exited {e.get("exit")}' for e in hooks]
        if not (refusals or unfinished or hooks):
            lines.append('- no refusal, unfinished call or failed hook')
    lines += ['', '## Context', '']
    return '\n'.join(lines) + '\n'


def write_private(path, text, exclusive=False):
    """Writes a file 600 whole, through a new file that replaces it (exclusive: refused when it exists)."""
    if exclusive:
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_NOFOLLOW', 0), 0o600)
        with os.fdopen(descriptor, 'w', encoding='utf-8') as handle:
            handle.write(text)
        return
    temp = f'{path}.{os.getpid()}.tmp'
    descriptor = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, 'O_NOFOLLOW', 0), 0o600)
    with os.fdopen(descriptor, 'w', encoding='utf-8') as handle:
        handle.write(text)
    os.replace(temp, path)


def reports_folder(root):
    """Returns custom/bug-reports/ of the root, made when missing; a link is refused."""
    folder = os.path.join(root, FOLDER)
    if os.path.islink(folder):
        raise Problem(f'{FOLDER} is a link: nothing was written')
    os.makedirs(folder, exist_ok=True)
    return folder


def cmd_write(root, text, severity, operation):
    """Writes a new report; returns its path relative to the root."""
    patterns = terms_patterns(root)
    now = utc_now()
    cleaned = clean(report_text(root, text, severity, operation, now), root, patterns)
    words = slug(clean(text, root, patterns))
    folder = reports_folder(root)
    for number in range(1, 100):
        name = f'{now.date().isoformat()}-{words}{"" if number == 1 else "-" + str(number)}.md'
        try:
            write_private(os.path.join(folder, name), cleaned, exclusive=True)
        except FileExistsError:
            continue
        return os.path.join(FOLDER, name)
    raise Problem('no free name for the report')


def report_path(root, given):
    """Returns the absolute path of a report of custom/bug-reports/; Problem for anything else."""
    folder = os.path.realpath(os.path.join(root, FOLDER))
    path = os.path.realpath(given if os.path.isabs(given) else os.path.join(root, given))
    if os.path.dirname(path) != folder or not path.endswith('.md') or not os.path.isfile(path):
        raise Problem(f'not a report of {FOLDER}/: {given}')
    return path


def cmd_context(root, given, line):
    """Appends one cleaned line to the section Context of a report."""
    path = report_path(root, given)
    cleaned = clean(one_line(line), root, terms_patterns(root))
    with open(path, encoding='utf-8') as handle:
        text = handle.read()
    write_private(
        path, text.rstrip('\n') + ('\n\n' if text.rstrip().endswith('## Context') else '\n') + f'- {cleaned}\n'
    )


def day(text, end=False):
    """Returns epoch seconds of a date (its midnight UTC, or the end of that day when end) or an ISO time; None when it
    is neither."""
    if re.fullmatch(r'\d{4}-\d\d-\d\d', text or ''):
        try:
            start = datetime.datetime.fromisoformat(text).replace(tzinfo=datetime.timezone.utc).timestamp()
        except ValueError:
            return None
        return start + 86400 - 0.001 if end else start
    return log.parse_time(text)


def parsed(path):
    """Returns (severity, time, title, body) of a report file, or None when it is no report."""
    try:
        with open(path, encoding='utf-8') as handle:
            text = handle.read()
    except (OSError, UnicodeDecodeError):
        return None
    severity = re.search(r'^- Severity: (\w+)$', text, re.M)
    moment = re.search(r'^- Time: (\S+)$', text, re.M)
    title = re.search(r'^# Bug report: (.*)$', text, re.M)
    at = log.parse_time(moment.group(1)) if moment else None
    if not (severity and title and at is not None):
        return None
    rank = severity.group(1) if severity.group(1) in SEVERITIES else 'medium'
    return rank, at, title.group(1), text


def cmd_gather(root, since_text, until_text):
    """Writes the document of the reports of a period; returns its path, or None when there is none."""
    since = day(since_text)
    until = day(until_text, end=True) if until_text else day(utc_now().date().isoformat(), end=True)
    if since is None or until is None:
        raise ValueError('--since and --until take a date or an ISO time')
    folder = os.path.join(root, FOLDER)
    found = []
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if name.endswith('.md') and not name.startswith('gathered-'):
            item = parsed(os.path.join(folder, name))
            if item and since <= item[1] <= until:
                found.append((SEVERITIES.index(item[0]), item[1], name, item))
    if not found:
        return None
    found.sort(key=lambda entry: entry[:3])
    first, last = when(since)[:10], when(until)[:10]
    lines = [
        f'# Bug reports from {first} to {last}',
        '',
        '| Severity | Time | Report | File |',
        '| --- | --- | --- | --- |',
    ]
    for _rank, at, name, (severity, _at, title, _text) in found:
        lines.append(f'| {severity} | {when(at)} | {title.replace("|", "/")} | `{name}` |')
    for _rank, _at, name, (_severity, _when, _title, text) in found:
        body = re.sub(r'^(#+) ', lambda m: '#' + m.group(1) + ' ', text.strip(), flags=re.M)
        lines += ['', body, '', f'Source: `{FOLDER}/{name}`']
    output = os.path.join(reports_folder(root), f'gathered-{first}-to-{last}.md')
    write_private(output, '\n'.join(lines) + '\n')
    return os.path.join(FOLDER, os.path.basename(output))


def usage_error(message):
    """Prints a usage error and returns its exit code."""
    print(f'error: {message} (--help)', file=sys.stderr)
    return EXIT_USAGE


def options_of(arguments, names):
    """Returns ({name: value}, [positional words]) of the arguments, or a string naming the problem."""
    found, words, rest = {}, [], list(arguments)
    while rest:
        word = rest.pop(0)
        if word in names:
            if not rest:
                return f'{word} needs a value'
            found[word] = rest.pop(0)
        elif word.startswith('--'):
            return f'unknown option: {word}'
        else:
            words.append(word)
    return found, words


def run(command, root, options, words):
    """Runs one command; returns the exit code."""
    if command == 'write':
        text, severity = options.get('--text') or '', options.get('--severity', 'medium')
        if words or not text.strip():
            return usage_error('write needs --text with what happened')
        if severity not in SEVERITIES:
            return usage_error(f'--severity is one of {", ".join(SEVERITIES)}')
        operation = options.get('--operation')
        if operation is not None and not log.label(operation.lstrip('/')):
            return usage_error('--operation needs a skill name, such as /merge')
        print(cmd_write(root, text, severity, operation and '/' + operation.lstrip('/')))
        return EXIT_OK
    if command == 'context':
        if len(words) != 1 or not (options.get('--line') or '').strip():
            return usage_error('context needs one report and --line')
        cmd_context(root, words[0], options['--line'])
        print(f'context: {words[0]}')
        return EXIT_OK
    if words or '--since' not in options:
        return usage_error('gather needs --since')
    try:
        output = cmd_gather(root, options['--since'], options.get('--until'))
    except ValueError as error:
        return usage_error(str(error))
    print(output or 'no report in that period')
    return EXIT_OK


def main(argv=None):
    """Entry point; returns the exit code."""
    argv = sys.argv[1:] if argv is None else list(argv)
    if not argv or argv[0] in ('--help', '-h') or argv[1:2] == ['--help']:
        print(__doc__, file=sys.stdout if argv else sys.stderr)
        return EXIT_OK if argv else EXIT_USAGE
    command, rest = argv[0], argv[1:]
    names = {
        'write': ('--text', '--severity', '--operation', '--root'),
        'context': ('--line', '--root'),
        'gather': ('--since', '--until', '--root'),
    }
    if command not in names:
        return usage_error(f'unknown command: {command}')
    found = options_of(rest, names[command])
    if isinstance(found, str):
        return usage_error(found)
    options, words = found
    root = os.path.abspath(options.get('--root', ROOT))
    if not os.path.isdir(root):
        return usage_error(f'--root needs an existing folder, got {root!r}')
    try:
        return run(command, root, options, words)
    except Problem as problem:
        print(f'error: {problem}', file=sys.stderr)
        return EXIT_FAIL
    except OSError as problem:
        print(f'error: the report cannot be read or written: {problem.strerror or problem}', file=sys.stderr)
        return EXIT_FAIL


if __name__ == '__main__':
    sys.exit(main())
