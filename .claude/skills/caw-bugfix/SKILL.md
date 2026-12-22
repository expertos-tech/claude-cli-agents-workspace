---
name: caw-bugfix
description: "Fix qa (/caw-bugfix qa: the candidate of the next patch) or production (/caw-bugfix main: the patches) of this repository from its last version, in its two tag series (the maintenance's vmX.Y.Z always, the product's vX.Y.Z when the fix changes it). /caw-bugfix qa|main opens and works the fix (its clone, its commits, its tests), publishing nothing; /caw-bugfix --merge [<work>] runs it to its end with no question in between: the tests of the difference, one review before any push, the publication with its version and tags, the way down (main -> qa -> developer, qa -> developer) with no review, and the close of every work of the fix. It never deploys. Only the owner runs it: the model never invokes it, and bash tests/caw-work.sh bugfix and down refuse in the session unless the owner typed /caw-bugfix --merge."
argument-hint: "qa|main [<description> | <request file>] | --merge [<work>]"
disable-model-invocation: true
model: claude-opus-5-5
effort: high
---

@workspace/rules/skills/bugfix/SKILL.md

Read that file in full and follow it as the procedure, with the sections below over it: they win where they differ.
Under the owner's `/caw-bugfix --merge`, the script makes every move of the fix from the root, and no `git push` of the
session asks. Any other push keeps asking.

---

## Ignore from the product skill

- Projects, several repositories, the dependency graph (`flow-deps.py`), `bugfix plan` and the publication order:
  here one repository and one product, so no project question. BR-12 of bugfix-flow (the clones of several
  repositories as one fix, published in all of them or in none, a repository joining the open fix) does not apply:
  one repository, one clone; the review of "The merge of the fix" step 2 is of that one clone.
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
| `/bugfix qa\|main`, `/bugfix --merge [<work>]` | `/caw-bugfix qa\|main`, `/caw-bugfix --merge [<work>]` |
| the `UserPromptSubmit` hook that records `/bugfix` (`merge` and its work for `/bugfix --merge`); `bash scripts/aiwp-cmds.sh bugfix publish\|down`, the way-down clones and the gate's merge of a way down refusing without `/bugfix --merge` | `tests/caw-order.py`, through the product's `order_target` and `order_work`; `bash tests/caw-work.sh bugfix <work> --version`, `bugfix <work> <tags>` and `down <work>` refuse in the session without `/caw-bugfix --merge` (of that work, when it names one); `regularize` takes any `/caw-bugfix` |
| `bash scripts/aiwp-cmds.sh open <work> <repo>... --branch fix-qa/<slug>` | `bash tests/caw-work.sh open fix-qa/<slug>` (or `fix-main/<slug>`), from the root; `--request <name>` after `start` as in `/caw-request` |
| `bash scripts/aiwp-project-state.sh <repo>`, `attention: way down pending` | at the root, `git fetch -q origin`; pending: `origin/qa` not in `origin/developer`, or `origin/main` not in `origin/qa`, and the descent tag of its last version (of either series) not there (BR-8) |
| `bash scripts/aiwp-cmds.sh bugfix regularize <repo> <upper> <lower>` | `bash tests/caw-work.sh regularize <upper> <lower>`, at the root under `/caw-bugfix` |
| `bash scripts/aiwp-cmds.sh bugfix analyze <work>`, in `.work/way-down/<work>/<repo>/<lower>/` | written by `bash tests/caw-work.sh down <work>` on a conflict, to `.work/way-down/<work>/<lower>/`, named in its `next:` line |
| the descent tag `down/<tag>`, the flow's table | `down/vmX.Y.Z-rc.N` for the maintenance's series, `down/vX.Y.Z-rc.N` for the product's, on the lower branch of the pair it ends: `developer` once per fix, a `qa` that took a step's pull request by a squash, the `<lower>` of `regularize` |
| `bash scripts/execute-before-commit.sh <clone path> <work branch> [<base>]` | `bash workspace/scripts/execute-before-commit.sh <clone path> <work branch> [<base>]`, from the root, each test it names through `bash tests/caw-work.sh run <work> --level <n> -- <test>` |
| the gate's phase 1 | the tests `bash workspace/scripts/execute-before-commit.sh <clone path> <fix branch> origin/qa` (a fix of `main`: `origin/main`) names, through `bash tests/caw-work.sh run <work> --level 3 -- <test>`, then the command of the line `proof: run in the clone:` of `bugfix <work> --version`, through `bash tests/caw-work.sh run <work> -- ...`: `bash tests/check.sh --merge --base origin/qa --i18n-pending`; a fix of `main`: `bash tests/check.sh --merge --base origin/main` (strict: the translations of what it changes in the fix) |
| `bash scripts/aiwp-cmds.sh bugfix publish <work>` | `bash tests/caw-work.sh bugfix <work> --version`, the version commit, then `bash tests/caw-work.sh bugfix <work> <tags>` |
| `bash scripts/aiwp-cmds.sh bugfix down <work>` | `bash tests/caw-work.sh down <work>` |
| `bash scripts/aiwp-cmds.sh _close-check`, close's own check at `fix done`; `bash scripts/aiwp-cmds.sh close <work>` | done inside `bash tests/caw-work.sh down <work>` at `fix done`, with the check of `bash tests/caw-work.sh close` (the same `close:` and `refused: closing .work/clones/<work> would lose:` lines); `bash tests/caw-work.sh close <work>` |
| the gate's `homologation: restarts on <tag>` | the same line of `bash tests/caw-work.sh down <work>`, the new candidates of both series on it |
| `bash scripts/aiwp-cmds.sh bugfix migration` | `bash tests/caw-work.sh migration` (`--key claude-cli-agents-workspace`) |
| `custom/migration/<project>/<work>.md`, `custom/migration/index.json`, committed in `custom/` | `migration/<work>.md`, `migration/index.json`, committed in the fix clone and, with the outcomes, in the way-down clones (each write its own commit, pushed by the clone's hooks) |
| `custom/requests/` and its index, `index show <name>` | `maintainers/requests/` and its index, `bash tests/caw-work.sh index show request:<name>` |
| `CHANGELOG.md` of the repo | the root `CHANGELOG.md` (the maintenance's version) always and, for a fix of the product, `workspace/CHANGELOG.md` (the product's), each under `## [Unreleased]`, `### Fixed` |
| `rules/review.md` | `.claude/rules/review.md` |
| `python3 -I -B scripts/session-rename.py done [--suffix]`, `closed`, `summary` | `python3 -I -B tests/caw-session-name.py done [--suffix]` (`caw-fix-done-<words>`, right before the publication), `closed` (`caw-fix-closed-<words>`), `summary '<the words>'` (the functional summary of a `caw-fix-<words>` taken from a description, in the first reply), from the root (the root's hook `tests/caw-session-name.py hook` named the session `caw-fix-<words>` at `/caw-bugfix`) |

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
- The tests of the product's "The fix" step 4: what `bash workspace/scripts/execute-before-commit.sh <clone path> <fix branch>` names (no base: the clone's
  local changes), as a stage runs them (`.claude/rules/process.md` step 4). Under `/caw-bugfix qa|main` nothing more:
  no `--version`, no version commit, no publication; the fix ready, say that the owner's
  `/caw-bugfix --merge <work>` ends it.
- Under `/caw-bugfix --merge [<work>]`, one sequence with no question: the tests of the difference (the Mapping's
  gate's phase 1); one `reviewer` (effort `high`) on the range `origin/<qa or main>..HEAD` of the fix, before
  `--version` and any push of `qa` or `main` (a BLOCKER: fixed in the fix clone, its tests again, then the return
  review; nothing published meanwhile); the warnings board, every warning decided; `python3 -I -B
  tests/caw-session-name.py done`; the version, its proof and the publication below; the way down; the close. It stops
  only for a conflict to adapt, a pull request of a protected branch, or a failing test.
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
  `developer`, and `workspace/VERSION` never lowered. No suite runs in a way down, and a step of a fix has no review,
  adapted or not (BR-15 of bugfix-flow): each step runs the tests
  `bash workspace/scripts/execute-before-commit.sh .work/clones/<work>-to-<lower>/claude-cli-agents-workspace <way-down branch> origin/<lower>`
  names, the merge committed, each by name through `bash tests/caw-work.sh run <work>-to-<lower> --level 1 -- <test>`;
  a clean merge is then published with no recorded proof; an adapted one is refused (`no recorded passing proof`)
  with the plan of the step (`proof: run in the clone:`, the validations of what it changes): run it, word for word,
  through `bash tests/caw-work.sh run <work>-to-<lower> -- ...`; then `down <work>` again. A protected `qa`: once the
  owner merges the step's pull request, `down <work>` again deletes that branch and goes on.
- The close (the product's "The merge of the fix" step 6): at `fix done`, `down <work>` printed one `close: <work>`
  line per work of the fix (`<work>` and each `<work>-to-<lower>`), after the check of `bash tests/caw-work.sh close`
  on all of them, read only. Then the footer's command (`--work .work/clones/<work>` and one
  `--work .work/clones/<work>-to-<lower>` per way-down work), and only then `bash tests/caw-work.sh close <work>` of
  each `close:` line, with no question: the close deletes the folders the footer reads. `refused: closing
  .work/clones/<work> would lose:` (exit 1): nothing is closed in any of them and the order stays open; name each
  line, its work and clone, in `Pending:` of the closing board; settled, `down <work>` again lists the works to close.
  Nothing of the fix is for the owner to run in a terminal.
- `main` published with a product version: the GitHub release only as `.claude/rules/security.md` "Mapping" says,
  and a fresh `install.sh` picks up the `vX.Y.Z`.
