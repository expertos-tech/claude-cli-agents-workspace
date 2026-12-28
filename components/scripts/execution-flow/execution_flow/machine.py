"""The state machine: it starts a run, takes the result of each step, and says the next one.

Each step has a token, "<run id>-<hash>", valid only while the run is at that step. The hash comes from the step before
it and from a random value, so a token is only known by who read the answer of the machine: a call with an invented
or an old one is refused.

What belongs to one workspace (open a clone, list the tests, prove a commit) is a program given as input, the actions:
    <actions> act <state>      does the work of a state of the program; prints {"result": ..., "data": {...}}
    <actions> proof <name>     checks a result; prints {"ok": true|false, "why": ...}
    <actions> commands         what to run or write for each action a step authorizes: {"<action>": "<command>"},
                               with {token} where the token goes; asked once, at the start
All read the run, as JSON, on the standard input.

Example:
    machine = Machine(Store("/tmp/data"))
    run = machine.start("flows/request.json", "/path/actions", "fix the freight")
    run = machine.done(run["token"], "work", {})
"""

import datetime
import hashlib
import json
import secrets
import subprocess

from . import flow as flows

QUOTE_IN_TEXT = "quote-in-text"  # the one proof the machine makes itself: the text is in the run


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
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def as_list(value):
    return value if isinstance(value, list) else [value]


class Machine:
    def __init__(self, store):
        self.store = store

    # the calls

    def start(self, flow_path, actions, text, session=""):
        """A new run, taken to its first step of the AI or of the person."""
        flow = flows.load(flow_path)
        run = {
            "id": secrets.token_hex(3),
            "flow": flow_path,
            "skill": flow["skill"],
            "actions": actions,
            "session": session,
            "started": now(),
            "text": text,
            "step": 0,
            "token": "",
            "state": "",
            "back": None,
            "visits": {},
            "data": {},
            "commands": {},
            "history": [],
        }
        run["commands"] = self._call(run, "commands")
        with self.store.locked(run["id"]):
            self._enter(flow, run, flow["first"])
            return self._advance(flow, run)

    def done(self, token, result, data):
        """The result of the current step; returns the run at the next one."""
        run_id = self._current(token)["id"]
        with self.store.locked(run_id):
            run = self._current(token)
            flow = flows.load(run["flow"])
            state = flow["states"][run["state"]]
            if state["who"] == "program":
                raise Refused(f"{run['state']} is a step of the program: call again", run)
            self._accept(run, state, result, data)
            self._leave(flow, run, result, data)
            return self._advance(flow, run)

    def again(self, token):
        """Runs once more a step of the program that failed."""
        run_id = self._current(token)["id"]
        with self.store.locked(run_id):
            run = self._current(token)
            return self._advance(flows.load(run["flow"]), run)

    def check(self, token, action, target=None):
        """For a script, before it acts: whether this step authorizes the action, on that target. Refused when not."""
        run = self._current(token)
        allows = flows.load(run["flow"])["states"][run["state"]].get("allows", {})
        if action not in allows:
            may = ", ".join(sorted(allows)) or "nothing"
            raise Refused(f"{run['state']} does not authorize {action}; it authorizes: {may}", run)
        if allows[action] is not None:
            listed = as_list(run["data"].get(allows[action], []))
            if target not in listed:
                raise Refused(f"{action} {target}: not in the {allows[action]} of this step: {', '.join(listed)}", run)
        return run

    # inside

    def _current(self, token):
        """The run whose current step has this token."""
        run = self.store.read(token.partition("-")[0])
        if run is None:
            raise Refused(f"{token} is not a token of any flow: only the answer of this program gives one")
        if token != run["token"]:
            raise Refused(f"{token} is not the token of the current step", run)
        return run

    def _accept(self, run, state, result, data):
        """Refuses a result the state does not have, that lacks what it needs, or that its proof denies."""
        results = state.get("results", {})
        if result not in results:
            raise Refused(f"{result} is no result of {run['state']}: {', '.join(results) or 'it is the end'}", run)
        missing = [name for name in state.get("needs", {}).get(result, []) if not data.get(name)]
        if missing:
            raise Refused(f"{result} needs {' '.join(f'--set {name}=<value>' for name in missing)}", run)
        proof = state.get("proof", {}).get(result)
        if proof == QUOTE_IN_TEXT:
            if " ".join(data["quote"].split()) not in " ".join(run["text"].split()):
                raise Refused("the quote is not in the text of the person", run)
        elif proof:
            answer = self._call(dict(run, data={**run["data"], **data}), "proof", proof)
            if answer.get("ok") is not True:
                raise Refused(f"{result} is not proven ({proof}): {answer.get('why', 'no reason given')}", run)

    def _leave(self, flow, run, result, data):
        state = flow["states"][run["state"]]
        for name in state.get("clears", []):
            run["data"].pop(name, None)
        run["data"].update(data)
        entry = {"at": now(), "step": run["step"], "state": run["state"], "who": state["who"], "result": result}
        run["history"].append({**entry, "data": data})
        for name in state.get("resets", []):
            run["visits"].pop(name, None)
        to = state["results"][result]
        self._enter(flow, run, run["back"] if to == flows.BACK else to)

    def _enter(self, flow, run, name):
        """The run at a state, with a new token. Over its visits, it goes to the state "over", which comes back here."""
        before = run["state"]
        limit = flow["states"][name].get("maxVisits")
        if limit and run["visits"].get(name, 0) >= limit:
            run["visits"].pop(name)
            before, name = name, flow["states"][name]["over"]
        else:
            run["visits"][name] = run["visits"].get(name, 0) + 1
        if flows.BACK in flow["states"][name].get("results", {}).values():
            run["back"] = before
        run["step"] += 1
        run["state"] = name
        seed = f"{run['token']} {run['step']} {name} {secrets.token_hex(8)}"
        run["token"] = f"{run['id']}-{hashlib.sha256(seed.encode()).hexdigest()[:12]}"
        self.store.write(run)

    def _advance(self, flow, run):
        """Does the steps of the program, one after the other, up to one of the AI, of the person, or the end."""
        while run["state"] != flows.END and flow["states"][run["state"]]["who"] == "program":
            answer = self._call(run, "act", run["state"])
            result, data = answer.get("result"), answer.get("data", {})
            if result not in flow["states"][run["state"]]["results"]:
                raise ActionError(f"the actions gave {result!r}, which is no result of {run['state']}", run)
            self._leave(flow, run, result, data)
        return run

    def _call(self, run, *arguments):
        try:
            done = subprocess.run(
                [run["actions"], *arguments], input=json.dumps(run), capture_output=True, text=True, check=False
            )
            if done.returncode == 0:
                answer = json.loads(done.stdout)
                if isinstance(answer, dict):
                    return answer
            why = done.stderr.strip() or f"exit {done.returncode}, no JSON object printed"
        except (OSError, ValueError) as error:
            why = str(error)
        raise ActionError(f"{run['actions']} {' '.join(arguments)}: {why}", run)
