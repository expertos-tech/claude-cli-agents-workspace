# Adjustment: `workspace-import.py` split into modules

**Review before running (2026-12-06, mandatory when refining the plan or writing the request again):** the file is now
about 5,644 lines (not 4,900) and `index-json` added its loader of `index.py` (about line 350) and `index add` calls:
the split includes them; run it after `index-json`.

**Project:** claude-cli-agents-workspace

**State:** ready

Source: the owner, 2026-12-02, while `import-workspace-code-folders` ran: the script went from 2141 to about 4900 lines
in one file, and every change, fix and review of it had to read it whole. Runs after `import-workspace-code-folders`
is on `developer`.

**What:** split `workspace/scripts/workspace-import.py` into modules by concern, with no change of behaviour: the
scan and detection (repositories, worktrees, candidates, buckets), the questions and rounds, the plan, the copy (files,
links, the hardening of git folders), the history (split, subtree, refs), the secret handling (selection, gitleaks,
`info/exclude`, scrubbing) and the apply steps. `workspace-import.py` stays the entry point with the same commands,
options, `--help`, exit codes and state format. The modules load by path (`importlib`), as the script already loads
what it needs, since `python3 -I` keeps the script's folder out of `sys.path`. The tests follow the modules where it
makes them smaller; no test is removed or weakened.

**Where:** `workspace/scripts/workspace-import.py`, a folder of its own under `workspace/scripts/lib/`, the tests of
`workspace/scripts/tests/` (`test_workspace_import.py`, `workspace-import/`), `workspace/scripts/check-workspace.sh`
(the inputs of the import's suites), `workspace/scripts/README.md`.

**Done when:** no module passes about 800 lines; every existing unit and end-to-end test passes unchanged in what it
asserts; the state file of an import scanned before the split is read and applied by the split script (a scenario);
`bash tests/check.sh --base origin/developer --i18n-pending` passes; each end-to-end suite stays under 60 s; the
installed core still holds the new folder read-only (`/caw-test-install`).

**Effort:** high: the import copies secrets and writes git folders; the tests are the guard of a change with no new
behaviour.
