---
name: caw-test-install
description: "Install a disposable work workspace from the current tree into tmp/test-install/<date>/ and exercise the hooks and scripts end to end. Use after a change to the installer, a hook or setup-claude.sh, and before a release."
argument-hint: "[--keep]"
model: claude-opus-5-5
effort: high
---

Arguments: `$ARGUMENTS`. `--keep`: leave the installation in place for inspection; default: leave it too, and say its
path (it is git-ignored and disposable).

Never copy `workspace/` by hand to fake an installation: always go through `install.sh` and `aiwp new`.

## Procedure

0. First: `python3 -I workspace/scripts/docker-network.py guard --point caw-test-install`. Exit 3: show box C as
   printed and ask 1 or 2. 1: `python3 -I workspace/scripts/docker-network.py fix`, asking the owner before a restart
   of Docker, then with `--yes`; its exit 3 shows message D as printed and waits for the owner; then the guard again.
   2: stop; nothing is published now.
1. Run `bash tests/test-install.sh` (in the background if it may pass 3 minutes) where the change is: in a work clone,
   from the root, `bash tests/caw-work.sh run <work> -- bash tests/test-install.sh`, so it tests the clone's tree and
   the installation lands in the clone's `tmp/test-install/`. Never a hook-free copy of the branch: the clone's
   pre-push lets the snapshot reach its throwaway repository (a local folder inside the clone's own `tmp/`) and still
   refuses `developer`, `qa` or `main` to `origin`, a tag and a force push (`bash tests/caw-work.sh --help`, "pre-push").
   It snapshots the current tree (commits and working changes, git-ignored files left out) into a throwaway bare
   repository tagged `v<workspace/VERSION>`, and runs `install.sh` with a temporary HOME and data folder, no terminal
   and `AIWP_WORKSPACE`, so the installer itself creates the workspace (`aiwp new`, a local custom skeleton), all
   under `tmp/test-install/<timestamp>/`.
2. It checks the installation and prints PASS or FAIL per check: no `.git` at its root; core folders and executables
   555, other core files 444; the writable folders present (`custom/`, `projects/`, `tmp/`, `.work/`, `.claude/`,
   `.history/` and the closed list of tool outputs at the top of `workspace/scripts/aiwp.sh`); the manifest lists
   exactly the files of `workspace/` with their hashes and modes; the workspace is in the registry
   (`workspaces.json`); `aiwp repair` finds nothing to repair.
3. **It fails if any file from outside `workspace/` appears** in the installation: the root `CLAUDE.md`, `.claude/`,
   `tests/`, `maintainers/`, `tmp/`, `.work/`, `i18n/`, `install.sh`, `README.md`, `LICENSE`.
4. Start a Claude Code session in the installation with the `open a session:` command the script prints (in a
   terminal, or in tmux for a driven test) and exercise the hooks the change touched, and always the mandatory
   ones: `guard-bash` (a refused git write in `projects/` and the core, a refused `chmod` on a core path),
   `guard-subagent-model`, `Stop`, `session-title`, `prompt-log`, and `setup-claude.sh` at session start.
5. Report: the installation path (the script prints it, with the HOME it used), each check with pass or fail, and what
   was exercised by hand. To remove an installation: `chmod -R u+w <dir> && rm -rf <dir>`.

Never run the product's `setup-claude.sh` or hooks inside `workspace/` of this repository.
