# Functional request: /new-request proposes splitting a request into chained parts

**Review before running (2026-12-06, mandatory when refining the plan or writing the request again):** the start check
(BR-5, AC-4) is delivered by `index-json` (`index.py eligible`, called by `start`, `open --request` and `/request`), and
the migration chains `-part-N` as required: shrink it to the proposal and choice in the two skills, writing the parts
with `index set ... after`, and the coverage check of AC-5.

**Project:** claude-cli-agents-workspace

**State:** ready. Size: feature. Source: the owner, 2026-12-05, with the warnings board of `git-flow`. Depends on:
`index-json` (required: its plan, `maintainers/plans/index-json.md` on the branch `docs/index-json-plan`, already
defines the parts `<name>-part-N` (D-5) and the `required` dependencies between them, recorded by its script; this
request builds on that and creates no parallel mechanism).

## 1. Objective

When a request is too large or mixes independent deliveries, `/new-request` (and `/caw-new-request`) proposes splitting
it into independent parts that run in a mandatory sequence, and the human decides. The parts keep the whole of the
original request, with nothing lost or duplicated.

## 3. Business rules

- BR-1: When the skill finds that a split is appropriate, it shows the human two options: (1) Split: the proposed
  parts, the responsibility of each and the mandatory order; (2) Single file: the whole content in one request.
- BR-2: The decision belongs to the human only. With "Single file", the skill writes one request and does not insist
  on the split, in that request or later.
- BR-3: An approved split names the parts `<name>-part-1`, `<name>-part-2` and so on.
- BR-4: The parts depend on each other in order, as `required` dependencies of `index-json`: part N+1 requires part N.
  No other dependency mechanism is created.
- BR-5: Before it starts, each part checks deterministically that the previous part is done and integrated
  (`required` satisfied, as `index-json` defines it); otherwise it refuses to start and names the part that is missing.
- BR-6: Each part has its own business rules and acceptance criteria.
- BR-7: The parts together hold every business rule, acceptance criterion and out-of-scope item of the original
  request exactly once: none lost, none duplicated.

## 4. Acceptance criteria

- AC-1: Given a request the skill judges too large, when it is written, then the human sees both options with the
  parts, their responsibilities and their order, and nothing is written until the human chooses.
- AC-2: Given the human chooses "Single file", then one request is written and the split is not offered again for it.
- AC-3: Given the human chooses "Split", then the files `<name>-part-1.md`... exist, each with its own BR and AC, and
  each part after the first records the previous one as `required` through the mechanism of `index-json`.
- AC-4: Given `/request <name>-part-2` (or `/caw-request`) while part 1 is not integrated, then it refuses to start,
  naming part 1, and nothing moves.
- AC-5: Given the original request and its parts, then a comparison shows every BR, AC and out-of-scope item of the
  original in exactly one part.

## 7. Out of scope

- Anything `index-json` already does (the index, the `required` and `suggested` orders, the check at the start): this
  request uses it.
- The delivery of `git-flow` (the owner: not implemented there).

## 11. Steps and effort

| Step | Profile | Effort | Why |
| --- | --- | --- | --- |
| The proposal and the human's choice in `/new-request` and `/caw-new-request` | developer | medium | skill text |
| The parts written with their `required` dependencies through `index-json`; the start check | developer, qa to prove | high | a check that refuses a start |
