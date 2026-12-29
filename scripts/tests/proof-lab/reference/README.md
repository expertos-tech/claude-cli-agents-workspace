# Proof lab: the reference request

A small fixed request, run end to end by headless Claude Code sessions in a throwaway copy of this repository whose
only remote is a local bare repository. It answers one question with a measurement: how long does the request flow
take, and what does it cost, on the same input, before and after a change of the flow (`request-speed` BR-2)?

- `status-no-fetch.md`: the reference request, an adjustment of effort medium, typical of the work here: one
  maintenance script (`scripts/caw-work.sh`) gains one option (`status --no-fetch`), with one scenario in its suite and
  one line of its `--help`. It never runs in the real repository; the runner refuses a tree that already holds it.
- `status-no-fetch.indexed.md`: the same request in the format of the index (`workspace/rules/request-writing.md`
  "Request format"), which the runner uses on a tree whose `maintainers/` holds the index, recorded there with its
  `type` and `keywords`, so the run spends no conversion commit before its work; `status-no-fetch.md` stays for an
  older tree.
- `../reference.sh`: the runner. `--help` is its reference.
- `approve.py`: the owner's answer to the permission prompts of a headless run, a small MCP server the runner gives to
  `claude --permission-prompt-tool`. It answers allow and records each prompt; `AskUserQuestion` is denied.

## Run it

From the repository root (or a work clone), on the commit to measure:

```bash
bash scripts/tests/proof-lab/reference.sh --dry-run                   # every step and command, nothing run
bash scripts/tests/proof-lab/reference.sh --smoke                     # the lab and two cheap prompts: 2 cents, 1 minute
bash scripts/tests/proof-lab/reference.sh --keep --max-budget-usd 40  # the real run: /caw-request, then /caw-merge
```

The real run takes as long as a request and its merge do (the timeouts default to 60 and 90 minutes): start it in the
background. To compare two arrangements, run it once on each commit (`--ref <rev>`, or from each checkout) and compare
the two `run.json`.

## What it does

1. Builds the lab in `${TMPDIR:-/tmp}/caw-proof-lab/ref-<timestamp>/` (`PROOF_LAB_DIR` changes the folder):
   `remote.git`, a bare repository whose `developer` is the commit under test, with the `main`, `qa` and tags this
   repository knows of its origin, and `claude-cli-agents-workspace/`, a clone of it. What is not committed is not
   part of it.
2. Commits the reference request on `developer` and pushes it to the bare repository: on a tree with the index of
   `maintainers/`, into `maintainers/requests/to-do/` with its entry (`workspace/scripts/index.py add request`,
   `ready` true); on an older tree, into `maintainers/requests/` with its README row (Status `pending`).
3. Answers the questions of the session start in the copy: the language (`english`), the question format (`root`),
   the pilot mode (`auto`); then runs the start hooks by hand to check they ask nothing.
4. Checks that the only remote of the copy is the bare repository, for fetch and for push.
5. Runs `claude -p "/caw-request status-no-fetch.md"` in the copy.
6. Finds the work clone the session opened under the copy's `.work/clones/` and checks its only remote too.
7. Runs `claude -p "/caw-merge"` in the same session (`--resume`).
8. Reads the outcome from the bare repository, writes the record and deletes the lab (`--keep` keeps it; a run that
   failed keeps it too).

## The record

`tmp/proof-lab/ref-<timestamp>/` of this repository (git-ignored) keeps `run.json`, the JSON output and the stderr of
each session (`request.json`, `merge.json`, `*.stderr.log`) and the prompts the approver answered
(`*.approvals.jsonl`). `run.json` holds:

- `source`: the commit under test; `options`: the model, the permission mode, the timeouts;
- `steps`, one per session call: the session id, start, end, `wall_seconds`, `exit_code` (124: out of time),
  `cost_usd` and `api_ms` of that call, what claude reported (`reported`: cost, durations, turns, usage per model),
  `prompts_answered`, and `transcripts` (the folder of the session under `~/.claude/projects/`, with its subagents);
- `outcome`: the work clone and branch, `developer` before and after, `request_in_qa`, `merged`;
- `totals`: seconds, cost, API time, turns.

A resumed session reports its cost and API time summed over the whole session; `cost_usd` and `api_ms` of a step are
its own share. A comparison holds only between two runs whose `outcome.merged` is true.

## Why it is built this way

- **The lab is outside the repository.** A copy under `tmp/` of this repository or of a work clone is not the
  arrangement under test: the `claudeMdExcludes` of `.claude/settings.json` exclude its own `CLAUDE.md` and rules, and
  the session reads the `CLAUDE.md` of the folders above it. From a Claude Code session the root's git facade also
  refuses a `developer` branch anywhere under `.work/clones/`. The runner refuses a lab under a folder with a
  `CLAUDE.md`.
- **No prompt, and no owner.** The sessions run with `--permission-mode bypassPermissions`. An `ask` rule still
  prompts in that mode (the push of `developer` by `/caw-merge`): `approve.py` answers it, and the record lists each
  prompt answered. One instruction is added to the system prompt: nobody answers, so wherever the procedure would
  ask the owner or stop for a decision (a warnings board), take the recommended option and go on. Both are part of
  the fixed input: they are the same in every run.
- **Nothing reaches the real remote.** The copy is cloned from the bare repository, so its origin, and the origin of
  the work clones opened from it, is that folder; the runner checks it before each session. The sessions also run
  with git over ssh turned off and an empty `gh` configuration.
- **A session of its own.** The variables of the session that starts the runner (`CLAUDECODE`, the session id, the
  effort) are removed for the headless sessions, so a run started from a terminal and one started from a session are
  the same.

## Limits

- The copy is a folder Claude Code has not trusted: it ignores the `allow` rules of the copy's `.claude/settings.json`
  (stderr says so). With `bypassPermissions` they change nothing; with another `--permission-mode` every call they
  would allow goes to the approver.
- The model, the hooks and the settings of the user (`~/.claude/`) apply to the headless sessions as to any session.
- The transcripts stay in `~/.claude/projects/` after the lab is deleted; nothing here removes them.
- The reference request edits `scripts/caw-work.sh`, so its merge runs the suite of that script: a change of how that
  suite is selected or run shows in the measure, which is its purpose.
