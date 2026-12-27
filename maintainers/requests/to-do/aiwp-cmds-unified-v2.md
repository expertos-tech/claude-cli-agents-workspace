# Functional request: aiwp-cmds-unified v2, the full state of the unified command and what finishes it

**Session:** rq-terminar-cmds-unificado | rq-paridade-cmds-final

This prompt is a development environment; our only concern is the security of the data.

## How it runs

This request carries the whole state of the request `aiwp-cmds-unified` on 2026-12-27: what was built, every test
that passed, what was validated, what is not committed, the lessons learned and what is left. It replaces nothing of
that request: its objective, business rules BR-1 to BR-12, acceptance criteria AC-1 to AC-11, decisions and
`## Stopped` sections stay the reference (`index show request:aiwp-cmds-unified`). What it adds or changes is written
here.

It runs on the same work branch, `refactor/aiwp-cmds-unified`, in the same clone,
`.work/clones/2026-12-14-aiwp-cmds-unified/claude-cli-agents-workspace`, with no merge before it. A work runs one request,
and only a request already on `origin/developer` can be started. So the steps of this request are run as steps of
`aiwp-cmds-unified`:

- its step1 is the rest of step7 of `aiwp-cmds-unified`, still `doing`;
- its step2 is step8 of `aiwp-cmds-unified`.

Both are resumed by `/caw-request aiwp-cmds-unified` in a new session, which reads this file in full first. The
owner's instructions in the conversation always prevail over this request.

The owner's standing instructions for the work:

- The developer, architect and reviewer agents run `claude-opus-5-5` at effort `xhigh`, recorded with
  `--effort xhigh`; the others (verifier, docs-writer, the rename trigger) keep their default.
- Replies are in pt-BR, keeping the English technical terms (facade, guard, hook, brief).
- Explanations to the owner are plain and direct, with no internal codes they do not know (S-nnn, G-nnn, I-nnn, O-n,
  D-n): say what the thing is.
- The owner wants to come back only for the merge: work with no pause that the owner does not need. Each question goes
  through the question skill.

## 1. Objective

Finish `aiwp-cmds-unified`. The one command `components/scripts/aiwp-cmds/aiwp-cmds.sh`, on the standalone components
and with the profile of each side, must be proven against today's two commands with no repeated test. Then refine it into
small standalone libraries, with no behavior change, and hand `aiwp-cmds-switch` everything it needs.

## Where everything is

- The work clone and branch: as above. `HEAD` is `98cca9ba`, pushed. The base of step7 is `4c4273f5`, and the parity's
  base, today's commands, is `0d740b25` (`developer` on 2026-12-26).
- The plan `aiwp-cmds-unified-inventory`, in pt-BR (`index show plan:aiwp-cmds-unified-inventory`):
  - section 1: the inventory, I-001 to I-1450;
  - section 2: the adversarial check;
  - 3.2: the destination of each row;
  - 3.3: the gaps G-1 to G-125 with their briefs;
  - 3.4: the parity matrix S-001 to S-417;
  - 3.5: the decisions;
  - 3.6: the build order and the risks;
  - the sections "G-123", "G-124" and "G-125" before 3.4.
- The command and its tests: `components/scripts/aiwp-cmds/`. The parity runner is
  `components/scripts/aiwp-cmds/tests/parity.py` with `tests/parity/` (`matrix.json`, `reasons.py`, `translate.py`,
  `newside.py`, `normal.py`). The guides are `components/scripts/docs/guide/`.
- The fixed runner: `.work/clones/2026-12-14-aiwp-cmds-unified/runner/`, started once by the owner in a terminal.
  - Write `runner/request.tmp`, then rename it to `runner/request`, never while a `request` file is pending.
  - Its lines are `base=0d740b25`, `only=S-nnn,S-nnn` (commas) for the parity, and `suites=publication
    workbranch:<Class> workbranch-real:<Class>` (spaces).
  - It writes `<n>.request`, `<n>.log`, then `<n>.done` with `pass X` or `FAIL X`.
  - The parity results go to `tmp/parity-runner-<n>/results/` at the main root (`summary.txt`, `summary.json`,
    `scenarios/`).
  - Runs 1 to 78 are used; the next is 79.
- Working notes, git-ignored, at the main root in `.work/notes/aiwp-cmds-unified/`:
  - `code-reading/`: the code-to-code reading of the 8 commits that changed today's commands after the inventory
    (`commits.txt`, the diffs, `g122-table.md`, `gaps.md`);
  - `switch-items.md`;
  - `list-now.txt`: `parity.py --list` of the working tree;
  - `scenario-status.txt` and `not-passed.txt`: the last result of each run;
  - the backup of the work not committed ("What is not committed").

## 3. Business rules

- BR-1: BR-1 to BR-12 of `aiwp-cmds-unified` hold, AC-9 included: nothing of `workspace/`, `install.sh`, `.claude/` or
  `tests/` changes, but the entry `components/` of `tests/proofs.json`.
- BR-2: Nothing is tested again once it passed. A scenario or a suite that passed stays passed. It runs again only when
  a later change touches code on its path, and then only what that change reaches. There is no whole-matrix run and no
  whole-suite run. This replaces AC-12 of `aiwp-cmds-unified` ("every scenario has a recorded pass with the final
  code"), by the owner's decision of 2026-12-27. The rule of the workspace already said so: what
  `execute-before-commit.sh` names prevails over what a request lists.
- BR-3: Before a failing case is fixed, today's code (A, at `0d740b25`) is read and what it does is written down; then
  the new side (B) is adjusted. A difference passes only with an admission that names a decision. No trial and error on
  outputs alone.
- BR-4: New scenarios are brought in in batches, each runner request at most 15 minutes. A batch's failures are fixed
  together, then only the failed ones run again.
- BR-5: The work is committed as soon as the tests the hard rule names pass, so a stopped agent loses nothing.
- BR-6: The refinement (step2) changes no behavior:
  - every file over 1000 lines and every function over 100 lines becomes small, specialized libraries and functions;
  - each library can be used alone, outside the workspace, by a user building their own flows;
  - it is proven by the scenarios and suites of the code it moved, once.
- BR-7, MANDATORY (the owner, 2026-12-27): no git repository is built for a test. A test that needs git state uses one
  pair of repositories, a local one and a local one acting as its remote, built once: before each case the current sha
  is kept, the case runs on a new branch from it (committing and pushing into the local remote as it needs), and after
  it everything is brought back by git (reset, refs, the case's branches deleted). Only the difference is tested. This
  holds for every test written from now on, for the parity harness and for the suites the fixed runner runs; the
  harness moves to it in step1, before the runs left (the owner's decision below), on the design
  `.work/notes/aiwp-cmds-unified/harness-repo-pair-design.md`.

## 4. Acceptance criteria

- AC-1: Given the matrix, when step1 ends, then every run it lists has a recorded pass of the runner at base
  `0d740b25`, on code that no later change on its path touched. A scenario left out has its reason written.
- AC-2: Given the work stopped on 2026-12-27 ("What is not committed"), when step1 starts, then it is either committed after its
  tests pass or discarded with its reason, never left uncommitted.
- AC-3: Given `aiwp-cmds-switch`, when step1 ends, then it holds every item of "For aiwp-cmds-switch".
- AC-4: Given `components/scripts/`, when step2 ends, then no file is over 1000 lines and no function is over 100
  lines, or each one left has its reason. Each new library has a README section or a guide page that says how to use
  it alone.
- AC-5: Given the range of the request, when it is read, then AC-9 and AC-11 of `aiwp-cmds-unified` hold.

## What was done, step by step

The `## Stopped` sections of `aiwp-cmds-unified` hold steps 1 to 6 in full. Their main facts:

- step1, the inventory:
  - 1450 rows (225 equal, 541 differ, 457 product only, 227 maintenance only);
  - 152 findings of the adversarial check;
  - reviewed, approved.
- step2, the migration plan:
  - the destination of every row;
  - gaps G-1 to G-45 with their briefs;
  - the parity matrix S-001 to S-397;
  - the owner's answers O-1 to O-6;
  - reviewed, approved.
- step3, the gaps G-1 to G-46, built by agents with no context in `components/scripts/` (`4d35812c..d88014c7`).
  - Suites: publication 1150, workbranch 373, index 126, flow 135, flow-verdict 104, change-control 85, shell-line 71,
    run-record 57, session-env 51.
  - The review rejected the step for 4 BLOCKERs, which were fixed; two return reviews followed, the last approved.
- step4, the command on the components and both profiles (`a2d394f8..964608c6`):
  - the gaps G-47 and G-53 to G-106 but G-82;
  - the parity runner with 226 scenarios.
  - Runner runs 4 to 6: 248 of 264 parity runs, then every one left fixed. The flow suite passed 138 of 138, workbranch
    85 of 88 classes, then the rest.
- step5, the flow's publications (`4653240651be..0eed0c2c`):
  - promote qa and main in three calls;
  - the pull-request route;
  - bugfix plan, publish, down, analyze, migration and regularize;
  - the adoption of qa;
  - the gaps G-48 to G-52, G-82 and G-107 to G-119;
  - the branch `feat/publication-push-fallback` merged.
  - The publication suite passed whole, 1867 (run 31), and the parity runs 33 to 36. The review's BLOCKER was fixed.
- step6, no company-terms validation (`077c762f..f8ad1c79`):
  - AC-8 proven by `test_what_leaves_has_no_terms_scan_and_keeps_the_secret_scan` with both profiles;
  - runner runs 38 and 39: 48 passed;
  - reviewed, approved.
- step7, the rest of the inventory (base `4c4273f5`), the commits on the branch:
  - `729a4fa9` the start of the step.
  - `b1709c18`: every place of the side scripts comes from the profile.
  - `d69c069d` (G-120): session-env answers whether a session runs and gives its id.
  - `55e637de` (BR-11): the command takes the session from session-env.
  - `71e47f86`: the parity's base moved to today's `developer`, `0d740b25`.
  - `bdd40ec8` and `e8e3e29c` (G-121): workbranch moves the index in a work branch, and the command uses it.
  - `30cfda53`: the plan of G-122, the adoption's way down and S-280 to S-282 at the base.
  - `f1428834` (G-122): workbranch keeps today's behavior on the index moves. Runner run 58: 88 of 88 classes.
  - `04f70027`: the parity on workbranch after G-122.
    - `index_bridge.merged_path` and `entries_in`;
    - the stand-in scanner reads a repository inside the data root;
    - the reason kind "only in a commit not pushed";
    - the admission "a request file scanned once where today scans it twice";
    - the new S-417;
    - the guide's count.
  - `bece4d7e`: the plan's sections G-123 to G-125, from the code-to-code reading of the 8 commits that changed today's
    commands (`a2d394f8..0d740b25`). The architect's reading found 44 rows (10 gaps, 15 wordings, 2 small, 17 with no
    change).
  - `fbff2c83` (G-123): workbranch matches today's index moves read from the code. The new helpers:
    - `transition.view_copy`;
    - `requests.in_progress_refusal`, `merged_by_work`, `work_place` and `work_line`;
    - `inbranch.resolve_items` and `resolved_lines`;
    - `run.merge_message`, `merge_label` and `resolved`;
    - `run_merge(resolve=...)`, `take_checkout`, `written_in_to_do`, `add_by_hand(body=)`;
    - `leave.scan_source` and `draft_scanned`.
  - `98cca9ba` (G-124, G-125): the direct promotion of the data root's repositories from `developer` straight to `main`
    in one call, as today (`aiwp-cmds/lib/direct.py`). The adoption of qa records a pending way down as a published
    fix with no path (`aiwp-cmds/lib/fix_record.py`), which `bugfix down` takes down. Publication reads again a branch
    an adoption created and refuses one someone moved meanwhile.

## What is not committed

On 2026-12-27 the round of the parity agent was stopped after runner run 78. It left 11 changed files and 2 new ones
in the clone, not committed:

- `aiwp-cmds/aiwp-migration.sh`;
- `aiwp-cmds/lib/release.py`;
- `tests/parity/matrix.json`, `newside.py`, `normal.py`, `reasons.py` and `translate.py`;
- `tests/test-side-scripts.sh`, `tests/test_command.py` and `tests/test_parity.py`;
- `docs/guide/aiwp-cmds.md`;
- new: `tests/scenarios/product-flow.sh` and `tests/scenarios/maintenance-flow.sh`.

Its runner runs 70 to 78 ran on that code. `product-flow.sh` and `matrix.json` changed after run 78, so that last edit
is untested. Backup, at the main root:

- `.work/notes/aiwp-cmds-unified/aiwp-cmds-unified-step7-uncommitted-2026-12-27.patch`;
- `.work/notes/aiwp-cmds-unified/aiwp-cmds-unified-step7-untracked-2026-12-27.tar`.

## Tests passed and what is validated

Every count below is a recorded run, through `bash tests/caw-work.sh run` in the session or through the fixed runner.

- At `98cca9ba`, in the session:
  - `test_command.py`: 96 OK;
  - `test_parity.py`: 95 OK;
  - `test-side-scripts.sh`: 21, none failed;
  - `parity.py --list`: 380 runs, 77 left out (step7 59, calls no command 18);
  - the lint of the changed files (Python, Markdown, shell): pass.
- The publication suite whole at `98cca9ba`: 1872 passed, 0 failed (run 69).
- workbranch on `fbff2c83`'s code: run 64, 108 suites (with the stand-ins and with the real components), 870 tests, all
  passed. Runs 65 and 66 passed the classes changed after it.
- The parity at base `0d740b25`, runs 40 to 78. Each run's parity result as `summary.txt` printed it:

  | Run | Result | Run | Result | Run | Result |
  | --- | --- | --- | --- | --- | --- |
  | 40 | 48 passed, 8 failed | 52 | 52 passed, 15 failed | 72 | 6 passed, 6 failed, 1 old failed |
  | 41 | 49 passed, 7 failed | 59 | 12 passed, 5 failed | 73 | 7 passed, 13 failed, 2 old failed |
  | 42 | 41 passed, 13 failed, 2 not run | 60 | 16 passed, 2 failed | 74 | 19 passed, 7 failed, 2 old failed |
  | 43 | 56 passed | 67 | 11 passed, 4 failed | 75 | 16 passed, 10 failed, 1 old failed |
  | 44 | 44 passed, 10 failed, 2 old failed | 68 | 11 passed, 1 failed | 76 | 14 passed, 11 failed, 2 old failed |
  | 45 | 42 passed, 14 old failed | 69 | 3 passed | 77 | 14 passed, 5 failed, 1 old failed |
  | 46 | 26 passed, 6 old failed | 70 | 36 passed, 3 failed | 78 | 5 passed, 2 failed, 1 old failed |
  | 51 | 28 passed, 38 failed, 1 old failed | 71 | 18 passed, 1 failed | | |

  "Old failed" means today's command failed the scenario at the base. The workbranch runs were 47 to 50, 54 to 58 and
  61 to 66, each class with its result in `runner/<n>.done`.
- The matrix as the working tree holds it (`parity.py --list`): 452 runs, 34 left out (25 call no command, 9 step7).
  - Of the 452, 442 have a recorded pass at base `0d740b25`, each on the code of its run.
  - 10 have none:
    - S-121.P and S-123.M, "not run" in run 42: they need `--real-docker`, and passed with a real Docker in step4;
    - S-285.M and S-294.M (run 44) and S-393.P (run 78): "old failed";
    - S-343.P (run 71), S-353.P (run 74), S-375.M (run 76) and S-384.P and S-384.M (run 78): failed.
- The 9 left out for step7: S-175, S-237, S-370, S-388, S-389, S-390, S-391, S-399 and S-400. S-175 has no test of it
  at the base: its case no longer exists in today's commands.

## Lessons learned

1. Compare code to code before comparing outputs. Comparing only results made each round fix the first difference and
   uncover the next. Reading A first and writing what it does made each fix right the first time (G-122, G-123,
   G-124, G-125).
2. The inventory was read at `a2d394f8`, and 8 commits changed today's commands afterwards (`index-moves-in-branch`).
   Part of what G-121 built followed the old behavior and had to be redone (G-122, G-123). Whenever `step start`
   brings a new `developer`, read the difference of today's commands first.
3. Never test again what passed. The request asked for a whole-matrix run at the end (AC-12). That repeats 400 runs
   that already passed, and the workspace's rule already forbade it. A request's line never widens what
   `execute-before-commit.sh` names.
4. One example of the waste: the publication suite, about 6 minutes, ran twice at the same time on the same code, once
   in the session and once in the runner.
5. Build git state once and bring it back by git: two repositories, a local one and a local remote, reset between
   cases (the owner's rule since 2026-12-07 and 2026-12-14). The parity harness builds repositories per scenario: it
   changes in step2.
6. Effort: G-121 at effort `high` failed many classes, and at `xhigh` it passed in three runs. Development, architect
   and review agents run at `xhigh`.
7. Agents in one clone run one at a time: no file may change while a recorded test or a runner run is going. Plan the
   order, and give each agent a whole batch instead of many small rounds.
8. A claim in a plan is checked against the code before it is written. "The adoption's way down already runs" was
   false: `fix_paths` refused a work with no path. It became G-125.
9. The session's git facade refuses throwaway repositories. Tests that create them go through the fixed runner in the
   owner's terminal. Never work around the facade.
10. Commit as soon as the tests pass. The stopped round left 13 files not committed, part of them untested.
11. A session that runs for days loses its context. Write the whole state into a file (this one) and go on in a new
    session.
12. Keep files and functions small and specialized. At the end of step7:
    - 1327 Python functions in `components/scripts/`: 70 over 50 lines, 10 over 100, and 1 over 200
      (`transition.commit`, 214);
    - files over 1000 lines: `publication.py` 5243, `workbranch.py` about 4600, `aiwp-cmds/lib/release.py` 2625,
      `change-control.py` 1762, `transition.py` 1425, `shell-line.py` 1333, `flow-verdict.py` 1158, `requests.py`
      1027, and the test suite `test-publication.sh` 4504.

## For aiwp-cmds-switch

Written into the request `aiwp-cmds-switch` in step1 (BR-10 of `aiwp-cmds-unified`):

- The facade and the guard recognize `aiwp-cmds.sh` and `publication.py`, with `--profile` before `run`.
- The product's flow guard gives the new command the place of `aiwp-flow.sh` (D-12).
- The Stop hook's path goes through `CLAUDE_PROJECT_DIR`.
- `caw_common.py` finds `guard-bash` by its own folder.
- `AIWP_WORKSPACE` and `CAW_TEST_INSTALL` become profile values.
- Each side's components folder holds `session-env/`.
- G-50's risk: a protected `qa` and `developer` both merged by a squash end in a refusal.
- The product suites stub the secret scan as `validate.sh --only secrets`. The new command scans through the profile's
  `secret_scan`.
- `test_open_new_request_is_born_in_doing` must pass at the switch.
- `open --request` at the maintenance root fetches origin, so the root's tracking refs move.
- The product's `index.py` keeps accepting `reached --workspace`.
- The help and examples of `tests/caw-work.sh`, and the `CAW_TEST_HOOK_*` seams, go with the switch's wrapper.
- These stay the side's until the switch:
  - the hook check `index_transition_check` for "add" titles;
  - the merge driver that `setup-claude.sh` configures in the data root;
  - `docker-fix.sh` sourcing `index_move_*`.
- The clone hooks around the first commit of a work branch belong to the hooks and the facade: a start or a birth made
  before the first push, then the push of `open`.
- The maintenance profile's usage examples (`start add-export --branch feat/add-export`) describe a command the
  maintenance refuses. They are fixed in `profiles/maintenance.json` with the switch's usage text.
- Pending adoption records made by today's command hold only the TSV line of `fix-<target>_adoption.log`. The new side
  reads `bugfix-<work>.json` and the pushed step of `bugfix-<work>.log`. Migrate them at the switch, or teach the record
  reader the TSV line.
- A direct promotion of today stopped halfway leaves a TSV `promote-main.log`, which the new side's resume does not
  read: it reads the publication's JSON log. Finish it before the switch, or migrate it.
- The parity's passthrough of a call naming the data root's repositories as one call (`translate.py`) is parity-only.
  It goes away with the switch's matrix.
- Taking down an adoption record in the maintenance layout has no parity scenario, since today's maintenance has no
  qa. The switch proves it once the maintenance gets a qa.

## 7. Out of scope

- What `aiwp-cmds-unified` leaves out ("Out of scope" there).
- The switch of both sides to the new command: `aiwp-cmds-switch`.

## Depends on

- aiwp-cmds-unified: this request is its continuation. It runs as its step7 (the rest) and step8, on its branch.

## 11. Steps and effort

### step1: the parity finished, with nothing tested twice

Why: the rest of step7 of `aiwp-cmds-unified`, run as that step. Covers: BR-1 to BR-5, AC-1 to AC-3, AC-5.

1. The work of "What is not committed", file by file:
   - read its diff against `98cca9ba`;
   - run the hard rule and the tests it names (the session tests, the lint, and the scenarios whose code changed after
     run 78);
   - commit what passes; discard what does not belong, with its reason.
2. The 10 runs with no pass ("Tests passed and what is validated"):
   - S-343.P, S-353.P, S-375.M, S-384.P and S-384.M: read A first, then fix B or admit with a decision;
   - S-285.M, S-294.M and S-393.P, where today's command failed: decide with the matrix's reason;
   - S-121.P and S-123.M: they are proven with a real Docker; state it.
3. The left-outs: S-175 stays out with its reason. S-237, S-370, S-388 to S-391, S-399 and S-400 come in, read A
   first, in as few runner requests as fit in 15 minutes each.
4. Update the guide's counts (`docs/guide/aiwp-cmds.md`) and the plan's 3.4 rows, in pt-BR, only where they change.
5. Search `components/scripts/aiwp-cmds/` for AC-11 of `aiwp-cmds-unified`.
6. Write "For aiwp-cmds-switch" into `aiwp-cmds-switch`.
7. The step's review on `step range` (reviewer, `xhigh`, no conclusion in the brief).
8. Write the `## Stopped — step7 — <date>` section of `aiwp-cmds-unified`, naming this request, then `step done`.

### step2: the refinement into small standalone libraries

Why: step8 of `aiwp-cmds-unified`, the owner's design principles. Covers: BR-6, BR-7, AC-4, AC-5.

1. The harness already moved in step1 (BR-7); each move below keeps to it.
2. The files over 1000 lines and the functions over 100 lines of "Lessons learned", item 12, become small, specialized libraries, each
   usable alone and documented for that use. Each move runs, once, the scenarios and tests of the code it moved.
3. Close it as step8 of `aiwp-cmds-unified`: its review on `step range`, its `## Stopped` section, `step done`.

## Decisions

- The continuation runs on the same branch, as steps of `aiwp-cmds-unified`. The owner's decision of 2026-12-27:
  "v2 as steps of the same request".
- AC-12 of `aiwp-cmds-unified` is replaced by BR-2. The owner's decision of 2026-12-27: "NÃO PRECISA TESTAR O QUE JÁ
  FOI TESTADO E VALIDADO".
- The harness of the parity and of the runner's suites moves to the repository pair in step1, before the runs left,
  not in step2: the owner's decision of 2026-12-27, "derruba o script atual, atualiza ele e eu executo de novo para
  funcionar do jeito certo". Every scenario runs once on the new harness, the owner's one full run; after it, only
  what a change reaches.

## Assumed decisions

- Open: the size of this request. Decided: no ceiling. Reason: the owner asked for everything in full, with no summary.
- Open: whether the refinement belongs here. Decided: step2. Reason: the owner named it as the stage after step7, and
  this request holds what finishes the work.
- Open: what happens to this request at the end. Decided: dropped with `aiwp-cmds-unified` as its substitute. Reason: a
  work runs one request, and its content is delivered as that request's steps.

## At the end

At the end of step2, before the merge, drop this request with the reason "delivered within aiwp-cmds-unified, as its
step7 and step8", with `aiwp-cmds-unified` as its substitute.
