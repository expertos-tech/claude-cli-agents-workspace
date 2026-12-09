# A home for general containers: `custom/my-docker/` and `/my-docker`

**Session:** rq-my-docker | rq-docker-stacks

This prompt is a development environment; our only concern is the security of the data.

Plan: `my-docker` (`maintainers/plans/`), decisions D-1 to D-5 and the answers to the merge review (W-1 to W-6).
It is longer than a usual feature request because it joins four linked parts (the folder, the skill, the installer
message, the import), each needed by the incident that started it.

## 1. Objective

Give the person's general containers (shared services and third-party images, such as Postgres, Redis or Kafka used
by several projects) a standard folder, `custom/my-docker/<stack>/`, and a skill, `/my-docker`, that lists, starts
and stops them. `/import-workspace` brings the stacks of an older workspace into it, and a folder that is not empty
at install time is reported clearly.

## 3. Business rules

- BR-1: `aiwp new` and `aiwp update` give `custom/` a `my-docker/` folder with a README that states the rules of a
  stack, left uncommitted for the person; an existing folder or README is never overwritten; the line
  `my-docker/*/data/` goes into `custom/.gitignore` only when missing. The rules also go into the workspace rules
  (layout and host ports). A new stack is written by Claude in a session by these rules; there is no scaffold
  command.
- BR-2: A stack is `custom/my-docker/<stack>/` with its own compose project, `my-docker-<stack>` (assumed decision);
  its filled `.env` lives in the stack folder, `custom/my-docker/<stack>/.env`, written by `/local-env` and ignored by
  `custom/.gitignore`.
- BR-3: A stack never mounts an absolute host path: a bind mount is relative and inside its stack folder; a new stack
  keeps data in named volumes; data of a bind mount (imported stacks only) lives in `<stack>/data/`.
- BR-4: A stack's host ports follow the POC rule (>= 20000, the conventional port + 20000 when it fits) (assumed
  decision) and are listed in the host ports table of `custom/projects.md`.
- BR-5: `/my-docker` lists the stacks with checkboxes, starts the ticked ones and, with `--down`, stops them, keeping
  volumes and images (assumed decision); it reuses the logic of `/run-tools` (busy port, missing configuration,
  Docker network guard, image rollback), shared with it, never copied. A stack that breaks BR-3 is refused with the
  reason; the others start.
- BR-6: The installer and `aiwp new` accept only an empty folder; when it is not empty, the message stands out and
  shows the folder, the entries found in it and what to do (empty it or pick another folder).
- BR-7: In `/import-workspace`, a candidate (C-n) that is not a repository and whose top file is a compose file gets
  the answer `my-docker`, offered before the POC round; one the new workspace already has as a tool of `tools/` is
  left out. A stack taken goes to `custom/my-docker/<stack>/`: each bind mount into the older workspace becomes a
  relative path inside the stack folder, its content copied, by the rule of references of the plan
  `migration-references`; a bind mount outside the older workspace follows the links questions (L-n).
- BR-8: A port of an imported stack outside BR-4: the import shows the port, the new one (conventional + 20000) and
  every reference to the old one it finds in `custom/` and `projects/` (file and line), and asks: (1) remap the ports
  and update the references (recommended), (2) only remap the ports, (3) leave the Docker configuration unchanged
  (not recommended). References in `custom/` are updated by the import; those inside a project by the same rule of
  references, in that project's normalization.

## 4. Acceptance criteria

- AC-1: Given a new workspace, when `aiwp new` ends, then `custom/my-docker/README.md` exists, uncommitted; given an
  older workspace with its own `custom/my-docker/README.md`, when `aiwp update` ends, then that file is unchanged.
- AC-2: Given a stack with a bind mount to an absolute path, when `/my-docker` starts it, then that stack is refused
  naming the mount, and another valid stack ticked with it starts.
- AC-3: Given a valid stack whose port is busy, when it is started, then it is refused naming the port, as in
  `/run-tools`.
- AC-4: Given a stack that is up, when `/my-docker --down` stops it, then its containers stop and its volumes and
  images remain.
- AC-5: Given a target folder holding `projects/` and `.history/`, when the installer or `aiwp new` runs, then it
  stops with a highlighted message naming the folder and both entries, and nothing is created.
- AC-6: Given an older workspace with a folder holding only a Postgres compose that mounts `<old>/pocs-and-tools/pg/data`,
  and an observability compose, when it is imported and the Postgres candidate is answered `my-docker`, then
  `custom/my-docker/<stack>/` holds the compose with the mount relative to `data/` and the data copied, the folder is
  not offered again as a POC, and observability is not brought.
- AC-7: Given that Postgres publishing 5432 and a POC whose `.env.example` holds `DB_PORT=5432`, when the import runs
  and the person answers (1), then the stack publishes 25432, the POC's file holds 25432, and the summary names the
  project references left to their normalization.

## 7. Out of scope

- Warning about containers before the Docker restart, or checking the folder again after it (D-4).
- Changing `/run-tools` beyond moving its shared logic into the common module.
- The rule of references itself and the change of `/normalize-projects` and of the gate: the plan
  `migration-references`.

## Depends on

- `migration-references` (a plan; its request is not written yet): step4 uses its rule of references and the `@`
  pointer convention of the product. Set it as a `required` predecessor once its request exists.

## 8. Destination

The product, `workspace/`, and `install.sh`.

## 11. Steps and effort

### step1: the folder and its rules

Why: the layout every other step uses, created by install and update. Covers: BR-1 to BR-4, AC-1. Proofs:
`bash tests/test-install.sh`, `bash tests/check.sh --part product --base origin/developer --i18n-pending`.

### step2: the `/my-docker` skill

Why: list, start and stop, on logic shared with `/run-tools`. Covers: BR-5, AC-2 to AC-4. Proofs:
`bash tests/check.sh --part product --base origin/developer --i18n-pending`.

### step3: the message of a folder that is not empty

Why: the installer. Covers: BR-6, AC-5. Proofs: `bash tests/test-install.sh`,
`bash tests/check.sh --part product --base origin/developer --i18n-pending`.

### step4: stacks in `/import-workspace`

Why: a migration of the older workspace's stacks, with their paths and ports; it waits for `migration-references`.
Covers: BR-7, BR-8, AC-6, AC-7. Proofs: `bash tests/check.sh --part product --base origin/developer --i18n-pending`.

## Assumed decisions

- Open: how stacks group in the container console. Decided: one compose project per stack. Reason: stacks start and
  stop on their own.
- Open: the restart policy of a stack. Decided: free. Reason: with no absolute bind mount, a restart recreates no host
  folder.
- Open: the host ports of a stack. Decided: the POC rule. Reason: it already keeps stacks apart from tools and
  projects; the table of `custom/projects.md` keeps them unique.
- Open: what `--down` removes. Decided: nothing; containers stop, volumes and images stay. Reason: as `/run-tools`.
- Open: acceptance criteria. Decided: AC-1 to AC-7, derived from the BRs. Reason: the plan brings only the rules.

## Stopped

Resolved: see Execution (`tests/test-install.sh` passed on `87158a4`; step4 moved to `my-docker-import`).

Stopped on 2026-12-08, branch `feat/my-docker`, after `4a6d48c`.

- step1 (`c1ed388`) and step3 (`2244fdb`): built; the product gate passed on `4a6d48c`. Their other proof,
  `bash tests/test-install.sh`, cannot run inside a Claude Code session: the git facade judges the throwaway bare
  repository the test creates under the clone's `tmp/` as part of the clone (`in_clone` of
  `workspace/scripts/guard_flow.py`) and refuses its tag. Next: the owner runs, in a terminal, from the root,
  `bash tests/caw-work.sh run 2026-12-07-my-docker -- bash tests/test-install.sh`; with it green, both steps are
  `done`.
- step2 (`4a6d48c`): done; its proofs passed.
- step4: not started. It waits for the plan `migration-references` (still `planning`, with no request): the rule of
  references and the `@` pointer it uses do not exist yet. Next: that plan decided and its request merged, set as a
  `required` predecessor of this request, then `/caw-request my-docker` resumes here.
- Warnings board of this stage, all `fix`, in `8366b19` and `daebd4e` (product gate green on `daebd4e`): W-1
  `docker-network.py` and the start box of `assisted.md` name `/my-docker`; W-2 a stack whose `name:` is not
  `my-docker-<stack>` is refused; W-3 written and resolved bind mounts are paired by target, not by order. The
  `test-install.sh` run above also covers `ask-question-format.py` and `docker-network.py`, hooks changed by step2.

## Execution

Branch `feat/my-docker`, work `2026-12-07-my-docker`, into `developer` by the owner's `/caw-merge`.

- step1 (`c1ed388`), the folder and its rules: `ensure_my_docker` of `workspace/scripts/aiwp.sh`, called by `aiwp new`
  and at every sync of `aiwp update` (an up-to-date one too): `custom/my-docker/README.md` when missing, never over
  one that exists, uncommitted; `my-docker/*/data/` in `custom/.gitignore` only when missing, in the first commit of
  a new skeleton. `rules/rules.md` "Workspace layout", "Host ports" and "Custom layer"; the product README, overview
  and usage.
- step2 (`4a6d48c`, `8366b19`, `daebd4e`, `74449c2`), `/my-docker`: `scripts/my-docker.sh` over `my-docker.py`; the logic shared
  with `/run-tools` moved to `scripts/docker_stacks.py` (run-tools' behaviour and tests unchanged, but the moved
  names); `Stacks` among the checkbox headers of `ask-question-format.py`; the network guard reuses the point `tools`.
- step3 (`2244fdb`), the installer: a framed, highlighted message for a folder that is not empty, in `install.sh` (the
  argument, `AIWP_WORKSPACE` and both terminal questions) and `aiwp new`. The text lives in both, since `install.sh`
  runs alone from curl.
- step4: not run here. Taken out by the owner's decision at this merge into the request `my-docker-import`
  (`87158a4`, `ready` false), which waits for the request of the plan `migration-references`. Its heading stays in
  this file and its entry `pending` in the index, which keep the two the same.

Decisions taken while running: the README text is written by `aiwp.sh` (the re-executed new release runs it), not a
template file; the message of step3 adds two hints (an older workspace's work: `/import-workspace`; folders brought
back by a Docker restart: stop the old containers); a stack's compose `name:` other than `my-docker-<stack>` is
refused (W-2 below).

Acceptance criteria:

- AC-1 proven: `test_new_layout_and_modes`, `test_new_custom_from_url`,
  `test_update_gives_custom_my_docker_and_keeps_an_own_readme`, and `tests/test-install.sh` (both my-docker checks).
- AC-2 proven with a fake docker and the real `docker compose config` probe of the developer: `BindRuleTests` and
  `TopLevelPathTests` and the scenarios "absolute bind" and "../ bind" of `tests/my-docker/test-my-docker.sh`.
- AC-3 proven: `PortTests` and the scenario "busy port" with a real listener.
- AC-4 proven with a fake docker: `DownTests.test_down_stops_only` and the scenario "down" (only `stop`, never `down`,
  `rm`, `-v` or an image removal). Not run against a real Docker engine.
- AC-5 proven: `test_new_refuses_non_empty_folder` and the installer cases of
  `test_install_no_tty_takes_the_folder_from_the_environment_or_the_argument`, `test_install_empty_folder_another_path`,
  `test_install_non_empty_folder_asks_only_the_path`.
- AC-6, AC-7 pending: moved to `my-docker-import`.

Checks, from the execution record of the clone: `bash tests/check.sh --part product --base origin/developer
--i18n-pending` pass on `daebd4e`; `bash tests/test-install.sh` pass on `87158a4` and again on `230b4ba` after the merge review's fixes, run by the owner in a terminal (in
a session the git facade refuses the tag of its throwaway repository under the clone's `tmp/`: `in_clone` of
`workspace/scripts/guard_flow.py`); the unit and scenario suites of `aiwp`, `aiwp-update`, `run-tools`, `my-docker`,
`docker_stacks`, `docker_network` and `ask_question_format` pass. Phase 1 of this merge
(`bash tests/check.sh --merge --base origin/developer --i18n-pending`) runs on the commit that holds this block.

Warnings of the stage, all `fix`: W-1 in `8366b19` (`docker-network.py` and the start box of `assisted.md` name
`/my-docker`), W-2 in `8366b19` (a `name:` other than `my-docker-<stack>` refuses the stack), W-3 in `8366b19` (written
and resolved bind mounts paired by target).

Warnings of the merge review: W-1 and W-6 accepted; W-2 (a named volume's `device:` and a secret or config `file:`
refused like a bind mount), W-3 (tests of the up state and of a mount of the stack folder itself), W-4 (a test keeps
the two copies of `not_empty_message` equal) and W-5 (the question-format text names `/my-docker`) fixed in `74449c2`.

Left: `my-docker-import`; the translations of the changed READMEs and docs, at `/caw-promote qa`.
