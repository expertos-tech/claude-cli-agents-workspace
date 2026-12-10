---
name: caw-bugfix
description: "Fix qa (/caw-bugfix qa: the next candidates) or production (/caw-bugfix main: the patches) of this repository from its last version, in its two tag series (the maintenance's vmX.Y.Z always, the product's vX.Y.Z when the fix changes it): the fix clone, the proof of what it touches and the review, the publication with its version and tag, then the way down (main -> qa -> developer, qa -> developer) one step at a time. It never deploys. Only the owner runs it: the model never invokes it, and bash tests/caw-work.sh bugfix and down refuse in the session unless the owner typed /caw-bugfix qa or /caw-bugfix main."
argument-hint: "qa|main [<description> | <request file>]"
disable-model-invocation: true
model: claude-opus-5-5
effort: high
---

@workspace/rules/skills/bugfix/SKILL.md

Read that file in full and follow it as the procedure, with the sections below over it: they win where they differ.
The owner's `/caw-bugfix` is the order: the `UserPromptSubmit` hook `tests/caw-order.py` records it, and
`bash tests/caw-work.sh bugfix` and `down` refuse in the session without it (a `/caw-bugfix qa` is no order for
`main`). Under it, every branch, commit, push, tag and way down of the fix happens with no question in between
(git-flow BR-8): the script makes them from the root, and no `git push` of the session asks. Any other push keeps
asking.

---

## Ignore from the product skill

- Projects, several repositories, the dependency graph (`flow-deps.py`), `bugfix plan` and the publication order:
  here one repository and one product, so no project question.
- `bash scripts/aiwp-cmds.sh bugfix publish ... --test`: here no suite runs because the fix is published: the
  session runs the plan of its proof (the check of a merge: the validations and the recorded proofs of the areas the
  fix touches) before the publication, which refuses without its recorded pass, and the version commit is the
  session's ("CAW rules").
- The gate's phase 2 of a way-down clone (`gate --merge`): here `bash tests/caw-work.sh down <work>` publishes it.
- The request committed by path in `custom/`: here in the fix clone.

## Mapping

| Product | Here |
| --- | --- |
| `/bugfix`, `/merge`, `/promote` | `/caw-bugfix`, `/caw-merge`, `/caw-promote` |
| `bash scripts/aiwp-cmds.sh open <work> <repo>... --branch fix-qa/<slug>` | `bash tests/caw-work.sh open fix-qa/<slug>` (or `fix-main/<slug>`), from the root; `--request <name>` after `start` as in `/caw-request` |
| `bash scripts/aiwp-project-state.sh <repo>`, `attention: way down pending` | at the root, `git fetch -q origin`; pending: `origin/qa` not in `origin/developer`, or `origin/main` not in `origin/qa` |
| the gate's phase 1 | the command of the line `proof: run in the clone:` of `bugfix <work> --version`, through `bash tests/caw-work.sh run <work> -- ...`: `bash tests/check.sh --merge --base origin/qa --i18n-pending`; a fix of `main`: `bash tests/check.sh --merge --base origin/main` (strict: the translations of what it changes in the fix) |
| `bash scripts/aiwp-cmds.sh bugfix publish <work>` | `bash tests/caw-work.sh bugfix <work> --version`, the version commit, then `bash tests/caw-work.sh bugfix <work> <tags>` |
| `bash scripts/aiwp-cmds.sh bugfix down <work>` | `bash tests/caw-work.sh down <work>` |
| `custom/requests/` and its index, `index show <name>` | `maintainers/requests/` and its index, `python3 -I -B workspace/scripts/index.py --root maintainers show <name>` |
| `CHANGELOG.md` of the repo | the root `CHANGELOG.md` (the maintenance's version) always and, for a fix of the product, `workspace/CHANGELOG.md` (the product's), each under `## [Unreleased]`, `### Fixed` |
| `rules/review.md` | `.claude/rules/review.md` |
| `python3 -I -B scripts/session-rename.py done [--suffix]`, `closed` | `python3 -I -B tests/caw-session-name.py done [--suffix]` (`fix-done-<words>`, right before the publication), `closed` (`fix-closed-<words>`), from the root (the root's hook `tests/caw-session-name.py hook` named the session `fix-<words>` at `/caw-bugfix`) |

## CAW rules

The flow probe, temporary, for every operation of its table this skill performs (read in full when the skill runs):

@.claude/flow-probe.md

- A fix of `qa` or `main` follows the two tag series (git-flow part 2, BR-10, BR-11): the maintenance's tag always,
  since the root `CHANGELOG.md` records the fix; the product's only when the fix changes `workspace/` or
  `install.sh`, and then the root `CHANGELOG.md` records that publication under `### Product`. So a fix of the
  maintenance alone (`CLAUDE.md`, `.claude/`, `tests/`, `docs/`...) in `qa` or `main` is a `/caw-bugfix` too, with
  only `vmX.Y.Z-rc.N` or `vmX.Y.Z`.
- Open: `bash tests/caw-work.sh open fix-qa/<slug>` (or `fix-main/<slug>`): the clone starts from the last version
  tag of `qa` or `main`, never from `developer` (`git-flow.py start`). The commits go on that branch (its pre-commit
  holds the base); its hooks push it after the terms scan.
- The fix with a test that fails without it, and its entries under `## [Unreleased]`, `### Fixed`, in the category
  form and never a group (`.claude/rules/docs.md` "Changelogs"): `qa` joins them to its newest candidate section as
  the next `rc`, `main` makes them the patch of its newest final version. In the root `CHANGELOG.md` always, in `workspace/CHANGELOG.md` too for a fix of the product (no entry: nothing to publish). A doc it changes that has a translation: the translation in the fix.
- The proofs of the areas the fix touches (`bash tests/check.sh --list`), each through
  `bash tests/caw-work.sh run <work> -- <proof>` as a stage runs them (`.claude/rules/process.md` step 4), never a
  suite of an area it does not touch; then the review as the product's step 6 (one `reviewer`, effort `high`, the
  range `origin/<qa or main>..HEAD`); warnings to the warnings board, every one decided before the publication.
- The version: `bash tests/caw-work.sh bugfix <work> --version` releases the changelogs as the next candidates
  (`qa`) or the patches (`main`, with `workspace/VERSION` for a product version) and prints one `version:` line per
  series; with a product version, the root `CHANGELOG.md` also records it under `### Product`. `<tags>` below is
  what it printed, product first, separated by a space. A request the fix ran: its `## Execution` block (as
  `/caw-merge`'s), written in the fix clone where the request is (`index.py show <name>` names its path), committed
  with the fix. `/caw-bugfix` moves no request and writes no tag or publication line into one: its status stays,
  and `index.py show <name>` reads the tags from git. One commit `chore(release): <tags>` (pushed by the hooks).
  Then the plan of its proof, the line `proof: run in the clone:` that `--version` printed (the mapping), word for
  word through `bash tests/caw-work.sh run <work> -- ...` on that commit with nothing uncommitted: it reads the
  passes recorded while the fix was made (the version commit changes only records) and runs one missing there, and
  run records its pass for the publication.
- The publication: `bash tests/caw-work.sh bugfix <work> <tags>`: refused, nothing moved, with no recorded pass of
  the plan on HEAD (`no recorded passing proof`, naming the run to make); the merge lock (only the fix's own commits), the
  terms scan, one atomic push of `qa` or `main` and the annotated tags; the fix branch leaves the remote. A protected
  `qa` or `main`: `pull request <url> opened from bugfix-<qa|main>/<first tag>` (the product's route,
  `workspace/scripts/lib/flow-pr.sh`; gh, or `AIWP_GH`), nothing tagged; tell the owner to merge it, then the same
  command tags it on the merge that holds that tree and deletes that branch. `waits for its merge`: not merged yet.
- The way down (the product's "The way down"): `bash tests/caw-work.sh down <work>`, one step each run, until
  `fix done` and `closing check: passed`. A branch inside the one above moves by a fast-forward; otherwise a way-down
  clone `.work/clones/<work>-to-<lower>/` on `fix-<upper>-<sha>/<slug>`, with the upper commit merged: `conflict:` adapt
  the files there (the dated sections below the `Unreleased` one of `developer`; `workspace/VERSION` never lowered),
  `git add`, `git commit`; then `down <work>` again. No suite runs in a way down: a clean merge carries commits
  already proven and is published with no proof; an adapted one is refused (`no recorded passing proof`) with the
  plan of what the adaptation touches (`proof: run in the clone:`, the validations and the proofs of the areas of
  `tests/proofs.json` of the files it adapted): run each command, word for word, through
  `bash tests/caw-work.sh run <work>-to-<lower> -- ...`, and one `reviewer` (effort `medium`) on what the step
  changes beyond the fix; then `down <work>` again. A
  protected `qa`: the step opens `pull request <url> opened from bugfix-qa/<step>`; once the owner merges it,
  `down <work>` again deletes that branch and goes on. Then the footer's command (the product's "The way down" step
  3: `--work .work/clones/<work>` and one `--work .work/clones/<work>-to-<lower>` per way-down work), and only then
  `bash tests/caw-work.sh close` each work: the close deletes the folders the footer reads.
- `main` published with a product version: the GitHub release only when the owner asks (it asks: `gh release`), and
  a fresh `install.sh` picks up the `vX.Y.Z`.

Never move `developer`, `qa` or `main`, nor create or push a tag, by any other command: the root guard and the facade
refuse it in the session, and only `bash tests/caw-work.sh promote`, `bugfix` and `down` do it.
