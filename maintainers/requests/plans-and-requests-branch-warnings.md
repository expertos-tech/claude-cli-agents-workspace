# Functional request: open warnings of plans-and-requests-branch

**Project:** claude-cli-agents-workspace

**State:** idea. Size: adjustment. Created 2026-12-06; source: the warnings board of the stage of
`plans-and-requests-branch` (W-1 to W-6), every one left open by the owner for `/caw-new-request` to treat.

## What

The warnings of that stage, each still undecided (fix, request or accept). `/caw-new-request` turns them into
decisions and, where needed, into requests of their own.

- W-1: `docs/maintenance.md`, the table rows of `/caw-draft-prompt` ("commits nothing") and `/caw-commit` still
  describe the root flow, not the work clone. Risk MEDIUM: a reader of the doc looks for the plan at the root.
  Suggested: fix. Fixed at the merge of `plans-and-requests-branch` (W-1 of its board): nothing left.
- W-2: `/merge` of a `custom/` clone that changes only `plans/` and `requests/` runs phase 1 with `--docs-only`, no
  qa, no CHANGELOG entry and no move to `qa/` (`workspace/rules/skills/merge/SKILL.md` "Plans and requests"), a call
  of the developer that the plan does not make. Plan D-1 says "the same flow as any task"; the review stays. Risk
  LOW. Suggested: accept.
- W-3: the plan `maintainers/plans/commit-message-file.md` treats `/caw-commit` writing its message to
  `.git/CAW_COMMIT_MSG`, which `tests/caw-work.sh run` refuses; `plans-and-requests-branch` already moves the message
  to the clone's `tmp/caw-commit-msg.txt`. Risk LOW: duplicated work or a conflict at the merge. Suggested: record
  in the plan's status line that this branch solves it.
- W-4: gate phase 1 refuses when the checkout of `custom/` has any change not committed (another session's loose
  file included), with a message about `projects/` ("nobody edits projects/"). Risk LOW: `/merge` stops and the
  person does not see why. Suggested: a request (a small script change).
- W-5: AC-4 of `plans-and-requests-branch` has no lasting scenario: it was proven by a throwaway script;
  `workspace/scripts/tests/aiwp-gate/test-aiwp-gate.sh` has no case of a `custom/` clone. Risk MEDIUM: a regression
  of the `custom/` flow passes the suite. Suggested: fix (add the scenario).
- W-6: other product flows still commit in the checkout of `custom/`: a wave's checkpoint, the `request` answer of a
  warnings board, a loose request, and `/merge`'s move to `qa/`. BR-5 named only the two skills, the objective asks
  that no action leave work off the flow. Risk MEDIUM. Suggested: a request of its own.

- W-7 (W-2 of the merge's board, answered `request`): the refusal messages of `bash tests/caw-work.sh start` for a
  request not committed or committed only at the root (`tests/caw-work.sh`, about line 646) still say "Commit it
  (/caw-commit)" and "take ... with /caw-merge", which both refuse at the root now. Reword them to the clone flow
  (`/caw-new-request` in a `docs/<slug>` clone, then `/caw-merge` from it) and say how to recover a commit stranded on
  the local `developer`, with a scenario in `tests/test-caw-work.sh`. Risk LOW.

## Done when

Each warning is decided by the owner and either fixed, written as a `ready` request, or accepted.

## Out of scope

- Anything of `plans-and-requests-branch` already merged.

## Notes

Runs after `plans-and-requests-branch` is on `developer`, itself after `git-flow` (plan D-7 of
`plans/plans-and-requests-branch.md`).
