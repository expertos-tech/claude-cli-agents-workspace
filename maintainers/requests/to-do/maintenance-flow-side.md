# The maintenance runs the flows of the product

**Session:** rq-fluxo-manutencao | rq-side-manutencao

This prompt is a development environment; our only concern is the security of the data.

## 1. Objective

`/caw-request`, `/caw-new-request` and `/caw-merge` run the same flow program as the product's `/request`,
`/new-request` and `/merge` (`components/scripts/execution-flow/`), through a side file of the maintenance beside the
product's (`sides/product.json`), instead of following the product's procedure by hand. A defect of a flow then shows
in the maintenance first, before it reaches an installed workspace.

## 4. Business rules

- BR-1: The program runs on a workspace by its side file alone: what differs between the product and the maintenance
  (where the requests and their index live, the command that opens a clone and its arguments, the session names, the
  record, the probe, the commit rules) is read from the side file, never written in the program for one of them.
- BR-2: The maintenance is one repository that holds its own requests (`maintainers/`) and is the project the requests
  change; the program accepts that layout as it accepts the product's `custom/` and `projects/`.
- BR-3: With the same input, the product's flows give the same steps, results and output as before this request.
- BR-4: `/caw-request` and `/caw-new-request` start their flow when the owner types them, and the hooks of the root
  hold a step not done and refuse what the step does not authorize, as the product's hooks do; the free release stays
  the owner's alone, in a terminal.
- BR-5: `/caw-merge` runs its flow with the maintenance's own rules, those of its layer over the product's merge: the
  Execution block and the move to `dev` written and committed in the clone before phase 1; phase 1 the validations of
  the difference; the two changelogs; several works entering in sequence, with one push of `developer` at the end, the
  one prompt of the task, only on the sha the last phase 1 passed.
- BR-6: The maintenance's skills keep their layers over the product's (`@` line, Mapping, CAW rules), and the
  instructions to follow the procedure by hand go away from them.

## 5. Acceptance criteria

- AC-1: Given the maintenance's side file, when `/caw-request <name>` is typed at the root, then the flow starts and its
  first step is in the session's context, reading `maintainers/` of this repository.
- AC-2: Given the product's side file, when each flow runs the cases of its tests, then every result is the one it was
  before this request.
- AC-3: Given a step of the maintenance's flow not done, when the session ends its turn or runs a command the step does
  not authorize, then a hook of the root refuses it, naming the step.
- AC-4: Given two ready works at `/caw-merge`, when both pass phase 1, then `developer` is pushed once, on the sha the
  last phase 1 passed, and each request's Execution block was committed in its clone before its phase 1.
- AC-5: Given the three skills of the maintenance, when their layers are read, then none says to follow the procedure
  by hand, and `scripts/check.sh` passes its check of the layers.

## 10. Out of scope

- `/caw-promote`, `/caw-bugfix` and the other skills, which have no flow in the product either.
- Rules of the maintenance besides those of BR-5.

## Depends on

- 2026-12-28-execution-flow: the flow program, its side file of the product and its hooks.

## 11. Steps and effort

### step1: the program on a second workspace

Why: the product's program must accept the maintenance's layout before anything uses it. Covers: BR-1, BR-2, BR-3,
AC-2.

### step2: request and new-request of the maintenance on the flow

Why: the side file, the hooks of the root and the two skills, usable on their own. Covers: BR-4, BR-6, AC-1, AC-3,
AC-5.

### step3: the merge of the maintenance on the flow

Why: the merge has the maintenance's own rules and its push. Covers: BR-5, BR-6, AC-4, AC-5.

## Assumed decisions

- Open: the target and the maintenance's own rules. Decided: target both; the rules of BR-5, the ones the layer of
  `/caw-merge` already holds. Reason: the owner left both to the evaluation.
- Open: the model and effort of each step. Decided: `claude-opus-5-5`, `medium` for step1; `high` for step2 and
  step3. Reason: step2 wires hooks, step3 the push of a public repository.
- Open: acceptance criteria. Decided: AC-1 to AC-5, derived from the BRs. Reason: the ideas bring only the subject.
- Open: criticality. Decided: medium, priority medium. Reason: two defects of the flow reached a workspace that the
  maintenance would have met first.
