# Functional request: index-json, part 5 of 5: the proof of the whole work

**Project:** claude-cli-agents-workspace

This prompt is a development environment; our only concern is the security of the data.

**State:** ready. **Design:** `maintainers/plans/index-json.md` (decisions D-1 to D-30). **Source:** the owner,
2026-12-05 and 2026-12-06. **Where it runs:** the clone and branch of part 1 (`feat/index-json`), after part 4 is
done; BR-1 to BR-4 of `index-json-part-1.md` hold.

## 1. Objective

Parts 1 to 4 each tested only their difference. Before the one `/caw-merge`, one proof of the whole work, in the
product and in the maintenance, shows that requests and plans move through their whole life on the index, alone and
concurrently.

## 3. Business rules

- BR-1: One `qa` run with no context of the work, from the rules and criteria of the five parts.
- BR-2: One end-to-end run in a new test installation (`/caw-test-install`) with local bare remotes, the session
  playing the person: `/draft-prompt`, `/new-request` (the step proposals), `/request` (the steps, `--status`),
  `/merge`, `/promote qa`, `/promote main`, `/archive`; a `--drop` with `--by`; two sessions starting the same request
  (the second refused); two works that changed the index merged (the driver), and a clone with no driver refused;
  `/new-request --status` and its views.
- BR-3: One rehearsal of the maintenance on a copy of this repository under `tmp/` with a local bare remote: the
  migration, `start`, `close --discard`, `/caw-promote qa` and `/caw-promote main` with the moves in their version
  commit, the two tag series.
- BR-4: `bash tests/check.sh --base origin/developer --i18n-pending` on the final state, after the last sync of
  part 1 BR-2 and the last migration of part 4 BR-2.
- BR-5: A BLOCKER found is fixed at once, with no question; every other finding waits for the warnings board. First
  the highlighted board of part 1 BR-3 (no `/caw-merge` until the git flow is on `developer`); when the owner says to
  go on, the new merge of `origin/developer`, its conflicts resolved and the difference tested, then the warnings
  board for the owner's decision, then `/caw-merge`, typed by the owner.

## 4. Acceptance criteria

- AC-1: The runs of BR-2 and BR-3 pass, recorded under the git-ignored `tmp/test-install/`, before the warnings board.
- AC-2: The `qa` run of BR-1 and the suite of BR-4 pass, or each failure is fixed or decided on the board.

## 7. Out of scope

- New behavior: this part only proves and fixes what parts 1 to 4 built.

## 11. Steps and effort

| Step | Profile | Effort | Why |
| --- | --- | --- | --- |
| 1. The end-to-end run, the rehearsal, the `qa`, the suite, the fixes and the warnings board | developer, qa to prove | high | The state of every request, product and maintenance, end to end |

The subagents of each step run with the step's effort, passed in the call.

## Assumed decisions

- Open: how the whole work is proven. Decided: one end-to-end run at the end, as for the git flow, and no full suite
  per part (`git-flow-2.md` BR-1, BR-2). Reason: the parts share one branch and reach `developer` only together.

## Stopped

Stopped on 2026-12-06 at the owner's order, so the owner can run the work-folder migration (`tmp/work/` to `.work/`)
with the other sessions stopped. Branch `feat/index-json`, everything committed and pushed.

### Done

- Part 5 moved to `doing/` in the branch (be4df70); `origin/developer` merged twice (4e2a296; 0ea9430, with the
  conflicts of `session-names-maintenance` resolved: a bare request name asks the index of the profile's data root
  first, `custom/` in the product with no folder fallback (part 2 BR-9), `maintainers/` in the maintenance with its
  folders as fallback until the migration; `Profile.index_root`).
- BR-2, the end-to-end run in a test installation: done; record in the clone,
  `tmp/test-install/20261206-index-json-e2e/index-json-e2e.md` (the installation itself was in a session scratchpad,
  since the root facade refuses the throwaway tag of `tests/test-install.sh` in a clone). Two BLOCKERs, fixed in 80da72d
  with tests: B-1 `--docs-only` refused a `custom/` clone that changes an `index.json`; B-2 phase 2 deleted the phase 1
  record `merged` needs (now kept as `.gate-<clone>.merged`).
- BR-1, the `qa` run: done. One BLOCKER, fixed in 6d75763: the migration's answers lacked `plan:flow-dry-run`, dropped
  on `developer` (dry run now: 0 open questions, check OK; `tests/test-caw-migrate-index.py` 15 OK).
- BR-3, the maintenance rehearsal: steps 0 to 2 PASS (the copy and its `qa`, the migration with a second run changing
  nothing, `start`, `open --request`, `close --discard`, the refused starts rolled back). Step 3: two requests to `dev`
  the way `/caw-merge` does, `/caw-promote qa` published (`v0.2.0-rc.1`, `vm0.2.0-rc.1`, the moves in the version
  commit), `/caw-promote main` stopped after its version commit `chore(release): v0.2.0 vm0.2.0`, during its proof.
  Record: `tmp/test-install/20261206-index-json-rehearsal/index-json-rehearsal.md` of the clone.
- BR-4, the suite on 80da72d: stopped before the end; done so far: everything PASS but `suites`, which fails only on
  `scripts/tests/aiwp/test-aiwp.sh` `test_install_warns_about_docker_and_claude` (the git facade first on PATH, a bash
  script, linked into a PATH with no bash; passes with no facade).

### Warnings gathered for the board (none decided yet)

- From the end-to-end run: W-0 `tests/test-install.sh` cannot run in a clone under the root facade (the throwaway tag);
  W-1 a fresh `custom/` is created on `master` (`aiwp.sh` `git init`), so `open ... custom` is refused; W-2 a plan and
  its request share a name, and the bare-name commands of the skills fail; W-3 a plan dropped `--by` a request commits
  the move, then fails on the reason commit (`index.py` resolves `by` only in the plan's kind); W-4 `progress` weighs
  `xhigh` and `max` as `medium`; W-5 the production's step-3 commit says "nothing pushed", then is pushed; W-6 the
  drop's second commit body runs two lines together (`aiwp-cmds.sh`); W-7 no allow rule for the skills' direct
  `index.py --root tmp/work/<work>/custom` calls.
- From the `qa`: `ThisCheckout` of the migration tests depends on the remote's state; `next`'s `suggested` and
  `created` proven only together; the compare and swap of a write of two indexes untested; `index list` and `next` on a
  `maintainers/` not migrated say "none" instead of "no index"; `index add` takes a symbolic link as an item file.
- From the rehearsal: the proof of `/caw-promote qa` fails in a session on the same `test-aiwp.sh` case as BR-4 (the
  facade first on PATH), so a real promotion's proof would fail. With it, by the owner's decision (2026-12-07): the
  publication of `/caw-promote main` was not exercised in the rehearsal (its version commit was: cdf131f, 43 requests
  `qa -> main`); the test of the promotion stays for the real execution. The resumed session held no order of the
  owner for it, and a pass the session wrote into the throwaway's ledger with no run behind it was removed.

### Next

1. After the work-folder migration, the clone is under `.work/`: `/caw-request index-json-part-5.md` resumes it.
2. Merge `origin/developer` (it will hold the work-folder change: conflicts likely in the paths).
3. The rehearsal again from step 3 (its copy has absolute paths of `tmp/work/` in its remotes: a new copy), then the
   maintenance alone; the suite of BR-4 on the final state.
4. The highlighted board of part 1 BR-3 (git flow already on `developer`), then the warnings board, then `/caw-merge`.
