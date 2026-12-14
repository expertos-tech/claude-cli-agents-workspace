# Functional request: the product and the maintenance use the standalone scripts

**Session:** rq-standalone-scripts | rq-scripts-switch

This prompt is a development environment; our only concern is the security of the data.

## How it runs

The owner's instruction, over any other guidance of this request: the run is interactive. At its start it executes
nothing of the work: it creates only what the start needs (the request started, its clone open), names the session,
then pauses and shows what it understood of the request. The work then goes item by item, each one validated with the
owner in the conversation before the next. The owner's instructions in the conversation always prevail over this
request.

Built from the plan `scripts-given-repo-and-path-legacy`, section 5, items 1 to 4. It continues the cancelled request
`scripts-given-repo-and-path` (the plan's appendix A: its rule, its inventory and the owner's decisions D-1 to D-11).

## 1. Objective

Every script runs on the repository and the path it is given, never on what it infers from where it lives or from a
fixed name. The scripts that control the flow became a product of their own, `scripts/` (work branch, flow, flow
verdict, index, run record, shell-line reader, publication, session environment, change control). The product
(`workspace/`) and the maintenance stop keeping their own copies of that logic and call those components, each
passing its own layout, so a fix made once reaches both sides.

## 3. Business rules

- BR-1: For what a component of `scripts/` covers, both sides call it by its path with arguments; no copy of its logic
  stays in `workspace/` or the maintenance. What a side needs and a component lacks is added in `scripts/` first, by
  the agent that maintains that folder, briefed with the task alone; this request never edits `scripts/`.
- BR-2: Each call gives the component the repository, the path, the base, the data root, the settings and the remote
  it works on, from the side's layout; no script of either side derives them from its own folder or a fixed name (the
  kinds of location of the plan's inventory), but a default the owner accepts.
- BR-3: The two sides differ only by what they pass (D-10): a behavior that differs follows a fact of the layout given,
  never the name of a side.
- BR-4: Nothing that worked is lost (D-9): for the same input each side gives the same result as before, but the
  owner's decisions, D-1 to D-11 of the plan and those of this run, written in this request. The commands replaced
  (`workspace/scripts/aiwp-cmds.sh`, `tests/caw-work.sh`, `tests/lib/flow.sh` and the others of the inventory) stay
  until their replacement is validated, and are deleted only when the owner asks.
- BR-5: The company-terms validation leaves both sides entirely, with no replacement scan: the product's
  `custom-terms` check of the gate, `custom/core-terms.txt` and `AIWP_TERMS_FILE`, the removal of terms by
  `/bug-report` (secrets are still removed); the maintenance's scan of what leaves a work clone at push,
  `push --accept-terms` and its accepted list, `repo-terms` of `tests/check.sh` and the list it passes to the product
  gate, `tests/lib/terms.sh`.
- BR-6: In its place, one rule of the product (`workspace/rules/security.md`) says what that validation checked, that
  nothing going to a public repository or into a report holds a company, customer or project name, and that the
  session checks it by reading that text before the commit, the push or the report, with no script; a name found stays
  case 1 of a warning, asked once. The maintenance's layer refers to it, with no copy.
- BR-7: The copies inside the maintenance go: the test of the main root of a work clone (six times), the read of the
  language (three), the clone's name (six) and the opening of a clone (two), each replaced by the component or by one
  shared function.
- BR-8: Every rule, skill, agent, hook, document and setting of both sides that names a command, script or check this
  request replaces or removes says what holds after it.

## 4. Acceptance criteria

- AC-1: Given a script of either side changed, when it runs from another folder with its inputs given, then it works
  on what it was given.
- AC-2: Given the work-branch scenarios of each side, when they run against the calls to the components, then they give
  the results they gave against the replaced commands, but each difference the owner decided, named with its decision.
- AC-3: Given a work branch of either side, when a commit carrying `config/.env` is pushed, or a push names another
  work branch, then the push is refused.
- AC-4: Given a work branch of either side, when a commit is pushed and the gate and the validations run, then no
  company-terms scan runs and no line about it prints, and `/bug-report` keeps a term of the old list while removing a
  secret.
- AC-5: Given `workspace/rules/security.md`, when read, then one rule says what to check about company names and that
  it is checked by reading, with no script, and `.claude/rules/security.md` refers to it.
- AC-6: Given a publication of the flow on the component, when a fix is published while an earlier way down is
  pending, then it is refused.
- AC-7: Given a search of `workspace/` and `tests/` for the logic a component provides, or for `core-terms`,
  `accept-terms`, `repo-terms`, `terms.sh` and `AIWP_TERMS_FILE`, outside released changelogs, closed requests,
  plans and the replaced commands BR-4 keeps until the owner asks, then nothing is found.

## 7. Out of scope

- How the installer brings `scripts/` into an installation.
- Changing the code of `scripts/`: its own agent does it (BR-1).
- The secret scan: a secret stays a hard rule, with its checks.
- The plan's items 5 (the step closings of the cancelled request) and 6 (the window of the merged branch's deletion,
  code of `scripts/`).

## 11. Steps and effort

### step1: the map of each script to its component, decided with the owner

Why: every change stands on it. Covers: BR-1, BR-2, BR-3.

### step2: the product's work-branch commands on the components

Why: the product first. Covers: BR-1, BR-2, BR-4, BR-8, AC-1, AC-2, AC-3.

### step3: the maintenance's work-branch commands on the same components

Why: the maintenance by its layout only, once the product calls them. Covers: BR-3, BR-4, BR-7, BR-8, AC-2, AC-3.

### step4: the company-terms validation out of both sides, the textual rule in

Why: it lives in the push and the gate the earlier steps switched. Covers: BR-5, BR-6, BR-8, AC-4, AC-5.

### step5: the flow's publications on the component

Why: publication, tags and the hard rules of the flow. Covers: BR-1, BR-2, BR-4, BR-8, AC-6.

### step6: the rest of the inventory and the copies of the maintenance

Why: the rule end to end: the session environment, the flow verdict and the other scripts that infer a location.
Covers: BR-1, BR-2, BR-7, BR-8, AC-1, AC-7.

## Assumed decisions

- Open: the order of the steps. Decided: the plan's, the product first, the terms after the push and the gate are
  switched. Reason: the plan's decisions D-1 and D-10.
- Open: what the textual rule names. Decided: the names the terms list held (company, customer, project). Reason: it
  checks what the script checked, no more.
- Open: the git-ignored lists already on disk (`custom/core-terms.txt`, the accepted list). Decided: left where they
  are, read by nothing. Reason: a person's file is not deleted unasked.
- Open: acceptance criteria. Decided: AC-1 to AC-7, derived from the BRs and the cancelled request's. Reason: the
  plan brings the rule and the decisions.

## Authorizations

- Authorized: removing the company-terms checks of the product gate, of `/bug-report` and of the push of a work clone,
  protections of the product and of the maintenance, with `workspace/rules/rules.md` of the mandatory core changed to
  match. Reason: the owner's decision on the plan `scripts-given-repo-and-path-legacy`, "this terms validation will be
  completely excluded", on both sides.
