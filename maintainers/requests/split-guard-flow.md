# Functional request: guard_flow.py split by responsibility, behavior unchanged

**Review before running (2026-12-06, mandatory when refining the plan or writing the request again):** the callers also
include the maintenance's `tests/facade/git`, `tests/caw-guard.py` and `tests/caw-guard.sh`; `manifest.json` does not
list `guard_flow.py`; it runs first of the four requests that edit `guard_flow.py`, never together with them.

**Project:** claude-cli-agents-workspace

**State:** ready. Size: adjustment. Source: the warnings board of `git-flow` (W-8, the owner's answer `request`,
2026-12-05). Depends on: `git-flow` merged into `developer` (required: it creates the file).

## What

`workspace/scripts/guard_flow.py` passed the 800 lines that `git-flow` set for a new file (assumed decision A-8): it
judges a session's git in a clone, reads git's configuration and aliases, and serves the guard, the facade and the
write hook in one module. Split it into modules of one responsibility each, preserving its behavior entirely: the same
verdicts, the same refusal texts, the same command-line interface, the same callers.

## Where

`workspace/scripts/guard_flow.py` and the new modules next to it; its callers (`workspace/scripts/guard-bash.py`,
`workspace/scripts/facade/git`, `workspace/scripts/guard-write.sh`); `workspace/scripts/tests/test_guard_flow.py`;
`workspace/scripts/check-workspace.sh` (the suite inputs); `workspace/scripts/README.md` (its rows);
`workspace/rules/manifest.json` if the mandatory core lists the file.

## Done when

- Every new module is under 800 lines and has one responsibility named in its docstring.
- The tests written before the split pass unchanged, except for their imports; the guard-bash, git-flow and
  setup-claude suites pass; the coverage of each module is at or above the gate's minimum.
- A run of the same inputs through the old and the new guard gives the same verdicts and texts (a comparison test).

## Effort

high (a hook and a protection).
