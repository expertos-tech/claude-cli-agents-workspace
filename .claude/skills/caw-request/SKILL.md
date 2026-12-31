---
name: caw-request
description: "Run the request written in a Markdown file as if the owner had typed it: a bare name is asked of the index of maintainers/ (in doing: resume or start over), else looked up in .work/requests/, then .work/notes/; a path reads only that file; no argument reads .work/request.md; --status shows what this session is doing; --drop drops a request in to-do. Use only when the owner asks."
argument-hint: "[name | path] | --status | --drop <name> [reason] [--by <name>]"
disable-model-invocation: true
model: claude-opus-5-5
effort: high
---

@workspace/rules/skills/request/SKILL.md

**MANDATORY, NON-NEGOTIABLE, MAINTENANCE ONLY: the product first, the maintenance by reference.** This repository
exists to deliver the product, a multi-agent development workspace (`workspace/`). Every skill, plugin, script, rule
or improvement of the process (reason: an installation of the product showed its flow differing from the
maintenance's, the maintenance much more stable; the maintenance must run the product's code, never a copy of it):

1. Is built in the product, always. The maintenance never copies it: its skills, rules, agents and scripts reference
   the product's (the `@` line of a layer, a call of the product's script), never repeat it.
2. Has its target in the index entry of its plan or request, the field `target` (`both`, `product`, `maintenance`),
   read with `bash scripts/caw-work.sh index show <kind>:<name> --json`, never guessed. Present: no question. Missing:
   the first action of the skill is a decision through `/caw-question`, with `Both (Recommended)`, `Product only`
   and `Maintenance only`, and the answer is written in the entry (`target=<value>` in its
   `index add`, for a new plan or request; `index set <kind>:<name> target=<value>` for one that exists). Items 2 and
   3 are for the skill that writes or runs the plan or request; the review judges a change by items 1, 4 and 5.
3. Target `both` or `maintenance`: a second question through `/caw-question`, "Are there rules specific to the
   maintenance in this feature?", with `No (Recommended)` and `Yes`. `Yes`, and neither the request nor the
   conversation describes them: stop with one question, "Describe what changes in the maintenance's behavior", and go
   on only with the answer.
4. Tests: the product first, then the maintenance. With the same input both give identical results and output, but
   what a rule of item 3 changes.
5. Scripts: small parts that can be reused, never one monolith. The same behavior: the maintenance runs the product's
   script. A different behavior: the maintenance writes `scripts/caw-<name>.<ext>`, which
   imports the product's common flow and implements only the difference.

Read that file in full. The product runs it as a flow, whose steps a program gives; here the program has no side file of
this repository yet, so the procedure is the text below, read in full too and followed step by step:

@workspace/rules/skills/request/procedure.md

The sections below are over both: they win where they differ.

---

## Ignore from the product skill

- The flow (`bash scripts/flow.sh`, its tokens, its hooks, its release): the maintenance follows the procedure by hand.
- A bare name unknown to the index refused at once: here the lookup goes on in `.work/requests/` and `.work/notes/`
  ("CAW rules").
- `custom/` and its commit and push; each move made in a temporary clone of `custom/` and pushed to its `developer` at
  once (here every move is a commit of the work branch, entering `developer` by `/caw-merge`, Mapping); the commit of a
  request written by hand by `open` (here `open --request` takes only a request already on `origin/developer`).
- The step records and the drop's move, reason and substitute committed in `custom/`: here in a work clone (Mapping,
  "CAW rules").
- Step 8, `.work/request.md` copied to `custom/requests/to-do/` and recorded when a wave stops: here a stage that stops
  writes where it stopped as `.claude/rules/process.md` step 4 says ("CAW rules").
- "A request in progress": the `stale:` line read from the body of the start commit on `developer` of `custom/`,
  `projects/<repo>`, `guard-bash` asking, and the line `Discarded on <yyyy-mm-dd>: started over.` (here the start
  commit and the `## Stopped` section live on the work branch, which a start over deletes): "CAW rules".

## Mapping

| Product | Here |
| --- | --- |
| `bash scripts/execute-before-commit.sh <clone path> <work branch>` | `bash workspace/scripts/execute-before-commit.sh <clone path> <work branch>`, from the root |
| `bash scripts/aiwp-cmds.sh index <command>` of a lookup (`show`, `find`, `eligible`, `list`, `next`) | `bash scripts/caw-work.sh index <command>` at the root: the product's script on `maintainers/` (`workspace/rules/index.md`, with `maintainers/` for `custom/`) |
| `bash scripts/aiwp-cmds.sh index set <name> --step <id> ...`, `index progress`, each record committed and pushed at once in the root checkout's `custom/` | `bash scripts/caw-work.sh run <work> -- bash scripts/caw-work.sh index <command>`: the index of the clone, committed there by path (`maintainers/requests/index.json`) with the stage's work; in a request with more than one step, the start and the end of a step are `step start` and `step done` (next row), each its own commit |
| `bash scripts/aiwp-cmds.sh step start\|done <work>`, `step range <work>/<clone>` | `bash scripts/caw-work.sh step start\|done\|range <work>`, from the root: the step records in the index of the work branch, each one commit of the clone, pushed; `step range` skips them (`.claude/rules/git.md` "Mapping") |
| `bash scripts/aiwp-cmds.sh index steps-left <name>` | `bash scripts/caw-work.sh run <work> -- bash scripts/caw-work.sh index steps-left <name>`: the index of the work branch |
| `custom/requests/<status>/`, `custom/archive/` | `maintainers/requests/<status>/`, `maintainers/archive/` |
| `bash scripts/aiwp-cmds.sh open <work> <repo>` | `bash scripts/caw-work.sh open <type>/<slug>`: the clone `.work/clones/<yyyy-mm-dd>-<slug>/claude-cli-agents-workspace`, its branch from `origin/developer`, its hooks, pushed |
| `open ... --request <name> [--start-anyway]` | `bash scripts/caw-work.sh open <type>/<slug> --request <name> [--start-anyway]`: the start is the first commit of the work branch, made in the new clone before its first push; a refusal names every reason, removes the clone and pushes nothing; the root does not change |
| `open ... --request <name> --new .work/requests/<file>` | `bash scripts/caw-work.sh open <type>/<slug> --request <name> --new .work/requests/<file>`: born in `doing` as the first commit of the work branch (`chore(requests): add <name>`); `developer` holds it only in `dev`, after `/caw-merge` |
| `open ... --request <name> --resume` | `bash scripts/caw-work.sh open <branch> --request <name> --resume`, with no start commit (its branch holds it in `doing`; "A request in progress") |
| `bash scripts/aiwp-cmds.sh status`: `request=`, `uncommitted=`, `not-pushed=`, `stale:`; `[aiwp-cmds.sh status]` | `bash scripts/caw-work.sh status`: the same lines; `[caw-work.sh status]` |
| `bash scripts/aiwp-cmds.sh close <work> --discard [--start-over]` | `bash scripts/caw-work.sh close <work> --discard [--start-over]`: `--discard` puts the request back by a commit of the work branch before the folder goes; `--start-over` deletes the branch on the remote, the start with it, and commits nothing |
| `bash scripts/aiwp-cmds.sh merged` | `bash scripts/caw-work.sh merged`, run by `/caw-merge` |
| `index move <name> doing --repair --reason <text>`, `index repairs` | `bash scripts/caw-work.sh index move <name> doing --repair --reason <text> [--work <work>]`: a commit of a work clone (`fix/repair-<name>` without `--work`), entering `developer` by `/caw-merge` (`.claude/rules/git.md` "Remote"); `bash scripts/caw-work.sh index repairs` |
| `bash scripts/aiwp-cmds.sh drop request:<name> [--reason "<reason>"] [--by <substitute>]` | `bash scripts/caw-work.sh drop <name> [--reason <text>] [--by <substitute>]`, in a work clone (CAW rules) |
| `bash scripts/aiwp-cmds.sh run <work>/<clone> -- <command>` | `bash scripts/caw-work.sh run <work> -- <command>`, from the root |
| the clone's hooks push each commit | the same: the clone's hooks push after the secret scan of what leaves; never by hand |
| `/merge`, `/promote qa`, `/promote main`, `/bugfix`, `/archive`, `/new-request` | `/caw-merge`, `/caw-promote qa`, `/caw-promote main`, `/caw-bugfix`, `/caw-archive`, `/caw-new-request` |
| the hook `scripts/session-title.py` | the root's hook `scripts/caw-session-name.py hook` (the product's naming with this repository's profile: `caw-NN`, `caw-rq-<words>` on `/caw-request`) |
| `python3 -I -B scripts/session-rename.py done\|text\|summary ...` | `python3 -I -B scripts/caw-session-name.py done\|text\|summary ...`, from the root |
| the closing board of "The session name" | the closing board of `.claude/rules/process.md` step 6 |
| `rules/agents/<profile>.md` (the developer, the `qa`, the `architect`) | `.claude/agents/<profile>.md`, the layer over it |
| `rules/models.md`, `rules/git.md`, `rules/index.md` | `.claude/rules/models.md`, `.claude/rules/git.md`, `.claude/rules/process.md` step 4, `workspace/rules/index.md` |

## CAW rules

The flow probe, temporary, for every operation of its table this skill performs (read in full when the skill runs):

@.claude/flow-probe.md

- Arguments, from the repository root: none → `.work/request.md`; a name with no `/` → its entry in the index,
  `bash scripts/caw-work.sh index show request:<name> --json` (its status and its path; the product's step 3 decides by
  the status); words after it are the owner's instructions for this run, checked as the product's procedure says ("An
  argument with no `/`"); unknown to the index (exit 2), the first that exists of `.work/requests/<name>`,
  `.work/notes/<name>`, exactly as given, the first word alone (never add `.md`, complete a prefix or pick a similar
  name; `index find <words>` searches, for the owner to choose); a path → only that file, relative to the root or
  absolute. Not found: say the index does not know the name and list every exact path tried, then stop. Never list a
  folder of `maintainers/` to find a request.
- A way down pending: before anything, `git fetch -q origin`, then whether `origin/qa` is in `origin/developer` and
  `origin/main` in `origin/qa`. Not (a fix of `qa` or `main` not taken down yet): the request still runs, but say that
  the owner's `/caw-bugfix --merge <its work>` ends it first (`bash scripts/caw-work.sh bugfix down <its work>`), so the
  stage starts from a `developer` that holds the fix.
- The clone is always an ordinary branch on `developer` (`<type>/<slug>`); a fix of `qa` or `main` is `/caw-bugfix`'s.
- Read the plan the request names too.
- The format of the index, before the first stage, in the clone once it is open (after `open`):
  `bash scripts/caw-work.sh run <work> -- python3 workspace/scripts/request-format.py --root maintainers --no-focus
  <name>` (read only). Exit 1 (a request written before the index, `convert <name>: ...`): the first commit
  of the work, in the clone after it opens, converts it by `workspace/rules/request-writing.md` "Request format" and
  "Index" with nothing of its content lost (the session and security lines; the old header's `Size:`, `Depends on`
  and status prose out, each `required` after in a "Depends on" section (`<name>: <what it uses>` per line; an
  adjustment's as one `**Depends on:**` line), its source kept as a sentence of the text; an adjustment in the short
  form with its `**Effort:**` holding only the level; else the steps table as `### step<n>:` headings with their
  why and what they cover, and the same steps in the index with the table's effort and profile, model by
  `.claude/rules/models.md`, status `pending`; `type` and `keywords`), through
  `bash scripts/caw-work.sh run <work> -- python3 workspace/scripts/index.py --root maintainers --group-alias
  all=prod --self-repo claude-cli-agents-workspace set <name> ...`, never an edit of an `index.json`; committed
  `docs(requests): <name> in the format of the index`, then the same check in the clone again, exit 0.
- The session stays at the root (settings and allow rules are read there): files of the clone by their path,
  commands by `bash scripts/caw-work.sh run <work> -- <command>`. A prompt shows one thing (`CLAUDE.md` "The trail and
  the prompts").
- Prove each stage as `.claude/rules/process.md` step 4 says: the tests the output of `execute-before-commit.sh`
  names, and a proof of an area only when that output names it (what the request lists on its own never widens it; a
  test the owner asks for does, `workspace/rules/quality.md` "Tests"), each from the root through
  `bash scripts/caw-work.sh run <work> --level <n> -- <test>`. Never `scripts/check.sh` or `/caw-check`, but a
  proof of `scripts/proofs.json` that is itself a `scripts/check.sh` command (the product gate's area,
  `bash scripts/check.sh --list`), run as that area's proof when it is named.
- A request not on `origin/developer` yet (`.claude/rules/process.md` step 3; `open --request` refuses it): say so,
  with `➜ Next: /caw-merge` from the clone that wrote it, and start nothing.
- `open --request` refused: report its reasons and stop, but for a request held only by the owner's decision
  (`index eligible` exit 3; `open` says `request:<name> starts only with the owner's decision: <reasons>`): that is
  the product's step 3, its question or the owner's explicit authorization, then on `Start anyway`
  `bash scripts/caw-work.sh open <type>/<slug> --request <name> --start-anyway`. Never change the request's `after` or
  `notWith` to get past it, move the file, edit an `index.json`, commit at the root or push by hand. A request of
  `.work/requests/`, `.work/notes/`, `.work/request.md` or a path elsewhere: no `--request`; a loose request: below.
- A stage that stops: a request of the index writes its `## Stopped` section in the clone, in the request's file (its
  path: `index show`), committed there, and stays in `doing`; any other, into `.work/request.md`
  (`.claude/rules/process.md` step 4).
- `--drop <name> [reason] [--by <name>]` (the product's "Drop"): from the root, alone,
  `bash scripts/caw-work.sh drop <name> [--reason "<reason>"] [--by <substitute>]`: the move, then the reason and the
  substitute (the references moved to it), each a commit of the clone of `docs/drop-<name>` (`--work <work>`: an
  open one), pushed (`.claude/rules/git.md` "Remote"); refused: show its reasons, never work around them. It prints
  the clone's path: `➜ Next: /caw-merge from the clone`, since `developer` holds the drop only after it.
- A loose request (no request file: typed in the conversation): done now, as the product's, any change of this
  repository counting as one of a project; but here its record is born with its branch. Its draft `.work/requests/<yyyy-mm-dd>-<kebab-slug>.md` (git-ignored; never overwriting, never
  a name the index has) starts with a `# <title>` line; its rules and criteria come from an `architect` subagent
  (`.claude/agents/architect.md`, claude-opus-5-5, effort `high`, its brief the owner's words and that path only);
  show them, then `bash scripts/caw-work.sh open <type>/<slug> --request <name> --new .work/requests/<file>`, `<name>`
  the draft's file name without `.md` (Mapping). It enters `developer` in `dev` by `/caw-merge`, never through
  `to-do`.
- Profiles: this session is the developer (`.claude/agents/developer.md`). The rounds of the circuit breaker
  (`workspace/rules/models.md` "Circuit breaker") are counted by the execution record: each run of a failing test
  through `bash scripts/caw-work.sh run <work> --level <n> -- <command>`, the record counting them per failure
  (`run-record.py footer --json`, its `attempts`).
- End with the report of `.claude/rules/process.md` step 6.

### A request in progress

Its status in the index is `doing` (`bash scripts/caw-work.sh index show request:<name>`), or a work branch of `origin`
holds it in `doing` (the in-progress view: `index show` reads `developer` as it is, while `index eligible` says
`status is doing`, `open --request` refuses it as `doing on the work branch <branch>`, and
`bash scripts/caw-work.sh index status --doing` names that branch): it was started and not finished, and its work may
still be running in another session. Before any change, say so, with what is known of that work:

- The work folder and its branch: the `.work/clones/<work>  request=maintainers/requests/doing/<name>` line of
  `bash scripts/caw-work.sh status`, and the `branch=` of its clone. No work here records it: the branch the in-progress
  view names (`bash scripts/caw-work.sh index status --doing`); one started on `developer` before the moves went into
  the branches (a `stale:` line of `status`): the branch named in the body of its start commit
  (`git log -1 --format=%B --grep "^chore(requests): start <name>$" origin/developer`), else ask the owner which
  branch.
- The last commit (sha, date, title): `bash scripts/caw-work.sh run <work> -- git log -1 --format='%h %cs %s'`; the
  folder gone: `git fetch -q origin <branch>`, then `git log -1 --format='%h %cs %s' FETCH_HEAD`.
- The files not committed (`uncommitted=` of `status`) and the commits not on the remote (`not-pushed=`): the number a
  start over loses.
- Its `## Stopped` section, when there is one: in the clone's file of the request (the path `index show` gives); the
  folder gone, `git show FETCH_HEAD:<that path>`.

Then one question, two answers.

- **Resume**: `bash scripts/caw-work.sh open <branch> --request <name>` reuses the clone of that branch; with the work
  folder gone, add `--resume`: it checks the branch out from the remote. No start commit: the request stays in
  `doing`. Go on from the `## Stopped` section, else from the last commit.
- **Start over**: `bash scripts/caw-work.sh close <work> --discard --start-over`: it deletes the work branch on the
  remote (only that branch, never `developer` or `main`, with the lease of the clone's last push: a commit pushed
  there from elsewhere refuses it and keeps everything), then the work folder; no `Discarded on` line, since the
  `## Stopped` section lived on that branch. With the work folder gone and the branch still on the remote, resume it
  first (`open ... --resume`), then this close. Nothing is committed: the start went with the branch. Then a new
  clone of the same branch from `origin/developer`, `bash scripts/caw-work.sh open <branch> --request <name>`, whose
  first commit is a new start (none for a request `developer` holds in `doing`, next bullet).
- A request started on `developer` before the moves went into the branches (the old flow: `developer` holds it in
  `doing`): a start over or a resume works as above. Given up instead, `close <work> --discard` commits its put back
  on that work branch, which keeps the discarded work, so `developer` holds it in `doing` until a branch holding a put
  back enters (`close` says so); never merge that branch for it. The clean way, every move by the script and checked
  by `index.py shape`: `close <work> --discard --start-over` (the branch deleted, nothing committed); then a work of
  its own, `bash scripts/caw-work.sh open docs/put-back-<name> --request <name>` (no start: its branch holds it in
  `doing` from `developer`); then `bash scripts/caw-work.sh close <that work> --discard`, which commits the put back in
  that branch and pushes it (the branch stays on `origin`); then `bash scripts/caw-work.sh open docs/put-back-<name>
  --resume` and `/caw-merge` from it.
