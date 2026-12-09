# The pending panel: a new layout for the status views

**Session:** rq-status-panel | rq-panel-layout

This prompt is a development environment; our only concern is the security of the data.

## 1. Objective

Change only the layout of what `index status` prints, and of the skills that show it (`/new-request --status` and the
layer `/caw-new-request --status`), into the pending panel the owner asked for: one header line, per group two
Markdown tables with a traffic light, then the next one to run. The data stays what the index, the git refs and the wrapper's
open works already give, plus the language the wrapper passes (BR-5). It builds on the plan `new-request-status-script` and overturns its D-1 (fixed-width lines) and
D-3 (English labels).

## 3. Business rules

- BR-1: Before the tables, one line: the branch of the index with its short sha, the short sha of its remote branch as
  git holds it, with no fetch, and the legend of the traffic light: 🔵 in progress, 🔴 high, 🟡 medium, 🟢 low, ⚪ no criticality.
- BR-2: Per group (`focus`; none: `-`), two Markdown tables, each under its title in bold, an empty table left out:
  **Requests**, the ones eligible to run and the ones in `doing`; **Blocked and pending without a request**, the
  requests `next` leaves out and the plans in `planning`.
- BR-3: Both tables have the columns `| | Order | Criticality | Path | Summary |`. The first is the traffic light (🔵
  for `doing`, else by criticality). Order, each table from 1: in **Requests**, the ones in `doing` first, then the
  eligible ones in the order of `next`; in the other table, the blocked requests in today's order, then the plans by
  criticality (high first) and name. Criticality: the index's value, `—`
  when it has none. Path: the item's path; a request in `doing` shows `<name> in progress: <work>, step <current step>`
  and never a command. Summary: the index's summary; a blocked request ends with why it is left out, a plan with
  `no request`.
- BR-4: After the tables, **Next to run**: the first eligible request with its run command in a new session (the
  ones in `doing` before it named), and the plan in `planning` of the highest criticality with the command that turns it
  into a request (`/new-request <plan>`; here `/caw-new-request <plan>`).
- BR-5: The labels and titles are in the person's language: each wrapper (`tests/caw-work.sh`,
  `workspace/scripts/aiwp-cmds.sh`) reads the Claude Code setting `language` and passes it to `index status` by a new
  option; English, Portuguese or Spanish, any other English. Summaries, names and paths as the index holds them. The
  source brackets go; the line counting the other statuses stays, last.
- BR-6: `--open` shows the same panel as `--status`. `--doing`, `--done` and `--archive <days>`: the same
  header line, then one table per status with the columns `| | Name | Path | Summary | Detail |`, the traffic light
  as in BR-3, and Detail holding what the view shows today, joined by semicolons (work, clones, step and percent; the tag of
  each repository and `missing:`; `reason` and `by`). `--json` and its contract do not change.
- BR-7: The skills show the output as it came, outside a code block so the tables render, with nothing before it, and
  their "Status" section describes this layout and nothing else.

## 4. Acceptance criteria

- AC-1: Given the index of the test with eligible, blocked, `doing` and `planning` items, when `index status` runs,
  then the output is byte for byte the expected panel of BR-1 to BR-4.
- AC-2: Given `language` set to Portuguese, when `index status` runs, then every label and title is in Portuguese and
  the summaries are unchanged.
- AC-3: Given the same index, when `index status --json` runs, then the document is the same as before this change.

## 7. Out of scope

- Grouping by subject, the branch of a work in `doing`, decisions waiting for the owner with their dates, dead
  sessions and changes since the last panel: they need data the index does not hold (the plan `status-doing-branch`
  keeps the branch).
- `/request --status`, which shows the session's own work.

## 11. Steps and effort

### step1: the panel layout of index status and the skills that show it

Why: one change of output with its `--help` text and its test, the option of the two wrappers, and the two
skills. Covers: BR-1 to BR-7, AC-1 to AC-3.
Proofs: `bash tests/test-caw-work.sh` (work-clones) and
`bash tests/check.sh --part product --base origin/developer --i18n-pending` (product-scripts).

## Assumed decisions

- Open: the groups. Decided: the `focus` of today, no subject field. Reason: layout only, no new data.
- Open: criticality missing. Decided: `—` and ⚪, never inferred. Reason: no model work in the output.
- Open: the other views. Decided: BR-6. Reason: one layout for every view, same content.
- Open: language of the labels. Decided: BR-5. Reason: the owner reads the panel in their language.
- Open: summaries in the owner's language. Decided: as the index holds them (requests in English). Reason: no model
  work in the output.
- Open: the table names "Prompts" and "Blocks and pending without a prompt". Decided: **Requests** and **Blocked and
  pending without a request**. Reason: the product's terms.

## Execution

Run on 2026-12-08 and 2026-12-09 (session `rq-status-panel`, renamed `rq-done-status-panel` at the end of step1),
work `2026-12-08-status-panel-layout`, branch `fix/status-panel-layout`.

### Done by step

- step1 (developer, claude-opus-5-5, medium; done by this session, no subagent): `e3d5e7c fix(scripts): index status
  prints the pending panel, Markdown tables with a traffic light`. In `workspace/scripts/index.py`: the text of
  `status` rewritten (the index line, the panel of `--status` and `--open`, one table per status for `--doing`,
  `--done` and `--archive`, the counts line last, the labels of `LABELS` in English, Portuguese and Spanish), the
  option `--language` of `status` and the global `--plan-command`, its `--help`; `tests/caw-work.sh` and
  `workspace/scripts/aiwp-cmds.sh` pass `--plan-command` and `--language` (the `language` of their root's
  `.claude/settings.local.json`); the class `Status` of `workspace/scripts/tests/test_index.py` rewritten, and the
  scenario `test_index_status_passes_the_names_and_the_works` of each wrapper; the "Status" section of
  `workspace/rules/skills/new-request/SKILL.md` and the mapping of `.claude/skills/caw-new-request/SKILL.md`;
  `workspace/scripts/README.md` and `workspace/docs/usage.md`. `8d51205 style(scripts): index status, the lines of
  its help and tests within the width ruff allows` (the format and the line width ruff measures, emoji counted 2
  wide). `c45b9cd` step1 done in the index.
- Merge: `7825d19` merge of `origin/developer` (no conflict); `d9dbd77 docs(changelog): unreleased entries` (the
  entries of `index status` in both changelogs adjusted in place, the same `Unreleased`); `525cd28` this request to
  `dev`.
- Merge fix: `babc773 test(scripts): index status orders eligible requests by next and plans with no criticality
  last` (W-1, W-2 and W-4 of the merge's qa: the fixture gains `archive-csv`, eligible after `ledger-csv` by
  priority, and `plan-0`, a plan with no criticality; the two hand mutants that survived, the eligible rows sorted
  by name and plans with no criticality first, now fail 4 and 5 tests; the mapping of `/caw-new-request` without the
  source brackets); `4f7ea49` the request's `repos` at `babc773`.
- Merge fix after the review: `5f3c601 fix(scripts): index status says every text in the person's language, an
  explicit --language wins` (W-1 of the warnings board, the owner's `fix`, partial: the texts of `LABELS[lang]
  ['texts']` and `say`, which translates the reasons of `eligible`, the work and step of a request in `doing`, the
  Detail cells and the line of a data root with no index; the statuses and `in progress:` stay in English; the test of
  the language covers the four views and the line with no index), and the review's warning on `--language`: the
  wrappers pass the language of the settings only when the call gives no `--language` of its own (it was refused as
  given twice), with a step in each wrapper's scenario.

### Decisions taken while running

- The groups' titles carry the group: `**Requests (group <g>)**`, `**Blocked and pending without a request (group
  <g>)**`, a blank line between a title and its table so every renderer draws it.
- The index line: the branch's upstream, else `origin/<branch>`, with `--short=7`; `remote none` with neither;
  outside git `Index: not in a git repository`; a detached HEAD reads `detached`.
- A step id `stepN` is shown as it is (`, step2`), any other as `step <id>`; every step done reads `every step done`.
- In step1 the reasons of `eligible` and the Detail texts stayed in English; on the merge's warnings board the owner
  answered W-1 `fix`, partial: "the statuses may stay in English, translate all the rest". So since `5f3c601` only the
  statuses (`to-do`, `doing`, `dev`, `qa`, `main`, `planning`, `promoted`), `in progress:` (the status of `doing`, the
  board convention of `.claude/rules/process.md` step 6), the technical terms (`branch`, `clones`, `repo`, `tag`,
  `ready`, `required`, `notWith`, `step`) and what the index and git hold (summaries, names, paths, shas, tags, a
  drop's reason) stay as they are; "Requests" stays the technical term in Portuguese and Spanish.
- Plans with no criticality sort last; a cell's line breaks become spaces and its pipes are escaped.
- The language is read from `.claude/settings.local.json` of the wrapper's root only, as `docker-network.py` reads
  it; not from the user settings, so a test root never takes the machine's language.
- The merge's qa (claude-opus-5-5, high, no context of the work): no BLOCKER; W-1, W-2 and W-4 fixed in `babc773`;
  W-3 (the Detail cells and `in progress:` in English under `--language portuguese`) went to the warnings board.
- The merge's review (claude-opus-5-5, medium): APPROVE, three LOW warnings. The same language point (the board's
  W-1, fixed as above); `--language` refused when the settings hold one (fixed in `5f3c601`); the titles' `(group
  <g>)` listed as a decision while the Deviations said none (moved to Deviations below).
- An explicit `--language` of the call wins over the settings in both wrappers.

### Deviations

- The table titles carry their group, `**Requests (group <g>)**` and `**Blocked and pending without a request (group
  <g>)**` (`grupo` in Portuguese and Spanish), where BR-2 names only **Requests** and **Blocked and pending without a
  request**: with one pair of tables per group, the title says which group it is.
- The first run of the product gate on `e3d5e7c` failed in `validate` (ruff format and line width); fixed in
  `8d51205`, and both proofs ran again on it.

### Acceptance criteria

- AC-1 proven: `test_index.py` class `Status`, `test_each_view_twice_byte_for_byte` (`--status` and `--open` against
  `PANEL`, the other views against `EXPECTED`, twice each, the clock fixed; since `babc773` with an order of next
  that is not the order of names and a plan with no criticality), with
  `test_the_index_line_reads_git_with_no_fetch`, `test_left_out_reasons_and_the_commands_of_each_root`,
  `test_steps_of_a_request_in_doing` and `test_a_cell_never_breaks_its_table`.
- AC-2 proven: `test_labels_in_the_language_given` (Portuguese and Spanish labels and titles, and since `5f3c601` the
  texts of the four views in Portuguese, no English label or text left but the statuses and `in progress:`,
  summaries unchanged), `test_no_index_and_no_items` (the line with no index in Portuguese), and each wrapper's
  scenario with `language` in `.claude/settings.local.json` and an explicit `--language english` over it.
- AC-3 proven: `test_json_holds_every_item_and_ignores_the_language`; and, once in step1, the `--json` of the five
  views on the clone's real index compared with the `index.py` of `origin/developer`: the same bytes (sha256).

### Checks

- Recorded proofs (`python3 -I -B workspace/scripts/run-record.py show`): both passed on `8d51205` in step1, but the
  record kept them as run on uncommitted changes (the step's `index.json` not committed yet), so the first phase 1
  of the merge (`bash tests/check.sh --merge --base origin/developer --i18n-pending`, on `525cd28`) ran them again:
  `bash tests/test-caw-work.sh` pass, `bash tests/check.sh --part product --base origin/developer --i18n-pending`
  pass (suites 449 s), the validations PASS (66 translations pending). On `4f7ea49` (after `babc773`, a test of
  `product-scripts` only) phase 1 passed again, `product-gate` run again and `caw-work` read from the record. After
  `5f3c601` (both areas), phase 1 runs again on the commit of this block: its result is in the merge's summary.

### Warnings

- Of step1: none. Of the merge's qa: W-1, W-2, W-4 fixed in `babc773`; W-3 to the warnings board. The merge's
  warnings board: W-1 (the texts of the views under `--language`) fix, partial (statuses in English), in `5f3c601`.
  The review's two other warnings, fixed without the board: `--language` in `5f3c601`, the Deviations above.

### Left

- Nothing of this request.
