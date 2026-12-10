# Functional request: every script runs on the repository and the path it is given

**Session:** rq-scripts-path | rq-given-path

This prompt is a development environment; our only concern is the security of the data.

Continues the survey of request `product-first-maintenance-rule` (its step3) and the plan `scripts-no-copy`.

## 1. Objective

A script runs on the repository and the path it is given, never on what it infers from where it lives or from a fixed
name. Today each script carries "where it runs" inside it (its root is the folder above it, the clone has a fixed name,
the base is `developer`, the requests live in `maintainers/` or `custom/`, the clone's settings use `caw.` or `aiwp.`),
so the product and the maintenance could not share one script for the same job: they became two copies that drifted,
and about 29 fixes of the maintenance never reached the product. The owner calls this a strong concept error.

## 3. Business rules

- BR-1: The rule: every script of the product (`workspace/scripts/`, its `lib/` and `facade/`) and of the maintenance
  (`tests/`, but the test suites and fixtures) takes the repository, the clone path, the base, the data root and the
  settings prefix it works on as input. The maintenance and the product differ only by what they pass, or by a
  `caw-<name>` script that loads the product's and implements only the difference.
- BR-2: Inventory first: every script that infers a location (from its own folder, a fixed name, a fixed branch, a
  fixed data root or settings prefix), each with the line, what it infers and the input that replaces it, written in
  "Findings" below, with the survey of the pairs already there.
- BR-3: The owner guides the work: each step starts by showing the owner, in plain text, what it will change in each
  script (the inputs, the rules each side keeps, examples of the result before and after), and changes code only with
  the owner's direction. The owner's decisions are written in this request.
- BR-4: A pair that does the same job: the rules only the maintenance has enter the product first, tested there
  first; the protections only the product has enter the maintenance; then the maintenance calls the product's script
  with its own inputs and keeps only the difference the owner decides.
- BR-5: Same input, same result: after each change, each side gives the same output as before for the same input,
  but what the owner decided.
- BR-6: The maintenance's company-terms scan is removed completely: the scan of what leaves a work clone at push,
  `push --accept-terms` and its accepted list, `repo-terms` of `tests/check.sh` and the list it writes for the
  product gate, `tests/lib/terms.sh`, and every rule, skill and document of the maintenance that names them. The
  product's check (`custom-terms` of its gate, the cleaning of `bug-report.py`) stays.

## 4. Acceptance criteria

- AC-1: Given "Findings", when read after step1, then each script that infers a location has its line, what it
  infers, the input that replaces it and the owner's decision.
- AC-2: Given a script changed, when it runs from another folder with its inputs given, then it works on what it was
  given; no line of it derives a location from its own folder or a fixed name, but a default the owner accepted.
- AC-3: Given `tests/caw-work.sh` after step3, when it runs the same input as before, then it calls
  `workspace/scripts/aiwp-cmds.sh` and gives the same result, but the differences the owner decided; each maintenance
  rule that entered the product has a scenario in the product's tests.
- AC-4: Given a maintenance clone after step3, when a commit that carries `config/.env` is pushed, or a push names
  another work branch, then the push is refused.
- AC-5: Given a maintenance clone after step2, when a commit is pushed, then no company-terms scan runs and no line
  about it prints; no maintenance script, rule, skill or document names the scan.
- AC-6: Given `tests/lib/flow.sh` after step4, when the flow rehearsal runs, then it passes with the publication on
  the product's scripts; a fix published while an earlier way down is pending is refused.

## 7. Out of scope

- Moving the maintenance's scripts out of `tests/` (plan `maintenance-scripts-folder`).
- The choice of the proofs of a difference (P7: `tests/proofs.py` and the suite selection of the product's gate), a
  design change of the product's gate.
- Conflicts and duplicates of rules, skills and agents (request `maintainer-layer-conflicts`).

## Depends on

- product-first-maintenance-rule: the rule "the product first, the maintenance by reference" in the skills and the
  field `target` of the index.

## Findings

From the survey of `product-first-maintenance-rule` step3 (2026-12-09; line numbers of that commit). Pairs P4 and
P8 were done there, and the product's side of P5; P3 (the company-terms scan) is removed from the maintenance (BR-6);
P5 and P6 enter the inventory; P7 is out of scope.

### P6: the root guard's decision, `tests/caw-guard.py` and `workspace/scripts/guard-bash.py`

`tests/caw-guard.py` already loads the product's guard and adds only its difference (`developer` free at the root,
the maintenance's names); lines 200-208 repeat the body of `flow_verdict` (`guard-bash.py` 3574-3580). With the rule
of BR-1, `flow_verdict` takes the repository kinds to judge and the maintenance calls it.

### P5: the session environment, `tests/caw-guard.py` and `workspace/scripts/setup-claude.sh`

`product-first-maintenance-rule` brought the product's `write_session_env` (`setup-claude.sh`) to the maintenance's
rule: with the git facade missing it writes nothing. The maintenance still runs its own copy, `cmd_session_env` of
`tests/caw-guard.py` (the facade first on `PATH`, once per `CLAUDE_ENV_FILE`). With the rule of BR-1, the product's
logic takes the facade folder and the env file it is given, and the maintenance calls it.

### The locations each side infers

| Inferred today | Maintenance (`tests/caw-work.sh`) | Product (`workspace/scripts/aiwp-cmds.sh`) |
| --- | --- | --- |
| Root | the folder above the script (line 383) | the folder above the script |
| Clone | one per work, fixed name `claude-cli-agents-workspace` (`clone_dir`, line 386) | `.work/clones/<work>/<repo>`, several repos |
| Base | `developer` (61 mentions) | by the repo's kind (`git-flow.py` table) |
| Clone settings | `caw.branch`, `caw.base`, `caw.pushed`, `caw.flow`, `caw.proof`, `caw.tag` | `aiwp.*` |
| Requests | `maintainers/`, the same repository: start, put back, drop and archive are transition commits on `developer` | `custom/`, a repository of its own |

### P1: `tests/caw-work.sh` (2284 lines) and `workspace/scripts/aiwp-cmds.sh` (2248)

- Functions: 74 (1777 lines) in the maintenance, 82 (1881) in the product; 46 and 54 exist on one side only. Of the
  28 with the same name, 3 are identical (`die`, `flow_locks_apply`, `settings_language`), 3 similar (`works_json`,
  `copies_status`, `cmd_precommit`) and 22 do the same job with other rules (`open`, `close`, `run`, `push`,
  pre-push, `merged`, `drop`, `archive`, `status`, the clone hooks).
- History on `developer`: 41 commits on the maintenance's script (17 `fix`), 50 on the product's (22 `fix`), 12 on
  both. Fixes only in the maintenance include: start over refuses a clone with no recorded push; `run` takes only a
  closed list of commands and exact git options and never pushes around the clone's hooks; close deletes read-only
  trees before the branch; a promotion publishes only a sha whose planned proof passed.
- Only in the maintenance: never a force push (a rewrite of pushed commits is refused, with how to keep the change);
  the company-terms scan of what leaves, with the owner's acceptance; `run` by an allow-list, paths inside the clone,
  the proof record and the index merge-driver check; close against `origin/<base>`, deleting the merged remote
  branch; transition commits checked against `origin/developer` by `index.py shape`; `start` as its own command,
  `publish`, `push --accept-terms`.
- Only in the product: a commit that carries `.env` or `local.settings.json` refused at push, and gitleaks on what
  leaves (Docker needed); in a session, a clone pushes only its own branch (`git-flow.py check-ref`); several repos,
  `.env` copies, the owning session; `up`, `down`, `deploy`, `rollback`, `playground`, `custom-main`, step records.
- Examples: an amend of a pushed commit is pushed with a lease by the product and refused by the maintenance; a commit
  adding `config/.env` is refused by the product and pushed by the maintenance; `git push origin
  HEAD:refs/heads/feat/other-work` from a clone is refused by the product and let through by the maintenance; `run
  <work> -- cat /etc/hosts` is refused by the maintenance and run by the product.
- What carries over as is (it takes the clone path): never force, the `run` allow-list, close against the remote,
  deleting the merged branch, removing read-only trees. What needs inputs: `open` and `status` (several repos, the
  base of each). What stays the maintenance's: the transition commits at the root.

### P2: `tests/lib/flow.sh` (1199) and `workspace/scripts/aiwp-flow.sh` (577) with `lib/flow-production.sh`, `lib/flow-bugfix.sh`, `lib/flow-down.sh`, `lib/flow-cycle.sh`

- Both use the product's libraries for the lock, tags, atomic push, merge lock, closing check, order and pull request;
  the orchestration is written twice: tag and publish (`flow_publish` 662 : `publish_repo`, `publish_main`,
  `fix_publish_repo`), the pull request of a protected branch, the document proof, the requests a promotion moves, the
  fix and the way down.
- Only in the maintenance: publication only with recorded passes (the ledger); two tag series in one atomic push;
  requests moved inside the version commit, checked by `shape`; the adapted way-down merge proven by its areas; the
  cycle close inside `down`.
- Only in the product: a fix refused while an earlier fix's way down is pending (`flow-bugfix.sh` line 239); the
  `CHANGELOG.md` rebuilt on the way down (`flow-bugfix.py down-changelog`); the document proof in a worktree with the
  repo's own lint settings; several repos in dependency order.

### Already by reference, and maintenance only

- By reference: `tests/caw-session-index.py`, `tests/caw-session-name.py`, `tests/caw-order.py`, `tests/facade/git`,
  `tests/caw-ask-question-format.py` (its `root` mode), and since `product-first-maintenance-rule` `tests/caw-guard.sh`
  and the `env` of `tests/caw-telemetry.py`.
- Maintenance only, no product counterpart: `tests/caw-language.py`, `tests/caw-migrate-index.py`,
  `tests/flow-lab.sh`, `tests/review-fixtures.sh`, `tests/lib/layers.sh`, `tests/proof-lab/`.
- Copies inside the maintenance: the "main root of a work clone" test six times (`caw-session-index.py`,
  `caw-ask-question-format.py`, `caw-guard.py`, `caw-telemetry.py`, `proofs.py`, `lib/flow.sh`), the language read
  three times.

## Authorizations

- Authorized: removing the maintenance's company-terms scan, a protection of what leaves a work clone. Reason: the
  owner: "remove this validation completely in the maintainer"; the owner never asked for it and it kept warning.

## Assumed decisions

- Open: target of the index. Decided: `both`. Reason: it changes the product's scripts and the maintenance's.
- Open: rules specific to the maintenance. Decided: the owner states them per script in each step (BR-3). Reason: the
  request is built with the owner.
- Open: order. Decided: after `product-first-maintenance-rule` (required); never with `maintainer-layer-conflicts`.
  Reason: it uses that rule and field; both change maintenance scripts.
- Open: priority. Decided: `high`, equal to the criticality. Reason: the default.
- Open: acceptance criteria. Decided: AC-1 to AC-6, derived from the BRs and the survey. Reason: the ideas bring the
  rule and the pairs.

## 11. Steps and effort

### step1: inventory of every script that infers a location, decided with the owner

Why: the changes stand on it and on the owner's direction. Covers: BR-1, BR-2, BR-3, AC-1. Proofs: none (it changes
only this request).

### step2: the maintenance's company-terms scan removed

Why: a protection taken away, before P1 makes `tests/caw-work.sh` smaller. Covers: BR-6, AC-5. Proofs:
`bash tests/test-caw-work.sh`, `python3 tests/test-proofs.py`, `bash tests/test-check.sh` and the planted defects
(`python3 tests/proof-lab/defects.py run --name merge --defect-alone --expect-caught --proof 'bash tests/check.sh
--merge --base origin/developer --i18n-pending'`).

### step3: P1, the work clones on the product's script

Why: the largest pair, the clone hooks and the pre-push. Covers: BR-1, BR-3, BR-4, BR-5, AC-2, AC-3, AC-4. Proofs:
`bash tests/check.sh --part product --base origin/developer --i18n-pending` first, then `bash tests/test-caw-work.sh`;
when `workspace/scripts/lib/flow-*.sh` changes, the flow rehearsal (`bash tests/flow-lab.sh rehearse <work>`),
`python3 -m unittest discover -s workspace/scripts/tests -p test_guard_flow.py` and `bash tests/test-caw-guard.sh`.

### step4: P2, the git flow publications on the product's scripts

Why: publication, tags and the hard rules of the flow. Covers: BR-1, BR-3, BR-4, BR-5, AC-2, AC-6. Proofs:
`bash tests/check.sh --part product --base origin/developer --i18n-pending` first, then the flow rehearsal
(`bash tests/flow-lab.sh rehearse <work>`), `python3 -m unittest discover -s workspace/scripts/tests -p
test_guard_flow.py`, `bash tests/test-caw-guard.sh` and `bash tests/test-caw-work.sh`.

### step5: the other scripts of the inventory, P5 and P6 among them

Why: the rule end to end, in the order the owner decided in step1. Covers: BR-1, BR-3, BR-5, AC-2. Proofs: those of
each area it changes, as `bash tests/check.sh --list` prints them, the product's first; `bash tests/test-install.sh`
(`/caw-test-install`) when it changes a path of the installer.
