#!/usr/bin/env bash
# Scenarios of scripts/sonar.sh check and of the machine check that up runs first, on a throwaway workspace: a fake
# /proc (AIWP_SONAR_PROC), a fake uname and a fake docker on PATH that log every call, and a stub docker-network.py.
# The real machine, Docker and network are never read or changed.
# Run: bash scripts/tests/sonar/test-sonar.sh [--only <test_name>]
# shellcheck disable=SC2319  # check reads the status of the test right before it, on purpose
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPTS="$(cd "$HERE/../.." && pwd)"
export LC_ALL=C
unset AIWP_SONAR_PROC CLAUDECODE
BASE="$(mktemp -d "${TMPDIR:-/tmp}/sonar-tests.XXXXXX")"
trap 'rm -rf "$BASE"' EXIT
FAILED=0
COUNT=0
OUT=""
RC=0
CURRENT=""
T=""

check() { # description, status (0 = ok)
  if [ "$2" -ne 0 ]; then
    FAILED=$((FAILED + 1))
    echo "FAIL $CURRENT: $1 (rc=$RC out=[$OUT])"
  fi
}
has() { case "$OUT" in *"$1"*) check "has [$1]" 0 ;; *) check "missing [$1]" 1 ;; esac; }
hasnt() { case "$OUT" in *"$1"*) check "unexpected [$1]" 1 ;; *) check "absent [$1]" 0 ;; esac; }
rc_is() { [ "$RC" -eq "$1" ]; check "rc $1" $?; }

# Writes a limits file $1 with open files $2 and processes $3 (soft and hard).
limits() {
  mkdir -p "$(dirname "$1")"
  {
    printf '%-25s %-20s %-20s %-10s\n' 'Limit' 'Soft Limit' 'Hard Limit' 'Units'
    printf '%-25s %-20s %-20s %-10s\n' 'Max processes' "$3" "$3" 'processes'
    printf '%-25s %-20s %-20s %-10s\n' 'Max open files' "$2" "$2" 'files'
  } >"$1"
}

# A fresh workspace (sonar.sh, lib/env.sh, a stub docker-network.py, the env file, compose.yaml without ulimits),
# a fake /proc of a machine that passes every limit with containerd as pid 812, a fake docker and uname.
fixture() {
  T="$BASE/$CURRENT"
  mkdir -p "$T/ws/scripts/lib" "$T/ws/custom/env" "$T/ws/docker/sonar" "$T/bin" "$T/proc/sys/vm" "$T/proc/sys/fs"
  cp "$SCRIPTS/sonar.sh" "$T/ws/scripts/"
  cp "$SCRIPTS/lib/env.sh" "$T/ws/scripts/lib/"
  printf 'import sys\nopen(%s, "a").write("guard " + " ".join(sys.argv[1:]) + "\\n")\n' "'$T/calls'" \
    >"$T/ws/scripts/docker-network.py"
  printf 'SONAR_DB_PASSWORD=x\n' >"$T/ws/custom/env/docker-sonar.env"
  cp "$SCRIPTS/../docker/sonar/compose.yaml" "$T/ws/docker/sonar/compose.yaml"
  printf '#!/usr/bin/env bash\necho "docker $*" >>%q\n' "$T/calls" >"$T/bin/docker"
  printf '#!/usr/bin/env bash\necho "%s"\n' Linux >"$T/bin/uname"
  printf '#!/usr/bin/env bash\necho "sudo $*" >>%q\nexit 1\n' "$T/calls" >"$T/bin/sudo"
  printf '#!/usr/bin/env bash\necho "sysctl $*" >>%q\n' "$T/calls" >"$T/bin/sysctl"
  chmod 755 "$T/bin/"*
  : >"$T/calls"
  echo 1048576 >"$T/proc/sys/vm/max_map_count"
  echo 9223372036854775807 >"$T/proc/sys/fs/file-max"
  printf 'MemTotal:       16000000 kB\nMemAvailable:    8000000 kB\n' >"$T/proc/meminfo"
  mkdir -p "$T/proc/1" "$T/proc/812" "$T/proc/900"
  echo systemd >"$T/proc/1/comm"
  echo containerd >"$T/proc/812/comm"
  echo dockerd >"$T/proc/900/comm"
  limits "$T/proc/812/limits" 1048576 unlimited
  limits "$T/proc/900/limits" 1024 1024
  limits "$T/proc/self/limits" 1024 512
}

# Prints a fingerprint of the fake /proc: every file with its content.
proc_state() {
  (cd "$T/proc" && find . -type f | LC_ALL=C sort | while read -r f; do echo "$f"; cat "$f"; done)
}

# Runs sonar.sh with the fakes; the fake /proc must be the same after it.
sonar() {
  local before
  before="$(proc_state)"
  OUT="$(AIWP_SONAR_PROC="$T/proc" PATH="$T/bin:$PATH" bash "$T/ws/scripts/sonar.sh" "$@" 2>&1)"
  RC=$?
  [ "$(proc_state)" = "$before" ]; check "the fake /proc is unchanged" $?
}

machine_untouched() {
  ! grep -q -E '^(sudo|sysctl)' "$T/calls"; check "nothing ran sudo or sysctl" $?
}

test_check_passes() {
  fixture
  sonar check
  rc_is 0
  has "ok: this machine can run SonarQube"
  hasnt "missing:"
  machine_untouched
}

test_check_fails_with_each_limit_and_the_commands() {
  fixture
  echo 65530 >"$T/proc/sys/vm/max_map_count"
  echo 65536 >"$T/proc/sys/fs/file-max"
  printf 'MemAvailable:    2097152 kB\n' >"$T/proc/meminfo"
  limits "$T/proc/812/limits" 1024 4096
  sonar check
  rc_is 4
  has "missing: vm.max_map_count (65530 < 524288)"
  has "missing: fs.file-max (65536 < 131072)"
  has "missing: MemAvailable (2097152 kB < 4194304 kB)"
  has "missing: open files of containerd (pid 812) (1024 < 131072)"
  has "missing: processes of containerd (pid 812) (4096 < 8192)"
  has "terminal outside Claude Code"
  has "  sudo sysctl -w vm.max_map_count=524288"
  has "  sudo sysctl -w fs.file-max=131072"
  has "  sudo prlimit --pid 812 --nofile=131072:131072"
  has "  sudo prlimit --pid 812 --nproc=8192:8192"
  hasnt "ok:"
  machine_untouched
}

test_check_only_the_one_missing() {
  fixture
  echo 262144 >"$T/proc/sys/vm/max_map_count"
  sonar check
  rc_is 4
  has "missing: vm.max_map_count (262144 < 524288)"
  hasnt "fs.file-max"
  hasnt "--pid"
  hasnt "MemAvailable"
}

test_check_reads_dockerd_then_containerd() {
  fixture
  rm -rf "$T/proc/812"
  sonar check
  rc_is 4
  has "missing: open files of dockerd (pid 900) (1024 < 131072)"
  has "missing: processes of dockerd (pid 900) (1024 < 8192)"
}

# No containerd or dockerd visible (Docker Desktop, hidepid, podman): the shell's low limits are not the container's,
# so open files and processes are unknown, never missing, and up is not refused.
test_check_no_daemon_visible_is_unknown() {
  fixture
  rm -rf "$T/proc/812" "$T/proc/900"
  sonar check
  rc_is 0
  has "unknown: open files of the containers (no containerd or dockerd visible under $T/proc;"
  has "unknown: processes of the containers (no containerd or dockerd visible under $T/proc;"
  has "ok: this machine can run SonarQube"
  hasnt "missing:"
  hasnt "ulimit"
  hasnt "this shell (1024"
  sonar up
  rc_is 0
  has "SonarQube starting"
  machine_untouched
}

test_check_skips_the_limits_compose_sets() {
  fixture
  limits "$T/proc/812/limits" 1024 1024
  cat >"$T/ws/docker/sonar/compose.override.yaml" <<'YAML'
services:
  sonar-db:
    ulimits:
      nproc: 65535
  sonarqube:
    ulimits:
      nofile:
        soft: 131072
        hard: 131072
YAML
  sonar check
  rc_is 4
  hasnt "open files"
  has "missing: processes of containerd (pid 812) (1024 < 8192)"
  printf '      nproc: 8192\n' >>"$T/ws/docker/sonar/compose.override.yaml"
  sonar check
  rc_is 0
}

test_check_unreadable_values_do_not_fail() {
  fixture
  rm -f "$T/proc/sys/vm/max_map_count" "$T/proc/meminfo"
  echo garbage >"$T/proc/sys/fs/file-max"
  sonar check
  rc_is 0
  has "unknown: vm.max_map_count"
  has "unknown: fs.file-max"
  has "unknown: MemAvailable"
  has "ok: this machine can run SonarQube"
  rm -f "$T/proc/812/limits"
  sonar check
  rc_is 0
  has "unknown: open files of containerd (pid 812) (cannot read it under $T/proc)"
  has "unknown: processes of containerd (pid 812) (cannot read it under $T/proc)"
}

test_check_not_linux() {
  fixture
  echo 65530 >"$T/proc/sys/vm/max_map_count"
  printf '#!/usr/bin/env bash\necho Darwin\n' >"$T/bin/uname"
  sonar check
  rc_is 0
  has "not Linux"
  has "Docker VM"
  hasnt "missing:"
}

test_up_refuses_before_any_docker_call() {
  fixture
  echo 65530 >"$T/proc/sys/vm/max_map_count"
  sonar up
  rc_is 4
  has "missing: vm.max_map_count (65530 < 524288)"
  has "blocked: SonarQube not started (the machine check fails)"
  ! grep -q -E '^(docker|guard)' "$T/calls"; check "no docker call and no network guard" $?
  machine_untouched
}

test_up_passes_the_check_then_the_guard_then_compose() {
  fixture
  sonar up
  rc_is 0
  hasnt "ok: this machine"
  has "SonarQube starting"
  [ "$(head -1 "$T/calls")" = "guard guard --point sonar" ]; check "the network guard first" $?
  grep -q "^docker compose --progress quiet --env-file $T/ws/custom/env/docker-sonar.env -f $T/ws/docker/sonar/compose.yaml up -d sonarqube$" "$T/calls"
  check "compose up after the guard" $?
}

test_up_needs_the_env_file_first() {
  fixture
  echo 65530 >"$T/proc/sys/vm/max_map_count"
  rm "$T/ws/custom/env/docker-sonar.env"
  sonar up
  rc_is 2
  hasnt "missing: vm.max_map_count"
}

test_usage_and_help() {
  fixture
  sonar --help
  rc_is 0
  has "check    Whether this machine can run SonarQube"
  has "AIWP_SONAR_PROC"
  has "4 the machine cannot run SonarQube"
  sonar nope
  rc_is 2
  sonar
  rc_is 2
  sonar check --bogus
  rc_is 2
}

only=""
[ "${1:-}" != "--only" ] || only="${2:-}"
tests="$(declare -F | awk '{print $3}' | grep '^test_')"
[ -z "$only" ] || tests="$only"
for t in $tests; do
  CURRENT="$t"
  "$t"
  COUNT=$((COUNT + 1))
done
if [ "$FAILED" -eq 0 ]; then echo "ok: $COUNT tests"; else echo "failed: $FAILED checks"; exit 1; fi
