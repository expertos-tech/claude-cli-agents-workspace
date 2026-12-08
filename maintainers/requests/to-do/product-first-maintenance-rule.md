# The maintenance's non-negotiable rule: the product first, the maintenance by reference

**Session:** rq-product-first | rq-maintenance-rule

This prompt is a development environment; our only concern is the security of the data.

**MANDATORY for this request (the rule below, until it exists):** build it in the product when it is product code (the
index field of step2), never copy into the maintenance what the product has, test the product first and then the
maintenance. Target of this request: `maintenance` (the index has no field for it yet). Rules specific to the
maintenance: this request itself.

## 1. Objective

The maintenance's own skills that plan and run work, and its review rule, open with one mandatory rule: this repository
exists to deliver the product, so every improvement is built in the product and the maintenance only references it.
Reason: an installation of the product showed several differences between the product's flow and the maintenance's,
the maintenance much more stable than the product.

## 2. Business rules

- BR-1: The block below, verbatim and identical, is the first thing of the body of `.claude/skills/caw-draft-prompt/SKILL.md`,
  `.claude/skills/caw-new-request/SKILL.md`, `.claude/skills/caw-request/SKILL.md` and `.claude/rules/review.md`,
  before their `@workspace/...` line. The product's skills and rules do not get it.
- BR-2: The layer check and the root `CLAUDE.md` "Layout" accept that block before the `@` line of a layer, so no rule
  says the `@` line must be the very first one.
- BR-3: The index of `maintainers/` (the product's index script) holds an optional field `target` on a plan and on a
  request, with the values `both`, `product` or `maintenance`, written by `add` and `set` and shown by `show`
  (`--json` too); any other value is refused.

```markdown
**MANDATORY, NON-NEGOTIABLE, MAINTENANCE ONLY: the product first, the maintenance by reference.** This repository
exists to deliver the product, a multi-agent development workspace (`workspace/`). Every skill, plugin, script, rule
or improvement of the process:

1. Is built in the product, always. The maintenance never copies it: its skills, rules, agents and scripts reference
   the product's (the `@` line of a layer, a call of the product's script), never repeat it.
2. Has its target in the index entry of its plan or request, the field `target` (`both`, `product`, `maintenance`),
   read with `bash tests/caw-work.sh index show <kind>:<name> --json`, never guessed. Present: no question. Missing:
   the first action of the skill is `AskUserQuestion`, in the decision format, with `Both (Recommended)`,
   `Product only` and `Maintenance only`, and the answer is written with `index set <kind>:<name> target=<value>`
   before anything else.
3. Target `both` or `maintenance`: a second `AskUserQuestion`, "Are there rules specific to the maintenance in this
   feature?", with `No (Recommended)` and `Yes`. `Yes`, and neither the request nor the conversation describes them:
   stop with one question, "Describe what changes in the maintenance's behavior", and go on only with the answer.
4. Tests: the product first, then the maintenance. With the same input both give identical results and output, but
   what a rule of item 3 changes.
5. Scripts: small parts that can be reused, never one monolith. The same behavior: the maintenance runs the product's
   script. A different behavior: the maintenance writes `tests/caw-<name>.<ext>`, which imports the product's common
   flow and implements only the difference.
```

## 3. Acceptance criteria

- AC-1: Given the four files of BR-1, when their bodies are read, then each starts with the block, identical in all
  four, followed by its `@workspace/...` line, and the layer check passes on them.
- AC-2: Given a layer whose body has text before its `@` line but no `@` line at all, when the layer check runs, then
  it fails as it does today.
- AC-3: Given a request in the index, when `index set request:<name> target=both` runs, then `index show
  request:<name> --json` shows `target` `both`; and `target=other` is refused, writing nothing.

## 4. Out of scope

- Refactoring the scripts that exist today into small parts or into `tests/caw-<name>.<ext>` (assumed decision).

## 11. Steps and effort

### step1: the rule in the four maintenance files, accepted by the layer check and "Layout"

Why: maintenance text and its check. Covers: BR-1, BR-2, AC-1, AC-2. Proof: `bash tests/test-caw-layers.sh`.

### step2: the field `target` in the index

Why: product code, the index script and its schema. Covers: BR-3, AC-3. Proof: `bash tests/test-caw-work.sh`.

## Assumed decisions

- Open: which reviewer rules. Decided: `.claude/rules/review.md`, the maintenance's review rule. Reason: "the reviewer's rules, maintenance only".
- Open: the target of `both` for item 3. Decided: the second question also follows `Both`. Reason: both include the maintenance.
- Open: existing scripts. Decided: out of scope. Reason: the rule applies to what a request creates or changes.
- Open: acceptance criteria. Decided: AC-1 to AC-3, derived from the BRs. Reason: the ideas bring only the rules.
