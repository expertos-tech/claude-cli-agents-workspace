# Functional request: the test installation runs from a session in a work clone

**Project:** claude-cli-agents-workspace

**State:** ready. Size: adjustment. Source: the warnings board of `index-json-part-5` (W-3, the owner's answer
`request`, 2026-12-07). Depends on: `index-json-part-1` to `-part-5` merged (suggested: the warning was seen there).

## What

`/caw-test-install` (`tests/test-install.sh`) cannot run from a Claude Code session in a work clone. The root's git
facade refuses the tags the script makes in its own throwaway bare repository
(`git --git-dir="$dir/remote.git" tag "v$version" "$commit"`, `tests/test-install.sh:51`, and the decoy tags of
`:56-57`), because it refuses any tag in any repository under the clone's path, also through
`bash tests/caw-work.sh run`. And the facade lets the snapshot push reach only a folder inside the clone's own
`tmp/` (`scratch_push` of `tests/caw-guard.py`), so the destination cannot simply move elsewhere. The end-to-end run of
`index-json-part-5` had to install in a session scratchpad, fetching the snapshot instead. The test installation must
run from a clone, through the same command, with the facade's protections kept for every real repository.

## Where

`tests/test-install.sh`, `tests/caw-guard.py` (or the module the facade's judgement lives in), `tests/facade/git`,
`.claude/skills/caw-test-install/SKILL.md`, their suites (`tests/test-caw-work.sh`, the guard's tests).

## Done when

- AC-1: From a session in a work clone, `bash tests/caw-work.sh run <work> -- bash tests/test-install.sh` creates the
  test installation and its throwaway tags with no refusal, and passes.
- AC-2: A tag on this repository, on `origin` or on any repository that is not the test installation's own throwaway
  remote is still refused in a session, one scenario each in the guard's suite.
- AC-3: The same run from a terminal (no session) still passes.

## Out of scope

- Any change to what the test installation checks.

## Effort

high (the guard of the git flow and the installer).
