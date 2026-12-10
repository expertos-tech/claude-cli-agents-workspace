# The pending panel of /new-request --status in the owner's layout

**Session:** rq-status-panel | rq-pending-panel

This prompt is a development environment; our only concern is the security of the data.

Target: `both` (product first: `workspace/scripts/index.py` and the product skills, tested first; the maintenance
runs the same script through `tests/caw-work.sh index status`, with its own paths, commands and groups file). Rules
specific to the maintenance: none. A loose request of `/caw-request`, written here by `/caw-merge`.

## Requested

The owner's words (translated to English; the third correction of this panel):

> Adjust the skill to execute what is in the text below.
>
> Print the pending panel of the workspace, read only: do not edit, commit, open a worktree or message any session.
>
> Group by subject, in this order (an empty group does not appear; an item that fits none goes to the nearest group
> and the owner says if it is wrong): 1. Git flow, review and merge; 2. Rules and organization of the workspace;
> 3. Quality, proof and measurement; 4. Environments and publication; 5. Projects; 6. POCs and tools.
>
> Inside each group, two Markdown tables, each with its bold title (an empty table does not appear):
>
> - Requests: the ones free to run and the ones running, i.e. what can run or already runs;
> - Blocked and pending without a request: the blocked requests (waiting for the human, decisions open) and the
>   pending items without a request (plans), i.e. what still needs a decision or a request.
>
> Both tables have the same columns: `| | Order | Criticality | Path | Summary |`.
>
> - First column, the traffic light: 🔵 running, 🔴 high, 🟡 medium, 🟢 low, ⚪ no criticality.
> - Order: the order of execution inside the table, then by criticality and by dependency (what depends on another
>   comes after it); each table starts at 1.
> - Criticality: the one written; an item with none written gets one by its impact (blocking, debt, improvement) and
>   effort, marked with `*`, or `—` when it is backlog with no deadline.
> - Path: the file of the item; a request running appears as "<name> running: session <session name>, step <id>,
>   branch <branch>", never as something to run.
> - Summary: one or two short sentences saying what changes and what it depends on; on a blocked item, ending with
>   what is left to decide and who decides; on a pending item without a request, ending with "no request".
>
> Before the tables, one line with the index's branch and sha, the remote's sha and the legend of the traffic light.
> After them:
>
> - "With you": the decisions waiting for the owner, one line each, with the date they were asked;
> - "Dead sessions": open works whose session is no longer running, with the command that ends them, never run;
> - "Changed since last time": only if the owner passes the previous panel;
> - "Next to run": the first request free to run in the order that is not running, with `/request <name>` in a new
>   session, and the running ones before it; and the pending item without a request of the highest criticality,
>   saying it becomes a request through `/new-request` (or the architect).
>
> Answer in the owner's language, with no text besides that.

The owner's clarifications, in this conversation:

- No git: the source is the index status as today (`maintainers/` for the maintainer, `custom/` for the product); no
  fetch, no `git show` of another ref.
- The result comes straight from a script, already in the right format; the model only shows it.
- Only the active folders (`to-do`, `doing`, `planning`); the history only when asked, as the rule already says
  (`--done`, `--archive <days>`).
- Apply the rule of product first (`maintainers/requests/to-do/product-first-maintenance-rule.md`, its block).

## 1. Objective

`/new-request --status` prints the pending panel exactly in the layout the owner asked for, built whole by the index
script and only shown by the model: subject groups, two tables per group, inferred criticality, the running requests
with their session, what waits for the owner, the dead sessions and what runs next, from the active items only.

## Decided in the conversation

- D-1: the group of an item is a new index field `subject` on plans and requests (written by `add` and `set`, shown by
  `show` and `--json`), its value one id of a groups file of the data root (`<root>/groups.json`: the ordered list of
  groups, each an `id` and a `title` per language `en`, `pt`, `es`). With no groups file, or an item with no
  `subject`, the panel groups by `focus` exactly as today. `/new-request` and `/draft-prompt` write `subject` when the
  root has a groups file (the nearest group when none fits). This repository's `maintainers/groups.json` holds six
  generic groups (no company or project name: the owner's list named projects of a company).
- D-2: the inferred criticality is written in the index: `criticality=<level>` plus `criticalityInferred=true`, shown
  as `<level>*`; `/new-request` and `/draft-prompt` infer it when the owner gives none. A request with `ready` false
  and no criticality shows `—`. The items active today get both fields once, in this request.
- D-3: the Summary is the index's `summary` as it is, followed by a tail the script writes in the person's language
  (depends on, what is left to decide and who decides, no request).
- D-4: the panel (`--status`, `--open`) ends with "Next to run"; the line counting the other statuses leaves the panel
  (the history views keep it). The other views (`--doing`, `--done`, `--archive`) are unchanged.
- D-5: the running label (`in progress:`) is written in the person's language in the panel, like every other label;
  the rule that kept it in English for the panel changes with it. The closing board of `process.md` is not the panel
  and keeps its labels.
- D-6: "Dead sessions": an open work (`--works`) whose request's session is not running; the command shown, never
  run: resume with `/request <name>`, or end it with `close <work> --discard`. A request in `doing` with no open work,
  or an open work of a request not in `doing`, gets "(index out of date)" on its line.
- D-7: "With you": each request in `to-do` with `ready` false, with the date of its entry (`created`).
- D-8: "Changed since last time" is the one part the model writes, only when the owner pastes the previous panel.

## 3. Business rules

The panel is the output of `index.py status` and `status --open` (the "pending panel"); "the person" is the owner here
and the human in an installed workspace; "the root" is the data root given by `--root`. English texts below are the
`--language` default; with `--language portuguese` or `spanish` every label, title and tail is in that language, while
names, paths, summaries, shas and command names stay as the index and git give them.

### Source and scope

- BR-1: The panel is read only: it writes no file, makes no commit, opens no clone or worktree, runs no fetch and no
  `git show` of another ref, and messages no session. Its source is the index of the root as it is on disk, plus the
  open works given by `--works`. The same index, git refs and `--works` print the same bytes.
- BR-2: The panel shows only the active statuses: requests in `to-do` and `doing`, plans in `planning`. Requests in
  `dev`, `qa`, `main` and the archive never appear in it, not even as a count: the "Other statuses" line leaves the
  panel. The views `--doing`, `--done` and `--archive <days>` are unchanged, their "Other statuses" line included.
- BR-3: The panel is printed whole and already formatted by the script, in this order: the header line, the groups with
  their tables, "With you", "Dead sessions", "Next to run". "Next to run" is always the last block. The script never
  prints "Changed since last time".

### Groups

- BR-4: A groups file `<root>/groups.json` defines the groups: a JSON list in display order, each group an `id`
  (kebab-case, unique in the file) and a `title` with a text for each of `en`, `pt` and `es`. This repository's
  `maintainers/groups.json` holds six groups, in this order: Git flow, review and merge; Rules and organization of the
  workspace; Quality, proof and measurement; Environments and publication; Projects; POCs and tools; with no company,
  customer or project name.
- BR-5: With a valid groups file, the panel shows one block per group, in the file's order, each opened by the line
  `### <title>` in the person's language. An item belongs to the group its `subject` names. A group with no item does
  not appear.
- BR-6: Items with no `subject` (with a groups file present) come after the subject groups, grouped by `focus` exactly
  as the panel does today (focus after `--group-alias`; none: `-`), in today's order and with today's table titles
  (`<title> (group <g>)`).
- BR-7: With no groups file, the whole panel groups by `focus` exactly as today. A groups file that cannot be read or
  is invalid (not a list, a missing or duplicate `id`, a title missing a language) makes the panel print one line
  naming the file and the problem right after the header line, then group by `focus` as with no file; `index check`
  fails on it.

### The two tables

- BR-8: Inside each group, up to two tables, each preceded by its bold title: **Requests** (the requests running and
  the ones free to run) and **Blocked and pending without a request** (the requests in `to-do` that `next` leaves out,
  and the plans in `planning`). A table with no row does not appear. Under the subject groups the titles carry no
  group suffix; under the focus fallback they keep the suffix `(group <g>)`, after a space.
- BR-9: Both tables have the columns `| | Order | Criticality | Path | Summary |` (translated headers in the other
  languages).
- BR-10: The first cell is the traffic light: 🔵 a request in `doing`; otherwise by criticality, inferred or not:
  🔴 `high`, 🟡 `medium`, 🟢 `low`; ⚪ no criticality.
- BR-11: Order counts each table from 1. **Requests**: the requests in `doing` first, by name; then the free requests
  (eligible by the rules of `next`) by round ascending (none last), then criticality (high, medium, low, none), then
  priority (high, medium, low; none counts as medium), never before a request of the same table it depends on (an
  `after`, required or suggested), then `created`, then name. **Blocked and pending without a request**: by criticality
  (high, medium, low, none), the requests before the plans at the same criticality, never before an item of the same
  table it depends on, then name. An inferred criticality ranks as its level.
- BR-12: The Criticality cell is the item's level in the person's language (the words of the legend); followed by `*`
  when `criticalityInferred` is true (`medium*`); `—` when the item has no criticality (backlog with no deadline).
- BR-13: The Path cell is the item's file path as the index records it. A request in `doing` shows instead
  `<name> running: session <session>, step <step>, branch <branch>`, never a run command: `<session>` is the session
  name of its open work in `--works`; `<step>` the current step (`stepN` as it is, any other id as `step <id>`;
  `every step done` when all are done; the `, step ...` part left out when it has no steps); `<branch>` the index's
  `branch`, `-` with none. With no `--works`, the part after `running:` is `unknown (no --works given)`; with
  `--works` and no open work of that request, `no open work`; an open work with no session name, `session unknown`.
  The word `running` is in the person's language, like every other label.
- BR-14: The Summary cell is the index's `summary` as it is, followed, when there is any, by ` — ` and a tail in the
  person's language, its parts joined by a semicolon and a space:
  - every row whose request has `after` entries: `depends on <x> (<status of x>)`, the entries joined by a comma and a space, a
    missing one as `<x> (not found)`;
  - a blocked request, one part per reason `eligible` gives: `ready` not true: `to decide: its open decisions, by
    you`; a required `after` not delivered: `to decide: nothing, it waits for <x> (<status>)`; a `notWith` in
    `doing`: `to decide: nothing, it waits for <x> to leave doing`;
  - a plan in `planning`: `no request`, always the last part.

### Header and the blocks after the tables

- BR-15: The panel opens with one line: `Index: <branch> <short sha> · remote <upstream> <short sha> · <legend>`, as git
  holds them with no fetch (`remote none` with no upstream nor `origin/<branch>`; outside git `Index: not in a git
  repository · <legend>`). The legend is `🔵 running · 🔴 high · 🟡 medium · 🟢 low · ⚪ no criticality`.
- BR-16: **With you**: one line per request in `to-do` with `ready` false, by `created` ascending then name:
  `- <path> — <summary> (asked <created>)`. None: one line `- none`.
- BR-17: **Dead sessions**: one line per open work of `--works` whose session is not running (`running` false):
  `- <work> (<request>): session <session> is not running — resume: <run command> <request>, in a new session; end:
  <close command> <work> --discard`; the commands shown, never run. Also, one line per request in `doing` with no open
  work, and one per open work whose request is not in `doing`, each ending `(index out of date)`. None: `- none`. With
  no `--works`: the one line `- unknown (no --works given)`.
- BR-18: The open works of `--works` may carry, besides `work`, `request` and `clones`, the `session` name and whether
  it is `running` (true or false); both are optional, and a `--works` without them stays valid (no work is then dead).
  The wrapper of each root fills them from the store of session names and the running sessions.
- BR-19: **Next to run**, the last block: the requests in `doing` named first (`<name> running: ...`, as BR-13); then
  the first free request not running, in group order then table order: `<run command> <name>, in a new session` (none:
  `none eligible`); then the plan in `planning` of the highest criticality (ties: group order, then name), saying it
  becomes a request through `<plan command> <plan>` (or the architect) (none: `none in planning`).
- BR-20: The commands shown are the root's: in an installed workspace `/request`, `/new-request` and
  `bash scripts/aiwp-cmds.sh close`; in this repository (`bash tests/caw-work.sh index status`) `/caw-request`,
  `/caw-new-request` and `bash tests/caw-work.sh close`.
- BR-21: "Changed since last time" is written by the model, between "Dead sessions" and "Next to run", only when the
  person pastes the previous panel; the skill shows the script's output with no other text.

### The new fields

- BR-22: Plans and requests gain the optional index field `subject`, a group id. `add` and `set` write it and refuse,
  writing nothing, a value that is not an id of `<root>/groups.json` (naming the ids), or any `subject` when the root
  has no valid groups file; `subject=null` removes it. `show`, `show --json`, `list --json` and `find` show it.
  `index check` fails on an active item whose `subject` is not an id of the groups file.
- BR-23: Plans and requests gain the optional boolean field `criticalityInferred`. `add` and `set` refuse, writing
  nothing, `criticalityInferred=true` on an item that has no `criticality` after the write. A `set` of `criticality`
  without `criticalityInferred` in the same command removes the flag (the person gave the level); `criticality=null`
  removes both. `show` and `--json` show it; `index check` fails on an entry with the flag and no criticality.
- BR-24: `/new-request` and `/draft-prompt` (and `/caw-new-request`, `/caw-draft-prompt` through their layers) write
  `subject` on each plan and request they record when the root has a groups file, choosing the nearest group when
  none fits and saying which one they chose so the person can correct it. When the person gives no criticality they
  infer one from the impact (blocking: high; debt: medium; improvement: low; adjusted by effort) and write it with
  `criticalityInferred=true`; a request with `ready` false that is backlog with no deadline gets none.
- BR-25: In this request, every active item of `maintainers/` (requests in `to-do` and `doing`, plans in `planning`)
  gets its `subject`, and one with no criticality gets an inferred one with `criticalityInferred=true`, except a
  backlog request with `ready` false, which keeps none and shows `—`.

## 4. Acceptance criteria

Each is checked on a fixture root (a temporary folder holding `requests/`, `plans/` and their indexes, built with
`index.py add` and `set`, invented names such as `invoice-export`, `billing-api-retry`, `acme-sso`), by running
`python3 -I -B workspace/scripts/index.py --root <fixture> status [--open] [--language portuguese] [--works <json>]`
unless it names another command.

- AC-1: Given a fixture root inside a git repository, when `status` runs twice and the index files, the git refs and
  the work tree are compared before and after, then nothing changed, no fetch ran, and both runs print the same bytes.
- AC-2: Given a fixture with requests in `to-do`, `doing`, `dev`, `qa` and `main` and plans in `planning` and
  `promoted`, when `status` runs, then only the `to-do`, `doing` and `planning` items appear and no line starts with
  `Other statuses`; when `status --doing` and `status --done` run, then each still ends with its `Other statuses` line.
- AC-3: Given any fixture, when `status` runs, then the first line starts with `Index:` and a space, and holds the legend
  `🔵 running · 🔴 high · 🟡 medium · 🟢 low · ⚪ no criticality`, and the last block is the bold `Next to run` and its
  lines, after `With you` and `Dead sessions`, and the output holds no `Changed since last time`.
- AC-4: Given a groups file of three groups `flow`, `rules`, `tools` (in that order) and items with subjects `tools`
  and `flow` only, when `status` runs, then the output holds `### <flow's en title>` before `### <tools's en title>`
  and no heading of `rules`; with `--language portuguese`, the headings are the `pt` titles.
- AC-5: Given a groups file and one request with `subject=flow` and one with no subject and `focus=billing`, when
  `status` runs, then the first appears under the `flow` heading in a table titled `**Requests**`, and the second, after
  every subject group, in a table titled `**Requests (group billing)**`.
- AC-6: Given no groups file, when `status` runs on a fixture with focuses `billing` and none, then the tables are
  titled `(group billing)` and `(group -)` in today's order and no `###` heading appears.
- AC-7: Given a `groups.json` that is not valid JSON (or has a duplicate `id`), when `status` runs, then the second
  line names `groups.json` and the problem and the tables group by focus; when `index check` runs, then it fails.
- AC-8: Given a group holding only blocked items, when `status` runs, then that group shows only the table **Blocked
  and pending without a request**, and a group with no item at all shows no heading and no table.
- AC-9: Given any table, when `status` runs, then its header row is `| | Order | Criticality | Path | Summary |` and its
  Order cells count 1, 2, 3... from its first row; with `--language portuguese` the header is
  `| | Ordem | Criticidade | Caminho | Sumário |`.
- AC-10: Given a request in `doing`, and free requests with criticality `high`, `medium`, `low` and none, when `status`
  runs, then the first cells are 🔵, 🔴, 🟡, 🟢, ⚪ in that order, the request in `doing` is row 1.
- AC-11: Given two free requests of the same round and criticality, where `billing-api-retry` has `after` (suggested)
  `invoice-export`, when `status` runs, then `invoice-export` comes before `billing-api-retry` whatever their names and
  priorities; and given two of the same round, one `low` with priority `high` and one `high` with priority `low`, the
  `high` criticality one comes first.
- AC-12: Given in the blocked table a plan `high` and a blocked request `medium`, and a blocked request and a plan both
  `low`, when `status` runs, then the order is the `high` plan, the `medium` request, the `low` request, the `low`
  plan.
- AC-13: Given a request with `criticality=medium criticalityInferred=true`, one with `criticality=low` and a request
  with `ready=false` and no criticality, when `status` runs, then their Criticality cells are `medium*`, `low` and `—`,
  and their lights 🟡, 🟢 and ⚪; with `--language portuguese`, `média*`, `baixa` and `—`.
- AC-14: Given a request `acme-sso` in `doing` with `branch=feat/acme-sso`, current step `step2`, and `--works
  '[{"work": "2026-12-09-acme-sso", "request": "acme-sso", "clones": [], "session": "rq-acme-sso", "running": true}]'`,
  when `status` runs, then its Path cell is `acme-sso running: session rq-acme-sso, step2, branch feat/acme-sso`
  and no cell of that row holds `/request`; with `--language portuguese`, the word `running` is the Portuguese label.
- AC-15: Given the same request with no `--works`, when `status` runs, then its Path cell is
  `acme-sso running: unknown (no --works given)`; given `--works '[]'`, it holds `no open work`; given a work with no
  `session`, it holds `session unknown`.
- AC-16: Given a free request whose summary is `Export invoices as CSV` with a required `after` `acme-sso` in `dev`,
  when `status` runs, then its Summary cell is `Export invoices as CSV — depends on acme-sso (dev)`; a free request with
  no `after` shows its summary alone.
- AC-17: Given a request with `ready=false`, and one whose required `after` `billing-api-retry` is in `to-do`, when
  `status` runs, then their Summary cells end with `to decide: its open decisions, by you` and
  `to decide: nothing, it waits for billing-api-retry (to-do)` respectively; a request with a `notWith` in `doing` ends
  with `to decide: nothing, it waits for <x> to leave doing`.
- AC-18: Given a plan in `planning` with summary `Retry billing-api calls`, when `status` runs, then its Summary cell is
  `Retry billing-api calls — no request`, and its Path cell is its file path.
- AC-19: Given two requests in `to-do` with `ready=false`, created `2026-11-02` and `2026-12-01`, when `status` runs,
  then **With you** lists them in that order as `- <path> — <summary> (asked 2026-11-02)` and `(asked 2026-12-01)`;
  given none, it shows `- none`.
- AC-20: Given `--works` with a work of a request in `doing` with `"running": false` and `"session": "rq-acme-sso"`,
  when `status` runs, then **Dead sessions** holds a line naming the work, the session, `/request acme-sso` and
  `bash scripts/aiwp-cmds.sh close <work> --discard`, and nothing was run or changed (AC-1); a work with `"running":
  true` or no `running` gives no line.
- AC-21: Given a request in `doing` absent from a given `--works`, and a work of `--works` whose request is in `to-do`,
  when `status` runs, then **Dead sessions** holds one line for each, ending `(index out of date)`; with no `--works`,
  it holds the one line `- unknown (no --works given)`; with nothing to show, `- none`.
- AC-22: Given a request in `doing`, two free requests in different groups and plans `low` and `high`, when `status`
  runs, then **Next to run** names the running one first, then `/request <the first free one in group order>, in a new
  session`, then `/new-request <the high plan>` with "(or the architect)"; with none free, `none eligible`; with no
  plan, `none in planning`.
- AC-23: Given the maintenance wrapper, when `bash tests/caw-work.sh index status` runs, then Next to run and Dead
  sessions show `/caw-request`, `/caw-new-request` and `bash tests/caw-work.sh close`, and the groups come from
  `maintainers/groups.json`.
- AC-24: Given `--language portuguese`, when `status` runs, then the table titles are `**Requests**` and `**Bloqueios
  e pendências sem request**`, the last block is `**Próximo a rodar**`, the other blocks `**Com você**` and `**Sessões mortas**`, the running word `em execução`, the tails are in Portuguese, and summaries,
  names and paths are unchanged.
- AC-25: Given a groups file with ids `flow` and `tools`, when `index.py add request x subject=flow` runs, then it
  succeeds and `show x` prints `subject: flow`; when `set x subject=nope` runs, then it is refused (exit 1), names
  `flow` and `tools`, and the index is unchanged; with no groups file, `set x subject=flow` is refused the same way;
  `set x subject=null` removes it.
- AC-26: Given a request with no criticality, when `set x criticalityInferred=true` runs, then it is refused and
  nothing is written; when `set x criticality=medium criticalityInferred=true` runs, then `show x` prints both; when
  then `set x criticality=high` runs, then `criticalityInferred` is gone; when `set x criticality=null` runs, both are
  gone.
- AC-27: Given an index edited so an active entry has `subject` not in the groups file, or `criticalityInferred: true`
  with no criticality, when `index check` runs, then it prints a `FAIL` line naming the entry and exits 1.
- AC-28: Given the skills `/new-request` and `/draft-prompt` (and their `caw-` layers), when read, then each says it
  writes `subject` from the root's groups file (the nearest group when none fits, said to the person) and infers a
  missing criticality written with `criticalityInferred=true`, a backlog request with `ready` false getting none.
- AC-29: Given this repository after the request, when `bash tests/caw-work.sh index status` runs, then
  `maintainers/groups.json` holds the six groups of BR-4, every active item sits under a subject heading (no
  `(group <focus>)` table), each criticality is written or inferred (`*`) except backlog requests with `ready` false
  (`—`), and `bash tests/caw-work.sh index check` passes.

## 7. Out of scope

- Any change to the views `--doing`, `--done` and `--archive <days>`, to `next`, `eligible` and the eligibility rules.
- A new shape of the `status --json` document beyond the new fields of the items.
- Reading git for the panel beyond the header line: no fetch, no `git show` of another ref, no remote other than the
  one git already holds.
- Running the commands the panel shows (resume, close, `/request`), or ending a session.
- The script writing "Changed since last time" or keeping any previous panel.
- The closing board of `process.md` and its labels (`in progress:` stays there, in English).
- Groups in a language other than `en`, `pt` and `es`; a groups file outside the data root.
- Company, customer or project names in any groups file of the product or of this repository.

## 11. Steps and effort

### step1: the panel, its fields and groups, in the product first, then the maintenance's wrapper and data

Why: product code (`workspace/scripts/index.py`, `session-rename.py`, `aiwp-cmds.sh`) with its tests, then the
maintenance's wrapper with no logic of its own, the rules and skills that describe the panel, and the classification
of the active items. Covers: BR-1 to BR-25, AC-1 to AC-29. Proofs: `bash tests/check.sh --part product --base
origin/developer --i18n-pending`, `bash tests/test-caw-work.sh`, `python3 tests/test-caw-session-name.py`.

## Execution

**step1** (developer, claude-opus-5-5, medium): done.

- Commits: `9e5079b` feat(scripts): index status prints the pending panel in the owner's layout; `3540d9b`
  feat(tests): the maintenance's index status names its close command and the sessions of its works; `6401e51`
  docs(requests): the six subject groups and the classification of the active items; `76054b0` fix(scripts): index
  find matches the subject too; `eabc093` docs(requests): the fifth group is Projects; `a77062e` style(scripts): the
  format ruff asks; `7193150`, `7deca8b`, `6a8124c` merges of `origin/developer` (the requests index kept from developer, the
  classification replayed through `index.py set`, `dedupe-rule-sentences` and `maintainer-layer-conflicts`
  classified too; the help of `aiwp-cmds.sh`, `usage.md` and the scripts README keep both sides; `session-rename.py`, its tests and
  `tests/caw-session-name.py` keep the `works` command and the `plan-` and `new-rq-` names of `session-names-plans`); `bc754db` the
  changelogs.
- Decisions taken while running: BR-18, the session of an open work comes from the session-name store, which already
  records the request of each `/request` session, and its running state from Claude Code's running sessions, through
  the product's `session-rename.py works` (no new tracking); a running request's step shows as `step1`, not
  `step step1` (AC-14 adjusted to it); group 5 is titled `Projects` as the owner named it; the running label of the
  legend is `running` in every view, which share one legend.
- Deviations: none from the Requested section.
- Acceptance criteria: AC-1 to AC-28 proven by the class `Panel` of `workspace/scripts/tests/test_index.py`,
  `test_session_rename.py`, the status scenarios of `test-aiwp-cmds.sh` and `tests/test-caw-work.sh`, and by an
  independent qa run on fixtures (28 of 29 passed; AC-29 failed on the title of group 5, fixed in `eabc093`); AC-29
  proven by `bash tests/caw-work.sh index status` and `index check` (OK) in the clone after the last merge.
- Checks: `bash tests/check.sh --part product --base origin/developer --i18n-pending` PASS at `a77062e`;
  `bash tests/test-caw-work.sh` PASS (86 tests) at `a77062e`; `python3 tests/test-caw-session-name.py` PASS (11
  tests); `python3 -m unittest discover -s workspace/scripts/tests -p test_index.py` OK after `7deca8b`. The merge's
  phase 1 (`bash tests/check.sh --merge --base origin/developer --i18n-pending`) runs after this block and reads the
  record; its result is in the merge summary.
- The merge: the qa of the merge found no BLOCKER and no WARNING and named five untested cases as fixes, added in
  `1d91752` (round and priority alone in the Requests order, a dependency inside the blocked table, `every step done`
  in the running path, a missing and two `after` entries in the summary tail, a tie of plans in Next to run; 130 tests
  of `test_index.py` pass, each new one failing on a copy with its rule broken); the review of
  `origin/developer...b74a910`: APPROVED, no BLOCKER, WARNING or FIX.
- Warnings: none (the stage and the merge closed with none).
- Left: nothing.
