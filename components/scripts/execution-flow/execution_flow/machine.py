"""The state machine: it starts a run, takes the result of each step, and says the next one.

Each step has a token, "<run id>-<hash>". It names the run and is no key: any token of a run is taken at the step where
the run is, and a token of no run means the open flow of the session.

The flow is tried first and never stops the work: what a step refuses is refused once, and the same again goes on
outside the flow, with a note (outside.py). A step of the program that fails twice is done by the session.

What belongs to one workspace (open a clone, list the tests, prove a commit) is a program given as input, the actions:
    <actions> act <state>      does the work of a state of the program; prints {"result": ..., "data": {...}}, and
                               "outside": [...] with what it leaves out of the flow, for the notes
    <actions> proof <name>     checks a result; prints {"ok": true|false, "why": ...}, and "never": true when the same
                               again is refused too
    <actions> commands         what to run or write for each action a step authorizes: {"<action>": "<command>"},
                               with {token}, and {<name>} for what the flow keeps under it; asked once, at the start
All read the run, as JSON, on the standard input. <actions> is a file, or a command line with its arguments.

A flow with "outside": false takes no way outside: what it refuses stays refused, and a step of its program that fails
twice is for the person.

Example:
    machine = Machine(Store("/tmp/data"))
    run = machine.start("flows/request.json", "/path/actions", "fix the freight")
    run = machine.done(run["token"], "work", {})
"""

import datetime
import hashlib
import json
import os
import secrets
import shlex
import subprocess

from . import flow as flows
from . import outside

QUOTE_IN_TEXT = 'quote-in-text'  # the one proof the machine makes itself: the text is in the run


class Refused(Exception):
    """A call that is not valid now. run: where the flow is, when the call named a run; never: the same again is refused
    too, since it has no way outside the flow."""

    def __init__(self, why, run=None, never=False):
        super().__init__(why)
        self.run = run
        self.never = never


class ActionError(Exception):
    """The actions program failed; the run stays where it was. run: that run."""

    def __init__(self, why, run):
        super().__init__(why)
        self.run = run


TIME = '%Y-%m-%dT%H:%M:%SZ'


def now():
    """The time, as the runs keep it."""
    return datetime.datetime.now(datetime.timezone.utc).strftime(TIME)


def as_list(value):
    """A list, of the value alone when it is not one."""
    return value if isinstance(value, list) else [value]


def shaped(flow, data):
    """The data of an answer, each name of the "lists" of the flow as a list: one --set gives its value alone, and the
    actions read a list."""
    lists = flow.get('lists', [])
    return {name: (as_list(value) if value else []) if name in lists else value for name, value in data.items()}


def by_hand(run, state):
    """Whether this step of the program failed twice, so the session does it."""
    failed = state['who'] == 'program' and run['state'] != flows.END and run.get('broken', 0) > 1
    return failed and not run.get('locked')


class Machine:
    """The state machine over the runs of a store. session: whose open flow a token of no run means."""

    def __init__(self, store, session=''):
        self.store = store
        self.session = session

    # the calls

    def start(self, flow_path, actions, text, session='', entry=''):
        """A new run, taken to its first step of the AI or of the person. entry: the command its answers name."""
        flow = flows.load(flow_path)
        run = {
            'id': secrets.token_hex(3),
            'flow': flow_path,
            'skill': flow['skill'],
            'actions': actions,
            'session': session,
            'entry': entry,
            'locked': flow.get('outside') is False,
            'started': now(),
            'text': text,
            'step': 0,
            'token': '',
            'state': '',
            'back': None,
            'visits': {},
            'refused': {},
            'outside': [],
            'data': {},
            'commands': {},
            'history': [],
        }
        run['commands'] = self._call(run, 'commands')
        with self.store.locked(run['id']):
            self._enter(flow, run, flow['first'])
            return self._advance(flow, run)

    def done(self, token, result, data, goto=None):
        """The result of the current step; returns the run at the next one. What refuses it does so once: the same again
        is taken, with a note. goto: another step, by the same rule."""
        run_id = self._current(token)['id']
        with self.store.locked(run_id):
            run = self._current(token)
            flow = flows.load(run['flow'])
            data = shaped(flow, data)
            if goto:
                return self._go(flow, run, goto, data)
            state = flow['states'][run['state']]
            hand = by_hand(run, state)
            try:
                self._accept(flow, run, result, data)
            except (Refused, ActionError) as error:
                if getattr(error, 'never', False) or not self._passes(run, result, str(error)):
                    raise
            if hand:
                outside.note(run, f'{run["state"]}: done by the session, not by the program: {result}')
            self._leave(flow, run, result, data, who='ai' if hand else None)
            return self._advance(flow, run)

    def again(self, token):
        """Runs once more a step of the program that failed."""
        run_id = self._current(token)['id']
        with self.store.locked(run_id):
            run = self._current(token)
            return self._advance(flows.load(run['flow']), run)

    def check(self, token, action, target=None):
        """The run, when the step authorizes the action of a script, on that target, or when the same was refused
        before at this step; else Refused."""
        run_id = self._current(token)['id']
        with self.store.locked(run_id):
            run = self._current(token)
            why = self._not_allowed(run, action, target)
            if not why:
                return run
            never = action in outside.LISTS['never']
            if never or not self._passes(run, f'{action} {target or ""}'.strip(), why):
                raise Refused(why, run, never)
            return run

    # inside

    def _current(self, token):
        """The run this token names, whatever the step it was given at; with a token of none, the open flow of the
        session."""
        run = self.store.named(token, self.session)
        if run is None:
            why = f'{token} names no flow, and this session has none open: start opens one, where shows them'
            raise Refused(why, never=True)
        return run

    def _passes(self, run, kind, why):
        """Whether what was refused goes on outside the flow; the run keeps the refusal, or the note."""
        gone = outside.passes(run, kind, why)
        self.store.write(run)
        return gone

    def _not_allowed(self, run, action, target):
        """Why this step does not authorize the action, on that target; '' when it does."""
        allows = flows.load(run['flow'])['states'][run['state']].get('allows', {})
        if action not in allows:
            return (
                f'{run["state"]} does not authorize {action}; it authorizes: {", ".join(sorted(allows)) or "nothing"}'
            )
        listed = [] if allows[action] is None else as_list(run['data'].get(allows[action], []))
        if allows[action] is not None and target not in listed:
            return f'{action} {target}: not in the {allows[action]} of this step: {", ".join(listed)}'
        return ''

    def _accept(self, flow, run, result, data):
        """Refuses a result the state does not have, that lacks what it needs, or that its proof denies."""
        state, hand = flow['states'][run['state']], by_hand(run, flow['states'][run['state']])
        if state['who'] == 'program' and run['state'] != flows.END and not hand:
            raise Refused(f'{run["state"]} is a step of the program: call again', run, never=True)
        results = state.get('results', {})
        if result not in results:
            mine = f'{result} is no result of {run["state"]}: {", ".join(results) or "it is the end"}'
            others = [name for name, other in flow['states'].items() if result in other.get('results', {})]
            if others and run['state'] != flows.END and not run.get('locked'):
                mine += f'. It is of {", ".join(others)}: --goto <step> leads there'
            raise Refused(mine, run, never=True)
        needs = state.get('saves', []) if hand else state.get('needs', {}).get(result, [])
        missing = [name for name in needs if not data.get(name)]
        strict = result in state.get('strict', [])
        if missing:
            raise Refused(f'{result} needs {" ".join(f"--set {name}=<value>" for name in missing)}', run, strict)
        proof = state.get('proof', {}).get(result)
        if proof == QUOTE_IN_TEXT:
            if ' '.join(data['quote'].split()) not in ' '.join(run['text'].split()):
                raise Refused('the quote is not in the text of the person', run)
        elif proof:
            answer = self._call(dict(run, data={**run['data'], **data}), 'proof', proof)
            if answer.get('ok') is not True:
                why = answer.get('why', 'no reason given')
                raise Refused(f'{result} is not proven ({proof}): {why}', run, strict or answer.get('never') is True)

    def _go(self, flow, run, goto, data):
        """To any step, outside the order of the flow, but one that only what the person asks for leads to."""
        if goto not in flow['states']:
            raise Refused(f'{goto} is no step: {", ".join(flow["states"])}', run, never=True)
        if flow['states'][goto].get('onlyAsked'):
            ways = [name for name, state in flow['states'].items() if goto in state.get('results', {}).values()]
            raise Refused(f'{goto} is only for what the person asks: {", ".join(ways)} leads there', run, never=True)
        why = f'{run["state"]} does not lead there by itself: its results do'
        if not self._passes(run, f'--goto {goto}', why):
            raise Refused(f'--goto {goto}: {why}', run)
        entry = {'at': now(), 'step': run['step'], 'state': run['state'], 'who': 'ai'}
        run['history'].append({**entry, 'result': f'to {goto}', 'data': data})
        run['data'].update(data)
        self._enter(flow, run, goto)
        return self._advance(flow, run)

    def _leave(self, flow, run, result, data, who=None):
        """Keeps what the step gave and enters the next one. who: who did it, when not the one of the step."""
        state = flow['states'][run['state']]
        for name in state.get('clears', []):
            run['data'].pop(name, None)
        run['data'].update(data)
        entry = {'at': now(), 'step': run['step'], 'state': run['state'], 'who': who or state['who'], 'result': result}
        run['history'].append({**entry, 'data': data})
        for name in state.get('resets', []):
            run['visits'].pop(name, None)
        to = state['results'][result]
        if to == flows.BACK:
            to = run['back']
            if state['who'] == 'person' and run['visits'].get(to):
                run['visits'][to] -= 1  # the same visit goes on: what the person said is no new try
        self._enter(flow, run, to)

    def _enter(self, flow, run, name):
        """The run at a state, with a new token and nothing refused yet. Over its visits, it goes to the state "over",
        which comes back here; limited keeps the first one that was over, for who reads why."""
        before, states = run['state'], flow['states']
        over = None
        while states[name].get('maxVisits') and run['visits'].get(name, 0) >= states[name]['maxVisits']:
            run['visits'].pop(name)
            over = over or name
            before, name = name, states[name]['over']
        if over:
            run['limited'] = over
        run['visits'][name] = run['visits'].get(name, 0) + 1
        # from one step that goes back to another (the wait after a question), the way back stays the one of the first
        if flows.goes_back(states[name]) and not (run.get('back') and flows.goes_back(states.get(before, {}))):
            run['back'] = before
        run['step'] += 1
        run['broken'] = 0
        run['refused'] = {}
        run['state'] = name
        seed = f'{run["token"]} {run["step"]} {name} {secrets.token_hex(8)}'
        run['token'] = f'{run["id"]}-{hashlib.sha256(seed.encode()).hexdigest()[:12]}'
        self.store.write(run)

    def _advance(self, flow, run):
        """Does the steps of the program, one after the other, up to one of the AI, of the person, or the end."""
        while run['state'] != flows.END and flow['states'][run['state']]['who'] == 'program':
            try:
                answer = self._call(run, 'act', run['state'])
                result, data = answer.get('result'), answer.get('data', {})
                if result not in flow['states'][run['state']]['results']:
                    raise ActionError(f'the actions gave {result!r}, which is no result of {run["state"]}', run)
            except ActionError:
                run['broken'] = run.get('broken', 0) + 1
                self.store.write(run)
                raise
            for what in answer.get('outside', []):
                outside.note(run, what)
            self._leave(flow, run, result, data)
        return run

    def _call(self, run, *arguments):
        """The JSON object the actions program answers; ActionError when it does not."""
        actions = [run['actions']] if os.path.exists(run['actions']) else shlex.split(run['actions'])
        try:
            done = subprocess.run(
                [*actions, *arguments], input=json.dumps(run), capture_output=True, text=True, check=False
            )
            if done.returncode == 0:
                answer = json.loads(done.stdout)
                if isinstance(answer, dict):
                    return answer
            why = done.stderr.strip() or f'exit {done.returncode}, no JSON object printed'
        except (OSError, ValueError) as error:
            why = str(error)
        raise ActionError(f'{run["actions"]} {" ".join(arguments)}: {why}', run)
