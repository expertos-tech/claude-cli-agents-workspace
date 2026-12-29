# Functional request: the product and the maintenance on the unified aiwp-cmds.sh

**Session:** rq-aiwp-switch | rq-switch-commands

This prompt is a development environment; our only concern is the security of the data.

The unified command is finished (`aiwp-cmds-unified`). Running this request is the owner's authorization to use
`components/scripts/`; its design decisions are D-13 to D-16 of the plan `aiwp-cmds-unified-inventory`, section 4.

## 1. Objective

Put the product and the maintenance on the one command built in `components/scripts/aiwp-cmds/` by `aiwp-cmds-unified`,
each with its profile, so a fix made once reaches both sides, and take out of both the logic the components now hold,
with nothing either side does lost. The product goes first and is validated; the maintenance then adds only what
differs from the product.

## 3. Business rules

- BR-1: The product's command `aiwp-cmds.sh` and the maintenance's command run the unified command with their own
  profile. No copy of the logic of a component stays in `workspace/` or `tests/`.
- BR-2: Nothing that worked is lost: before a call is switched, every parity scenario of `aiwp-cmds-unified` has, for
  both sides, a recorded pass still valid (BR-15), which is no new run of the matrix. `tests/caw-work.sh`, `tests/lib/flow.sh` and the parts of `workspace/scripts/` replaced are deleted only
  when the owner asks, after that.
- BR-3: A work opened by the old commands and still open at the switch is resumed by the new command with nothing lost.
- BR-4: The company-terms validation leaves both sides entirely, with no replacement scan: the product's `custom-terms`
  check of the gate, `custom/core-terms.txt` and `AIWP_TERMS_FILE`, the removal of terms by `/bug-report` (secrets are
  still removed); the maintenance's scan of what leaves a work clone at push, `push --accept-terms` and its accepted
  list, `repo-terms` of `tests/check.sh` and the list it passes to the product gate, `tests/lib/terms.sh`.
- BR-5: In its place, one rule of the product (`workspace/rules/security.md`) says what that validation checked, that
  nothing going to a public repository or into a report holds a company, customer or project name, and that the
  session checks it by reading that text before the commit, the push or the report, with no script; a name found stays
  case 1 of a warning, asked once. The maintenance's layer refers to it, with no copy.
- BR-6: The copies inside the maintenance go: the test of the main root of a work clone (six times), the read of the
  language (three), the clone's name (six) and the opening of a clone (two), each replaced by the component or by one
  shared function; the session environment (`tests/caw-guard.py` with its own copy of it) on `session-env`, the flow
  verdict (`tests/caw-guard.py` repeating the body of `flow_verdict`) on `flow-verdict`, and every other script of
  either side that infers a location, each side in its own step.
- BR-7: Every rule, skill, agent, hook, document and setting of both sides that names a command, script or check this
  request replaces or removes says what holds after it, in the same step; the renamed commands among them (`bugfix
  down`, `bugfix migration`, `promote` in three calls: decisions O-4 and O-5 of the plan
  `aiwp-cmds-unified-inventory`).
- BR-8: What reads the record of a work branch reads `branch.<name>.*`: the product's `aiwp-gate.sh`, which reads
  `aiwp.source`, `aiwp.base`, `aiwp.branch` and `aiwp.fix` and refuses a path without them ("not a clone made by
  aiwp-cmds.sh open"), and every other script and hook of either side that reads an `aiwp.*` or `caw.*` key. Until then
  a work opened by the new command cannot pass the gate.
- BR-9: The components are ready to be used inside this repository: `change-control.py`, given a folder that is not
  the top of its git work tree, refuses it with a usage error naming the path; every test runner of the components
  takes the folder it writes its throwaway repositories in as an input, with no fallback, and none writes inside
  `components/scripts/`; the comments, help texts and documents that still say "the product" or `./tmp/` of the folder
  follow the code.
- BR-10: Before any call is switched, the unified command does what today's commands do now: the changes made to them
  after the parity base `0d740b25` (the request `pocs-tools-type-repos`: POCs and tools in one repository per type,
  the promotion of a type repository tagging each changed item, the import and the update bringing items into the
  repository of their type) are read code to code and brought into the unified command; at the new base the parity
  runs only the new scenarios and those that read a file changed since `0d740b25` (BR-15).
- BR-11: An installation of the product receives the components as a copy, in a folder of its scripts
  (`scripts/components/`), read-only like the rest of its core, copied and updated by the installer and `aiwp update`
  by an inclusion list and recorded in the manifest; nothing else of the repository's root reaches an installation.
  The maintenance uses the original folder, `components/scripts/`. In the same step, `.claude/rules/product.md` and
  every rule, document and script saying that only `workspace/` reaches an installation say what holds after it, and
  the mandatory core lists the components the product's command calls.
- BR-12: One environment variable, `AIWP_COMPONENTS`, holds the path of the folder of the components: the
  installation's settings set it to its copy, the maintenance to `components/scripts/` of its root. Each side's
  command reads it and gives it to its profile; no component reads it. Unset, or naming a folder with no components,
  the command refuses and names the variable.
- BR-13: The components write in use only where the profile gives (`.work/`, `logs/`, `tmp/` of the installation);
  no folder inside `scripts/` becomes writable. A component that needs a folder of its own gets one under `.work/`,
  given by the profile.
- BR-14: The maintenance runs the product's code: where it behaves the same it calls the product's command with its
  profile, and where it differs a `caw-<name>` script beside its others imports the product's common flow and
  implements only the difference. With the same input both sides give the same result and output, but for what that
  difference changes.
- BR-15: The rule of the tests, the owner's decision of 2026-12-28, which prevails over any line of this request, of
  the plan or of a brief:
  1. The main rule, above every other one: **a script already tested and not changed since is not tested again.**
     What is proven already: every component of `components/scripts/` (`workbranch`, `publication`, `index`, `flow`,
     `flow-verdict`, `change-control`, `shell-line`, `run-record`, `session-env`, `repo-marks` and `aiwp-cmds`), which
     passed at the merge of `aiwp-cmds-unified` and whose suites step1 of this request ran again; and the parity
     scenarios with a recorded pass, a pass kept ("kept") counting as a proof. In practice:
     1. A script with no change since its last pass: no test. Never run one "to make sure", "to confirm on the final
        code", or because a step, the merge or a review closes.
     2. Using a script is no reason to test it. When the product or the maintenance starts calling a component, only
        the new call is tested: the profile, the path, the arguments and the result that comes back. The component
        itself is proven.
     3. A changed script: only the tests of the changed function or module run, by name. The rest of its suite still
        holds.
     4. The callers of a changed script: only those that use the function that changed, not every one that calls the
        file.
     5. A change of text, comment, help or document only: the lint of the file, and the test that checks that text
        where there is one.
     6. The reviewer and the qa read the recorded pass; they do not run it again.
  2. Before each round:
     1. Two lists for the owner: RUNS, each test or scenario by name, the file that changed, the commit of the change
        (or "not committed") and the estimated time; DOES NOT RUN, the scripts already proven and the commit of their
        last pass.
     2. A test whose change cannot be named does not run.
     3. A round estimated at more than 15 minutes: stop and ask the owner first, with the two lists.
     4. Never the whole matrix (`only=all`) or a whole suite, even when the request, a step, the plan or a brief asks
        for it.
  3. During a fix:
     1. Only what failed runs. The tests of the callers of the changed function run once, at the end of the fix,
        before the commit, never at each attempt.
     2. A parity scenario that failed: first read the code of today's command and write what it does; only then adjust
        the new one. No trial and error comparing only the output.
     3. The same scenario failed twice: stop running it and read the code again.
     4. No git repository per test: one local repository and its local remote, brought back by git.
  4. The move of the parity's base (from `0d740b25` to the new one): only the new scenarios and those that read files
     changed between the two bases run. A harness that invalidates more than that: the owner is told how many and why
     before they run.
  5. Subagents:
     1. Every brief of a subagent that tests carries this rule as text and the exact list of what to run; never "the
        existing suites pass" or anything like it.
     2. A subagent stopped more than 10 minutes on the same command is checked; a permission prompt is told to the
        owner at once.

## 4. Acceptance criteria

- AC-1: Given each side's command after the switch, when the scenarios whose files the switch changed run with it, then
  each gives the result recorded by `aiwp-cmds-unified`; every other scenario keeps its recorded pass.
- AC-2: Given a work opened by the old command of either side, when the new one resumes it, then its record, its
  request and its commits are the same.
- AC-3: Given a work branch of either side, when a commit is pushed and the gate and the validations run, then no
  company-terms scan runs and no line about it prints, and `/bug-report` keeps a term of the old list while removing a
  secret.
- AC-4: Given `workspace/rules/security.md`, when read, then one rule says what to check about company names and that
  it is checked by reading, with no script, and `.claude/rules/security.md` refers to it.
- AC-5: Given a search of `workspace/` and `tests/` for the logic a component provides, or for `core-terms`,
  `accept-terms`, `repo-terms`, `terms.sh` and `AIWP_TERMS_FILE`, outside released changelogs, closed requests, plans
  and the old commands BR-2 keeps until the owner asks, then nothing is found.
- AC-6: Given a work opened by the new command with the product's profile, when `/merge` runs its gate, then the gate
  reads its source, base and branch and judges it as one opened by the command of today.
- AC-7: Given `change-control.py` and `components/scripts`, when it runs, then it exits 2 naming the path; given any
  suite of the nine components, when it runs from a place the repository's guards do not judge, then it passes and
  nothing is written inside `components/scripts/`.
- AC-8: Given the parity at the base of today's `developer`, when the new scenarios and those that read a file changed
  since `0d740b25` run with each side's profile they name, then they pass; every other scenario keeps its recorded
  pass.
- AC-9: Given a new test installation and an updated one, when listed, then `scripts/components/` holds the components
  with the modes of the core and the manifest names them, `AIWP_COMPONENTS` in its settings names that folder, and a
  run of the product's command with the variable unset refuses naming it.
- AC-10: Given each command of the maintenance, when its input matches the product's, then its output and result are
  the product's, but for what a difference of BR-14 changes (the clock its versions are dated by among them); each
  `caw-<name>` script holds only what the maintenance changes.

## 7. Out of scope

- The code of the unified command and of the components beyond what BR-9 and BR-10 bring: `aiwp-cmds-unified`.
- The folder `components/` as the base of the product, with no `workspace/`: the plan `components-as-base`.

## 11. Steps and effort

### step1: the components ready to be used inside this repository

Why: what was the request `components-scripts-before-use`, which every later step needs. Covers: BR-9, AC-7.

### step2: the unified command brought to today's commands

Why: the parity proved it against an older base; nothing is switched before it matches today: the changes since
`0d740b25` brought in, and at the new base only the new scenarios and those that read a changed file run (BR-15).
Covers: BR-2, BR-10, BR-15, AC-8.

### step3: the product on the unified command, validated

Why: the product first (D-15): its installation, its command, its gate, its guards, the company-terms validation out
and the textual rule in, its copies and the product's scripts that infer a location out; validated, before the
maintenance moves, by a test installation of what it changes (BR-15). Covers: BR-1, BR-2, BR-3, BR-4, BR-5, BR-6,
BR-7, BR-8, BR-11, BR-12, BR-13, BR-15, AC-1, AC-2, AC-3, AC-4, AC-5, AC-6, AC-9.

### step4: the maintenance, only what differs from the product

Why: the maintenance by reference (D-15): its command on the product's with its profile over the original folder, its
company-terms scan out, its copies and inferred locations out. Covers: BR-1, BR-4, BR-6, BR-7, BR-14, BR-15, AC-1,
AC-3, AC-5, AC-10.

### step5: the old code out

Why: the owner's order of 2026-12-29 (BR-2: "deleted only when the owner asks"), after every maintenance scenario of
the parity has a pass at the switched profile: the commands, libraries and suites the switch replaced, kept unused
since step3 and step4, are deleted, with the old side of the parity (its recordings, `owner.py`, the stand-in of the
recognition the switch brought) that has nothing left to compare; every rule, document and map naming them says what
holds after it. Covers: BR-2, BR-7, AC-5.

### step6: the maintenance's scripts in scripts/

Why: the owner's order of 2026-12-29, the plan `maintenance-scripts-folder`: the maintenance's own code that is not a
component leaves `tests/` for `scripts/` at the root, each script's tests in `scripts/tests/`, and only what differs
from the product stays the maintenance's (BR-14); every reference follows. Covers: BR-7, BR-14.

## What aiwp-cmds-unified found for the switch

Found while `aiwp-cmds-unified` built and proved the unified command (its BR-10): each item is part of this request's
work, in the step that touches it.

- The facade and the guard recognize `aiwp-cmds.sh` and the `publication.py` it calls, with `--profile` before `run`,
  with the same protection as today and never wider.
- The product's flow guard gives the new command the place of `aiwp-flow.sh` (decision D-12 of the plan
  `aiwp-cmds-unified-inventory`).
- The Stop hook's path goes through `CLAUDE_PROJECT_DIR`.
- `caw_common.py` finds `guard-bash` by its own folder.
- `AIWP_WORKSPACE` and `CAW_TEST_INSTALL` become values of the profile.
- Each side's folder of components holds `session-env/`.
- A protected `qa` and `developer` both merged by a squash end in a refusal (gap G-50's risk): known, kept as it is.
- The product's suites stub the secret scan as `validate.sh --only secrets`; the new command scans through the profile's
  `secret_scan`.
- `test_open_new_request_is_born_in_doing` must pass at the switch.
- `open --request` at the maintenance's root fetches `origin`, so the root's tracking refs move.
- The product's `index.py` keeps accepting `reached --workspace`.
- The help and examples of `tests/caw-work.sh`, and its `CAW_TEST_HOOK_*` seams, go with the switch's wrapper.
- These stay the side's until the switch: the hook check `index_transition_check` for "add" titles; the merge driver
  that `setup-claude.sh` configures in the data root; `docker-fix.sh` sourcing `index_move_*`.
- The clone hooks around the first commit of a work branch (a start or a birth made before the first push, then the
  push of `open`) belong to the hooks and the facade.
- The maintenance profile's usage examples (`start add-export --branch feat/add-export`) describe a command the
  maintenance refuses: fixed in `profiles/maintenance.json` with the switch's usage text.
- Pending adoption records made by today's command hold only the TSV line of `fix-<target>_adoption.log`; the new side
  reads `bugfix-<work>.json` and the pushed step of `bugfix-<work>.log`: migrated at the switch, or the record reader
  taught the TSV line.
- A direct promotion of today stopped halfway leaves a TSV `promote-main.log`, which the new side's resume does not
  read (it reads the publication's JSON log): finished before the switch, or migrated.
- The parity's passthrough of a call naming the data root's repositories as one call (`translate.py`) is parity-only:
  it goes away with the switch's matrix.
- The new command dates its versions and release paths by the clock its profile names (`caller.publication.date`:
  the product by UTC, the maintenance by local time, as each side does today); the adoption record (`fix_record.py`)
  is still dated by UTC, since today's maintenance has no adoption: decided when the maintenance gets a `qa`.
- Tests of `workbranch` and of the command that still build a repository of their own (named in the Execution of
  `aiwp-cmds-unified`) move to the one repository pair when a step changes them.
- Taking down an adoption record in the maintenance's layout has no parity scenario, since today's maintenance has no
  `qa`: the switch proves it once the maintenance gets one.
- The parity proved the unified command against today's commands at `0d740b25`. Since then the request
  `pocs-tools-type-repos` changed them (POCs and tools in one repository per type, the promotion of a type repository
  tagging each changed item, the import and the update bringing items into the repository of their type:
  `workspace/scripts/aiwp-cmds.sh`, `aiwp-flow.sh`, `lib/flow-direct.sh`, `flow-direct.py`, `type-repo.py` and their
  suites). Before the switch, that difference is read code to code and brought into the unified command, with its
  scenarios at the new base.

## Depends on

- aiwp-cmds-unified: the unified command, the two profiles and the parity matrix.

## Assumed decisions

- Open: what the textual rule names. Decided: the names the terms list held (company, customer, project). Reason: it
  checks what the script checked, no more.
- Open: the git-ignored lists already on disk (`custom/core-terms.txt`, the accepted list). Decided: left where they
  are, read by nothing. Reason: a person's file is not deleted unasked.
- Open: the names of the installation's folders and of the variable, and the owner's second folder for what the
  components write (`scripts/flow`). Decided: `scripts/components/` and `AIWP_COMPONENTS`; that second folder becomes
  a folder under `.work/` given by the profile, and no folder inside `scripts/` is writable (plan section 4.1).
  Reason: the owner left the names open, and a writable folder inside the core would break the read-only core.
- Open: when the use of `components/scripts/` is authorized. Decided: running this request. Reason: the owner asked
  for the request that integrates them.

## Authorizations

- Authorized: removing the company-terms checks of the product gate, of `/bug-report` and of the push of a work clone,
  protections of the product and of the maintenance, with `workspace/rules/rules.md` of the mandatory core changed to
  match. Reason: the owner's decision on the plan `scripts-given-repo-and-path-legacy`, "this terms validation will be
  completely excluded", on both sides.
- Authorized: replacing `workspace/scripts/aiwp-cmds.sh`, part of the mandatory core, by the same command on the
  components, with nothing it does lost (BR-2).
- Authorized: an installation receives `components/scripts/` besides `workspace/`, and the components the product's
  command calls join the mandatory core, with `.claude/rules/product.md` changed to match. Reason: the owner's decision
  D-16 of the plan `aiwp-cmds-unified-inventory` ("the product uses a copy").

## Stopped — step1 — 2026-12-28

- Built: `change-control.py` refuses a folder that is not the top of its git work tree (exit 2, naming the path and
  the top); every runner of `components/scripts/` that writes takes `--tmp <folder>`, required, an existing folder
  outside `components/scripts/`, made the git ceiling, with its work folder and `TMPDIR` inside it (shell-line writes
  nothing and takes none); the Python fixtures (index, workbranch, repo-marks) and the tests of aiwp-cmds
  (`aiwp-cmds/tests/scratch.py`) take `TMPDIR` the same way, exit 2 otherwise; `scratch.py` also refuses a `TMPDIR`
  under a `.work/clones/` folder, where the parity harness takes every commit, merge, push and rebase for one of a
  work's; the suites call their tool with `python3 -I -B`, so no bytecode lands beside it; the folder's `.gitignore`
  of `./tmp/` is gone; the comments, help texts and documents follow the code.
- Commits (branch `refactor/aiwp-cmds-switch`): `424edf5d` refactor(scripts): the components ready for use inside
  this repository; `0b637c71` fix(scripts): the suites of the components write no bytecode inside the folder;
  `7acd18f8` docs(scripts): the workbranch tests name the real flow, not the product.
- Decisions: target `both`, no rule specific to the maintenance in this feature (the owner, 2026-12-28).
- Pending: step2, step3, step4.
- Warnings: none.
- Review: qa (claude-opus-5-5, high) on `a4aa4f50..424edf5d`: one BLOCKER (four suites wrote `__pycache__` inside the
  folder, `python3 -I` without `-B`) and one small fix (repo-marks' fixture accepted a `TMPDIR` inside the folder),
  both in `0b637c71`; reviewer (claude-opus-5-5, medium) on `a4aa4f50..0b637c71`: APPROVED, one small fix (two texts
  of the workbranch tests still said "the product"), in `7acd18f8`.
- Tests: every suite of the components; those that commit on `main` or `developer` of their throwaway repositories
  ran outside the session's git facade, in the owner's terminal, through a fixed runner, each recorded by
  `bash tests/caw-work.sh run <work> --level 1`; shell-line, session-env, the side scripts and the aiwp-cmds tests with
  no git ran in the session; lint of the changed files.
- Next step must know: the suites that commit on a permanent branch of their throwaway repositories are refused by
  the session's git facade (`git: refused: git commit on master ...`): run them outside a session, with `--tmp` an
  existing folder outside `components/scripts/` (the clone's `tmp/rt` serves) and, for the aiwp-cmds tests,
  `TMPDIR` a folder outside any `.work/clones/` (the root's `tmp/rt-switch` serves); the TESTS line of
  `change-control.py` for a package runner names it without `--tmp`, which the runner now requires.

## Stopped — step2 — 2026-12-28

- Built: the unified command does what today's commands do after `pocs-tools-type-repos`, read code to code from
  `a4aa4f50`: `open` takes `custom/pocs` and `custom/tools` as the repositories of a type, an item path naming the
  repository of its type with a line saying so (two items, one path), an item of an older workspace opening its own
  repository with an `attention:` line, the refusals with today's texts (`caller.repositories.named` takes an object:
  `hint`, `missing`, `in`, `folder`, `own`); the note of a version with no tag only for a legacy item repository;
  `promote main` plans the targets as resolved, and a type repository makes one version commit with the
  `<item>/CHANGELOG.md` of each changed item (`aiwp-version.sh direct-commit` with `<item>=<X.Y.Z>` labels), one tag
  `<item>/vX.Y.Z` per item with its message `<item> <X.Y.Z>`, in one atomic push, the closing check of every tag; the
  line of an item named by its type said once; the parity at the base `a4aa4f50`, with S-418 (the chain of the type
  repositories) and S-419, S-420 left out (they call no command).
- Commits (branch `refactor/aiwp-cmds-switch`): `d7c600cf` docs(requests): the owner's rule of the tests;
  `2b2ae91a` feat(scripts): the unified command on the type repositories of custom/; `843da42c` test(scripts): the gate
  reads the mirrored record in S-063 and S-418; `9711aeeb` fix(scripts): an item's line said once by promote main;
  `0e8c8fc3` docs(scripts): the usage line of a direct promotion within 120 characters.
- Decisions: BR-15, the owner's rule of the tests (2026-12-28); the owner approved the list of this step's round (the
  13 scenarios, the named unit tests, lint) and then let the request go on alone, showing only the final merge.
- Pending: step3, step4.
- Warnings: none.
- Review: qa (claude-opus-5-5, high) on `d7c600cf..843da42c`: no BLOCKER, two fixes (the item's line said twice by
  `promote main`; a usage line over 120 characters), in `9711aeeb`; reviewer (claude-opus-5-5, medium) on
  `d7c600cf..9711aeeb`: APPROVED, one fix (the usage line still over 120), in `0e8c8fc3`.
- Tests: lint of the changed files; `test_parity_matrix.py MatrixTest`; `test-side-scripts.sh --only
  test_notes_of_a_repository`; `test_command_line.py` by name (the place of each repository, a wrong repository opens
  none, an item opens the repository of its type); `test_command_direct.py`, then by name after each fix; the parity at
  `a4aa4f50` through the owner's runner: S-001, S-006, S-022, S-036, S-057, S-063, S-164, S-194, S-195, S-196, S-213,
  S-398, S-418 passed (S-063 and S-418 after they mirror the old record; S-418 again after `9711aeeb`).
- Next step must know: the gate of today (`aiwp-gate.sh` `clone_path`) knows a clone only by `aiwp.source`; until
  BR-8 makes it read `branch.<name>.*`, a parity scenario that opens with the new command and then runs the gate needs
  `"mirror": true` (Gap 7). The runner (`.work/clones/<work>/runner.sh`, outside git) takes `side-scripts:<test>` and
  `parity-tests:<file>:<Class.test>[,...]`, and no longer `only=all`.

## Stopped — step3 — 2026-12-28

- Built: the product on the unified command. `scripts/aiwp-cmds.sh` is a thin entry: it reads `AIWP_COMPONENTS`
  (refused naming it when unset or wrong), renders the product profile for the workspace (`aiwp-profile.py`, under
  `.work/cache/aiwp-cmds/`, mode 444) and runs the command; the internal calls of an older clone's hooks run their
  counterpart. An installation receives `components/scripts/` as `scripts/components/` (one inclusion list in
  `aiwp.sh`, read-only, in the manifest and the mandatory core); `setup-claude.sh` writes `AIWP_COMPONENTS` into the
  settings and `aiwp` gives it to its own steps in a terminal. The gate, `custom-repos.sh`, `init-repo.sh`,
  `workspace-import.py`, the session hooks and `lib/flow-migration.sh` read the record `branch.<name>.*` through the
  command (an older clone's `aiwp.*` adopted or read as fallback); the flow guard owns only the publication commands
  of the core entry, protects the record keys and refuses a rename or copy of a recorded branch; guard-bash refuses
  `record <work> key=value` and asks on a line that sets `AIWP_COMPONENTS`, `AIWP_SECRETS_CMD` or `FLOW_SCRIPTS`. The
  company-terms validation left the product (the gate, `aiwp new`, `/bug-report`), one textual rule in
  `rules/security.md` "Warnings" case 1; `aiwp-legacy.py` migrates the old adoption records and refuses an update over
  a direct promotion left half done. Rules, skills, templates, `AGENTS.md`, documents, `.claude/rules/product.md` and
  decision 0001 say what holds after the switch. In the component: a promotion to qa opened with `--major` is
  published (the publication took no `--major` and refused).
- Commits (branch `refactor/aiwp-cmds-switch`): `fbbdca53`, `821c81c4`, `8fd2c813`, `a5c8aaa1`, `5a5365c1`,
  `a9f736d2`, `5806a9f0`, `bc8d1d26`, `7bb868a3`, `23cd59d8`, `ab90b2d9`, `44dc3208`, `055ac0ba`, `12ac664d`,
  `a677e1b2`.
- Kept, replaced and unused (BR-2, until the owner asks to delete them): `scripts/aiwp-flow.sh`,
  `lib/flow-bugfix.sh`, `lib/flow-down.sh`, `lib/flow-adopt.sh`, `lib/flow-direct.sh`, `lib/flow-cycle.sh`,
  `lib/flow-production.sh`, `lib/flow-hooks.sh` (sourced only by the maintenance and fixtures), the old suite
  `tests/aiwp-cmds/test-aiwp-cmds.sh` and the git-flow groups `tests/git-flow/groups/`.
- Decisions: the plan of the step (`tmp/step3-plan.md`, git-ignored, D1 to D10); D1 (no change in the components)
  gave way to one fix found while documenting (`23cd59d8`), proven by its unit test and the scenarios that call it.
- Pending for the owner, at the final merge: the old suites that assert the old outputs (the rest of
  `test-aiwp-gate.sh`, `test-custom-repos.sh`, `test-docker-fix.sh`, `test-aiwp-cmds.sh`, the git-flow groups) were not
  run (BR-15): run them once in the runner, or retire them with the kept files; BR-6 on the product side: about 50
  product scripts take the workspace root from their own folder, which is the installed layout (recommended: kept,
  any change a request of its own); the test installation (`/caw-test-install`) in the owner's terminal.
- Warnings: none.
- Review: qa (claude-opus-5-5, high) on `6ca083a1..44dc3208`: one BLOCKER (the write form of `record` allowed with no
  question), confirmed by the reviewer (claude-opus-5-5, medium, CHANGES), fixed in `055ac0ba`; fixes: the secrets
  stand-in and `FLOW_SCRIPTS` asked for (`055ac0ba`), the gate naming the fix of a way-down clone (`12ac664d`),
  decision 0001 (`a677e1b2`); the parity of the changed publication, S-008 and S-264 at `a4aa4f50`, passed in
  the runner.
- Tests: each by name, recorded (BR-15): `test_aiwp_profile.py`; `test-aiwp-cmds-switch.sh`; `test_guard_flow.py`,
  `test_guard_bash.py`, `test-aiwp.sh`, `test-setup-claude.sh`, `test_rules_config.py`, `test_aiwp_legacy.py`,
  `test_bug_report.py`, `test-check-workspace.sh`, `test_session_clones.py`, `test_session_title.py`,
  `test_workspace_import.py`, `test-custom-repos.sh`, `test-aiwp-gate.sh`, `test_flow_migration.py`, each with the
  tests of what changed; `test_command_major.py`; lint of every changed file.
- Next step must know: the maintenance (step4) still names `workspace/` and `install.sh` as the product in the
  versioning rule (`CLAUDE.md`, `.claude/rules/docs.md`, `docs/releases.md`, the promotion), while `components/scripts/`
  now reaches an installation; `tests/lib/flow.sh` and `tests/flow-lab.sh` must set `FLOW_SCRIPTS` before sourcing
  `lib/flow-merge.sh` and `lib/flow-close.sh`; `tests/caw-guard.py` protects `^(aiwp|caw)` keys and must protect
  `branch.<name>.*`; `.claude/rules/security.md` points at the product's textual rule.

## Stopped — step4 — 2026-12-28

- Built: the maintenance on the product's command. `tests/caw-work.sh` is a thin entry over the product's
  `workspace/scripts/lib/aiwp-entry.sh` (also sourced by `scripts/aiwp-cmds.sh`): it refuses a profile given by hand,
  needs `AIWP_COMPONENTS`, runs the command with the maintenance profile as it is, and routes an older clone's hooks
  (`_precommit`, `_prepush`, `_autopush`) to the workbranch hooks. The root guard (`tests/caw-guard.py`) protects the
  record keys `branch.<name>.*` with `caw.*`, refuses `record <work> key=value`, asks on a line that sets the picked
  variables, runs the product's flow verdict then `flow-verdict`, owns only the publications through the product's
  `command_owned` given the maintenance's entry and components, and its `session-env` writes `AIWP_COMPONENTS`; the
  product's guard takes these as parameters. The company-terms scan left the maintenance (`tests/lib/terms.sh`,
  `repo-terms`, the `--accept-terms` ask rules). The copies and readers of the maintenance go through `caw_common` and
  the record; the flow lab gives its tools `AIWP_COMPONENTS` and `FLOW_SCRIPTS`; `tests/test-install.sh` reads the
  inclusion list; `components/` is a product path of the maintenance's versions (D9), decided once in
  `docs/releases.md` "Versions". Rules, skills, agents, `CLAUDE.md` and documents name the new forms.
- Commits (branch `refactor/aiwp-cmds-switch`): `d7111b3e`, `9861f0bd`, `58c9f871`, `3a838a5b`, `354fb189`,
  `dbb05cc2`, `51523596`, `1292b3f0`, `dabe733f`.
- Kept, replaced and unused (BR-2, until the owner asks to delete them): `tests/caw-work-legacy.sh` (inert: it sources
  the removed `tests/lib/terms.sh`), `tests/lib/flow.sh`, the old suites `tests/test-caw-work.sh` and
  `tests/test-caw-work-runner.sh`, and the rehearsal `tests/flow-lab.sh rehearse`, all kept with no proof in
  `tests/proofs.json`.
- Decisions: the plan of the step (`tmp/step4-plan.md`, git-ignored, D1 to D13).
- Precondition of the switch, for the merge: no promotion, fix or way-down work open (their old `caw.flow`,
  `caw.tag`, `caw.proof` records are not migrated); after the merge, a session started before it has no
  `AIWP_COMPONENTS`: a new session, or the owner's export, before the next `bash tests/caw-work.sh`.
- Pending for the owner, at the final merge: the 192 maintenance recordings of the parity made stale by the profile
  edit (a sample of 15 passed in the runner, the run of all over 15 minutes); the old suites (here and step3's): run
  once in the runner or retire with the kept files; the parity's `owner.py` patches a line of the old
  `tests/caw-guard.py` and breaks at the next base move.
- Owner's terminal, done: the merge of the lab's `developer` (the session's guard refuses it by design), then the
  promotion to qa in three calls in the lab (`promote qa --open`, `prove`, `promote qa <work> <sha>`): `qa`,
  `developer` and `vm0.1.1-rc.1` in one atomic push, `main` and `v0.1.0` unchanged; the test installation of the
  clone's tree with `AIWP_COMPONENTS` exported: `result: PASS`.
- Warnings: none.
- Review: qa (claude-opus-5-5, high) on `fbf9ce16..51523596`, FIX: decision 0005 and three product texts naming the
  old entry (`1292b3f0`), no test of `--product-path components/` (`dabe733f`); reviewer (claude-opus-5-5, medium),
  APPROVED with one FIX: `components/scripts/` in the qa trigger of `/caw-merge` and the agents' mapping
  (`dabe733f`); its note on the product's `/merge` fetching through `run`, which the command refuses, fixed
  (`1292b3f0`).
- Tests: each by name, recorded (BR-15): `tests/test-caw-entry.sh`; `test-aiwp-cmds-switch.sh` by name;
  `test_guard_flow.py -k test_command_owned_`, `test_guard_bash.py -k test_record_write`, `tests/test-caw-guard.sh
  --only` (the root's denials, the record, `session-env`, `test_shared_helper`, `test_clone_name_matches_the_profile`);
  `test-caw-telemetry.py`, `test-caw-migrate-index.py`, `test-proofs.py`, `test-check.sh` by name;
  `test_command_profiles.py`; `test-aiwp-gate.sh` and workspace-import by name; the planted defects (`defects.py list
  --check`); the real check of the layers; parity rounds 10 and 11 (15 scenarios); the flow lab: help, open, commits
  pushed by the new hooks with the secret scan in Docker, status, run, a fetch refused, close; lint of every changed
  file.
- Next step must know: none; this is the last step.

## Stopped — step5 — 2026-12-29

- Built: the code the switch replaced is out. The product: `scripts/aiwp-flow.sh`, `lib/flow-bugfix.sh`,
  `lib/flow-down.sh`, `lib/flow-adopt.sh`, `lib/flow-direct.sh`, `lib/flow-cycle.sh`, `lib/flow-production.sh`,
  `lib/flow-hooks.sh`, the old suite `tests/aiwp-cmds/test-aiwp-cmds.sh` and `index_merge_resolve` of
  `lib/index-driver.sh` (`manifest.json`, `check-workspace.sh`, the fixtures, `run-record.py` and the texts follow);
  `guard-bash.py` keeps `aiwp-flow.sh` among the scripts it asks on (a copy in an older installation). The maintenance:
  `tests/caw-work-legacy.sh`, `tests/lib/flow.sh`, `tests/test-caw-work.sh`, `tests/test-caw-work-runner.sh` and the
  rehearsal of `tests/flow-lab.sh` (open, mark, back, status, flow, order, close stay); `tests/check.sh --all` calls
  `tests/test-caw-entry.sh`; `tests/proofs.json`, the reference request of the proof lab, the rules and the agents
  say what holds. The parity of the unified command (49 files, `owner.py` among them), after its last use recorded a
  pass of every scenario (192 maintenance, 69 product, runner rounds 13 to 15). The git-flow suite keeps its head and
  the groups merge, content, guard and custom on today's command; the groups whose subject was the old command are out.
  The clone's pre-push refuses, in a session, a record moved off a work branch (the adapted guard test found the gap).
- Commits (branch `refactor/aiwp-cmds-switch`): `615551f2`, `6f01ab97`, `57b64a46`, `f404acf0`, `c2634333`,
  `007fb11f`.
- Decisions: the plan of the step (`tmp/step5-plan.md`, git-ignored, D1 to D13); Q1 decided as recommended (the
  git-flow groups that test live scripts adapted, not deleted); the owner's order of 2026-12-29 ("what is old we
  delete").
- Pending for the owner, at the final merge: the parity lab (`tmp/parity-lab`, git-ignored) and the runner's parity
  modes are dead and can be removed; the tests of the live suites not run since step3 stay unknown (BR-15 ran only
  what changed), among them `test-custom-repos.sh test_type_stop_reads_the_record`, whose fixture copies
  `aiwp-cmds.sh` without `lib/aiwp-entry.sh`.
- Warnings: none.
- Review: qa (claude-opus-5-5, high) and reviewer (claude-opus-5-5, medium) on `54bbd031..c2634333`: one BLOCKER
  from both (the git-flow group custom.sh and two tests of `test-custom-repos.sh` deleted with their subject, the gate
  of `aiwp-gate.sh` on the repositories of POCs and tools, still live), fixed in `007fb11f`; the return review (reviewer, claude-opus-5-5, medium) on `007fb11f`: APPROVED.
- Tests: each by name, recorded (BR-15): lint of every changed file; `test_run_record.py -k
  test_words_durations_and_languages`; `test_command_profiles` `test_the_clock_of_the_dates`; `tests/test-proofs.py`
  (Accepts, Commands, Match, Check, RealMap); `tests/test-check.sh --only test_full_run_calls_the_suites`;
  `test-check-workspace.sh` (`test_AC24_the_suite_list_matches_the_plan`, `test_gate_runs_only_the_suite_of_what_changed`);
  one test each of `test-aiwp-project-state.sh`, `test-custom-repos.sh`, `test-playground.sh`,
  `test-workspace-import.sh`, `test-index.sh`, `test-aiwp-gate.sh`; the flow lab open, status, close; in the owner's
  runner: the 28 kept git-flow tests (round 16), `HooksTest` with the stand-ins and the real components and the guard
  test after the fix (round 17), the five restored tests (round 18); the AC-5 search.
- Next step must know: the runner (`.work/clones/<work>/runner.sh`) takes `ws:<folder>/test-<name>.sh:<test>[,...]`
  for a suite of `workspace/scripts/tests/`; the maintenance's `tests/caw-work.sh` is the thin entry over
  `workspace/scripts/lib/aiwp-entry.sh`; `tests/flow-lab.sh` has no rehearsal.

## Stopped — step6 — 2026-12-29

- Built: the maintenance's own scripts live in `scripts/` and their tests in `scripts/tests/` (the owner's order of
  2026-12-29): the entry `scripts/caw-work.sh`, the root hooks, the root guard and its facade, the gate
  `scripts/check.sh`, the map of proofs, the flow lab, `lib/`, the index migration, and the proof lab in
  `scripts/tests/proof-lab/`; `tests/` keeps the review fixtures and `tests/test-install.sh`. Every reference outside
  the records names the new paths (the settings, the rules, skills, agents, documents, the maintenance profile of the
  command); the tests compute their roots one level deeper. Stubs at the old paths keep what started before the merge
  working: `tests/caw-work.sh` forwards only the git hooks of older clones (anything else: exit 2, `moved:`),
  `tests/caw-guard.sh`, `tests/facade/git` and the six Python root hooks run their `scripts/` counterpart (a missing
  hook script makes `run-cached.py` exit 2, which blocks a prompt or a question); the guard, `caw_common` and the
  facade know both places, never wider; the six `caw-plan-*.sh` and `proofs.py` read the gate and the map of a tree
  from before the move. The request `remove-tests-stubs` (to-do) removes the stubs and every fallback.
- Commits (branch `refactor/aiwp-cmds-switch`): `7ee8f4a4` (renames only), `9b374c9b`, `c8f8f65c`, `9a71ffbf` and
  `32fa12fd` (the order hook's rename and its stub, by the owner: the root guard refuses a session line naming it),
  `369aec8c`.
- Decisions: the plan of the step (`tmp/step6-plan.md`, git-ignored, D1 to D12); the owner's order "proposta ok, pode
  fazer".
- Pending for the owner, at the final merge: every session open at the merge keeps working through the stubs; a
  restart takes the new hooks. The parity lab and the runner's parity modes can be removed (step5).
- Warnings: none.
- Review: qa (claude-opus-5-5, high) and reviewer (claude-opus-5-5, high) on `b102cecb..9a71ffbf`: reviewer APPROVED
  with one WARNING, qa one BLOCKER, the same finding (no stubs for the Python root hooks, so a session started before
  the merge would have every prompt and question blocked), fixed in `369aec8c` and `32fa12fd`; the qa's WARNING (a
  clone from before the move could not read its map at publication) fixed in `369aec8c`, its three stale texts too.
- Tests: each by name, recorded (BR-15): lint of every changed file; `test-caw-entry.sh` (the two new stub tests,
  `test_legacy_precommit_routes_to_hook`); `test-check.sh` (three); `test-caw-layers`, `test-caw-telemetry`,
  `test-caw-migrate-index`, `test-caw-language`, `test-caw-session-index`, `test-caw-ask-question-format`,
  `test-caw-session-name` (the registration and root tests); `test-caw-guard.sh` (`test_old_paths_forward`, new, and
  eight more); `test-proofs.py` (Commands with the new `test_old_tree_reads_its_map`, Check, RealMap); `proofs.py
  unmapped`; `defects.py list --check`; `test_command_profiles` (`test_who_an_agent_is`, adapted: the line it searched
  left with the old code, `test_their_programs_are_there`); each Python stub against its target through
  `run-cached.py` (same output and exit); in the owner's runner, round 19: `test-side-scripts.sh` `test_publish_routes`,
  `test_version_programs`.
- Next step must know: the commands are `bash scripts/caw-work.sh ...`, `bash scripts/check.sh ...`; the session at
  the root keeps `tests/` paths until it restarts after the merge.

## Execution — 2026-12-29, merged into developer

Done, by step:

- step1, the components ready to be used inside this repository (high): `424edf5d`, `0b637c71`, `7acd18f8`:
  `change-control.py` refuses a folder that is not the top of its work tree; every runner of `components/scripts/`
  writes only in a `--tmp` folder outside it, made the git ceiling; no bytecode inside the folder.
- step2, the unified command brought to today's commands (high): `d7c600cf`, `2b2ae91a`, `843da42c`, `9711aeeb`,
  `0e8c8fc3`: the type repositories of `custom/` (POCs and tools) in `open` and `promote main`, read code to code
  from `a4aa4f50`.
- step3, the product on the unified command (high): `fbbdca53` to `a677e1b2` (15 commits): `scripts/aiwp-cmds.sh` a
  thin entry over the components with the product profile; the components installed as `scripts/components/`,
  `AIWP_COMPONENTS` set by `setup-claude.sh`; the gate, hooks and scripts on the record `branch.<name>.*`; the flow
  guard on the record; the company-terms check out of the product, one textual rule in its place; `aiwp-legacy.py`.
- step4, the maintenance, only what differs (high): `d7111b3e` to `dabe733f` (9 commits): the maintenance's entry over
  the product's `lib/aiwp-entry.sh`; the root guard on the product's verdicts and `command_owned`; the company-terms
  scan out of the maintenance; its copies through `caw_common` and the record.
- step5, the old code out (high): `615551f2`, `6f01ab97`, `57b64a46`, `f404acf0`, `c2634333`, `007fb11f`: the old
  flow scripts of the product, the maintenance's old command and flow library with their suites, the flow lab's
  rehearsal and the parity harness deleted; a record moved off a work branch pushes nothing (`f404acf0`); the
  git-flow groups and gate tests that test live scripts adapted.
- step6, the maintenance's scripts in `scripts/` (high): `7ee8f4a4`, `9b374c9b`, `c8f8f65c`, `9a71ffbf`, `32fa12fd`,
  `369aec8c`: the maintenance's own scripts in `scripts/`, their tests in `scripts/tests/`; stubs at the old paths for
  the sessions and clones opened before the merge, removed by the request `remove-tests-stubs` (to-do).
- The changelogs: `0f3ee6c3`.
- The merge (`4175fb06`): the first validations of the merge failed on four of the product's unit tests in the
  container that judges a copy of `workspace/` alone (two migration tests and the manifest check needed the components
  beside it, one guard test expected the refusal's old text) and on the deleted old paths in no area of the map of
  proofs: fixed, each test then run by name; the next run found `aiwp-legacy.py` and `aiwp-profile.py` under the
  coverage threshold there, covered by new tests (`14ec959b`: migrate against a stand-in of the components, the
  usage errors and refusals of the profile).

Decisions taken while running (the owner):

- 2026-12-28: target `both`, no rule specific to the maintenance; BR-15, the rule of the tests; the request runs
  alone, only the final merge shown.
- 2026-12-29: the 192 maintenance scenarios of the parity re-recorded (all passed, 69 of the product too) before any
  deletion; what is old is deleted; the maintenance's code that is not in the components goes to `scripts/` with its
  tests in `scripts/tests/`; the root's global variable stays in the plan `components-as-base`.
- Each step's plan (`tmp/step3-plan.md` to `tmp/step6-plan.md`, git-ignored); step5 Q1 as recommended (the git-flow
  groups that test live scripts adapted).

Deviations: step5 and step6 were added by the owner's decisions of 2026-12-29; the order hook's rename and its stub
were committed by the owner in a terminal, since the root guard refuses a session line naming it.

Acceptance criteria:

- AC-1: proven: the parity re-recorded with each side's profile before step5 (192 maintenance and 69 product
  scenarios passed, runner rounds 13 to 15), and each step's tests of what it changed.
- AC-2: proven for the hooks and records of an older clone: `test-caw-entry.sh` (the old hooks routed),
  `test-aiwp-cmds-switch.sh`, `test_aiwp_legacy.py`, the old record read as fallback; a promotion, fix or way-down work
  of the old command is not migrated (precondition, "After updating").
- AC-3: proven: the scan is gone from both sides (step3 and step4 tests, the flow lab's pushes with the secret scan
  only); `test_bug_report.py` keeps a term while removing a secret.
- AC-4: proven by reading: `workspace/rules/security.md` "Warnings" case 1, `.claude/rules/security.md` refers to it.
- AC-5: proven: the search of step5 (every hit explained) and step6's search of old paths.
- AC-6: proven: `test-aiwp-gate.sh` by name on a work of the new command.
- AC-7: proven at step1: every suite of the components, run with `--tmp` outside the folder.
- AC-8: proven at step2: the 13 scenarios at `a4aa4f50`, then the full re-recording before step5.
- AC-9: proven in the owner's terminal at step4 (the test installation, `result: PASS`) and by `test-aiwp.sh`,
  `test-setup-claude.sh`; an updated installation not run.
- AC-10: proven by `test_command_profiles.py` and the parity with the maintenance profile; the maintenance's `caw-*`
  scripts hold only its difference.

Checks: each step's tests by name, recorded (`run-record.py show`); the merge ran again only the tests its fixes
changed and the real map of proofs (BR-15); the validations of `/caw-merge`
(`bash scripts/check.sh --merge --base origin/developer --i18n-pending`) on the merged commit.

Review of the merge: qa (claude-opus-5-5, high) and reviewer (claude-opus-5-5, medium) on `9a71ffbf..4fd161d6`, the
return review of step6's BLOCKER with it: APPROVED, the BLOCKER fixed; the qa's finding that the migration against the
real components was no longer run by any proof, made a proof of the area of the components (`git log` of this
merge), and its notes on the request `remove-tests-stubs` written into it.

Warnings: none in any step or at this merge.

Left: the request `remove-tests-stubs`; the parity lab and the runner's parity modes can be removed; restart every
session open at the merge.
