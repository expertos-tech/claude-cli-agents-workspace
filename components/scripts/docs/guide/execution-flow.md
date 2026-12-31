# execution-flow.py

What it is and why: [./execution-flow/README.md](../../execution-flow/README.md). Its full usage is its `--help`.

## Run it

```sh
python3 ./execution-flow/execution-flow.py start --data <dir> --flow <file> --actions <program> -- "<text>"
python3 ./execution-flow/execution-flow.py done --data <dir> <token> <result> [--set <name>=<value>]...
python3 ./execution-flow/execution-flow.py where --data <dir>
```

Each answer names the step (`FLOW`), what to do (`DO`), what the step may do (`MAY`), and the call that answers it with
its possible results (`THEN`). `--json` gives the same as an object; its `mayEndTurn` says whether the session may end
its turn there: only at a question for the person or at the end.

## The facade

A script of the workspace runs behind it, unchanged and knowing nothing of the flow:

```sh
python3 ./execution-flow/flow-facade.py --data <dir> --token <token> --action run-test --target test_freight -- \
  python3 -m unittest test_freight
```

Its exit is the one of the command; 3: refused, 4: the flow cannot be read, and in both the command did not run.
`execution-flow.py check` answers the same question without running anything.

## The tests of a change

```sh
python3 ./execution-flow/flow-tests.py list --repo <dir> --data <dir> --change-control ./change-control/change-control.py
python3 ./execution-flow/flow-tests.py run --repo <dir> --data <dir> -- python3 freight/tests/test_price.py
python3 ./execution-flow/flow-tests.py passed --repo <dir> --data <dir> "python3 freight/tests/test_price.py"
```

`list` prints the two lists, `RUN` and `DOES NOT RUN`, each test with its reason. Use `--base <ref>` for what a branch
changed. `run` takes only a test of the last list. What change-control names is changed in three ways:

| The test | What happens |
| --- | --- |
| It passed, and the files it was for and the test itself have the same content | It does not run, whatever the clone, the branch or the commit |
| It only shares a name with what changed: it has a file of its own by that name, or it names a file by a name the change has just created | It does not run |
| It is the test, by name, of a file that calls what changed | It is added, one level only; a caller with no test is named |

`--asked <test>` (repeated) adds a test the person asked for, a file or a command: it runs whole, with nothing of the
code changed too, and again after any change of the repository. `--without <test>` (repeated) takes out one a protection
barred and the person went on without: nothing waits for it, and no error put in the code runs it.

Over 15 minutes, by the time each one took last, the verdict is `too-long`: the person decides with both lists. At
`/merge` the choice is only to run them all or stop: the gate requires every test, so none is left out. The errors put
in the code count in the time of a merge, never in that of a request: they run last, in the background (`APART`).

## The release

When the flow is wrong, the session asks:

```sh
python3 ./execution-flow/ask-free.py --data <dir> --token <token> "<what is wrong>"
```

The person answers, in a terminal of their own: the requests are shown, one is chosen, then `y` or `n`.

```sh
python3 ./execution-flow/free-flow.py --data <dir>          # the requests
python3 ./execution-flow/free-flow.py --data <dir> --all    # every flow, for 24 hours, with no request
python3 ./execution-flow/free-flow.py --data <dir> --lock   # ends every release
```

- `y` gives one token, `<run>-all-<hash>` or `all-<hash>`. The session finds it with `where`.
- Under it every script runs, any result of the step is taken, and `done <token> --goto <state>` goes to any step.
- What the flow would have refused is kept in `<dir>/free/log.jsonl` and shown at the end: what the flow has to learn.

## The exit codes

| Exit | What it means |
| --- | --- |
| 0 | Done |
| 2 | A usage error, or a flow that cannot be used |
| 3 | Refused: not valid at this step; nothing changed |
| 4 | The actions program failed; the flow stays at that step, and `again` runs it once more |

## On a workspace

The workspace has a script that calls `workspace-flow.py` with its root and its side file, here `scripts/flow.sh`:

```sh
bash scripts/flow.sh start request -- add-export
bash scripts/flow.sh done <token> <result> [--set <name>=<value>]...
bash scripts/flow.sh test <token> "<test>"
bash scripts/flow.sh run <token> commit -- git -C <clone> commit -m "<message>"
bash scripts/flow.sh where
bash scripts/flow.sh ask <token> "<what is wrong>"
```

A test, or something to publish or deploy, that the request or the person asks for is named at its step, or while the
work is implemented; the end of the work asks for the line that shows each delivery, as a command run through the
execution record printed it:

```sh
bash scripts/flow.sh done <token> named --set asked="1 => test: test/contrast.test.ts" --set asked="2 => deliver: acme-ui in the feed"
bash scripts/flow.sh done <token> delivered --set delivered="acme-ui in the feed => acme-ui 1.4.0-rc.1"
```

Several lines of one name (`asked`, `proofs`, `runner`, `answers`, `delivered`) come as above, or in one value with a line
each. When a test fails for the line that says how the project runs, and not for the code, the correction says so and
another line takes its place; the tests run again by it:

```sh
bash scripts/flow.sh done <token> runner-wrong
bash scripts/flow.sh done <token> found --set runner="tool:node => bash scripts/node.sh --dir {root}"
```

A file left not committed in a clone holds the start of a step and of a merge: the flow names it at `settle-clone`, where
the session commits it, or writes it back as it was, and goes on:

```sh
bash scripts/flow.sh run <token> commit -- git -C <clone> commit -m "<message>"
bash scripts/flow.sh done <token> settled
```

The person answers a request of release with `bash scripts/flow.sh free`, in a terminal. `hook <event>` is what
`./execution-flow/hooks.json` calls.

## A flow

`first` names the first state, `never` lists what the skill never does, `release: false` refuses any release of the
person, and `states` holds each step:

| Key | What it says |
| --- | --- |
| `who` | `ai`, `person` or `program` |
| `do` | What to do, in one or two sentences |
| `results` | Each possible result and the state it leads to; `@back`: the state that led here |
| `allows` | The actions the step authorizes; with a name, only on the targets the flow keeps under it (`"run-test": "tests"`) |
| `needs` | What a result has to give (`--set`) |
| `proof` | The proof a result has to pass, asked of the actions; `quote-in-text` is made by the machine |
| `saves` | What a step of the program leaves in the flow, for who reads it |
| `clears` | What the flow kept that is no longer true once this step ends |
| `maxVisits`, `over` | How many times the step may be entered, and where the next one goes instead |
| `resets` | The steps whose visits start again from zero when this one ends |

`verify --flow <file>` checks a flow before it is used.

## The actions

The program that does what belongs to one workspace. It reads the run as JSON on its standard input:

| Call | What it prints |
| --- | --- |
| `<program> commands` | `{"<action>": "<command>"}`: what to run or write for each action, with `{token}`, and `{<name>}` for what the flow keeps under it; asked once, at the start |
| `<program> act <state>` | `{"result": "<result>", "data": {...}}`: it did a step of the program |
| `<program> proof <name>` | `{"ok": true}` or `{"ok": false, "why": "<reason>"}` |

An example: `./execution-flow/tests/simulation/actions.py`.
