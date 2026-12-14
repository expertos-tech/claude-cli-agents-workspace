---
name: caw-bugfix
description: "Fix qa (/caw-bugfix qa: the candidate of the next patch) or production (/caw-bugfix main: the patches) of this repository from its last version, in its two tag series (the maintenance's vmX.Y.Z always, the product's vX.Y.Z when the fix changes it): the fix clone, the proof of what it touches and the review, the publication with its version and tag, then the way down (main -> qa -> developer, qa -> developer) one step at a time. It never deploys. Only the owner runs it: the model never invokes it, and bash tests/caw-work.sh bugfix and down refuse in the session unless the owner typed /caw-bugfix qa or /caw-bugfix main."
argument-hint: "qa|main [<description> | <request file>]"
disable-model-invocation: true
model: claude-opus-5-5
effort: high
---

@workspace/rules/skills/bugfix/SKILL.md

Read that file in full and follow it as the procedure, with the sections below over it: they win where they differ.
Under the owner's `/caw-bugfix`, the script makes every move of the fix from the root, and no `git push` of the
session asks. Any other push keeps asking.

---

## Ignore from the product skill

- Projects, several repositories, the dependency graph (`flow-deps.py`), `bugfix plan` and the publication order:
  here one repository and one product, so no project question.
- `bash scripts/aiwp-cmds.sh bugfix publish ... --test`: here no suite runs because the fix is published: the
  session runs the tests of the difference (`bash workspace/scripts/execute-before-commit.sh <clone path> <fix branch> origin/<qa or main>`) and
  the plan of its proof (the check of a merge: the validations of the fix; a fix branch gets no check of area proofs)
  before the publication, which refuses without the recorded pass of that plan, and the version commit is the
  session's ("CAW rules").
- The gate's phase 2 of a way-down clone (`gate --merge`): here `bash tests/caw-work.sh down <work>` publishes it.
- The request committed by path in `custom/`: here in the fix clone.

## Mapping

| Product | Here |
| --- | --- |
| `/bugfix`, `/merge`, `/promote` | `/caw-bugfix`, `/caw-merge`, `/caw-promote` |
| the `UserPromptSubmit` hook that records `/bugfix`; `bash scripts/aiwp-cmds.sh bugfix ...` refusing without it | `tests/caw-order.py`; `bash tests/caw-work.sh bugfix` and `down` refuse in the session without it |
| `bash scripts/aiwp-cmds.sh open <work> <repo>... --branch fix-qa/<slug>` | `bash tests/caw-work.sh open fix-qa/<slug>` (or `fix-main/<slug>`), from the root; `--request <name>` after `start` as in `/caw-request` |
| `bash scripts/aiwp-project-state.sh <repo>`, `attention: way down pending` | at the root, `git fetch -q origin`; pending: `origin/qa` not in `origin/developer`, or `origin/main` not in `origin/qa`, and the descent tag of its last version (of either series) not there (BR-8) |
| `bash scripts/aiwp-cmds.sh bugfix regularize <repo> <upper> <lower>` | `bash tests/caw-work.sh regularize <upper> <lower>`, at the root under `/caw-bugfix` |
| `bash scripts/aiwp-cmds.sh bugfix analyze <work>`, in `.work/way-down/<work>/<repo>/<lower>/` | written by `bash tests/caw-work.sh down <work>` on a conflict, to `.work/way-down/<work>/<lower>/`, named in its `next:` line |
| the descent tag `down/<tag>`, the flow's table | `down/vmX.Y.Z-rc.N` for the maintenance's series, `down/vX.Y.Z-rc.N` for the product's, on the lower branch of the pair it ends: `developer` once per fix, a `qa` that took a step's pull request by a squash, the `<lower>` of `regularize` |
| `bash scripts/execute-before-commit.sh <clone path> <work branch> [<base>]` | `bash workspace/scripts/execute-before-commit.sh <clone path> <work branch> [<base>]`, from the root, each test it names through `bash tests/caw-work.sh run <work> --level <n> -- <test>` |
| the gate's phase 1 | the tests `bash workspace/scripts/execute-before-commit.sh <clone path> <fix branch> origin/qa` (a fix of `main`: `origin/main`) names, through `bash tests/caw-work.sh run <work> --level 3 -- <test>`, then the command of the line `proof: run in the clone:` of `bugfix <work> --version`, through `bash tests/caw-work.sh run <work> -- ...`: `bash tests/check.sh --merge --base origin/qa --i18n-pending`; a fix of `main`: `bash tests/check.sh --merge --base origin/main` (strict: the translations of what it changes in the fix) |
| `bash scripts/aiwp-cmds.sh bugfix publish <work>` | `bash tests/caw-work.sh bugfix <work> --version`, the version commit, then `bash tests/caw-work.sh bugfix <work> <tags>` |
| `bash scripts/aiwp-cmds.sh bugfix down <work>` | `bash tests/caw-work.sh down <work>` |
| the gate's `homologation: restarts on <tag>` | the same line of `bash tests/caw-work.sh down <work>`, the new candidates of both series on it |
| `bash scripts/aiwp-cmds.sh bugfix migration` | `bash tests/caw-work.sh migration` (`--key claude-cli-agents-workspace`) |
| `custom/migration/<project>/<work>.md`, `custom/migration/index.json`, committed in `custom/` | `migration/<work>.md`, `migration/index.json`, committed in the fix clone and, with the outcomes, in the way-down clones (each write its own commit, pushed by the clone's hooks) |
| `custom/requests/` and its index, `index show <name>` | `maintainers/requests/` and its index, `bash tests/caw-work.sh index show request:<name>` |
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
- The fix with a test that fails without it, and its entries under `## [Unreleased]`, `### Fixed`, in the category
  form and never a group (`.claude/rules/docs.md` "Changelogs"): each becomes a section of its own, the next
  patch of the version published on its branch (`qa` `vm1.4.2-rc.4`: `vm1.4.3-rc.1`; `main` `vm1.4.6`: `vm1.4.7`). In the root `CHANGELOG.md` always, in
  `workspace/CHANGELOG.md` too for a fix of the product (no entry: nothing to publish). A doc it changes that has a
  translation: the translation in the fix.
- The tests of the product's step 4: what `bash workspace/scripts/execute-before-commit.sh <clone path> <fix branch>` names (no base: the clone's
  local changes), as a stage runs them (`.claude/rules/process.md` step 4). The review of its step 6 on the range `origin/<qa or main>..HEAD`.
- The version: `bash tests/caw-work.sh bugfix <work> --version` releases the changelogs as the candidates of
  the next patch (`qa`) or the patches (`main`, with `workspace/VERSION` for a product version) and prints one `version:` line per
  series; with a product version, the root `CHANGELOG.md` also records it under `### Product`. `<tags>` below is
  what it printed, product first, separated by a space. A request the fix ran: its `## Execution` block (the
  product's "The end" step 1), written in the fix clone where the request is
  (`bash tests/caw-work.sh index show request:<name>` names its path), committed with the fix, never a tag or a
  publication line. One commit `chore(release): <tags>` (pushed by the hooks).
  Then the plan of its proof, the line `proof: run in the clone:` that `--version` printed (the mapping), word for
  word through `bash tests/caw-work.sh run <work> -- ...` on that commit with nothing uncommitted: the
  validations of the fix (the tests of the difference ran on the fix's commits, and the version commit changes only
  records), and run records its pass for the publication.
- The publication: `bash tests/caw-work.sh bugfix <work> <tags>`: refused, nothing moved, with no recorded pass of
  the plan on HEAD (`no recorded passing proof`, naming the run to make); the merge lock (only the fix's own commits), the
  terms scan, one atomic push of `qa` or `main` and the annotated tags; the fix branch leaves the remote. A protected
  `qa` or `main`: `pull request <url> opened from bugfix-<qa|main>/<first tag>` (the product's route,
  `workspace/scripts/lib/flow-pr.sh`; gh, or `AIWP_GH`), nothing tagged; tell the owner to merge it, then the same
  command tags it on the merge that holds that tree and deletes that branch. `waits for its merge`: not merged yet.
- The way down (the product's "The way down", each step published by `bash tests/caw-work.sh down <work>`, also the
  way of the cycle close of `/caw-promote main`): a branch inside the one above moves by a fast-forward. A
  `conflict:` in the way-down clone: adapt the files there with the dated sections below the `Unreleased` one of
  `developer`, and `workspace/VERSION` never lowered. No suite runs in a way down: each step runs the tests
  `bash workspace/scripts/execute-before-commit.sh .work/clones/<work>-to-<lower>/claude-cli-agents-workspace <way-down branch> origin/<lower>`
  names, the merge committed, each by name through `bash tests/caw-work.sh run <work>-to-<lower> --level 1 -- <test>`;
  a clean merge is then published with no recorded proof; an adapted one is refused (`no recorded passing proof`)
  with the plan of the step (`proof: run in the clone:`, the validations of what it changes): run it, word for word,
  through `bash tests/caw-work.sh run <work>-to-<lower> -- ...`, and one `reviewer` (effort `medium`) on what the step
  changes beyond the fix; then `down <work>` again. A protected `qa`: once the owner merges the step's pull request,
  `down <work>` again deletes that branch and goes on. Then the footer's command (the product's "The way down" step
  3: `--work .work/clones/<work>` and one `--work .work/clones/<work>-to-<lower>` per way-down work), and only then
  `bash tests/caw-work.sh close` each work: the close deletes the folders the footer reads.
- `main` published with a product version: the GitHub release only as `.claude/rules/security.md` "Mapping" says,
  and a fresh `install.sh` picks up the `vX.Y.Z`.
