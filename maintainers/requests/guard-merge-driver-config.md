# Functional request: the guard refuses a session's merge driver configuration

**Review before running (2026-12-06, mandatory when refining the plan or writing the request again):** `guard-bash.py`
already asks (not refuses) on `-c merge.*.driver` through `HIDDEN_CONFIG`; the gap is the persistent `git config` write
and ask to refuse; widen it to every command-running key of that list (`filter.*.clean`/`smudge`, `diff.*.textconv`);
consider taking BR-8 and AC-6 of `projects-pre-push` (config writes into another repository); runs after
`split-guard-flow`.

**Project:** claude-cli-agents-workspace

**State:** ready. Size: adjustment. Source: the warnings board of `index-json-part-1` (W-4, the owner's answer
`request`, 2026-12-06). Depends on: `git-flow` merged into `developer` (required: it creates `guard_flow.py`) and
`index-json-part-1` to `-part-5` merged (required: they add the `aiwp-index` merge driver).

## What

A git merge driver runs a command at every merge of a file whose `.gitattributes` names it, like a hook. The guard of
the git flow (`workspace/scripts/guard_flow.py`) already refuses a session's `core.hooksPath`, `hook.*`, `include.*`
and `includeIf.*` configuration in a clone and from outside it, but not `merge.<name>.driver`: a session can write
`git config merge.x.driver '<command> %A'` and a `* merge=x` line, and the next merge runs that command. Refuse a
session's write of `merge.*.driver` (and `merge.*.recursive`) the same way, from every source the guard already covers
for `core.hooksPath` (`git config`, `-c`, `--config-env`, `GIT_CONFIG_*`, the global and system files, `--edit`). The
scripts of the flow keep configuring the `aiwp-index` driver (`workspace/scripts/lib/index-driver.sh`), as they keep
writing the clone's hooks.

## Where

`workspace/scripts/guard_flow.py` (or the module that judges git configuration after `split-guard-flow`), its callers
(`workspace/scripts/guard-bash.py`, `workspace/scripts/facade/git`), `workspace/scripts/tests/test_guard_flow.py`, the
guard-bash suite, `workspace/scripts/README.md`.

## Done when

- A session's `git config merge.<name>.driver ...`, in a clone, in `projects/` or in the global configuration, is
  refused with a text that says why and that the flow's scripts configure the index driver; reading it
  (`git config --get`) passes.
- The same through `-c`, `--config-env`, `GIT_CONFIG_PARAMETERS`, `GIT_CONFIG_KEY_<n>` and `--edit`, one scenario each.
- `bash scripts/aiwp-cmds.sh open` and `bash tests/caw-work.sh open` still configure `aiwp-index`; their suites pass.

## Effort

high (a protection of the guard).
