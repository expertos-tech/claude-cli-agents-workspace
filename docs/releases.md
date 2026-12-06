# Releases

English · [Português (Brasil)](../i18n/pt-BR/docs/releases.md) · [Español](../i18n/es/docs/releases.md)

Only the product is versioned. The maintenance of the repository is recorded but never promoted on its own.

## Branches

This repository follows the product's git flow, `developer` → `qa` → `main`
(`python3 -I workspace/scripts/git-flow.py table`):

- `developer` is the default branch: every change enters it, through `/caw-merge`.
- `qa` holds the candidate in homologation, `vX.Y.Z-rc.N`: it moves only by `/caw-promote qa` and `/caw-bugfix qa`
  (and the way down of a fix of `main`).
- `main` holds the version in production, `vX.Y.Z`: it moves only by `/caw-promote main` and `/caw-bugfix main`.

Each is the owner's order, typed by the owner; under it, the version commit, the pushes and the annotated tag happen
with no question in between, made by `bash tests/caw-work.sh promote`, `bugfix` and `down` from the root after the
company-terms scan. In a Claude Code session, the root guard (`tests/caw-guard.sh`), the git facade
(`tests/facade/git`) and the hooks of the work clones refuse any other move of `qa`, `main` or a tag.

## The two changelogs

| File | What it records |
| --- | --- |
| `CHANGELOG.md` (root) | The repository: every change. A maintenance change (`CLAUDE.md`, `.claude/`, `tests/`, `maintainers/`, `i18n/`, `docs/`, the root `README.md`) in detail; a product change as one summary line under `### Product` |
| `workspace/CHANGELOG.md` | The product: only a change to `workspace/` or `install.sh`, in detail, for someone who uses the workspace |

Both follow [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

- `/caw-merge` writes the entries under `## [Unreleased]`, with no version number.
- The version is computed by the product's engine (`python3 -I workspace/scripts/flow-version.py next`) from the
  entries of `workspace/CHANGELOG.md` since the last final tag: at most a minor, a major only on the owner's explicit
  request.
- `/caw-promote qa` releases `Unreleased` as `[X.Y.Z-rc.N] - <date>` in both changelogs (the open cycle renamed in
  place); `/caw-promote main` makes it final, `[X.Y.Z] - <date>`, and writes `workspace/VERSION`.
- A fix of something that entered the same version not yet in production is not a fix: it adds no `### Fixed` entry.
- Maintenance changes alone are never promoted: with no product entry in `Unreleased`, there is nothing to promote.

## /caw-promote qa

The last version of `developer` to `qa`, as the candidate `vX.Y.Z-rc.N`.

1. `bash tests/caw-work.sh promote qa --open`: a promotion clone at `origin/developer`, both changelogs released as the
   candidate. Refused, with nothing changed: no `qa` on the remote yet ([Adoption](#adoption)), a fix of `qa` not taken
   down, nothing to promote.
2. The translations: one agent brings every pending one up to date.
3. The requests of `maintainers/requests/qa/` get `Published in qa <tag>`; one commit `chore(release): <tag>`.
4. The suite from the newest tag (`tests/check.sh --base <newest tag> --i18n-pending`), and the test installation when
   the installer or a hook changed.
5. `bash tests/caw-work.sh promote qa <work> <sha>`: `developer` and `qa` to the version commit and the tag, in one
   atomic push; then the closing check.

## /caw-promote main

The homologated candidate of `qa` to production, as `vX.Y.Z`.

1. `bash tests/caw-work.sh promote main --open`: a clone at the newest candidate tag of `qa` (what entered `qa` after
   it stays out), both changelogs made final and `workspace/VERSION` written. The owner confirms the candidate.
2. The requests the candidates cover: each acceptance criterion recorded as proven, pending or failed, then moved to
   `maintainers/requests/done/` with `Released in <tag>`; a criterion failed stops the production.
3. One commit `chore(release): <tag>`, the only commit over the candidate.
4. The strict suite from the last final tag (translations included) and the test installation. Then the review
   fixtures (`tests/review-fixtures/`), once: made-up changes, one per hard rule, each reviewed by a `reviewer`; a
   fixture not judged at its expected level is a warning of the production.
5. The final review of everything since the last final tag, against the requests of step 2, effort `high` (the three
   questions of `.claude/rules/review.md`). A BLOCKER stops it: the fix is a `/caw-bugfix qa` or a new candidate. The
   warnings go to the numbered warnings board, each answered `fix`, `request` or `accept`.
6. `bash tests/caw-work.sh promote main <work> <sha>`: `main` (and `qa` when it is the candidate) to the version
   commit and the tag, in one atomic push, only on the commit the checks judged.
7. The cycle close: `bash tests/caw-work.sh down <work>` takes the final commit into `qa` and `developer`, one step at a
   time (a fast-forward, or a way-down clone with `main` merged, adapted and proved), until `cycle closed`.
8. The GitHub release only when the owner asks, with the product changelog section as its notes; a check that a fresh
   installation picks up the new tag.

## /caw-bugfix

`/caw-bugfix qa` fixes the candidate in homologation (the next `rc.N`); `/caw-bugfix main` fixes production (the
patch `X.Y.(Z+1)`). Only a fix to the product (`workspace/`, `install.sh`) is one: a fix of the maintenance follows the
normal flow through `developer`.

1. `bash tests/caw-work.sh open fix-qa/<slug>` (or `fix-main/<slug>`): a clone from the last version tag of `qa` or
   `main`, never from `developer`.
2. The fix with its test and its `### Fixed` entries; the suite; the review (effort `high`).
3. `bash tests/caw-work.sh bugfix <work> --version` releases both changelogs as the new version; the commit
   `chore(release): <tag>`, the suite again.
4. `bash tests/caw-work.sh bugfix <work> <tag>`: only the fix's own commits, then `qa` or `main` and the tag in one
   atomic push.
5. The way down, `main` → `qa` → `developer`: `bash tests/caw-work.sh down <work>`, one step at a time, until
   `fix done`. A conflict is adapted in its way-down clone, keeping the newer work below (the development version
   never goes back), and proved before it is published.

A refused or failed step stops there and says what to settle; the same command goes on from where it stopped. Nothing
is forced, and a tag is never moved, deleted or reused.

## Adoption

Once, right after the merge that brings the git flow into `developer`: `qa` is created on the remote at the tip of
`main` (this repository has no code published in QA, so `qa` starts where production is). The owner runs it in a
terminal outside Claude Code, at the root of this repository (in a session, the root guard refuses a push of `qa`):

```bash
git fetch -q origin
git ls-remote --exit-code --heads origin qa >/dev/null; rc=$?
case "$rc" in
  0) echo "qa is already on origin: left as it is" ;;
  2) git push origin refs/remotes/origin/main:refs/heads/qa ;;
  *) echo "origin could not be read: nothing pushed" ;;
esac
```

It reads the remote first: a `qa` already there is never moved, and a remote it cannot read pushes nothing. `main` does
not move. From then on the whole flow holds: `/caw-promote qa` takes the first candidate from `developer`.

## Installers and tags

The installer and `aiwp` only take final `vX.Y.Z` tags, never a candidate `vX.Y.Z-rc.N` nor a branch: a workspace
runs a version in production ([how updates work](commands-and-updates.md)).
