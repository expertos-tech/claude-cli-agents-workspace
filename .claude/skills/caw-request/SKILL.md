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
   read with `bash tests/caw-work.sh index show <kind>:<name> --json`, never guessed. Present: no question. Missing:
   the first action of the skill is `AskUserQuestion`, in the decision format, with `Both (Recommended)`,
   `Product only` and `Maintenance only`, and the answer is written in the entry (`target=<value>` in its
   `index add`, for a new plan or request; `index set <kind>:<name> target=<value>` for one that exists). Items 2 and
   3 are for the skill that writes or runs the plan or request; the review judges a change by items 1, 4 and 5.
3. Target `both` or `maintenance`: a second `AskUserQuestion`, "Are there rules specific to the maintenance in this
   feature?", with `No (Recommended)` and `Yes`. `Yes`, and neither the request nor the conversation describes them:
   stop with one question, "Describe what changes in the maintenance's behavior", and go on only with the answer.
4. Tests: the product first, then the maintenance. With the same input both give identical results and output, but
   what a rule of item 3 changes.
5. Scripts: small parts that can be reused, never one monolith. The same behavior: the maintenance runs the product's
   script. A different behavior: the maintenance writes `caw-<name>.<ext>`, beside its other scripts, which
   imports the product's common flow and implements only the difference.

Read that file in full and follow it as the procedure, with the sections below over it: they win where they differ.

---

## Ignore from the product skill

- A bare name unknown to the index refused at once: here the lookup goes on in `maintainers/requests/`, `doing/`,
  `.work/requests/` and `.work/notes/` ("CAW rules").
- `custom/` and its commit and push; the move to `doing` after the clones open, and the commit of a request written by
  hand by `open` (here `start` moves a request already on `origin/developer` before the clone opens, "CAW rules").
- The step records and the drop's reason and substitute committed in `custom/` of the root checkout: here in a work
  clone ("CAW rules").
- "A request in progress": the `stale:` line read from the body of the start commit in `custom/`, `projects/<repo>`,
  `guard-bash` asking, and the line `Discarded on <yyyy-mm-dd>: started over.` (here the `## Stopped` section lives on
  the work branch, which a start over deletes): "CAW rules".

## Mapping

| Product | Here |
| --- | --- |
| `bash scripts/aiwp-cmds.sh index <command>` of a lookup (`show`, `find`, `eligible`, `list`, `next`) | `bash tests/caw-work.sh index <command>` at the root: the product's script on `maintainers/` (`workspace/rules/index.md`, with `maintainers/` for `custom/`) |
| `bash scripts/aiwp-cmds.sh index set <name> --step <id> ...`, `index progress`, each record committed and pushed at once in the root checkout's `custom/` | `bash tests/caw-work.sh run <work> -- bash tests/caw-work.sh index <command>`: the index of the clone, committed there by path (`maintainers/requests/index.json`) with the stage's work |
| `custom/requests/<status>/`, `custom/archive/` | `maintainers/requests/<status>/`, `maintainers/archive/` |
| `bash scripts/aiwp-cmds.sh open <work> <repo>` | `bash tests/caw-work.sh open <type>/<slug>`: the clone `.work/clones/<yyyy-mm-dd>-<slug>/claude-cli-agents-workspace`, its branch from `origin/developer`, its hooks, pushed |
| `open ... --request <name>`, `--resume` | `bash tests/caw-work.sh start <name> --branch <type>/<slug>` first, then `bash tests/caw-work.sh open <type>/<slug> --request <name>` (`--resume` the same) |
| `bash scripts/aiwp-cmds.sh status`: `request=`, `uncommitted=`, `not-pushed=`, `stale:`; `[aiwp-cmds.sh status]` | `bash tests/caw-work.sh status`: the same lines; `[caw-work.sh status]` |
| `bash scripts/aiwp-cmds.sh close <work> --discard [--start-over]` | `bash tests/caw-work.sh close <work> --discard [--start-over]` |
| `bash scripts/aiwp-cmds.sh merged` | `bash tests/caw-work.sh merged`, run by `/caw-merge` |
| `bash scripts/aiwp-cmds.sh drop request:<name> [--reason "<reason>"] [--by <substitute>]` | `bash tests/caw-work.sh drop <name>` at the root, then the reason and the substitute in a work clone (CAW rules) |
| `bash scripts/aiwp-cmds.sh run <work>/<clone> -- <command>` | `bash tests/caw-work.sh run <work> -- <command>`, from the root |
| the clone's hooks push each commit | the same: the clone's hooks push after the company-terms scan; never by hand |
| `/merge`, `/promote qa`, `/promote main`, `/bugfix`, `/archive`, `/new-request` | `/caw-merge`, `/caw-promote qa`, `/caw-promote main`, `/caw-bugfix`, `/caw-archive`, `/caw-new-request` |
| the hook `scripts/session-title.py` | the root's hook `tests/caw-session-name.py hook` (the product's naming with this repository's profile: `caw-NN`, `rq-<words>` on `/caw-request`) |
| `python3 -I -B scripts/session-rename.py done\|text ...` | `python3 -I -B tests/caw-session-name.py done\|text ...`, from the root |
| the closing board of "The session name" | the closing board of `.claude/rules/process.md` step 6 |
| `rules/models.md`, `rules/git.md`, `rules/index.md` | `.claude/rules/models.md`, `.claude/rules/git.md`, `.claude/rules/process.md` step 4, `workspace/rules/index.md` |

## CAW rules

The flow probe, temporary, for every operation of its table this skill performs (read in full when the skill runs):

@.claude/flow-probe.md

- Arguments, from the repository root: none → `.work/request.md`; a name with no `/` → its entry in the index,
  `bash tests/caw-work.sh index show request:<name> --json` (its status and its path; the product's step 3 decides by
  the status); unknown to the index (exit 2), the first that exists of `.work/requests/<name>`, `.work/notes/<name>`,
  exactly as given (never add `.md`, complete a prefix or pick a similar name; `index find <words>` searches, for the
  owner to choose); a path → only that file, relative to the root or absolute. Not found: say the index does not know
  the name and list every exact path tried, then stop. Never list a folder of `maintainers/` to find a request.
- A way down pending: before anything, `git fetch -q origin`, then whether `origin/qa` is in `origin/developer` and
  `origin/main` in `origin/qa`. Not (a fix of `qa` or `main` not taken down yet): the request still runs, but say that
  `/caw-bugfix` ends it first (`bash tests/caw-work.sh down <its work>`), so the stage starts from a `developer` that
  holds the fix.
- The clone is always an ordinary branch on `developer` (`<type>/<slug>`); a fix of `qa` or `main` is `/caw-bugfix`'s.
- Read the plan the request names too.
- The format of the index, before the first stage, in the clone once it is open (after `start` and `open`):
  `bash tests/caw-work.sh run <work> -- python3 workspace/scripts/request-format.py --root maintainers --no-focus
  <name>` (read only). Exit 1 (a request written before the index, `convert <name>: ...`): the first commit
  of the work, in the clone after it opens, converts it by `workspace/rules/request-writing.md` "Request format" and
  "Index" with nothing of its content lost (the session and security lines; the old header's `Size:`, `Depends on`
  and status prose out, each `required` after in a "Depends on" section (`<name>: <what it uses>` per line; an
  adjustment's as one `**Depends on:**` line), its source kept as a sentence of the text; an adjustment in the short
  form with its `**Effort:**` holding only the level; else the steps table as `### step<n>:` headings with their
  why and what they cover, and the same steps in the index with the table's effort and profile, model by
  `.claude/rules/models.md`, status `pending`; `type` and `keywords`), through
  `bash tests/caw-work.sh run <work> -- python3 workspace/scripts/index.py --root maintainers --group-alias
  all=prod --self-repo claude-cli-agents-workspace set <name> ...`, never an edit of an `index.json`; committed
  `docs(requests): <name> in the format of the index`, then the same check in the clone again, exit 0.
- The session stays at the root (settings and allow rules are read there): files of the clone by their path,
  commands by `bash tests/caw-work.sh run <work> -- <command>`. A prompt shows one thing (`CLAUDE.md` "The trail and
  the prompts").
- Prove each stage in the stage (`.claude/rules/process.md` step 4): the tests of its difference, and the proofs its
  request names for it, which are those of the areas it changes (`bash tests/check.sh --list`; an area it changes and
  the request does not name: its proofs too). Run each from the root through the execution record,
  `bash tests/caw-work.sh run <work> --level <n> -- <proof>` (the levels of `.claude/rules/process.md` step 5),
  which keeps the command, its level, the commit and the result; and no other
  suite: never `tests/check.sh`, `/caw-check` or a suite of an area the stage did not change. `/caw-test-install` is
  the proof of the installer, a hook and `setup-claude.sh`. A stage does not close with a proof of an area it changed
  failing or missing; a proof run before a later commit of the same area runs again.
- A request of `maintainers/requests/` runs only once it is on `origin/developer`, taken there by `/caw-merge` from
  the clone that wrote it (`/caw-new-request`); `start` refuses it before. Not there yet: say so, with
  `➜ Next: /caw-merge` from that clone, and start nothing.
- A request in `to-do` that opens a clone moves to `doing` before the clone opens, once: first
  `bash tests/caw-work.sh start <name> --branch <type>/<slug>` at the root (it checks `index eligible` again and moves
  the file and its index entry in one transition commit pushed to `developer`, only within its checks;
  `.claude/rules/git.md` "Remote"), then `bash tests/caw-work.sh open <type>/<slug> --request <name>`, so the branch
  holds the move. `start` refused: report its reasons and stop; never move the file, edit an `index.json`, commit at
  the root or push by hand. A request of `.work/requests/`, `.work/notes/`, `.work/request.md`, a path elsewhere or a
  request typed in the conversation: no `start`, no `--request`. A question or read-only work moves nothing.
- Then it moves only as the product's step 8 says, through the index: to `dev` by `/caw-merge`, with its Execution
  block; to `qa` and `main` in the version commit of `/caw-promote qa` and `/caw-promote main`; back to `to-do` by
  `bash tests/caw-work.sh close <work> --discard` (the put-back commit). A stage that stops writes its `## Stopped`
  section in the clone, in the request's file (its path: `index show`), committed there; it stays in `doing`.
- The steps of the index (the product's step 5): recorded in the clone's index
  (`bash tests/caw-work.sh run <work> -- bash tests/caw-work.sh index set <name> --step <id> status=doing`, then
  `status=done`, `effort=<level>`), committed in the clone with the stage's work.
- `--drop <name> [reason] [--by <name>]` (the product's "Drop"): at the root, alone,
  `bash tests/caw-work.sh drop <name>`, the transition commit of the move alone, pushed to `developer` within its
  checks; refused: show its reasons, never work around them. A reason or a substitute given: then a clone opened
  after the drop, `bash tests/caw-work.sh open docs/drop-<name>`, where
  `bash tests/caw-work.sh run <work> -- bash tests/caw-work.sh index set <name> reason=<text> by=<substitute>`
  records them (a `by=` also moves the references to the substitute), committed by path
  (`maintainers/archive/index.json`, and `maintainers/requests/index.json` when references moved) in a
  `chore(requests): ...` commit, and `➜ Next: /caw-merge from the clone`. Neither given: nothing more.
- A loose request (no request file: typed in the conversation):
  here it never goes through `start`, which needs the file on `origin/developer`. Before any change, write it to
  `.work/requests/<yyyy-mm-dd>-<kebab-slug>.md` (git-ignored; never overwriting) with a "Requested" section, and have an
  `architect` subagent (`.claude/agents/architect.md`, claude-opus-5-5, effort `high`, its brief the owner's words and
  that path only) write its business rules and acceptance criteria there; show them, then open the clone without
  `--request` and go on: they reach the closing board, and `/caw-merge` writes the request from that file into
  `maintainers/requests/to-do/`, recorded in the index, and moves it to `dev`.
- Profiles: this session is the developer (`.claude/agents/developer.md`); the `Profile` column of a stage calls the
  `qa` (`.claude/agents/qa.md`) or the `architect` as the product skill says, each with an explicit model and the
  stage's effort, and each gets the brief of `.claude/rules/models.md`. The rounds of the circuit breaker
  (`workspace/rules/models.md` "Circuit breaker") are counted by the execution record: each run of a failing test
  through `bash tests/caw-work.sh run <work> --level <n> -- <command>`, the record counting them per failure
  (`run-record.py footer --json`, its `attempts`).
- End with the report of `.claude/rules/process.md` step 6.

### A request in progress

Its status in the index is `doing` (`bash tests/caw-work.sh index show request:<name>`): it was started and not
finished, and its work may still be running in another session. Before any change, say so, with what is known of that
work:

- The work folder and its branch: the `.work/clones/<work>  request=maintainers/requests/doing/<name>` line of
  `bash tests/caw-work.sh status`, and the `branch=` of its clone. No work records it (a `stale:` line): the branch
  named in the body of its start commit
  (`git log -1 --format=%B --grep "^chore(requests): start <name>$" origin/developer`), else ask the owner which
  branch.
- The last commit (sha, date, title): `bash tests/caw-work.sh run <work> -- git log -1 --format='%h %cs %s'`; the
  folder gone: `git fetch -q origin <branch>`, then `git log -1 --format='%h %cs %s' FETCH_HEAD`.
- The files not committed (`uncommitted=` of `status`) and the commits not on the remote (`not-pushed=`): the number a
  start over loses.
- Its `## Stopped` section, when there is one: in the clone's file of the request (the path `index show` gives); the
  folder gone, `git show FETCH_HEAD:<that path>`.

Then one question, two answers. Neither makes a start commit; the request stays in `doing`.

- **Resume**: `bash tests/caw-work.sh open <branch> --request <name>` reuses the clone of that branch; with the work
  folder gone, add `--resume`: it checks the branch out from the remote. Go on from the `## Stopped` section, else
  from the last commit.
- **Start over**: `bash tests/caw-work.sh close <work> --discard --start-over`: it deletes the work branch on the
  remote (only that branch, never `developer` or `main`, with the lease of the clone's last push: a commit pushed
  there from elsewhere refuses it and keeps everything), then the work folder; no `Discarded on` line, since the
  `## Stopped` section lived on that branch. With the work folder gone and the branch still on the remote, resume it
  first (`open ... --resume`), then this close. Then a new clone of the same branch from `origin/developer`:
  `bash tests/caw-work.sh open <branch> --request <name>`.
