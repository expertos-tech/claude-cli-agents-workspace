#!/usr/bin/env bash
# Tests of the playground (scripts/playground.py through scripts/aiwp-cmds.sh playground), end to end in a throwaway
# workspace: the official sources are a mirror on disk with fake runtimes and their real checksums (fixtures.py,
# through AIWP_PLAYGROUND_MIRROR), docker compose config a fake docker (AIWP_PLAYGROUND_DOCKER), and the docker of PATH
# a stub that answers nothing, so close and the gate's _destroy-copies never reach the real Docker. Nothing is
# downloaded; the processes started are fake servers on 127.0.0.1, stopped by the tests.
# Run: bash scripts/tests/playground/test-playground.sh [--only <test_name>]
# check takes the status of the test right before it on purpose: SC2319 does not apply.
# shellcheck disable=SC2319
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPTS="$(cd "$HERE/../.." && pwd)"
PY3="$(command -v python3)"
BASE="$(cd "$(mktemp -d "${TMPDIR:-/tmp}/playground-tests.XXXXXX")" && pwd -P)"
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.com GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.com
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE CLAUDECODE
FAILED=0
COUNT=0
OUT=""
RC=0
CURRENT=""
R=""
W="2026-11-30-try-shop"

# Stops whatever a test left running from the throwaway workspaces, then removes them.
cleanup() {
  local folder
  for folder in "$BASE"/ws.*/tmp/playground/*/*/; do
    [ -d "$folder" ] && "$PY3" -I "$SCRIPTS/playground.py" stop --root "${folder%/tmp/playground/*}" --folder "$folder" >/dev/null 2>&1
  done
  rm -rf "$BASE"
}
trap cleanup EXIT

check() { # description, status (0 = ok)
  if [ "$2" -ne 0 ]; then
    FAILED=$((FAILED + 1))
    echo "FAIL $CURRENT: $1 (rc=$RC out=[$OUT])"
  fi
}
has() { case "$OUT" in *"$1"*) ;; *) check "missing [$1]" 1 ;; esac; }
hasnt() { case "$OUT" in *"$1"*) check "unexpected [$1]" 1 ;; esac; }
rc_is() { [ "$RC" -eq "$1" ]; check "rc $1" $?; }
absent() { [ ! -e "$1" ]; check "absent: $1" $?; }
present() { [ -e "$1" ]; check "present: $1" $?; }

# The fixtures once: the mirror, the fake docker of compose config, the projects.
"$PY3" -I "$HERE/fixtures.py" "$BASE/fx" || { echo "error: the fixtures could not be built" >&2; exit 1; }
mkdir -p "$BASE/stub"
printf '#!/bin/sh\nexit 0\n' >"$BASE/stub/docker"
chmod 755 "$BASE/stub/docker"
export PATH="$BASE/stub:$PATH"
export AIWP_PLAYGROUND_MIRROR="file://$BASE/fx/mirror" AIWP_PLAYGROUND_DOCKER="$BASE/fx/bin/docker"
export AIWP_PLAYGROUND_PLATFORM=linux-x64 AIWP_PLAYGROUND_OS_RELEASE="$BASE/fx/os-release" AIWP_PLAYGROUND_WAIT=15

# A fresh workspace with the scripts, two clones of the work W (shop and site, as open leaves them) and the final
# stack projects/site.
fixture() {
  R="$BASE/ws.$CURRENT"
  rm -rf "$R"
  mkdir -p "$R/scripts/lib" "$R/projects" "$R/tmp/work/$W"
  cp "$SCRIPTS/aiwp-cmds.sh" "$SCRIPTS/playground.py" "$SCRIPTS/agent-copy.py" "$SCRIPTS/docker-network.py" "$R/scripts/"
  cp "$SCRIPTS/lib/projects.sh" "$R/scripts/lib/"
  local name
  for name in shop site; do
    repo "$R/tmp/work/$W/$name" "$name"
    git -C "$R/tmp/work/$W/$name" config aiwp.branch feat/try-shop
    git -C "$R/tmp/work/$W/$name" config aiwp.base developer
  done
  repo "$R/projects/site" site
}

# A git repo at $1 holding the fixture project $2 (its compose.json written for that folder).
repo() {
  "$PY3" -I - "$1" "$2" "$BASE/fx/projects/$2" <<'PY'
import json, shutil, sys
from pathlib import Path
dest, source = Path(sys.argv[1]), Path(sys.argv[3])
shutil.copytree(source, dest)
compose = dest / 'compose.json'
if compose.is_file():
    compose.write_text(compose.read_text().replace(str(source), str(dest)))
PY
  git -C "$1" init -q -b developer
  git -C "$1" add -A
  git -C "$1" commit -q -m base
}

run() {
  OUT="$(cd "$R" && bash "$R/scripts/aiwp-cmds.sh" "$@" 2>&1)"
  RC=$?
}

# Prints the port of a service of a playground folder.
port_of() {
  "$PY3" -I -c 'import json, sys
print(next(s["port"] for s in json.load(open(sys.argv[1]))["services"] if s["name"] == sys.argv[2]))' "$1/playground.json" "$2"
}

# Succeeds when no process runs a program of the folder or from inside it.
nothing_runs_in() {
  ! "$PY3" -I -c 'import os, sys
folder = sys.argv[1] + "/"
for pid in filter(str.isdigit, os.listdir("/proc")):
    if int(pid) == os.getpid():
        continue
    try:
        places = [os.readlink(f"/proc/{pid}/exe"), os.readlink(f"/proc/{pid}/cwd")] + open(f"/proc/{pid}/cmdline").read().split("\0")
    except OSError:
        continue
    if any((place + "/").startswith(folder) for place in places):
        sys.exit(0)
sys.exit(1)' "$1"
}

test_a_copy_runs_without_docker_and_close_destroys_it() {
  fixture
  local folder="$R/tmp/playground/$W/shop" web db
  run playground "$W/shop"
  rc_is 0
  has "playground: tmp/playground/$W/shop (from tmp/work/$W/shop)"
  has "left out: cache (redis:7): no official portable build of redis"
  has "verified: postgres 16.10.0 (sha256 of the published checksum)"
  has "started: db postgres 16.10.0 127.0.0.1:"
  has "started: web node 20.18.0 http://127.0.0.1:"
  has "note: the app runs on this machine without Docker's isolation"
  web="$(port_of "$folder" web)"
  db="$(port_of "$folder" db)"
  OUT="$(curl -fsS "http://127.0.0.1:$web/")"
  has "\"DATABASE_URL\": \"postgres://shop:secret@127.0.0.1:$db/shop\""
  has "\"HOST\": \"127.0.0.1\""
  [ -z "$(git -C "$R/tmp/work/$W/shop" status --porcelain)" ]; check "the clone is untouched" $?
  ! nothing_runs_in "$folder"; check "the check sees what runs" $?
  run status "$W"
  rc_is 0
  has "  playground: $W/shop running ports=db:$db,web:$web"
  run close "$W" --discard
  rc_is 0
  has "stopped: $W/shop (web, db)"
  has "deleted: tmp/playground/$W/shop"
  has "closed: tmp/work/$W"
  absent "$R/tmp/playground/$W"
  nothing_runs_in "$folder"; check "nothing left running" $?
  ! curl -fsS "http://127.0.0.1:$web/" >/dev/null 2>&1; check "the app no longer answers" $?
}

test_the_gate_merge_destroys_the_playground_of_its_clone_only() {
  fixture
  run playground "$W/shop"
  rc_is 0
  run playground "tmp/work/$W/site/"
  rc_is 0
  has "started: site static (python3 http.server) http://127.0.0.1:"
  run _destroy-copies "$W/shop"
  has "deleted: tmp/playground/$W/shop"
  absent "$R/tmp/playground/$W/shop"
  present "$R/tmp/playground/$W/site/playground.json"
  nothing_runs_in "$R/tmp/playground/$W/shop"; check "nothing of shop runs" $?
  run _destroy-copies "$W"
  has "deleted: tmp/playground/$W/site"
  absent "$R/tmp/playground/$W"
}

test_the_final_stack_stop_status_and_destroy() {
  fixture
  local folder="$R/tmp/playground/final/site"
  run playground site
  rc_is 0
  has "playground: tmp/playground/final/site (from projects/site)"
  run playground --status
  rc_is 0
  has "playground: site running ports=site:"
  run status
  has "playground: site running ports=site:"
  run playground --status site
  has "  site static (python3 http.server) http://127.0.0.1:"
  has "  folder: tmp/playground/final/site"
  run playground --stop site
  rc_is 0
  has "stopped: site (site)"
  present "$folder/logs/site.log"
  nothing_runs_in "$folder"; check "stopped" $?
  run playground --status site
  has "playground: site stopped ports=-"
  # Started again, then destroyed while running.
  run playground site
  rc_is 0
  run playground --destroy site
  rc_is 0
  has "deleted: tmp/playground/final/site"
  absent "$folder"
  nothing_runs_in "$folder"; check "destroyed" $?
  run playground --status
  has "no playground"
  run playground --destroy site
  rc_is 0
  has "no playground: tmp/playground/final/site"
}

test_a_checksum_mismatch_is_refused() {
  fixture
  local mirror="$BASE/mirror.$CURRENT"
  rm -rf "$mirror"
  cp -R "$BASE/fx/mirror" "$mirror"
  printf 'tampered' >>"$mirror/repo1.maven.org/maven2/io/zonky/test/postgres/embedded-postgres-binaries-linux-amd64/16.10.0/embedded-postgres-binaries-linux-amd64-16.10.0.jar"
  OUT="$(cd "$R" && AIWP_PLAYGROUND_MIRROR="file://$mirror" bash scripts/aiwp-cmds.sh playground "$W/shop" 2>&1)"
  RC=$?
  rc_is 1
  has "failed: db: refused: embedded-postgres-binaries-linux-amd64-16.10.0.jar: its sha256 does not match the checksum its source publishes; nothing of it was kept"
  has "started: web"
  [ -z "$(ls -A "$R/tmp/playground/$W/shop/downloads")" ]; check "nothing of the download kept" $?
  absent "$R/tmp/playground/$W/shop/runtimes/postgres-16.10.0"
  run playground --destroy "$W/shop"
  rc_is 0
}

# Processes that listen on every interface (FAKE_WIDE: the fake servers bind 0.0.0.0) are refused and killed at once,
# each named with how to bind 127.0.0.1; nothing is left listening.
test_a_wide_listener_is_refused_and_stopped() {
  fixture
  local folder="$R/tmp/playground/$W/shop" web db
  OUT="$(cd "$R" && FAKE_WIDE=1 bash scripts/aiwp-cmds.sh playground "$W/shop" 2>&1)"
  RC=$?
  rc_is 1
  web="$(port_of "$folder" web)"
  db="$(port_of "$folder" db)"
  has "failed: db: refused: it listens on 0.0.0.0:$db, beyond this machine"
  has "a defect of the playground to report"
  has "failed: web: refused: it listens on 0.0.0.0:$web, beyond this machine"
  has "Make it bind 127.0.0.1: read the HOST variable the playground sets (127.0.0.1)"
  hasnt "started: web"
  ! curl -fsS "http://127.0.0.1:$web/" >/dev/null 2>&1; check "the app was stopped" $?
  nothing_runs_in "$folder"; check "nothing left running" $?
  run playground --status "$W/shop"
  has "playground: $W/shop stopped ports=-"
  run playground --destroy "$W/shop"
  rc_is 0
  absent "$folder"
}

test_usage_and_refusals() {
  fixture
  run --help
  rc_is 0
  has "playground <work>/<clone> | <repo> [-- <docker compose options>...]"
  has "playground --stop <target> | --destroy <target> | --status [<target>]"
  run playground
  rc_is 2
  has "usage: playground <work>/<clone> | <repo>"
  run playground --stop
  rc_is 2
  run playground --status a b
  rc_is 2
  run playground "$W/shop" extra
  rc_is 2
  run playground custom
  rc_is 2
  run playground ../outside
  rc_is 2
  run playground --stop "$W/../x"
  rc_is 2
  run playground "$W/nowhere"
  rc_is 1
  has "not found: $W/nowhere"
  run playground nowhere
  rc_is 1
  has "repo not found: nowhere"
  OUT="$("$PY3" -I "$SCRIPTS/playground.py" --help)"
  RC=$?
  rc_is 0
  has "Usage: python3 -I playground.py start --root <workspace>"
  absent "$R/tmp/playground"
}

# guard-bash never denies the playground: none of its lines creates a Docker network or changes the machine's.
test_guard_bash_lets_the_playground_run() {
  fixture
  local line
  for line in "bash scripts/aiwp-cmds.sh playground $W/shop" "bash scripts/aiwp-cmds.sh playground billing-api" \
    "bash scripts/aiwp-cmds.sh playground --stop $W/shop" "bash scripts/aiwp-cmds.sh playground --status"; do
    OUT="$(printf '{"tool_name": "Bash", "tool_input": {"command": "%s"}, "cwd": "%s"}' "$line" "$R" |
      CLAUDE_PROJECT_DIR="$R" AIWP_NET_DOCKER="$BASE/stub/docker" bash "$SCRIPTS/guard-bash.sh" 2>&1)"
    RC=$?
    rc_is 0
    [ -z "$OUT" ]; check "guard-bash silent on: $line" $?
  done
}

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
