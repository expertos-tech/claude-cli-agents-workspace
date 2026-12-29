# performance

Measures how the workspace behaves in real sessions: how much of Claude's work goes to the workspace process, how much to validation and the gate, how many questions reach you, how much context each session loads and how long it takes to the first edit.

## How to run

It needs the observability stack up. Without it the script refuses, with the command that starts it:

```bash
bash scripts/run-tools.sh up observability   # or /run-tools in a session
python3 -I -B scripts/performance/measure.py --name after-the-gate
```

- Writes `custom/performance/<yyyy-mm-dd>-<name>.md` (default name: `measurement`). Without `custom/`, pass `--out <folder>`.
- The period starts where the previous measurement ended. `--since <date>` picks another start; `--all` measures everything the transcripts still keep.
- The report compares with the previous measurement and lays out the last five side by side (`--compare <n>` changes the number).
- **Per project:** lines delivered per hour of agent work, in code and in documentation, with the total of the period and the previous rate of each project. The hours come from the turns of the sessions, each request counted for the project its tools touched most (`projects/<project>`, a clone in `.work/clones/`); the lines come from the agent commits (`[#automatic-agent-commit]`) of the repositories in `projects/`, without generated files (lock, build, images, fonts). With less than half an hour on a project, the rate is left blank. Without `git` on the machine, the section says so and the rest of the report comes out the same.
- The numbers of each report go inside it, in a `performance-data` comment, and the next measurement compares from there.

## What it reads

- The transcripts of the sessions opened at the workspace root (`~/.claude/projects/<root>/*.jsonl`), main session only; subagents are left out.
- Only aggregates leave the script: no prompt text, no file content.
- The transcript format is internal to Claude Code and may change between versions. Transcripts are deleted after `cleanupPeriodDays` (30 days by default): measure before that.
- The classification of each tool call is heuristic (`classify` and `SCRIPT_CATEGORY` in `measure.py`). When a workspace script changes name or role, update it there.

## How to test

```bash
cd scripts && python3 -I -B -m unittest discover -s tests -p 'test_performance.py'
```

## Where the time of a request goes (`request-time.py`)

Says, per request session and in total, where the time goes: the main model, waiting for subagents, proofs (tests, lint, the gate), git, reading. It also counts the proof runs that repeated with nothing changed. It needs no stack: it only reads transcripts and prints.

```bash
python3 -I -B scripts/performance/request-time.py                                # the last 12 request sessions
python3 -I -B scripts/performance/request-time.py --since 2026-11-01 --json tmp/request-time.json
python3 -I -B scripts/performance/request-time.py --session 1a2b3c4d             # one session, each subagent listed
python3 -I -B scripts/performance/request-time.py --session 1a2b3c4d --from 2026-12-22T02:58:03Z --to 2026-12-22T04:41
python3 -I -B scripts/performance/request-time.py --root <another workspace> --all
```

- **Which sessions:** the ones that ran `/request` (here or in a work clone), with five active minutes or more (`--min-active <seconds>`). `--last <n>` (default 12), `--since <date>` and `--until <date>` (UTC, `YYYY-MM-DD[THH:MM]`) pick the period; `--all` takes every one kept and also the sessions that only ran `/merge`; `--session <id>` takes one session whatever it ran.
- **One request of a long session:** `--from <time>` and `--to <time>`, with `--session` (UTC, `YYYY-MM-DD[THH:MM[:SS]][Z]`, so a time of the request's `history` in the index fits as it is), count only what happened inside that window: the records of the main thread and of each subagent inside it, a Bash call started inside it (cut at its end), the subagents with a record inside it. The request and the merges are the commands typed inside it; with no window, the whole session as before.
- **Which transcripts:** the sessions opened at the root given by `--root` (default: this workspace) and in its work clones (`.work/clones/<work>/<repo>`, and `tmp/work/<work>/<repo>` in the transcripts kept from before), each with its subagents (`<session>/subagents/`). `--transcripts <folder>` reads one transcript folder instead.
- **Per session:** the span and the active time (the span less the waiting for you: prompts, questions, permission); in the main thread, the time of the model, of its Bash calls by class and of the waiting for subagents and background proofs; the proof runs of every thread, the time with a proof running, the full suites outside and inside the merge phase, and the suite runs repeated with no edit in the thread since its last run of the same suite; the subagents with their active time, proof runs and proof time.
- **In total:** the same line, then the buckets of the main thread and of the subagent threads, the Bash calls by class, the proof runs by kind (full, suite, lint, e2e), the repeats by what was edited in between, the suites most run, and the subagents by type, model and effort.
- `--json <file>` writes the same aggregates, per session and in total, for a comparison before and after a change of rules.
- Only aggregates leave the script: no prompt text, no file content, no command text. A proof is named by the base name of its script (`aiwp-gate.sh`, `test_invoice.py`) or by its tool (`pytest`, `npm-test`); a session by its id (the first eight characters in the text) and the name of its request file or work folder; a transcript folder by its path from the root.
- The classes of commands (proof, git, read, other), the kinds of proof and the commands that open each phase are one table at the top of `request-time.py` (`COMMAND_CLASSES`, `PHASES`). It knows the proofs of a workspace (`scripts/aiwp-gate.sh`, `aiwp-cmds.sh gate`, `scripts/validate.sh`, `pytest`, `npm test`, `go test`, `mvn test`...) and of the workspace's own repository (`scripts/check.sh`, `tests/test-*.sh`, a test installation). A project with another test command: add it there.
- The method (how each gap between two records of a thread goes to one bucket) is in the docstring at the top of the script. Exit codes: `0` the report was printed, `1` no session matches, `2` a usage error.

```bash
cd scripts && python3 -I -B -m unittest discover -s tests -p 'test_request_time.py'
```
