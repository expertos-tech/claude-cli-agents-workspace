"""The operation report of the usage log (product-urgent-fixes BR-11, AC-11): at the end of a skill that changes state,
the numbers of the operation, computed from the events of scripts/usage-log.py and the transcripts of the workspace
with no model involved, kept as one operation entry; a subagent only interprets them into the line of diagnosis.

Usage: python3 -I -B scripts/operation-report.py phase <name> --operation </skill> [--root <dir>]
       python3 -I -B scripts/operation-report.py report --operation </skill> [--since <time>] [--until <time>]
                                                       [--session <id>] [--root <dir>] [--transcripts <dir>]
       python3 -I -B scripts/operation-report.py diagnose --id <id> --line <text> [--root <dir>]
       python3 -I -B scripts/operation-report.py --help

With the usage log off (scripts/usage-log.py status), every command prints one line, writes nothing and exits 0: the
footer of the skill (scripts/run-record.py footer) is what the person sees either way.

phase <name> --operation </skill>
        Marks the start of a phase of the operation: one phase event (operation, name, session) in the usage log.
        The skill marks `start` as it begins, then one phase per numbered step it runs (`2`, `3-review`...); the
        names are short labels (letters, digits and ._:@/+-).
report --operation </skill> [--since <time>] [--until <time>] [--session <id>]
        Computes the numbers of the operation in (since, until] and writes its entry: since defaults to the last
        `start` phase of that operation in the session (none in the last 2 days: exit 1), until to now, the session
        to CLAUDE_CODE_SESSION_ID (none: every session of the window). Prints the entry as one JSON line. The entry,
        in logs/usage/operations.jsonl (the folder 700, the file 600, a link refused; entries older than 30 days
        dropped when it is written):
          id            the first 12 hex digits of the SHA-256 of the operation, the session and since: the same
                        operation reported again replaces its entry, keeping its diagnosis
          operation, session, since, until, version (bash scripts/aiwp.sh version --exact, null when it fails)
          total_s       until minus since
          phases        [{name, s}]: each phase mark to the next one (the last to until); time before the first mark
                        is the phase "before"; no mark at all: one phase "all"
          waiting_s     the time waiting for the person: each message the person typed (a queued one is no wait)
                        minus the last record of the assistant before it, plus each AskUserQuestion from its call to
                        its answer, read from the transcripts
          slowest_tools the 5 slowest tool calls [{tool, ms, skill|agent}] (tool-start to tool-end of the same id)
          unfinished    the tool calls with a start and no end (refused or interrupted)
          repeats       the tool calls made more than once with the same input [{tool, times, key}]: key is the first
                        8 hex digits of the SHA-256 of the input, never the input itself
          refusals      [{guard, decision, count}] of the refusal events
          subagents     [{agent_id, type, model, effort, tokens_in, tokens_out, s}]
          unanswered    each message of the person left with no text answer [{at, queued, chars}] (queued: sent
                        while the session worked, answered only by a text before its next tool call), never its text
          diagnosis     "" until diagnose writes it
        Run again with the same --since, --until and --session on the same events, it gives the same numbers.
diagnose --id <id> --line <text>
        Writes the line of diagnosis of an entry: one line (line breaks become spaces), at most 300 characters,
        with every known secret pattern removed (scripts/prompt-log.py). Exit 1: no entry with that id.

The diagnosis (the skills, at their end, with the log on): run `report`, then launch one background subagent, model
claude-sonnet-5-5, effort medium, given only the JSON line `report` printed, that interprets the numbers (where the
time went, what repeated, what was refused, which subagent cost the most) into one line and writes it with
`diagnose --id <id> --line '<line>'`; it changes nothing else and reads no file. When the same reply records a session
name (scripts/session-rename.py), the end of that subagent is the rename trigger and no other trigger is launched.

<time>: ISO 8601 (2026-12-08T10:00:00Z; a date alone is its midnight UTC) or epoch seconds.
--root: the workspace root, default the parent of this script's folder. --transcripts: the folder of the transcripts,
default the one Claude Code keeps for the root (scripts/usage-log.py --help).
Nothing of a prompt, a command, a tool's input or output or a file reaches the entry: names, counts and times only.
Exit codes: 0 done (or the log off); 1 the log cannot be read or written, no start mark, no entry with that id;
2 a usage error.
Example: python3 -I -B scripts/operation-report.py phase start --operation /merge
         python3 -I -B scripts/operation-report.py report --operation /merge
         python3 -I -B scripts/operation-report.py diagnose --id 3f2a9c1b7d44 --line 'most time went to the review'
"""

import datetime
import fcntl
import hashlib
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OPERATIONS_FILE = 'operations.jsonl'
LOCK_FILE = '.operations.lock'
EXIT_OK, EXIT_FAIL, EXIT_USAGE = 0, 1, 2
START = 'start'
LOOKBACK_SECONDS = 2 * 86400
SLOWEST = 5
REPEATS = 10
DIAGNOSIS_MAX = 300
ASK_TOOL = 'AskUserQuestion'


def load(name, file_name):
    """Returns a script of this folder as a module (its file name has a dash)."""
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, file_name))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


log = load('usage_log_of_operation_report', 'usage-log.py')


class Problem(Exception):
    """A failure that exits 1, with a message for the person."""


def operation_label(text):
    """Returns the operation as the log keeps it (a label, its leading / taken off), or None."""
    return log.label(str(text or '').lstrip('/'))


def session_label(given):
    """Returns the session of the report: the one given, else CLAUDE_CODE_SESSION_ID, when it is a label."""
    return log.label(given) if given is not None else log.session_of({})


def mark(root, name, operation):
    """Appends one phase event to the usage log; returns the line to print."""
    event = {
        'event': 'phase',
        'session': log.session_of({}),
        'cwd': log.where(os.getcwd(), root),
        'operation': operation,
        'name': name,
    }
    log.append(root, [event])
    return f'phase: /{operation} {name}'


def start_mark(root, operation, session, until):
    """Returns the time of the last start phase of the operation (in the session, when given) in the 2 days before
    until, or None."""
    found = None
    for event in log.log_events(root, until - LOOKBACK_SECONDS, until):
        if event.get('event') != 'phase' or event.get('operation') != operation or event.get('name') != START:
            continue
        if session is None or event.get('session') == session:
            found = event['at']
    return found


def mine(item, session, key='session'):
    """True when the item belongs to the session (every item when session is None)."""
    return session is None or item.get(key) == session


def phases(events, operation, since, until):
    """Returns [{name, s}]: each phase mark of the operation to the next one, the last to until; the time before the
    first mark is the phase "before"; no mark at all: one phase "all"."""
    marks = [e for e in events if e.get('event') == 'phase' and e.get('operation') == operation]
    if not marks:
        return [{'name': 'all', 's': round(until - since, 3)}]
    found = []
    if marks[0]['at'] - since > 0.01:
        found.append({'name': 'before', 's': round(marks[0]['at'] - since, 3)})
    for index, event in enumerate(marks):
        end = marks[index + 1]['at'] if index + 1 < len(marks) else until
        found.append({'name': log.label(event.get('name')) or 'phase', 's': round(end - event['at'], 3)})
    return found


def blocks(record):
    """Returns the content blocks of a transcript record's message (dicts only)."""
    content = (record.get('message') or {}).get('content') if isinstance(record.get('message'), dict) else None
    return [b for b in content if isinstance(b, dict)] if isinstance(content, list) else []


def waiting(records, session):
    """Returns the seconds the operation waited for the person: each typed message minus the last assistant record of
    the main chain before it, plus each AskUserQuestion from its call to its answer."""
    total, last_assistant, asked = 0.0, None, {}
    for record in records:
        if not mine(record, session, 'sessionId') or record.get('isSidechain'):
            continue
        at = record['_at']
        if record.get('type') == 'assistant':
            last_assistant = at
            for block in blocks(record):
                if block.get('type') == 'tool_use' and block.get('name') == ASK_TOOL and block.get('id'):
                    asked[block['id']] = at
            continue
        for block in blocks(record):
            if block.get('type') == 'tool_result' and block.get('tool_use_id') in asked:
                total += at - asked.pop(block['tool_use_id'])
        message = log.person_message(record)
        if message is not None and not message[0] and last_assistant is not None:
            total += at - last_assistant
            last_assistant = None
    return round(total, 3)


def slowest(tools):
    """Returns the SLOWEST slowest finished tool calls: [{tool, ms, skill|agent}]."""
    done = sorted((t for t in tools if t.get('ms') is not None), key=lambda t: (-t['ms'], t.get('tool') or '', t['at']))
    found = []
    for tool in done[:SLOWEST]:
        item = {'tool': tool.get('tool'), 'ms': tool['ms']}
        for key in ('skill', 'agent'):
            if tool.get(key):
                item[key] = tool[key]
        found.append(item)
    return found


def repeats(records, session):
    """Returns the tool calls made more than once with the same input: [{tool, times, key}], key the first 8 hex digits
    of the SHA-256 of the input."""
    counts = {}
    for record in records:
        if record.get('type') != 'assistant' or not mine(record, session, 'sessionId'):
            continue
        for block in blocks(record):
            if block.get('type') != 'tool_use':
                continue
            text = json.dumps(block.get('input'), sort_keys=True, ensure_ascii=True, default=str)
            key = (log.label(block.get('name')) or 'tool', hashlib.sha256(text.encode()).hexdigest()[:8])
            counts[key] = counts.get(key, 0) + 1
    found = [{'tool': tool, 'times': times, 'key': key} for (tool, key), times in counts.items() if times > 1]
    return sorted(found, key=lambda item: (-item['times'], item['tool'], item['key']))[:REPEATS]


def refusals(events):
    """Returns [{guard, decision, count}] of the refusal events."""
    counts = {}
    for event in events:
        key = (event.get('guard') or '?', event.get('decision') or '?')
        counts[key] = counts.get(key, 0) + 1
    return [{'guard': g, 'decision': d, 'count': c} for (g, d), c in sorted(counts.items())]


def subagents(found, tools):
    """Returns [{agent_id, type, model, effort, tokens_in, tokens_out, s}], the type from the Agent call that launched
    each one."""
    types = {t.get('agent_id'): t.get('agent') for t in tools if t.get('agent_id')}
    efforts = {t.get('agent_id'): t.get('effort') for t in tools if t.get('agent_id')}
    items = []
    for agent in sorted(found, key=lambda a: (a['start'], a['agent_id'])):
        items.append(
            {
                'agent_id': agent['agent_id'],
                'type': types.get(agent['agent_id']),
                'model': agent.get('model'),
                'effort': agent.get('effort') or efforts.get(agent['agent_id']),
                'tokens_in': agent.get('tokens_in'),
                'tokens_out': agent.get('tokens_out'),
                's': round(agent['end'] - agent['start'], 3),
            }
        )
    return items


def unanswered(messages, session):
    """Returns the messages of the person in the window that got no text answer, in order: [{at, queued, chars}]."""
    return [
        {'at': log.stamp(m['at']), 'queued': m['queued'], 'chars': m['chars']}
        for m in messages
        if mine(m, session) and not m['answered'] and m.get('at') is not None
    ]


def entry_id(operation, session, since):
    """Returns the id of an entry: the same operation, session and start give the same id."""
    return hashlib.sha256(f'{operation}\n{session or ""}\n{log.stamp(since)}'.encode()).hexdigest()[:12]


def numbers(root, operation, session, since, until, transcripts=None):
    """Returns the entry of an operation in (since, until]: every number of BR-11, computed from the window of the
    usage log only; the same events give the same entry."""
    found = log.window(root, since, until, transcripts)
    events = [e for e in found['events'] if mine(e, session)]
    tools = [t for t in found['tools'] if mine(t, session)]
    return {
        'id': entry_id(operation, session, since),
        'operation': '/' + operation,
        'session': session,
        'since': log.stamp(since),
        'until': log.stamp(until),
        'total_s': round(until - since, 3),
        'phases': phases(events, operation, since, until),
        'waiting_s': waiting(found['records'], session),
        'slowest_tools': slowest(tools),
        'unfinished': sum(1 for t in tools if t.get('ms') is None),
        'repeats': repeats(found['records'], session),
        'refusals': refusals([e for e in found['refusals'] if mine(e, session)]),
        'subagents': subagents([a for a in found['subagents'] if mine(a, session)], tools),
        'unanswered': unanswered(found['messages'], session),
        'diagnosis': '',
    }


def operations_path(root):
    """Returns the file of the operation entries, its folder made (700) when missing; a link is refused."""
    folder = os.path.join(root, log.LOG_DIR)
    if os.path.islink(folder) or os.path.islink(os.path.dirname(folder)):
        raise OSError('the folder of the usage log is a link')
    os.makedirs(folder, mode=0o700, exist_ok=True)
    path = os.path.join(folder, OPERATIONS_FILE)
    if os.path.islink(path):
        raise OSError('the file of the operations is a link')
    return path


def read_entries(path):
    """Returns the entries of the operations file (a line that is no JSON object is skipped)."""
    try:
        with open(path, encoding='utf-8') as handle:
            lines = handle.read().splitlines()
    except FileNotFoundError:
        return []
    entries = []
    for line in lines:
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if isinstance(entry, dict):
            entries.append(entry)
    return entries


def rewrite(root, change, now=None):
    """Changes the operation entries under a lock: change(entries) alters the list and returns a result; the file is
    written whole (600) through a new file that replaces it, without the entries older than the log keeps."""
    moment = now if now is not None else datetime.datetime.now(datetime.timezone.utc).timestamp()
    path = operations_path(root)
    with open(os.path.join(os.path.dirname(path), LOCK_FILE), 'a', encoding='utf-8') as lock:
        os.chmod(lock.name, 0o600)
        fcntl.flock(lock, fcntl.LOCK_EX)
        entries = read_entries(path)
        result = change(entries)
        keep = log.KEEP_DAYS * 86400
        entries = [e for e in entries if (log.parse_time(e.get('until')) or moment) >= moment - keep]
        temp = f'{path}.{os.getpid()}.tmp'
        descriptor = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, 'O_NOFOLLOW', 0), 0o600)
        try:
            text = ''.join(json.dumps(e, ensure_ascii=True, separators=(',', ':')) + '\n' for e in entries)
            os.write(descriptor, text.encode('ascii'))
        finally:
            os.close(descriptor)
        os.replace(temp, path)
        return result


def store(root, entry):
    """Writes an entry: the one of the same id is replaced, its diagnosis kept; else it is appended."""

    def change(entries):
        """Replaces or appends the entry."""
        for index, old in enumerate(entries):
            if old.get('id') == entry['id']:
                entry['diagnosis'] = old.get('diagnosis') or ''
                entries[index] = entry
                return
        entries.append(entry)

    rewrite(root, change)


def diagnose(root, ident, line):
    """Writes the line of diagnosis of an entry; returns False when there is no entry with that id."""
    scrub = load('prompt_log_of_operation_report', 'prompt-log.py').scrub
    text = scrub(' '.join(str(line).split()))[:DIAGNOSIS_MAX]

    def change(entries):
        """Sets the diagnosis of the entry of that id."""
        for entry in entries:
            if entry.get('id') == ident:
                entry['diagnosis'] = text
                return True
        return False

    return rewrite(root, change)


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


def cmd_phase(root, words, options):
    """phase <name> --operation </skill>."""
    name = log.label(words[0]) if len(words) == 1 else None
    operation = operation_label(options.get('--operation'))
    if name is None or operation is None:
        return usage_error('phase needs one name and --operation, each a short label')
    if not log.is_on(root):
        print('usage log: off: no phase recorded')
        return EXIT_OK
    print(mark(root, name, operation))
    return EXIT_OK


def cmd_report(root, options):
    """report --operation </skill> [--since] [--until] [--session] [--transcripts]."""
    operation = operation_label(options.get('--operation'))
    if operation is None:
        return usage_error('report needs --operation, a short label')
    until_text = options.get('--until')
    until = log.parse_time(until_text) if until_text else datetime.datetime.now(datetime.timezone.utc).timestamp()
    since = log.parse_time(options['--since']) if '--since' in options else None
    if until is None or ('--since' in options and since is None):
        return usage_error('--since and --until take an ISO time or epoch seconds')
    if not log.is_on(root):
        print('usage log: off: no operation report')
        return EXIT_OK
    session = session_label(options.get('--session'))
    if since is None:
        since = start_mark(root, operation, session, until)
        if since is None:
            raise Problem(f'no start phase of /{operation} in the last 2 days: give --since')
        since -= 0.001
    if since >= until:
        return usage_error('--since must come before --until')
    entry = numbers(root, operation, session, since, until, options.get('--transcripts'))
    entry['version'] = log.version(root)
    store(root, entry)
    print(json.dumps(entry, ensure_ascii=True, sort_keys=True))
    return EXIT_OK


def cmd_diagnose(root, options):
    """diagnose --id <id> --line <text>."""
    ident, line = options.get('--id'), options.get('--line')
    if not ident or line is None or not line.strip():
        return usage_error('diagnose needs --id and --line')
    if not log.is_on(root):
        print('usage log: off: no diagnosis recorded')
        return EXIT_OK
    if not diagnose(root, ident, line):
        raise Problem(f'no operation entry with id {ident}')
    print(f'diagnosis: {ident}')
    return EXIT_OK


def main(argv=None):
    """Entry point; returns the exit code."""
    argv = sys.argv[1:] if argv is None else list(argv)
    if not argv or argv[0] in ('--help', '-h') or '--help' in argv:
        print(__doc__, file=sys.stdout if argv else sys.stderr)
        return EXIT_OK if argv else EXIT_USAGE
    command, rest = argv[0], argv[1:]
    names = {
        'phase': ('--operation', '--root'),
        'report': ('--operation', '--since', '--until', '--session', '--root', '--transcripts'),
        'diagnose': ('--id', '--line', '--root'),
    }
    if command not in names:
        return usage_error(f'unknown command: {command}')
    parsed = options_of(rest, names[command])
    if isinstance(parsed, str):
        return usage_error(parsed)
    options, words = parsed
    if words and command != 'phase':
        return usage_error(f'{command} takes no word {words[0]!r}')
    root = os.path.abspath(options.get('--root', ROOT))
    if not os.path.isdir(root):
        return usage_error(f'--root needs an existing folder, got {root!r}')
    try:
        if command == 'phase':
            return cmd_phase(root, words, options)
        if command == 'report':
            return cmd_report(root, options)
        return cmd_diagnose(root, options)
    except Problem as problem:
        print(f'error: {problem}', file=sys.stderr)
        return EXIT_FAIL
    except OSError as problem:
        print(f'error: the usage log cannot be read or written: {problem.strerror or problem}', file=sys.stderr)
        return EXIT_FAIL


if __name__ == '__main__':
    sys.exit(main())
