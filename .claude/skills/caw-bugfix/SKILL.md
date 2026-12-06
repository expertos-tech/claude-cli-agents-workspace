---
name: caw-bugfix
description: "Fix qa (/caw-bugfix qa: the next candidate vX.Y.Z-rc.N) or production (/caw-bugfix main: the patch vX.Y.(Z+1)) of this repository's product from its last version: the fix clone, the suite and the review, the publication with its version and tag, then the way down (main -> qa -> developer, qa -> developer) one step at a time. It never deploys. Only the owner runs it: the model never invokes it, and bash tests/caw-work.sh bugfix and down refuse in the session unless the owner typed /caw-bugfix qa or /caw-bugfix main."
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
- `bash scripts/aiwp-cmds.sh bugfix publish ... --test`: here the session runs the suite before the publication, and
  the version commit is the session's ("CAW rules").
- The gate's phase 2 of a way-down clone (`gate --merge`): here `bash tests/caw-work.sh down <work>` publishes it.
- The request committed by path in `custom/`, and "The session name": here in the fix clone; no session rename.

## Mapping

| Product | Here |
| --- | --- |
| `/bugfix`, `/merge`, `/promote` | `/caw-bugfix`, `/caw-merge`, `/caw-promote` |
| `bash scripts/aiwp-cmds.sh open <work> <repo>... --branch fix-qa/<slug>` | `bash tests/caw-work.sh open fix-qa/<slug>` (or `fix-main/<slug>`), from the root; `--request <name>` after `start` as in `/caw-request` |
| `bash scripts/aiwp-project-state.sh <repo>`, `attention: way down pending` | at the root, `git fetch -q origin`; pending: `origin/qa` not in `origin/developer`, or `origin/main` not in `origin/qa` |
| the gate's phase 1 | `bash tests/caw-work.sh run <work> -- bash tests/check.sh --base origin/<qa or main> --i18n-pending`; a fix of `main`: `--all --base <last final tag>` and `bash <clone>/tests/test-install.sh` |
| `bash scripts/aiwp-cmds.sh bugfix publish <work>` | `bash tests/caw-work.sh bugfix <work> --version`, the version commit, then `bash tests/caw-work.sh bugfix <work> <tag>` |
| `bash scripts/aiwp-cmds.sh bugfix down <work>` | `bash tests/caw-work.sh down <work>` |
| `custom/requests/qa/<project>/`, `done/<project>/` | `maintainers/requests/qa/`, `done/`, and their rows in `maintainers/requests/README.md` |
| `CHANGELOG.md` of the repo | `workspace/CHANGELOG.md` (the version) and the root `CHANGELOG.md`, both under `## [Unreleased]`, `### Fixed` |
| `rules/review.md` | `.claude/rules/review.md` |

## CAW rules

- Only a fix to the product (`workspace/`, `install.sh`) is a fix of `qa` or `main`: one that touches only the
  maintenance (`CLAUDE.md`, `.claude/`, `tests/`, `maintainers/`, `docs/`, `i18n/`, the root `README.md`) is an
  ordinary request on `developer` (`/caw-request`, `/caw-merge`); say so and stop.
- Open: `bash tests/caw-work.sh open fix-qa/<slug>` (or `fix-main/<slug>`): the clone starts from the last version
  tag of `qa` or `main`, never from `developer` (`git-flow.py start`). The commits go on that branch (its pre-commit
  holds the base); its hooks push it after the terms scan.
- The fix with a test that fails without it, and its entries in both changelogs under `## [Unreleased]`,
  `### Fixed` (no entry: nothing to publish). A doc it changes that has a translation: the translation in the fix.
- The suite (the mapping), then the review as the product's step 6 (one `reviewer`, effort `high`, the range
  `origin/<qa or main>..HEAD`); warnings to the warnings board, every one decided before the publication.
- The version: `bash tests/caw-work.sh bugfix <work> --version` releases both changelogs as the next candidate (`qa`)
  or the patch (`main`, with `workspace/VERSION`); for `main`, the root `CHANGELOG.md` section also gets under
  `### Product` the line `Released [vX.Y.Z](<repo URL>/releases/tag/vX.Y.Z): see its [changelog](<repo
  URL>/blob/vX.Y.Z/workspace/CHANGELOG.md).`. The request: its `## Execution` block, then `/caw-bugfix qa`:
  `Published in qa <tag>` and the move to `maintainers/requests/qa/`; `/caw-bugfix main`: `Released in <tag>` and the
  move to `maintainers/requests/done/`; its README row. One commit `chore(release): <tag>` (pushed by the hooks), the
  suite again on it.
- The publication: `bash tests/caw-work.sh bugfix <work> <tag>`: the merge lock (only the fix's own commits), the
  terms scan, one atomic push of `qa` or `main` and the annotated tag; the fix branch leaves the remote. A protected
  `qa` or `main`: `pull request <url> opened from bugfix-<qa|main>/<tag>` (the product's route,
  `workspace/scripts/lib/flow-pr.sh`; gh, or `AIWP_GH`), nothing tagged; tell the owner to merge it, then the same
  command tags it on the merge that holds that tree and deletes that branch. `waits for its merge`: not merged yet.
- The way down (the product's "The way down"): `bash tests/caw-work.sh down <work>`, one step each run, until
  `fix done` and `closing check: passed`. A branch inside the one above moves by a fast-forward; otherwise a way-down
  clone `tmp/work/<work>-to-<lower>/` on `fix-<upper>-<sha>/<slug>`, with the upper commit merged: `conflict:` adapt
  the files there (the dated sections below the `Unreleased` one of `developer`; `workspace/VERSION` never lowered),
  `git add`, `git commit`; then the suite there with `--base origin/<lower> --i18n-pending` and, for an adapted
  conflict, one `reviewer` (effort `medium`) on what the step changes beyond the fix; then `down <work>` again. A
  protected `qa`: the step opens `pull request <url> opened from bugfix-qa/<step>`; once the owner merges it,
  `down <work>` again deletes that branch and goes on. Then
  `bash tests/caw-work.sh close` each work.
- `main` published: the GitHub release only when the owner asks (it asks: `gh release`), and a fresh `install.sh`
  picks up the tag.

Never move `developer`, `qa` or `main`, nor create or push a tag, by any other command: the root guard and the facade
refuse it in the session, and only `bash tests/caw-work.sh promote`, `bugfix` and `down` do it.
