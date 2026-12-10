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

## Execution — 2026-12-10, merged into developer at the sha of this merge

### Done, by step

1. step1 (258fdf3): the block "the product first, the maintenance by reference", identical, right after the `@` line
   of `.claude/skills/caw-draft-prompt/SKILL.md`, `caw-new-request`, `caw-request` and `.claude/rules/review.md`; the
   temporary wrapper line of `.claude/rules/scripts.md` now points at item 5 of the block; `CLAUDE.md` "Layout" names
   the four layers.
2. step2 (c394cdf): the optional field `target` (`both`, `product`, `maintenance`) of a plan and a request in
   `workspace/scripts/index.py` and `index.schema.json`, written by `add` and `set`, shown by `show`; its test
   `test_target` in `workspace/scripts/tests/test_index.py`; `workspace/scripts/README.md`. Five merges of
   `origin/developer` (072934b, 2bb198a, 6cf39dd, 0cd7f65, 0998d4b) joined it with the fields `subject` and `criticalityInferred`; the help text
   of `set` re-wrapped to 120 columns after the first phase 1 failed on a line too long. The changelog entries were rewritten as the group
   "The product first, the maintenance by reference (minor)" of both changelogs, the form `developer` took meanwhile.
3. step3: the survey of the duplicated scripts (an `architect` subagent, read only), shown to the owner pair by pair in
   plain text. Done here: P4 (4a58887) `workspace/scripts/guard-bash.sh` reads, only when sourced, its check, ask
   text, cache root and usage-log name, and `tests/caw-guard.sh` sources it with no logic of its own; P5 (a5324cc)
   `setup-claude.sh` writes nothing to `CLAUDE_ENV_FILE` while the git facade is missing; P8 (d15deb2)
   `tests/caw-telemetry.py env` prints the product's `otel_env`. The request `scripts-given-repo-and-path`
   (8767d9b, 04ebfe4) holds the rest. Two FIXes of the qa of the merge, tests only: `test_loaded_by_a_wrapper`
   also asserts the usage-log name and the cache root a wrapper gives, and `test_env_is_the_products` proves that
   `caw-telemetry.py env` prints what the product's `otel_env` returns.

### Decisions taken while running

- Pairs, the owner's decisions: P1 (`tests/caw-work.sh` × `aiwp-cmds.sh`) and P2 (`tests/lib/flow.sh` ×
  `aiwp-flow.sh` and `lib/flow-*.sh`): merge both, in the request `scripts-given-repo-and-path`, guided by the owner;
  P3 (the company-terms scan): removed from the maintenance completely, in that request (step2), the product's check
  kept; P4, P5, P8: done here; P6 (the 7 lines of `caw-guard.py` copied from `flow_verdict`): in that request's
  inventory; P7 (the choice of the proofs of a difference): out, a plan of its own.
- The owner's rule, new: a script runs on the repository and the path it is given, never on what it infers from where
  it lives or from a fixed name; it is BR-1 of `scripts-given-repo-and-path`.
- The target of this request: `both`, as the request assumed.

### Deviations

- BR-5 decided only for P4, P5 and P8; the other pairs went to a request of their own by the owner's decision.
- P5 brought only the product into line with the maintenance's behavior (nothing written while the git facade is
  missing); the maintenance keeps its own `cmd_session_env` of `tests/caw-guard.py`, now in the inventory of
  `scripts-given-repo-and-path` (found by the review of the merge).

### Acceptance criteria

- AC-1: proven: the four bodies start with their `@workspace/...` line followed by the block, identical in all four
  (compared by script), and the layer check passes.
- AC-2: proven by `test_target`: `set request:<name> target=both` shows `both` in `show --json`; `target=other` is
  refused with nothing written.
- AC-3: proven for the decided pairs: each pair was shown in text with what each script does, examples, the options
  and a recommendation; the decisions are above.
- AC-4: proven for P4, P5 and P8: `tests/caw-guard.sh` gives the same decisions and ask text as before
  (`bash tests/test-caw-guard.sh`), `caw-telemetry.py env --port 14999` prints the same seven lines
  (`python3 tests/test-caw-telemetry.py`), and `setup-claude.sh` differs only by the owner's decision (P5); for P5
  the maintenance does not call the product's script yet (Deviations).
  The delegation itself: P4 by `test_usage` of `tests/test-caw-guard.sh` (the product script missing) and
  `test_loaded_by_a_wrapper` of `test-guard-bash.sh`; P8 by `test_env_is_the_products` (a stub of the product).

### Checks

- Recorded proofs (execution record of the clone): `bash tests/test-caw-session-index.sh` ok (25),
  `bash tests/test-review-fixtures.sh` ok (55), `bash tests/check.sh --part product --base origin/developer
  --i18n-pending` pass (on d15deb2), `bash tests/test-caw-work.sh` ok (86), `bash tests/test-caw-guard.sh` ok (15),
  `python3 tests/test-caw-telemetry.py` ok (20), `bash tests/test-install.sh` pass (run by the owner in a terminal:
  the session's git facade refuses the tag it makes); `python3 -m unittest ... test_index.py` ok (103) after the last
  merge of `origin/developer`.
- Phase 1: `bash tests/check.sh --merge --base origin/developer --i18n-pending` on the sha this merge judges; the
  proofs it reads or runs are those of its run.

- qa of the merge (`qa`, claude-opus-5-5, high): no BLOCKER or WARNING; its two test-only FIXes applied (7a0d19b).
  Review (`reviewer`, claude-opus-5-5, medium): APPROVED, one FIX applied (the P5 wording above and its entry in the
  inventory of `scripts-given-repo-and-path`).

### Warnings

- none.

### Left

- Nothing of this request. Next: `scripts-given-repo-and-path`.
