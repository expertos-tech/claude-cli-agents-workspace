# Functional request: maintainer layer conflicts and duplicates

**Session:** rq-layer-conflicts | rq-layer-duplicates

This prompt is a development environment; our only concern is the security of the data.

Built from the plan `maintainer-layer-conflicts` (`maintainers/plans/`).

## 1. Objective

The maintenance holds only its difference over the product: each layer points to its product file and keeps "Ignore
from the product ...", "Mapping" and "CAW rules" (`CLAUDE.md` "Layout"). Find and remove what breaks this: pieces of
the maintenance that cancel or conflict with each other, and product rules copied into the maintenance without the
reference.

## 3. Business rules

- BR-1: The scope is the root `CLAUDE.md`, all of `.claude/` (rules, skills, agents, `session-index.md`, the boxes) and
  the maintenance scripts of `tests/` (`caw-*`, `check.sh`, `lib/`, `facade/`, `flow-lab.sh`), compared with
  `workspace/`; test suites (`test-*`) and fixtures are out (assumed decision). Maintenance rules with no product
  counterpart (`process.md`, `product.md`) count for conflicts.
- BR-2: A conflict is two pieces of the maintenance, or a layer and its product file, that order different things for
  the same case, or one that cancels another. A duplicate is a product rule restated in the maintenance, in the same
  or other words, instead of referenced.
- BR-3: The analysis is complete and detailed. Each finding names both places (file and section), quotes the lines
  and says whether it is a conflict or a duplicate. The findings are recorded in this request, in a section
  "Findings" (assumed decision).
- BR-4: A subagent with no context of the analysis, effort `medium`, revalidates each finding from the files. Only
  confirmed findings are fixed. One it does not confirm is dropped, with its reason recorded (assumed decision).
- BR-5: A duplicate becomes the reference to the product plus the difference only. A conflict leaves one rule, the one
  the product and the rest of the maintenance follow. A conflict whose intent neither reading can decide is the one
  warning of this request, asked to the owner (assumed decision).
- BR-6: Nothing in the product changes for a duplicate: the maintenance follows the product. The scripts duplicated
  between `tests/` and `workspace/scripts/` are out: request `product-first-maintenance-rule` decides each pair with
  the owner.

## 4. Acceptance criteria

- AC-1: Given the section "Findings", when read, then each finding has both places, the quoted lines, its kind and its
  revalidation result (confirmed, or dropped with the reason).
- AC-2: Given each confirmed duplicate, when its layer is read after the fix, then it holds the reference and only
  the difference, with no restated product text.
- AC-3: Given each confirmed conflict, when the two places are read after the fix, then they order the same thing.
- AC-4: Given the layers, when the validations of `/caw-merge` run, then the check of the layers passes.

## 7. Out of scope

- What a warning is and the warnings board (request `real-warnings-only`).
- The size budget of what every session loads (request `rules-size-budget`).
- New checks that find duplicates on their own.
- The pairs of scripts that do the same job in `tests/` and `workspace/scripts/` (request
  `product-first-maintenance-rule`, BR-3 to BR-5).

## Assumed decisions

- Open: report only or fix. Decided: analysis, revalidation and fix of what is confirmed. Reason: the plan asks that
  the maintenance keep only the difference.
- Open: the scope. Decided: BR-1. Reason: the plan names rules, components, skills and scripts of the maintenance.
- Open: where the findings live. Decided: this request, "Findings". Reason: step2 and step3 work from them.
- Open: a finding the revalidation does not confirm, and an undecidable conflict. Decided: BR-4 and BR-5. Reason: a fix
  stands on two readings; only what cannot be resolved goes to the owner.
- Open: model and effort. Decided: `claude-opus-5-5`, `medium` for step1 (the plan's `medium` for the revalidation),
  `high` for step2 and step3 (the maintenance rule for security and hooks: step2 may change
  `.claude/rules/security.md`). Reason: no proposal beyond the rules.
- Open: order. Decided: after `product-urgent-fixes`, `real-warnings-only` and `product-first-maintenance-rule`
  (suggested), never together with them. Reason: they change the same rules, skills and `CLAUDE.md` "Layout".
- Open: acceptance criteria. Decided: AC-1 to AC-4, derived from the BRs. Reason: the plan brings only the rules.

## 11. Steps and effort

### step1: analysis and revalidation

Why: the fixes stand on confirmed findings. Covers: BR-1 to BR-4, AC-1. Proofs: none (it changes only this request).

### step2: fix rules, skills, agents and CLAUDE.md

Why: paths with no proof, judged by the validations and the review of the merge. Covers: BR-5, BR-6, AC-2 to AC-4.
Proofs: `bash tests/test-caw-session-index.sh` when it changes `.claude/rules/*.md` or `.claude/session-index.md`;
`bash tests/test-review-fixtures.sh` when it changes `.claude/rules/security.md`, `.claude/rules/review.md` or
`.claude/agents/reviewer.md`.

### step3: fix the maintenance scripts

Why: scripts and hooks have proofs of their own; only conflicts and duplicates inside the maintenance or with a
product rule, never a pair of scripts of BR-6. Covers: BR-5, BR-6, AC-3. Proofs: those of each area it changes, as
`bash tests/check.sh --list` prints them (for example `bash tests/test-caw-work.sh`, `bash tests/test-caw-guard.sh`,
`bash tests/test-caw-layers.sh`, the flow rehearsal for the git flow); none when nothing is confirmed there.
