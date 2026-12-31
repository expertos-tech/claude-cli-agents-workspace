@workspace/rules/git.md

The sections below win where they differ; its `paths:` do not limit it here.

---

## Ignore from the product rule

- Repos, its first bullet (`custom/`, `projects/`, the installation with no `.git`): the repos here are this
  repository at the root, on `developer`, and its clones in `.work/clones/`.
- Repos, "The flow": the table holds here as it is, for this repository (`developer`, `qa`, `main`); its adoption is
  `docs/releases.md` "Adoption", not `/normalize-projects`.
- Authorization: the bullets of `projects/` and of the custom layer; the clone bullet's amend, rebase and reset of a
  pushed commit (CAW rules); and the checkpoint tags of `/normalize-projects`.
- Publications and deploys, its lines on Terraform and on the final local stack: none here.
- Work area: a promotion "opens no clone": here `bash scripts/caw-work.sh promote qa|main --open` opens a release path
  (a promotion clone) where the session completes the version commit, and its publication pushes from the root; a
  defect found before the publication is fixed in that same clone (`promote ... --fix <repo>` does not exist here).
- Work area: `projects/<repo>` on its base, the `.env` files `open` copies, and the normalization.
- Gate: all of it but "Never merge with a BLOCKER open or a failing check", which holds for `developer`, `qa` and
  `main` here, the bullet of `/merge` never promoting, of a way down pending, and of one operation at a time: the
  gate is `/caw-merge` (`.claude/skills/caw-merge/SKILL.md`), never a script run by hand; a protected `qa` or `main`
  takes the pull-request route of `/caw-promote` and `/caw-bugfix`, with nothing published before its merge.
- Waves: replaced by the stages and the closing board of `process.md` steps 4 and 6; its warnings board (step 2 and
  the board) holds here, through `process.md` step 6, and so does the life of a step of a request with more than one
  step, with the Mapping, through `process.md` steps 4 and 6: the refusal of its merge while a step is not `done`,
  `step start` and the earlier `## Stopped` sections read into every brief, its tests on `base..HEAD`, its review on
  `step range` (closing step 1), its `## Stopped — <step id> — <yyyy-mm-dd>` section (step 3), `step done` (step 4),
  and the closing board's next step (step 5). The task's Docker copy: none here.
- Commits: the hooks that refuse a secret (no product hook runs here); the workspace, custom layer and project scopes
  (CAW rules).
- Return points: the checkpoint tags of a normalization, and "Deleting a whole project, POC or tool".

## Mapping

| Product | Here |
| --- | --- |
| the human | the owner |
| `bash scripts/aiwp-cmds.sh open <work> <repo> [--branch <type>/<slug>]` | `bash scripts/caw-work.sh open <type>/<slug>` |
| `bash scripts/aiwp-cmds.sh run`, `status`, `close` | `bash scripts/caw-work.sh run`, `status`, `close` |
| `bash scripts/aiwp-cmds.sh open ... --request <file> [--start-anyway]`, the move to `custom/requests/doing/` after the clones open, committed in `custom/` | `bash scripts/caw-work.sh open <type>/<slug> --request <name> [--start-anyway]`: the start is the first commit of the work branch (`chore(requests): start <name>`, "Remote"), made in the new clone before its first push; nothing at the root |
| `open --resume`, `close <work> --discard`, `close <work> --discard --start-over` | the same options of `bash scripts/caw-work.sh`; `--discard` puts the request back by a commit of the work branch before the folder goes ("Remote"); `--start-over` deletes the branch on the remote, and the start goes with it |
| `bash scripts/aiwp-cmds.sh drop`, `archive`, committed in `custom/` | `bash scripts/caw-work.sh drop <name> [--reason <text>] [--by <name>]`, `archive`: commits of a work clone (`--work <work>`, else one of their own), entering `developer` by `/caw-merge` ("Remote") |
| `bash scripts/aiwp-cmds.sh merged <work>/<clone>`, after phase 2 in `custom/` | `bash scripts/caw-work.sh merged <work>` before phase 1, in the work branch (`.claude/skills/caw-merge/SKILL.md`) |
| `bash scripts/aiwp-cmds.sh step start\|done <work>`, `step range <work>/<clone>`, each step record committed and pushed in `custom/` | `bash scripts/caw-work.sh step start\|done\|range <work>` at the root: the step records in the index of the work branch, each one commit of the clone (`chore(requests): step <id> of <name>`, checked by `index.py shape --step`), pushed; the range skips them |
| `bash scripts/aiwp-cmds.sh index steps-left <name>` | `bash scripts/caw-work.sh run <work> -- bash scripts/caw-work.sh index steps-left <name>`: the index of the work branch, where the step records live |
| `bash scripts/aiwp-cmds.sh index move <name> doing --repair --reason <text>`, committed in `custom/`; `index repairs` | `bash scripts/caw-work.sh index move <name> doing --repair --reason <text> [--work <work>]`, a commit of a work clone entering `developer` by `/caw-merge` ("Remote"); `bash scripts/caw-work.sh index repairs` |
| `index set <name> steps=...` of a request in `doing`, committed in `custom/` | in the work branch: the step headings and `bash scripts/caw-work.sh run <work> -- bash scripts/caw-work.sh index set <name> steps=...`, then those two paths alone (`maintainers/requests/index.json` and the request's file) committed by path, `chore(requests): steps of <name>` |
| `open --request` resetting the steps `done` its clones do not hold | nothing: the step records live on the work branch, so a new one from `developer` holds the steps as `developer` has them |
| `custom/requests/`, its index and status folders | `maintainers/requests/` and its index (`python3 -I -B workspace/scripts/index.py --root maintainers`) |
| `/merge`, `/promote qa\|main`, `/bugfix qa\|main`, `/bugfix --merge [<work>]` | `/caw-merge`, `/caw-promote qa\|main`, `/caw-bugfix qa\|main`, `/caw-bugfix --merge [<work>]` |
| `bash scripts/aiwp-cmds.sh promote`, `prove`, `bugfix` | the same words of `bash scripts/caw-work.sh` (`--help` there): a promotion in three calls, `promote qa\|main --open`, `prove <work> <sha>`, `promote qa\|main <work> <sha>`; a fix by `bugfix plan\|publish\|down\|analyze\|migration <work>` and `bugfix regularize <upper> <lower>` |
| the record of a work branch, `branch.<name>.*` of its clone's configuration | the same, read with `bash scripts/caw-work.sh record <work> [<key>]` and never written by the session; the record of a clone of an older command (`caw.*`) is adopted |
| `python3 -I scripts/git-flow.py` | `python3 -I workspace/scripts/git-flow.py` |
| `.work/merges/<repo>/` | `.work/merges/<key>/` of the root |
| the promotion's commit `chore(requests): promote <n> requests to qa\|main` in `custom/`, after its publication | the moves inside the version commit of `/caw-promote qa\|main` (`bash scripts/caw-work.sh promote qa\|main --open`), never a commit of their own on `qa` or `main` |
| `/docker-deploy` | `/caw-docker-deploy` |
| the one temporary git repository of a request ("Testing git"), its marks and returns | `bash scripts/flow-lab.sh open\|mark\|back\|close\|flow <work> ...`, in `.work/clones/<work>/agent-flow-lab/` (git-ignored, removed with the work) |

## CAW rules

### Commits

- Both paths of a move go in the same commit.
- No generated-with line either, in commits or pull requests.
- Types: the product's, plus `style`.
- Scopes: the product's (`ai`, `agents`, `skills`, `scripts`, `docker`, `docs`, `decisions`, `templates`, a tool
  name), plus `maintenance` (root `CLAUDE.md`, `.claude/`), `tests`, `plans`, `requests`, `i18n`, `release` (the
  version commit `chore(release): <tags>` of the flow, the tags of its publication separated by a space), `migration`
  (the records of a fix, `migration/`: `chore(migration): <event> <work>`, made by `bash scripts/caw-work.sh`).

### Remote

- `developer` is the default branch and the base of every change. `qa` and `main` move as `workspace/rules/git.md`
  "The flow" says; here `bash scripts/caw-work.sh promote` and `bugfix` publish from the root, the branches and the
  version tags in one atomic push (git-flow BR-8). The promotion follows the owner's order: with no commit off the
  remote and nothing pending at the root it promotes, the maintenance alone too (git-flow part 2, BR-12).
- Every change is committed in a work clone, on its branch (`bash scripts/caw-work.sh open`), plans and requests
  included (`/caw-draft-prompt`, `/caw-new-request`), and enters `developer` by `/caw-merge`. Nothing is committed at
  the root: on `developer` it takes only fast-forwards to what the remote holds (`/caw-merge` phase 2, the git flow's
  publications); `/caw-merge` and `/caw-commit` with no clone refuse. No hook or check warns about files left there.
- A work clone's git hooks push its branch after each commit, amend, rebase or merge, only after the checks of what
  may not leave pass (env files, and the secret scan of the profile, which needs Docker; a company name is no script's
  check, `security.md` "What never goes in"); in a Claude Code session they refuse `developer`, `qa`, `main`, a tag and
  anything from a promotion clone, and its pre-commit keeps the commits on the clone's own branch and base; outside a
  session (a terminal) those locks step aside. A force push is always refused. The root guard (`scripts/caw-guard.sh`)
  and the git facade (`scripts/facade/git`) hold the same locks for the session's own commands, at the root and in the
  clones.
- `/caw-merge` pushes `developer`: running it is the owner's order, and that push is the one prompt of a task
  (`ask: Bash(git push *)`). Any other push by the session's own command only when the owner asks; each request
  covers that push only, never a later one.
- `developer` moves only by `/caw-merge` and the git flow, with no exception. Every move of the index of
  `maintainers/` is a commit of a work branch, made in its clone by `bash scripts/caw-work.sh` with the product's
  `workspace/scripts/index.py`, checked by `index.py shape` before `HEAD` moves and pushed after the checks of what may
  not leave (its `--help`): the start, `chore(requests): start <name>`, the first commit of the branch
  (`open <type>/<slug> --request <name> [--start-anyway]`, the reasons the owner accepted kept as `accepted` in its
  `history` entry and named in its body); the birth of a loose request in `doing`, `chore(requests): add <name>`
  (`open ... --request <name> --new .work/requests/<file>`); the put back, `chore(requests): put back <name>`
  (`close <work> --discard`, before the folder goes); the drop, `chore(requests): drop <name>` (`drop <name>`, in
  the clone of `docs/drop-<name>` or `--work <work>`); the archive, `chore(archive): archive <n> requests and <m>
  plans` (`archive`, in `chore/archive-<date>` or `--work <work>`); the repair, `chore(requests): repair <name>`
  (`index move <name> doing --repair --reason <text>`, in `fix/repair-<name>` or `--work <work>`: a request in `dev`
  with a step not `done` back to `doing`, multi-step-requests BR-10); `merged` and the step records. Each enters
  `developer` with its branch, by `/caw-merge`; a request or plan created during a work enters with it too. Until
  then, a request a work branch of `origin` holds in `doing` counts as `doing` for `index next`, `eligible` and
  `status`, the start and the drop (the in-progress view, `index.py --help` "In progress"). The index merge driver
  resolves every conflict of an `index.json` with no question (the same move on both sides is one result; where they
  differ, `developer`'s state wins: the first to enter); `run <work> -- git merge` and `step start` put the files of
  the items that moved differently where the merged index names them, and a content conflict of the same path stays
  stopped for the owner. Never by hand, and nothing on `qa` or `main`: a promotion moves its requests inside its
  version commit.
- No rebase, amend or reset of a pushed commit, in a clone too: the product's clone bullet allows them, this
  repository does not (published history, `workspace/rules/security.md` "Hard rules").
- The version tags (`workspace/rules/git.md` "Authorization") come in two independent series, each with its own rc
  counter: the product's `vX.Y.Z` (candidate `vX.Y.Z-rc.N`) and the maintenance's `vmX.Y.Z` (candidate
  `vmX.Y.Z-rc.N`), the version of the root `CHANGELOG.md`; the installer reads only `vX.Y.Z`. A way down also leaves, on
  `developer`, one annotated descent tag per fix (`down/vmX.Y.Z-rc.N`, `down/vX.Y.Z-rc.N`), never a version. Every publication makes
  the maintenance's tag, since the root `CHANGELOG.md` records it; one that changes the product (its paths:
  `docs/releases.md` "Versions") also makes the product's, and the root `CHANGELOG.md` records that publication under
  `### Product` of its newest section; both tags go in its one atomic push. One tag per series per publication, on its newest version: a publication
  that releases several groups (`.claude/rules/docs.md` "Changelogs") tags only the top one, the lower sections
  saying `Published within <tag>.`.

### Proofs

- The areas of this repository and the proofs each one calls are `scripts/proofs.json`, printed by
  `bash scripts/check.sh --list`; the rules cite it and never repeat its commands, but for the row below. A stage and
  `/caw-merge` test what `workspace/scripts/execute-before-commit.sh` names (`process.md` steps 4 and 5); the proofs
  of the areas run when the owner asks or the script's output names them; a fix and a way down test what the script
  names with their base, and the plan of their proof is the validations; `/caw-promote` and `/caw-bugfix` use the flow and never test it again (`workspace/rules/quality.md` "Tests").
- The git flow (`workspace/scripts/git-flow.py` and `git-flow.json`, `flow-*.py`, `lib/flow-*.sh`,
  `check-ledger.sh`, `guard_flow.py`, the facades): its proofs are the unit tests of the flow guard
  (`python3 -m unittest discover -s workspace/scripts/tests -p test_guard_flow.py`) and the suite of the root guard
  (`bash scripts/tests/test-caw-guard.sh`); the components that run the flow have their own suites (the area
  `components` of `scripts/proofs.json`); the flow lab (`bash scripts/flow-lab.sh open|mark|back|status|flow|order|close
  <work>`) is used by hand. Like every proof of an area, they run when the owner asks or the output of
  `execute-before-commit.sh` names them, and a partial run counts: the tests of the guard by name.
- Tests that build repositories (`workspace/rules/git.md` "Testing git") live in `scripts/tests/` and
  `workspace/scripts/tests/`.
