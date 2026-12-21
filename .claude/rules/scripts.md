---
paths:
  - "tests/**"
  - "install.sh"
  - "**/*.sh"
  - "**/*.py"
  - "workspace/scripts/**"
---

@workspace/rules/scripts.md

The sections below win where they differ; its `paths:` do not limit it here.

---

## Ignore from the product rule

- Reuse, "Workspace scripts run from the workspace root ... never write in the core": that is how the product runs
  installed. Here the scripts run from the root of this repository or of a work clone.

## Mapping

| Product | Here |
| --- | --- |
| `scripts/`, `scripts/README.md`, `scripts/tests/`, `scripts/check-workspace.sh` | `workspace/scripts/`, its `README.md`, `workspace/scripts/tests/`, `workspace/scripts/check-workspace.sh` |
| `bash scripts/aiwp-cmds.sh run <work>/<clone> -- <command>` | `bash tests/caw-work.sh run <work> -- <command>` |
| `tmp/` of the workspace | `tmp/` of this repository, for the maintenance's own tools; a script of `workspace/scripts/` run from the root writes its `tmp/` under `workspace/tmp/` (git-ignored), as `qa-copy.py` does |
| `.work/` of the workspace | `.work/` of this repository |

## CAW rules

- Follow the style of `workspace/scripts/`: `set -euo pipefail` or `-uo` with explicit checks (a command handed to
  the owner to run in a terminal: the product's exception, a file with no `set -e`), a `--help` with usage, what it
  does and examples, exit codes `0` success, `1` a failed check, `2` a usage error.
- `components/scripts/` (the standalone scripts, `CLAUDE.md` "Standalone scripts") is not in use: nothing of `tests/`,
  `.claude/` or `workspace/` calls, imports or copies it until the owner authorizes it; it has no area in
  `tests/proofs.json`.
- Portable forms where it must run on macOS: no GNU-only `sed -i`, `stat -c` or `readlink -f`.
- Python runs with `python3 -I`, standard library first, a docstring on every function.
- Lint and format through the product's containers, the same the gate uses: shellcheck
  (`bash workspace/scripts/validate.sh --only shell`), ruff check and ruff format with
  `workspace/docker/config/ruff.toml` (`--only python`). The validations of `/caw-merge`
  (`bash tests/check.sh --merge --base origin/developer --i18n-pending`) run them on the changed files.
- A script's tests are the proof of its area (`tests/proofs.json`, `bash tests/check.sh --list`); a stage runs those
  `execute-before-commit.sh` names, through `bash tests/caw-work.sh run <work> -- <test>`, which records them
  (`process.md` step 4).
- The one temporary git repository of the product's "Testing git" is `bash tests/flow-lab.sh open <work>`, in
  `.work/clones/<work>/agent-flow-lab/`; its return points are `mark` and `back`, and `rehearse` runs the flow chain
  once (`.claude/rules/git.md` "Proofs"). A new check of the flow that needs git state runs there, never in a repository of its own; the scenarios that exist
  stay as they are.
- A new script whose logic the product also needs lives in `workspace/scripts/`, with its tests in
  `workspace/scripts/tests/`; how the maintenance calls it is item 5 of the block "the product first, the maintenance
  by reference" (`.claude/rules/review.md`), written once there.
