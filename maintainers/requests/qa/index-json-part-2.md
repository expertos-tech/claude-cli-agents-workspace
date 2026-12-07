# Functional request: index-json, part 2 of 5: the product's requests and plans on the index

**Project:** claude-cli-agents-workspace

This prompt is a development environment; our only concern is the security of the data.

**State:** ready. **Design:** `maintainers/plans/index-json.md` (decisions D-1 to D-30). **Source:** the owner,
2026-12-05 and 2026-12-06. **Where it runs:** the clone and branch of part 1 (`feat/index-json`), after part 1 is
done; BR-1 to BR-4 of `index-json-part-1.md` hold.

## 1. Objective

The product's skills and rules that write, run, list and drop requests and plans ask the index script of part 1 and
stop reading or editing status, paths and tables in Markdown. The steps of a request carry their model, effort and
status in the index, and two `--status` views tell what exists and what the running session is doing.

## 3. Business rules

- BR-1: `/draft-prompt` and `/new-request` create the item with the script (`add`) and write its fields (`set`):
  `summary` and `keywords` in the file's language (D-15), `focus`, `criticality`, `priority` (proposed from the
  criticality), `type`, `round`, `after` and `notWith` (the order `required` or `suggested` asked, the reason of a
  `required` written in the request as "Depends on"), `plan`, `steps`. Writing its request makes the plan `promoted`,
  with the request's name. `rules/request-writing.md` opens this exception to "never run commands", only for these
  calls of the script.
- BR-2: Section 11 of `templates/request.md` stops being a table: one `### stepN: <what it delivers>` per step, with
  why and the BR and AC it covers; model, effort and status live only in the index (D-11). Default `claude-opus-5-5`,
  `medium`; `/new-request` proposes another model or effort step by step with a one-line reason, in one question in
  the decision format with all the proposals, and writes only after the person confirms (D-12; the table of the plan's
  "Etapas, modelo e esforço"). `haiku` never for code; Fable never (only the person, by `/model`).
- BR-3: `rules/models.md` holds per step: the main session keeps its model; a step with another model runs in a
  subagent of the step's profile with that model and effort; the effort ladder raises the step's effort through the
  script, and `history` records it.
- BR-4: `/request` runs from the index: it resumes at the first step not `done`, records the start and end of each step
  and each effort raise (`history`, with time) in the work, refuses a `required` still pending naming it, and runs a
  `suggested` out of order with a one-line warning.
- BR-5: `/new-request --status` (`--doing`, `--open`, `--done`, `--archive <days>`) and `/request --status` show what
  the plan's sections of the same names say, read-only, each datum saying where it comes from. A request in `doing` is
  never offered to run: `<name> in progress: <work>`. `--archive` with no days is refused.
- BR-6: `/draft-prompt --drop <name> [reason] [--by <name>]` and `/request --drop <name> [reason] [--by <name>]`, as
  the plan's "Descartar: `--drop`": the move to the archive's `dropped/` is a transition commit in `custom/`; the
  reason, the `--by` and the references moved to the substitute go in a second commit of `custom/` right after
  (assumed decision); nothing is asked. A request in `doing` with its clone open, in `dev`, `qa` or `main`, or a plan
  `promoted`, is refused with the reason.
- BR-7: `/archive [--plans|--requests] [--days N]`, as the plan's "Arquivo": only when asked, default 7 days, the list
  shown first, one commit; nothing to archive: it says so and commits nothing. The archive's `README.md` says that
  nothing there is read unless the person asks.
- BR-8: The `.md` of `custom/` lose what the index holds (plan "Markdown e validações"): the tables of
  `custom/requests/README.md` and `custom/plans/README.md` (only the behavior stays), and the header lines `**State:**`,
  `**Project:**`, `Status:`, `Criticality:` of the items. A new read rule `workspace/rules/index.md`: ask the script,
  never list a collection folder or read a whole `index.json`; whoever works on the script, the schema or a broken
  index reads the files. `rules/git.md` "Requests" and `AGENTS.md` "Reference" point to it.
- BR-9: `session-title.py` and `session-rename.py` find the request through the script instead of trying folders.
- BR-10: `workspace-import.py` creates the imported requests through the script. `setup-claude.sh` adds
  `aiwp-cmds.sh index` to the generated permissions. No empty index is installed (D-5) and no migration of `custom/` is
  written (D-22).

## 4. Acceptance criteria

- AC-1: Given ideas, when `/new-request` writes a request from a plan, then the request's entry holds every field of
  BR-1, the plan's entry is `promoted` with the request's name, and `check` passes.
- AC-2: Given a request whose steps are a test and a script, when `/new-request` proposes models and efforts, then no
  step with code is offered `haiku`, the proposals come in one question, and nothing is written before the answer.
- AC-3: Given a request with step 1 `done`, when `/request` runs it, then it starts at step 2 and `history` gets the
  start and end with time; given a `required` pending, then it refuses naming it.
- AC-4: Given items in every status, when each `--status` view runs, then it lists what BR-5 says and moves nothing;
  `/request --status` with no step done says "no basis yet" for the forecast.
- AC-5: Given a request in `to-do`, when `/request --drop` runs with a reason and `--by`, then the file and the entry
  are in the archive, the references point to the substitute, and nothing was asked; given one in `doing` with its
  clone open, then it is refused.
- AC-6: Given a plan `promoted` 8 days ago, when `/archive --plans` runs, then it is listed and moved in one commit;
  given nothing old enough, then nothing is committed.
- AC-7: Given a running request, when the session title hooks run, then they find it through the script.

## 7. Out of scope

- `/merge`, `/promote`, `/bugfix`, `open --request` and `close --discard` on the index: part 3. The maintenance: part 4.
- Measuring how well `/new-request` guesses model and effort (a later step of the plan).
- Splitting a request into parts by `/new-request`: `new-request-split-parts.md`.

## 11. Steps and effort

| Step | Profile | Effort | Why |
| --- | --- | --- | --- |
| 1. `/draft-prompt`, `/new-request`, the template, `request-writing.md`, `models.md` per step (BR-1 to BR-3) | developer | medium | Skill and rule text over a script that exists |
| 2. `/request` from the index, the two `--status`, `--drop`, `/archive`, `index.md`, the `.md` cleanup, the session hooks, the import and the permissions (BR-4 to BR-10), with scenario tests | developer | high | Hooks, drops and the archive move the state |

The subagents of each step run with the step's effort, passed in the call.

## Assumed decisions

- Open: where the reason and `--by` of a drop go in the product, where `custom/` has one branch. Decided: a second
  commit of `custom/`, right after the transition commit. Reason: the transition commit stays a pure move.
- Open: acceptance criteria. Decided: AC-1 to AC-7, derived from the BRs. Reason: the plan gives only the rules.

---

## Execution — 2026-12-07, merged into developer with parts 1, 3 to 5

- **Done:** `/draft-prompt` and `/new-request` write through the index (b46cd1c); the session hooks and the import find
  and create requests through it (4c9c862); `index progress`, `eligible`, `aiwp-cmds.sh drop` and `archive` (da01c76);
  `/request`, `--status`, `--drop` and `/archive` on the index (30f51a2).
- **Acceptance criteria:** AC-3, AC-5, AC-6, AC-7 and the script side of AC-1, AC-2, AC-4 proven by `test_index.py`,
  `test-index.sh`, `test-aiwp-cmds.sh` (drop, archive), `test_session_title.py`, `test_session_rename.py`,
  `test_workspace_import.py`; the skill behaviour of AC-1, AC-2 and the views of AC-4 by the end-to-end run of part 5
  BR-2 only (not testable by a script).
- **Warnings:** in part 5's boards: W-5, W-6, W-10 accept; W-7, W-9 fix; M-1 fix (d455882).
- **Checks:** the merge of this work ran by the owner's mandatory rule of 2026-12-07 (in the session of part 5): the
  same steps as `/caw-merge`, every blocking step kept, with a cache on every suite so no suite ran twice for the same
  inputs: `bash tmp/merge-check/merge-check.sh --base origin/developer` (git-ignored, temporary: `tests/check.sh
  --part product --base origin/developer --i18n-pending`, the product suites cached by `workspace/scripts/check-ledger.sh`,
  plus caw-layers, the index check, a personal-path scan and each maintenance suite of `tests/check.sh` cached by the
  content of its inputs) PASS on ea9f178; the qa of the merge (no BLOCKER), the review (APPROVE) and a focused review
  of d455882 and 2d3a8c5 (APPROVE). The run on the commit phase 2 merges is named on the closing board of part 5.
