---
name: caw-request
description: "Run the request written in a Markdown file as if the owner had typed it: a bare file name is looked up in maintainers/requests/, then maintainers/requests/doing/ (a request in progress: resume or start over), then .work/requests/, then .work/notes/; a path reads only that file; no argument reads .work/request.md. Use only when the owner asks."
argument-hint: "[file name | path]"
disable-model-invocation: true
model: claude-opus-5-5
effort: high
---

@workspace/rules/skills/request/SKILL.md

Read that file in full and follow it as the procedure, with the sections below over it: they win where they differ.

---

## Ignore from the product skill

- Resolving a bare name only in `custom/requests/` and `custom/requests/doing/`: here the lookup is the one of "CAW
  rules".
- `custom/` and its commit and push; the move to `doing/` after the clones open (here `start` moves it before, "CAW
  rules").
- "A request in progress": the `stale:` line read from the body of the start commit in `custom/`, `projects/<repo>`,
  `guard-bash` asking, and the line `Discarded on <yyyy-mm-dd>: started over.` (here the `## Stopped` section lives on
  the work branch, which a start over deletes): "CAW rules".

## Mapping

| Product | Here |
| --- | --- |
| `custom/requests/<name>` | `maintainers/requests/<name>`, then `maintainers/requests/doing/<name>`, then `.work/requests/<name>`, then `.work/notes/<name>` |
| `custom/requests/doing/` | `maintainers/requests/doing/`, its README row with the Status `doing` |
| `custom/requests/qa/<project>/`, `done/<project>/` | `maintainers/requests/qa/`, `maintainers/requests/done/` |
| `bash scripts/aiwp-cmds.sh open <work> <repo>` | `bash tests/caw-work.sh open <type>/<slug>`: the clone `.work/clones/<yyyy-mm-dd>-<slug>/claude-cli-agents-workspace`, its branch from `origin/developer`, its hooks, pushed |
| `open ... --request <name>`, `--resume` | `bash tests/caw-work.sh start <name> --branch <type>/<slug>` first, then `bash tests/caw-work.sh open <type>/<slug> --request <name>` (`--resume` the same) |
| `bash scripts/aiwp-cmds.sh status`: `request=`, `uncommitted=`, `not-pushed=`, `stale:` | `bash tests/caw-work.sh status`: the same lines |
| `bash scripts/aiwp-cmds.sh close <work> --discard [--start-over]` | `bash tests/caw-work.sh close <work> --discard [--start-over]` |
| `bash scripts/aiwp-cmds.sh run <work>/<clone> -- <command>` | `bash tests/caw-work.sh run <work> -- <command>`, from the root |
| the clone's hooks push each commit | the same: the clone's hooks push after the company-terms scan; never by hand |
| `/merge` | `/caw-merge` |
| the hook `scripts/session-title.py` | the root's hook `tests/caw-session-name.py hook` (the product's naming with this repository's profile: `caw-NN`, `rq-<words>` on `/caw-request`) |
| `python3 -I -B scripts/session-rename.py done\|text ...` | `python3 -I -B tests/caw-session-name.py done\|text ...`, from the root |
| the closing board of "The session name" | the closing board of `.claude/rules/process.md` step 6 |
| `rules/models.md`, `rules/git.md` | `.claude/rules/models.md`, `.claude/rules/git.md`, `.claude/rules/process.md` step 4 |

## CAW rules

- Arguments, from the repository root: none → `.work/request.md`; a name with no `/` → the first that exists of
  `maintainers/requests/<name>`, `maintainers/requests/doing/<name>`, `.work/requests/<name>`, `.work/notes/<name>`, exactly
  as given (never add `.md`, complete a prefix or pick a similar name; never `maintainers/requests/qa/` or `done/`,
  which are not run again); a path → only that file, relative to the root or absolute. Not found: list every exact path
  tried and stop.
- A way down pending: before anything, `git fetch -q origin`, then whether `origin/qa` is in `origin/developer` and
  `origin/main` in `origin/qa`. Not (a fix of `qa` or `main` not taken down yet): the request still runs, but say that
  `/caw-bugfix` ends it first (`bash tests/caw-work.sh down <its work>`), so the stage starts from a `developer` that
  holds the fix.
- The clone is always an ordinary branch on `developer` (`<type>/<slug>`); a fix of `qa` or `main` is `/caw-bugfix`'s.
- Read the plan the request names too.
- The session stays at the root (settings and allow rules are read there): files of the clone by their path,
  commands by `bash tests/caw-work.sh run <work> -- <command>`. A prompt shows one thing (`CLAUDE.md` "The trail and
  the prompts").
- Prove each stage in the stage (`.claude/rules/process.md` step 4): the tests of its difference, and the proofs its
  request names for it, which are those of the areas it changes (`bash tests/check.sh --list`; an area it changes and
  the request does not name: its proofs too). Run each from the root through the execution record,
  `bash tests/caw-work.sh run <work> -- <proof>`, which keeps the command, the commit and the result; and no other
  suite: never `tests/check.sh`, `/caw-check` or a suite of an area the stage did not change. `/caw-test-install` is
  the proof of the installer, a hook and `setup-claude.sh`. A stage does not close with a proof of an area it changed
  failing or missing; a proof run before a later commit of the same area runs again.
- A request of `maintainers/requests/` runs only once it is on `origin/developer`, taken there by `/caw-merge` from
  the clone that wrote it (`/caw-new-request`); `start` refuses it before. Not there yet: say so, with
  `➜ Next: /caw-merge` from that clone, and start nothing.
- A request of `maintainers/requests/` that opens a clone moves to `doing/` before the clone opens, once: first
  `bash tests/caw-work.sh start <name> --branch <type>/<slug>` at the root (it moves the file and sets the Status of
  its README row to `doing` in one commit pushed to `developer`, only within its checks; `.claude/rules/git.md`
  "Remote"), then `bash tests/caw-work.sh open <type>/<slug> --request <name>`, so the branch holds the move. `start`
  refused: report its reasons and stop; never move the file, commit at the root or push by hand. A request of
  `.work/requests/`, `.work/notes/`, `.work/request.md`, a path elsewhere or a request typed in the conversation: no `start`,
  no `--request`. A question or read-only work moves nothing.
- Then the file moves only by `/caw-merge` (to `qa/`, with its Execution block, and its README row to "QA") or back to
  pending by `bash tests/caw-work.sh close <work> --discard` (the reverse commit). A stage that stops writes its
  `## Stopped` section in the clone, in `maintainers/requests/doing/<name>`, committed there; the file stays in
  `doing/`.
- A loose request (no request file: typed in the conversation):
  here it never goes through `start`, which needs the file on `origin/developer`. Before any change, write it to
  `.work/requests/<yyyy-mm-dd>-<kebab-slug>.md` (git-ignored; never overwriting) with a "Requested" section, and have an
  `architect` subagent (`.claude/agents/architect.md`, claude-opus-5-5, effort `high`, its brief the owner's words and
  that path only) write its business rules and acceptance criteria there; show them, then open the clone without
  `--request` and go on: they reach the closing board, and `/caw-merge` writes the request into `qa/` from that file.
- Profiles: this session is the developer (`.claude/agents/developer.md`); the `Profile` column of a stage calls the
  `qa` (`.claude/agents/qa.md`) or the `architect` as the product skill says, each with an explicit model and the
  stage's effort. The effort ladder's counter is `.work/clones/<work>/attempts.json` of the root, kept by
  `python3 -I -B workspace/scripts/attempts.py --root <repository root> <command> ...` (its `--help`).
- End with the report of `.claude/rules/process.md` step 6.

### A request in progress

The name resolved in `maintainers/requests/doing/`: it was started and not finished, and its work may still be running
in another session. Before any change, say so, with what is known of that work:

- The work folder and its branch: the `.work/clones/<work>  request=maintainers/requests/doing/<name>` line of
  `bash tests/caw-work.sh status`, and the `branch=` of its clone. No work records it (a `stale:` line): the branch
  named in the body of its start commit
  (`git log -1 --format=%B --grep "^chore(requests): start <name>$" origin/developer`), else ask the owner which
  branch.
- The last commit (sha, date, title): `bash tests/caw-work.sh run <work> -- git log -1 --format='%h %cs %s'`; the
  folder gone: `git fetch -q origin <branch>`, then `git log -1 --format='%h %cs %s' FETCH_HEAD`.
- The files not committed (`uncommitted=` of `status`) and the commits not on the remote (`not-pushed=`): the number a
  start over loses.
- Its `## Stopped` section, when there is one: in the clone's `maintainers/requests/doing/<name>`; the folder gone,
  `git show FETCH_HEAD:maintainers/requests/doing/<name>`.

Then one question, two answers. Neither makes a start commit; the file stays in `doing/`.

- **Resume**: `bash tests/caw-work.sh open <branch> --request <name>` reuses the clone of that branch; with the work
  folder gone, add `--resume`: it checks the branch out from the remote. Go on from the `## Stopped` section, else
  from the last commit.
- **Start over**: `bash tests/caw-work.sh close <work> --discard --start-over`: it deletes the work branch on the
  remote (only that branch, never `developer` or `main`, with the lease of the clone's last push: a commit pushed
  there from elsewhere refuses it and keeps everything), then the work folder; no `Discarded on` line, since the
  `## Stopped` section lived on that branch. With the work folder gone and the branch still on the remote, resume it
  first (`open ... --resume`), then this close. Then a new clone of the same branch from `origin/developer`:
  `bash tests/caw-work.sh open <branch> --request <name>`.
