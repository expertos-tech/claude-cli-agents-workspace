# aiwp-cmds.sh

What it is and why: [./aiwp-cmds/README.md](../../aiwp-cmds/README.md). Its full usage, for a profile, is its `--help`.
Nobody uses it until the owner authorizes it.

## Run it

```sh
bash ./aiwp-cmds/aiwp-cmds.sh --profile <file> [--session <id>] [--dry-run] <command> [args]
```

| Option | What it is |
| --- | --- |
| `--profile <file>` | The profile: every place and program comes from it. The command runs from any folder |
| `--session <id>` | The session that owns what it opens; default, the variable the profile's `caller.session_env` names |
| `--dry-run` | `workbranch`'s: says what it would do. A program of one side refuses it |

## Commands

| Command | What it does |
| --- | --- |
| `start <name> [--branch <type>/<slug>] [--start-anyway]` | The transition commit that moves a request to in progress; `open --request` comes after. A request in progress already is refused: `open --request` alone goes on with it |
| `open <type>/<slug> [<repo>...] [--work <work>] [--request <name>] [--resume] [--local-start]` | A work branch of each repository given (none when the profile's repository is the root). Every one is checked before any is created: one refused leaves nothing for any |
| `run <work>[/<path>] [--level <n>\|production] [--class <class>] -- <command>...` | Runs a command in the path, judged for what it touches and recorded |
| `status [<work>] [--json]` | The works, their paths and their request; with no work, what the side adds (`caller.points.status_all`), then the requests no work records |
| `push <work>[/<path>]` | Pushes every path of the work, or the one given, never forced, after the checks of what may not leave |
| `leave <work>[/<path>] <sha> --not <ref>...` | Those checks alone |
| `close <work> [--discard [--start-over]]` | `workbranch`'s `close`, `discard` or `start-over`, after what the side's points take down (its Docker copies and playgrounds). `close` also deletes the merged work branch on the remote, `--discard` keeps it there. A `close` that cannot read the remote is refused and the work stays, whatever the profile |
| `merged <work>[/<path>] [--request <name>]` | Records a merge, at the sha the side's gate judged when `caller.judged` names its record |
| `step start\|done\|range <work> [...]` | A step of a request |
| `index [--work <work>] <command> [args]` | The index program of the side, its output and exit as they are; `move <name> doing --repair --reason <text>` is `repair`; where the requests are in a repository of their own, `set <name> --step`, `set <name> steps=` and `steps-reset` are each one transition commit |
| `repair`, `drop`, `archive`, `record`, `language` | `workbranch`'s, as they are |
| `_stop-check` | `workbranch`'s `stop-check` |
| the commands of `caller.commands` | The program the profile names, the arguments after its own words |
| `promote qa --open <project>... [--major <repo>]...` (`caller.publication.version.by` `program`) | Under the person's order and one lock per repository: the version commit of each repository the plan of [flow](flow.md) names, made on `developer` and logged, nothing pushed; a `prove` line for each |
| `promote qa --open` (`by` `session`) | Under the order and the lock: a release path of the root (`workbranch open --release`), its version commit and the moves of its requests; the `next:` line with its sha |
| `prove <repo> <sha> --test <command>` \| `--untested`; `prove <work> <sha>` | The proof of a version commit by [publication](publication.md) `prove`, logged: `<command>` written as the plan `<locks>/<key>/plans/<sha256>.sh`; the side's plan program (`caller.publication.plans.qa`) where the profile names one |
| `promote qa <project>...`; `promote qa <work> <sha>` | Publishes what `--open` made, each version commit with a proof that passed, in one atomic push per repository, the order spent after its check; then the requests that reached `qa` |
| `promote qa --plan [<project>...]` (`by` `program`) | What `--open` would make, with no order and no lock |
| `bugfix`, `migration`, `qa`, `regularize`, `promote main`, and `down` when the profile has no such command | Not available yet, exit `2` |

A `<work>/<path>` may also be given from the root (`.work/clones/<work>/<path>`) or absolute. The contracts of the
commands of `workbranch`: [./docs/guide/workbranch.md](workbranch.md).

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Done |
| `1` | Refused, or a check failed: nothing was changed but what the message says |
| `2` | A usage error, a wrong profile, or a command not available yet |
| `3` | A merge conflict of `step start`, left in the path to resolve; or what a command of one side says (a Docker network collision of a copy) |

## The profile

The fields of [workbranch](workbranch.md#the-profile) (in both profiles `agent_env` is `CLAUDECODE`: the commits made
in a session of an agent say so), and `caller`, which `workbranch` never reads. Every path is
relative to `root`. A program `workbranch` runs through a bridge of this command is an argv that ends in
`--profile {profile}`: `["python3", "-I", "-B", "{root}/<command>/lib/flow_bridge.py", "--profile", "{profile}"]`; there
`workbranch` fills `{root}` and `{profile}` alone. With `data_root` in `work`, `programs.index_py` starts with `env`:
`merged` and `release` would else look for the bridge inside the path of the work, which an older branch lacks. The
bridge itself runs the index program that path holds.

In an argv of `caller`, `{root}`, `{works}`, `{scripts}`, `{command}` (this command's folder) and `{profile}`
stand for those places, and the word `@<name>` for the list `words.<name>`.

| Field of `caller` | What it is |
| --- | --- |
| `scripts` | The folder of the components, required |
| `session_env` | The variable that holds the session's id |
| `language` | A settings file whose `language` goes to `index status`, for a side that does not carry it into its paths |
| `judged` | The files of a work folder, in order, whose first word is the sha the gate judged; `{path}` is the path's name |
| `repositories` | `base`, the folder an `open <repo>` is relative to, and `named`, the names taken from the root instead (a pattern, and the message when it is no repository yet, or `null`) |
| `programs` | `git_flow`, `index` and `session_names` of the side, behind the bridges |
| `pre_adoption` | `refuse`: a branch whose base the repository lacks is refused, naming both. Absent, the git flow's own answer: in a repository with no `developer` yet, an ordinary branch starts from `main` |
| `index` | Per index command, the options it gets before it |
| `secret_scan` | `{"compose", "config", "mount"}`, gitleaks through docker compose with `mount` at `/work`, or `{"command": [argv]}`, given the repository and the range: exit `0` clean, `1` a secret, any other did not run |
| `points` | `after_open`, `before_close`, `status` (as `workbranch` runs them) and `status_all`, each a list of argvs |
| `publication` | The git flow's publications: `flow`, the flow file of [publication](publication.md) (`remote` set to `null` where the repository has none); `locks`, the folder of the locks and logs, one folder per repository; `orders`, the `folder` of the person's orders, the `commands` that give them (`promote`, `bugfix`) and, optionally, `root`, an argv whose output is the root that holds them; `version`, `by` (`program`: one version commit per repository, by `run`; `session`: a release path, its version written by `run`) and its `run`; `plans`, per target, the argv of the side's plan of the proof |
| `commands` | The commands of one side: `{"<name>": {"run": [argv], "usage": ["<line>"...]}}`; a name that starts with `_` is listed as internal |
| `once` | The lines a point says for every work that `status` prints only once |
| `words` | Named lists of words, for what several argvs begin with |
| `usage` | `about` and `examples`, the lines of the usage that only this side has |

A new layout is a new profile file, wherever it is: nothing looks for it.

## Examples

```sh
bash ./aiwp-cmds/aiwp-cmds.sh --profile <profile> open feat/add-export acme/billing-api globex/billing-api
# the paths: <works>/<today>-add-export/acme--billing-api and .../globex--billing-api
bash ./aiwp-cmds/aiwp-cmds.sh --profile <profile> run 2026-12-07-add-export/acme--billing-api --level 1 -- bash tests/run.sh
bash ./aiwp-cmds/aiwp-cmds.sh --profile <profile> close 2026-12-07-add-export
```

## Tests

```sh
python3 -I ./aiwp-cmds/tests/test_command.py          # the command and its bridges, no repository with commits
python3 -I ./aiwp-cmds/tests/test_parity.py           # the parity runner itself, on canned data
bash ./aiwp-cmds/tests/test-side-scripts.sh           # the scripts of one side, with stubs
```

The parity with the commands of today, in a terminal outside any session (it creates repositories and commits on their
permanent branches, all inside the lab folder given):

```sh
python3 -I ./aiwp-cmds/tests/parity.py --lab <empty temporary folder> --base <commit> [--side P|M] [--only S-nnn,...]
```

It goes on after a failure, runs again only what is missing or failed, and ends with a summary per scenario and per
row of the inventory in `<lab>/results/`; its `--help` says the rest.

- A scenario has no terminal: its input is empty, it is a session of its own, and an editor or a pager returns at once,
  for both commands alike. What it leaves running is ended with it.
- `--judge` compares again what the lab holds, with the matrix as it is now, and runs nothing; a copy of the lab in
  another folder is judged the same. With `--kept` it compares the recordings of a lab whatever programs made them,
  after a change of the matrix or of the comparison: its first line says that they prove nothing of the programs as
  they are now.
- Every scenario of the plan is in the matrix or left out with its reason: 239 are in it, 177 are left out, by group
  step5 (148), calls no command (14), step7 (8) and step6 (7). `--list` prints each one.
- A promotion to `qa` of today, one call, runs here in the three calls of `promote`: `--open`, a `prove` of each
  version commit it named (with the `--test` or `--untested` the call gave), then the publication.
- Where the text of a command is the component's, what must still be there is compared: the names its line cites; the
  file of a request that moved, where the command of today prints it (`request: <file>`); of `status`, the facts of each path (the branch, the base, ahead, not pushed, uncommitted, in its base, the owner, the
  request), each in the words of either command (the table is in `./aiwp-cmds/tests/parity/facts.py`); of `run`, what
  the program it ran printed, in its order.
- Whether `run` executed its command is a fact of each side, whatever the exit codes. Where only this command executes
  it, `D-7` admits it only for the lines `no_longer_refused` of the matrix holds, word by word, each refused by the
  closed list of the command of today and for no other reason: a line of the wrong place or of a remote is never one.
- A refusal is compared by its reason (`./aiwp-cmds/tests/parity/reasons.py`): of a `close`, each thing each path would
  lose; of any other, its kind, in the words of either command. A reason the command of today gives and this one does
  not is a failure; one more is not.
- A Python traceback of this command, and a failure of it with no refusal or error line, always fail: no admission may
  name them.
- A check of a suite that fails only in the new run fails nothing by itself, since a suite asserts the texts of the
  command of today: it is written in the file of its scenario, and the summary counts them. The differences are what
  fails. Read those the differences do not explain: a line this command no longer prints is seen only there.
- Of the secret scan, what counts is that one ran in each call: one the command of today runs and this one does not is a
  failure, and so are fewer of them; as many or more, or of other commits, are admitted (`D-8`). The summary names,
  without failing, the scenarios where this command scanned the same commits more than once in a call.
- What differs and is meant to is in `./aiwp-cmds/tests/parity/matrix.json`, each with its decision and its reason: an
  admission names the kind of difference, the place, the call, and both values as narrowly as they can be said, and one
  of a refusal that is gone says which one (`said`, what the command of today must have said): a lock or the refusal of
  a secret lost in the same call is not admitted. Its decision is one of the plan by its name, or one of the owner by
  its day (`owner 2026-12-22`); `changes` are the lines of a test of today that cannot run as they are with both
  commands (a line that reaches the network now that `run` keeps no list of commands). The head of
  `./aiwp-cmds/tests/parity/matrix.py` describes each field.
