"""What the hooks of a session do with the flow: each function takes the side and the payload of the hook, and gives
what the hook prints, or None for no opinion.

    prompt   a typed /<skill> with a flow starts it; any other text brings the open flow back to the session
    session  after a compaction or a resume, the open flow again
    stop     the turn does not end at a step the session has to do, but while a task of it works in the background
    write    a file is written only where the step authorizes
    bash     a commit, a test or a command of the workspace runs only as the step says; no long sleep; the release is
             the person's

A hook that fails has no opinion: a mistake here never holds the work (main keeps it in <data>/hook-errors.log).
"""

import datetime
import json
import os
import re
import subprocess
import sys

from . import flow as flows
from . import release
from .store import Store

STOPS = 2  # how many times one step holds the end of the turn, before letting it go
SLEEP = 30  # the seconds a command may sleep: Claude Code itself calls the session back when a task ends
SLEEPS = re.compile(r'(?<![\w./-])sleep\s+(?P<time>\d+(?:\.\d+)?)(?P<unit>[smhd]?)\b')
UNITS = {'': 1, 's': 1, 'm': 60, 'h': 3600, 'd': 86400}
TESTS = re.compile(
    r'(?<![\w./-])(python3? (-\S+ )*-m (unittest|pytest)|pytest'
    r'|go test|\bng test|\bnode (-\S+ )*--test\b|dotnet test|cargo test|mvn\S* .*test|gradlew? .*test'
    r'|(npm|pnpm|yarn)( run)? test|npx (jest|vitest|playwright)|(bash|sh|python3?) (-\S+ )*\S*\btest[-_][\w.-]+)'
)
COMMIT = re.compile(r'\bgit\b[^|;&]*\bcommit\b')
BY_PROGRAM = re.compile(r'\b(open|start|step (start|done)|merged|close|drop|repair|index (add|set|move))\b')
MERGE = re.compile(r'\bgate\b')
# a command that only reads: a test it names does not run
READER = re.compile(r'\s*(cat|ls|wc|head|tail|grep|sed -n|git|diff|stat|file|less|sort|echo)\b')
QUOTED = re.compile(r"""(?P<before>\S*\s*)(?P<text>"(?:\\.|[^"\\])*"|'[^']*')""")


def current(side, session):
    """The open flow of a session, the last one started; None with none."""
    runs = [run for run in Store(side.data).all() if run['session'] == session and session]
    runs = [run for run in runs if run['state'] != flows.END and not run.get('left')]
    return max(runs, key=lambda run: run['started']) if runs else None


def shown(side, *arguments, session=''):
    """What the short command prints."""
    program = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'workspace-flow.py')
    line = [sys.executable, '-I', '-B', program, '--root', side.root, '--side', side.config_path, *arguments]
    environment = {**os.environ, 'CLAUDE_CODE_SESSION_ID': session}
    done = subprocess.run(line, cwd=side.root, env=environment, capture_output=True, text=True, check=False)
    return (done.stdout + done.stderr).strip()


def context(event, text):
    """What a hook adds to the context of the session."""
    return {'hookSpecificOutput': {'hookEventName': event, 'additionalContext': text}}


def deny(why):
    """A tool call that does not run."""
    decision = {'hookEventName': 'PreToolUse', 'permissionDecision': 'deny', 'permissionDecisionReason': why}
    return {'hookSpecificOutput': decision}


def prompt(side, given):
    """A typed command starts its flow; any other text finds the open one."""
    session, text = given.get('session_id', ''), given.get('prompt', '').strip()
    typed = re.fullmatch(r'/(?P<skill>[a-z][a-z-]*)(?:\s+(?P<rest>.*))?', text, re.DOTALL)
    if typed and typed['skill'] in side.config['flows']:
        store, open_one = Store(side.data), current(side, session)
        if open_one:
            store.write({**open_one, 'left': True})
        said = shown(side, 'start', typed['skill'], '--', typed['rest'] or '', session=session)
        head = f'/{typed["skill"]} runs as a flow, already started: do its step, then make the call it gives.'
        return context('UserPromptSubmit', f'{head} The skill explains the steps; the order is this one.\n\n{said}')
    run = current(side, session)
    if run is None or typed:
        return None
    said = shown(side, 'where', run['token'])
    return context('UserPromptSubmit', f'The flow of this session, for the answer of the person:\n\n{said}')


def session(side, given):
    """The open flow, for a session that lost its context."""
    run = current(side, given.get('session_id', ''))
    if run is None:
        return None
    return context(
        'SessionStart', f'This session is in a flow. Go on from here:\n\n{shown(side, "where", run["token"])}'
    )


def released(side, run):
    """Whether the person released the flow."""
    return bool(not run.get('locked') and release.of(side.data, run['id']))


def stop(side, given):
    """Holds the end of the turn at a step of the session or of the program, at most STOPS times each."""
    run = current(side, given.get('session_id', ''))
    asked = run and any(one['name'] in (run['id'], release.WORKSPACE) for one in release.asked(side.data))
    if run is None or asked or released(side, run) or run.get('broken', 0) > 1:
        return None
    if flows.load(run['flow'])['states'][run['state']]['who'] == 'person':
        return None
    if any(task.get('status') == 'running' for task in given.get('background_tasks') or []):
        return None  # its end calls the session back
    path = os.path.join(side.data, 'stops.json')
    try:
        with open(path, encoding='utf-8') as file:
            stops = json.load(file)
    except (OSError, ValueError):
        stops = {}
    times = stops.get(run['token'], 0) + 1
    if times > STOPS:
        return None
    with open(path, 'w', encoding='utf-8') as file:
        json.dump({run['token']: times}, file)
    why = 'The flow is not at its end. Do this step and make its call; if the person has to decide something, the step '
    return {'decision': 'block', 'reason': f'{why}has a result for it.\n\n{shown(side, "where", run["token"])}'}


def allowed(run):
    """The actions of the current step."""
    return flows.load(run['flow'])['states'][run['state']].get('allows', {})


def refuse(side, run, what, actions):
    """A deny, unless the step allows one of the actions."""
    if released(side, run) or set(actions) & set(allowed(run)):
        return None
    may = ', '.join(allowed(run)) or 'nothing'
    return deny(
        f'The flow is at {run["state"]}, which does not authorize {what} (it authorizes: {may}). '
        f'{side.entry} where says the step and the call that ends it.'
    )


def write(side, given):
    """A file written in a clone, a draft or a request, when the step says so; anything else has no opinion."""
    values = given.get('tool_input', {})
    path = os.path.realpath(
        os.path.join(given.get('cwd', side.root), values.get('file_path') or values.get('notebook_path') or '')
    )
    if path.startswith(os.path.realpath(side.data) + os.sep):
        return deny('The files of the flow are written only by its program.')
    run = current(side, given.get('session_id', ''))
    inside = os.path.relpath(path, os.path.realpath(side.root))
    if run is None or inside.startswith('..'):
        return None
    if run['data'].get('request') and path == os.path.realpath(side.path(run['data']['request'])):
        return refuse(side, run, 'writing the request', ['write-request'])
    if inside.startswith(side.config['clones'] + '/'):
        return refuse(side, run, 'writing in a clone', ['write-clone'])
    if inside.startswith(side.config['drafts'] + '/'):
        return refuse(side, run, 'writing a draft', ['write-draft'])
    return None


def bare(line):
    """The command without its texts: what is quoted and has a space goes, but for a command given to a shell (-c)."""

    def one(found):
        shell = re.fullmatch(r'-\w*c|eval', found['before'].strip())
        return found[0] if shell or not re.search(r'\s', found['text']) else found['before'] + '""'

    return QUOTED.sub(one, line)


def slept(line):
    """The seconds a command sleeps."""
    return sum(float(found['time']) * UNITS[found['unit']] for found in SLEEPS.finditer(line))


def bash(side, given):
    """A command: never the release nor the files of the flow; a commit, a test, what the program does: by the step."""
    line = given.get('tool_input', {}).get('command', '')
    if re.search(rf'free-flow\.py|{re.escape(os.path.basename(side.entry))}["\']?\s+free\b', line):
        return deny(
            f'Only the person releases a flow, in a terminal of their own: {side.entry} ask <token> asks for it.'
        )
    if side.config['data'] + '/' in line or side.data + '/' in line:
        return deny(f'The files of the flow are for its program: {side.entry} where shows it.')
    line = bare(line)
    name = os.path.basename(side.config['command'][-1])
    called = re.search(rf'{re.escape(name)}["\']?\s+(?P<words>[^|;&]*)', line)
    run = current(side, given.get('session_id', ''))
    if called and MERGE.match(called['words']) and '--help' not in line:
        return deny('The gate runs inside the flow of /merge, which the person types.')
    if run is None or released(side, run):
        return None
    if slept(line) > SLEEP:
        return deny(
            f'No sleep over {SLEEP} seconds. To wait for an agent or a command in the background, end your turn now: '
            'you are called back when it ends. If it already ended, go on with its answer.'
        )
    if re.search(rf'{re.escape(os.path.basename(side.entry))}["\']?\s+(run|test)\b', line):
        return None  # the facade judges it, with its token
    if called and BY_PROGRAM.match(called['words']):
        return refuse(side, run, f'{name} {called["words"].split()[0]}: the program does it at its step', [])
    if COMMIT.search(line):
        if set(allowed(run)) & {'commit', 'commit-request'}:
            return deny(f'The commit goes by the command of the step, which checks its message: {side.entry} where.')
        return refuse(side, run, 'a commit', [])
    if any(TESTS.search(part) for part in re.split(r'[;&|]+', line) if not READER.match(part)):
        return deny(f'Tests run only from the list, by {side.entry} test <token> "<test>", at the step of the tests.')
    return None


EVENTS = {'prompt': prompt, 'session': session, 'stop': stop, 'write': write, 'bash': bash}


def main(side, event):
    """The hook of an event: its payload on the standard input, its answer printed. It never fails."""
    try:
        answer = EVENTS[event](side, json.load(sys.stdin))
        if answer:
            print(json.dumps(answer, ensure_ascii=False))
    except Exception as error:  # a mistake of the hook never holds the work
        os.makedirs(side.data, exist_ok=True)
        with open(os.path.join(side.data, 'hook-errors.log'), 'a', encoding='utf-8') as file:
            file.write(f'{datetime.datetime.now().isoformat()} {event}: {type(error).__name__}: {error}\n')
