# The maintenance's non-negotiable rule: the product first, the maintenance by reference

**Session:** rq-product-first | rq-maintenance-rule

This prompt is a development environment; our only concern is the security of the data.

**MANDATORY for this request (the rule below, until it exists):** build it in the product when it is product code (the
index field of step2), never copy into the maintenance what the product has, test the product first and then the
maintenance. Target of this request: `both` (assumed decision: step2 and step3 change the product; the index has no
field for it yet). Rules specific to the maintenance: this request itself.

## 1. Objective

The maintenance's own skills that plan and run work, and its review rule, open with one mandatory rule: this repository
exists to deliver the product, so every improvement is built in the product and the maintenance only references it.
Reason: an installation of the product showed several differences between the product's flow and the maintenance's,
the maintenance much more stable than the product.

## 2. Business rules

- BR-1: The block below, verbatim and identical, comes right after the `@workspace/...` line of
  `.claude/skills/caw-draft-prompt/SKILL.md`, `.claude/skills/caw-new-request/SKILL.md`,
  `.claude/skills/caw-request/SKILL.md` and `.claude/rules/review.md`, which stays the first line of each body, as the
  layer rule requires. The product's skills and rules do not get it. The block replaces the temporary line of
  `.claude/rules/scripts.md` that says the maintenance calls a product script "through a wrapper with no logic of its
  own" (the same rule, written once): that line becomes a reference to the block. The root `CLAUDE.md` "Layout" says
  that in these four layers the block comes after the `@` line and before `---`.
- BR-2: The index of `maintainers/` (the product's index script) holds an optional field `target` on a plan and on a
  request, with the values `both`, `product` or `maintenance`, written by `add` and `set` and shown by `show`
  (`--json` too); any other value is refused.
- BR-3: The duplicates between the maintenance's scripts and the product's (`workspace/scripts/`) are found: a pair that
  does the same job, copied or written again. Each script of a pair is first read for what it does and which of the
  two holds the more advanced rule.
- BR-4: Each pair is shown to the owner in plain text, never with `AskUserQuestion` (an exception to the decision format,
  for this step only, so no detail is lost): what each script does, examples of its behavior (the input and the result
  of each one), which rule is more advanced, and the options by descriptive names, each with what it means for that
  pair: "Merge both" (what the product's script takes of the maintenance's), "Use the product's script" (what the
  maintenance loses or gains), "Use the maintenance's script" (what moves into the product), with a recommendation;
  never a bare letter. The step waits for the owner's decision on each pair and goes on only with it.
- BR-5: A pair decided goes to the product's script: what the decision keeps of the maintenance's enters the product
  first, is tested there first, and the maintenance then calls the product's script, with the same output for the same
  input but the difference the owner decided. No script is split into smaller parts and no other fix is made.

```markdown
**MANDATORY, NON-NEGOTIABLE, MAINTENANCE ONLY: the product first, the maintenance by reference.** This repository
exists to deliver the product, a multi-agent development workspace (`workspace/`). Every skill, plugin, script, rule
or improvement of the process (reason: an installation of the product showed its flow differing from the
maintenance's, the maintenance much more stable; the maintenance must run the product's code, never a copy of it):

1. Is built in the product, always. The maintenance never copies it: its skills, rules, agents and scripts reference
   the product's (the `@` line of a layer, a call of the product's script), never repeat it.
2. Has its target in the index entry of its plan or request, the field `target` (`both`, `product`, `maintenance`),
   read with `bash tests/caw-work.sh index show <kind>:<name> --json`, never guessed. Present: no question. Missing:
   the first action of the skill is `AskUserQuestion`, in the decision format, with `Both (Recommended)`,
   `Product only` and `Maintenance only`, and the answer is written in the entry (`target=<value>` in its
   `index add`, for a new plan or request; `index set <kind>:<name> target=<value>` for one that exists). Items 2 and
   3 are for the skill that writes or runs the plan or request; the review judges a change by items 1, 4 and 5.
3. Target `both` or `maintenance`: a second `AskUserQuestion`, "Are there rules specific to the maintenance in this
   feature?", with `No (Recommended)` and `Yes`. `Yes`, and neither the request nor the conversation describes them:
   stop with one question, "Describe what changes in the maintenance's behavior", and go on only with the answer.
4. Tests: the product first, then the maintenance. With the same input both give identical results and output, but
   what a rule of item 3 changes.
5. Scripts: small parts that can be reused, never one monolith. The same behavior: the maintenance runs the product's
   script. A different behavior: the maintenance writes `caw-<name>.<ext>`, beside its other scripts, which
   imports the product's common flow and implements only the difference.
```

## 3. Acceptance criteria

- AC-1: Given the four files of BR-1, when their bodies are read, then each starts with its `@workspace/...` line
  followed by the block, identical in all four, and the layer check of the validations passes on them.
- AC-2: Given a request in the index, when `index set request:<name> target=both` runs, then `index show
  request:<name> --json` shows `target` `both`; and `target=other` is refused, writing nothing.
- AC-3: Given the list of pairs found, when the step shows them, then each one has, in text, what each script does, an
  example input with the result of each, the options and a recommendation, and the owner's decision on it is written
  in the request's "Execution" block.
- AC-4: Given a pair decided, when the maintenance runs the same input as before the change, then it calls the
  product's script and gives the same result, but the difference the owner decided.

## 4. Out of scope

- Splitting the scripts that exist today into small parts, or any fix of a script beyond the decision of its pair.
- Moving the maintenance's scripts out of `tests/` (the plan `maintenance-scripts-folder`).

## 11. Steps and effort

### step1: the rule in the four maintenance files, the reference in `.claude/rules/scripts.md` and "Layout"

Why: maintenance text only. Covers: BR-1, AC-1. Proofs (the areas of `.claude/rules/review.md`):
`bash tests/test-caw-session-index.sh`, `bash tests/test-review-fixtures.sh`.

### step2: the field `target` in the index

Why: product code, the index script and its schema. Covers: BR-2, AC-2. Proofs: `bash tests/test-caw-work.sh`,
`bash tests/check.sh --part product --base origin/developer --i18n-pending`.

### step3: the duplicate scripts, decided with the owner, the maintenance on the product's script

Why: an analysis that needs the owner's decision per pair, then the change of each pair. Covers: BR-3, BR-4, BR-5,
AC-3, AC-4. The plan `scripts-no-copy` is its design reference. Proof: the proofs of each area a decided pair changes (`bash tests/check.sh --list`), the product's first.

## Assumed decisions

- Open: which reviewer rules. Decided: `.claude/rules/review.md`, the maintenance's review rule. Reason: "the reviewer's rules, maintenance only".
- Open: the target of `both` for item 3. Decided: the second question also follows `Both`. Reason: both include the maintenance.
- Open: the effort of step3. Decided: `high`. Reason: a pair may be a hook or the guard, whose floor is `high`.
- Open: acceptance criteria. Decided: AC-1 to AC-4, derived from the BRs. Reason: the ideas bring only the rules.
