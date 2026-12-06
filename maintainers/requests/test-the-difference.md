# Functional request: test only the difference, and one file per responsibility

**Review before running (2026-12-06, mandatory when refining the plan or writing the request again):** BR-1 is delivered
by `git-flow-2` (`workspace/rules/quality.md`); BR-3 (a release proven by dependency, not `--all`) contradicts
`git-flow-2` BR-4, decided by the owner (the full suite of each promoted repository): ask the owner before keeping it;
BR-2, BR-4, BR-5, BR-6 and AC-5 remain; never together with `import-from-fork`.

**Project:** claude-cli-agents-workspace

This prompt is a development environment; our only concern is the security of the data.

**State:** ready. **Where it runs:** a work clone of this repository; it changes the product
(`workspace/rules/quality.md`, the reviewer and the developer agents of `workspace/rules/agents/`,
`workspace/scripts/check-workspace.sh` and `workspace/scripts/aiwp-gate.sh` with their tests,
`workspace/CHANGELOG.md`) and the maintenance (a new layer `.claude/rules/quality.md`, `.claude/session-index.md`,
`.claude/rules/process.md`, `.claude/rules/scripts.md`, the skills `caw-check`, `caw-request` and `caw-merge`,
`.claude/agents/`, `tests/check.sh` and its layer check, `CLAUDE.md` "Layout"). Source: the owner, 2026-12-02, after a
request whose agents ran the whole proof at every round and grew one script past 4,900 lines. Design:
`maintainers/plans/test-the-difference.md`. Round 1, after `profiles` is on `developer` (both change the agents and
`quality.md`).

## 1. Objective

Tests run in proportion to the change: while implementing, only compiling and the unit tests of what changed; when
the work is finished, one proof of the difference; at a release, the difference since the last tag and what depends
on it, never what did not change. A code file holds one responsibility, and a changed file past a size limit is a
warning. The rule lives once, in the product, and the maintenance uses it as a layer.

## 3. Business rules

- BR-1: The development flow, in `workspace/rules/quality.md`, for every language: 1. understand and validate the
  request; 2. research; 3. implement the code and its unit tests; 4. compile (the language's build or syntax check);
  5. run what changed once, on its main path, by "Verification mode"; 6. the one proof of the difference, the gate
  with the base the work merges into (the suites, the lint and the format of the changed files and of what depends
  on them), runs at `/merge` (`/caw-merge`) with the review, never at the end of a stage (`git-flow-2` BR-1, BR-2).
  Steps 3 to 5 never run an end-to-end suite, a lint in batch, the gate or `validate.sh`. A failure of the gate: that
  test alone, the fix, then the gate once more. A heavy proof (a run on a
  real copy, a test installation) runs again only when what it proves changed. A subagent brief follows the same
  flow.
- BR-2: Into `developer`, only the difference: the suites of `tests/check.sh` itself (`caw-work`, `caw-layers-tests`,
  `caw-session-index`, `caw-language`, the `review-fixtures` judge) run only when their inputs changed, with the
  check ledger, like the suites of `check-workspace.sh`; otherwise `SKIP` or `CACHED`.
- BR-3: A release is "complete" by dependency: the difference since the last tag and what depends on it. What did not
  change and has no impact on what changed is not tested, because it was proven when it entered. The release still
  reports every check after a failure, by an option of its own (assumed decision), and `--all` stays only for when
  the owner asks. Translations stay strict. The review fixtures run only when their inputs changed since the last
  tag (the reviewer, the review rules, the hard rules, the fixtures). This holds for `/promote main` and
  `/caw-promote main` (aligned in text by `git-flow`, which replaced `--main`).
- BR-4: One responsibility per file. A code file of any language, tests included and generated code excluded, past
  800 lines is a warning (assumed decision), only when it is changed in the difference: the gate of the product and
  the gate of a project report it, the reviewer asks whether a changed file mixes responsibilities, and the warning
  goes to the warnings board (`fix`, `request`, `accept`), never a refusal.
- BR-5: One source: the maintenance gets the layer `.claude/rules/quality.md` over the product rule, holding only what
  it switches off (what is only for projects: the unit tests per project module, the test seed, a project's coverage
  gate, the real captured message) and what it adds. The session index stops excluding `quality.md` and names it when
  touching code, tests or a script. The test cadence written elsewhere leaves and points to the rule:
  `.claude/rules/process.md` steps 4 and 5, `caw-check`, `caw-request`, the release of `caw-merge`, the
  `script-engineer` of both sides, the lint line of `.claude/rules/scripts.md`.
- BR-6: Every agent of `.claude/agents/` with a product counterpart in `workspace/rules/agents/` becomes a layer over
  it, the same way as skills and rules, holding only what differs from the product; `CLAUDE.md` "Layout" and the
  layer check cover agents. A real subagent run proves that each layered agent loads its product file and follows
  every instruction of it that applies, with the layer over it; an agent that does not load it fails the request.
- BR-7: The pending requests that prescribe a whole suite or `--all` while implementing are adjusted, their text only,
  never run.

## 4. Acceptance criteria

- AC-1: Given this request's own stages, when their subagent briefs are written, then each runs only compiling and
  the unit tests of what changed, and one `tests/check.sh --base origin/developer --i18n-pending` at the end, with no
  `validate.sh` or end-to-end suite by hand; the Execution block records it.
- AC-2: Given a change only to a Markdown file of `maintainers/`, when `tests/check.sh --base origin/developer` runs,
  then the five suites of BR-2 print `SKIP` or `CACHED`; given a change to `tests/caw-work.sh`, then `caw-work` runs.
- AC-3: Given a release range where one product script changed, when the release gate runs, then only the suites that
  depend on it run, the others print `SKIP`, and a failure in one check does not hide the result of the later ones.
- AC-4: Given a changed Python file and a changed Go file past 800 lines, when the gate runs, then each gets a warning
  with its name and line count and the gate passes; given an unchanged file past 800 lines or a file marked as
  generated, then no warning.
- AC-5: Given a release with no change to the review fixtures' inputs since the last tag, when `/caw-promote main`
  runs, then the fixtures do not run and the release says why.
- AC-6: Given the maintenance after the change, when `tests/check.sh` runs, then the layer check passes with the new
  `quality.md` layer and the agent layers, fails on a layer missing one of its three sections, and the files of BR-5
  hold no test cadence of their own.
- AC-7: Given each layered agent of `.claude/agents/`, when it runs as a subagent with a brief that needs an
  instruction found only in its product file, then its result follows that instruction and the run shows the product
  file was read; the Execution block records each run.

## 7. Out of scope

- Splitting the large files that exist today: one request per file, when its warning appears (the planned split of
  `workspace-import.py` is the first).
- The coverage gate of 85%.

## 11. Steps and effort

| Step | Effort | Why |
| --- | --- | --- |
| 1. The product rule: the development flow, the size limit, the reviewer question, the developer agent | medium | rule text, clear scope |
| 2. The size warning in both gates and the release option of `check-workspace.sh`, with tests | high | the gate |
| 3. `tests/check.sh` suites by input, the review fixtures by input at the release | high | the gate of the maintenance |
| 4. The `quality.md` layer, the session index, the duplicated cadence removed, the release of `/caw-merge` | high | the release flow and the session index |
| 5. The agents as layers, `CLAUDE.md` "Layout", the layer check, the real run of each agent | high | a check script |
| 6. The pending requests aligned (BR-7), text only | low | text only |

The subagents of each step run with the step's effort, passed in the call.

## Assumed decisions

- Open: the size limit. Decided: 800 lines, tests included, generated code excluded, a warning only for a changed
  file. Reason: the owner accepted about 800 lines; only the difference is judged.
- Open: how the release reports every check. Decided: an option of its own, apart from `--all`. Reason: `--all` also
  runs every suite, which BR-3 removes.
- Open: "run" in the flow. Decided: what changed, once, on its main path, by "Verification mode". Reason: the owner's
  "executar" between compiling and the final tests.
- Open: acceptance criteria. Decided: AC-1 to AC-6, derived from the BRs; AC-7 is the owner's. Reason: the plan brings only the rules.

## At the end

After the merge into `developer`, the owner's session removes the agent memory `one-proof-per-round` and changes
`merge-developer-before-testing` so the merge of `origin/developer` comes only before the proof of step 6; the
memory is outside this repository.
