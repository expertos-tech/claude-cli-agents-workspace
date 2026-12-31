"""What the hooks of a session do with the flow: each function takes the side and the payload of the hook, and gives
what the hook prints, or None for no opinion.

    prompt   a typed /<skill> with a flow starts it; any other text is kept in the open flow, as words of the
             person, and brings it back to the session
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
from .config import any_of, section
from .store import Store

LISTS = section('hooks')
SLEEPS = re.compile(r'(?<![\w./-])sleep\s+(?P<time>\d+(?:\.\d+)?)(?P<unit>[smhd]?)\b')
COMMIT = re.compile(r'\bgit\b[^|;&]*\bcommit\b')
HEREDOC = re.compile(
    r"<<-?\s*(?P<quote>['\"]?)(?P<end>\w+)(?P=quote)(?P<rest>[^\n]*)\n.*?^\s*(?P=end)\b", re.DOTALL | re.MULTILINE
)
PART = re.compile(r"""(?:"(?:\\.|[^"\\])*"|'[^']*'|\\.|[^;&|\n"'\\])+""", re.DOTALL)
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


def keep(side, run, text):
    """What the person typed while the flow is open: what it asks for counts as much as the request."""
    store = Store(side.data)
    with store.locked(run['id']):
        now = store.read(run['id'])
        store.write({**now, 'said': [*now.get('said', []), text]})


def prompt(side, given):
    """A typed command starts its flow; any other text is kept in the open one, which comes back."""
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
    if text and not any_of(LISTS['notOfThePerson']).match(text):
        keep(side, run, text)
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
    """Holds the end of the turn at a step of the session or of the program, at most stopsPerStep times each."""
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
    if times > LISTS['stopsPerStep']:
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


def besides(side, line):
    """The line without its calls of the short command that a token judges: what is chained to one is judged too."""
    program, judged = re.escape(os.path.basename(side.entry)), '|'.join(LISTS['judgedByToken'])
    call = re.compile(rf'\s*(?:\w+=\S*\s+)*(?:ba)?sh\s+["\']?\S*{program}["\']?\s+(?:{judged})\b')
    if call.search(line):
        line = HEREDOC.sub(lambda found: found['rest'], line)  # the message of a commit
    return ' ; '.join(part for part in PART.findall(line) if not call.match(part))


def slept(line):
    """The seconds a command sleeps."""
    return sum(float(found['time']) * LISTS['sleepUnits'][found['unit']] for found in SLEEPS.finditer(line))


def bash(side, given):
    """A command: never the release nor the files of the flow; a commit, a test, what the program does: by the step."""
    line = given.get('tool_input', {}).get('command', '')
    entry = re.escape(os.path.basename(side.entry))
    if re.search(rf'free-flow\.py|{entry}["\']?\s+["\']?free\b', line):
        return deny(
            f'Only the person releases a flow, in a terminal of their own: {side.entry} ask <token> asks for it.'
        )
    if side.config['data'] + '/' in line or side.data + '/' in line:
        return deny(f'The files of the flow are for its program: {side.entry} where shows it.')
    behind = any_of(LISTS['programs'])
    if re.search(rf'{entry}["\']?\s+["\']?_', line) or any(map(behind.match, PART.findall(line))):
        return deny(f'That is of the program itself, which no step authorizes: {side.entry} where says the call.')
    whole = side.path(side.entry.split()[-1])
    if re.search(rf'(^|[\s"\'=]){re.escape(whole)}\b', line):
        # the permission is of the short form: by its whole path the command would ask the person
        return deny(f'Call it as {side.entry}, from {side.root}: cd there first, in a call of its own.')
    line = bare(besides(side, line))
    name = os.path.basename(side.config['command'][-1])
    called = [found['words'] for found in re.finditer(rf'{re.escape(name)}["\']?\s+(?P<words>[^|;&]*)', line)]
    run = current(side, given.get('session_id', ''))
    gate = any_of(LISTS['gate'], after=r'\b')
    if any(gate.match(words) and '--help' not in words for words in called):
        return deny('The gate runs inside the flow of /merge, which the person types.')
    if run is None or released(side, run):
        return None
    if slept(line) > LISTS['sleepSeconds']:
        return deny(
            f'No sleep over {LISTS["sleepSeconds"]} seconds. '
            'To wait for an agent or a command in the background, end your turn now: '
            'you are called back when it ends. If it already ended, go on with its answer.'
        )
    by_program = any_of(LISTS['byTheProgram'], after=r'\b')
    for words in filter(by_program.match, called):
        return refuse(side, run, f'{name} {words.split()[0]}: the program does it at its step', [])
    if COMMIT.search(line):
        if set(allowed(run)) & {'commit', 'commit-request'}:
            return deny(f'The commit goes by the command of the step, which checks its message: {side.entry} where.')
        return refuse(side, run, 'a commit', [])
    if 'read-diff' in allowed(run) and any_of(LISTS['readsTheChange'], after=r'\b').search(line):
        # the session and its agents alike: by hand it would ask the person
        return deny(f'The change is read by {side.entry} diff {run["token"]} [<path>]..., from the workspace root.')
    # a command that only reads: a test it names does not run
    reads = any_of(LISTS['readers'], before=r'\s*', after=r'\b')
    if any(any_of(LISTS['tests']).search(part) for part in re.split(r'[;&|]+', line) if not reads.match(part)):
        return deny(
            f'Tests run only from the list, by {side.entry} test <token> "<test>", at the step of the tests. '
            'One a protection barred: end the step with barred, and the flow asks the person.'
        )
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
