# Revalidate the index-json flow from the flow probe's log

**Session:** rq-flow-revalidate | rq-probe-check

This prompt is a development environment; our only concern is the security of the data.

**What:** read `logs/flow-probe.jsonl` of the root, written by the flow probe (`.claude/flow-probe.md`) at each real run
of the skills of the plans and requests flow, and decide by it alone, re-running no suite or scenario already proven by
`index-json-part-1` to `-part-5`. Every operation of the probe's table seen with `result` `ok` at least once, and no
`fail` left without a later `ok` of the same operation: delete `.claude/flow-probe.md` and every line
`@.claude/flow-probe.md` with the sentence that introduces it, and nothing else. A `fail`: fix only what its `detail`
names, with a test of that fix, and nothing else; the operation counts once a later real run logs it `ok`. An operation
never seen: name it, then put the request back with `bash scripts/caw-work.sh close <work> --discard` (the put-back commit
of its start), so it can start again once the log covers it, and change nothing else. The publication of `/caw-promote
main` and its two tags, left for the real execution, is the probe's `promote-main` operation. Source: the owner,
2026-12-07, in the session of `index-json-part-5`; rewritten the same day to read the probe's log in place of re-running
the proofs.
**Where:** `logs/flow-probe.jsonl` (read only), `.claude/flow-probe.md`, the seven `caw-*` skills that point at it.
**Done when:** the closing board lists each operation with the line of the log that proves it, or the one missing;
with full coverage, `grep -rn "flow-probe.md" .claude CLAUDE.md` finds nothing and `bash scripts/check.sh --base
origin/developer --i18n-pending` passes at its merge.
**Depends on:** index-json-part-5: the index, the migration and the skills the probe watches.
**Effort:** medium
