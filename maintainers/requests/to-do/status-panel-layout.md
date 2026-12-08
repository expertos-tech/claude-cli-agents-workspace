# The pending panel: a new layout for the status views

**Session:** rq-status-panel | rq-panel-layout

This prompt is a development environment; our only concern is the security of the data.

## 1. Objective

Change only the layout of what `index status` prints, and of the skills that show it (`/new-request --status` and the
layer `/caw-new-request --status`), into the pending panel the owner asked for: one header line, per group two
Markdown tables with a traffic light, then the next one to run. The data stays what the index and the wrapper's open
works already give. It builds on the plan `new-request-status-script` and overturns its D-1 (fixed-width lines) and
D-3 (English labels).

## 3. Business rules

- BR-1: Before the tables, one line: the branch of the index with its short sha, the short sha of its remote branch,
  and the legend of the traffic light: 🔵 in progress, 🔴 high, 🟡 medium, 🟢 low, ⚪ no criticality.
- BR-2: Per group (`focus`; none: `-`), two Markdown tables, each under its title in bold, an empty table left out:
  **Requests**, the ones eligible to run and the ones in `doing`; **Blocked and pending without a request**, the
  requests `next` leaves out and the plans in `planning`.
- BR-3: Both tables have the columns `| | Order | Criticality | Path | Summary |`. The first is the traffic light (🔵
  for `doing`, else by criticality). Order: the order of `next`, each table from 1. Criticality: the index's value, `—`
  when it has none. Path: the item's path; a request in `doing` shows `<name> in progress: <work>, step <current step>`
  and never a command. Summary: the index's summary; a blocked request ends with why it is left out, a plan with
  `no request`.
- BR-4: After the tables, **Next to run**: the first eligible request with its run command in a new session (the
  ones in `doing` before it named), and the plan in `planning` of the highest criticality with the command that turns it
  into a request (`/new-request <plan>`; here `/caw-new-request <plan>`).
- BR-5: The labels and titles are in the person's language (the Claude Code setting `language`, which the wrapper
  passes: English, Portuguese or Spanish; any other, English); summaries, names and paths as the index holds them.
- BR-6: `--open` shows the same panel as `--status`; `--doing`, `--done` and `--archive <days>` keep their content in
  Markdown tables with the same header line. `--json` and its contract do not change.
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

Why: one change of output, its test and the two skills. Covers: BR-1 to BR-7, AC-1 to AC-3.
Proofs: `bash tests/test-caw-work.sh` (work-clones) and
`bash tests/check.sh --part product --base origin/developer --i18n-pending` (product-scripts).

## Assumed decisions

- Open: the groups. Decided: the `focus` of today, no subject field. Reason: layout only, no new data.
- Open: criticality missing. Decided: `—` and ⚪, never inferred. Reason: no model work in the output.
- Open: the other views. Decided: BR-6. Reason: one layout for every view, same content.
- Open: language of the labels. Decided: BR-5. Reason: the owner reads the panel in their language.
