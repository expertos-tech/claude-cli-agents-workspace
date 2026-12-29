---
name: caw-merge
description: "Take the work of this session into developer through the gates, writing the two changelogs (CHANGELOG.md of the repository, workspace/CHANGELOG.md of the product) under Unreleased and moving the request to dev. No parameter: every ready clone of this session in .work/clones/, all of them in one operation, developer pushed once at the end; with no clone it refuses, committing nothing. A fix of qa or main and its way down are /caw-bugfix's; a promotion is /caw-promote's. Use only when the owner asks."
disable-model-invocation: true
model: claude-opus-5-5
effort: high
---

@workspace/rules/skills/merge/SKILL.md

Read that file in full. The product runs it as a flow, whose steps a program gives; here the program has no side file of
this repository yet, so the procedure is the text below, read in full too and followed step by step:

@workspace/rules/skills/merge/procedure.md

The sections below are over both: they win where they differ.

Running `/caw-merge` is the owner's order for the push of `developer`, the one prompt of a task; the work branch is
pushed by the clone's hooks (`scripts/caw-work.sh`).

---

## Ignore from the product skill

- The flow (`bash scripts/flow.sh`, its tokens, its hooks, its release): the maintenance follows the procedure by hand.
- The place of step 8 ("The request to dev") after phase 2: this repository is public, so the Execution block and the
  move to `dev` are written and committed in the clone right after the changelogs, before phase 1,
  where the review and the session's own reading of what leaves (`.claude/rules/security.md` "What never goes in")
  judge them. Nothing reaches `developer` unjudged. The sha
  its `repos` records is the work's `HEAD` before that commit (phase 1 judges it with the move on top). So its checks
  name the tests the script named and ran and the validations of the runs before it; the closing check goes only in
  the closing board.
- Step 3's test command of the project: here the tests that `execute-before-commit.sh` names with the base
  (`.claude/rules/process.md` step 5), never a suite because the merge happens; phase 1 is the validations (Mapping).
- "Which work", its `git-flow.py base` and `aiwp.base`: here "Where the session is", below; the destination is always
  `developer`. Its listing holds, through the Mapping.
- Step 1's merge of another base, the gate's merge lock and its "carries N commit(s)" way out: a `fix-qa/` or
  `fix-main/` clone, and a way-down clone (`fix-qa-<sha>/`, `fix-main-<sha>/`), never come here (CAW rules).
- Step 6's question for a base that publishes to production: `developer` publishes nothing here.

## Mapping

| Product | Here |
| --- | --- |
| `bash scripts/execute-before-commit.sh <clone path> <work branch> [origin/<base>]` | `bash workspace/scripts/execute-before-commit.sh <clone path> <work branch> [origin/developer]`, from the root |
| `/merge`, `/promote`, `/bugfix` | `/caw-merge`, `/caw-promote`, `/caw-bugfix` |
| `bash scripts/aiwp-cmds.sh run <clone> -- git ...` | `bash scripts/caw-work.sh run <work> -- git ...`, from the root; a fetch is a plain `git -C <clone> fetch` (`.claude/rules/process.md` step 4) |
| the CHANGELOG of the changed component | the two changelogs ("CAW rules") |
| the test command of step 3 (level 3) | each test the output of `execute-before-commit.sh` with the base names, through `bash scripts/caw-work.sh run <work> --level 3 -- <test>`, so it is recorded |
| gate phase 1 (level 3) | `bash scripts/caw-work.sh run <work> --level 3 -- bash scripts/check.sh --merge --base origin/developer --i18n-pending`: the deterministic validations of the difference; a work branch gets no check of the area proofs (`SKIP proofs: a work branch`, `bash scripts/check.sh --help`). Never a suite or the test installation because they exist. The clone has no uncommitted change when it runs. Record the sha: `git -C <clone> rev-parse HEAD` |
| `bash scripts/aiwp-cmds.sh index steps-left <name>` of "Which work" | `bash scripts/caw-work.sh run <work> -- bash scripts/caw-work.sh index steps-left <name>`: the index of the work branch, where the step records live; exit 1 refuses before step 1, and `merged` refuses the same way, so phases 1 and 2 never run for it |
| `bash scripts/aiwp-cmds.sh step range <work>/<clone>` of step 5 | `bash scripts/caw-work.sh step range <work>`, after phase 1 |
| `python3 -I -B scripts/session-clones.py --root . --session "$CLAUDE_CODE_SESSION_ID" --namespace aiwp` ("Which work") | `python3 -I -B workspace/scripts/session-clones.py --root . --session "$CLAUDE_CODE_SESSION_ID" --namespace caw`, from the root (`bash scripts/caw-work.sh open` records the owner in the branch's record; `--namespace` only reads a clone of an older command) |
| gate phase 2 | at the root, on `developer` with no change: `git fetch -q origin`, `git merge --ff-only origin/developer` (the first work only; the next ones find the root where the previous left it); the clone's sha still its HEAD and the remote branch (`git ls-remote origin <branch>`), else back to step 4; `git fetch -q <clone> <branch>`, `git merge --ff-only <sha>`. No push here: "Several works, one push" |
| `aiwp-cmds.sh close <work>` | `bash scripts/caw-work.sh close <work>`, once the push of `developer` holds the sha: it deletes the remote work branch and the work folder |
| `gate --end-order` | nothing: the maintenance records no order of `/caw-merge`; its protection is the owner's prompt on the push of `developer` |
| `custom/requests/` and its index | `maintainers/requests/` and its index (`bash scripts/caw-work.sh run <work> -- bash scripts/caw-work.sh index <command>`), committed in the clone; no `custom/` |
| `bash scripts/aiwp-cmds.sh merged <work>/<clone>` after phase 2, `--request <name>` | `bash scripts/caw-work.sh merged <work>` (`--request <name>`), at the place "Ignore from the product skill" gives, its commit pushed by the clone's hooks |
| `attention: way down pending` of step 7 | before step 1, at the root, `git fetch -q origin`; pending: `origin/qa` not in `origin/developer`, or `origin/main` not in `origin/qa`. The merge still runs, and the closing board's `Pending:` says that the owner's `/caw-bugfix --merge <its work>` ends it (`bash scripts/caw-work.sh bugfix down <its work>`) |
| `custom/requests/doing/`; the `request=` line of `bash scripts/aiwp-cmds.sh status <work>` | the status `doing` in the index (`maintainers/requests/doing/`); the `request=` line of `bash scripts/caw-work.sh status <work>` |
| a `ready` request made of a warning the owner chose to fix later | `maintainers/requests/to-do/<kebab-title>.md`, recorded with `bash scripts/caw-work.sh run <work> -- bash scripts/caw-work.sh index add request <kebab-title> ready=true summary=<its title>`, committed with its file |
| `rules/review.md`, `rules/docs.md` | `.claude/rules/review.md`, `.claude/rules/docs.md` (`workspace/rules/docs.md` "CHANGELOG.md" for the changelog rules) |
| the qa of the merge, "code with business rules or their tests" | the `qa` (`.claude/agents/qa.md`) when the range changes scripts, hooks, the installer or their tests (`workspace/scripts/`, `components/scripts/`, `scripts/`, `tests/`, `install.sh`); rules, skills and docs only: no qa. The Docker copy and screens as `.claude/agents/qa.md` says |
| a request with no file | `maintainers/requests/to-do/<name>.md` of the clone, recorded with `bash scripts/caw-work.sh run <work> -- bash scripts/caw-work.sh index add request <name>` and committed with its file before `merged <work> --request <name>`; a loose request has its file, born in `doing` in its branch (`open --request <name> --new`, `.claude/skills/caw-request/SKILL.md`), and `merged <work>` takes it to `dev` like any other |
| a request in `doing` named `<file>.md in progress: <work>` in the closing board (`rules/operation-end.md`) | the form of `.claude/rules/process.md` step 6 |
| `python3 -I -B scripts/session-rename.py closed --request <the request file, now in custom/requests/qa/<project>/>` | `python3 -I -B scripts/caw-session-name.py closed --request <name>.md`, from the root after phase 2 (a bare name is found through the index of `maintainers/`, else in `maintainers/requests/`, `doing/` and `qa/` until `maintainers/` is indexed); `caw-rq-closed-<words>` |
| `python3 -I -B scripts/session-rename.py closed` of a clone of plans and requests, in the session that wrote there | `python3 -I -B scripts/caw-session-name.py closed`, from the root after phase 2: `caw-plan-closed-<words>` or `caw-new-rq-closed-<words>` |

## CAW rules

The flow probe, temporary, for every operation of its table this skill performs (read in full when the skill runs):

@.claude/flow-probe.md

### Several works, one push

The product's "Several works" holds as it is; every work here enters the same `developer`, so they enter in sequence
(its works of one repository) and the push is one, at the end:

- After the first work's phase 2 (the fast-forward at the root, no push), the next work's subagent brings in the
  root's `developer` as the previous one left it: `git fetch -q <the root> developer` in its clone, then
  `git merge -m "Merge developer into <its branch>" FETCH_HEAD` (always `-m`: the default message names a local
  path), and runs phase 1 again on it; then its fast-forward at the root with the new sha. The last work's sha holds
  every work that entered, and phase 1 judged it.
- Once every work entered or has the owner's decision: `git push origin developer`, alone in its call, the one prompt
  of the task ("Push gate": the sha pushed is the one the last phase 1 passed). Then the footer, and each work's
  `bash scripts/caw-work.sh close <work>`, only after that push. A refused push leaves the root ahead of
  `origin/developer`: the closing board's `Pending:` says so, and the same `/caw-merge` pushes it.
- One work: the same, with no subagent; its push right after its phase 2.

### Push gate

This repository is public. `developer` is pushed only after the validations
(`bash scripts/check.sh --merge --base origin/developer --i18n-pending`) passed on that same commit; a work branch is
pushed by the clone's hooks, after the secret scan of what leaves: record `git rev-parse HEAD` after the run, and
push only when HEAD still equals it. Anything written after that run means phase 1 again before the push, never a suite
because the merge happens: a line written after it (an Execution block, a request made of a finding, a document)
runs the validations again, and a fix runs the tests `execute-before-commit.sh` names for its own changes (the
product's step 5), in the clone through `bash scripts/caw-work.sh run <work> -- <test>` so they are recorded
(`.claude/rules/process.md` step 5).

### Fixes and findings after phase 1

- A commit that only adds requests made of the review's findings (`request` answers) never reruns the review: it
  cannot loop or write the same request twice. The work branch is on the remote right after the passing phase 1 (its
  hooks push it; check it with `git ls-remote origin <branch>`).

### The review's evidence

The reviewer's brief carries, as what phase 1 already verified (never to run again), the lines of the passing
`--merge` run (`PASS`, `SKIP` and `FAIL` of the validations) and the execution record of the clone, from the root:
`python3 -I -B workspace/scripts/run-record.py show --root . --clone .work/clones/<work>/claude-cli-agents-workspace`
(each test's command, commit, result and time, recorded by the script, never written by hand).

### The warnings board

The product's step 6 board comes after the Execution block here: its decisions go into that block, and its `request`
answers (Mapping), both in the clone after the board; then the push gate. A company, customer or project name found
in what leaves goes on this board once (`.claude/rules/security.md` "What never goes in").

### Where the session is

- This session has ready clones (the listing of "Which work", Mapping), each on an ordinary branch
  (`<type>/<slug>`): the product's "The merge" with the mapping. Its base (`bash scripts/caw-work.sh record <work>
  base`) is `developer`.
- A clone of plans and requests: a `docs/<slug>` clone that `/caw-draft-prompt` or `/caw-new-request` opened, or the
  clone of a drop, an archive or a repair (`docs/drop-<name>`, `chore/archive-<date>`, `fix/repair-<name>`), whose
  range (`origin/developer..HEAD`, its merges of `developer` aside) changes only `maintainers/plans/`,
  `maintainers/requests/` and `maintainers/archive/` (their `index.json` included); it records no request, so no
  `merged` runs for it. The product's "Plans and requests" with the mapping, over "The
  request to dev" and "The two changelogs" below; its step 2 holds for both changelogs: the index of `maintainers/` is
  their record.
- A clone of `/caw-changelog-update`: a `docs/changelog-update-<yyyy-mm-dd>` clone whose range numbers
  `workspace/CHANGELOG.md`, the root `CHANGELOG.md` or both and holds its request, born in `doing` in the branch. The
  product's "A changelog update" with the mapping: no entry in either changelog ("The two changelogs"), and the
  request to `dev` by `bash scripts/caw-work.sh merged <work> --request <name>`, the request of its branch, since the
  work records none ("The request to dev").
- A clone on `fix-qa/`, `fix-main/` or a way-down branch (`fix-qa-<sha>/`, `fix-main-<sha>/`): never merged here.
  Say so and offer `/caw-bugfix --merge <its work>` (a way down goes on by
  `bash scripts/caw-work.sh bugfix down <work>` under it).
- No clone (none opened in this conversation, and the session not started in one): refuse, commit and push nothing, and
  say why: nothing is committed at the root (`.claude/rules/git.md` "Remote"), so what enters `developer` comes from a
  work branch. Point at the clone flow: `bash scripts/caw-work.sh open <type>/<slug>`, the change written and committed
  there (`/caw-commit`), then `/caw-merge` from the clone; a plan or a request by `/caw-draft-prompt` or
  `/caw-new-request`, which open their clone themselves; a drop, an archive or a repair by `bash scripts/caw-work.sh`,
  which commits it in a clone. The root takes only the fast-forward of phase 2.

### The request to dev

The product's step 8 with the mapping, at the place "Ignore from the product skill" gives it; never for a clone of
plans and requests ("Where the session is"). The request: the `request=` line of
`bash scripts/caw-work.sh status <work>`, else the one the session ran; its file where it is,
`maintainers/requests/doing/<name>.md`, or `to-do/` for one that never went through `doing`. `merged` records `repos`
(`claude-cli-agents-workspace` at the work's `HEAD`) and makes one commit,
`chore(requests): merged <name> into developer`, checked by `index.py shape` before it is made; refused, the move
written is put back too. Delivered by the other work (`developer` already holds it in `dev` or beyond): `merged`
commits nothing, and the rest of the branch enters as it is. A fix after phase 1 that changes the work: run `merged`
again after its commit, so `repos` records the new `HEAD`.

### The two changelogs

The product's step 2, in two changelogs, in the groups of `.claude/rules/docs.md` "Changelogs" (`### <title>
(minor|patch)` under `## [Unreleased]`, no version number, the categories as `####` inside):

- Each change goes into its group: the group of the same subject already in `Unreleased`, else a new one on top. The
  merge chooses the group and its size and never writes a number; a patch group that takes a big change grows to
  minor. A fix of what entered the same `Unreleased` adjusts the original entry inside its group, never a `Fixed`
  entry.
- Every entry is a functional summary (`workspace/rules/docs.md` "CHANGELOG.md"): what changed for its reader, in one
  short sentence, never a list of files or business rules in detail.
- **Product**, `workspace/CHANGELOG.md`: only a product change (`docs/releases.md` "Versions"), for someone who uses
  the workspace, with what they must do after updating, if anything.
- **Repository**, `CHANGELOG.md` at the root: every change, in the same groups as the product's (same title, size and
  order) plus groups of the maintenance alone. In a group the product took part in: one `- Product: ...` line per thing
  the product did (several entries of one subject in one line), in a few words, the last one ending with a link to
  `workspace/CHANGELOG.md`; then, when the maintenance took part, one `- Maintenance: ...` line saying what changed
  for whoever maintains it, naming the `/caw-*` command used. Categories only for what the maintenance did alone, in
  its own group or as `####` categories after those lines.
- A clone of plans and requests writes none, nor a clone of `/caw-changelog-update`, which left its own group in each
  file it numbered ("Where the session is").
- Written by hand from the diff, or through `python3 -I workspace/scripts/flow-version.py entry --group "<title>"
  --size minor|patch [--category <name>] --text "<entry>" <file>`. The validations of phase 1 refuse an `Unreleased`
  out of the group form, with the file and the line.

### The adoption of the flow

Once, right after the merge that brings the git flow (`git-flow` BR-30, AC-11), the owner creates `qa` on the remote
at the tip of `origin/main`, only when the remote has no `qa` yet (checked first; an existing `qa` is never moved), in
a terminal outside Claude Code, at the root (the root guard refuses a push of `qa` from a session): the exact commands
are in `docs/releases.md` "Adoption". Until then, `/caw-promote` refuses (`origin has no
qa`). Say it under `Pending:` in the closing board of that merge.
