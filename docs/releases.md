# Releases

English · [Português (Brasil)](../i18n/pt-BR/docs/releases.md) · [Español](../i18n/es/docs/releases.md)

- [Versions](#versions)
- [Branches](#branches)
- [The two changelogs](#the-two-changelogs)
- [/caw-promote qa](#caw-promote-qa)
- [/caw-promote main](#caw-promote-main)
- [/caw-bugfix](#caw-bugfix)
- [Adoption](#adoption)
- [Installers and tags](#installers-and-tags)

## Versions

The product and the maintenance of this repository are versioned apart, each with its own tags:

| Series | Final | Candidate | What it versions |
| --- | --- | --- | --- |
| The product | `vX.Y.Z` | `vX.Y.Z-rc.N` | `workspace/`, `install.sh` and `components/`, `workspace/CHANGELOG.md` |
| The maintenance | `vmX.Y.Z` | `vmX.Y.Z-rc.N` | the rest of the repository, the root `CHANGELOG.md` |

A product change is a change of one of the product's paths in this table. `components/` is one: its scripts reach every
installation as `scripts/components/`.

Each series has its own rc counter. Every publication makes the maintenance's tag, since the root `CHANGELOG.md`
records it; one that changes the product also makes the product's, and the root `CHANGELOG.md` records that
publication under `### Product` of its newest section. One tag per series per publication, on its newest version
([The two changelogs](#the-two-changelogs)). Both tags go in the publication's one atomic push. The installer reads only
`vX.Y.Z` ([Installers and tags](#installers-and-tags)).

## Branches

This repository follows the product's git flow, `developer` → `qa` → `main`
(`python3 -I workspace/scripts/git-flow.py table`):

- `developer` is the default branch: every change enters it, through `/caw-merge`.
- `qa` holds the candidate in homologation, `vX.Y.Z-rc.N`: it moves only by `/caw-promote qa` and `/caw-bugfix qa`
  (and the way down of a fix of `main`).
- `main` holds the version in production, `vX.Y.Z`: it moves only by `/caw-promote main` and `/caw-bugfix main`.

Each is the owner's order, typed by the owner; under it, the version commit, the pushes and the annotated tag happen
with no question in between, made by `bash scripts/caw-work.sh promote` and `bugfix` from the root after the checks of
what may not leave (local env files and the secret scan, which needs Docker). The proof of each publication is
`bash scripts/caw-work.sh prove <work> <sha>`, which runs the plan of the promotion, fix or way-down step on that commit
and records its pass. The command needs `AIWP_COMPONENTS` ([maintenance](maintenance.md#where-the-work-happens)). In a
Claude Code session, the root guard (`scripts/caw-guard.sh`), the git facade
(`scripts/facade/git`) and the hooks of the work clones refuse any other move of `qa`, `main` or a tag.

## The two changelogs

| File | What it records |
| --- | --- |
| `CHANGELOG.md` (root) | The repository: every change. A maintenance change (`CLAUDE.md`, `.claude/`, `scripts/`, `tests/`, `docs/`, `i18n/`, the root `README.md`) as its own entries; a product change as one `- Product: ...` line per thing the product did, with a link to the product changelog |
| `workspace/CHANGELOG.md` | The product: only a product change ([Versions](#versions)), for someone who uses the workspace |

Every entry of both is a functional summary: what changed for its reader, in one short sentence, never a list of
files or business rules in detail.

Both follow [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/spec/v2.0.0.html),
with `Unreleased` in groups.

- `/caw-merge` writes each change into a group of `## [Unreleased]`, with no version number: `### <title> (minor)`
  or `### <title> (patch)`, one subject each (a capability, a flow, a command family, a tool), with the categories as
  `####` inside. A group that adds, changes how someone uses, or removes a capability is a minor; fixes, hardening,
  wording, docs and tests are a patch. Plans and requests write no entry: the index of `maintainers/` records them.
- The two converge: a product change is a group of the same title, size and order in both; the product's holds the
  detail, the root's lists what the product did (`- Product: ...`) and, when the maintenance took part, its `caw-`
  references (`- Maintenance: ...`). A maintenance change alone is a group of the root only.
- `/caw-promote qa` makes each group a version of its own, numbered by the product's engine from the oldest group up,
  each bumped by its size from the version below it, starting from the last version of its series
  (`python3 -I workspace/scripts/flow-version.py next --prefix v`, `--prefix vm` for the root `CHANGELOG.md`, lists
  the version each group would get): from `0.1.0`, a minor, a patch and a minor become `0.2.0`, `0.2.1` and `0.3.0`.
  A major only on the owner's explicit request. The maintenance's first version continues the numbering the root
  `CHANGELOG.md` already has.
- Each group becomes a section `[X.Y.Z-rc.N] - <date>` with its title in bold; only the newest is tagged, and the
  lower ones say `Published within <tag>.`. A new candidate of the same cycle numbers its new groups above the ones
  already in `qa`. The root `CHANGELOG.md` records the product's candidate in its newest section.
- `/caw-promote main` makes every candidate section of the cycle final, `[X.Y.Z] - <date>`, tags the newest (the
  lower ones, and the sections `/caw-changelog-update` numbered since the previous final version, say
  `Published within <tag>.`), writes `workspace/VERSION` with the product's newest version, and records the
  product's release. `aiwp update` shows every section between the version installed and the new one.
- A fix of `qa` or `main` writes its `### Fixed` entries in the category form, never a group: the fix's `Unreleased`
  becomes a section of its own, the next patch of the version published on its branch (`qa` v1.4.2-rc.4: `v1.4.3-rc.1`;
  `main` v1.4.6: `v1.4.7`), and on the way down its text enters `Fixed` of the top version of each lower branch, its
  released section staying in its place.
- A fix of something that entered the same version not yet in production is not a fix: it adds no `### Fixed` entry.
- The promotion follows the owner's order: with no commit off the remote and nothing pending at the root, it promotes,
  the maintenance alone too.

## /caw-promote qa

The last version of `developer` to `qa`, as the candidate `vmX.Y.Z-rc.N` and, when a product path
([Versions](#versions)) changed since `qa`, the product's `vX.Y.Z-rc.N`.

1. `bash scripts/caw-work.sh promote qa --open`: a promotion clone at `origin/developer`, the changelogs released as the
   candidates, and the plan of the proof: the validations of what it promotes
   (`scripts/check.sh --validations --base origin/qa --i18n-pending`), never a suite or a test installation, since each
   area was proven by the request that changed it. Refused, with nothing changed: something pending at the root, no `qa` on the remote yet ([Adoption](#adoption)), a fix of `qa`
   not taken down, nothing to promote.
2. The translations: one agent brings every pending one up to date.
3. The requests: `--open` already moved to `qa`, through `workspace/scripts/index.py`, every request of `dev` whose
   recorded sha is in the commit promoted, staged for the version commit; one commit `chore(release): <tags>`. In
   `maintainers/`, the publication accepts only those moves (the index and pure renames of their files).
4. `bash scripts/caw-work.sh prove <work> <sha>`, `<sha>` the version commit: it runs the plan and records its pass of
   that commit. A defect it finds: [a fix in the promotion](#a-fix-in-the-promotion).
5. `bash scripts/caw-work.sh promote qa <work> <sha>`, `<sha>` mandatory: refused, nothing moved, without a recorded
   proof of `<sha>`; then `developer` and `qa` to `<sha>` and its tags, in one atomic push; then the closing
   check.
6. The review of the integration, on the published candidate: one `reviewer` (effort `medium`) on the range from the
   previous `qa` to the candidate, since each merge reviewed only its own work. A defect is fixed by
   `/caw-bugfix qa` from that candidate: the candidate of the next patch, then its way down to `developer`.

## /caw-promote main

The homologated candidate of `qa` to production, as `vmX.Y.Z` and, when `qa` holds a product candidate not in
production yet, `vX.Y.Z`.

1. `bash scripts/caw-work.sh promote main --open`: a clone at the newest candidate `vmX.Y.Z-rc.N` of `qa` (what entered
   `qa` after it stays out), the changelogs made final, `workspace/VERSION` written with a product version, and the
   plan of the proof: the strict validations of what `main` gets, the translations up to date (`scripts/check.sh
   --validations --base <newest final tag main holds>`), never a suite or a test installation. The owner confirms the
   candidate. A cycle whose versions a fix took is released at its highest version, the section naming the candidates it
   replaces (`Released as v1.4.8: the candidates 1.4.7-rc.1 to 1.4.7-rc.3.`).
2. The requests the candidate covers, the ones `--open` moved from `qa` to `main` in the clone (their recorded sha is
   in the candidate): each acceptance criterion reported as proven, pending or failed in the summary; a criterion
   failed stops the production, and they stay in `qa`.
3. One commit `chore(release): <tags>`, the only commit over the candidate but for the fixes made in the promotion.
4. `bash scripts/caw-work.sh prove <work> <sha>`, `<sha>` the version commit: the validations of the plan, their pass
   recorded. The documents are judged by the document proof (step 6). The full run
   (`scripts/check.sh --all`), the test installation and the review fixtures (`tests/review-fixtures/`: made-up
   changes, one per hard rule, each reviewed by a `reviewer`) are tools, run when the owner asks.
5. The final review of everything since the last final tag, against the requests of step 2, effort `high` (the questions
   of `.claude/rules/review.md`, with the fourth on the documents promoted). A BLOCKER holds it:
   [a fix in the promotion](#a-fix-in-the-promotion). The warnings go to the numbered warnings board, each answered
   `fix`, `request` or `accept`.
6. `bash scripts/caw-work.sh promote main <work> <sha>`, `<sha>` mandatory: refused, nothing moved, without a recorded
   proof of `<sha>` (step 4); then the document proof, the documents `main` gets, of the
   product and of the root alike (each in its place, no reference from it or to it broken:
   `workspace/scripts/flow-docs.py check`; each to its standard: `workspace/scripts/validate.sh --only markdown`; a
   document `main` already holds is not judged again), a finding stops it with
   nothing moved; then `main`, `qa` and `developer` in one atomic push, with the tags, only on the commit the checks
   judged.
7. The cycle close goes in that same push: `qa` and `developer` take the new tip of the branch above. A close that
   conflicts opens its clone `<work>-to-<lower>`, with the merge started there: resolve it, commit,
   `bash scripts/caw-work.sh prove <work>-to-<lower> <sha>`, then the publication of step 6 again.
8. The GitHub release of the product version, made by the command of step 6 right after the publication (the
   maintenance's `vmX.Y.Z` gets none), with every section of the product changelog this publication
   released (the tagged one and every older one down to the previous final version, those numbered by
   `/caw-changelog-update` included) as its notes; a check that a fresh installation picks up the new tag.

## A fix in the promotion

A defect found before anything is published (the validations, the document proof, a BLOCKER of the final review) is one
question to the owner, every finding named:

- **Fix in the promotion**, the recommended answer. The fix is committed in the promotion clone, after the version commit
  (never an amend, never a change of `maintainers/`), each with its entry in the section being published: of
  `workspace/CHANGELOG.md` for a product path, of the root `CHANGELOG.md` for anything else. `prove <work> <last commit>` runs the plan again and
  refuses a fix with no entry; at the production a return review (effort `high`) reads those commits. The publication
  then takes `<last commit>`: the version commit and its fixes go together, with the tags on the last one. A fix that
  changes the product in a promotion with no product version is refused.
- **Cancel the promotion**. `close <work> --discard`; nothing moved, and the fix enters `developer` by a work branch and
  `/caw-merge` (or, for a candidate, by `/caw-bugfix qa`) before the next promotion.

A defect found after the publication, by the review of the integration, is a `/caw-bugfix qa`.

## /caw-bugfix

`/caw-bugfix qa` fixes the candidate in homologation (the next patch's `rc.1`, `v1.4.2-rc.4` to `v1.4.3-rc.1`);
`/caw-bugfix main` fixes production (the next patch, `v1.4.6` to `v1.4.7`; a version a final tag used passes to the
next, a `qa` candidate never blocks it). Each publication is one version, and its final tag's message says which
version it patches. Its tags follow the two series: the maintenance's always, since the root `CHANGELOG.md` records
the fix; the product's only when the fix changes `workspace/` or `install.sh`.

The owner gives two orders. `/caw-bugfix qa|main` only opens and works the fix: nothing is versioned, tagged or warned
of then. `/caw-bugfix --merge [<work>]` runs the rest to its end with no question in between (steps 3 to 7); one
naming a work orders that work only. `bash scripts/caw-work.sh bugfix plan`, `publish` and `down` refuse in a session
without it.

1. `bash scripts/caw-work.sh open fix-qa/<slug>` (or `fix-main/<slug>`): a clone from the last version tag of `qa` or
   `main`, never from `developer`.
2. The fix with its test and its `### Fixed` entries; the tests `workspace/scripts/execute-before-commit.sh` names
   during the work. The fix is ready: the owner types `/caw-bugfix --merge <work>`.
3. Under `--merge`: the tests `execute-before-commit.sh` names with the base `origin/qa` or `origin/main`, recorded
   in its clone; one review of the fix (effort `high`) before any push of `qa` or `main`: a BLOCKER stops it with
   nothing published; then the warnings board.
4. `bash scripts/caw-work.sh bugfix plan <work>` releases the changelogs of the fix clone as the new versions and
   records their tags; then the commit `chore(release): <tags>` and `bash scripts/caw-work.sh prove <work> <sha>`, which
   runs the check of a merge against the tip of `qa` or `main` (`scripts/check.sh --merge --base <tip>`, plus
   `--i18n-pending` for `qa`) and records its pass.
5. `bash scripts/caw-work.sh bugfix publish <work>`: refused without that recorded proof; only the fix's own commits,
   then `qa` or `main`, the tags and the way down in one atomic push.
6. The way down, `main` → `qa` → `developer`, with no review, even with a conflict adapted. A lower branch changes
   number only when it holds the version the fix took (`qa` at `vm1.4.7-rc.3` with the fix `vm1.4.7`: a candidate
   `vm1.4.8-rc.1`, its message `includes the fix vm1.4.7`, and the homologation restarts on it; a closed cycle: a
   fast-forward, no new tag), `developer` never gets a version tag but one annotated descent tag per fix,
   `down/vm1.4.8-rc.1`, in the same push as the merge, and each lower `CHANGELOG.md` is written by the flow (the fix's
   text in `Fixed` of the top version, its released section unchanged). No suite runs there. A step that conflicts, or
   that the migration record of the fix sends to a clone, stays pending: `bash scripts/caw-work.sh bugfix down <work>`
   opens `<work>-to-<lower>` with the merge started there and writes the analysis package of the conflict (the trees,
   `fix.diff`, `lower.diff`, `conflicts.txt`) to `.work/way-down/<work>/<lower>/`. Adapt it, keeping the newer work
   below (the development version never goes back), commit, run the tests `execute-before-commit.sh` names with the
   base of the branch below, then `bash scripts/caw-work.sh prove <work>-to-<lower> <sha>` and `bugfix down` again.
7. The close: with nothing left of the way down, the command closes every work of the fix (the fix's and each
   `<work>-to-<lower>`), all or none, after the check of `bash scripts/caw-work.sh close`: the clones and the work
   branches go, the tags and the permanent branches stay. A work that would lose something (a change not committed, a
   commit not on the remote) keeps them all: the command names what and where, and `bugfix down <work>` runs again once
   it is settled.
8. A way down is done when the upper branch is an ancestor of the lower one or the descent tag of its last version
   exists, never by content. The tag is made on the lower branch of the pair it ends: on `developer` once per fix; on
   a protected `qa` whose step's pull request was merged by a squash, by the flow on the commit `qa` took; and for a
   way down made outside the flow (a squash), on the owner's order, by `bash scripts/caw-work.sh bugfix regularize
   <upper> <lower>` (it checks that merging the upper into the lower changes nothing, then pushes the tag alone).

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

The installer and `aiwp` only take final `vX.Y.Z` tags, never a candidate `vX.Y.Z-rc.N`, a maintenance tag
`vmX.Y.Z` nor a branch: a workspace runs a version of the product in production
([how updates work](commands-and-updates.md)).
