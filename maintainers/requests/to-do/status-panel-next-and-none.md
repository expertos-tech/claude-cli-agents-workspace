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
