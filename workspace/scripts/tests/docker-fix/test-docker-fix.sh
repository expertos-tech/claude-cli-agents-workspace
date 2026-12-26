#!/usr/bin/env bash
# Tests scripts/docker-fix.sh (the work behind aiwp docker-fix) on throwaway workspaces: a custom/ repository with a
# local bare origin, on developer, holding the old custom/my-docker/ with fictitious stacks (postgres, redis), and a fake
# docker on PATH that records every call. No network, no real Docker. Covers my-dockers-folder AC-8 (recorded,
# committed alone, index check, pushed, no docker call), AC-9 (a second run adds nothing; each refusal leaves custom/
# unchanged; usage errors), AC-10 (the text of the request) and BR-5 and BR-6 (no remote, a file in the way, a core
# without the template, a commit index shape refuses). Run one test alone: --only <test_name>.
# shellcheck disable=SC2319  # check reads the status of the test right before it, on purpose
# shellcheck disable=SC2016  # the backticks of the expected lines are Markdown, never expanded
set -uo pipefail

repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd -P)"
FIX="$repo/scripts/docker-fix.sh"
INDEX="$repo/scripts/index.py"
NAME=docker-fix-my-dockers
REL="requests/to-do/$NAME.md"
work="$(mktemp -d "${TMPDIR:-/tmp}/docker-fix-tests.XXXXXX")"
trap 'chmod -R u+w "$work" 2>/dev/null; rm -rf "$work"' EXIT

export LC_ALL=C GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
export GIT_AUTHOR_NAME=fixture GIT_AUTHOR_EMAIL=fixture@example.com
export GIT_COMMITTER_NAME=fixture GIT_COMMITTER_EMAIL=fixture@example.com
unset CLAUDECODE AIWP_CUSTOM_DIR GIT_DIR GIT_WORK_TREE
REAL_PATH="$PATH"
FAILED=0
RUN=0
CURRENT=""
T=""
ws=""
custom=""
out=""
rc=0

check() { # description, status (0 = ok)
  if [ "$2" -ne 0 ]; then
    FAILED=$((FAILED + 1))
    echo "FAIL $CURRENT: $1 (rc=$rc out=[$out])"
  fi
}
has() { case "$out" in *"$1"*) ;; *) check "missing [$1]" 1 ;; esac; }
rc_is() { [ "$rc" -eq "$1" ]; check "rc $1" $?; }
cgit() { git -C "$custom" "$@"; }

# Everything of custom/ a refusal must leave as it was: HEAD, the branch, the remote's developer, every path git sees
# (untracked and ignored included) with the hash of each file.
snapshot() {
  cgit rev-parse HEAD
  cgit symbolic-ref -q HEAD || true
  git --git-dir="$T/origin.git" rev-parse -q --verify refs/heads/developer 2>/dev/null || true
  (cd "$custom" && find . -path ./.git -prune -o -type f -print | LC_ALL=C sort | while IFS= read -r f; do
    printf '%s %s\n' "$f" "$(git hash-object -- "$f")"
  done)
}

# A fresh workspace $T/ws whose custom/ (main and developer, pushed to $T/origin.git, checked out on developer) holds the
# old folder my-docker/ with the stacks named (each a compose.yaml with name: my-docker-<stack>, and an ignored .env),
# and its README.md; no stack named: the README alone. A fake docker on PATH logs to $T/docker.log.
fresh() {
  local stack
  T="$work/$CURRENT"
  ws="$T/ws"
  custom="$ws/custom"
  mkdir -p "$custom" "$T/bin"
  printf '#!/usr/bin/env bash\necho "docker $*" >>%q\nexit 0\n' "$T/docker.log" >"$T/bin/docker"
  chmod 755 "$T/bin/docker"
  export PATH="$T/bin:$REAL_PATH"
  git init -q -b main "$custom"
  printf '.env\nmy-docker/*/data/\n' >"$custom/.gitignore"
  mkdir -p "$custom/my-docker"
  printf '# My Docker\n' >"$custom/my-docker/README.md"
  for stack in "$@"; do
    mkdir -p "$custom/my-docker/$stack"
    printf 'name: my-docker-%s\nservices:\n  main:\n    image: %s:7\n' "$stack" "$stack" >"$custom/my-docker/$stack/compose.yaml"
    printf 'PASSWORD=example\n' >"$custom/my-docker/$stack/.env"
  done
  cgit add -A
  cgit commit -q -m "chore: the custom layer"
  cgit branch developer
  cgit symbolic-ref HEAD refs/heads/developer
  git init -q --bare "$T/origin.git"
  cgit remote add origin "$T/origin.git"
  cgit push -q origin main developer
}

# Runs docker-fix.sh on the workspace (or the arguments given), with its output in out and its exit code in rc.
run_fix() {
  rc=0
  if [ $# -eq 0 ]; then set -- "$ws"; fi
  out="$(bash "$FIX" "$@" 2>&1)" || rc=$?
}

# Prints field $1 of the request's entry in the index of custom/ as JSON.
field() {
  python3 -I -B "$INDEX" --root "$custom" show "request:$NAME" --json |
    python3 -I -c 'import json, sys; print(json.dumps(json.load(sys.stdin)["item"].get(sys.argv[1])))' "$1"
}

# my-dockers-folder AC-8: recorded in to-do (ready, one step of effort high), naming both stacks, one commit of only the
# file and its entry, index check passing, pushed to developer of the remote, and no docker call at all.
test_ac8_records_commits_and_pushes() {
  local before
  fresh postgres redis
  before="$(cgit rev-parse HEAD)"
  run_fix
  rc_is 0
  has "recorded: custom/$REL (request:$NAME, to-do); the stacks of custom/my-docker/ to move: postgres, redis"
  has "committed in custom/: "
  has "pushed: custom/ developer"
  has "next: in a Claude Code session of this workspace, /request $NAME moves the stacks and their data"
  [ "$(field status)" = '"to-do"' ]; check "AC-8: status to-do" $?
  [ "$(field ready)" = true ]; check "AC-8: ready true" $?
  [ "$(field focus)" = '"custom"' ]; check "AC-8: focus custom" $?
  [ "$(field type)" = '"fix"' ]; check "AC-8: type fix" $?
  [ "$(field steps)" = '[{"id": "step1", "profile": ["developer"], "model": "claude-opus-5-5", "effort": "high", "status": "pending"}]' ]
  check "AC-8: one step, developer, claude-opus-5-5, effort high (got $(field steps))" $?
  grep -qF '`postgres`: the folder `custom/my-docker/postgres/` and the compose project `my-docker-postgres` move to `custom/my-dockers/postgres/` and `my-dockers-postgres`.' "$custom/$REL"
  check "AC-8: the file names postgres" $?
  grep -qF '`redis`: the folder `custom/my-docker/redis/`' "$custom/$REL"; check "AC-8: the file names redis" $?
  ! grep -qF '{{stacks}}' "$custom/$REL"; check "AC-8: the mark is replaced" $?
  [ "$(cgit rev-parse HEAD~1)" = "$before" ]; check "AC-8: one new commit" $?
  [ "$(cgit log -1 --format=%s)" = "chore(requests): add $NAME" ]; check "AC-8: the commit's title" $?
  [ "$(cgit diff-tree --no-commit-id --name-only -r HEAD | tr '\n' ' ')" = "requests/index.json $REL " ]
  check "AC-8: the commit holds only the file and its entry" $?
  [ -z "$(cgit status --porcelain)" ]; check "AC-8: nothing left uncommitted" $?
  python3 -I -B "$INDEX" --root "$custom" check >/dev/null; check "AC-8: index check passes" $?
  python3 -I -B "$INDEX" --root "$custom" shape HEAD "request:$NAME" --add >/dev/null; check "AC-8: index shape --add" $?
  python3 -I -B "$repo/scripts/request-format.py" --root "$custom" "$NAME" >/dev/null
  check "AC-8: request-format.py accepts the request" $?
  [ "$(git --git-dir="$T/origin.git" rev-parse refs/heads/developer)" = "$(cgit rev-parse HEAD)" ]
  check "BR-5: developer of the remote holds the commit" $?
  [ "$(git --git-dir="$T/origin.git" rev-parse refs/heads/main)" = "$before" ]; check "BR-5: main of the remote unchanged" $?
  [ ! -e "$T/docker.log" ]; check "AC-8: the fake docker recorded no call" $?
  [ -f "$custom/my-docker/postgres/.env" ] && [ ! -e "$custom/my-dockers" ]; check "BR-5: no stack file touched" $?
}

# my-dockers-folder AC-9: run again, exit 0, nothing committed or written.
test_ac9_second_run_adds_no_commit() {
  local before
  fresh postgres redis
  run_fix
  before="$(snapshot)"
  run_fix
  rc_is 0
  has "already: request:$NAME is in to-do: custom/$REL; nothing written"
  [ "$(snapshot)" = "$before" ]; check "AC-9: custom/ unchanged, no commit added" $?
  # In doing on developer of custom/ (the request started): still already recorded, nothing written.
  python3 -I -B "$INDEX" --root "$custom" move "request:$NAME" doing >/dev/null
  cgit add -A requests && cgit commit -q -m "chore(requests): start $NAME"
  cgit push -q origin developer
  before="$(snapshot)"
  run_fix
  rc_is 0
  has "already: request:$NAME is in doing: custom/requests/doing/$NAME.md; nothing written"
  has "/request $NAME resumes it"
  [ "$(snapshot)" = "$before" ]; check "AC-9: in doing, custom/ unchanged, no commit added" $?
  [ ! -e "$T/docker.log" ]; check "AC-9: no docker call" $?
}

# my-dockers-folder AC-9: no old folder: exit 1, nothing to fix, custom/ unchanged.
test_ac9_no_legacy_folder() {
  local before
  fresh
  cgit rm -q -r my-docker && cgit commit -q -m "chore: no old folder"
  before="$(snapshot)"
  run_fix
  rc_is 1
  has "nothing to fix: no custom/my-docker/ in this workspace"
  [ "$(snapshot)" = "$before" ]; check "AC-9: custom/ unchanged" $?
}

# index-moves-in-branch AC-8: custom/ checked out on main: the request is recorded on developer of the remote, from a
# clone of custom/; the checkout gets no commit and stays on main, said by a line.
test_ac8_custom_on_main_records_on_developer() {
  local head
  fresh postgres
  cgit checkout -q main
  head="$(cgit rev-parse HEAD)"
  run_fix
  rc_is 0
  has "pushed: custom/ developer"
  has "checkout: custom/ is on main, not developer: it stays as it was"
  [ "$(git --git-dir="$T/origin.git" log -1 --format=%s refs/heads/developer)" = "chore(requests): add $NAME" ]
  check "AC-8: the commit on developer of the remote" $?
  [ "$(cgit rev-parse HEAD)" = "$head" ] && [ "$(cgit symbolic-ref --short HEAD)" = main ]
  check "AC-8: the checkout gets no commit, still on main" $?
  [ -z "$(ls -A "$ws/.work/index-moves" 2>/dev/null)" ]; check "AC-8: no clone of the moves left" $?
}

# index-moves-in-branch AC-8: requests/index.json changed and not committed in the checkout (another session's): the
# request is recorded on developer of the remote; the checkout, which cannot fast-forward over that change, keeps HEAD
# and files as they were. The failing case: the remote unreachable, exit 1, nothing written anywhere.
test_ac8_index_changed_records_on_the_remote() {
  local before
  fresh postgres
  mkdir -p "$custom/requests"
  printf '{"version": 1, "items": []}\n' >"$custom/requests/index.json"
  before="$(snapshot | sed 3d)"
  run_fix
  rc_is 0
  has "attention: the checkout of custom/ could not fast-forward to the pushed commit"
  [ "$(git --git-dir="$T/origin.git" log -1 --format=%s refs/heads/developer)" = "chore(requests): add $NAME" ]
  check "AC-8: the commit on developer of the remote" $?
  [ "$(snapshot | sed 3d)" = "$before" ]; check "AC-8: the checkout as it was" $?
  rm -rf "${T:?}"
  fresh postgres
  mv "$T/origin.git" "$T/away.git"
  before="$(snapshot)"
  run_fix
  rc_is 1
  has "could not be fetched"
  [ "$(snapshot)" = "$before" ]; check "AC-8: offline, custom/ unchanged" $?
  mv "$T/away.git" "$T/origin.git"
}

# my-dockers-folder AC-9: the request in dev while the old folder remains: exit 1, naming what it still holds.
test_ac9_request_in_dev() {
  local before
  fresh postgres redis
  run_fix
  python3 -I -B "$INDEX" --root "$custom" move "request:$NAME" dev >/dev/null
  cgit add -A requests && cgit commit -q -m "chore(requests): merged $NAME into developer"
  cgit push -q origin developer
  before="$(snapshot)"
  run_fix
  rc_is 1
  has "request:$NAME is already in dev (custom/requests/dev/$NAME.md), yet custom/my-docker/ remains, holding: README.md, postgres/.env, postgres/compose.yaml, redis/.env, redis/compose.yaml."
  [ "$(snapshot)" = "$before" ]; check "AC-9: custom/ unchanged" $?
}

# my-dockers-folder AC-9: an unknown option, no workspace or two: exit 2, custom/ unchanged.
test_ac9_usage_errors() {
  local before
  fresh postgres
  before="$(snapshot)"
  run_fix --force "$ws"
  rc_is 2
  has "unknown option: --force"
  run_fix "$ws" "$ws"
  rc_is 2
  run_fix ""
  [ "$rc" -ne 0 ]; check "an empty workspace argument fails" $?
  rc=0
  out="$(bash "$FIX" 2>&1)" || rc=$?
  rc_is 2
  has "the workspace is missing"
  run_fix --help
  rc_is 0
  has "Usage: bash scripts/docker-fix.sh <workspace>"
  [ "$(snapshot)" = "$before" ]; check "AC-9: custom/ unchanged" $?
}

# my-dockers-folder AC-10: the recorded request holds the Session line, every obligation of BR-7 and BR-8, and no line
# starting with / or * but the Session line.
test_ac10_request_text() {
  local phrase missing=""
  fresh postgres redis
  run_fix
  rc_is 0
  [ "$(sed -n 3p "$custom/$REL")" = '**Session:** rq-docker-fix | rq-my-dockers' ]; check "AC-10: the Session line" $?
  ! grep -nE '^[[:space:]]*/' "$custom/$REL"; check "AC-10: no line starts with /" $?
  [ "$(grep -cE '^[[:space:]]*\*' "$custom/$REL")" = 1 ]; check "AC-10: no line starts with * but the Session line" $?
  while IFS= read -r phrase; do
    [ -n "$phrase" ] || continue
    grep -qF -- "$phrase" "$custom/$REL" || missing="$missing [$phrase]"
  done <<'PHRASES'
Per stack, in this order
Whether the old project `my-docker-<stack>` is running (active) or not (stopped)
the named volumes
compose derived from the project (`my-docker-<stack>_<volume>`)
`name:`, `container_name`, labels, paths, the stacks' `README.md`, `custom/projects.md`
volume with its own `name:` or `external: true` is not derived from the project
on a work branch of `custom/` opened by the product's flow of `custom/`
renamed to `my-dockers/` with its history
`name: my-dockers-<stack>`
the line `my-dockers/*/data/` added to
with the old line `my-docker/*/data/` kept
the copy of main made again
stop only, never down or rm
each derived
volume copied into `my-dockers-<stack>_<volume>`, created before any start with the labels compose expects
owners and modes kept
checked equal (the same files, bytes, owners and modes)
every file git does not track in
(`.env`, `data/`, any other) moved to `custom/my-dockers/<stack>/`
its images pulled, then started by `/my-docker`
a failed pull starts it with the local
the failure named
A stack that was stopped stays stopped.
`bash scripts/my-docker.sh status` shows each active stack `up` in `my-dockers-<stack>`
`docker volume ls` still lists every old volume
The Execution block records each stack as carried, started, or
No promotion
Nothing of the person's data is deleted
no old volume, container, network or image
no `.env` or `data/` file
the folder `custom/my-docker/` goes only when empty
Nothing is overwritten
holding content this request did not carry
stops the fix for that stack, with the reason, and the other stacks go on
a volume driver other than `local`, too little free disk for the copy, a copy that differs, a stack in both folders,
a volume another project uses
checked before the stack's old project stops when it can be
its old containers started again if they ran
its files kept in, or moved back to,
the partial new volume kept and named
PHRASES
  [ -z "$missing" ]; check "AC-10: obligations missing:$missing" $?
}

# BR-5: no remote: recorded and committed, an attention: line, exit 0.
test_br5_no_remote_is_an_attention_line() {
  fresh postgres
  cgit remote remove origin
  run_fix
  rc_is 0
  has "attention: custom/ has no remote: the commit stays in custom/"
  [ "$(cgit log -1 --format=%s)" = "chore(requests): add $NAME" ]; check "BR-5: committed" $?
}

# BR-5: an old folder with no stack: recorded, its stack line saying so.
test_br5_no_stack_is_recorded() {
  fresh
  run_fix
  rc_is 0
  has "the stacks of custom/my-docker/ to move: none"
  grep -qF -- '- none: no folder of `custom/my-docker/` holds a `compose.yaml`' "$custom/$REL"
  check "BR-5: the stack line says none" $?
}

# BR-6: a file already at the request's path, not in the index: exit 1, never overwritten, custom/ unchanged.
test_br6_file_in_the_way() {
  local before
  fresh postgres
  mkdir -p "$custom/requests/to-do"
  printf 'mine\n' >"$custom/$REL"
  before="$(snapshot)"
  run_fix
  rc_is 1
  has "custom/$REL exists and is not in the index: it is never overwritten"
  [ "$(snapshot)" = "$before" ]; check "BR-6: custom/ unchanged" $?
}

# BR-6: a core with no template does not know the new name: exit 1, naming aiwp update, custom/ unchanged.
test_br6_core_without_template() {
  local before
  fresh postgres
  mkdir -p "$T/core"
  cp -R "$repo/scripts" "$T/core/scripts"
  before="$(snapshot)"
  rc=0
  out="$(bash "$T/core/scripts/docker-fix.sh" "$ws" 2>&1)" || rc=$?
  rc_is 1
  has "this core has no templates/docker-fix-request.md: it does not know custom/my-dockers/ yet; run aiwp update first"
  [ "$(snapshot)" = "$before" ]; check "BR-6: custom/ unchanged" $?
}

# BR-6: a commit index shape refuses (a core whose index.py refuses every shape): exit 1, the file and the entry put
# back, custom/ as it was, nothing pushed.
test_br6_shape_refused_puts_custom_back() {
  local before
  fresh postgres
  mkdir -p "$T/core"
  cp -R "$repo/scripts" "$T/core/scripts"
  cp -R "$repo/templates" "$T/core/templates"
  mv "$T/core/scripts/index.py" "$T/core/scripts/index_real.py"
  cat >"$T/core/scripts/index.py" <<'PY'
"""Test double of index.py: refuses every shape, runs the real script for the rest."""
import os
import sys

if 'shape' in sys.argv:
    print('refused: the test refuses every shape', file=sys.stderr)
    sys.exit(1)
real = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'index_real.py')
os.execv(sys.executable, [sys.executable, '-I', '-B', real, *sys.argv[1:]])
PY
  before="$(snapshot)"
  rc=0
  out="$(bash "$T/core/scripts/docker-fix.sh" "$ws" 2>&1)" || rc=$?
  rc_is 1
  has "refused: the test refuses every shape"
  has "the commit of custom/$REL and its entry was refused (above); custom/ is as it was"
  [ "$(snapshot)" = "$before" ]; check "BR-6: custom/ as it was, nothing pushed" $?
  [ ! -e "$custom/requests" ]; check "BR-6: the folders it made are gone" $?
}

# Runs every test_* function (or the one given with --only) in a subshell.
main() {
  local only="" name before rc_test
  if [ "${1:-}" = "--only" ]; then only="${2:-}"; fi
  for name in $(declare -F | awk '{print $3}' | grep '^test_'); do
    [ -z "$only" ] || [ "$name" = "$only" ] || continue
    CURRENT="$name"
    RUN=$((RUN + 1))
    before="$FAILED"
    FAILED=0
    (
      "$name"
      exit "$FAILED"
    )
    rc_test=$?
    FAILED=$((before + rc_test))
    if [ "$rc_test" -eq 0 ]; then echo "ok $name"; else echo "FAILED $name ($rc_test checks)"; fi
  done
  [ "$RUN" -gt 0 ] || { echo "no test named ${only:-?}"; exit 2; }
  echo "docker-fix tests: $RUN run, $FAILED failed checks"
  [ "$FAILED" -eq 0 ] && echo "suite ok: docker-fix"
  [ "$FAILED" -eq 0 ]
}

main "$@"
