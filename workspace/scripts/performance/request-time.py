"""Says where the time of a request session goes, from the Claude Code transcripts of a workspace.

Reads the transcripts of the sessions opened at the workspace root and in its work clones (.work/clones/<work>/<repo>,
tmp/work/<work>/<repo> before it), the main thread and the subagents of each (<session>/subagents/), and prints, per
session and in total: the active time (the span less the waiting for the person), the time of the main model, the
waiting for subagents, the time and the runs of the proofs (tests, lint, the gate), the full suites inside and outside
a merge, the runs repeated with no edit since the last one, and the subagents (type, model, effort, duration, proof
runs).
Only aggregates leave the script: no prompt text, no file content, no command text but the name of a proof (the base
name of its script or the name of its tool), no absolute path (a transcript folder is named relative to the root).
Usage: python3 -I -B scripts/performance/request-time.py [--root <dir> | --transcripts <dir>]
           [--last <n> | --since <date> | --all] [--until <date>] [--session <id> [--from <time>] [--to <time>]]
           [--min-active <s>] [--json <file>]

Method
- A thread is the main session file or one file of <session>/subagents/.
- Each gap between two consecutive user or assistant records of a thread goes to one bucket, so the buckets add up to
  the span of the thread: model (the gap ends in an assistant record), the class of the Bash call or the tool whose
  result ends the gap, or a wait (the gap ends in a message). In the main thread a wait is wait-agents while a
  subagent of the session works or a background proof runs, else human; a call the person had to approve is
  permission. Active time is the span less human and permission.
- A Bash call lasts from its tool_use record to its tool_result; a background one until the notification of its task.
- A Bash call gets one class of COMMAND_CLASSES: proof, then git, then read, then other.
- A proof run is a repeat with nothing changed when the same thread ran the same suite before and edited nothing
  since (Edit, Write, sed -i, git merge...).
- A window (--from, --to) measures one request of a long session alone: each thread keeps only its records inside
  it, so the gaps before its first record and after its last are not counted; a Bash call counts when it starts
  inside, its time cut at the end of the window; a subagent with no record inside is left out. The phase in force
  at a moment still reads the commands typed before the window; the request and the merges, only those inside.
"""

import argparse
import collections
import datetime
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FORMAT = 1

# The classes of commands. A Bash call gets the first class one of its simple commands matches: proof, git, read, and
# other when none does. Change the lists here when a script or a tool changes name or role.
#   scripts      patterns over a script's base name and its arguments (bash scripts/check.sh --all -> 'check.sh --all');
#                the proof is named by the base name
#   named        key -> pattern over the path and the arguments of a script no list of scripts knows, of git
#                included; the proof is named by the key
#   tools        first word of a command -> name of the proof; also the image or the package a runner (RUNNERS) runs,
#                by the end of its name (koalaman/shellcheck-alpine, <project>-python-coverage)
#   modules      python3 -m <module> -> name of the proof
#   subcommands  first word -> {an argument: name of the proof}
COMMAND_CLASSES = {
    'proof': {
        # The whole proof of a change, expected once, at the merge.
        'full': {
            'scripts': (
                r'check\.sh',
                r'check-workspace\.sh',
                r'test-install\.sh',
                r'aiwp-gate\.sh',
                r'aiwp-cmds\.sh gate(?! --merge)',
            ),
            'named': {'test-install-e2e': r'tmp/test-install|/test-install/'},
        },
        # One test suite.
        'suite': {
            'scripts': (r'test[-_][\w.*-]+\.(?:sh|py|bats)', r'test_?\*\.(?:sh|py)'),
            'tools': {
                'pytest': 'pytest',
                'python-coverage': 'pytest',
                'coverage': 'pytest',
                'tox': 'tox',
                'bats': 'bats',
                'kcov': 'kcov',
                'jest': 'jest',
                'vitest': 'vitest',
                'playwright': 'playwright',
                'phpunit': 'phpunit',
                'rspec': 'rspec',
                'ctest': 'ctest',
            },
            'modules': {'pytest': 'pytest', 'unittest': 'pytest', 'coverage': 'pytest'},
            'subcommands': {
                'npm': {'test': 'npm-test'},
                'yarn': {'test': 'npm-test'},
                'pnpm': {'test': 'npm-test'},
                'bun': {'test': 'npm-test'},
                'go': {'test': 'go-test'},
                'mvn': {'test': 'mvn-test', 'verify': 'mvn-test'},
                'mvnw': {'test': 'mvn-test', 'verify': 'mvn-test'},
                'gradle': {'test': 'gradle-test', 'check': 'gradle-test'},
                'gradlew': {'test': 'gradle-test', 'check': 'gradle-test'},
                'cargo': {'test': 'cargo-test'},
                'dotnet': {'test': 'dotnet-test'},
                'make': {'test': 'make-test', 'check': 'make-test'},
            },
        },
        # Static checks: lint, format, syntax, scans.
        'lint': {
            'scripts': (r'validate\.sh',),
            'tools': {
                'shellcheck': 'shellcheck',
                'shfmt': 'shfmt',
                'markdownlint': 'markdownlint',
                'markdownlint-cli2': 'markdownlint',
                'ruff': 'ruff',
                'eslint': 'eslint',
                'biome': 'biome',
                'tsc': 'tsc',
                'gitleaks': 'gitleaks',
                'trivy': 'trivy',
                'hadolint': 'hadolint',
                'yamllint': 'yamllint',
            },
            'modules': {'py_compile': 'syntax-check', 'compileall': 'syntax-check', 'json.tool': 'syntax-check'},
            'subcommands': {
                'npm': {'lint': 'npm-lint', 'audit': 'npm-lint', 'build': 'npm-build', 'typecheck': 'npm-lint'},
                'yarn': {'lint': 'npm-lint', 'build': 'npm-build'},
                'pnpm': {'lint': 'npm-lint', 'build': 'npm-build'},
                'go': {'vet': 'go-vet', 'build': 'go-build'},
                'cargo': {'clippy': 'cargo-lint', 'check': 'cargo-lint'},
                'dotnet': {'build': 'dotnet-build'},
                'make': {'lint': 'make-lint'},
            },
        },
        # A proof with a model or a whole flow in the loop: a headless session, a driver script.
        'e2e': {
            'named': {
                'review-fixtures': r'review-fixtures',
                'proof-script': r'^(?:\S*/)?[^/\s]*(?:smoke|proof|e2e|scenario|driver|probe|verify)[^/\s]*(?: |$)',
            },
            'subcommands': {'claude': {'-p': 'claude-headless', '--print': 'claude-headless'}},
        },
    },
    'git': {
        'commands': ('git', 'gh'),
        'scripts': (
            r'caw-work\.sh',
            r'aiwp-flow\.sh',
            r'git-flow\.py',
            r'aiwp-cmds\.sh (?:open|status|push|close|promote|bugfix|gate --merge)',
        ),
    },
    'read': {
        'commands': (
            'cat head tail sed grep rg ls find wc awk stat diff tree file nl sort comm cut jq echo printf test [ [[ '
            'true pwd which uniq tr basename dirname realpath readlink date cd xargs column od cmp du command type '
            'env id whoami pgrep ps tac fold paste md5sum sha256sum'
        ).split(),
        'tools': ('Read', 'Grep', 'Glob'),
    },
}
# Wrappers that run another command: cut out, so the class is the one of what they run.
RUN_WRAPPERS = (
    re.compile(r'(?:\b(?:bash|sh) +)?[\w./"${}-]*(?:caw-work|aiwp-cmds|aiwp)\.sh"? +run +\S+ +-- '),
    re.compile(r'(?:^|[;&|(]\s*|\b(?:bash|sh) +)[\w./"${}-]*heavy-run\.sh"? +(?:-- +)?(?=[\w./"$])'),
)
# Programs that run a tool named by an image or a package among their arguments, each with the arguments one of
# which says it runs something (none: it always does).
RUNNERS = {'docker': ('run', 'exec'), 'npx': (), 'uvx': ()}
# A loop that waits for a proof started elsewhere (until ! pgrep -f check.sh; do sleep 10; done): no run of its own.
WAIT_SLEEP = re.compile(r'\b(?:pgrep|sleep)\b')
WAIT_LOOP = re.compile(r'\b(?:until|while)\b|pgrep')
WAIT_FOR = re.compile(r'check\.sh|test-install|test[-_][\w-]+\.(?:sh|py)|check-workspace|validate\.sh|aiwp-gate|pytest')
# What changes files: the tools, and the commands that edit in place or move the tree.
EDIT_TOOLS = ('Edit', 'Write', 'NotebookEdit', 'MultiEdit')
CHANGE = re.compile(
    r'\bsed +(?:-\w+ +)*-i|\bperl +-\w*i|\.write\(|write_text\(|\bpatch +-p|'
    r'\bgit +(?:-C +\S+ +)?(?:apply|merge|checkout|stash|pull|reset|rebase|restore|cherry-pick)\b'
)
# The typed command that opens each phase of a session; a full suite is expected in the merge phase only.
PHASES = {
    '/request': 'request',
    '/caw-request': 'request',
    '/merge': 'merge',
    '/caw-merge': 'merge',
    '/new-request': 'other',
    '/draft-prompt': 'other',
    '/promote': 'other',
    '/bugfix': 'other',
    '/caw-new-request': 'other',
    '/caw-draft-prompt': 'other',
    '/caw-draft-request': 'other',
    '/caw-promote': 'other',
    '/caw-bugfix': 'other',
    '/clear': 'other',
}
# Tools whose result is the person's answer, and tools whose result is a subagent's.
HUMAN_TOOLS = ('AskUserQuestion', 'ExitPlanMode')
AGENT_TOOLS = ('Agent', 'Task')
# A gap this long before an assistant record is not the model working (a session left open, a rate limit).
STALL_SECONDS = 1200.0
# A session with fewer active seconds is left out unless --session names it.
MIN_ACTIVE_SECONDS = 300

KINDS = tuple(COMMAND_CLASSES['proof'])
CLASSES = ('proof', 'git', 'read', 'other')
SCRIPTS = [
    (re.compile(rf'(?:{pattern})(?: |$)'), kind)
    for kind in KINDS
    for pattern in COMMAND_CLASSES['proof'][kind].get('scripts', ())
]
NAMED = [
    (key, kind, re.compile(pattern))
    for kind in KINDS
    for key, pattern in COMMAND_CLASSES['proof'][kind].get('named', {}).items()
]
TOOLS = {tool: (key, kind) for kind in KINDS for tool, key in COMMAND_CLASSES['proof'][kind].get('tools', {}).items()}
MODULES = {
    module: (key, kind) for kind in KINDS for module, key in COMMAND_CLASSES['proof'][kind].get('modules', {}).items()
}
SUBCOMMANDS = collections.defaultdict(dict)
for _kind in KINDS:
    for _tool, _subs in COMMAND_CLASSES['proof'][_kind].get('subcommands', {}).items():
        SUBCOMMANDS[_tool].update({sub: (key, _kind) for sub, key in _subs.items()})
GIT_SCRIPTS = re.compile('|'.join(rf'(?:{pattern})(?: |$)' for pattern in COMMAND_CLASSES['git']['scripts']))
GIT_COMMANDS = frozenset(COMMAND_CLASSES['git']['commands'])
READ_COMMANDS = frozenset(COMMAND_CLASSES['read']['commands'])
READ_TOOLS = frozenset(COMMAND_CLASSES['read']['tools'])

SHELLS = ('bash', 'sh', 'zsh')
INTERPRETERS = SHELLS + ('python3', 'python')
PREFIX_WORDS = frozenset('time nohup exec sudo command env then do else ! { if elif while until'.split())
ASSIGNMENT = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*=')
HEREDOC = re.compile(r'<<-?\s*([\'"]?)(\w+)\1.*?\n\2\b', re.S)
PYTHON_TEST = re.compile(r'test_\w+\.py')
SLASH = re.compile(r'<command-name>(/[\w:-]+)</command-name>')
SLASH_ARGS = re.compile(r'<command-args>\s*([^\s<]*)')
TASK = re.compile(r'<task-id>(\w+)</task-id>')
WORK = re.compile(r'(?:\.work/clones|tmp/work)/(\d{4}-\d\d-\d\d-[\w-]+)')
DATE = re.compile(r'^\d{4}-\d\d-\d\d(?:T\d\d:\d\d)?$')
MOMENT = re.compile(r'^\d{4}-\d\d-\d\d(?:T\d\d:\d\d(?::\d\d)?)?Z?$')
HELP_EPILOG = """examples:
  python3 -I -B scripts/performance/request-time.py                  the last 12 request sessions of this workspace
  python3 -I -B scripts/performance/request-time.py --since 2026-11-01 --json tmp/request-time.json
  python3 -I -B scripts/performance/request-time.py --session 1a2b3c4d   one session, with each of its subagents
  python3 -I -B scripts/performance/request-time.py --session 1a2b3c4d --from 2026-12-22T02:58:03Z \
      --to 2026-12-22T04:41   one request of that session: only what happened in the window
  python3 -I -B scripts/performance/request-time.py --root <dir> --all   another workspace, every session kept

exit codes:
  0  the report was printed
  1  no session matches the selection
  2  usage error: an invalid option or date, no transcript folder
"""


def stamp(text):
    """Returns the epoch seconds of an ISO timestamp of a transcript."""
    return datetime.datetime.fromisoformat(text.replace('Z', '+00:00')).timestamp()


def moment_of(text):
    """Returns the epoch seconds of a UTC time of the command line (YYYY-MM-DD[THH:MM[:SS]][Z])."""
    return datetime.datetime.fromisoformat(text.rstrip('Z')).replace(tzinfo=datetime.timezone.utc).timestamp()


def inside(moment, window):
    """Says whether a moment is in the window (from, to), either end None for open; the end is excluded."""
    low, high = window or (None, None)
    return (low is None or moment >= low) and (high is None or moment < high)


def words(segment):
    """Returns the words of a simple command, without quotes, leading assignments, shell keywords and timeout."""
    found, out, position = [w.strip('\'"') for w in segment.split()], [], 0
    while position < len(found):
        word = found[position]
        position += 1
        if out or not (ASSIGNMENT.match(word) or word in PREFIX_WORDS or word == 'timeout'):
            out.append(word)
        elif word == 'timeout':
            while position < len(found) and re.match(r'^(?:-.*|\d+[smh]?)$', found[position]):
                position += 1
    return out


def split_commands(command):
    """Returns the simple commands of a shell line: cut at ; | & ( ) and newlines outside quotes, $( ) and backticks."""
    segments, current, stack, position = [], [], ['top'], 0

    def cut():
        """Closes the simple command being read."""
        text = ''.join(current).strip()
        if text:
            segments.append(text)
        del current[:]

    while position < len(command):
        char, state = command[position], stack[-1]
        opens = command.startswith('$(', position) and not command.startswith('$((', position)
        if char == '\\' and state != 'single' and position + 1 < len(command):
            current.append(' ' if command[position + 1] == '\n' else command[position : position + 2])
            position += 1
        elif state == 'single':
            if char == "'":
                stack.pop()
            current.append(char)
        elif state == 'double' and char == '"':
            stack.pop()
            current.append(char)
        elif opens:
            stack.append('substitution')
            cut()
            position += 1
        elif state == 'double':
            if char == '`':
                cut()
            else:
                current.append(char)
        elif char in '\'"':
            stack.append('single' if char == "'" else 'double')
            current.append(char)
        elif char == ')' and state == 'substitution':
            stack.pop()
            cut()
        elif char in ';\n|&()`':
            cut()
        else:
            current.append(char)
        position += 1
    cut()
    return segments


def script_of(found):
    """Returns how a simple command runs code: ('module', name), ('inline', ''), ('syntax', ''), ('script', path)."""
    first = os.path.basename(found[0])
    if first not in INTERPRETERS:
        return ('script', found[0]) if re.search(r'\.(?:sh|py|bats)$', found[0]) else None
    for position, word in enumerate(found[1:], 1):
        if word == '-m' and position + 1 < len(found):
            return ('module', found[position + 1])
        if word == '-c':
            return ('inline', '')
        if word == '-n' and first in SHELLS:
            return ('syntax', '')
        if not word.startswith('-'):
            return ('script', word)
    return None


def python_suite(key, found):
    """Returns the name of a python test run: its one test file when the command names exactly one, else the key."""
    files = [PYTHON_TEST.search(word).group(0) for word in found if PYTHON_TEST.search(word)]
    return files[0] if key == 'pytest' and len(files) == 1 else key


def script_class(script, found, loops):
    """Returns (class, suites) of a simple command that runs a script, a module or inline code."""
    how, value = script
    if how == 'module':
        if value in MODULES:
            key, kind = MODULES[value]
            return 'proof', [(python_suite(key, found), kind)]
        return 'other', []
    if how == 'inline':
        return 'read', []
    if how == 'syntax':
        return 'proof', [('syntax-check', 'lint')]
    base = os.path.basename(value)
    if base.startswith('$'):
        suites = []
        for name in loops.get(base.strip('${}"'), []):
            suites += [(name, kind) for pattern, kind in SCRIPTS if pattern.match(name)][:1]
        return ('proof', suites) if suites else ('other', [])
    rest = found[found.index(value) + 1 :]
    tail = ' '.join([base] + rest)
    for pattern, kind in SCRIPTS:
        if pattern.match(tail):
            return 'proof', [(base, kind)]
    if GIT_SCRIPTS.match(tail):
        return 'git', []
    for key, kind, pattern in NAMED:
        if pattern.search(' '.join([value] + rest)):
            return 'proof', [(key, kind)]
    return 'other', []


def simple_class(found, loops):
    """Returns (class, suites) of one simple command; suites is a list of (name of the proof, kind)."""
    script = script_of(found)
    if script:
        return script_class(script, found, loops)
    first = os.path.basename(found[0])
    if first in TOOLS:
        key, kind = TOOLS[first]
        return 'proof', [(python_suite(key, found), kind)]
    if first in RUNNERS:
        for word in found[1:] if not RUNNERS[first] or set(RUNNERS[first]) & set(found) else ():
            parts = re.sub(r'-(?:alpine|cli)$', '', os.path.basename(word.split(':')[0].split('@')[0])).split('-')
            for tool in ('-'.join(parts[position:]) for position in range(len(parts))):
                if tool in TOOLS:
                    return 'proof', [TOOLS[tool]]
        return 'other', []
    for word in found[1:] if first in SUBCOMMANDS else ():
        if word.split(':')[0] in SUBCOMMANDS[first]:
            return 'proof', [SUBCOMMANDS[first][word.split(':')[0]]]
    if first in GIT_COMMANDS:
        return 'git', []
    return ('read', []) if first in READ_COMMANDS else ('other', [])


def classify(command):
    """Returns (class, suites, wait) of a Bash call: the class, the proofs it runs as (name, kind), and whether it
    is a loop that waits for a proof started elsewhere."""
    text = HEREDOC.sub(' ', command)
    for wrapper in RUN_WRAPPERS:
        text = wrapper.sub(' ; ', text)
    wait = bool(WAIT_SLEEP.search(text) and WAIT_FOR.search(text) and WAIT_LOOP.search(text))
    suites, seen, loops = [], set(), {}
    for segment in split_commands(text):
        found = words(segment)
        if not found or '--help' in found or '--version' in found:
            continue
        if found[0] == 'for' and len(found) > 3 and found[2] == 'in':
            loops[found[1]] = [os.path.basename(word) for word in found[3:]]
            continue
        name, proofs = simple_class(found, loops)
        seen.add(name)
        suites += [proof for proof in proofs if proof not in suites]
    if suites:
        return 'proof', suites, wait
    if wait:
        return 'proof', [('(wait)', 'wait')], True
    return next((name for name in ('git', 'other') if name in seen), 'read'), [], False


def kind_of(call):
    """Returns the kind of a proof call: the widest of the proofs it runs (full first), else the first."""
    kinds = [kind for _, kind in call['suites']]
    return 'full' if 'full' in kinds else kinds[0]


def overlap(start, end, intervals):
    """Returns how many seconds of [start, end] the intervals cover."""
    covered, cursor = 0.0, start
    for low, high in sorted(intervals):
        low, high = max(low, cursor), min(high, end)
        if high > low:
            covered += high - low
            cursor = high
    return covered


def union_seconds(intervals):
    """Returns the seconds the intervals cover together, each instant counted once."""
    if not intervals:
        return 0.0
    return overlap(min(low for low, _ in intervals), max(high for _, high in intervals), intervals)


class Thread:
    """One transcript file, the main session or one subagent: its timed records, tool calls and typed commands."""

    def __init__(self, path, main=True, meta=None, window=None):
        """Reads the transcript at path; meta is the subagent's .meta.json; window keeps only its records inside."""
        self.main, self.meta, self.window = main, meta or {}, window
        self.records = []  # (time, role, info), in time order
        self.calls = {}  # tool_use id -> call, in transcript order
        self.slash = []  # (time, command, first word of its arguments)
        self.notified = {}  # background task id -> time of its notification
        self.model = self.effort = self.bash = None
        with open(path, encoding='utf-8', errors='replace') as handle:
            for line in handle:
                try:
                    record = json.loads(line)
                except ValueError:
                    continue
                if isinstance(record, dict) and record.get('timestamp'):
                    self.read(record, stamp(record['timestamp']))
        self.records.sort(key=lambda record: record[0])
        self.records = [record for record in self.records if inside(record[0], window)]

    def read(self, record, moment):
        """Reads one record of the transcript."""
        kind = record.get('type')
        if kind == 'queue-operation':
            self.note(record.get('content'), moment)
        elif kind == 'attachment':
            self.note((record.get('attachment') or {}).get('prompt'), moment)
        elif kind == 'assistant':
            self.read_assistant(record, moment)
        elif kind == 'user':
            self.read_user(record, moment)

    def note(self, text, moment):
        """Records when each background task named in a notification text ended."""
        for task in TASK.findall(text) if isinstance(text, str) else ():
            self.notified.setdefault(task, moment)

    def read_assistant(self, record, moment):
        """Reads an assistant record: the model, the effort and the tool calls it starts."""
        message = record.get('message') or {}
        synthetic = message.get('model') == '<synthetic>' or bool(record.get('isApiErrorMessage'))
        if not synthetic:
            self.model = message.get('model') or self.model
            self.effort = record.get('effort') or self.effort
        content = message.get('content')
        for block in content if isinstance(content, list) else ():
            if isinstance(block, dict) and block.get('type') == 'tool_use' and block.get('id') not in self.calls:
                self.calls[block.get('id')] = self.new_call(block, moment)
        self.records.append((moment, 'assistant', {'synthetic': synthetic, 'done': []}))

    def new_call(self, block, moment):
        """Returns a tool call as the report needs it; of a Bash command only its class, never its text."""
        name, tool_input = block.get('name') or '', block.get('input') or {}
        call = {'name': name, 'start': moment, 'end': None, 'background': None, 'prompted': False, 'thread': self}
        if name == 'Bash':
            command = str(tool_input.get('command') or '')
            call['class'], call['suites'], call['wait'] = classify(command)
            call['changes'] = bool(CHANGE.search(command))
            call['works'] = WORK.findall(command)
        return call

    def read_user(self, record, moment):
        """Reads a user record: a typed command, a notification, or the results that end tool calls."""
        content, done = (record.get('message') or {}).get('content'), []
        if isinstance(content, str):
            typed = SLASH.search(content)
            if typed:
                args = SLASH_ARGS.search(content)
                self.slash.append((moment, typed.group(1), args.group(1) if args else ''))
            self.note(content, moment)
        for block in content if isinstance(content, list) else ():
            if not isinstance(block, dict):
                continue
            call = self.calls.get(block.get('tool_use_id')) if block.get('type') == 'tool_result' else None
            if call and call['end'] is None:
                result = record.get('toolUseResult')
                call['end'] = moment
                call['background'] = result.get('backgroundTaskId') if isinstance(result, dict) else None
                call['prompted'] = (record.get('permissionDecision') or {}).get('source') == 'user_temporary'
                done.append(call)
            elif block.get('type') == 'text':
                self.note(block.get('text'), moment)
        self.records.append((moment, 'user', {'synthetic': False, 'done': done}))

    def typed(self):
        """Returns the commands typed inside the window, all of them with no window."""
        return [entry for entry in self.slash if inside(entry[0], self.window)]

    @property
    def start(self):
        """The time of the first record."""
        return self.records[0][0]

    @property
    def end(self):
        """The time of the last record."""
        return self.records[-1][0]

    def bash_calls(self):
        """Returns the finished Bash calls in order, each with its seconds and the edits of the thread before it.

        With a window, only the calls started inside it, each stopped at its end at the latest.
        """
        if self.bash is None:
            self.bash, edits = [], 0
            high = (self.window or (None, None))[1]
            for call in self.calls.values():
                if call['name'] in EDIT_TOOLS:
                    edits += 1
                elif call['name'] == 'Bash' and call['end'] is not None and inside(call['start'], self.window):
                    task = call['background']
                    call['unresolved'] = bool(task) and task not in self.notified
                    call['stop'] = max(call['end'], self.notified.get(task, call['end']))
                    call['stop'] = call['stop'] if high is None else min(call['stop'], high)
                    call['raw'] = max(0.0, call['stop'] - call['start'])
                    call['seconds'] = 0.0 if call['prompted'] else call['raw']
                    call['edits'] = edits
                    edits += call['changes']
                    self.bash.append(call)
        return self.bash

    def background_proofs(self):
        """Returns the intervals of the proofs run in the background; a wait loop is not one, it may outlive them."""
        return [
            (call['start'], call['stop'])
            for call in self.bash_calls()
            if call['background'] and call['class'] == 'proof' and not call['wait'] and call['stop'] > call['start']
        ]

    def handback(self):
        """Returns when a subagent first delivered its report: what it waits for after that blocks nobody."""
        return min((call['start'] for call in self.calls.values() if call['name'] == 'SubagentHandback'), default=None)

    def buckets(self, busy):
        """Splits the span of the thread into buckets of seconds; returns them and the gaps in which it only waited.

        busy: the intervals in which something works for this thread (its subagents, its background proofs).
        """
        seconds, waits, previous = collections.Counter(), [], None
        waiting, lost = ('wait-agents', 'human') if self.main else ('wait-proof', 'idle')
        handed = None if self.main else self.handback()
        for moment, role, info in self.records:
            gap = 0.0 if previous is None else moment - previous
            call = info['done'][-1] if info['done'] else None
            if gap <= 0:
                pass
            elif role == 'assistant':
                stalled = info['synthetic'] or gap > STALL_SECONDS
                seconds[lost if stalled else 'model'] += gap
                waits += [(previous, moment)] if stalled else []
            elif call is None:
                covered = 0.0 if handed is not None and previous >= handed else overlap(previous, moment, busy)
                seconds[waiting] += covered
                seconds[lost] += gap - covered
                waits += [(previous, moment)] if gap > covered else []
            elif call['prompted'] or call['name'] in HUMAN_TOOLS:
                seconds[lost if call['name'] in HUMAN_TOOLS else 'permission'] += gap
                waits.append((previous, moment))
            elif call['name'] == 'Bash':
                seconds[call['class']] += gap
            elif self.main and call['name'] in AGENT_TOOLS:
                seconds[waiting] += gap
            else:
                seconds['read' if call['name'] in READ_TOOLS else 'tools'] += gap
            previous = moment
        return seconds, waits


def load_subagents(path, window=None):
    """Returns the threads of the subagents of a session file (<session>/subagents/), with a record in the window."""
    subs = []
    for sub_path in sorted(glob.glob(os.path.join(glob.escape(path[: -len('.jsonl')]), 'subagents', '*.jsonl'))):
        meta = {}
        try:
            with open(sub_path[: -len('.jsonl')] + '.meta.json', encoding='utf-8') as handle:
                meta = json.load(handle)
        except (OSError, ValueError):
            pass
        thread = Thread(sub_path, main=False, meta=meta if isinstance(meta, dict) else {}, window=window)
        if thread.records:
            subs.append(thread)
    return subs


def phase_at(slash, moment):
    """Returns the phase in force at a moment, from the typed commands: request, merge or other."""
    phase = 'other'
    for typed, command, _ in slash:
        if typed <= moment:
            phase = PHASES.get(command, phase)
    return phase


def request_of(main, calls, label):
    """Returns the name of the request of a session: the file its request command names, else its work folder."""
    works = collections.Counter(re.sub(r'^\d{4}-\d\d-\d\d-', '', work) for call in calls for work in call['works'])
    for _, command, argument in main.typed():
        name = re.sub(r'[^\w.-]', '', os.path.basename(argument.rstrip(',')))
        if PHASES.get(command) == 'request' and name.endswith('.md'):
            return name[: -len('.md')][:40]
        if PHASES.get(command) == 'request' and name in works:
            return name[:40]
    if works:
        return works.most_common(1)[0][0][:40]
    clone = WORK.search(label)
    return re.sub(r'^\d{4}-\d\d-\d\d-', '', clone.group(1))[:40] if clone else '?'


def when(moment, seconds=False):
    """Returns a moment as an ISO text in UTC, to the minute, or to the second."""
    shape = '%Y-%m-%dT%H:%M:%SZ' if seconds else '%Y-%m-%dT%H:%M'
    return datetime.datetime.fromtimestamp(moment, datetime.timezone.utc).strftime(shape)


def window_of(window):
    """Returns a window as the report keeps it: its two ends in UTC to the second, None for an open end."""
    return {name: None if end is None else when(end, True) for name, end in zip(('from', 'to'), window)}


def cell(runs=0, seconds=0.0):
    """Returns a counter of runs and of their seconds."""
    return {'runs': runs, 'seconds': seconds}


def count(into, seconds):
    """Adds one run of some seconds to a counter."""
    into['runs'] += 1
    into['seconds'] += seconds


def working(thread, waits):
    """Returns the intervals of the span of a thread in which it did not only wait."""
    out, cursor = [], thread.start
    for low, high in sorted(waits):
        if low > cursor:
            out.append((cursor, low))
        cursor = max(cursor, high)
    return out + ([(cursor, thread.end)] if thread.end > cursor else [])


def subagent_row(main, sub, seconds):
    """Returns the aggregates of one subagent: who it is, how long it worked, what it proved."""
    proofs = [call for call in sub.bash_calls() if call['class'] == 'proof' and not call['wait']]
    return {
        'type': str(sub.meta.get('agentType') or '?'),
        'model': str(sub.meta.get('model') or sub.model or '?'),
        'effort': str(sub.meta.get('effort') or sub.effort or '?'),
        'phase': phase_at(main.slash, sub.start),
        'start': when(sub.start),
        'duration_s': sub.end - sub.start,
        'active_s': sub.end - sub.start - seconds['idle'],
        'model_s': seconds['model'],
        'proof_runs': len(proofs),
        'proof_s': union_seconds([(call['start'], call['stop']) for call in proofs if not call['prompted']]),
        'full_runs': sum(1 for call in proofs if kind_of(call) == 'full'),
        'buckets': dict(seconds),
    }


def proof_numbers(main, calls):
    """Returns the aggregates of the proof calls of a session: runs, kinds, suites, full suites by phase, repeats."""
    runs = [call for call in calls if call['class'] == 'proof' and not call['wait']]
    out = {
        'runs': len(runs),
        'seconds': sum(call['seconds'] for call in runs),
        'wall_s': union_seconds([(call['start'], call['stop']) for call in runs if not call['prompted']]),
        'wait_loops': cell(),
        'unresolved': sum(1 for call in runs if call['unresolved']),
        'full_outside_merge': cell(),
        'full_in_merge': cell(),
        'kinds': {kind: cell() for kind in KINDS},
        'repeats': {name: cell() for name in ('first', 'no_change', 'few_changes', 'many_changes')},
        'full_repeats': {name: cell() for name in ('no_change', 'few_changes', 'many_changes')},
        'suites': {},
    }
    for call in calls:
        if call['class'] == 'proof' and call['wait']:
            count(out['wait_loops'], call['seconds'])
    last = {}
    for call in runs:
        kind = kind_of(call)
        count(out['kinds'][kind], call['seconds'])
        if kind == 'full':
            inside = phase_at(main.slash, call['start']) == 'merge'
            count(out['full_in_merge' if inside else 'full_outside_merge'], call['seconds'])
        share = call['seconds'] / len(call['suites'])
        for name, suite_kind in call['suites']:
            suite = out['suites'].setdefault(name, {'kind': suite_kind, 'main': 0, 'sub': 0, 'no_change': 0, **cell()})
            count(suite, share)
            suite['main' if call['thread'].main else 'sub'] += 1
            mark = (id(call['thread']), name)
            edits = call['edits'] - last.get(mark, call['edits'])
            repeat = 'no_change' if edits == 0 else 'few_changes' if edits <= 2 else 'many_changes'
            if mark not in last:
                repeat = 'first'
            elif suite_kind == 'full':
                count(out['full_repeats'][repeat], share)
            count(out['repeats'][repeat], share)
            suite['no_change'] += repeat == 'no_change'
            last[mark] = call['edits']
    return out


def measure_session(main, subs, session, label):
    """Returns the aggregates of one session; nothing of what was typed, read or run is in them but names of proofs."""
    calls, busy, rows = list(main.bash_calls()), main.background_proofs(), []
    for sub in subs:
        seconds, waits = sub.buckets(sub.background_proofs())
        busy += working(sub, waits)
        rows.append(subagent_row(main, sub, seconds))
        calls += sub.bash_calls()
    calls.sort(key=lambda call: call['start'])
    seconds, _ = main.buckets(busy)
    span = main.end - main.start
    bash = {name: {'main': cell(), 'sub': cell()} for name in CLASSES}
    for call in calls:
        count(bash[call['class']]['main' if call['thread'].main else 'sub'], call['seconds'])
    prompted = [call for call in calls if call['prompted']]
    return {
        'session': session,
        'folder': label,
        'request': request_of(main, calls, label),
        'start': when(main.start),
        'end': when(main.end),
        'model': main.model,
        'effort': main.effort,
        'span_s': span,
        'active_s': span - seconds['human'] - seconds['permission'],
        'merges': sum(1 for _, command, _ in main.typed() if PHASES.get(command) == 'merge'),
        'window': None if main.window is None else window_of(main.window),
        'main': dict(seconds),
        'bash': bash,
        'proofs': proof_numbers(main, calls),
        'prompted': cell(len(prompted), sum(call['raw'] for call in prompted)),
        'subagents': rows,
    }


def add_up(total, part):
    """Adds the numbers of part into total, level by level; lists are joined, texts kept from the first."""
    for key, value in part.items():
        if isinstance(value, dict):
            add_up(total.setdefault(key, {}), value)
        elif isinstance(value, list):
            total.setdefault(key, []).extend(value)
        elif isinstance(value, (int, float)):
            total[key] = total.get(key, 0) + value
        else:
            total.setdefault(key, value)
    return total


def total_of(sessions):
    """Returns the sum of the sessions, in the shape of one session."""
    total = {}
    for session in sessions:
        add_up(total, session)
    total.update(session='TOTAL', folder='', request=f'{len(sessions)} sessions', start='', end='')
    return total


def clock(seconds):
    """Returns seconds as 1h02m, 3m04s or 5s."""
    seconds = int(round(seconds))
    if seconds >= 3600:
        return f'{seconds // 3600}h{seconds % 3600 // 60:02d}m'
    return f'{seconds // 60}m{seconds % 60:02d}s' if seconds >= 60 else f'{seconds}s'


def runs_time(counter):
    """Returns a counter as '<runs> <time>'."""
    return f'{counter["runs"]:4d} {clock(counter["seconds"]):>7}'


def percent(part, whole):
    """Returns part as a percentage of whole."""
    return f'{100 * part / whole:.0f}%' if whole > 0 else '-'


def session_line(row):
    """Returns the line of one session, or of the total, in the first table."""
    main, proofs, subs = collections.Counter(row['main']), row['proofs'], row['subagents']
    full = f'{proofs["full_outside_merge"]["runs"]}/{proofs["full_in_merge"]["runs"]}'
    return (
        f'{row["session"][:8]:<8} {row["request"][:28]:<28} {row["start"][5:].replace("T", " "):<11} '
        f'{clock(row["span_s"]):>7} {clock(row["active_s"]):>7} | {clock(main["model"]):>7} '
        f'{clock(main["proof"]):>7} {clock(main["git"]):>7} {clock(main["read"]):>7} '
        f'{clock(main["other"] + main["tools"]):>7} {clock(main["wait-agents"]):>7} | {proofs["runs"]:4d} '
        f'{clock(proofs["wall_s"]):>7} {percent(proofs["wall_s"], row["active_s"]):>4} {full:>7} '
        f'{runs_time(proofs["repeats"]["no_change"])} | {len(subs):3d} '
        f'{clock(sum(sub["active_s"] for sub in subs)):>7} {sum(sub["proof_runs"] for sub in subs):5d} '
        f'{clock(sum(sub["proof_s"] for sub in subs)):>7}'
    )


def bucket_lines(buckets, left_out, of):
    """Returns the lines of a table of buckets, the largest first, as a share of all but the ones left out."""
    whole = sum(seconds for name, seconds in buckets.items() if name not in left_out)
    lines = [
        f'  {name:<12} {clock(seconds):>8} {percent(seconds, whole):>5} of {of}'
        for name, seconds in sorted(buckets.items(), key=lambda item: -item[1])
        if name not in left_out and seconds > 0
    ]
    return lines + [f'  ({name} left out: {clock(buckets.get(name, 0))})' for name in left_out]


def subagent_lines(rows):
    """Returns the table of the subagents grouped by type, model and effort, the most active group first."""
    groups = collections.defaultdict(list)
    for row in rows:
        groups[(row['type'], row['model'], row['effort'])].append(row)
    lines = [
        f'  {"type":<20} {"model":<8} {"effort":<7} {"n":>4} {"active":>8} {"avg":>7} {"max":>7} {"proofs":>6} '
        f'{"proof.t":>8} {"full":>5} {"model.t":>8}'
    ]
    for (kind, model, effort), group in sorted(groups.items(), key=lambda item: -sum(r['active_s'] for r in item[1])):
        active = [row['active_s'] for row in group]
        lines.append(
            f'  {kind[:20]:<20} {model[:8]:<8} {effort[:7]:<7} {len(group):4d} {clock(sum(active)):>8} '
            f'{clock(sum(active) / len(group)):>7} {clock(max(active)):>7} '
            f'{sum(row["proof_runs"] for row in group):6d} {clock(sum(row["proof_s"] for row in group)):>8} '
            f'{sum(row["full_runs"] for row in group):5d} {clock(sum(row["model_s"] for row in group)):>8}'
        )
    return lines


def render(sessions, total, each):
    """Returns the text of the report; each: also one line per subagent (a report of one session)."""
    proofs, bash = total['proofs'], total['bash']
    lines = [
        '== per session (UTC). active = span - waiting for the person (prompts, questions, permission) ==',
        f'{"session":<8} {"request":<28} {"start":<11} {"span":>7} {"active":>7} | {"model":>7} {"proof":>7} '
        f'{"git":>7} {"read":>7} {"other":>7} {"agents":>7} | {"runs":>4} {"p.wall":>7} {"p%":>4} {"full":>7} '
        f'{"repeated":>12} | {"ag":>3} {"ag.act":>7} {"ag.p#":>5} {"ag.p.t":>7}',
    ]
    lines += [session_line(row) for row in sessions + [total]]
    window = sessions[0].get('window') if each and sessions else None
    if window:
        lines.append(
            f'  window: from {window["from"] or "the start of the session"} (included) to '
            f'{window["to"] or "its end"} (excluded); only the records inside it are counted'
        )
    lines += [
        '  model..agents: the main thread (its model, its Bash calls by class, waiting for subagents and background',
        '  proofs); runs: proof calls of every thread; p.wall: time with a proof running in some thread; p%: of',
        '  active; full: full suites outside/inside the merge phase; repeated: suite runs with no edit in the thread',
        '  since its last run of the same suite; ag: subagents, their active time, proof runs and proof time',
        '',
        '== the main thread, by bucket ==',
    ]
    lines += bucket_lines(total['main'], ('human', 'permission'), 'active')
    merged = collections.Counter()
    for row in total['subagents']:
        merged.update(row['buckets'])
    lines += ['', '== the subagent threads, by bucket ==']
    lines += bucket_lines(merged, ('idle',), 'subagent active')
    lines += ['', '== Bash calls by class (a call the person had to approve is counted, its time left out) ==']
    for name in CLASSES:
        both = cell(*(sum(bash[name][who][key] for who in ('main', 'sub')) for key in ('runs', 'seconds')))
        lines.append(
            f'  {name:<6} all {runs_time(both)} | main {runs_time(bash[name]["main"])} | sub '
            f'{runs_time(bash[name]["sub"])}'
        )
    lines += ['', '== proof runs by kind (a call that runs several suites counts once, under its widest) ==']
    lines += [f'  {kind:<6} {runs_time(proofs["kinds"][kind])}' for kind in KINDS]
    lines += [
        f'  full suites outside the merge phase: {runs_time(proofs["full_outside_merge"])} | in the merge phase: '
        f'{runs_time(proofs["full_in_merge"])} | merge commands typed: {total["merges"]}',
        f'  loops waiting for a proof (not runs): {runs_time(proofs["wait_loops"])} | background proofs with no '
        f'notification found (time not counted): {proofs["unresolved"]}',
        f'  calls the person had to approve: {runs_time(total["prompted"])} waiting (left out of active)',
        '',
        '== suite runs by what the thread edited since its last run of the same suite ==',
        f'  first run in the thread {runs_time(proofs["repeats"]["first"])} | no edit (pure repeat) '
        f'{runs_time(proofs["repeats"]["no_change"])} | 1-2 edits {runs_time(proofs["repeats"]["few_changes"])} | '
        f'3+ edits {runs_time(proofs["repeats"]["many_changes"])}',
        f'  of which full suites: no edit {runs_time(proofs["full_repeats"]["no_change"])} | 1-2 edits '
        f'{runs_time(proofs["full_repeats"]["few_changes"])} | 3+ edits '
        f'{runs_time(proofs["full_repeats"]["many_changes"])}',
        '',
        '== suites: runs (each suite of a call), time shared among the suites of the call ==',
        f'  {"suite":<34} {"kind":<5} {"runs":>5} {"time":>8} {"avg":>6} {"main":>5} {"sub":>5} {"no edit":>7}',
    ]
    for name, suite in sorted(proofs['suites'].items(), key=lambda item: (-item[1]['runs'], item[0]))[:25]:
        lines.append(
            f'  {name[:34]:<34} {suite["kind"]:<5} {suite["runs"]:5d} {clock(suite["seconds"]):>8} '
            f'{clock(suite["seconds"] / suite["runs"]):>6} {suite["main"]:5d} {suite["sub"]:5d} {suite["no_change"]:7d}'
        )
    lines += ['', '== subagents by type ==']
    lines += subagent_lines(total['subagents'])
    if each:
        lines += ['', '== each subagent ==']
        lines += [
            f'  {row["start"][5:].replace("T", " ")} {row["phase"]:<7} {row["type"][:20]:<20} {row["model"][:8]:<8} '
            f'{row["effort"][:7]:<7} {clock(row["duration_s"]):>7} active {clock(row["active_s"]):>7} proofs '
            f'{row["proof_runs"]:3d} ({clock(row["proof_s"])}, full {row["full_runs"]})'
            for row in total['subagents']
        ]
    return '\n'.join(lines) + '\n'


def started_in(folder):
    """Returns the folder the first session of a transcript folder started in, or None when no record says it."""
    for path in sorted(glob.glob(os.path.join(glob.escape(folder), '*.jsonl'))):
        with open(path, encoding='utf-8', errors='replace') as handle:
            for line in handle:
                try:
                    record = json.loads(line)
                except ValueError:
                    continue
                if isinstance(record, dict) and record.get('cwd'):
                    return str(record['cwd'])
    return None


def transcript_folders(root):
    """Returns [(label, folder)] of the transcripts of a workspace: its root ('.') and each work clone, named by its
    path from the root (.work/clones/<work>/<repo>, or tmp/work/<work>/<repo> in the transcripts kept from before)."""
    base = os.environ.get('CLAUDE_CONFIG_DIR') or os.path.join(os.path.expanduser('~'), '.claude')
    real = os.path.realpath(root)
    name = re.sub(r'[^A-Za-z0-9]', '-', real)
    found = [('.', os.path.join(base, 'projects', name))]
    for pattern in ('--work-clones-*', '-tmp-work-*'):
        for folder in sorted(glob.glob(glob.escape(found[0][1]) + pattern)):
            parts = os.path.relpath(started_in(folder) or real, real).split(os.sep)
            if len(parts) == 4 and parts[:2] in (['.work', 'clones'], ['tmp', 'work']):
                found.append(('/'.join(parts), folder))
    return [(label, folder) for label, folder in found if os.path.isdir(folder)]


def select(folders, args):
    """Returns the aggregates of the sessions the options select, in the order they started."""
    sessions = []
    for label, folder in folders:
        for path in sorted(glob.glob(os.path.join(glob.escape(folder), '*.jsonl'))):
            session = os.path.basename(path)[: -len('.jsonl')]
            if args.session and not session.startswith(args.session):
                continue
            main = Thread(path, window=args.window)
            phases = {PHASES.get(command) for _, command, _ in main.slash}
            wanted = 'request' in phases or (args.all and 'merge' in phases)
            if not main.records or not (args.session or wanted):
                continue
            row = measure_session(main, load_subagents(path, args.window), session, label)
            start = row['start']
            if (args.since and start < args.since) or (args.until and start >= args.until):
                continue
            if args.session or row['active_s'] >= args.min_active:
                sessions.append(row)
    sessions.sort(key=lambda row: (row['start'], row['session']))
    return sessions if args.all or args.since or args.session else sessions[-args.last :]


def parse_args(argv):
    """Parses the command line."""
    parser = argparse.ArgumentParser(
        description=__doc__.split('\nUsage:')[0],
        epilog=HELP_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument('--root', default=ROOT, help='workspace root (default: the one this script is in)')
    parser.add_argument('--transcripts', help='read this transcript folder instead of the ones of the root')
    period = parser.add_mutually_exclusive_group()
    period.add_argument('--last', type=int, default=12, help='the latest N request sessions (default: 12)')
    period.add_argument('--since', help='sessions started at or after this UTC date (YYYY-MM-DD[THH:MM])')
    period.add_argument('--all', action='store_true', help='every session that ran a request or a merge command')
    parser.add_argument('--until', help='only sessions started before this UTC date (YYYY-MM-DD[THH:MM])')
    parser.add_argument('--session', help='one session, by its id or the start of it, whatever it ran')
    parser.add_argument(
        '--from',
        dest='start',
        help='with --session: count only what happened at or after this UTC time (YYYY-MM-DD[THH:MM[:SS]][Z])',
    )
    parser.add_argument(
        '--to',
        dest='stop',
        help='with --session: count only what happened before this UTC time (YYYY-MM-DD[THH:MM[:SS]][Z])',
    )
    parser.add_argument(
        '--min-active',
        type=int,
        default=MIN_ACTIVE_SECONDS,
        help=f'leave out sessions with fewer active seconds (default: {MIN_ACTIVE_SECONDS})',
    )
    parser.add_argument('--json', help='also write the aggregates of each session and the total to this file')
    args = parser.parse_args(argv)
    for name in ('since', 'until'):
        if getattr(args, name) and not DATE.match(getattr(args, name)):
            parser.error(f'invalid date in --{name}: expected YYYY-MM-DD or YYYY-MM-DDTHH:MM')
    if args.last < 1:
        parser.error('--last takes a number from 1')
    args.window = None
    for option, value in (('--from', args.start), ('--to', args.stop)):
        if value is not None and not args.session:
            parser.error(f'{option} measures a window inside one session: it needs --session')
        if value is not None and not MOMENT.match(value):
            parser.error(f'invalid time in {option}: expected YYYY-MM-DD[THH:MM[:SS]][Z], UTC')
    if args.start is not None or args.stop is not None:
        try:
            args.window = tuple(None if value is None else moment_of(value) for value in (args.start, args.stop))
        except ValueError:
            parser.error('invalid time in --from or --to: not a date of the calendar')
        if None not in args.window and args.window[0] >= args.window[1]:
            parser.error('--from must be before --to')
    return args


def run(args):
    """Prints the report of the sessions selected; returns the exit code."""
    folders = [('.', args.transcripts)] if args.transcripts else transcript_folders(args.root)
    if not any(os.path.isdir(folder) for _, folder in folders):
        print('request-time: no transcript folder for this root; pass --root or --transcripts', file=sys.stderr)
        return 2
    sessions = select(folders, args)
    if not sessions:
        print('request-time: no session matches the selection', file=sys.stderr)
        return 1
    total = total_of(sessions)
    sys.stdout.write(render(sessions, total, bool(args.session)))
    if args.json:
        with open(args.json, 'w', encoding='utf-8') as handle:
            json.dump({'format': FORMAT, 'sessions': sessions, 'total': total}, handle, indent=1)
            handle.write('\n')
    return 0


def main(argv=None):
    """Entry point."""
    return run(parse_args(sys.argv[1:] if argv is None else argv))


if __name__ == '__main__':
    sys.exit(main())
