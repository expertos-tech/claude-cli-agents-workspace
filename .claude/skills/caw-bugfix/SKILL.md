---
name: caw-bugfix
description: "Fix qa (/caw-bugfix qa: the candidate of the next patch) or production (/caw-bugfix main: the patches) of this repository from its last version, in its two tag series (the maintenance's vmX.Y.Z always, the product's vX.Y.Z when the fix changes it). /caw-bugfix qa|main opens and works the fix (its clone, its commits, its tests), publishing nothing; /caw-bugfix --merge [<work>] runs it to its end with no question in between: the tests of the difference, one review before any push, the publication with its version and tags, the way down (main -> qa -> developer, qa -> developer) with no review, and the close of every work of the fix. It never deploys. Only the owner runs it: the model never invokes it, and bash scripts/caw-work.sh bugfix plan, publish and down refuse in the session unless the owner typed /caw-bugfix --merge."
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

- Projects, several repositories, the dependency graph (`flow-deps.py`), the publication order and `bugfix plan` as a
  read-only report (here it writes the version, Mapping): here one repository and one product, so no project question.
  BR-12 of bugfix-flow (the clones of several
  repositories as one fix, published in all of them or in none, a repository joining the open fix) does not apply:
  one repository, one clone; the review of "The merge of the fix" step 2 is of that one clone.
- `bash scripts/aiwp-cmds.sh bugfix publish ... --test`: here no suite runs because the fix is published: the
  session runs the tests of the difference (`bash workspace/scripts/execute-before-commit.sh <clone path> <fix branch>
  origin/<qa or main>`) and the plan of its proof, `prove <work> <sha>` (the check of a merge: the validations of the
  fix; a fix branch gets no check of area proofs), before the publication, which refuses without the recorded pass of
  that plan, and the version commit is the session's ("CAW rules").
- The gate's phase 2 of a way-down clone (`gate --merge`): here `bash scripts/caw-work.sh bugfix down <work>` publishes
  it.
- The request committed by path in `custom/`: here in the fix clone.

## Mapping

| Product | Here |
| --- | --- |
| `/bugfix`, `/merge`, `/promote` | `/caw-bugfix`, `/caw-merge`, `/caw-promote` |
| `/bugfix qa\|main`, `/bugfix --merge [<work>]` | `/caw-bugfix qa\|main`, `/caw-bugfix --merge [<work>]` |
| the `UserPromptSubmit` hook that records `/bugfix` (`merge` and its work for `/bugfix --merge`); `bash scripts/aiwp-cmds.sh bugfix publish\|down`, the way-down clones and the gate's merge of a way down refusing without `/bugfix --merge` | `scripts/caw-order.py`, through the product's `order_target` and `order_work`; `bash scripts/caw-work.sh bugfix plan\|publish\|down <work>` refuse in the session without `/caw-bugfix --merge` (of that work, when it names one); `bugfix regularize` takes any `/caw-bugfix` |
| `bash scripts/aiwp-cmds.sh open <work> <repo>... --branch fix-qa/<slug>` | `bash scripts/caw-work.sh open fix-qa/<slug>` (or `fix-main/<slug>`), from the root; `--request <name>` after `start` as in `/caw-request` |
| `bash scripts/aiwp-project-state.sh <repo>`, `attention: way down pending` | at the root, `git fetch -q origin`; pending: `origin/qa` not in `origin/developer`, or `origin/main` not in `origin/qa`, and the descent tag of its last version (of either series) not there (BR-8) |
| `bash scripts/aiwp-cmds.sh bugfix regularize <repo> <upper> <lower>` | `bash scripts/caw-work.sh bugfix regularize <upper> <lower>`, at the root under `/caw-bugfix` |
| `bash scripts/aiwp-cmds.sh bugfix analyze <work>`, in `.work/way-down/<work>/<repo>/<lower>/` | `bash scripts/caw-work.sh bugfix analyze <work>`, in `.work/way-down/<work>/<lower>/`, also written when a way-down path is opened and named in its `next:` line |
| the descent tag `down/<tag>`, the flow's table | `down/vmX.Y.Z-rc.N` for the maintenance's series, `down/vX.Y.Z-rc.N` for the product's, on the lower branch of the pair it ends: `developer` once per fix, a `qa` that took a step's pull request by a squash, the `<lower>` of `regularize` |
| `bash scripts/execute-before-commit.sh <clone path> <work branch> [<base>]` | `bash workspace/scripts/execute-before-commit.sh <clone path> <work branch> [<base>]`, from the root, each test it names through `bash scripts/caw-work.sh run <work> --level <n> -- <test>` |
| the gate's phase 1 | the tests `bash workspace/scripts/execute-before-commit.sh <clone path> <fix branch> origin/qa` (a fix of `main`: `origin/main`) names, through `bash scripts/caw-work.sh run <work> --level 3 -- <test>` |
| `bash scripts/aiwp-cmds.sh bugfix publish <work> --test ...` | `bash scripts/caw-work.sh bugfix plan <work>`, the version commit, `bash scripts/caw-work.sh prove <work> <sha>`, then `bash scripts/caw-work.sh bugfix publish <work>` |
| `bash scripts/aiwp-cmds.sh prove <work>-to-<lower> <sha> --test ...` | `bash scripts/caw-work.sh prove <work>-to-<lower> <sha>`: the plan of the profile, after the tests of the path ("CAW rules") |
| `bash scripts/aiwp-cmds.sh bugfix down <work>` | `bash scripts/caw-work.sh bugfix down <work>` |
| `bash scripts/aiwp-cmds.sh bugfix migration` | `bash scripts/caw-work.sh bugfix migration` (`--key claude-cli-agents-workspace`) |
| `custom/migration/<project>/<work>.md`, `custom/migration/index.json`, committed in `custom/` | `migration/<work>.md`, `migration/index.json`, committed in the fix clone and, with the outcomes, in the way-down clones (each write its own commit, pushed by the clone's hooks) |
| `custom/requests/` and its index, `index show <name>` | `maintainers/requests/` and its index, `bash scripts/caw-work.sh index show request:<name>` |
| `CHANGELOG.md` of the repo | the root `CHANGELOG.md` (the maintenance's version) always and, for a fix of the product, `workspace/CHANGELOG.md` (the product's), each under `## [Unreleased]`, `### Fixed` |
| `rules/review.md` | `.claude/rules/review.md` |
| `python3 -I -B scripts/session-rename.py done [--suffix]`, `closed`, `summary` | `python3 -I -B scripts/caw-session-name.py done [--suffix]` (`caw-fix-done-<words>`, right before the publication), `closed` (`caw-fix-closed-<words>`), `summary '<the words>'` (the functional summary of a `caw-fix-<words>` taken from a description, in the first reply), from the root (the root's hook `scripts/caw-session-name.py hook` named the session `caw-fix-<words>` at `/caw-bugfix`) |

## CAW rules

The flow probe, temporary, for every operation of its table this skill performs (read in full when the skill runs):

@.claude/flow-probe.md

- A fix of `qa` or `main` follows the two tag series (git-flow part 2, BR-10, BR-11): the maintenance's tag always,
  since the root `CHANGELOG.md` records the fix; the product's only for a change of the product's paths
  (`docs/releases.md` "Versions"), and then the root `CHANGELOG.md` records that publication under `### Product`. So a
  fix of the
  maintenance alone (`CLAUDE.md`, `.claude/`, `scripts/`, `tests/`, `docs/`...) in `qa` or `main` is a `/caw-bugfix`
  too, with only `vmX.Y.Z-rc.N` or `vmX.Y.Z`.
- The fix with a test that fails without it, and its entries under `## [Unreleased]`, `### Fixed`, in the category
  form and never a group (`.claude/rules/docs.md` "Changelogs"): each becomes a section of its own, the next
  patch of the version published on its branch (`qa` `vm1.4.2-rc.4`: `vm1.4.3-rc.1`; `main` `vm1.4.6`: `vm1.4.7`). In the root `CHANGELOG.md` always, in
  `workspace/CHANGELOG.md` too for a fix of the product (no entry: nothing to publish). A doc it changes that has a
  translation: the translation in the fix.
- The tests of the product's "The fix" step 4: what `bash workspace/scripts/execute-before-commit.sh <clone path> <fix branch>` names (no base: the clone's
  local changes), as a stage runs them (`.claude/rules/process.md` step 4). Under `/caw-bugfix qa|main` nothing more:
  no `bugfix plan`, no version commit, no publication; the fix ready, say that the owner's
  `/caw-bugfix --merge <work>` ends it.
- Under `/caw-bugfix --merge [<work>]`, one sequence with no question: the tests of the difference (the Mapping's
  gate's phase 1); one `reviewer` (effort `high`) on the range `origin/<qa or main>..HEAD` of the fix, before
  `bugfix plan` and any push of `qa` or `main` (a BLOCKER: fixed in the fix clone, its tests again, then the return
  review; nothing published meanwhile); the warnings board, every warning decided; `python3 -I -B
  scripts/caw-session-name.py done`; the version, its proof and the publication below; the way down and the close, which
  the publication and `bugfix down` make. It stops only for a conflict or a migration path to adapt, a pull request of
  a protected branch, or a failing test.
- The version: `bash scripts/caw-work.sh bugfix plan <work>` releases the changelogs as the candidates of
  the next patch (`qa`) or the patches (`main`, with `workspace/VERSION` for a product version) and prints one `version:` line per
  series; with a product version, the root `CHANGELOG.md` also records it under `### Product`. `<tags>` below is
  what it printed, product first, separated by a space. A request the fix ran: its `## Execution` block (the
  product's "The end" step 1), written in the fix clone where the request is
  (`bash scripts/caw-work.sh index show request:<name>` names its path), committed with the fix, never a tag or a
  publication line. One commit `chore(release): <tags>` (pushed by the hooks).
  Then its proof, `bash scripts/caw-work.sh prove <work> <sha>`, `<sha>` that commit, with nothing uncommitted: the plan
  of the profile for a fix of its target, the validations of the fix (the tests of the difference ran on the fix's
  commits, and the version commit changes only records), its pass recorded on the commit for the publication.
- The publication: `bash scripts/caw-work.sh bugfix publish <work>`, after the footer's command (the product's "The
  merge of the fix" step 4): refused, nothing moved, with no recorded pass of the plan on HEAD (`no recorded passing
  proof`); the merge lock (only the fix's own commits), the secret scan of what leaves, then one atomic push of `qa` or
  `main`, the annotated tags and every clean step of the way down; the fix branch leaves the remote. A protected `qa` or
  `main`: the publication's pull-request route (`gh`), nothing tagged (`pending: pull request <side> -> <branch>`);
  tell the owner to merge it, then the same command, run again, tags it on the merge that holds that tree. The same
  `pending:` line again: not merged yet.
- The way down (the product's "The way down"): a step that merges with nothing left to a person goes in the
  publication's push, with no path and no test of its own. A step that conflicts, or that its migration record sends
  to a path (`already-fixed`, `mixed`, `adapt`), opens `.work/clones/<work>-to-<lower>/claude-cli-agents-workspace`
  with the merge started. Adapt the files there with the dated sections below the `Unreleased` one of `developer`, and
  `workspace/VERSION` never lowered, and commit the merge. No suite runs in a way down, and a step of a fix has no
  review, adapted or not (BR-15 of bugfix-flow): run the tests
  `bash workspace/scripts/execute-before-commit.sh .work/clones/<work>-to-<lower>/claude-cli-agents-workspace <way-down branch> origin/<lower>`
  names, each through `bash scripts/caw-work.sh run <work>-to-<lower> --level 1 -- <test>`, then
  `bash scripts/caw-work.sh prove <work>-to-<lower> <sha>` (the validations of what it changes; a production's close
  also the proofs of the areas of what was adapted), then `bash scripts/caw-work.sh bugfix down <work>`, which publishes
  it and takes the next step. A protected `qa`: once the owner merges the step's pull request, `bugfix down <work>`
  again goes on.
- The close (the product's "The merge of the fix" step 6): at `fix done`, the command that reached it (`bugfix publish`
  or `bugfix down`) closes every work of the fix itself, all or none, one `close: <work>` line each: run no
  `bash scripts/caw-work.sh close` for them. The footer's command (`--work .work/clones/<work>` and one
  `--work .work/clones/<work>-to-<lower>` per way-down work) runs before `bugfix publish`, and before each
  `bugfix down` that can end the fix, since it reads those folders. `the fix stands ... but closing <work> would lose
  what is above`: nothing is closed and the order stays open; name each line, its work and clone, in `Pending:` of the
  closing board; settled, `bugfix down <work>` again ends it. Nothing of the fix is for the owner to run in a
  terminal.
- `main` published with a product version: the GitHub release only when the owner asks (`.claude/rules/security.md` "Mapping"),
  and a fresh `install.sh` picks up the `vX.Y.Z`.
