# Functional request: the product and the maintenance on the unified aiwp-cmds.sh

**Session:** rq-aiwp-switch | rq-switch-commands

This prompt is a development environment; our only concern is the security of the data.

It starts only when the owner authorizes the use of `components/scripts/`, after the unified scripts are finished
(`aiwp-cmds-unified`) and tested step by step. Until then `workspace/` and the maintenance stay as they are.

## 1. Objective

Put the product and the maintenance on the one command built in `components/scripts/aiwp-cmds/` by `aiwp-cmds-unified`,
each with its profile, so a fix made once reaches both sides, and take out of both the logic the components now hold,
with nothing either side does lost.

## 3. Business rules

- BR-1: The product's command `aiwp-cmds.sh` and the maintenance's command run the unified command with their own
  profile. No copy of the logic of a component stays in `workspace/` or `tests/`.
- BR-2: Nothing that worked is lost: the parity matrix of `aiwp-cmds-unified` passes for both sides before a call is
  switched. `tests/caw-work.sh`, `tests/lib/flow.sh` and the parts of `workspace/scripts/` replaced are deleted only
  when the owner asks, after that.
- BR-3: A work opened by the old commands and still open at the switch is resumed by the new command with nothing lost.
- BR-4: The company-terms validation leaves both sides entirely, with no replacement scan: the product's `custom-terms`
  check of the gate, `custom/core-terms.txt` and `AIWP_TERMS_FILE`, the removal of terms by `/bug-report` (secrets are
  still removed); the maintenance's scan of what leaves a work clone at push, `push --accept-terms` and its accepted
  list, `repo-terms` of `tests/check.sh` and the list it passes to the product gate, `tests/lib/terms.sh`.
- BR-5: In its place, one rule of the product (`workspace/rules/security.md`) says what that validation checked, that
  nothing going to a public repository or into a report holds a company, customer or project name, and that the
  session checks it by reading that text before the commit, the push or the report, with no script; a name found stays
  case 1 of a warning, asked once. The maintenance's layer refers to it, with no copy.
- BR-6: The copies inside the maintenance go: the test of the main root of a work clone (six times), the read of the
  language (three), the clone's name (six) and the opening of a clone (two), each replaced by the component or by one
  shared function; the session environment (`tests/caw-guard.py` with its own copy of it) on `session-env`, the flow
  verdict (`tests/caw-guard.py` repeating the body of `flow_verdict`) on `flow-verdict`, and every other script of
  either side that infers a location.
- BR-7: Every rule, skill, agent, hook, document and setting of both sides that names a command, script or check this
  request replaces or removes says what holds after it, in the same step; the renamed commands among them (`bugfix
  down`, `bugfix migration`, `promote` in three calls: decisions O-4 and O-5 of the plan
  `aiwp-cmds-unified-inventory`).
- BR-8: What reads the record of a work branch reads `branch.<name>.*`: the product's `aiwp-gate.sh`, which reads
  `aiwp.source`, `aiwp.base`, `aiwp.branch` and `aiwp.fix` and refuses a path without them ("not a clone made by
  aiwp-cmds.sh open"), and every other script and hook of either side that reads an `aiwp.*` or `caw.*` key. Until then
  a work opened by the new command cannot pass the gate.

## 4. Acceptance criteria

- AC-1: Given each side's command after the switch, when the parity matrix runs with it, then every scenario gives the
  result recorded by `aiwp-cmds-unified`.
- AC-2: Given a work opened by the old command of either side, when the new one resumes it, then its record, its
  request and its commits are the same.
- AC-3: Given a work branch of either side, when a commit is pushed and the gate and the validations run, then no
  company-terms scan runs and no line about it prints, and `/bug-report` keeps a term of the old list while removing a
  secret.
- AC-4: Given `workspace/rules/security.md`, when read, then one rule says what to check about company names and that
  it is checked by reading, with no script, and `.claude/rules/security.md` refers to it.
- AC-5: Given a search of `workspace/` and `tests/` for the logic a component provides, or for `core-terms`,
  `accept-terms`, `repo-terms`, `terms.sh` and `AIWP_TERMS_FILE`, outside released changelogs, closed requests, plans
  and the old commands BR-2 keeps until the owner asks, then nothing is found.
- AC-6: Given a work opened by the new command with the product's profile, when `/merge` runs its gate, then the gate
  reads its source, base and branch and judges it as one opened by the command of today.

## 7. Out of scope

- The code of the unified command and of the components: `aiwp-cmds-unified`; what `components/scripts/` still assumes
  of a repository of its own: `components-scripts-before-use`.
- The folder `components/` as the base of the product, with no `workspace/`: the plan `components-as-base`.

## 11. Steps and effort

### step1: both sides on the unified command

Why: the command of each side is what every skill, rule and hook calls. Covers: BR-1, BR-2, BR-3, BR-7, BR-8, AC-1,
AC-2, AC-6.

### step2: the company-terms validation out of both sides, the textual rule in

Why: it lives in the push and the gate that step1 moved. Covers: BR-4, BR-5, BR-7, AC-3, AC-4.

### step3: the copies of the maintenance and the inferred locations

Why: the rule end to end, in every script the unified command does not replace. Covers: BR-1, BR-6, BR-7, AC-5.

## Depends on

- aiwp-cmds-unified: the unified command, the two profiles and the parity matrix.
- components-scripts-before-use: the code of the components ready to be used inside this repository.

## Assumed decisions

- Open: what the textual rule names. Decided: the names the terms list held (company, customer, project). Reason: it
  checks what the script checked, no more.
- Open: the git-ignored lists already on disk (`custom/core-terms.txt`, the accepted list). Decided: left where they
  are, read by nothing. Reason: a person's file is not deleted unasked.

## Authorizations

- Authorized: removing the company-terms checks of the product gate, of `/bug-report` and of the push of a work clone,
  protections of the product and of the maintenance, with `workspace/rules/rules.md` of the mandatory core changed to
  match. Reason: the owner's decision on the plan `scripts-given-repo-and-path-legacy`, "this terms validation will be
  completely excluded", on both sides.
- Authorized: replacing `workspace/scripts/aiwp-cmds.sh`, part of the mandatory core, by the same command on the
  components, with nothing it does lost (BR-2).

## Open questions

- When the use of `components/scripts/` is authorized, and whether both sides switch together or the maintenance first.
- How the installer brings the components into an installation: decided before as a folder `flow-scripts`, since
  `scripts/` is the product's own folder there; confirm when this request starts.
