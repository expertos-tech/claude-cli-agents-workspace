"""The state machine: it starts a run, takes the result of each step, and says the next one.

Each step has a token, "<run id>-<hash>", valid only while the run is at that step. The hash comes from the step before
it and from a random value, so a token is only known by who read the answer of the machine: a call with an invented
or an old one is refused.

What belongs to one workspace (open a clone, list the tests, prove a commit) is a program given as input, the actions:
    <actions> act <state>      does the work of a state of the program; prints {"result": ..., "data": {...}}
    <actions> proof <name>     checks a result; prints {"ok": true|false, "why": ...}
    <actions> commands         what to run or write for each action a step authorizes: {"<action>": "<command>"},
                               with {token}, and {<name>} for what the flow keeps under it; asked once, at the start
All read the run, as JSON, on the standard input. <actions> is a file, or a command line with its arguments.

A flow with "release": false takes no release of the person: only its own tokens, step by step.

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
from . import release

QUOTE_IN_TEXT = 'quote-in-text'  # the one proof the machine makes itself: the text is in the run


class Refused(Exception):
    """A call that is not valid now. run: where the flow is, when the call named a run."""

    def __init__(self, why, run=None):
        super().__init__(why)
        self.run = run


class ActionError(Exception):
    """The actions program failed; the run stays where it was. run: that run."""

    def __init__(self, why, run):
        super().__init__(why)
        self.run = run


def now():
    """The time, as the runs keep it."""
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def as_list(value):
    """A list, of the value alone when it is not one."""
    return value if isinstance(value, list) else [value]


class Machine:
    """The state machine over the runs of a store."""

    def __init__(self, store):
        self.store = store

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
            'locked': flow.get('release') is False,
            'started': now(),
            'text': text,
            'step': 0,
            'token': '',
            'state': '',
            'back': None,
            'visits': {},
            'data': {},
            'commands': {},
            'history': [],
        }
        run['commands'] = self._call(run, 'commands')
        with self.store.locked(run['id']):
            self._enter(flow, run, flow['first'])
            return self._advance(flow, run)

    def done(self, token, result, data, goto=None):
        """The result of the current step; returns the run at the next one. Under a release of the person any result of
        the step is taken, what would refuse it only noted, and goto leads to any step."""
        run_id = self._current(token)['id']
        with self.store.locked(run_id):
            run = self._current(token)
            flow = flows.load(run['flow'])
            free = self.free(run)
            if free and goto:
                return self._go(flow, run, goto, data, free)
            if goto:
                raise Refused('only a flow the person released goes to any step', run)
            state = flow['states'][run['state']]
            if free and state['who'] == 'program' and result in state.get('results', {}):
                release.note(self.store.data, free['token'], f'{run["state"]}: done by the session, not by the program')
                self._leave(flow, run, result, data, who='ai')
                return self._advance(flow, run)
            try:
                self._accept(run, state, result, data)
            except (Refused, ActionError) as error:
                if not free or result not in state.get('results', {}):
                    raise
                release.note(self.store.data, free['token'], f'{run["state"]}: {result}: {error}')
            self._leave(flow, run, result, data)
            return self._advance(flow, run)

    def again(self, token):
        """Runs once more a step of the program that failed."""
        run_id = self._current(token)['id']
        with self.store.locked(run_id):
            run = self._current(token)
            return self._advance(flows.load(run['flow']), run)

    def check(self, token, action, target=None, strict=False):
        """Whether this step authorizes the action of a script, on that target; Refused when not. strict:
        what the step says even when the person released the flow."""
        run = self._current(token)
        if not strict and self.free(run):
            return run
        allows = flows.load(run['flow'])['states'][run['state']].get('allows', {})
        if action not in allows:
            may = ', '.join(sorted(allows)) or 'nothing'
            raise Refused(f'{run["state"]} does not authorize {action}; it authorizes: {may}', run)
        if allows[action] is not None:
            listed = as_list(run['data'].get(allows[action], []))
            if target not in listed:
                raise Refused(f'{action} {target}: not in the {allows[action]} of this step: {", ".join(listed)}', run)
        return run

    def free(self, run):
        """The release in force for a run, or None."""
        return None if run.get('locked') else release.of(self.store.data, run['id'])

    # inside

    def _current(self, token):
        """The run whose current step has this token."""
        run = self.store.read(token.partition('-')[0])
        if run is None:
            raise Refused(f'{token} is not a token of any flow: only the answer of this program gives one')
        if token != run['token'] and (run.get('locked') or not release.find(self.store.data, token)):
            raise Refused(f'{token} is not the token of the current step', run)
        return run

    def _accept(self, run, state, result, data):
        """Refuses a result the state does not have, that lacks what it needs, or that its proof denies."""
        if state['who'] == 'program' and run['state'] != flows.END:
            raise Refused(f'{run["state"]} is a step of the program: call again', run)
        results = state.get('results', {})
        if result not in results:
            raise Refused(f'{result} is no result of {run["state"]}: {", ".join(results) or "it is the end"}', run)
        missing = [name for name in state.get('needs', {}).get(result, []) if not data.get(name)]
        if missing:
            raise Refused(f'{result} needs {" ".join(f"--set {name}=<value>" for name in missing)}', run)
        proof = state.get('proof', {}).get(result)
        if proof == QUOTE_IN_TEXT:
            if ' '.join(data['quote'].split()) not in ' '.join(run['text'].split()):
                raise Refused('the quote is not in the text of the person', run)
        elif proof:
            answer = self._call(dict(run, data={**run['data'], **data}), 'proof', proof)
            if answer.get('ok') is not True:
                raise Refused(f'{result} is not proven ({proof}): {answer.get("why", "no reason given")}', run)

    def _go(self, flow, run, goto, data, free):
        """To any step, under a release."""
        if goto not in flow['states']:
            raise Refused(f'{goto} is no step: {", ".join(flow["states"])}', run)
        release.note(self.store.data, free['token'], f'{run["state"]}: went to {goto}')
        entry = {'at': now(), 'step': run['step'], 'state': run['state'], 'who': 'person'}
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
        self._enter(flow, run, run['back'] if to == flows.BACK else to)

    def _enter(self, flow, run, name):
        """The run at a state, with a new token. Over its visits, it goes to the state "over", which comes back here."""
        before = run['state']
        free = self.free(run)
        limit = None if free else flow['states'][name].get('maxVisits')
        if limit and run['visits'].get(name, 0) >= limit:
            run['visits'].pop(name)
            before, name = name, flow['states'][name]['over']
        else:
            run['visits'][name] = run['visits'].get(name, 0) + 1
        if flows.BACK in flow['states'][name].get('results', {}).values():
            run['back'] = before
        run['step'] += 1
        run['broken'] = 0
        run['state'] = name
        seed = f'{run["token"]} {run["step"]} {name} {secrets.token_hex(8)}'
        run['token'] = f'{run["id"]}-{hashlib.sha256(seed.encode()).hexdigest()[:12]}'
        if name == flows.END and free:
            run['outside'] = release.notes(self.store.data, free['token'])
            release.end(self.store.data, run['id'])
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
