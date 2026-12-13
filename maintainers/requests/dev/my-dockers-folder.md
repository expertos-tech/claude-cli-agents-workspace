# custom/my-dockers/: the plural folder name, and aiwp docker-fix for installed workspaces

**Session:** rq-my-dockers | rq-docker-fix

This prompt is a development environment; our only concern is the security of the data.

## Requested

The owner's words (translated from Portuguese), on 2026-12-10:

> [fix] Every `custom/my-*` folder ended up plural (`custom/my-rules/`, `custom/my-scripts/`), but docker stayed
> singular (`custom/my-docker/`). Fix that, and in `aiwp` create a `docker-fix` to update a workspace that is already
> installed. The fix must: rename the folder, find the inner dockers and update their name, pull the images that are
> related and active and bring them up again; once done, it makes a fix commit on `developer` of the custom layer of
> the installed product. Two options: everything by the script, or a request of effort high for the agent to fix (I
> prefer the latter). Analyse and start this implementation.

The owner's answers in this session:

- Target: product only (`workspace/`). No rules specific to the maintenance. The maintenance's test installation
  (`tests/test-install.sh`, which asserts `custom/my-docker/README.md`) only follows the new name.
- `aiwp docker-fix`: the deterministic part in the script (detect the legacy folder, record a request of effort `high`
  in `custom/requests/to-do/` of the installed workspace); the agent runs the rest through `/request`, with judgment
  per stack (named volumes, inner names, services), and proves it by up and status.
- No promotion inside the fix: "installations today use `--developer`; the rule lands on `developer`, and when the
  promotion happens, everything goes together". The fix commits on `developer` of `custom/` (through the product's
  flow of `custom/`), and the stacks come back up now; `/promote main custom` later carries it to `main`.

## Facts found by the analysis (read only)

- `custom/my-rules/` and the planned `custom/my-scripts/` are plural; `custom/my-docker/` is singular.
- A stack is `custom/my-docker/<stack>/`, its compose project `my-docker-<stack>` (`name:` in its `compose.yaml`,
  checked by `scripts/my-docker.py` and the gate), run from `.work/custom-main/my-docker/<stack>/`, the read-only copy
  of `main` of `custom/`, with its filled `.env` and `data/` from the checkout (`custom/my-docker/<stack>/.env`,
  `custom/my-docker/<stack>/data/`, linked from the copy by `scripts/custom-repos.sh main-copy`).
- The rule of a stack keeps data in named volumes; compose names a volume `<project>_<volume>`, so renaming the
  project from `my-docker-<stack>` to `my-dockers-<stack>` makes new empty volumes unless the data is carried over.
- `aiwp new` and `aiwp update` write `custom/my-docker/README.md` and the line `my-docker/*/data/` in
  `custom/.gitignore` when missing.
- Places: `workspace/scripts/my-docker.py`, `my-docker.sh`, `docker_stacks.py`, `custom-repos.sh`, `aiwp.sh`,
  `aiwp-cmds.sh`, `aiwp-gate.sh`, `check-workspace.sh`, `run-tools.py`, `docker-network.py`,
  `ask-question-format.py`, `workspace/rules/rules.md`, `assisted.md`, the skills `my-docker` and `merge`,
  `workspace/docs/`, `workspace/README.md`, `workspace/scripts/README.md`, their tests; the to-do requests
  `my-docker-import`, `custom-my-scripts`, `dedupe-rule-sentences` mention the old folder.

## 3. Business rules

- BR-1: The home of the person's general containers is `custom/my-dockers/`: each stack `custom/my-dockers/<stack>/`,
  its compose project `my-dockers-<stack>` (the `name:` the stack's rule, `scripts/my-docker.py check` and the gate
  require), its README `custom/my-dockers/README.md`, the line `my-dockers/*/data/` in `custom/.gitignore`, its run
  folder in the copy of main `.work/custom-main/my-dockers/<stack>/`, whose link `data` points to
  `custom/my-dockers/<stack>/data`. Every rule, skill, doc, script and test of the core says the new name; the skill
  `/my-docker` and the scripts `my-docker.sh` and `my-docker.py` keep their names (assumed decision). The maintenance's
  test installation and the to-do requests of `maintainers/` that name the old folder follow the new name.
- BR-2: No second folder. When the checkout of `custom/` holds `custom/my-docker/` (the legacy folder), `aiwp new` and
  `aiwp update` write nothing of the stacks' home (no `custom/my-dockers/`, no README, no `.gitignore` line) and print
  one `attention:` line naming the legacy folder and `aiwp docker-fix`. The gate of a clone of `custom/` refuses a
  branch that adds or changes a file under `my-docker/`, naming `aiwp docker-fix`; a removal passes (the rename itself).
- BR-3: The window before `/promote main custom`. The core reads the stacks, their `.env` and their `data/` of the
  checkout only from `custom/my-dockers/`, never from the legacy folder. When the copy of main holds no `my-dockers/`
  but holds `my-docker/`, the core runs each stack from `.work/custom-main/my-docker/<stack>/`, always as the project
  `my-dockers-<stack>` (compose's `-p` wins over the file's `name:`), accepts `name: my-docker-<stack>` only in that
  legacy copy folder, and links its `data` to `custom/my-dockers/<stack>/data` when the copy is made. A copy holding
  `my-dockers/` is read from there only.
- BR-4: No stack starts under the new name while its data is under the old one: `up` refuses a stack, naming
  `aiwp docker-fix`, while a volume `my-docker-<stack>_<volume>` exists with no `my-dockers-<stack>_<volume>`, or a
  `.env` or `data/` of `custom/my-docker/<stack>/` is missing from `custom/my-dockers/<stack>/`; the other stacks
  start. `list` and `status` name the legacy folder and `aiwp docker-fix` while it exists.
- BR-5: `aiwp docker-fix`, on the workspace holding the current folder, in a terminal or a session, is deterministic and
  runs no Docker command and touches no stack file: it detects the legacy folder and records, through the index of
  `custom/`, the request `docker-fix-my-dockers` in `custom/requests/to-do/`, from a template of the core
  (`templates/docker-fix-request.md`, assumed decision) filled with the stacks the legacy folder holds (its folders
  with a `compose.yaml`), with `ready=true`, `focus=custom`, one step `developer`, `claude-opus-5-5`, effort `high`.
  It commits the file and its entry alone on `developer` of `custom/` as `chore(requests): add docker-fix-my-dockers`,
  checked by index shape, and pushes them like the other transition commits of the index (no remote or a failed push:
  an `attention:` line). It prints the request's path and that `/request docker-fix-my-dockers` runs it.
- BR-6: Exit codes of `aiwp docker-fix`. 0: recorded; or already in `to-do` or `doing` (nothing written, its path
  printed). 1, nothing written, the reason named: no legacy folder ("nothing to fix"); the current folder in no
  workspace, or a workspace whose core does not know the new name ("run aiwp update first"); the checkout of `custom/`
  not on `developer`, or with uncommitted changes in `requests/index.json`; the request already in `dev`, `qa`, `main`
  or the archive while the legacy folder remains (what it still holds named); a commit index shape refuses. 2: a usage
  error.
- BR-7: The request the template records asks the agent, per stack of the legacy folder, in this order:
  - inventory: whether its old project `my-docker-<stack>` is running (active); the named volumes compose derived from
    the project (`my-docker-<stack>_<volume>`); every reference to the old folder or project in `custom/` (`name:`,
    `container_name`, labels, paths, the stacks' README, `custom/projects.md`). A volume with its own `name:` or
    `external: true` is not derived from the project: it and its references stay as they are;
  - the fix commit, on a work branch of `custom/` (the product's flow of `custom/`): the folder renamed to
    `my-dockers/` with its history, `name: my-dockers-<stack>` and the other references, `my-dockers/*/data/` added to
    `custom/.gitignore` with the old line kept (it still guards what a stopped stack leaves);
  - the carry, in the checkout: the copy of main made again; the old project stopped (stop, never down or rm); each
    derived volume copied into `my-dockers-<stack>_<volume>`, created with the labels compose expects before any
    start, owners and modes kept, then checked equal (files and bytes); then every file git does not track in
    `custom/my-docker/<stack>/` (`.env`, `data/`, any other) moved to `custom/my-dockers/<stack>/`;
  - an active stack: its images pulled, then started by `/my-docker` (a failed pull starts it with the local images,
    named); a stack that was stopped stays stopped;
  - the proof: `bash scripts/my-docker.sh status` shows each active stack `up` in `my-dockers-<stack>`, every old
    volume still listed; the Execution block records each stack as carried, started, or stopped with its reason;
  - no promotion: the request ends with the fix commit to be taken into `developer` of `custom/` by the person's merge;
    `/promote main custom` carries it to `main` later.
- BR-8: Nothing of the person's data is deleted, by the fix or the core: no old volume, container, network or image, no
  `.env` or `data/` file; the legacy folder goes only when empty. Nothing is overwritten: a target that exists in
  `custom/my-dockers/<stack>/`, or a `my-dockers-<stack>_<volume>` with content the request did not carry, stops that
  stack. A stack whose data cannot be carried (a volume driver other than `local`, too little disk, a copy that differs,
  a stack in both folders, a volume another project uses) stops the fix for that stack with the reason: checked before
  its old project stops when it can be; found after, its old containers start again if they ran, its files stay in the
  legacy folder, the partial new volume is kept and named. The other stacks go on.

## 4. Acceptance criteria

- AC-1: Given the core, when `grep -rn 'my-docker/\|my-docker-<stack>' workspace/` runs, then it matches only the
  changelog, the legacy handling of BR-2 to BR-4 and their tests.
- AC-2: Given `aiwp new` with a local skeleton of `custom/`, then `custom/my-dockers/README.md` exists,
  `custom/.gitignore` holds `my-dockers/*/data/`, and no `custom/my-docker/` exists.
- AC-3: Given a workspace whose `custom/` holds `my-docker/postgres/`, when `aiwp update` runs, then no
  `custom/my-dockers/` exists after it, `custom/.gitignore` is unchanged, and the output holds an `attention:` line
  naming `aiwp docker-fix`.
- AC-4: Given `custom/my-dockers/redis/compose.yaml` with `name: my-docker-redis`, when
  `my-docker.py check <custom> redis` runs, then it fails naming the expected `name: my-dockers-redis`; with
  `name: my-dockers-redis`, it prints `ok: redis`.
- AC-5: Given a copy of main holding only `my-docker/redis/` with `name: my-docker-redis` and the checkout holding
  `custom/my-dockers/redis/.env`, when the copy is made again and `my-docker.sh up redis` runs with the fake docker,
  then the copy's `my-docker/redis/data` links to `../../../../custom/my-dockers/redis/data`, and compose is called
  with `-p my-dockers-redis`, `--env-file` of `custom/my-dockers/redis/.env` and the copy's compose file.
- AC-6: Given the fake docker lists the volume `my-docker-postgres_pgdata` and no `my-dockers-postgres_pgdata`, when
  `up postgres redis` runs, then `postgres` is refused naming `aiwp docker-fix`, `redis` starts and the exit is 1; given
  `custom/my-docker/redis/.env` and no `custom/my-dockers/redis/.env`, `redis` is refused the same way.
- AC-7: Given a clone of `custom/` whose branch changes `my-docker/redis/compose.yaml`, when the gate runs, then it
  refuses naming `aiwp docker-fix`; given a branch that renames `my-docker/` to `my-dockers/`, that check passes.
- AC-8: Given `custom/my-docker/` holding `postgres/` and `redis/` and `custom/` on a clean `developer`, when
  `aiwp docker-fix` runs, then the exit is 0, `index show docker-fix-my-dockers` gives `to-do`, `ready` true and one
  step of effort `high`, its file names both stacks, the new commit of `custom/` holds only that file and its entry,
  `index check` passes, and the fake docker recorded no call.
- AC-9: Given AC-8 done, when `aiwp docker-fix` runs again, then the exit is 0 and no commit is added. Given no legacy
  folder; or `custom/` on `main`; or `requests/index.json` changed; or the request in `dev` with the legacy folder
  present: the exit is 1, the reason named, and `custom/` unchanged. Given an unknown option: the exit is 2.
- AC-10: Given the recorded request, then it holds the `**Session:**` line, each obligation of BR-7 and BR-8, and no
  line starting with `/` or `*`.
- AC-11: Given a test installation with an active legacy stack whose volume `my-docker-<stack>_data` holds a file, when
  the recorded request runs there by `/request`, then `my-dockers-<stack>_data` holds the same file, the old volume
  still exists with it, `status` shows the stack `up` in `my-dockers-<stack>`, and its branch holds one fix commit.

## 7. Out of scope

- Renaming the skill `/my-docker` or the scripts `my-docker.sh` and `my-docker.py`.
- Any promotion of `custom/` by the fix; `/promote main custom` stays the person's.
- Removing the old volumes, containers, networks, images or the old `.gitignore` line: their cleanup is the person's.
- The fix done by the script alone (Docker commands, file moves, commits of the stacks in `aiwp docker-fix`), and
  `aiwp update` recording or running the fix by itself.
- Volumes with their own `name:` or `external: true`; the stacks of `projects/`, of `docker/` and of `/run-tools`.

## 11. Steps and effort

### step1: the folder custom/my-dockers/ in the core

Why: the new name and the window are usable and provable alone, with no command of the fix; a new workspace gets the
plural at once. Covers: BR-1, BR-2, BR-3, BR-4, AC-1 to AC-7. Effort: high (the installer `aiwp.sh`, the gate).

### step2: aiwp docker-fix and the request it records

Why: an installed workspace moves its stacks only once its core knows the new name, and the fix carries the person's
data. Covers: BR-5, BR-6, BR-7, BR-8, AC-8 to AC-11. Effort: high (the installer, the data of the person's volumes).

## Assumed decisions

- Open: the names of the skill and scripts. Decided: `/my-docker`, `my-docker.sh` and `my-docker.py` keep them.
  Reason: the owner asked about the folder only; a renamed skill changes what the person types.
- Open: where the template lives and the request's name. Decided: `templates/docker-fix-request.md`,
  `docker-fix-my-dockers`. Reason: the core's templates hold the request formats.
- Open: whether `aiwp docker-fix` commits the request. Decided: it commits it as the transition commit
  `chore(requests): add`, checked by index shape. Reason: an uncommitted `requests/index.json` blocks the other moves
  of the index in `custom/`.
- Open: what holds a stack in the window. Decided: BR-4 judges the data (an old volume or an old `.env` or `data/`),
  not the folder. Reason: a stack with no data starts at once, and one with data never starts on new empty volumes.
- Open: a failed pull, and stacks stopped before the fix. Decided: start with the local images, named; a stopped stack
  stays stopped. Reason: the owner named the active stacks only; nothing is lost.
- Open: acceptance criteria. Decided: AC-1 to AC-11, derived from the BRs. Reason: the ideas bring only the rules.

## Open points

- Between the carry and the person's merge, `custom/my-dockers/<stack>/data/` is not ignored by git yet (the line
  `my-dockers/*/data/` arrives with the fix commit), so `git status` of `custom/` shows it. Proposal: accept it, since
  commits in `custom/` go by path and the window ends at the merge; the alternative, merging the fix commit before the
  carry, keeps the stacks down until the person's merge, against "bring them up again" before the commit.
- The owner's order puts the fix commit "once done"; here it reaches `developer` of `custom/` only through the person's
  merge at the end of `/request`, as the product's flow of `custom/` requires, never by the agent itself.

## Execution — 2026-12-12, merged into developer

A loose request of `/caw-request`, run in the clone `2026-12-10-my-dockers-folder` (branch `fix/my-dockers-folder`),
target `product`, with no rules specific to the maintenance (the owner's answers).

- step1, the folder `custom/my-dockers/` in the core (effort high): `b77b29b fix(scripts): custom/my-dockers/, the
  plural home of the container stacks`; `cdf97bc docs(requests): the to-do requests name custom/my-dockers/`. The
  legacy name is defined once in `my-docker.py`, `aiwp.sh`, `custom-repos.sh` and `aiwp-gate.sh`; a copy of main made
  by an older core, whose `data` link still points to the old folder, is made again; `docker volume ls` failing
  refuses the stack rather than guessing; the README title is "# My Dockers".
- step2, `aiwp docker-fix` and its request (effort high): `2368632 feat(scripts): aiwp docker-fix records the request
  that moves the stacks`. The logic is `workspace/scripts/docker-fix.sh` (shell, reusing `index_commit` and
  `index_push` of `lib/index-driver.sh`), the legacy stacks listed by the new read-only `my-docker.py legacy`, the
  text in `workspace/templates/docker-fix-request.md` (eight business rules, seven acceptance criteria); a re-run
  pushes a transition commit an earlier run left unpushed; no secret scan of the generated request (core template and
  folder names only, and the scan needs Docker, which BR-5 rules out).
- Decisions: the open points of the architect accepted as proposed (the carried `data/` shown by `git status` of
  `custom/` until the person's merge; the fix commit reaches `developer` of `custom/` only through the person's
  merge). The skill `/my-docker` and the scripts `my-docker.sh`/`my-docker.py` keep their names.
- Deviations: none from the business rules.
- Acceptance criteria:
  - AC-1 proven: `git grep` of the old folder and project in `workspace/` matches only the legacy handling, its tests
    and the paths named after the scripts that keep their names.
  - AC-2 proven: `test-aiwp.sh` `test_new_layout_and_modes`.
  - AC-3 proven: `test-aiwp-update.sh` `test_update_with_the_old_folder_writes_no_second_one`.
  - AC-4 proven: `test_my_docker.py` `test_ac4_the_old_name_fails_and_the_new_one_holds`.
  - AC-5 proven: `test-my-docker.sh` scenario AC-5, `test_my_docker.py`
    `test_ac5_a_legacy_copy_runs_as_the_new_project_with_the_checkout_env`, `test-custom-repos.sh`
    `test_main_copy_of_a_legacy_main_links_to_the_new_folder`.
  - AC-6 proven: `test-my-docker.sh` scenario AC-6, `test_my_docker.py` `test_ac6_*`.
  - AC-7 proven: `test-aiwp-gate.sh` `test_gate_of_custom_refuses_a_change_under_the_old_folder`.
  - AC-8 proven: `test-docker-fix.sh` `test_ac8_records_commits_and_pushes`.
  - AC-9 proven: `test-docker-fix.sh` `test_ac9_*`, `test-aiwp.sh` `test_docker_fix_command`.
  - AC-10 proven: `test-docker-fix.sh` `test_ac10_request_text`.
  - AC-11 pending: it needs real Docker in a test installation (a legacy stack with a named volume holding a file,
    `aiwp docker-fix`, then `/request docker-fix-my-dockers`); it also confirms whether compose takes the new volume
    with the two labels the template names (`com.docker.compose.project`, `com.docker.compose.volume`).
- Checks, read from the execution record of the clone: the suites of `test_my_docker.py`, `test-my-docker.sh`,
  `test-custom-repos.sh`, `test-aiwp.sh`, `test-aiwp-update.sh`, `test-aiwp-gate.sh`, `test-docker-fix.sh`,
  `test-check-workspace.sh` passed whole (level 2); the product gate's proof
  (`bash tests/check.sh --part product --base origin/developer --i18n-pending`) passed; shell, python and markdown
  lint passed; the test installation (`bash tests/test-install.sh`, level 2, run by the owner in a terminal) passed.
- QA at the merge (`qa`, claude-opus-5-5, effort high, no mutation): no BLOCKER; its WARNING is AC-11 unproven, left
  pending by the owner's decision to merge before the real-Docker test; its FIX, four obligations of the template the
  AC-10 test did not assert, applied in `ba994b9 test(scripts): the request text test checks every obligation of the
  carry`.
- Warnings: none.
- Left: AC-11; the translations of `workspace/README.md`, `workspace/docs/overview.md` and `workspace/docs/usage.md`
  in `i18n/`, reported as pending.
