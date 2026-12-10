---
name: bugfix
description: "Fix qa (/bugfix qa: a new homologation candidate X.Y.Z-rc.N) or production (/bugfix main: a patch X.Y.(Z+1)) from its last version, in every repository of projects/ the fix touches, as one unit: the fix branches from the last version, the gate and the review, the publication with its version and tag in dependency order, then the way down (main -> qa -> developer, qa -> developer) one step at a time, carrying only the fix. It never deploys and deletes nothing but the merged work branches. Only the person runs it: the model never invokes it, and the scripts refuse unless the person typed /bugfix qa or /bugfix main in this session."
argument-hint: "qa|main [<description> | <request file>]"
disable-model-invocation: true
model: claude-opus-5-5
effort: high
---

Reply in the language of the conversation. Fixing `qa` or `main` is the person's decision only: never judge whether a defect deserves a fix of `qa` or `main` instead of an ordinary request, and never ask the person to let you run one; offer `/bugfix qa` or `/bugfix main`. The person's `/bugfix` is the order: the `UserPromptSubmit` hook records it, and `bash scripts/aiwp-cmds.sh bugfix ...`, the way-down clones and the gate's merge of a way down refuse inside the session without it; a `/bugfix qa` is no order for `main`. Under it, every branch, commit, push, tag and way down of the fix happens with no question in between (git-flow BR-8). A `/merge` or a `/promote` is no order to fix, nor a `/bugfix` one to merge or to promote. The flow (which branch enters which): `python3 -I scripts/git-flow.py table`; never copy it. Every command: `bash scripts/aiwp-cmds.sh bugfix --help`.

- `/bugfix qa [<description>]`: a defect found in homologation; the fix starts from the last candidate of `qa` and is published as the next candidate of the cycle (`v1.1.0-rc.1` -> `v1.1.0-rc.2`): the homologation of that version starts again.
- `/bugfix main [<description>]`: a defect in production; the fix starts from the last version of `main` and is published as its patch (`v1.0.0` -> `v1.0.1`). Never a major.
- The description, or a request file it names (`custom/requests/<file>`), says what to fix; neither: ask for it in one question. Any other first argument: say the two forms and stop.

## The fix

1. The projects and repositories the fix touches: from the description or the request, the defect's code and the repositories that use it (`python3 -I scripts/flow-deps.py` for the graph). A library and the application that uses it are one fix: one work, one branch name, one clone per repository.
2. Before anything: an earlier fix not yet taken down (`attention: way down pending` in the state of the project, `bash scripts/aiwp-project-state.sh <repo>`) is ended first: `bash scripts/aiwp-cmds.sh bugfix down <its work>`. A fix ends only when its last step is merged; one at a time.
3. Open: `bash scripts/aiwp-cmds.sh open <work> <repo>... --branch fix-qa/<slug>` (or `fix-main/<slug>`). Each clone starts from the last version of `qa` or `main` of the remote, never from `developer`. Never merge another permanent branch into it: the merge lock refuses a fix that carries a commit of `developer`.
4. The fix in each clone, with the tests of a work session (levels 1 and 2 of `rules/quality.md` "Test levels"), and its entry in `CHANGELOG.md` under `## [Unreleased]`, `### Fixed` (no entry: nothing to publish). A repository that must use the fixed version of another one of the same fix writes that version in its manifest in the fix itself: `bash scripts/aiwp-cmds.sh bugfix plan <work>` names the version each publishes once the gate passed.
5. The gate's phase 1 on each clone: `bash scripts/aiwp-cmds.sh gate <work>/<clone> --test "<command>"`, the complete test of the difference against `qa` or `main` (level 3 of `rules/quality.md` "Test levels": its README "How to test", narrowed to the tests of what the fix changes and what calls it when its runner can). Judged against `qa` or `main`. A failure: fix in the clone, phase 1 again.
6. The review, as in `/merge` step 5 (`rules/skills/merge/SKILL.md`, `rules/review.md`): one `reviewer` per project with effort `high` (a fix goes straight to homologation or production), the range each phase 1 printed, the request or description, the audit; BLOCKERs fixed in the clone (back to step 5), warnings to the warnings board (`rules/git.md` "Waves"), every one decided before step 7.
7. The plan: `bash scripts/aiwp-cmds.sh bugfix plan <work>`: per repository, in publication order (dependencies first), the version it publishes. A `STOP`: settle it (a version already used, `main` behind a newer final: tell the person) before step 8.
8. First, the session name: `python3 -I -B scripts/session-rename.py done` (the fix is ready: `fix-<words>` becomes `fix-done-<words>`; its exits as `rules/operation-end.md` "The session name" says). Then the publication: `bash scripts/aiwp-cmds.sh bugfix publish <work> --test "<repo>=<build and unit tests>"... [--untested <repo>]...`. Per repository: the version commit `chore(release): <tag>` on the commit the gate judged (`CHANGELOG.md` released as the new candidate or the patch), its tests, then the destination and the annotated tag in one atomic push, in dependency order; the fix branch leaves the remote; then the first step of the way down.
   - A failing test: nothing moved; fix in the clone, back to step 5.
   - `pull request <url> opened from bugfix-<qa|main>/<tag>` (a protected destination, BR-35): nothing is tagged. Tell the person to merge that pull request; then the same `bugfix publish <work>` under the same `/bugfix` tags the destination when it holds the tree the gate judged, deletes that branch and goes on with the way down. `waits for its merge`: not merged yet. Never open a pull request yourself.
   - A stop or an interruption: settle what it names, then the same command again under the same `/bugfix`: a version commit, a passed test and a tag on its commit are never made again.

## The way down

Each step carries the published fix one branch down (`main` -> `qa`, then `qa` -> `developer`; `qa` -> `developer` for a `qa` fix), so `main` stays in `qa` and `qa` in `developer`. `bugfix publish`, and then `bash scripts/aiwp-cmds.sh bugfix down <work>`, open each step: a way-down clone `.work/clones/<work>-to-<lower>/<clone>` on `fix-<upper>-<sha>/<slug>`, from the tip of the branch below, with the fix merged and its `CHANGELOG.md` rebuilt (the fix's version below the newer ones; the development version and `Unreleased` never go back). Never open a way-down branch yourself: `open` refuses it.

1. `conflict: ... <files>`: adapt each file in that clone, keeping the fix and the newer work of the branch below (a version or a dependency never lowered), `git add`, `git commit` (the merge's own commit).
2. The gate on the way-down clone: phase 1 (`gate <work>-to-<lower>/<clone> --test "<command>"`; the way down runs no new test, `rules/quality.md` "Tests": a clean merge, its build command only; a conflict adapted, the tests of what the adaptation touches), the review of what the step changes beyond the fix (a conflict adapted: one `reviewer`, effort `medium`; a clean merge: no review), then `bash scripts/aiwp-cmds.sh gate --merge <work>-to-<lower>/<clone> <sha>` under the same `/bugfix` (never a `/merge`). A protected `qa`: `pull request <url> opened from bugfix-qa/<step>`; tell the person to merge it (a merge commit, a fast-forward or a squash of the tree the gate judged), then the same `gate --merge` goes on.
3. `bash scripts/aiwp-cmds.sh bugfix down <work>` again: the next step, until `closing check: passed` and `fix done` (the tag on the published commit, that commit in every branch below, no way down pending, no work branch left). Then the footer's command ("The end of the operation"), and only then `bash scripts/aiwp-cmds.sh close <work>` and each `close <work>-to-<lower>`: the closes delete the folders the footer reads.
4. A state no step matches (`no longer holds`): stop and tell the person; never move a branch or a tag by hand.

## The end

1. A request the fix ran: its `## Execution` block (as `/merge` step 8), written where the request is and committed by path in `custom/`. `/bugfix` moves no request and writes no tag into one (`rules/git.md` "Requests"): its status stays, and `bash scripts/aiwp-cmds.sh index show <name>` reads the tags from git.
2. Right before the closing board, the session name: `python3 -I -B scripts/session-rename.py closed` (the hook named the session `fix-<words>`; it becomes `fix-closed-<words>`; its exits as `rules/operation-end.md` "The session name" says).
3. The closing board of `rules/operation-end.md` "The closing board", `FIXED: <tags> → <qa|main> (<sha>)`: `fix done`, per repository its tag and commit, the tests and gates run, the reviews and the decision of each warning, each step of the way down with its conflicts and how they were adapted, the request whose Execution block was written. A `/bugfix qa` of what stopped a `/promote main` (`rules/skills/promote/SKILL.md` "What a promotion finds"): its `➜ Next:` offers `/promote main` again, on the new candidate. A `/bugfix qa` of a defect the review of the integration of a `/promote qa` found (the same section): the new candidate ends it, and nothing else runs again.

Never move `developer`, `qa` or `main`, nor create a tag, by any other command: a fix and its way down only by `bash scripts/aiwp-cmds.sh bugfix` and the gate under `/bugfix`, a work branch only by `/merge`, a promotion only by `/promote`.

## The end of the operation

@rules/operation-end.md

The flow probe, at the end of each operation below:

- `bugfix request:<name>` (the request the fix ran; none: `bugfix work:<work>`), per repository, after the publication: `--root custom`, `--remote-at <the repository>`, the sha of its version commit, `--branch qa|main`, `--tag <its tag>`.

The footer: `--work .work/clones/<work>` and one `--work .work/clones/<work>-to-<lower>` per way-down work, run in step 3 of "The way down" before the closes.
