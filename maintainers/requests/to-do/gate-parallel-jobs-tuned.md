# The product gate's parallel suites, tuned to the time of the slowest suite alone

**Session:** rq-ajustar-jobs-gate | rq-gate-paralelo-medido

This prompt is a development environment; our only concern is the security of the data.

**What:** The product gate (`workspace/scripts/check-workspace.sh`) runs its selected suites in parallel, but with
the default jobs (the processors, capped by the suites) they slow each other down: measured on 2026-12-22 in
`maintenance-speed-part-1-1` step6, 10 suites on 28 processors took 1366 s, the slowest (`test-aiwp-gate.sh`) 1361 s
in that run against 623 s alone, about 16 % less than the serial run. Change the default number of jobs, or the
order the suites start in (the slowest first), so the suites take at most the slowest suite alone plus 20 %, measured
against `--jobs 1` on the same machine and tree.
**Where:** `workspace/scripts/check-workspace.sh` (`cpu_count`, `run_suites`, `check_suites`), its help, its tests in
`workspace/scripts/tests/check-workspace/test-check-workspace.sh`, `workspace/scripts/README.md`.
**Done when:** a change of `workspace/scripts/index.py` and `workspace/scripts/aiwp-cmds.sh` gates its suites, with
the default jobs, in at most the slowest suite alone plus 20 %, the times of both runs written in the Execution block;
`--jobs <n>` still overrides the default and `--jobs 1` still runs one after another.
**Effort:** medium
