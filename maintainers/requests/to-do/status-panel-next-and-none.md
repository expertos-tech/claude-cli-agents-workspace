# The pending panel names the same next request as index next, and its empty lines agree with their section

**Session:** rq-panel-next | rq-panel-none

This prompt is a development environment; our only concern is the security of the data.

**What:** two fixes of the pending panel of `/new-request --status` (`index status`, delivered by `status-panel`),
seen by the owner on the panel a subagent with no context printed on 2026-12-09.

1. **Next to run and `index next` give the same request.** Today the panel offered `/caw-request merge-queue` (the
   first free request of the first subject group) while `bash tests/caw-work.sh index next` gave
   `maintenance-speed-part-2` (round 0). There is one order of the free requests, used by `next`, by the **Requests**
   table of the panel and by its **Next to run**: round ascending (none last), then criticality (high, medium, low,
   none; an inferred one counts as its level), then priority (none counts as medium), never before a request it
   depends on (`after`), then `created`, then name. **Next to run** offers the first request `index next` gives across
   every group, whatever subject group it sits in, so the closing boards, `/merge` and the panel always name the same
   one. The order inside each table is unchanged.
2. **An empty block reads right in every language.** "Dead sessions" with none printed `- nenhum` in Portuguese
   (`- ninguno` in Spanish), a word that does not agree with "sessões". Each "none" line of the panel (With you, Dead
   sessions, Next to run, the remote of the header, the clones of a running request) uses the word that agrees with
   what it lists, in Portuguese and Spanish (`nenhuma sessão`, `ninguna sesión`, and so on); English keeps `none`.

**Done when:** on the same index, the request of **Next to run** is the one `index next` prints; a test fails if
they differ; the Portuguese and Spanish panels with nothing to list show each empty block in the word that agrees with
it, and a test covers each one; `workspace/rules/index.md` and the "Status" of the skill `new-request` describe the one
order.

**Out of scope:** the order of the blocked table, the other views (`--doing`, `--done`, `--archive`), the
eligibility rules.

Assumed decisions: the order of `next` takes criticality right after round, as the owner's panel text asked ("the
order of execution, then by criticality and by dependency"); `index next` is the one source of the next request.

**Depends on:** status-panel: the panel, its order and its labels this fixes.

**Effort:** medium

Proofs: `bash tests/check.sh --part product --base origin/developer --i18n-pending` (product scripts) and
`bash tests/test-caw-work.sh` (`workspace/scripts/index.py`).
