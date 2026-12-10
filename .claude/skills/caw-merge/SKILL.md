---
name: caw-merge
description: "Take the work of this session into developer through the gates, writing the two changelogs (CHANGELOG.md of the repository, workspace/CHANGELOG.md of the product) under Unreleased and moving the request to dev. No parameter: the clone of this session in .work/clones/; with no clone it refuses, committing nothing. A fix of qa or main and its way down are /caw-bugfix's; a promotion is /caw-promote's. Use only when the owner asks."
disable-model-invocation: true
model: claude-opus-5-5
effort: high
---

@workspace/rules/skills/merge/SKILL.md

Read that file in full and follow it as the procedure, with the sections below over it: they win where they differ.
Running `/caw-merge` is the owner's order for the push of `developer`, the one prompt of a task; the work branch is
pushed by the clone's hooks (`tests/caw-work.sh`). `/caw-merge` takes no parameter: typed with one, say so and ask
the owner to type `/caw-merge` alone.

---

## Ignore from the product skill

- The place of step 8 ("The request to dev") after phase 2: this repository is public, so the Execution block and the
  move to `dev` are written and committed in the clone right after the changelogs, before phase 1,
  where the validations' company-terms scan and the review judge them. Nothing reaches `developer` unscanned. The sha
  its `repos` records is the work's `HEAD` before that commit (phase 1 judges it with the move on top).
- Step 3's test command of the project: here no suite runs because the merge happens (`.claude/rules/process.md`
  step 5); phase 1 is the validations and the check of the recorded proofs (Mapping).
- "Which work" through `aiwp-cmds.sh status` and `git-flow.py base`: here "Where the session is", below; the
  destination is always `developer`.
- Step 1's merge of another base, the gate's merge lock and its "carries N commit(s)" way out, and the "way down
  pending" line of step 7: a `fix-qa/` or `fix-main/` clone, and a way-down clone (`fix-qa-<sha>/`, `fix-main-<sha>/`),
  never come here (CAW rules).
- Step 6's question for a base that publishes to production: `developer` publishes nothing here.
- The review of the product's skill: here `.claude/rules/review.md` (the same three questions, effort `medium` into
  `developer`, and this repository's hard rules).

## Mapping

| Product | Here |
| --- | --- |
| `/merge`, `/promote`, `/bugfix` | `/caw-merge`, `/caw-promote`, `/caw-bugfix` |
| `bash scripts/aiwp-cmds.sh run <clone> -- git ...` | `bash tests/caw-work.sh run <work> -- git ...`, from the root |
| the CHANGELOG of the changed component | the two changelogs ("CAW rules") |
| the test command of step 3 and gate phase 1 (level 3) | `bash tests/caw-work.sh run <work> --level 3 -- bash tests/check.sh --merge --base origin/developer --i18n-pending` (it sets `AIWP_TERMS_FILE` to the root's terms list): the deterministic validations of the difference, then the check of the proofs, each proof of an area the difference touches read from the execution record of the clone, and one missing run there, alone, and recorded (`bash tests/check.sh --help`). Never a suite or the test installation because they exist: the installer's area calls the test installation as its proof, through that check. The clone has no uncommitted change when it runs. Record the sha: `git -C <clone> rev-parse HEAD` |
| gate phase 2 | at the root, on `developer` with no change: `git fetch -q origin`, `git merge --ff-only origin/developer`; the clone's sha still its HEAD and the remote branch (`git ls-remote origin <branch>`), else back to step 4; `git fetch -q <clone> <branch>`, `git merge --ff-only <sha>`, then, alone in its call, `git push origin developer` |
| `aiwp-cmds.sh close <work>` | `bash tests/caw-work.sh close <work>`, once `developer` holds the sha: it deletes the remote work branch and the work folder |
| `custom/requests/` and its index | `maintainers/requests/` and its index (`python3 -I -B workspace/scripts/index.py --root maintainers`), committed in the clone; no `custom/` |
| `bash scripts/aiwp-cmds.sh merged <work>/<clone>` after phase 2, `--request <name>` | `bash tests/caw-work.sh merged <work>` before phase 1, its commit pushed by the clone's hooks |
| `custom/requests/doing/`; the `request=` line of `bash scripts/aiwp-cmds.sh status <work>` | the status `doing` in the index (`maintainers/requests/doing/`); the `request=` line of `bash tests/caw-work.sh status <work>` |
| a `ready` request made of a warning the owner chose to fix later | `maintainers/requests/to-do/<kebab-title>.md`, recorded with `bash tests/caw-work.sh run <work> -- python3 -I -B workspace/scripts/index.py --root maintainers add request <kebab-title> ready=true summary=<its title>`, committed with its file |
| `rules/review.md`, `rules/docs.md` | `.claude/rules/review.md`, `.claude/rules/docs.md` (`workspace/rules/docs.md` "CHANGELOG.md" for the changelog rules) |
| the qa of the merge, "code with business rules or their tests" | the `qa` (`.claude/agents/qa.md`) when the range changes scripts, hooks, the installer or their tests (`workspace/scripts/`, `tests/`, `install.sh`); rules, skills and docs only: no qa. No Docker copy, Bruno or screens |
| a request with no file | the loose request's `.work/requests/<file>`, written as `maintainers/requests/to-do/<name>.md` with its Execution block and recorded with `index.py add request <name>`, committed; then `merged <work> --request <name>` |
| `python3 -I -B scripts/session-rename.py closed --request <the request file, now in custom/requests/qa/<project>/>` | `python3 -I -B tests/caw-session-name.py closed --request <name>.md`, from the root after phase 2 (a bare name is found through the index of `maintainers/`, else in `maintainers/requests/`, `doing/` and `qa/` until `maintainers/` is indexed); `rq-closed-<words>` |
| `python3 -I -B scripts/session-rename.py closed` of a clone of plans and requests, in the session that wrote there | `python3 -I -B tests/caw-session-name.py closed`, from the root after phase 2: `plan-closed-<words>` or `new-rq-closed-<words>` |

## CAW rules

The flow probe, temporary, for every operation of its table this skill performs (read in full when the skill runs):

@.claude/flow-probe.md

### Push gate

This repository is public. `developer` is pushed only after the validations and the check of the proofs
(`bash tests/check.sh --merge --base origin/developer --i18n-pending`) passed on that same commit; a work branch is
pushed by the clone's hooks, after the company-terms scan: record `git rev-parse HEAD` after the run, and push only
when HEAD still equals it. Anything written after that run means phase 1 again before the push, never a suite
because the merge happens: the same `--merge` command, whose check reads the record, so a line written after it (an
Execution block, a request made of a finding, a document) runs the validations again and no proof, and a fix that
changes an area runs the proofs of that area again, and only those (`.claude/rules/process.md` step 5).

### Fixes and findings after phase 1

- The Execution block records only results seen: after any fix (a failed phase 1, a BLOCKER, a warning answered
  `fix`), it is updated before phase 1 runs again, and its checks name the commands of the passing run and the proofs
  it read from the record or ran.
- A fix is proven in the clone by the proofs of the areas it changes (`bash tests/check.sh --list`), run through
  `bash tests/caw-work.sh run <work> -- <proof>` so they are recorded; phase 1 then reads them.
- A commit that only adds requests made of the review's findings (`request` answers) reruns phase 1, which runs the
  validations and no proof, and never the review: it cannot loop or write the same request twice. The work branch is
  on the remote right after the passing phase 1 (its hooks push it; check it with `git ls-remote origin <branch>`).

### The review's evidence

The reviewer's brief carries, as what phase 1 already verified (never to run again), the lines of the passing
`--merge` run (`PASS`, `SKIP` and `FAIL` of the validations, and each `proof <area>/<name>:` line) and the execution
record of the clone, from the root:
`python3 -I -B workspace/scripts/run-record.py show --root . --clone .work/clones/<work>/claude-cli-agents-workspace`
(each proof's command, commit, result and time, recorded by the script, never written by hand).

### The warnings board

The product's warnings board (its step 6, `workspace/rules/git.md` "Waves") holds here, before phase 2, and the merge
goes on only after the owner decided every warning; a stage closed with warnings still open: they come first. The
decisions go into the Execution block, and a `request` answer is a `ready` request in `maintainers/requests/to-do/`
with its entry in the index, both written in the clone after the board; then phase 1 runs again (the push gate): the
validations, and the proofs only of an area a `fix` changed.

### Where the session is

- This session opened a clone (`.work/clones/<work>/<clone>`, named in the conversation) on an ordinary branch
  (`<type>/<slug>`): the product's "The merge" with the mapping. Its base (`git -C <clone> config caw.base`) is
  `developer`.
- A clone of plans and requests: a `docs/<slug>` clone that `/caw-draft-prompt` or `/caw-new-request` opened, whose
  range (`origin/developer..HEAD`, its merges of `developer` aside) changes only `maintainers/plans/` and
  `maintainers/requests/` (their `index.json` included). The product's "Plans and requests" with the mapping, over "The
  request to dev" and "The two changelogs" below: the session ran no request, so none is taken as "the one the session
  ran"; no Execution block, no `merged` and nothing moved to `dev`: the requests it brings stay in `to-do`, as
  `/caw-new-request` recorded them in the index, so `/caw-request <name>` takes them after the merge; no qa; the
  review's request is the owner's text and answers in the conversation that wrote them, quoted with where they came
  from. The session name: the product's step 10 of "Plans and requests" with the mapping (`plan-closed-<words>` or
  `new-rq-closed-<words>` in the session that wrote in the clone; no rename from another). Changelogs: no entry in
  either: the index of `maintainers/` (its history and Execution blocks) is their record. The closing board's
  `➜ Next:` offers `/caw-request <name>` for each request
  it brought in.
- A clone on `fix-qa/`, `fix-main/` or a way-down branch (`fix-qa-<sha>/`, `fix-main-<sha>/`): never merged here.
  Say so and offer `/caw-bugfix` (a way down goes on by `bash tests/caw-work.sh down <work>` under it).
- No clone (none opened in this conversation, and the session not started in one): refuse, commit and push nothing, and
  say why: nothing is committed at the root (`.claude/rules/git.md` "Remote"), so what enters `developer` comes from a
  work branch. Point at the clone flow: `bash tests/caw-work.sh open <type>/<slug>`, the change written and committed
  there (`/caw-commit`), then `/caw-merge` from the clone; a plan or a request by `/caw-draft-prompt` or
  `/caw-new-request`, which open their clone themselves. The root takes only the fast-forward of phase 2 and the
  transition commits of `bash tests/caw-work.sh` (start, put back, drop, archive).
- Before step 1, at the root: `git fetch -q origin`, then whether a way down is pending (`origin/qa` not in
  `origin/developer`, or `origin/main` not in `origin/qa`). Pending: the merge still runs, but say in the closing board's `Pending:`
  that a fix of `qa` or `main` has not gone down yet, and that `/caw-bugfix` ends it
  (`bash tests/caw-work.sh down <its work>`).

### The request to dev

The product's step 8, in the clone, before phase 1 ("Ignore from the product skill"); never for a clone of plans and
requests ("Where the session is"): the request is the one the work records (the `request=` line of
`bash tests/caw-work.sh status <work>`), else the one the session ran. Its Execution block appended to its file where it
is (`maintainers/requests/doing/<name>.md`, or `to-do/` for one that never went through `doing`), not committed; then
`bash tests/caw-work.sh merged <work>` (`--request <name>` for a request the work does not record). It moves the request
to `dev` through `workspace/scripts/index.py` (`doing -> dev`, or `to-do -> dev`), records `repos`
(`claude-cli-agents-workspace` at the work's `HEAD`), and makes one commit,
`chore(requests): merged <name> into developer`, holding only the file with its block, the move and that entry, checked
by `index.py shape` before it is made; never move the file or edit the index by hand. Refused (another change not
committed, a commit that is not that request alone): nothing is committed and the move written is put back; say why,
settle it, run it again; run again right after its commit, it says `already`. A fix after phase 1 that changes the work:
run `merged` again after its commit, so `repos` records the new `HEAD`. `bash tests/caw-work.sh close <work>` after the
merge moves nothing. It stays in `dev` until `/caw-promote qa` moves it to `qa` inside its version commit
(`.claude/skills/caw-promote/SKILL.md`).

The closing board (the product's step 10) never offers a request in `doing` (its status in the index) as the
next one to run: it names it `<name> in progress: <work>`, the words `in progress:` in English (the `request=` line of
`bash tests/caw-work.sh status`; none: the `stale:` line), with no `/caw-request` command
(`.claude/rules/process.md` step 6).

### The two changelogs

Both follow `workspace/rules/docs.md` "CHANGELOG.md" with `.claude/rules/docs.md` "Changelogs" over it: the entries go
under `## [Unreleased]`, with no version number (an old `## [X.Y.Z] - Unreleased` header becomes `## [Unreleased]`),
in groups of one subject each, `### <title> (minor|patch)` with the categories as `####` inside; `/caw-promote`
numbers each group as a version of its own.

- Each change goes into its group: the group of the same subject already in `Unreleased`, else a new one on top. The
  merge chooses the group and its size and never writes a number; a patch group that takes a big change grows to
  minor. A fix of what entered the same `Unreleased` adjusts the original entry inside its group, never a `Fixed`
  entry.
- **Product**, `workspace/CHANGELOG.md`: only a change to `workspace/` or `install.sh`, in detail, for someone who uses
  the workspace, with what they must do after updating, if anything.
- **Repository**, `CHANGELOG.md` at the root: every change, in the same groups as the product's (same title, size and
  order) plus groups of the maintenance alone. In a group the product took part in: one `- Product: ...` summary line
  per thing the product did (its name and a few words, no detail), the last one ending with a link to
  `workspace/CHANGELOG.md`; then, when the maintenance took part, one `- Maintenance: ...` line citing its `caw-`
  references (the `/caw-*` skills, the `tests/caw-*` scripts, the `.claude/` layers through which the maintenance uses
  the change). Detail only for what the maintenance did alone, in its own group or as `####` categories after those
  lines.
- A clone of plans and requests writes none ("Where the session is").
- Written by hand from the diff, or through `python3 -I workspace/scripts/flow-version.py entry --group "<title>"
  --size minor|patch [--category <name>] --text "<entry>" <file>`. The validations of phase 1 refuse an `Unreleased`
  out of the group form, with the file and the line.

### The adoption of the flow

Once, right after the merge that brings the git flow (`git-flow` BR-30, AC-11), the owner creates `qa` on the remote
at the tip of `origin/main`, only when the remote has no `qa` yet (checked first; an existing `qa` is never moved), in
a terminal outside Claude Code, at the root (the root guard refuses a push of `qa` from a session): the exact commands
are in `docs/releases.md` "Adoption". Until then, `/caw-promote` refuses (`origin has no
qa`). Say it under `Pending:` in the closing board of that merge.

Never merge with a failing check or an open BLOCKER. Never move `developer` by any other command (but the transition
commits of `bash tests/caw-work.sh`: start, put back, drop, archive; `.claude/rules/git.md` "Remote"), nor `qa`,
`main` or a tag: they move only by `/caw-promote` and `/caw-bugfix`. Never rewrite any of them.
