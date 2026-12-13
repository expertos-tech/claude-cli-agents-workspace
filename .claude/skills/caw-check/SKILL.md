---
name: caw-check
description: "Run the repository gate (tests/check.sh) in the mode the owner asks for and explain each failure: what failed, where, and the likely fix. A tool the owner asks for, or the proof of the gate's own area; /caw-merge, a promotion and a stage run their own command, never this."
argument-hint: "[--merge | --validations | --all | --list] [--base <ref>] [extra check.sh options]"
model: claude-opus-5-5
effort: medium
---

Arguments: `$ARGUMENTS`, passed to `tests/check.sh` after the defaults below.

A tool (`.claude/rules/process.md` step 5): it runs when the owner asks, or as the proof of its own area (the gate:
`tests/check.sh`, `tests/proofs.json`, `tests/proofs.py`, `tests/lib/terms.sh`), never because a merge, a commit, a
promotion or a fix happens. A stage runs what `execute-before-commit.sh` names, not this (`.claude/rules/process.md`
step 4).

1. Pick the mode (`bash tests/check.sh --help` lists every option):
   - `--list`: the areas of `tests/proofs.json`, the proofs each one calls, and the paths with no proof;
   - `--merge --base origin/developer --i18n-pending`: what `/caw-merge` runs, the deterministic validations of the
     difference (`--proofs` adds the check of the recorded area proofs, which a fix branch gets with no option);
     never a suite because it exists;
   - `--validations --base <ref> [--i18n-pending]`: the validations alone, the proof plan of `/caw-promote qa|main`
     and of a way down;
   - `--all`: the full run, every suite whatever changed, when the owner asks for it (with `--base <ref>` to judge
     from that commit; without `--i18n-pending`, translations are strict);
   - with no mode, `--base origin/developer --i18n-pending`: the product gate with its suites selected by what
     changed, then the maintenance's checks;
   - anything the owner gave in the arguments.
2. Run `bash tests/check.sh <flags>` from the repository root (in a work clone:
   `bash tests/caw-work.sh run <work> -- bash tests/check.sh <flags>`, which records it), in the background when it
   may pass 3 minutes. A long noisy run may go through the `verifier` agent (model claude-haiku-5-5, effort low) with
   the exact command.
3. Report the `PASS`, `CACHED`, `SKIP` and `FAIL` lines. For each `FAIL`: the file and line, the cause in one sentence,
   and the fix. A `CACHED` line is a result: never rerun to confirm it.
4. Typical fixes:
   - `validate` python format: run ruff format through the product container with `workspace/docker/config/ruff.toml`;
   - `validate` markdown: fix the rule markdownlint names, with `workspace/.markdownlint-cli2.jsonc`;
   - `i18n` outdated or missing in a strict run: translate the change, then set the source line hash
     (`.claude/rules/docs.md`); between promotions, run with `--i18n-pending` instead;
   - `custom-terms` (a `FAIL`): reword without the company term; a `WARNING: company term at <path>:<line>` of
     `repo-terms` is a warning, never a failure: reword it, or the owner keeps it
     (`bash tests/caw-work.sh push <work> --accept-terms`); never print the term in the report.
5. Never weaken a check, skip it or add an exemption to make it pass. A fix runs the same command again.

With no mode or with `--all`, the gate does not lint Markdown outside `workspace/` (the root, `.claude/`,
`maintainers/`): when those changed, also run markdownlint-cli2 from the pinned image of `workspace/docker/compose.yaml`
with `workspace/.markdownlint-cli2.jsonc`. `--merge` and `--validations` lint it.
