# The pending panel names the same next request as index next, and its empty lines agree with their section

**Session:** rq-panel-next | rq-panel-none

This prompt is a development environment; our only concern is the security of the data.

**What:** the pending panel's **Next to run** offers the request `index next` prints, across every group, and
`index next` takes the panel's order: round, then criticality (assumed decision), priority, dependency, created, name.
The panel's lines that use the "none" label (With you, Dead sessions, the header's remote) use the word that agrees
with their section in Portuguese and Spanish (`nenhuma sessão`, `ninguna sesión`); English keeps `none`.

**Done when:** on the same index, Next to run and `index next` name the same request, and a test fails if they
differ; each of those empty lines agrees with its section in Portuguese and Spanish, with a test each;
`workspace/rules/index.md` and the "Status" of the skill `new-request` describe the one order.

**Out of scope:** the order of the blocked table, the views `--doing`, `--done` and `--archive`, the eligibility.

**Depends on:** status-panel: the panel, its order and its labels this fixes.

**Effort:** medium

Proofs: `bash tests/check.sh --part product --base origin/developer --i18n-pending` (product scripts) and
`bash tests/test-caw-work.sh` (`workspace/scripts/index.py`).

## Execution

**Adjustment** (developer, claude-opus-5-5, medium; no steps in the index): done.

- Commits: `966bfdd` fix(scripts): the pending panel's Next to run is the request of index next, and its empty lines
  agree with their section; `5b10659`, `98c6e0b` merges of `origin/developer` (the start of `session-numbering`, then
  `changelog-version-groups`; no conflict); `4b6e5ee` the changelogs, the original entry of the panel in the group
  `Requests index` adjusted; `95abec3` fix(scripts): test_order_group judges the one order of next, its requests
  with their kind (the fix the qa of the merge named).
- Decisions taken while running: one order function (`order_group`, the dependency order on the panel's key) serves
  `index next`, the panel's Requests table and Next to run; `index next` keeps its output, one line per group in
  group-name order, and Next to run offers, of the firsts it prints for every group, the first in that order (the
  global first of every eligible request could be one `index next` does not print, when a request of higher order in
  its group waits for one of another group); the `none` of With you is `nenhuma decisão` / `ninguna decisión` (the
  section lists decisions waiting for the owner), the header's remote keeps `nenhum` / `ninguno` under a key of its
  own, and the clones of `--doing` are out of scope.
- Deviations: none.
- Acceptance criteria: Next to run and `index next` name the same request, proven by
  `test_next_to_run_is_the_request_of_index_next` (five cases: criticality across groups, round before criticality,
  criticality before priority, dependency, one group as the maintenance) and the order of `index next` by
  `test_next_one_order`, each failing on the `index.py` of `origin/developer` (8 failures); the empty lines in
  Portuguese and Spanish, by `test_empty_lines_agree_with_their_section` and the Portuguese and Spanish header of
  `test_the_index_line_reads_git_with_no_fetch`; `workspace/rules/index.md` and the "Status" of the skill
  `new-request` describe the one order (also the scripts README and `--help`).
- Checks: `python3 -m unittest discover -s workspace/scripts/tests -p test_index.py` OK (133 tests);
  `bash workspace/scripts/validate.sh --only python` PASS and `--only markdown` PASS on the changed files;
  `bash tests/test-caw-work.sh` PASS (86 tests) at `5b10659`; `bash tests/check.sh --part product --base
  origin/developer --i18n-pending` PASS at `5b10659` and again at `95abec3` (after the fix of the qa), all recorded.
  The merge's phase 1 (`bash tests/check.sh --merge --base origin/developer --i18n-pending`) passed at `7ae1311` and
  runs again after this block, reading the record; its last result is in the merge summary.
- The merge: the qa of the merge (claude-opus-5-5, high) traced AC-1 to AC-3, found no BLOCKER and no WARNING and named
  one fix, applied in `95abec3` (`test_order_group` gave its requests no `kind`, so it asserted the old order); the
  review of `90626793eb8d..95abec3` (claude-opus-5-5, medium): APPROVED, no BLOCKER, WARNING or FIX.
- Warnings: none (the stage and the merge closed with none).
- Left: nothing.
