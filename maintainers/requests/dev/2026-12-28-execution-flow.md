# execution-flow: the program that says what a skill does next, and what it must not do

**Session:** rq-criar-execution-flow | rq-execution-flow

This prompt is a development environment; our only concern is the security of the data.

**What:** a Python program in `components/scripts/execution-flow/` that keeps the flow of each skill as JSON (its entries, its steps, what it must not do, when it may end) and tells the AI the next step from the real state of the work; built step by step with the owner, `/request` first, for the product and the maintenance alike. The owner ordered it wired into the product on 2026-12-29.
**Where:** `components/scripts/execution-flow/`
**Done when:** the owner validated each part, each script proven by agents with no context in a simulated real scenario.
**Effort:** medium

**Decided with the owner:**

- A JSON base of the flows comes first, one file per skill, starting with `/request`; it says also what the skill must not do.
- `/request` with free text always runs it; it is only an analysis when the text clearly asks for that, and the AI records the sentence that says so.
- Free text stays free: a draft in `.work/requests/`, no request in the index, no rules, criteria or steps written before the work. The merge records it straight in `dev`, already concluded, with what was done.
- `/new-request` never starts, runs or implements a request.
- The instructions of a request never contradict the rules of the workspace; one that does on purpose is asked to the person.
- The next request offered stays within the group of projects being worked on.
- A test that passed on content that did not change is not run again.
- Each step has a token, and a script runs only when the current step authorizes it. That is a rule of the workspace: it lives in a facade over the standalone scripts, which do not change for it.
- A flow never holds the work: the session asks for a release, the person answers `y` or `n` in a terminal, and the session can never give it to itself.
- The release is for the development only. The merge never uses it: it starts a flow of its own, locked, with its own tokens, whatever was released before (the release of everything for 24 hours included).
- The work is built over the branch `refactor/aiwp-cmds-switch`, merged here, since much of it is what the workspace will use. It enters `developer` after that one.
- The list of tests is closed and comes from a facade over `change-control`, which does not change: what passed on the same content never runs again, and the test of who calls what changed runs, one level only.
- No list is written in the code: the commands, the patterns, the limits and the tables of cases of the tests are JSON files.
- A sleep over 30 seconds is refused, and the turn may end while an agent works in the background.
- A test a protection kept from running is barred, never failed: the person decides. The merge enters nothing without its proof.
- What the settings allow is a closed list, each command by its name (`workspace/scripts/setup-claude.sh`), which the owner reads before it enters the product. The commit of a step runs only `git add` and `git commit`.

**Proven on a real request (2026-12-29):** a component of an Angular library, one step, on a disconnected copy of a real workspace, from `/request` to the end of `/merge`: 12 minutes of session, 4 test files, each run once, none again at the merge. Not proven there: a request of several steps on that project, the question box, a barred test, the reviewer reading the change by the flow, and the hooks beside the ones of the product.

- The test of a changed file is found by the pattern of its language; what leaves it is a line of the project (`custom/tests-config.json`): how a test runs, the tests of a whole folder, what needs none. A program runs them all in one call; the session decides only for the files no test reaches, and its answer is kept by the merge.

**Proven on a second real request (2026-12-29), the same copy:** the tests of a folder entered the list, one call ran 6 tests in 23 seconds, the one that failed ran alone after its correction, and 2 files came to the session, which named their test; a finding of the review led to a correction and to 4 tests, the ones it touched. The merge kept what was learned.

**Measured on 48 past commits of 4 projects:** files that no test reaches: 36 of 480 in three of them; 269 of 739 in a library of components, more than half of them examples of its catalog, which one line of the project leaves out.

**Decided on 2026-12-29:**

- The lint is in the proof, and what it says comes back to the session with the tests, in one answer.
- The build of the project always runs before its tests; with no build, no test starts. The program knows the build by the kind of the project; the project says only what it runs its tools with.
- Everything is tested, the examples of a catalog too: a line of the project gives a command the files that changed.
- Every closing board opens with a summary for the person, in plain words, of what was done in the session; the technical
  lines come after it, and one with nothing to say is left out.
- The next request offered is of the same application, else of the same group.
- What a test is worth is measured by altering the code (mutation), not by its coverage. It enters at `/merge`, in the same call as the tests, never by the session's choice (the owner's decision): the script gets who calls, puts the errors only in the lines that changed, and each error no test saw needs a better test or a why the reviewer judges. No score is asked.

**Proven on real projects altered on purpose (2026-12-29), on disconnected copies:** an API in C#, 7 cases, and an Angular library, 8 cases: a right change, a test altered to fail, code altered under a right test, code and test that do not compile, a broken format, an example that breaks only when it opens. Each one gave the answer expected, with the line that says why. A whole proof took 7 to 47 seconds.

**Cost of the mutation, one round with only the tests of the files:**

| Project | What was altered | Errors tried | Time | Caught |
| --- | --- | --- | --- | --- |
| API in TypeScript | one file | 107 | 10 s | 92% |
| API in TypeScript | 21 lines of it | 25 | 7 s | 92% |
| API in C# | one file | 19 | 75 s | 89% |
| API in C# | four files | 202 | 104 s | 71% |

The same TypeScript test with every check taken out still passed, 62 tests with 100% of coverage, and caught 27%. In C#, a rule whose list of reserved words the test reads from the code itself lost 14 of its words with no test failing.

**In the flow (`/merge`, whole proof with lint, build and tests):** an API in TypeScript 32 s, 7 errors, 1 survived; a
library of components 83 s, 8 errors, 2 survived; an API in .NET 104 s, 9 errors, 6 survived. The survivors of the
first two change nothing, and were put there on purpose; those of the third are reserved words no test names.

**Wired into the product (2026-12-29), with the switch of `developer` already in the branch:** `workspace/scripts/flow.sh`, the hooks, the permissions and the three short skills; the long text of each is `procedure.md`, beside it, which the maintenance follows until it has a side file.

**Proven with every hook of the product on, in a throwaway workspace set up by the product itself:** a real session ran a request of the index from `/request` to the end of `/merge` in 8 minutes, with no call of the flow released. What it showed was corrected: a repository named with the folder of the projects in front, a test tried by hand, a review that read the change with `git`. A second one, from a typed text to the end of `/merge`, in 6 minutes, showed one more: a blocker of the agent that reads the tests went to the reviewer as evidence and was approved over. That reading is now a step of its own, which a blocker cannot leave but by a correction or the person.

## Execution — 2026-12-29

- **Built:** the component `components/scripts/execution-flow/`: the state machine of a flow with a token per step, the
  flows of `/request`, `/merge` and `/new-request` as JSON, the facade that runs only what a step authorizes, the list
  of tests of a change and its proof (lint, build, tests, never again what passed on the same content), the mutation at
  the merge, the release by the person in a terminal, the hooks, the closing board with a summary and the next request
  of the same group, the check of a new request against the rules; its tests, its simulation of a real session and its
  guide (`components/scripts/docs/guide/execution-flow.md`).
- **Wired into the product:** `workspace/scripts/flow.sh`, the hooks and permissions of `rules/agents/settings.json`
  and `setup-claude.sh`, the manifest, the three short skills with their `procedure.md`, and the rules that named the
  old order (AGENTS.md, git, review, models, index, request-writing, operation-end, quality of the qa); the
  maintenance's layers `/caw-request`, `/caw-merge`, `/caw-new-request` and `/caw-promote` point at the procedures.
- **Commits:** the branch `feat/execution-flow`, from `chore(requests): add 2026-12-28-execution-flow` to
  `docs(changelog): unreleased entries`, with the merges of `refactor/aiwp-cmds-switch` and `developer` (each with no
  conflict left).
- **Decisions while running:** every decision above, taken with the owner in the conversation; the reading of the
  tests by the qa became a step of its own of `/merge` after a real session approved over its blocker; a review reads
  the change only by the command of its step; `flow.sh` by its whole path is refused with the short form.
- **Criteria:** each part validated with the owner in the conversation, proven; each script proven by agents with no
  context in a simulated real scenario: proven by the real sessions above (three in a throwaway workspace with every
  hook of the product, two on copies of a real workspace). Not proven: a request of several steps in the flow, a
  barred test run by the person, the refusal of a sleep in a real session, `/new-request` with every hook on, the
  blocker of the qa stopped in a real session (proven by its unit test only).
- **Tests of the merge** (`execute-before-commit.sh` with the base `origin/developer`), recorded at level 3: the
  component's `test_machine`, `test_release` and `test_workspace` passed; `test_flow_command.py` 4 passed; the five
  tests of `test-setup-claude.sh` that read the allow rules passed; `test_settings_static` of `test-guard-bash.sh`
  passed (6 checks); `test-caw-layers.sh` 44 passed. `test_tests` of the component passed (36) but not recorded: inside
  the workspace the git facade refuses the commit its test repository makes on `developer`, so it ran in a folder
  outside it.
- **Validations:** `bash scripts/check.sh --validations --base origin/developer --i18n-pending` passed on `821505a1`;
  phase 1 of this merge runs on the commit after this block.
- **Found by the qa of the merge, and corrected:** a blocker, `flow.sh` passed on the internal commands of the program
  (`_actions`, `_test`, `_prove`, `_copy`), which ask for no token: `flow.sh` and the hook refuse them now. What is
  chained after a call of the flow in the same line is judged too. New tests: what each real flow never does, the
  contradictions in the three places that read a request, a typed text with no entry in the index until the merge, the
  hooks and the denied commands of the settings, one level only of callers. Run again after it: `test_workspace` 35,
  `test_machine` 13, `test_flow_command.py` 6 and the changed test of `test_tests`, all passed, not recorded.
- **Found by the review of the merge, and corrected:** two blockers. A request given by a file (`/request <path>`, or
  `.work/request.md`) never met the check against the rules: it goes through `check-file` now, and the person is asked.
  `models.md` had lost the exception a merge of several works done by hand needs: it is back. Smaller: the hook knows
  the programs behind `flow.sh` only as commands, never as files read; the list of calls a token judges is in the JSON;
  the boards of `git.md` and `process.md` have no `none`; the changelog says how several works enter. Run again:
  `test_workspace` 35 and `test_machine` 13, passed, not recorded. The return review approved the three corrections and
  found no regression; its one small fix, two rules that still asked for a `none` line, is in.
- **Warnings:** none in the stages.
- **Left:** the maintenance's own side file of the flows; the other skills (`/promote`, `/bugfix`); the groups of
  projects of each workspace; scaffolds; mutation for more languages; the points not proven above.
