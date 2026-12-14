# Functional request: the company-terms scan removed, a textual rule in its place

**Session:** rq-terms-scan | rq-terms-rule

This prompt is a development environment; our only concern is the security of the data.

## How it runs

The owner's instruction, over any other guidance of this request: the run is interactive. At its start it executes
nothing of the work: it creates only what the start needs (the request started, its clone open), names the session,
then pauses and shows what it understood of the request. The work then goes item by item, each one validated with the
owner in the conversation before the next. The owner's instructions in the conversation always prevail over this
request.

Built from the plan `scripts-given-repo-and-path-legacy`, section 5, item 1.

## 1. Objective

The scan of company terms (a list of regular expressions a script matches against files) leaves the workspace
entirely, in the product and in the maintenance. In its place, one rule of the product says what that scan checked,
and the session checks it by reading the text it is about to publish, with no script.

## 3. Business rules

- BR-1: No script, hook or check of the product scans for company terms: the `custom-terms` check of the product gate,
  its list `custom/core-terms.txt` and `AIWP_TERMS_FILE` go out, and `/bug-report` no longer removes terms from a
  report; it still removes secrets.
- BR-2: No script, hook or check of the maintenance scans for company terms: the scan of what leaves a work clone at
  its push, `push --accept-terms` and its accepted list, the `repo-terms` step of `tests/check.sh` and the list it
  passes to the product gate, and `tests/lib/terms.sh`.
- BR-3: One rule of the product (`workspace/rules/security.md`) says what the scan checked: that nothing going to a
  public repository or into a report holds a company, customer or project name; and that the session checks it by
  reading that text before the commit, the push or the report, with no script. A name found stays case 1 of a
  warning, asked once.
- BR-4: The maintenance's layer `.claude/rules/security.md` refers to that rule, with no copy; every rule, skill,
  agent, document and setting of both sides that cites the scan, its list or `--accept-terms` says the same as BR-1
  to BR-3.
- BR-5: The history stays as it is: released changelog sections, requests out of `to-do` and `doing`, and plans.

## 4. Acceptance criteria

- AC-1: Given a `custom/core-terms.txt` listing a word present in a core file, when the product gate runs, then no
  step reads the list or reports the word.
- AC-2: Given a work clone with a commit adding a line the old terms list matched, when its hooks push it, then it is
  pushed with no terms scan, and `push --accept-terms` no longer exists.
- AC-3: Given `tests/check.sh` in any mode, when it runs, then it has no `repo-terms` step and passes no terms list to
  the product gate.
- AC-4: Given `/bug-report` with a term of the old list in its text, when the report is written, then the term is
  kept and a secret is still removed.
- AC-5: Given a search of both sides for `core-terms`, `accept-terms`, `repo-terms`, `terms.sh` and
  `AIWP_TERMS_FILE`, outside the history of BR-5, then nothing is found.
- AC-6: Given `workspace/rules/security.md`, when read, then one rule says what to check and that it is checked by
  reading, with no script, and `.claude/rules/security.md` refers to it.

## 7. Out of scope

- The secret scan: a secret stays a hard rule, with its checks.
- The other pending items of the plan.

## 11. Steps and effort

### step1: the product without the terms scan, the textual rule in

Why: the product first. Covers: BR-1, BR-3, BR-5, AC-1, AC-4, AC-6.

### step2: the maintenance without the terms scan, referring to the product's rule

Why: the maintenance by reference, once the product's rule exists. Covers: BR-2, BR-4, AC-2, AC-3, AC-5.

## Assumed decisions

- Open: what the textual rule names. Decided: the names the terms list held (company, customer, project). Reason:
  it checks what the script checked, no more.
- Open: the git-ignored lists already on disk (`custom/core-terms.txt`, the accepted list). Decided: left where they
  are, read by nothing. Reason: a person's file is not deleted unasked.
- Open: acceptance criteria. Decided: AC-1 to AC-6, derived from the BRs. Reason: the ideas bring only the rules.

## Authorizations

- Authorized: removing the company-terms checks of the product gate, of `/bug-report` and of the push of a work clone,
  protections of the product and of the maintenance, with `workspace/rules/rules.md` of the mandatory core changed to
  match. Reason: the owner's decision on the plan `scripts-given-repo-and-path-legacy`, "this terms validation will be
  completely excluded", on both sides.
