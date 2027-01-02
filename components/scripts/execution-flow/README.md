# execution-flow

The state machine of a skill. The caller (an AI session) says what it will do and gets the next step; it gives the
result of that step and gets the one after, up to the end. The order of the steps and what each one may do live in a
JSON file per skill, not in the memory of the session.

- A step belongs to the AI, to the person (a question) or to the program, which does it alone and goes on.
- A result is accepted only when the step has it, with what it needs, and when its proof holds: a commit reported with
  files not committed does not advance.
- Each step says what it authorizes. A facade asks before it runs a script: an action the step does not authorize is
  refused, and the script does not run.
- The flow is mandatory and always tried first, and it never stops the work. The first refusal says why and what the step
  expects; the same again at that step goes on outside the flow, and the flow keeps a note of it. Entering a step makes it
  strict again. A refusal whose reason changes each time is progress, and has a limit of its own (`outside`, in
  `config.json`).
- There is no key. The token of a call names the flow, not the step: an old one is taken where the flow is, and one of no
  flow means the open flow of the session.
- The scripts behind the facade know nothing of the flow and never change for it: the flow is a rule of the workspace
  that uses them, not of the scripts.
- A step of the program that fails twice is done by the session, which gives its result.
- The tests of a change come as a closed list, with why each one runs and why each other one does not: what passed on
  the same content never runs again, in any clone, and a test that only shares a name with what changed is left out.
- After the context was lost, `where` gives the current step again, with everything the flow kept.
- A flow may have no way outside (`"outside": false`): the merge has none, and its actions never go outside in any flow. A
  result may have none either (`strict`): a delivery nobody read back.
- What belongs to one workspace (open a clone, list the tests, prove a commit) is a program given as input, the
  actions. The machine knows no path, no command and no rule of a side.

The flow prevents mistakes, not a hostile caller.

How to run it: [./docs/guide/execution-flow.md](../docs/guide/execution-flow.md).

## What it holds

| File | What it is |
| --- | --- |
| `./execution-flow/execution-flow.py` | The entry: its usage (`--help`), its arguments, the answer as text or JSON, the exit codes |
| `./execution-flow/flow-facade.py` | Runs a script, unchanged, only when the current step authorizes it |
| `./execution-flow/flow-tests.py` | The list of tests of a change, one test run with its result kept, and whether they passed; `change-control`, which it asks, does not change |
| `./execution-flow/workspace-flow.py` | The flows on a workspace, by one short command |
| `./execution-flow/execution_flow/config.py` | Reads that file |
| `./execution-flow/execution_flow/flow.py` | Reads a flow and names what is wrong with it: a state never reached, one with no way to the end |
| `./execution-flow/execution_flow/store.py` | The runs on disk, one file each |
| `./execution-flow/execution_flow/machine.py` | The state machine: start, done, again, check |
| `./execution-flow/execution_flow/outside.py` | What goes on outside the flow, and the notes of it |
| `./execution-flow/execution_flow/selection.py` | Which tests have something to do with a change, from the reasons change-control gives |
| `./execution-flow/execution_flow/tests_config.py` | The tests the languages and the project give to a changed file |
| `./execution-flow/execution_flow/proof.py` | What the run of a test says: passed, barred, or failed and why |
| `./execution-flow/execution_flow/projects.py` | The dependencies, the lint and the build of a project, by its kind |
| `./execution-flow/execution_flow/test_runners.py` | How one test file of a project runs, by the line of its folder |
| `./execution-flow/execution_flow/several.py` | The lines a step takes, several of them in one value too |
| `./execution-flow/execution_flow/ledger.py` | What each test last did, on which content, and the result of the errors put in each file |
| `./execution-flow/execution_flow/side.py` | One workspace, as its side file describes it |
| `./execution-flow/execution_flow/mutation.py`, `./execution-flow/mutation-run.mjs`, `mutation-jest.mjs`, `mutation-node.mjs`, `mutation-stop.mjs`, `mutation-ps.sh` | The errors put in the lines that changed, and which ones no test saw |
| `./execution-flow/execution_flow/request_actions.py`, `merge_actions.py`, `new_request_actions.py` | What the program does alone, and what a result has to prove, in each flow |
| `./execution-flow/execution_flow/tests_of.py` | The tests of the clones of a work |
| `./execution-flow/execution_flow/commit_message.py` | The message of a commit against the format of the workspace, before it runs |
| `./execution-flow/execution_flow/asks.py` | What the words of a work ask for besides the change: tests, and something to publish or deploy, with its proof |
| `./execution-flow/execution_flow/contradictions.py` | The instructions of a request against a rule of the workspace |
| `./execution-flow/execution_flow/next_request.py` | The next request: of the same project, else of its group |
| `./execution-flow/execution_flow/ending.py`, `./execution-flow/boards.json` | The end of a flow: the name of the session, the telemetry and the closing board |
| `./execution-flow/execution_flow/hooks.py` | The hooks of a session |
| `./execution-flow/diff-proof.py` | Proves a change by itself: finds its tests, runs them, says what is left to decide |
| `./execution-flow/tests-config.json` | Where the test of a file of each language is, which files need none, and the lint, the build and the tests of each kind of project |
| `./execution-flow/config.json` | Every list and limit of the program: the commands that count as a test, the ones that only read, what a commit may run, the minutes before asking. No list is written in the code |
| `./execution-flow/sides/` | The side file of each workspace |
| `./execution-flow/flows/request.json`, `merge.json`, `new-request.json` | The flow of each skill |
| `./execution-flow/flows/rules.json` | The rules a request may contradict |
| `./execution-flow/test-execution-flow.sh` | Its tests (`--tmp <dir>`, then the names of the ones to run) |
| `./execution-flow/tests/cases.json` | The tables of cases of the tests |
| `./execution-flow/tests/simulation/` | A throwaway workspace to prove a flow with an agent that has no context (`build.sh --help`), one on the real scripts of the product (`build-workspace.sh --help`), the wrong answers of real sessions replayed on it, which the flow has to correct by itself, with nothing outside (`dead-ends.py --help`), and a simulated terminal, which runs a real session and answers its question box and its permission requests from a JSON (`terminal.py --help`, `answers.json`) |

## On a workspace

`workspace-flow.py` runs the flows on a workspace by one short command, which the workspace names (`scripts/flow.sh`):
its side file (`./sides/product.json`) says where things are and which command opens a clone, and nothing else here
does. The product holds the rest: `workspace/scripts/flow.sh`, the hooks in `workspace/rules/agents/settings.json`, what
a session may run in `workspace/scripts/setup-claude.sh`, and the short skills of `workspace/rules/skills/`, which say
how to follow a flow and hold no step. The hooks (`./execution_flow/hooks.py`) start the flow when the person types the
command, bring the step back after the context was lost, hold the end of the turn at a step not done, and refuse, once
at each step, a file, a commit or a test the step does not authorize. The files of the flow may be read, as the log of a
test, and only its program writes them. They also refuse a `sleep` over 30 seconds, and let the turn end while an agent
or a command works in the background: Claude Code calls the session back when it ends. A hook that fails has no opinion:
it never holds the work.

- `/request`: by its name (with its steps, the review and the record of each one), by a file, or by a text, which gets
  no entry in the index until the merge.
- From its start to its board, `/request` asks the person only what is theirs to decide. A request in progress is resumed,
  and the person is asked only when they want it started over, or when a flow of another session worked on it in the last
  hours (`resume`). A step over its limit of visits goes to the session (`stuck`): another cause, or go on with what is
  left named as not proven. The merge lists that again, and enters nothing without it.
- The person may answer a question with a wait ("I will send the points one at a time"): `wait` leads to `wait-person`,
  where the turn ends, and their next message goes back to the step that asked (`resumed`). In the three flows. Neither
  an answer nor a wait counts as a visit of a step with a limit.
- `/merge`: one work at a time through the gate of the workspace. It has no way outside, and no test runs again: the gate
  asks whether something is left to run on that content.
- `/new-request`: it writes and never runs. What contradicts a rule (`./flows/rules.json`), in the words of the person
  or in the request, is asked: follow the rule, or keep it on purpose, written in the request. `/request` asks the same
  before it opens the clone of a request written before that check. What a step left on record is no instruction.
- A commit runs only by the command of its step, which takes nothing but `git add` and `git commit`, with their hooks,
  and refuses a message out of the format of the workspace before the
  commit exists: once pushed, it stays in the history.
- A test a protection kept from running (a hook, a guard, a permission) is `barred`, never failed: the session names it
  with the line that says so, and the program checks that line in what the test printed. In `/request` the work goes on
  with no proof of it nor of what waits for it, and nobody is asked: the errors put in the code still run, with the tests
  left. At the merge the person decides: with their yes (`allowed`, only for a test shown as barred), the flow itself runs
  that test through the execution record alone, and it counts as any other; nothing enters without it. What waits for it
  (a build, for the install) never started, so nobody asks it to pass, and the person sees its name. A run of the person
  in a terminal counts only by `test <token> "<the test>"`, which records it.
- One call proves a change: `prove <token>`, over `diff-proof.py`, which also runs alone. It finds the tests, runs each
  one not proven on this content yet, keeps the result and answers the step by itself: the session reads only what
  failed, and why.
- Before the tests come the dependencies that are not there or are old (`npm ci`, from the lock), the lint of the files
  that changed and the build of their project. The lint comes back with the tests, in one answer; with no build, no
  test starts. The build of a test that will run always runs, since the test needs what it makes in that clone; one
  that writes a file of the repository runs again on what it wrote. A line of the changelog, or a document, builds
  nothing again (`notBuilt`).
- The kind of a project is known by its manifest, and `tests-config.json` has its commands (`kinds`): `package.json`
  (npm, eslint, prettier, tsc, `ng test`, vitest, jest, the runner of Node), `*.sln` and `*.csproj`, `go.mod`,
  `pyproject.toml`. Only the project knows what it runs them with, its script or container: one line for each tool
  (`tools`, `"node": "bash scripts/node.sh --dir {root}"`), asked once, as a runner is.
- Each step of a request, and a merge, also asks whether the tests are worth something. After they pass, the same call
  puts small errors in the lines of the code that changed (in a request, since the base of its step), one at a time
  (Stryker, in a folder git ignores, never a dependency of the project), and runs the tests of those files. With vitest,
  jest and .NET, each error runs only the tests that reach its line; with the runner of Node, `ng test`, or a test that
  starts the code in another process, nothing tells which ones do, and all the tests of the file run. So do they when
  the runner Stryker has for vitest or jest gives no report, as with a jest test that has an environment of its own, or
  a jest that has `projects`. Either way it stops at the first test that fails, but in jest and Karma (see below). Each
  line of test says how (`tests-config.json`, its `mutation`). `config.json` says who asks for it (`mutation`, `by`),
  never the session. An error no test fails with survived, and the step is not committed, nor the work entered, while one
  has no answer: a better test, proven when the errors are put again, or why it does not matter, which the reviewer
  judges (of the step; of the merge, for a request with no steps) and is never asked again. In a request their time is
  out of the 15 minutes after which the person is asked (`mutation`, `outOfTheTime`): they run last, in the background.
  There is no score to reach: some errors change nothing anyone can see. The gate asks for it too. A tool that breaks,
  or that could not be prepared, holds no work, and is said, at the merge too. The result is kept per file, with its
  tests and the lines that got errors: it holds while they keep their content, for those lines only. So a merge puts
  errors only in the files with no result for every line changed since its base, on all those lines, and never again in
  a file only because another one changed.
- A run that finds no test to run proves nothing: it is a failure, whatever its exit code.
- The test of a file is found in this order: where its language says it is (`tests-config.json`), the ones
  change-control names, the ones that use it or, with none, those of the files that use it, one level only. The project
  adds what leaves the pattern in `custom/tests-config.json`: how one test file of a folder runs (`runners`: the line of
  the nearest folder wins over the command the flows would guess for each test file it holds, of any kind), the tests
  of a rule of a whole folder (`paths`, a line that ends in `/`; a command that is given the files, `{files}`, proves
  each of them, as a browser check of the examples that changed), a language of its own, and what needs no test
  (`none`).
- Every test file the work changed is in the list: a file of code, or of an extension change-control does not know,
  that is named as a test (`files` in `config.json`) and that no test of the list runs, runs by the line of its folder
  or by its project, else its runner is asked (`no_runner`). A folder of tests alone makes no test, and a name that says
  only test (`onlyInFolders`, as `settings/test.py`) needs one. None is a fixture, a file of data (a kind that is no
  code, or `notTests`), what a tool keeps beside a test (`test_a.gd.uid`), nor a file whose language or project says
  that it needs none (`none`, as `*.csproj`).
- A test that puts the name of a file together (`identity-${id}.css`, `styles/*.css`) is found by the parts it writes. A
  changed file of a language that may have a test and needs none (a stylesheet), which no test names, is said in the
  list: a test that only reads what the build makes of it names nothing, and is asked for, or gets a line of the project.
- What the words of the person ask for besides the change is found by the program and named by the session, each one
  with their words: a test, or something to publish or deploy. It is looked for in the step of the request (for its last
  step, also in what is in no step), in the instructions after its name, in a typed text and in what the person types
  while the flow is open (`./execution_flow/asks.py`, the patterns in `./config.json`, `asks`).
- A test asked for joins the list even with no code changed, whole, and runs again after any change of the repository. It
  is a file that is there, or a command that only runs tests: nothing else runs with no permission asked.
- A publication or a deploy asked for, of any kind, comes at the end, from the commit the tests proved, never as a type
  of step. The session runs the command of the project, under the permission of the person as always. Its proof is the
  reading back: a command of the execution record, run after the step began, on that commit, which printed what shows it
  there. Without it the step is never recorded as done: the person tries again, says they saw it there, gives it up in
  their words, or leaves the step open for another day.
- A step closes only when its section says that each criterion it covers is proven; one that is not goes to the person.
- A changed file none of that reaches is `not_tested`, and stops the proof: the one thing about tests the session
  decides. It writes the test, names one that is there (never a command), or says why the file needs none. The answer
  holds for the work at once, enters `custom/tests-config.json` by the merge, and is never asked again.
- A runner is asked once of the session the same way, checked to name one file and never the suite, and to need no
  shell, since it runs with none (`shell` in `config.json`): `$PWD`, `$(id -u)`, `~/` and `&&` are refused with how to
  write them. One that is wrong all the same shows when a test fails: `runner-wrong` at the correction, taken when a
  line of the project made that test, or the flows guessed its command, asks for the command the project runs it with.
  The line given has to change how at least one test that failed runs; the others may have failed for the code, and
  are left. The tests run again by it. A failure that says a module, a package or a program is missing (`hints` in
  `config.json`) is named as possibly of the environment, pointing to `runner-wrong`: it still counts as failed. The
  person may give the command at `ask-person`, as `runner`: it is kept as the line, and the tests run again by it.
- Where a step takes several lines `<x> => <y>` (`proofs`, `runner`, `answers`, `asked`, `delivered`), the same `--set`
  comes once for each line, or one value holds a line each.
- A failure of the flow itself (a file it cannot write) says so, and is never one to correct in the project.
- A step starts, a step ends and a merge brings the base in only over what is committed. A file left loose goes to the
  session, by name: it commits it, or writes it back, at `settle-clone`, and the flow goes on; at the end of a step it
  goes back to the tests, the commit and the review. What is committed so belongs to the step that starts: its tests
  are listed, from the branch the work goes into. A step already started is resumed with its work open.
- The record of a step looks only at the file of the request: what other sessions have open in `custom/` is theirs.
  The commands that move a request leave that folder as it is while something is open in it, so the flow brings it to
  its remote before it reads which step comes next, what is left, and whether a merge may start.
- What change-control finds wrong in a changed file (a dead link, a JSON that cannot be read) goes to the correction
  before any test.
- Who reviews reads the change with `diff <token>`, which only reads: no `git` has to be allowed for that.
- A flow ends with a board that opens with a summary for the person: what was asked, what was done in the session and
  what changes for who uses it. The program gives the commits of the work and what the other flows of the session did,
  so the summary does not depend on the context; a line with nothing to say is left out (`./boards.json`).
- Where no error could be put in the code (a language with no tool here), one agent with no context reads whether the
  tests protect the rules. It is a step of its own: a blocker of it is corrected, or goes to the person, and the review
  never starts over it.
- The next request offered is of the same project, else of its group, `project-groups.json` in the custom layer
  (`{"billing": ["billing-api", "billing-web"]}`), never of another subject.

## Not met yet

- The maintenance has no side file: `/caw-request`, `/caw-merge` and `/caw-new-request` follow the text of the product
  (`procedure.md`, beside each skill) by hand.
- The operation report of the usage log is not written by a flow. Several works enter one after the other, never at the
  same time.
- What a text asks for is found by its words: a test or a publication said with other words than the ones of
  `config.json` is for who reads the request, who adds it at the implementation. That the line read back is the right one
  is judged by nobody, only that a command printed it.
- A request given by its path is not compared with the rules.
- The maintenance has no side file: its command changes with `aiwp-cmds-switch`.
- `/promote`, `/bugfix` and the other skills have no flow.
- `/merge` takes the works one after the other, with no subagent per work; a fix of `qa` or `main` is not its.
- `flow-tests.py` knows only the passes made through it: a test proven before it was in use runs once more. The time of
  a test it never ran counts as zero against the 15 minutes.
- A suite (a script that runs a folder of tests, or that takes the names of its cases) is refused with no name after it,
  but nothing says whether a name given holds every case of what changed.
- A test run with only some of its cases counts as its pass, with those names kept beside it: nothing says yet whether
  they were the right ones.
- The errors are put only in Node and .NET projects, whose tools are in `tests-config.json` (`mutation`); a changed file
  of another language is said, with no error put in it. A change of a test alone puts none: no line of the code changed.
- The result of a file knows only the tests of that file, those the list gives it: an error that only the test of another
  file saw stays seen when that test changes.
- jest, run by Stryker, cannot stop at the first test that fails: each error runs every test that reaches its line. Nor
  can `ng test` with Karma: each error runs every test of the file.
- A test that starts the code in another process is known by its own text and by that of the files it imports by a
  relative path, one level only (`apart`): one that does it further away, or a file that starts itself there and is the
  only one that changed, leaves errors that no test seems to see.
- Test files that run at the same time as the one that fails may end before the stop reaches them.
- Nothing proves that the runner given for a project is right before a test runs by it.
- An asked command or a line of `proofs` that is wrong is only added to, never replaced.
- A pass is held by the files that made the test run and by the test itself. A change in a deeper dependency, two calls
  away, is not seen: change-control does not name it either.
- The tests of a folder that were there before the configuration are in it only when someone writes their line: nothing
  finds them, since they name no file.
- A test found by use is one that imports or names the file: it may not reach the line that changed. At most three run
  for each file, the nearest ones. A test that goes in by a route of the application names no file: it is asked once.
- The hooks read the command line: a file changed by a shell command (`sed -i`, a redirection) outside its step is not
  seen. A contradiction said with other words than the ones of `rules.json` is for who reads the request.
