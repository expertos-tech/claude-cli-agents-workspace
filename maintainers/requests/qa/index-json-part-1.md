# Functional request: index-json, part 1 of 5: the index script, its schema and its structured merge

**Project:** claude-cli-agents-workspace

This prompt is a development environment; our only concern is the security of the data.

**State:** ready. **Design:** `maintainers/plans/index-json.md` (decisions D-1 to D-30). **Source:** the owner,
2026-12-05 and 2026-12-06. **Where it runs:** the work clone of branch `feat/index-json`, opened by this part; parts 2
to 5 (`index-json-part-2.md` to `index-json-part-5.md`) run after it in the same clone and branch (BR-1).

## 1. Objective

Request status lives today in Markdown tables and prose that scripts and skills read and edit as text, and that have
already drifted. This part builds, in the product, the one script that owns an `index.json` per collection folder
(requests, plans, archive): its schema, its queries, its moves, its check and the structured merge of the index. No
skill, flow or collection uses it yet: parts 2 to 4 do.

## 3. Business rules

### Running the five parts

- BR-1: Five parts, chained, each run in its own session only to keep the session's context clean. Part 1 opens the
  work as any request (`start`, then the clone of `feat/index-json` with `--request`). Parts 2 to 5 run each after
  the previous one is done, in the same clone and branch, never with `start` or a clone of their own: their session
  reuses the clone (`open feat/index-json` with no `--request`) and moves its part from `maintainers/requests/` to
  `maintainers/requests/doing/` in the work branch (a pure rename plus the Status of its README row, one commit of the
  branch), as `git-flow-2.md` lives in `doing/` of `feat/git-flow`. No part enters `developer` alone: the five enter
  together, by one `/caw-merge`, after part 5.
- BR-2: The clone opens from `origin/developer` and at once merges `origin/feat/git-flow` (fetched from `origin`, never
  from a local path, with a merge message of its own). Before each stage of every part it fetches and merges
  `origin/feat/git-flow` again (the git flow is in its final homologation, and `git-flow-2.md` still changes it) and
  `origin/developer`. Once the git flow is on `developer` (`git-flow.md` no longer in `maintainers/requests/doing/` of
  `origin/developer`), it merges only `origin/developer`.
- BR-3: MANDATORY: the `/caw-merge` of this work runs only once the git flow is on `developer` (the test of BR-2).
  A rule of this request only, for the session: nothing of the workspace (skill, script, hook) changes for it. When
  part 5 ends, the session shows, in a highlighted board, that `/caw-merge` must not run until the git flow is on
  `developer`. When the owner then says to go on, the session merges `origin/developer` into the branch again,
  resolves the conflicts, tests the difference, and only then shows the warnings board of part 5. This is the owner's
  exception of 2026-12-06 (D-27) to D-14 of the plan: the work goes on without waiting for the end of the git flow's
  homologation, and nothing of `feat/git-flow` reaches `developer` through this work.
- BR-4: Every part is written on the code of the git flow as `feat/git-flow` has it, its part 2 (`git-flow-2.md`)
  included: its commands, its version commit, its cycle close, its lock and log per repository, the two tag series of
  the maintenance (`vX.Y.Z`, `vmX.Y.Z`), its testing rules (a stage tests only its difference; the suite of the
  difference runs at `/caw-merge`) and the route of a finding of a promotion. A behavior of the git flow that changes
  during its homologation is followed by the part that touches it. This work changes nothing of the git flow beyond
  what its rules say.

### The script

- BR-5: One script in the product, `workspace/scripts/index.py` (assumed decision), standard library only, serves the
  product and the maintenance: `bash scripts/aiwp-cmds.sh index <command>` in the product and
  `bash tests/caw-work.sh index <command>` here pass it the root of the data (`custom/` or `maintainers/`) and add no
  logic. Commands: `list`, `show`, `find`, `next`, `add`, `set`, `move`, `drop`, `archive`, `history`, `check`, and
  the merge driver of BR-10. A name is accepted with or without `.md`, and with or without its kind when only one
  item has it (plan "Identidade").
- BR-6: One `index.json` at the root of each collection folder (requests, plans, archive), with `version` and `items`.
  Only the script writes it: indented, one field per line, items sorted by `kind` and `name`. The schema
  `workspace/scripts/index.schema.json` (assumed decision), next to `git-flow.json`, is read by the script, which
  validates the subset it uses (types, enums, required fields).
- BR-7: Statuses, folders and fields are the plan's ("Status e pastas", "Campos"): requests `to-do`, `doing`, `dev`,
  `qa`, `main`; plans `planning`, `promoted`; the archive's `requests/`, `plans/` and `dropped/`. A move changes the
  file's folder and its entry in the same operation: `status`, `path`, `since`, and one `history` entry
  `{"at": "<UTC, YYYY-MM-DDTHH:MM:SSZ>", "event": "status" | "step" | "effort", "from": ..., "to": ..., "step": ...}`
  (`step` only for the last two events; assumed decision). A transition the plan does not allow is refused.
- BR-8: `next` follows "Dependências e o `next`" of the plan (D-16): within a group, eligibility (`to-do`, `ready`,
  the `required` satisfied, no `notWith` in `doing` either way), then `round`, `priority`, the `suggested`,
  `created`, `name`. `find` searches `name`, `summary` and `keywords`, one line per item
  (`kind:name  status  path  summary`); with no result it greps the indexed files and says so. `show` prints the index
  fields above the file. `history <name> --git` adds the commit of each move.
- BR-9: `check` verifies the invariants of the plan's "Markdown e validações" and nothing else: every entry has its
  file and every file of the collection its entry; folder matches status; `kind` + `name` unique, archive included;
  every reference resolves; the schema; the last status change is an allowed transition; no cycle in the `required`;
  the step ids of the `.md` and of the index match for requests not delivered. Every write of the script runs it: a
  write that would break it is refused and nothing is written.
- BR-10: The structured merge is a git merge driver of the script (assumed decision), declared for `index.json` in the
  `.gitattributes` of each repository that holds an index (this repository; `custom/` in the product) and configured
  in a clone's git config by the scripts that open or prepare a clone. It takes the three states git gives (common
  base, destination, source), matches records by `kind` + `name`, applies only each side's changes, takes a
  transition (`status`, `path`, `since`, `history`) as one unit, and stops on incompatible changes, naming the records
  and fields, for the human. Its result passes `check`. Git falls back to a plain text merge, with no error, when the
  driver is not configured: so a flow merge of a branch that changed an index first checks that the driver is
  configured, and `check` runs after the merge.
- BR-11: Every operation is idempotent and checks the state before acting: run again after an interruption, it
  completes what is missing or undoes what was left half done, never duplicating an entry or overwriting another
  session's change (plan "Retomada e integridade").

## 4. Acceptance criteria

- AC-1: Given a collection with items in every status, when `list`, `show`, `find` and `next` run, then they return
  the expected lines; `next` honors `required`, `notWith` both ways, `round`, `priority`, `suggested` and `created`,
  per group.
- AC-2: Given an allowed `move`, then the file is in the folder of its status and `path`, `since` and `history` follow;
  given a transition not allowed, then it is refused and nothing is written.
- AC-3: Given an `index.json` changed by hand that breaks one invariant of BR-9 (one case per invariant), when `check`
  runs, then it names the broken invariant and exits non-zero.
- AC-4: Given two branches that changed different items, or different fields of one item, of the same `index.json`,
  when they are merged with the driver configured, then both changes are in and `check` passes, with or without a text
  conflict; given the same field changed in two ways, a record changed on one side and archived on the other, or two
  different transitions of one item, then the merge stops naming the records and fields.
- AC-5: Given a clone with no driver configured, when the flow merges a branch that changed an index, then it refuses
  before merging and names the missing configuration.
- AC-6: Given an operation stopped between the move of the file and the write of the index, when it runs again, then
  it completes, with no duplicated entry.
- AC-7: `bash tests/caw-work.sh index list` at the root and `bash scripts/aiwp-cmds.sh index list` in a test
  installation return what the script returns for the same root of data.

## 7. Out of scope

- Any skill, flow, rule or collection using the script: parts 2 to 4. The migration of `maintainers/`: part 4.
- The plans `index-everywhere` and `scripts-no-copy`; the plan `flow-dry-run`, to be discarded (no `--dry-run`).
- A deny rule on editing `index.json` (improvement I-1, not accepted).

## 11. Steps and effort

| Step | Profile | Effort | Why |
| --- | --- | --- | --- |
| 1. The script and its schema: queries, moves, `history`, `check`, the wrappers of BR-5, with scenario tests | developer | high | The single writer of the state of every request |
| 2. The merge driver, its configuration by the clone scripts and the refusal without it, with scenario tests | developer | high | Concurrent changes of the state, a silent fallback of git |

The subagents of each step run with the step's effort, passed in the call.

## Assumed decisions

- Open: the script's name and the schema's place. Decided: `workspace/scripts/index.py`, subcommand `index`;
  `workspace/scripts/index.schema.json`, next to `git-flow.json`. Reason: a new folder of the core would change the
  install's inclusion list for one file.
- Open: the format of `history`. Decided: the one of BR-7, UTC to the second. Reason: `/request --status` computes
  durations from it (part 2).
- Open: the mechanism of the structured merge. Decided: a git merge driver with the checks of BR-10. Reason: git calls
  it whenever both sides changed the file, even with no text conflict; its silent fallback is closed by the checks.
- Open: acceptance criteria. Decided: AC-1 to AC-7, derived from the BRs. Reason: the plan gives only the rules.
- Open: `plans-and-requests-branch` and `merge-queue` (both change `/merge` and `/caw-merge`) before this work, as the
  plan assumed. Decided: not waited for; whichever merges second adapts to the other. Reason: the owner's exception
  of D-27.

---

## Execution — 2026-12-07, merged into developer with parts 2 to 5

- **Done:** `workspace/scripts/index.py` with its schema, queries, moves, history and check (9d956ae); the merge driver
  of `index.json`, refused without it (c728b0f). The clone of `feat/index-json` ran the five parts one after the other
  (BR-2, D-27); the git flow reached `developer` before this merge (BR-3: the highlighted board shown, the owner said
  to go on, `origin/developer` merged again).
- **Acceptance criteria:** AC-1 to AC-7 proven by `workspace/scripts/tests/test_index.py` (Queries, Check, MergeDriver,
  the interrupted moves), `workspace/scripts/tests/index/test-index.sh`, the gate's and the clone's driver tests and the
  two wrappers' tests (the qa of the merge traced each one); `suggested` and `created` of `next` proven only together
  (W-12 of part 5, accepted).
- **Warnings:** its board: W-4 request `guard-merge-driver-config.md`; the rest in the branch's history.
- **Checks:** the merge of this work ran by the owner's mandatory rule of 2026-12-07 (in the session of part 5): the
  same steps as `/caw-merge`, every blocking step kept, with a cache on every suite so no suite ran twice for the same
  inputs: `bash tmp/merge-check/merge-check.sh --base origin/developer` (git-ignored, temporary: `tests/check.sh
  --part product --base origin/developer --i18n-pending`, the product suites cached by `workspace/scripts/check-ledger.sh`,
  plus caw-layers, the index check, a personal-path scan and each maintenance suite of `tests/check.sh` cached by the
  content of its inputs) PASS on ea9f178; the qa of the merge (no BLOCKER), the review (APPROVE) and a focused review
  of d455882 and 2d3a8c5 (APPROVE). The run on the commit phase 2 merges is named on the closing board of part 5.
