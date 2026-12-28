# execution-flow

The state machine of a skill. The caller (an AI session) says what it will do and gets the next step; it gives the
result of that step and gets the one after, up to the end. The order of the steps and what each one may do live in a
JSON file per skill, not in the memory of the session.

- A step belongs to the AI, to the person (a question) or to the program, which does it alone and goes on.
- A result is accepted only when the step has it, with what it needs, and when its proof holds: a commit reported with
  files not committed does not advance.
- Each step has a token, valid only while the flow is at that step. A facade asks for it before it runs a script: an
  invented token, an old one, or an action the step does not authorize is refused, and the script does not run.
- The scripts behind the facade know nothing of the flow and never change for it: the flow is a rule of the workspace
  that uses them, not of the scripts.
- A flow that is wrong never holds the work: the session asks, and the person says yes or no in a terminal. A yes is
  one token good for every script to the end. The release does not go through the machine, so it holds when the machine
  is what is broken.
- The tests of a change come as a closed list, with why each one runs and why each other one does not: what passed on
  the same content never runs again, in any clone, and a test that only shares a name with what changed is left out.
- After the context was lost, `where` gives the current step again, with everything the flow kept.
- What belongs to one workspace (open a clone, list the tests, prove a commit) is a program given as input, the
  actions. The machine knows no path, no command and no rule of a side.

The token prevents mistakes, not a hostile caller: whoever can read the data folder can read the token.

How to run it: [./docs/guide/execution-flow.md](../docs/guide/execution-flow.md).

## What it holds

| File | What it is |
| --- | --- |
| `./execution-flow/execution-flow.py` | The entry: its usage (`--help`), its arguments, the answer as text or JSON, the exit codes |
| `./execution-flow/flow-facade.py` | Runs a script, unchanged, only when the current step authorizes it |
| `./execution-flow/flow-tests.py` | The list of tests of a change, one test run with its result kept, and whether they passed; `change-control`, which it asks, does not change |
| `./execution-flow/ask-free.py` | The request of a session to release a flow that is wrong |
| `./execution-flow/free-flow.py` | The answer to those requests, yes or no, for the person alone: it refuses a session |
| `./execution-flow/execution_flow/flow.py` | Reads a flow and names what is wrong with it: a state never reached, one with no way to the end |
| `./execution-flow/execution_flow/store.py` | The runs on disk, one file each |
| `./execution-flow/execution_flow/machine.py` | The state machine: start, done, again, check |
| `./execution-flow/execution_flow/release.py` | The releases of the person and what was done under them |
| `./execution-flow/execution_flow/selection.py` | Which tests have something to do with a change, from the reasons change-control gives |
| `./execution-flow/execution_flow/ledger.py` | What each test last did, on which content |
| `./execution-flow/flows/request.json` | The flow of `/request` |
| `./execution-flow/test-execution-flow.sh` | Its tests (`--tmp <dir>`, then the names of the ones to run) |
| `./execution-flow/tests/simulation/` | A throwaway workspace to prove a flow with an agent that has no context (`build.sh --help`) |

## Not met yet

- The actions of a real workspace: only the ones of the simulation exist. In `/request`, only the paths of a free text
  were proven with them, not the ones of a request by its name.
- The flows of the other skills.
- `flow-tests.py` knows only the passes made through it: a test proven before it was in use runs once more. The time of
  a test it never ran counts as zero against the 15 minutes.
- A test run with only some of its cases counts as its pass, with those names kept beside it: nothing says yet whether
  they were the right ones.
- A pass is held by the files that made the test run and by the test itself. A change in a deeper dependency, two calls
  away, is not seen: change-control does not name it either.
- The merge with a flow of its own, which no release of the development reaches: today the release of everything
  (`free-flow.py --all`) is good for any action, a merge included. The flow of `/merge` has to refuse it.
- Nothing calls it: an edit of a file, a script run without the facade and a turn ended halfway are seen only by
  hooks, which come with the wiring.
- `free-flow.py` knows a session by its variables and by the terminal it lacks. A permission rule that denies it, and
  the refusal of a write in `<data>/free/`, come with the wiring too.
