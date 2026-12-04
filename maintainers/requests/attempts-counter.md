# The effort-ladder counter as JSON, and a work closes with it

**Project:** claude-cli-agents-workspace

This prompt is a development environment; our only concern is the security of the data.

**State:** ready. Size: feature. Source: the merge of `profiles` (2026-12-04), where `bash tests/caw-work.sh close`
refused a work holding the counter, and the owner's answer to it.

## 1. Objective

The effort ladder's counter (`workspace/scripts/attempts.py`) is a markdown table in `tmp/work/<work>/attempts.md`.
Only the script writes it, so the table format only costs: texts with a `|` or a line break are refused and the file is
read by splitting lines. And the work folder that holds it cannot be closed: `close` of `workspace/scripts/aiwp-cmds.sh`
and of `tests/caw-work.sh` takes any entry that is not a clone as work that would be lost. The counter becomes JSON,
and `close` takes it as part of the work folder.

## 3. Business rules

- BR-1: The counter is `tmp/work/<work>/attempts.json`, written and read only by `attempts.py`; the commands, their
  options, their output and their exit codes stay as they are. `show` still prints the markdown table for a
  `## Stopped` section.
- BR-2: A cause, an approach or an item may hold a `|` or a line break; `show` prints them so the table stays one row
  per attempt.
- BR-3: A counter file that is not valid JSON of the expected shape is refused with exit 1, as a broken counter is
  today; nothing is overwritten.
- BR-4: `close <work>` of `aiwp-cmds.sh` and of `caw-work.sh` takes `attempts.json` in the work folder as part of the
  work: it is no reason to refuse, and it is deleted with the folder. Any other entry that is not a clone is still
  refused as today.
- BR-5: The rule (`workspace/rules/models.md` "Effort ladder"), `workspace/scripts/README.md` and
  `.claude/skills/caw-request/SKILL.md` name `attempts.json`.

## 4. Acceptance criteria

- AC-1: Given a work folder, when `record`, `next`, `grant` and `show` run the climb of today's suites, then the steps,
  outputs and exit codes are the same, and the file is `attempts.json`.
- AC-2: Given a cause with a `|` and a line break, when it is recorded and `show` runs, then it is accepted and the
  table has one row for it.
- AC-3: Given an `attempts.json` that is not valid JSON, when any command runs, then it exits 1 and the file is
  unchanged.
- AC-4: Given a work whose clones are merged and whose folder also holds `attempts.json`, when `close <work>` runs
  (`aiwp-cmds.sh` and `caw-work.sh`), then it closes and the folder is gone.
- AC-5: Given a work folder holding another file that is not a clone, when `close <work>` runs, then it is refused as
  today.

## 7. Out of scope

- Reading an `attempts.md` of before: the counter was never released (`workspace/CHANGELOG.md` 0.2.0 is unreleased).
- Moving the counter out of the work folder.

## 11. Steps and effort

| Step | Profile | Effort | Why |
| --- | --- | --- | --- |
| 1. Counter as JSON, close takes it, rule and docs | developer | medium | clear scope, two scripts and their suites |

The subagents of each step run with the step's effort, passed in the call.
