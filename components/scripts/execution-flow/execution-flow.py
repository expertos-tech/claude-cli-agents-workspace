#!/usr/bin/env python3
"""execution-flow: the state machine of a skill. Tell it what you will do and it answers with the next step; give it the
result of that step and it answers with the one after, up to the end.

Usage:
  execution-flow.py start --data <dir> --flow <file> --actions <program> [--session <id>] [--json] -- <text>
  execution-flow.py done  --data <dir> <token> <result> [--set <name>=<value>]... [--json]
  execution-flow.py where --data <dir> [<token> | --session <id>] [--json]
  execution-flow.py again --data <dir> <token> [--json]
  execution-flow.py check --data <dir> <token> <action> [<target>]
  execution-flow.py verify --flow <file>

Commands:
  start   a new run of the flow with what the person typed; prints the first step
  done    the result of the current step, one of those it lists; prints the next step. --set gives what the result
          needs; the same name twice makes a list
  where   the current step again, changing nothing: after the context was lost, or when in doubt. With no token, the
          runs not ended, of one session or of all
  again   runs once more a step of the program that failed (exit 4)
  check   for a script, before it acts: exit 0 when the current step authorizes the action, on that target
  verify  whether a flow file can be used

The token of each step comes only from the answer of this program, and is valid only while the flow is at that step.
Pass it to the scripts the step authorizes. Never invent one, never reuse an old one.

Inputs:
  --data <dir>         where the runs are kept (<dir>/runs/<run>.json); created when missing
  --flow <file>        the flow, JSON (./flows/)
  --actions <program>  does the steps of the program and proves results: <program> act <state>, <program> proof <name>,
                       <program> commands; the run as JSON on its standard input, a JSON object on its output

Exit: 0 done; 2 a usage error or a flow that cannot be used; 3 refused: not valid at this step, nothing changed;
      4 the actions program failed: the flow stays at that step (again).

Examples:
  execution-flow.py start --data .work/flow --flow flows/request.json --actions ./actions -- "fix the freight"
  execution-flow.py done --data .work/flow a1b2c3-0123456789ab failed --set failures=test_freight
  execution-flow.py check --data .work/flow a1b2c3-0123456789ab run-test test_freight
"""

import argparse
import json
import os
import shlex
import sys

PAST = 20  # the last steps shown where the flow is
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from execution_flow import flow as flows  # noqa: E402
from execution_flow.machine import ActionError, Machine, Refused  # noqa: E402
from execution_flow.store import Store  # noqa: E402


def given(data):
    """What a result gave, for a line of the past."""
    return f" ({', '.join(f'{name}={value}' for name, value in data.items())})" if data else ""


def view(run, data_dir):
    """What the caller needs to know of a run: its step, what it may do, and the call that answers it."""
    flow = flows.load(run["flow"])
    state = flow["states"][run["state"]]
    failed = state["who"] == "program" and run["state"] != flows.END
    answers = {}
    for result in [] if failed else state.get("results", {}):
        answers[result] = " ".join(f"--set {name}=<{name}>" for name in state.get("needs", {}).get(result, []))
    allows = {}
    for action, source in state.get("allows", {}).items():
        only = None if source is None else run["data"].get(source, [])
        command = run["commands"].get(action, "").replace("{token}", run["token"])
        allows[action] = {"command": command, "only": [only] if isinstance(only, str) else only}
    by_program = []
    for past in reversed(run["history"]):
        if past["who"] != "program":
            break
        by_program.insert(0, f"{past['state']}: {past['result']}")
    entry = f"python3 {shlex.quote(os.path.abspath(__file__))}"
    call = f"{entry} {'again' if failed else 'done'} --data {shlex.quote(data_dir)} {run['token']}"
    return {
        "skill": run["skill"],
        "run": run["id"],
        "step": run["step"],
        "state": run["state"],
        "who": state["who"],
        "do": state["do"],
        "text": run["text"],
        "doneByProgram": by_program,
        "data": run["data"],
        "past": [f"{past['state']}: {past['result']}{given(past['data'])}" for past in run["history"]],
        "allows": allows,
        "token": run["token"],
        "call": "" if run["state"] == flows.END else call,
        "results": answers,
        "never": [rule["what"] for rule in flow.get("never", [])],
        "mayEndTurn": state["who"] == "person" or run["state"] == flows.END,
    }


def show(seen, whole):
    """The view as text; whole: with what each step does not repeat, the text of the person, what is never
    done and the last steps."""
    for past in seen["doneByProgram"]:
        print(f"DONE   by the program: {past}")
    print(f"FLOW   {seen['skill']} {seen['run']}, step {seen['step']}: {seen['state']}")
    who = {"ai": "", "person": "Ask the person, then give the answer: ", "program": "The program failed here: "}
    print(f"DO     {'' if not seen['call'] else who[seen['who']]}{seen['do']}")
    if whole:
        print(f"TEXT   {seen['text']}")
        for rule in seen["never"]:
            print(f"NEVER  {rule}")
        for past in seen["past"][-PAST:]:
            print(f"PAST   {past}")
    for name, value in seen["data"].items():
        print(f"DATA   {name} = {', '.join(map(str, value)) if isinstance(value, list) else value}")
    for action, may in seen["allows"].items():
        print(f"MAY    {action}" + (f": {may['command']}" if may["command"] else ""))
        if may["only"] is not None:
            print(f"       only: {', '.join(may['only'])}")
    if not seen["call"]:
        return
    print(f"THEN   {seen['call']}" + (" <result>, one of:" if seen["results"] else ""))
    for result, needs in seen["results"].items():
        print(f"       {result} {needs}".rstrip())
    if not seen["mayEndTurn"]:
        print("Do not end your turn at this step: do it, then make that call.")


def answer(run, options, whole=False):
    seen = view(run, options.data)
    print(json.dumps(seen, ensure_ascii=False, indent=2)) if options.json else show(seen, whole)


def settings(pairs):
    """name=value pairs; a name given twice makes a list."""
    data = {}
    for pair in pairs:
        name, equal, value = pair.partition("=")
        if not name or not equal:
            raise ValueError(f"--set {pair}: not <name>=<value>")
        if name in data:
            data[name] = (data[name] if isinstance(data[name], list) else [data[name]]) + [value]
        else:
            data[name] = value
    return data


def where(machine, options):
    if options.token:
        run = machine.store.read(options.token.partition("-")[0])
        if run is None:
            raise Refused(f"{options.token} is not a token of any flow")
        return answer(run, options, whole=True)
    runs = [run for run in machine.store.all() if run["state"] != flows.END]
    if options.session:
        runs = [run for run in runs if run["session"] == options.session]
    if len(runs) == 1:
        return answer(runs[0], options, whole=True)
    if options.json:
        return print(json.dumps([view(run, options.data) for run in runs], ensure_ascii=False, indent=2))
    print(f"{len(runs)} flows not ended" + (": where <token> shows one" if runs else ""))
    for run in runs:
        print(f"  {run['token']}  {run['skill']}  {run['state']}  {run['text'][:60]}")


def parser():
    top = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = top.add_subparsers(dest="command", required=True)

    def command(name, data=True, as_json=True):
        sub = commands.add_parser(name, description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
        if data:
            sub.add_argument("--data", required=True, type=os.path.abspath)
        if as_json:
            sub.add_argument("--json", action="store_true")
        return sub

    sub = command("start")
    sub.add_argument("--flow", required=True, type=os.path.abspath)
    sub.add_argument("--actions", required=True, type=os.path.abspath)
    sub.add_argument("--session", default="")
    sub.add_argument("text", nargs="+")
    sub = command("done")
    sub.add_argument("token")
    sub.add_argument("result")
    sub.add_argument("--set", action="append", default=[], metavar="NAME=VALUE")
    sub = command("where")
    sub.add_argument("token", nargs="?")
    sub.add_argument("--session", default="")
    command("again").add_argument("token")
    sub = command("check", as_json=False)
    sub.add_argument("token")
    sub.add_argument("action")
    sub.add_argument("target", nargs="?")
    command("verify", data=False, as_json=False).add_argument("--flow", required=True, type=os.path.abspath)
    return top


def run_command(options):
    if options.command == "verify":
        flows.load(options.flow)
        return print("ok")
    machine = Machine(Store(options.data))
    if options.command == "start":
        answer(machine.start(options.flow, options.actions, " ".join(options.text), options.session), options, whole=True)
    elif options.command == "done":
        answer(machine.done(options.token, options.result, settings(options.set)), options)
    elif options.command == "again":
        answer(machine.again(options.token), options)
    elif options.command == "check":
        run = machine.check(options.token, options.action, options.target)
        print(f"authorized: {options.action} at {run['state']}")
    else:
        where(machine, options)


def main():
    options = parser().parse_args()
    try:
        run_command(options)
    except (flows.FlowError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    except (Refused, ActionError) as error:
        failed = isinstance(error, ActionError)
        print(f"{'failed' if failed else 'NOT A VALID FLOW'}: {error}", file=sys.stderr)
        if error.run:
            print("The flow is here:", file=sys.stderr)
            sys.stdout, out = sys.stderr, sys.stdout
            show(view(error.run, options.data), whole=True)
            sys.stdout = out
        return 4 if failed else 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
