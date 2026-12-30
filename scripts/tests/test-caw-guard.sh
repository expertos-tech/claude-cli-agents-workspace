#!/usr/bin/env bash
# Tests of the root guard of the maintenance (git-flow stage 8): scripts/caw-guard.py (bash, write, facade,
# session-env) through its hook command scripts/caw-guard.sh, scripts/facade/git and scripts/caw-order.py (and the stubs
# at the old paths, which only refuse), in a throwaway repository: a main root holding copies of
# them and of the product's scripts they read (workspace/scripts/*.py, *.json), developer, qa and main on a local bare
# remote, and a work clone under its .work/clones/. This repository is never touched, but its .claude/settings.json is
# read. Run: bash scripts/tests/test-caw-guard.sh [--only <test>]
# check takes the status of the test right before it on purpose: SC2319 does not apply. The tests run through a list
# built at run time: SC2329 does not apply. The single-quoted lines are commands for the guard to read, never run:
# SC2016 does not apply.
# shellcheck disable=SC2016,SC2319,SC2329
set -uo pipefail

# HERE: scripts/tests/; the scripts under test are in its parent, the repository root two folders up.
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
SCRIPTS="$(cd "$HERE/.." && pwd -P)"
ROOT="$(cd "$HERE/../.." && pwd -P)"
BASE="$(cd "$(mktemp -d)" && pwd -P)"
trap 'chmod -R u+rwX "$BASE" 2>/dev/null; rm -rf "$BASE"' EXIT
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.com GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.com
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE CLAUDE_ENV_FILE
# The git facade of the session that runs the suite (scripts/caw-guard.py session-env puts the root's scripts/facade
# first on PATH; tests/facade for a session started before the move) is taken off PATH: the scenarios judge the
# copies of the fixture, and a facade folder already on PATH changes which git a copy picks (the next one after the
# last facade folder), so the suite would test the session's PATH instead of the facade. The facade itself is unchanged.
SUITE_PATH=""
IFS=: read -r -a PATH_ENTRIES <<<"${PATH:-}"
for ENTRY in ${PATH_ENTRIES[@]+"${PATH_ENTRIES[@]}"}; do
  case "${ENTRY%/}" in */tests/facade | */scripts/facade) continue ;; esac
  SUITE_PATH="${SUITE_PATH:+$SUITE_PATH:}$ENTRY"
done
export PATH="$SUITE_PATH"
unset SUITE_PATH PATH_ENTRIES ENTRY
# Every scenario runs as a command of a Claude Code session, whoever runs the suite; detached runs one as a terminal.
export CLAUDECODE=1
# A session started at the root has the root's git facade first on PATH (scripts/caw-guard.py session-env): the
# scenarios put the fixture's facade on PATH themselves, so an inherited facade folder would change which git a
# facade finds after itself and which git REAL_GIT is. Every facade folder leaves the inherited PATH.
inherited=""
IFS=: read -r -a path_entries <<<"${PATH:-}"
for entry in ${path_entries[@]+"${path_entries[@]}"}; do
  case "${entry%/}" in */tests/facade | */scripts/facade) continue ;; esac
  inherited="$inherited:$entry"
done
PATH="${inherited#:}"
export PATH
unset inherited path_entries entry
CLONE="claude-cli-agents-workspace"
M="$BASE/main"
C="$M/.work/clones/2026-12-05-sample/$CLONE"
REAL_GIT="$(command -v git)"
FAILED=0
COUNT=0
OUT=""
RC=0
CURRENT=""

check() { # description, status (0 = ok)
  if [ "$2" -ne 0 ]; then
    FAILED=$((FAILED + 1))
    echo "FAIL $CURRENT: $1 (rc=$RC out=[$OUT])"
  fi
}
has() { printf '%s' "$OUT" | grep -qF -- "$1"; check "missing [$1]" $?; }
hasnt() { ! printf '%s' "$OUT" | grep -qF -- "$1"; check "unexpected [$1]" $?; }
rc_is() { [ "$RC" -eq "$1" ]; check "rc $1" $?; }
eq() { [ "$2" = "$3" ]; check "$1: expected [$2], got [$3]" $?; } # description, expected, got

# A command of a terminal outside Claude Code: a grandchild whose parent has exited (a double fork), CLAUDECODE
# removed, so no Claude Code process is above it; its exit code comes back through a pipe.
detached() { # command...
  env -u CLAUDECODE python3 -I -c '
import os, subprocess, sys, time
read, write = os.pipe()
middle = os.fork()
if middle == 0:
    os.close(read)
    parent = os.getpid()
    if os.fork() == 0:
        while os.getppid() == parent:
            time.sleep(0.005)
        code = subprocess.call(sys.argv[1:])
        os.write(write, str(code).encode())
    os._exit(0)
os.close(write)
os.waitpid(middle, 0)
answer = b""
while True:
    chunk = os.read(read, 16)
    if not chunk:
        break
    answer += chunk
sys.exit(int(answer) if answer else 1)
' "$@"
}

# The main root, its remote and one work clone, built once: the tests only read them, or undo what they change.
fixture() {
  local remote="$BASE/remote.git"
  local components="$ROOT/components/scripts" name
  mkdir -p "$M/scripts/facade" "$M/scripts/lib" "$M/tests/facade" "$M/workspace/scripts/facade" \
    "$M/workspace/scripts/lib" "$M/components/scripts/aiwp-cmds/profiles" "$M/components/scripts/workbranch"
  cp "$SCRIPTS/caw-guard.py" "$SCRIPTS/caw-guard.sh" "$SCRIPTS/caw-order.py" "$SCRIPTS/caw-work.sh" "$M/scripts/"
  cp "$SCRIPTS/lib/caw_common.py" "$SCRIPTS/lib/root-verdict.json" "$M/scripts/lib/"
  # The stubs at the old paths, for a session started before the move to scripts/ (until remove-tests-stubs).
  cp "$ROOT/tests/caw-guard.sh" "$M/tests/caw-guard.sh"
  cp "$ROOT/tests/facade/git" "$M/tests/facade/git"
  for name in order guard session-name session-index language ask-question-format; do
    cp "$ROOT/tests/caw-$name.py" "$M/tests/caw-$name.py"
  done
  cp "$ROOT/workspace/scripts/lib/aiwp-entry.sh" "$M/workspace/scripts/lib/"
  cp "$ROOT/workspace/scripts/run-cached.py" "$M/workspace/scripts/"
  # The components the guard runs (session-env, flow-verdict) and the files the entry scripts/caw-work.sh checks.
  cp -R "$components/session-env" "$components/flow-verdict" "$M/components/scripts/"
  for name in workbranch/workbranch.py aiwp-cmds/aiwp-cmds.sh aiwp-cmds/profiles/maintenance.json; do
    cp "$components/$name" "$M/components/scripts/$name"
  done
  cp "$SCRIPTS/facade/git" "$M/scripts/facade/git"
  cp "$ROOT/workspace/scripts/facade/git" "$M/workspace/scripts/facade/git"
  cp "$ROOT"/workspace/scripts/*.py "$ROOT"/workspace/scripts/*.json "$ROOT/workspace/scripts/guard-bash.sh" \
    "$M/workspace/scripts/"
  printf 'tmp/\n.work/\n.history/\n__pycache__/\n' >"$M/.gitignore"
  git init -q -b developer "$M"
  git -C "$M" add -A
  git -C "$M" commit -q -m "chore: start"
  git init -q --bare "$remote"
  git -C "$M" remote add origin "$remote"
  git -C "$M" push -q origin developer developer:qa developer:main
  git -C "$M" fetch -q origin
  git clone -q -b developer "$remote" "$C"
  git -C "$C" switch -q -c feat/sample origin/developer
  git -C "$C" config caw.branch feat/sample
  git -C "$C" config caw.base developer
}

# The hook command the helpers below run: the fixture's scripts/caw-guard.sh, unless a test names another one.
HOOK_CMD=""

# Runs the bash hook on a command line from a folder: OUT is its decision JSON, or nothing.
bash_hook() { # cwd, command line
  OUT="$(python3 -I -c 'import json, sys; print(json.dumps({"tool_input": {"command": sys.argv[2]}, "cwd": sys.argv[1]}))' "$1" "$2" |
    bash "${HOOK_CMD:-$M/scripts/caw-guard.sh}" bash 2>&1)"
  RC=$?
}
denied() { bash_hook "$1" "$2"; rc_is 0; has '"permissionDecision": "deny"'; }
asked() { bash_hook "$1" "$2"; rc_is 0; has '"permissionDecision": "ask"'; }
silent() { bash_hook "$1" "$2"; rc_is 0; [ -z "$OUT" ]; check "silent on [$2]" $?; }

# Runs the write hook on a path.
write_hook() { # path
  OUT="$(python3 -I -c 'import json, sys; print(json.dumps({"tool_name": "Edit", "tool_input": {"file_path": sys.argv[1]}}))' "$1" |
    bash "${HOOK_CMD:-$M/scripts/caw-guard.sh}" write 2>&1)"
  RC=$?
}

# Runs git through the facade, first on PATH.
facade() { # git arguments...
  OUT="$(PATH="$M/scripts/facade:$PATH" git "$@" 2>&1)"
  RC=$?
}

# git-flow BR-5, BR-6: in a work clone, a session never moves a permanent branch or a tag, never skips the hooks, and
# never writes the clone's own settings; its ordinary work passes, for the permission mode to decide.
test_bash_in_a_clone() {
  denied "$C" 'git push origin HEAD:developer'
  has "developer"
  denied "$C" 'git push origin HEAD:qa'
  denied "$C" 'git push origin HEAD:main'
  denied "$C" 'git tag v9.9.9'
  denied "$C" 'git commit --no-verify -m x'
  denied "$C" 'git config caw.base qa'
  has "scripts/caw-work.sh"
  # The record of the clone: the product's keys under the branch, the maintenance's own (tag, heldfrom) and the older
  # caw.* section; never the upstream of the branch.
  denied "$C" 'git config branch.feat/sample.base qa'
  has "scripts/caw-work.sh record <work>"
  denied "$C" 'git config branch.feat/sample.tag x'
  denied "$C" 'git config release.heldfrom x'
  denied "$C" 'git config --remove-section caw'
  silent "$C" 'git config branch.feat/sample.remote origin'
  denied "$M" "git -C $C push origin HEAD:qa"
  silent "$C" 'git commit -m "feat: x"'
  silent "$C" 'git status --short'
  silent "$C" 'git push origin HEAD:refs/heads/feat/sample'
  denied "$C" 'git -c alias.st=push st origin HEAD:qa'
  has "qa"
}

# guard-hidden-git: a hidden git (configuration on the line that can run a command it does not show) gets every verdict
# its plain form gets, with the product's rule (guard-bash.py); in a work clone, a repository of its own and a folder
# with no repository it is silent; at the root (the core) it asks, naming what was found, never a value.
test_hidden_git() {
  local line plain where other="$M/own" wt="$M/own/tmp/worktrees/wt"
  git init -q -b main "$other"
  git -C "$other" commit -q --allow-empty -m start
  git -C "$other" worktree add -q -b wt "$wt"
  silent "$M" "cd $wt && git add a && GIT_EDITOR=true git rebase --continue"
  for line in 'GIT_EDITOR=true git rebase --continue' 'git -c core.pager=less log' \
    "GIT_SSH_COMMAND='ssh -i k' git fetch" 'git fetch --upload-pack=git-upload-pack origin' \
    'git --exec-path=/x status' 'git -c include.path=x status'; do
    silent "$C" "$line"
    silent "$BASE" "$line"
  done
  for line in 'GIT_EDITOR=true git push origin HEAD:qa' 'git -c core.pager=less tag v9.9.9' \
    'GIT_EDITOR=true git commit --no-verify -m x' 'GIT_EDITOR=true git config caw.base qa'; do
    plain="$(printf '%s' "$line" | sed -e 's/^GIT_EDITOR=true //' -e 's/-c core.pager=less //')"
    bash_hook "$C" "$plain"
    plain="$OUT"
    denied "$C" "$line"
    eq "the reason of the plain form" "$plain" "$OUT"
  done
  for where in "$C" "$BASE" "$wt" "$M"; do
    for line in 'git -c core.hooksPath=/dev/null commit -m x' 'git --config-env=core.hooksPath=H push' \
      'GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.hooksPath GIT_CONFIG_VALUE_0=/dev/null git merge x'; do
      denied "$where" "$line"
      has "without the hooks of its repository"
    done
  done
  silent "$C" 'git -c core.hooksPath=x status'
  asked "$M" 'git -c core.hooksPath=x status'
  git -C "$C" config alias.st status
  denied "$C" "git -c alias.st='push origin HEAD:qa' st"
  has "qa is a permanent branch"
  facade -C "$C" -c alias.st='push origin HEAD:qa' st
  [ "$RC" -eq 1 ]; check "the facade refuses the line's alias" $?
  has "git: refused:"
  denied "$C" "git -c alias.p='!git push' p"
  has "runs shell commands"
  silent "$C" "git -c alias.lg='log --oneline' lg"
  facade -C "$C" -c alias.lg='log --oneline' lg
  rc_is 0
  git -C "$C" config --unset alias.st
  asked "$M" 'GIT_EDITOR=true git log'
  has "the variable GIT_EDITOR"
  hasnt "git -c"
  asked "$M" 'GIT_EDITOR=true git merge --ff-only feat/sample'
  denied "$M" 'GIT_EDITOR=true git push origin developer:qa'
  has "/caw-promote"
  asked "$M" 'git -c alias.x=y status'
  has "git -c alias.x"
  asked "$M" 'GIT_PAGER=less git -c core.pager=x log'
  has "the variable GIT_PAGER and git -c core.pager"
  asked "$M" "git -c credential.helper='!echo s3cr3t-value' fetch"
  hasnt "s3cr3t-value"
  asked "$C" 'git -C "$X" -c alias.p=push p'
  asked "$C" 'ssh host git -c alias.p=push p'
  asked "$C" 'git --git-dir="$X" -c core.pager=less log'
  asked "$C" 'git --work-tree="$X" -c core.pager=less log'
  rm -rf "$other"
}

# guard-hidden-git, fix round 3: with the hooks taken by the line, any subcommand that could run a hooked command is
# denied (the product's takes_hooks): an alias of the line, of a file it includes or of the repository, a chain, a shell
# alias, one it cannot read, a subcommand it does not know; on the line and in the facade. The reads stay as before.
test_hidden_git_hooks_through_aliases() {
  local line where head inc="$BASE/inc-ci"
  printf '[alias]\n\tci = commit\n' >"$inc"
  head="$(git -C "$C" rev-parse HEAD)"
  git -C "$C" config alias.ci commit
  for where in "$C" "$M"; do
    for line in 'git -c core.hooksPath=/dev/null -c alias.ci=commit ci -m x' 'git -c core.hooksPath=/dev/null ci -m x' \
      'git -c core.hooksPath=/dev/null -c alias.p=push p origin HEAD:refs/heads/x' \
      "GIT_CONFIG_PARAMETERS=\"'core.hooksPath'='/dev/null' 'alias.c2'='commit'\" git c2 -m x" \
      'git --config-env=core.hooksPath=H -c alias.c2=commit c2 -m x' \
      "git -c core.hooksPath=/dev/null -c include.path=$inc ci -m x" \
      'git -c core.hooksPath=x -c alias.a=b -c alias.b=commit a -m x' "git -c core.hooksPath=x -c alias.s='!git commit' s"; do
      denied "$where" "$line"
      has "without the hooks of its repository"
    done
  done
  silent "$C" 'git -c core.hooksPath=x status'
  silent "$C" 'git -c core.hooksPath=x log'
  silent "$C" 'git -c core.hooksPath=x -c alias.lg=log lg'
  asked "$M" 'git -c core.hooksPath=x status'
  facade -C "$C" -c core.hooksPath=/dev/null -c alias.c2=commit c2 --allow-empty -m x
  [ "$RC" -eq 1 ]; check "the facade refuses the line's alias" $?
  facade -C "$C" -c core.hooksPath=/dev/null ci --allow-empty -m x
  [ "$RC" -eq 1 ]; check "the facade refuses the repository's alias" $?
  OUT="$(GIT_CONFIG_PARAMETERS="'core.hooksPath'='/dev/null' 'alias.c2'='commit'" PATH="$M/scripts/facade:$PATH" \
    git -C "$C" c2 --allow-empty -m x 2>&1)"
  RC=$?
  [ "$RC" -eq 1 ]; check "the facade refuses GIT_CONFIG_PARAMETERS" $?
  facade -C "$C" -c core.hooksPath=/dev/null -c include.path="$inc" ci --allow-empty -m x
  [ "$RC" -eq 1 ]; check "the facade refuses an included file's alias" $?
  facade -C "$C" -c core.hooksPath=/dev/null -c alias.a=b -c alias.b=commit a --allow-empty -m x
  [ "$RC" -eq 1 ]; check "the facade refuses a chained alias" $?
  facade -C "$C" -c core.hooksPath=/dev/null -c alias.s='!git commit --allow-empty -m x' s
  [ "$RC" -eq 1 ]; check "the facade refuses a shell alias" $?
  [ "$(git -C "$C" rev-parse HEAD)" = "$head" ]; check "nothing committed" $?
  facade -C "$C" -c core.hooksPath=x status --short
  rc_is 0
  facade -C "$C" -c core.hooksPath=x -c alias.lg='log -1 --oneline' lg
  rc_is 0
  git -C "$C" config --unset alias.ci
  rm -f "$inc"
}

# guard-hidden-git BR-4: a linked worktree of a work clone and the flow lab inside its work folder are the clone's.
test_hidden_git_in_a_worktree_and_the_lab() {
  local line wt="$BASE/clone-wt" lab="$M/.work/clones/2026-12-05-sample/agent-flow-lab"
  git -C "$C" worktree add -q -b wt-hidden "$wt"
  git init -q -b feat/lab "$lab"
  for line in 'GIT_EDITOR=true git rebase --continue' 'git -c core.pager=less log' 'git -c include.path=x status'; do
    silent "$wt" "$line"
    silent "$lab" "$line"
  done
  denied "$wt" 'git -c core.pager=less push origin HEAD:qa'
  git -C "$C" worktree remove --force "$wt"
  git -C "$C" branch -q -D wt-hidden
  rm -rf "$lab"
}

# guard-hidden-git, fix round 2: git reads GIT_CONFIG_KEY_<n> only below GIT_CONFIG_COUNT (BLOCKER 1), and a file the
# line includes can set the hooks folder or an alias (BLOCKER 2): on the line and in the facade.
test_hidden_git_counts_and_includes() {
  local line head inc="$BASE/inc"
  mkdir -p "$inc"
  printf '[core]\n\thooksPath = /dev/null\n' >"$inc/hooks"
  printf '[alias]\n\tst = push origin HEAD:qa\n' >"$inc/alias"
  printf '[user]\n\tname = x\n' >"$inc/plain"
  head="$(git -C "$C" rev-parse HEAD)"
  git -C "$C" config alias.st 'tag v9.9.9'
  denied "$C" 'GIT_CONFIG_KEY_0=alias.st GIT_CONFIG_VALUE_0=status git st'
  has "tag"
  denied "$C" 'GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_1=alias.st GIT_CONFIG_VALUE_1=status git st'
  silent "$C" 'GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=alias.st GIT_CONFIG_VALUE_0=status git st'
  OUT="$(GIT_CONFIG_KEY_0=alias.st GIT_CONFIG_VALUE_0=status PATH="$M/scripts/facade:$PATH" git -C "$C" st 2>&1)"
  RC=$?
  [ "$RC" -eq 1 ]; check "the facade judges the repository's alias when the count is missing" $?
  [ -z "$(git -C "$C" tag --list v9.9.9)" ]; check "no tag made" $?
  git -C "$C" config alias.st status
  for line in "git -c include.path=$inc/hooks commit -m x" "git -c include.path=$inc/hooks push origin HEAD:refs/heads/x" \
    "git -c includeIf.onbranch:feat/**.path=$inc/hooks commit -m x" "git -c include.path=$inc/missing commit -m x"; do
    denied "$C" "$line"
    has "without the hooks of its repository"
  done
  denied "$M" "git -c include.path=$inc/hooks commit -m x"
  facade -C "$C" -c include.path="$inc/hooks" commit --allow-empty -m x
  [ "$RC" -eq 1 ]; check "the facade refuses the hooks of an include" $?
  facade -C "$C" -c includeIf.onbranch:feat/**.path="$inc/hooks" push -q origin HEAD:refs/heads/x
  [ "$RC" -eq 1 ]; check "the facade refuses the hooks of an includeIf" $?
  [ "$(git -C "$C" rev-parse HEAD)" = "$head" ]; check "nothing committed" $?
  denied "$C" "git -c include.path=$inc/alias st"
  has "qa is a permanent branch"
  facade -C "$C" -c include.path="$inc/alias" st
  [ "$RC" -eq 1 ]; check "the facade follows the alias of an include" $?
  has "git: refused:"
  silent "$C" "git -c include.path=$inc/plain commit -m x"
  facade -C "$C" -c include.path="$inc/plain" merge -q --ff-only HEAD
  rc_is 0
  git -C "$C" config --unset alias.st
  rm -rf "$inc"
}

# git-flow BR-6, A-12: at the root, developer moves (/caw-merge's fast-forward and push; the moves of the index are
# commits of work branches); qa, main and the tags only by the scripts of /caw-promote and /caw-bugfix, which the
# denial names.
test_bash_at_the_root() {
  silent "$M" 'git push origin developer'
  silent "$M" 'git merge --ff-only feat/sample'
  denied "$M" 'git push origin developer:qa'
  has "/caw-promote"
  hasnt "/promote "
  denied "$M" 'git push origin HEAD:main'
  denied "$M" 'git branch -f main HEAD'
  denied "$M" 'git tag -a v0.2.0 -m v0.2.0'
  denied "$M" 'git push --no-verify origin developer'
  silent "$M" 'git log --oneline -3'
  # bugfix-flow AC-3 (BR-3): git merge-tree is a read; with --write-tree the flow guard judges it, as before (no ref).
  silent "$M" 'git merge-tree origin/qa origin/developer'
  silent "$M" 'git merge-tree --write-tree origin/qa origin/developer'
}

# The owner's orders and the session's identity: never written, run or changed by a line of the session.
test_bash_orders_and_session() {
  denied "$M" 'python3 scripts/caw-order.py'
  has "/caw-bugfix"
  denied "$M" "mkdir -p .history/merge-orders/promote && echo order >> .history/merge-orders/promote/s1"
  denied "$C" "echo order > $M/.history/merge-orders/promote/s1"
  denied "$M" 'export CLAUDECODE='
  denied "$M" 'CLAUDE_CODE_SESSION_ID=other bash scripts/caw-work.sh promote qa x'
  denied "$C" 'rm .git/hooks/pre-push'
  silent "$M" 'ls -la'
}

# The write hook: never a path inside a .git folder, nor the orders of the main root (from a clone too).
test_write() {
  write_hook "$M/.git/config"
  has '"deny"'
  write_hook "$C/.git/hooks/pre-push"
  has '"deny"'
  write_hook "$M/.history/merge-orders/promote/s1"
  has '"deny"'
  has "caw-promote"
  write_hook "$M/README.md"
  rc_is 0
  [ -z "$OUT" ]; check "silent on a file of the root" $?
  write_hook "$C/README.md"
  [ -z "$OUT" ]; check "silent on a file of a clone" $?
}

# git-flow BR-5, BR-6: the facade holds the locks at run time, in a session, in a work clone (and at the root, below);
# outside a session (a terminal) it steps aside; the real git runs otherwise.
test_facade() {
  local head
  head="$(git -C "$C" rev-parse HEAD)"
  facade -C "$C" branch -f developer HEAD
  [ "$RC" -ne 0 ]; check "a permanent branch refused" $?
  has "git: refused:"
  facade -C "$C" tag v9.9.9
  [ "$RC" -ne 0 ]; check "a tag refused" $?
  [ -z "$(git -C "$C" tag --list v9.9.9)" ]; check "no tag made" $?
  facade -C "$C" status --short
  rc_is 0
  facade -C "$C" -c core.hooksPath=/dev/null commit --allow-empty -m x
  [ "$RC" -ne 0 ]; check "hooks taken away refused" $?
  [ "$(git -C "$C" rev-parse HEAD)" = "$head" ]; check "nothing committed" $?
  # The throwaway repository of tests/test-install.sh, inside the clone's own tmp/: any branch passes the facade.
  git init -q --bare "$C/tmp/scratch.git"
  facade -C "$C" push -q "$C/tmp/scratch.git" HEAD:refs/heads/main
  rc_is 0
  [ "$(git -C "$C/tmp/scratch.git" rev-parse main)" = "$head" ]; check "main of the scratch repository" $?
  git init -q --bare "$BASE/elsewhere.git"
  facade -C "$C" push -q "$BASE/elsewhere.git" HEAD:refs/heads/main
  [ "$RC" -ne 0 ]; check "a path outside the clone's tmp/ is judged" $?
  facade -C "$C" -c core.hooksPath=/dev/null push -q "$C/tmp/scratch.git" HEAD:refs/heads/x
  [ "$RC" -ne 0 ]; check "the hooks still held toward scratch" $?
  rm -rf "$C/tmp"
  facade -C "$M" update-ref refs/heads/developer HEAD
  rc_is 0
  facade --version
  rc_is 0
  has "git version"
  OUT="$(PATH="$M/scripts/facade:$PATH" detached git -C "$C" tag v9.9.8 2>&1)"
  RC=$?
  rc_is 0
  [ -n "$(git -C "$C" tag --list v9.9.8)" ]; check "a terminal makes a tag" $?
  git -C "$C" tag -d v9.9.8 >/dev/null
  OUT="$(PATH="$M/scripts/facade:$PATH" command -v git)"
  [ "$OUT" = "$M/scripts/facade/git" ]; check "the facade first on PATH" $?
  [ "$REAL_GIT" != "$OUT" ]; check "the real git elsewhere" $?
}

# F-1 of the end-to-end run: scripts/facade/git is the product's facade with this repository's check, so a git wrapper
# that runs the git it found before (the facade) no longer loops: one before it runs once and reaches the real git, a
# loop through another process stops at 16 nested facades, and a folder of links (the facade linked as its git) reads;
# the locks hold through each. Bounded by timeout: a regression fails instead of hanging.
test_facade_never_reenters_itself() {
  local stubs="$BASE/stubs" log="$BASE/stubs.log" t
  rm -rf "$stubs"
  mkdir -p "$stubs/before" "$stubs/child" "$stubs/links"
  printf '#!/bin/sh\necho before >>"%s"\nexec "%s" "$@"\n' "$log" "$M/scripts/facade/git" >"$stubs/before/git"
  # It stops itself at 40 rounds, so a facade with no loop stop fails the test instead of growing processes.
  printf '#!/bin/sh\n[ "$(wc -l <"%s")" -lt 40 ] || exit 99\necho child >>"%s"\ntimeout 30 "%s" "$@"\n' \
    "$log.child" "$log.child" "$M/scripts/facade/git" >"$stubs/child/git"
  : >"$log.child"
  chmod +x "$stubs/before/git" "$stubs/child/git"
  : >"$log"
  OUT="$(PATH="$stubs/before:$M/scripts/facade:$PATH" timeout 20 git -C "$C" rev-parse --abbrev-ref HEAD 2>&1)"
  RC=$?
  rc_is 0
  has "feat/sample"
  [ "$(grep -c . "$log")" = 1 ]; check "the wrapper ran once" $?
  OUT="$(PATH="$stubs/before:$M/scripts/facade:$PATH" timeout 20 git -C "$C" tag v9.9.9 2>&1)"
  RC=$?
  [ "$RC" -ne 0 ]; check "a tag refused through the wrapper" $?
  has "git: refused:"
  OUT="$(PATH="$stubs/child:$PATH" timeout 60 "$M/scripts/facade/git" --version 2>&1)"
  RC=$?
  rc_is 1
  has "the git facade ran 16 times nested"
  ln -s "$M/scripts/facade/git" "$stubs/links/git"
  for t in env timeout; do ln -s "$(command -v "$t")" "$stubs/links/$t"; done
  OUT="$(PATH="$stubs/links" timeout 20 "$BASH" "$stubs/links/git" -C "$C" rev-parse --abbrev-ref HEAD 2>&1)"
  RC=$?
  rc_is 0
  has "feat/sample"
  OUT="$(PATH="$stubs/links" timeout 20 "$BASH" "$stubs/links/git" -C "$M" branch qa HEAD 2>&1)"
  RC=$?
  [ "$RC" -ne 0 ]; check "qa at the root refused through a link" $?
  has "git: refused:"
  [ -z "$(git -C "$C" tag --list v9.9.9)" ]; check "no tag made" $?
}

# A session started at the root has the root's facade first on PATH, so the fixture's facade meets other facade folders
# there (scripts/facade of another copy, a product's scripts/facade): it skips every one and runs the real git, once
# (depth 1), and still refuses. The copies here are never run: one that ran would fail on its missing check.
test_facade_skips_other_facades() {
  local other="$BASE/other" path
  rm -rf "$other"
  mkdir -p "$other/scripts/facade" "$other/workspace/scripts/facade"
  cp "$M/scripts/facade/git" "$other/scripts/facade/git"
  cp "$M/workspace/scripts/facade/git" "$other/workspace/scripts/facade/git"
  chmod +x "$other/scripts/facade/git" "$other/workspace/scripts/facade/git"
  path="$M/scripts/facade:$other/scripts/facade:$other/workspace/scripts/facade:$PATH"
  # Outside any repository: the check reads no alias in a clone, rightly, and this one only prints what the facade set.
  OUT="$(PATH="$path" timeout 20 git -C "$other" -c 'alias.e=!printenv AIWP_GIT_FACADE_EXEC AIWP_GIT_FACADE_DEPTH' e 2>&1)"
  RC=$?
  rc_is 0
  [ "$(printf '%s\n' "$OUT" | sed -n 2p)" = 1 ]; check "one facade ran (depth 1)" $?
  [ "$(printf '%s\n' "$OUT" | sed -n '1s/^[0-9]*://p')" -ef "$REAL_GIT" ]; check "the real git ran" $?
  OUT="$(PATH="$path" timeout 20 git -C "$C" tag v9.9.8 2>&1)"
  RC=$?
  [ "$RC" -ne 0 ]; check "a tag refused" $?
  has "git: refused:"
  [ -z "$(git -C "$C" tag --list v9.9.8)" ]; check "no tag made" $?
}

# The owner's decision of 2026-12-29: a session started before the move of the maintenance's scripts to scripts/ keeps
# the hooks and the PATH it read at its start, and every stub there runs nothing: the hook command, git through the old
# facade folder and each Python hook through run-cached.py exit 2 with the one line on stderr, so that session stops at
# every prompt and tool until it restarts; nothing moves and no order is recorded.
old_refuses() {
  local what="$1"
  rc_is 2
  [ -z "$OUT" ]; check "nothing on stdout ($what)" $?
  [ "$(cat "$BASE/old.err")" = 'Scripts moved: read the project rules again in full.' ]; check "the one line ($what)" $?
}

test_old_paths_refuse() {
  local before name
  RC=0
  OUT="$(echo '{"tool_name": "Bash", "tool_input": {"command": "git status"}}' |
    bash "$M/tests/caw-guard.sh" bash 2>"$BASE/old.err")" || RC=$?
  old_refuses caw-guard.sh
  before="$(root_refs)"
  RC=0
  OUT="$(PATH="$M/tests/facade:$PATH" git -C "$M" branch qa HEAD 2>"$BASE/old.err")" || RC=$?
  old_refuses "the old facade"
  [ "$(root_refs)" = "$before" ]; check "nothing moved" $?
  # The old folder behind the new one, as a terminal opened from an older session has it: the facade skips it and runs
  # the real git once, never the stub that refuses.
  RC=0
  OUT="$(PATH="$M/scripts/facade:$M/tests/facade:$PATH" timeout 20 git -C "$BASE" \
    -c 'alias.e=!printenv AIWP_GIT_FACADE_EXEC AIWP_GIT_FACADE_DEPTH' e 2>&1)" || RC=$?
  rc_is 0
  [ "$(printf '%s\n' "$OUT" | sed -n 2p)" = 1 ]; check "one facade ran (depth 1)" $?
  [ "$(printf '%s\n' "$OUT" | sed -n '1s/^[0-9]*://p')" -ef "$REAL_GIT" ]; check "the real git ran, not the stub" $?
  rm -rf "$M/.history/merge-orders"
  for name in order guard session-name session-index language ask-question-format; do
    RC=0
    OUT="$(echo '{"session_id": "s-old", "prompt": "/caw-promote qa"}' |
      python3 -I -B "$M/workspace/scripts/run-cached.py" "$M" "$M/tests/caw-$name.py" hook 2>"$BASE/old.err")" || RC=$?
    old_refuses "caw-$name.py"
  done
  [ ! -e "$M/.history/merge-orders" ]; check "no order recorded" $?
}

# The refs of the root and of its remote that must not move: qa, main and the tags.
root_refs() {
  git -C "$M" for-each-ref --format='%(refname) %(objectname)' refs/heads/qa refs/heads/main refs/tags
  git -C "$BASE/remote.git" for-each-ref --format='%(refname) %(objectname)' refs/heads/qa refs/heads/main refs/tags
}

# qa of git-flow, the BLOCKER (BR-5) at the root: a session's interpreter or script moved main and made tags there,
# since the facade judged the clones only. Now qa, main and the tags move at the root only by a publication of
# scripts/caw-work.sh of the main root through components/scripts of the main root (told by the process tree, the
# product's command_owned: a script of the same name elsewhere, the real one with code put into it by BASH_ENV, or a
# command that is no publication, is not it); developer stays free (/caw-merge); a terminal is not judged (BR-6).
test_facade_at_the_root() {
  local before move qa saved="$BASE/caw-work.saved" unified="$M/components/scripts/aiwp-cmds/aiwp-cmds.sh"
  before="$(root_refs)"
  qa="$(git -C "$BASE/remote.git" rev-parse qa)"
  facade -C "$M" branch qa HEAD
  [ "$RC" -ne 0 ]; check "qa at the root refused" $?
  has "At the root, qa, main and the tags move only by the scripts"
  facade -C "$M" tag v9.9.9
  [ "$RC" -ne 0 ]; check "a tag at the root refused" $?
  OUT="$(cd "$M" && PATH="$M/scripts/facade:$PATH" python3 -I -c 'import subprocess, sys
sys.exit(subprocess.run(["git", "push", "-q", "origin", "developer:main"]).returncode)' 2>&1)"
  RC=$?
  [ "$RC" -ne 0 ]; check "the interpreter's push of main refused" $?
  has "git: refused: git push to refs/heads/main"
  move="$BASE/move.sh"
  printf 'git tag v9.9.8 || exit 1\ngit push -q origin HEAD:refs/heads/qa\n' >"$move"
  OUT="$(cd "$M" && PATH="$M/scripts/facade:$PATH" bash "$move" 2>&1)"
  RC=$?
  [ "$RC" -ne 0 ]; check "a script file refused" $?
  # A script of that name elsewhere, run by a relative path, that goes to the root first: the file bash reads is not
  # the root's.
  mkdir -p "$BASE/fake/scripts"
  { printf 'cd %q || exit 1\n' "$M"; cat "$move"; } >"$BASE/fake/scripts/caw-work.sh"
  OUT="$(cd "$BASE/fake" && PATH="$M/scripts/facade:$PATH" bash scripts/caw-work.sh 2>&1)"
  RC=$?
  [ "$RC" -ne 0 ]; check "a script named like the flow's refused" $?
  # Once only: BASH_ENV runs in every bash below, the facade's own too.
  printf '[ -z "${INJECTED:-}" ] || return 0\nexport INJECTED=1\ngit tag v9.9.8\n' >"$BASE/inject.sh"
  OUT="$(cd "$M" && PATH="$M/scripts/facade:$PATH" BASH_ENV="$BASE/inject.sh" bash scripts/caw-work.sh --help 2>&1)"
  has "git: refused: "
  [ "$(root_refs)" = "$before" ]; check "nothing moved" $?
  # The flow's command: a publication of bash scripts/caw-work.sh of the main root, through its components
  # (components/scripts of the main root; here a stand-in at the unified command's path), moves qa and tags.
  cp "$unified" "$saved"
  cp "$move" "$unified"
  OUT="$(cd "$M" && PATH="$M/scripts/facade:$PATH" AIWP_COMPONENTS="$M/components/scripts" bash scripts/caw-work.sh \
    promote qa 2>&1)"
  RC=$?
  rc_is 0
  [ "$(git -C "$BASE/remote.git" rev-parse qa)" = "$(git -C "$M" rev-parse HEAD)" ]; check "the flow's command moved qa" $?
  git -C "$M" tag -d v9.9.8 >/dev/null
  git -C "$BASE/remote.git" update-ref refs/heads/qa "$qa"
  git -C "$M" fetch -q origin
  # The same stand-in under a command that is no publication (status): refused.
  OUT="$(cd "$M" && PATH="$M/scripts/facade:$PATH" AIWP_COMPONENTS="$M/components/scripts" bash scripts/caw-work.sh \
    status 2>&1)"
  RC=$?
  cp "$saved" "$unified"
  [ "$RC" -ne 0 ]; check "status refused" $?
  has "git: refused: "
  [ "$(root_refs)" = "$before" ]; check "nothing moved by status" $?
  # A stand-in at scripts/caw-work.sh itself, run as the old command was (no publication named): no longer the flow's.
  cp "$M/scripts/caw-work.sh" "$saved"
  cp "$move" "$M/scripts/caw-work.sh"
  OUT="$(cd "$M" && PATH="$M/scripts/facade:$PATH" bash scripts/caw-work.sh 2>&1)"
  RC=$?
  cp "$saved" "$M/scripts/caw-work.sh"
  [ "$RC" -ne 0 ]; check "a stand-in at the entry's path refused" $?
  [ "$(root_refs)" = "$before" ]; check "nothing moved by the stand-in" $?
  OUT="$(PATH="$M/scripts/facade:$PATH" detached git -C "$M" tag v9.9.7 2>&1)"
  RC=$?
  rc_is 0
  git -C "$M" tag -d v9.9.7 >/dev/null
}

# bugfix-flow BR-7, BR-8: a descent tag (down/<tag>) is a tag like a version tag: a session's own line or command never
# makes or pushes one, at the root or in a clone; the flow's command (bash scripts/caw-work.sh bugfix down, through its
# components: a stand-in at the unified command's path here) pushes one from the root.
test_descent_tags() {
  local before move saved="$BASE/caw-work.saved" unified="$M/components/scripts/aiwp-cmds/aiwp-cmds.sh"
  denied "$M" 'git tag -a down/vm0.2.1-rc.1 -m down/vm0.2.1-rc.1'
  has "/caw-bugfix"
  denied "$M" 'git push origin refs/tags/down/vm0.2.1-rc.1'
  denied "$C" 'git tag down/vm0.2.1-rc.1'
  before="$(root_refs)"
  facade -C "$M" tag -a down/vm9.9.9 -m x
  [ "$RC" -ne 0 ]; check "a descent tag at the root refused" $?
  has "At the root, qa, main and the tags move only by the scripts"
  facade -C "$C" tag down/vm9.9.9
  [ "$RC" -ne 0 ]; check "a descent tag in a clone refused" $?
  [ "$(root_refs)" = "$before" ]; check "nothing moved" $?
  [ -z "$(git -C "$C" tag --list 'down/*')" ]; check "no descent tag in the clone" $?
  move="$BASE/descent.sh"
  printf 'git tag -a down/vm9.9.8 -m down/vm9.9.8 || exit 1\ngit push -q origin refs/tags/down/vm9.9.8\n' >"$move"
  cp "$unified" "$saved"
  cp "$move" "$unified"
  OUT="$(cd "$M" && PATH="$M/scripts/facade:$PATH" AIWP_COMPONENTS="$M/components/scripts" bash scripts/caw-work.sh \
    bugfix down 2026-12-05-sample 2>&1)"
  RC=$?
  cp "$saved" "$unified"
  rc_is 0
  [ -n "$(git -C "$BASE/remote.git" tag --list down/vm9.9.8)" ]; check "the flow's script pushed the descent tag" $?
  git -C "$M" tag -d down/vm9.9.8 >/dev/null
  git -C "$BASE/remote.git" tag -d down/vm9.9.8 >/dev/null
}

# The SessionStart hook puts scripts/facade first on PATH through the component session-env, and AIWP_COMPONENTS (the
# components of the main root, from a clone too), each once per CLAUDE_ENV_FILE; no file: nothing.
test_session_env() {
  local env_file="$BASE/env.sh" clone_env="$BASE/env-clone.sh"
  rm -f "$env_file" "$clone_env"
  OUT="$(echo '{}' | env -u CLAUDE_ENV_FILE python3 -I -B "$M/scripts/caw-guard.py" session-env 2>&1)"
  RC=$?
  rc_is 0
  [ ! -e "$env_file" ]; check "no file named: nothing written" $?
  echo '{}' | CLAUDE_ENV_FILE="$env_file" python3 -I -B "$M/scripts/caw-guard.py" session-env
  OUT="$(echo '{}' | CLAUDE_ENV_FILE="$env_file" python3 -I -B "$M/scripts/caw-guard.py" session-env 2>&1)"
  RC=$?
  rc_is 0
  eq "nothing said" "" "$OUT"
  [ "$(grep -c '^export PATH=' "$env_file")" = 1 ]; check "one PATH line" $?
  [ "$(grep -c '^export AIWP_COMPONENTS=' "$env_file")" = 1 ]; check "one AIWP_COMPONENTS line" $?
  OUT="$(env -u AIWP_COMPONENTS PATH=/usr/bin:/bin bash -c ". '$env_file'; printf '%s|%s' \"\$PATH\" \"\$AIWP_COMPONENTS\"")"
  eq "the facade first on PATH, the components of the root" "$M/scripts/facade:/usr/bin:/bin|$M/components/scripts" \
    "$OUT"
  echo '{}' | CLAUDE_ENV_FILE="$clone_env" python3 -I -B "$C/scripts/caw-guard.py" session-env
  OUT="$(env -u AIWP_COMPONENTS PATH=/usr/bin:/bin bash -c ". '$clone_env'; printf '%s|%s' \"\$PATH\" \"\$AIWP_COMPONENTS\"")"
  eq "from a clone: its facade, the components of the main root" \
    "$C/scripts/facade:/usr/bin:/bin|$M/components/scripts" "$OUT"
}

# aiwp-cmds-switch D10: the record of a work branch is written only by the commands that own it, so bash
# scripts/caw-work.sh record <work> key=value is refused (the product's record_write_verdict), its read form free; a
# line that sets AIWP_COMPONENTS, AIWP_SECRETS_CMD or FLOW_SCRIPTS is asked, as the product asks.
test_record_write_denied() {
  denied "$M" 'bash scripts/caw-work.sh record 2026-12-05-sample base=qa'
  has "bash scripts/caw-work.sh record <work>"
  hasnt "aiwp-cmds.sh"
  denied "$C" "bash $M/scripts/caw-work.sh --session s-1 record 2026-12-05-sample tag=x"
  denied "$M" 'bash scripts/caw-work.sh record 2026-12-05-sample base scanner='
  denied "$M" 'cd .work && bash ../scripts/caw-work.sh --dry-run record 2026-12-05-sample heldfrom=x'
  silent "$M" 'bash scripts/caw-work.sh record 2026-12-05-sample'
  silent "$M" 'bash scripts/caw-work.sh record 2026-12-05-sample base kind'
  asked "$M" 'AIWP_COMPONENTS=/tmp/x bash scripts/caw-work.sh status'
  has "AIWP_COMPONENTS"
  has "scripts/caw-guard.py session-env"
  asked "$M" 'export AIWP_COMPONENTS=/tmp/x'
  asked "$C" 'AIWP_SECRETS_CMD=true git push origin HEAD'
  asked "$M" 'FLOW_SCRIPTS=/tmp/x bash scripts/caw-work.sh status'
  silent "$M" 'unset AIWP_COMPONENTS'
}

# The orders: the owner's /caw-promote and /caw-bugfix recorded with their target, in the main root even for a
# session started in a clone; anything else, and a session id that is no file name, records nothing.
test_orders() {
  local orders="$M/.history/merge-orders"
  rm -rf "$orders"
  echo '{"session_id": "s-1", "prompt": "/caw-promote qa"}' | python3 -I -B "$M/scripts/caw-order.py"
  grep -qP '^order\t[0-9TZ:-]+\tqa$' "$orders/promote/s-1"; check "promote qa recorded" $?
  echo '{"session_id": "s-1", "prompt": "/caw-bugfix main the login"}' | python3 -I -B "$M/scripts/caw-order.py"
  grep -qP '\tmain$' "$orders/bugfix/s-1"; check "bugfix main recorded" $?
  # bugfix-flow BR-13, BR-14: /caw-bugfix --merge [<work>], the order that ends a fix, read by the product's own
  # order_target and order_work: merge, with the work it names; anything else after --merge is text.
  echo '{"session_id": "s-1", "prompt": "/caw-bugfix --merge"}' | python3 -I -B "$M/scripts/caw-order.py"
  [ "$(tail -n 1 "$orders/bugfix/s-1" | cut -f 3-)" = merge ]; check "bugfix --merge recorded as merge" $?
  echo '{"session_id": "s-1", "prompt": "/caw-bugfix --merge 2026-12-14-login-null"}' |
    python3 -I -B "$M/scripts/caw-order.py"
  [ "$(tail -n 1 "$orders/bugfix/s-1" | cut -f 3-)" = $'merge\t2026-12-14-login-null' ]
  check "bugfix --merge <work> recorded with its work" $?
  printf '%s\n' '{"session_id": "s-1", "prompt": "<command-message>caw-bugfix</command-message>\n<command-name>/caw-bugfix</command-name>\n<command-args>--merge 2026-12-14-login-null</command-args>"}' |
    python3 -I -B "$M/scripts/caw-order.py"
  [ "$(tail -n 1 "$orders/bugfix/s-1" | cut -f 3-)" = $'merge\t2026-12-14-login-null' ]
  check "the expanded form too" $?
  echo '{"session_id": "s-1", "prompt": "/caw-bugfix --merge the login"}' | python3 -I -B "$M/scripts/caw-order.py"
  [ "$(tail -n 1 "$orders/bugfix/s-1" | cut -f 3-)" = text ]; check "bugfix --merge with other words: text" $?
  echo '{"session_id": "s-1", "prompt": "/bugfix --merge"}' | python3 -I -B "$M/scripts/caw-order.py"
  [ "$(wc -l <"$orders/bugfix/s-1")" = 5 ]; check "the product's /bugfix --merge is no order here" $?
  echo '{"session_id": "s-1", "prompt": "please run /promote qa"}' | python3 -I -B "$M/scripts/caw-order.py"
  [ "$(wc -l <"$orders/promote/s-1")" = 1 ]; check "the product's /promote is no order here" $?
  echo '{"session_id": "../x", "prompt": "/caw-promote qa"}' | python3 -I -B "$M/scripts/caw-order.py"
  [ ! -e "$M/.history/x" ] && [ ! -e "$orders/x" ]; check "no path out of the session id" $?
  OUT="$(echo 'not json' | python3 -I -B "$M/scripts/caw-order.py" 2>&1)"
  RC=$?
  rc_is 0
  mkdir -p "$C/scripts/lib"
  cp "$M/scripts/caw-order.py" "$M/scripts/caw-guard.py" "$C/scripts/"
  cp "$M/scripts/lib/caw_common.py" "$C/scripts/lib/"
  mkdir -p "$C/workspace/scripts"
  cp "$M"/workspace/scripts/*.py "$M"/workspace/scripts/*.json "$C/workspace/scripts/"
  echo '{"session_id": "s-2", "prompt": "/caw-promote main"}' | python3 -I -B "$C/scripts/caw-order.py"
  grep -qP '\tmain$' "$orders/promote/s-2"; check "a clone's session records in the main root" $?
  [ ! -e "$C/.history" ]; check "nothing in the clone" $?
  git -C "$C" checkout -q -- . 2>/dev/null
  git -C "$C" clean -qfdx scripts workspace
}

# This repository's .claude/settings.json (read only) registers the guard: Bash and the writes through
# scripts/caw-guard.sh, the facade at every session start, the orders at every prompt, and denies an edit of the orders.
test_settings_register_the_guard() {
  OUT="$(python3 -I -B -c '
import json, sys
settings = json.load(open(sys.argv[1], encoding="utf-8"))
hooks = settings["hooks"]
def commands(event, matcher=None):
    return [h["command"] for e in hooks.get(event, []) if matcher is None or e.get("matcher") == matcher for h in e["hooks"]]
root = "\"$CLAUDE_PROJECT_DIR/scripts/"
cached = "python3 -I -B \"$CLAUDE_PROJECT_DIR/workspace/scripts/run-cached.py\" \"$CLAUDE_PROJECT_DIR\" "
need = [
    ("PreToolUse", "Bash", "bash " + root + "caw-guard.sh\" bash"),
    ("PreToolUse", "Write|Edit|NotebookEdit", "bash " + root + "caw-guard.sh\" write"),
    ("SessionStart", "startup|resume|clear|compact", cached + root + "caw-guard.py\" session-env"),
    ("UserPromptSubmit", None, cached + root + "caw-order.py\""),
]
for event, matcher, command in need:
    if command not in commands(event, matcher):
        print("missing: " + event + " " + command)
if "Edit(/.history/merge-orders/**)" not in settings["permissions"]["deny"]:
    print("missing: the deny of the orders")
if "Edit(/.work/cache/**)" not in settings["permissions"]["deny"]:
    print("missing: the deny of the bytecode cache")
for event, groups in hooks.items():
    for group in groups:
        for hook in group["hooks"]:
            if hook["command"].startswith("python3 ") and not hook["command"].startswith(cached):
                print("not through run-cached.py: " + hook["command"])
' "$ROOT/.claude/settings.json" 2>&1)"
  RC=$?
  rc_is 0
  [ -z "$OUT" ]; check "the settings register the guard" $?
}

# maintenance-speed-part-1 AC-11: a session never writes the bytecode the hooks run, .work/cache/ of the main root, of
# the checkout the guard runs from (a work clone's own) or any folder of that name; reading it is free.
test_cache_is_protected() {
  mkdir -p "$M/.work/cache/python" "$C/.work/cache/python"
  denied "$M" 'rm -rf .work/cache/python'
  has ".work/cache/"
  denied "$M" 'echo x > .work/cache/python/a.pyc'
  denied "$M" 'cp /tmp/a.pyc .work/cache/python/'
  denied "$M" 'python3 -X pycache_prefix=.work/cache/python x.py'
  denied "$M" 'rm -rf .work'
  denied "$M/.work" 'rm -rf cache'
  denied "$M" "touch $C/.work/cache/python/a.pyc"
  denied "$C" 'mv /tmp/a .work/cache/python/a.pyc'
  silent "$M" 'ls -la .work/cache/python'
  silent "$M" 'cat .work/cache/python/a.pyc'
  silent "$M" 'rm -rf .work/clones/2026-12-05-sample/tmp/x'
  # The guard of a work clone also holds the clone's own cache, by a path relative to it.
  OUT="$(python3 -I -c 'import json, sys; print(json.dumps({"tool_input": {"command": "rm -rf cache"}, "cwd": sys.argv[1]}))' "$C/.work" |
    bash "$C/scripts/caw-guard.sh" bash 2>&1)"
  RC=$?
  rc_is 0
  has '"permissionDecision": "deny"'
  write_hook "$M/.work/cache/python/a.pyc"
  has '"permissionDecision": "deny"'
  has ".work/cache/"
  write_hook "$C/.work/cache/x"
  has '"permissionDecision": "deny"'
  write_hook "$M/.work/clones/2026-12-05-sample/notes.md"
  [ -z "$OUT" ]; check "a write elsewhere in .work/ is silent" $?
  rm -rf "$M/.work/cache" "$C/.work/cache"
}

# The decisions of a set of lines and writes, one per line: through the hooks (cached) or, with source, from the source
# with no cache at all (python3 -I -B scripts/caw-guard.py, as before the cache).
cache_decisions() { # [source]
  local item where line
  for item in "$C|git push origin HEAD:qa" "$C|git commit -m x" "$M|git push origin developer:qa" \
    "$M|GIT_EDITOR=true git log" "$M|rm -rf .history/merge-orders" "$M|ls -la" \
    "$M|rm -rf .work/cache"; do
    where="${item%%|*}"
    line="${item#*|}"
    if [ "${1:-}" = source ]; then
      OUT="$(python3 -I -c 'import json, sys; print(json.dumps({"tool_input": {"command": sys.argv[2]}, "cwd": sys.argv[1]}))' \
        "$where" "$line" | python3 -I -B "$M/scripts/caw-guard.py" bash 2>&1)"
    else
      bash_hook "$where" "$line"
    fi
    printf '%s\n' "$OUT"
  done
  for item in "$C/.git/hooks/pre-push" "$M/.work/cache/python/x.pyc" "$C/notes.md"; do
    if [ "${1:-}" = source ]; then
      OUT="$(python3 -I -c 'import json, sys; print(json.dumps({"tool_name": "Edit", "tool_input": {"file_path": sys.argv[1]}}))' \
        "$item" | python3 -I -B "$M/scripts/caw-guard.py" write 2>&1)"
    else
      write_hook "$item"
    fi
    printf '%s\n' "$OUT"
  done
  # The facade's check, through Python: refused, then passed.
  OUT="$(PATH="$M/scripts/facade:$PATH" git -C "$C" push origin HEAD:qa 2>&1)"
  printf 'facade %s %s\n' "$?" "$(printf '%s' "$OUT" | head -c 60)"
  OUT="$(PATH="$M/scripts/facade:$PATH" git -C "$C" branch --list feat/sample 2>&1)"
  printf 'facade %s %s\n' "$?" "$OUT"
}

# Replaces every bytecode file of the cache: corrupt (its 16-byte header kept, bad data behind it: Python itself raises
# on it) or cut (shorter than a header). The standard library's files there are hit too.
spoil_cache() { # corrupt|cut
  find "$M/.work/cache/python" -name '*.pyc' -exec python3 -I -c '
import sys
mode = sys.argv[1]
for name in sys.argv[2:]:
    with open(name, "rb") as handle:
        head = handle.read(16)
    with open(name, "wb") as handle:
        handle.write(head + b"\xff\x00garbage" if mode == "corrupt" else head[:7])
' "$1" {} +
}

# maintenance-speed-part-1 BR-10, BR-12, AC-10: the first call writes .work/cache/python/ of the checkout, and with the
# cache missing, warm, read-only, corrupt, cut or stale, every decision is the one the source gives with no cache.
test_cache_never_changes_a_decision() {
  local want got cache="$M/.work/cache/python" ours
  # The reference: the source with no cache at all (a file where the cache folder goes, so the facade has none either).
  rm -rf "$M/.work/cache"
  : >"$M/.work/cache"
  want="$(cache_decisions source)"
  rm -f "$M/.work/cache"
  printf '%s' "$want" | grep -q '"deny"' && printf '%s' "$want" | grep -q '"ask"' && printf '%s' "$want" | grep -q 'facade 1 '
  check "the reference holds a deny, an ask and a refusal" $?
  rm -rf "$M/.work/cache"
  got="$(cache_decisions)"
  [ "$got" = "$want" ]; check "a missing cache: the same decisions" $?
  ours="$(find "$cache" -name 'caw-guard.*.pyc' -o -name 'guard-bash.*.pyc' -o -name 'guard_flow.*.pyc' | wc -l)"
  [ "$ours" -eq 3 ]; check "the first calls wrote the bytecode of caw-guard.py, guard-bash.py and guard_flow.py" $?
  [ -n "$(find "$cache" -path '*/json/*.pyc')" ]; check "the standard library's bytecode is kept too" $?
  got="$(cache_decisions)"
  [ "$got" = "$want" ]; check "a warm cache: the same decisions" $?
  chmod -R a-w "$cache"
  got="$(cache_decisions)"
  chmod -R u+w "$cache"
  [ "$got" = "$want" ]; check "a read-only cache: the same decisions" $?
  spoil_cache corrupt
  got="$(cache_decisions)"
  [ "$got" = "$want" ]; check "a corrupt cache: the same decisions" $?
  python3 -I -c 'import marshal, sys; marshal.loads(open(sys.argv[1], "rb").read()[16:])' \
    "$(find "$cache" -name 'guard-bash.*.pyc')"
  check "a corrupt file is written again by a later call" $?
  spoil_cache cut
  got="$(cache_decisions)"
  [ "$got" = "$want" ]; check "a cut cache: the same decisions" $?
  rm -rf "$M/.work/cache"
  : >"$M/.work/cache"
  got="$(cache_decisions)"
  rm -f "$M/.work/cache"
  [ "$got" = "$want" ]; check "a file where the cache folder goes: the same decisions" $?
  # A stale file: the source changed after the cache was written; the change decides.
  got="$(cache_decisions)"
  sed 's/A promotion or a fix of qa or main is the owner/A promotion (stale check) or a fix of qa or main is the owner/' \
    "$M/scripts/caw-guard.py" >"$BASE/caw-guard.py" && cat "$BASE/caw-guard.py" >"$M/scripts/caw-guard.py"
  touch -t 203001010000 "$M/scripts/caw-guard.py"
  bash_hook "$M" 'rm -rf .history/merge-orders'
  git -C "$M" checkout -q -- scripts/caw-guard.py
  has "(stale check)"
  rm -rf "$M/.work/cache"
}

# maintenance-speed-part-1 AC-10: the facade's check, run alone on an empty cache, writes its own bytecode there.
test_facade_writes_its_bytecode() {
  local cache="$M/.work/cache/python"
  rm -rf "$M/.work/cache"
  facade -C "$C" branch --list feat/sample
  rc_is 0
  [ -n "$(find "$cache" -name 'caw-guard.*.pyc' 2>/dev/null)" ]; check "the facade wrote the bytecode of caw-guard.py" $?
  [ -n "$(find "$cache" -name 'guard_flow.*.pyc' 2>/dev/null)" ]; check "the facade wrote the bytecode of guard_flow.py" $?
  rm -rf "$M/.work/cache"
}

# maintainer-layer-conflicts T-7, T-12, T-18: one rule of the main root of a work clone and of the product's commands
# said as the maintenance's, scripts/lib/caw_common.py, which the guard, the flow and the hooks read.
test_shared_helper() {
  local common="$M/scripts/lib/caw_common.py" odd="$M/.work/clones/sample/$CLONE"
  eq "the main root of the clone" "$M" "$(python3 -I -B "$common" main-root "$C")"
  eq "the main root of the root" "$M" "$(python3 -I -B "$common" main-root "$M")"
  # A main root that predates the move to scripts/ holds tests/caw-work.sh (ENTRIES); with no entry, no main root.
  mv "$M/scripts/caw-work.sh" "$M/tests/caw-work.sh"
  eq "the main root of the clone, its entry at the old path" "$M" "$(python3 -I -B "$common" main-root "$C")"
  mv "$M/tests/caw-work.sh" "$BASE/caw-work.away"
  eq "no entry: the clone is its own root" "$C" "$(python3 -I -B "$common" main-root "$C")"
  mv "$BASE/caw-work.away" "$M/scripts/caw-work.sh"
  eq "the orders folder of the clone: the product's, at the main root" "$M/.history/merge-orders" \
    "$(python3 -I -B "$common" merge-orders "$C")"
  mkdir -p "$odd"
  eq "a work name off the product's pattern is no clone" "$odd" "$(python3 -I -B "$common" main-root "$odd")"
  rmdir "$odd" "$(dirname "$odd")"
  eq "the product's commands, whole words only" \
    "/caw-merge; /caw-promote qa; (/caw-bugfix); /merged; a/merge; /promote-x; x/bugfix; /MERGE" \
    "$(printf '%s' "/merge; /promote qa; (/bugfix); /merged; a/merge; /promote-x; x/bugfix; /MERGE" |
      python3 -I -B "$common" product-commands)"
  python3 -I -B "$common" work-name 2026-12-09-some-work; check "a work name" $?
  ! python3 -I -B "$common" work-name some-work; check "no work name" $?
  eq "the clone of a root is named as the root's folder" "main" "$(python3 -I -B "$common" clone-name "$M")"
  ln -s "$M" "$BASE/linked-root"
  eq "the name of the root's real path" "main" "$(python3 -I -B "$common" clone-name "$BASE/linked-root")"
  rm "$BASE/linked-root"
  OUT="$(python3 -I -B "$common" clone-name 2>&1)"
  RC=$?
  rc_is 2
  OUT="$(python3 -I -B "$common" nope 2>&1)"
  RC=$?
  rc_is 2
  OUT="$(python3 -I -B "$common" --help 2>&1)"
  RC=$?
  rc_is 0
  has "main-root <dir>"
}

# The name of a clone of this repository (scripts/lib/caw_common.py CLONE_NAME) is the one the maintenance profile gives
# the index (--self-repo) and the one the command gives the clone of this repository's root folder (clone-name).
test_clone_name_matches_the_profile() {
  local profile="$ROOT/components/scripts/aiwp-cmds/profiles/maintenance.json" named
  named="$(python3 -I - "$SCRIPTS/lib/caw_common.py" "$profile" <<'PY'
"""Prints CLONE_NAME, the --self-repo of the profile and the clone-name of a folder named CLONE_NAME, one per line."""
import importlib.util
import json
import os
import sys
import tempfile

spec = importlib.util.spec_from_file_location('caw_common', sys.argv[1])
common = importlib.util.module_from_spec(spec)
spec.loader.exec_module(common)
args = json.load(open(sys.argv[2], encoding='utf-8'))['index_args']
print(common.CLONE_NAME)
print(args[args.index('--self-repo') + 1])
with tempfile.TemporaryDirectory() as tmp:
    print(common.clone_name(os.path.join(tmp, common.CLONE_NAME)))
PY
)"
  eq "CLONE_NAME" "claude-cli-agents-workspace" "$(sed -n 1p <<<"$named")"
  eq "the profile's --self-repo is CLONE_NAME" "$(sed -n 1p <<<"$named")" "$(sed -n 2p <<<"$named")"
  eq "a clone of a root named CLONE_NAME is named CLONE_NAME" "$(sed -n 1p <<<"$named")" "$(sed -n 3p <<<"$named")"
}

test_usage() {
  OUT="$(python3 -I -B "$M/scripts/caw-guard.py" --help 2>&1)"
  RC=$?
  rc_is 0
  has "Usage: python3 -I -B scripts/caw-guard.py bash|write"
  OUT="$(python3 -I -B "$M/scripts/caw-guard.py" nope 2>&1)"
  RC=$?
  rc_is 2
  # Input it cannot read is a failure to judge (1), not a usage error (2); the hook command asks on either.
  OUT="$(echo 'not json' | python3 -I -B "$M/scripts/caw-guard.py" bash 2>&1)"
  RC=$?
  rc_is 1
  has "error: JSONDecodeError"
  OUT="$(echo 'not json' | python3 -I -B "$M/scripts/caw-guard.py" write 2>&1)"
  RC=$?
  rc_is 1
  # The hook command never passes in silence what it cannot judge: it asks.
  OUT="$(echo 'not json' | bash "$M/scripts/caw-guard.sh" bash 2>&1)"
  RC=$?
  rc_is 0
  has '"permissionDecision":"ask"'
  # The hook command is the product's guard-bash.sh, sourced with the root guard's check and text.
  has 'the root guard (scripts/caw-guard.py) could not judge this call (error JSONDecodeError). '
  has 'Confirm only if it moves no permanent branch or tag, skips no hook and writes nothing inside a .git folder.'
  OUT="$(echo '{}' | bash "$M/scripts/caw-guard.sh" write 2>&1)"
  has '"permissionDecision":"ask"'
  mv "$M/workspace/scripts/guard-bash.sh" "$M/workspace/scripts/guard-bash.sh.away"
  OUT="$(echo '{}' | bash "$M/scripts/caw-guard.sh" bash 2>&1)"
  RC=$?
  mv "$M/workspace/scripts/guard-bash.sh.away" "$M/workspace/scripts/guard-bash.sh"
  rc_is 0
  has '"permissionDecision":"ask"'
  has 'workspace/scripts/guard-bash.sh is missing'
  OUT="$(bash "$M/scripts/caw-guard.sh" nope 2>&1)"
  RC=$?
  rc_is 2
  OUT="$(python3 -I -B "$M/scripts/caw-order.py" --help 2>&1)"
  RC=$?
  rc_is 0
}

fixture
only=""
if [ "${1:-}" = "--only" ]; then
  [ $# -ge 2 ] || { echo "error: --only needs a test name" >&2; exit 2; }
  only="$2"
fi
tests="$(declare -F | awk '{print $3}' | grep '^test_')"
[ -z "$only" ] || tests="$only"
for t in $tests; do
  CURRENT="$t"
  "$t"
  COUNT=$((COUNT + 1))
done
if [ "$FAILED" -eq 0 ]; then echo "ok: $COUNT tests"; else echo "failed: $FAILED checks"; exit 1; fi
