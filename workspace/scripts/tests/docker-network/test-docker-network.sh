#!/usr/bin/env bash
# Tests of scripts/docker-network.py, check and setup, end to end: a fake docker (fake-docker.py, through
# AIWP_NET_DOCKER), the machine's networks from a JSON fixture (AIWP_NET_HOST_JSON), a fake daemon.json and Colima
# folder, a fake sudo and a fake restart. Never the real Docker, its configuration or the machine's network.
# Run: bash scripts/tests/docker-network/test-docker-network.sh [--only <test_name>]
# shellcheck disable=SC2319  # check reads the status of the test right before it, on purpose
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MODULE="$(cd "$HERE/../.." && pwd)/docker-network.py"
FAKE="$HERE/fake-docker.py"
PY3="$(command -v python3)"
export LC_ALL=C
# The suite may run inside a Claude Code session: each test that needs one sets it.
unset CLAUDECODE CLAUDE_CODE_CHILD_SESSION DOCKER_HOST COLIMA_HOME
BASE="$(mktemp -d "${TMPDIR:-/tmp}/docker-network-tests.XXXXXX")"
trap 'chmod -R u+w "$BASE" 2>/dev/null; rm -rf "$BASE"' EXIT
FAILED=0
RUN=0
OUT=""
RC=0
T=""
CURRENT=""
# A network id of 64 hex digits; its bridge on the host is br-<first 12>.
ID_EDGE="0123456789ab$(printf '0%.0s' $(seq 1 52))"
ID_OTHER="abcdef012345$(printf '1%.0s' $(seq 1 52))"

# A fresh folder, fakes and overrides for the current test: an engine answering with no pool and no network, and a
# machine on the home network 192.168.0.0/24 (router and DNS 192.168.0.1).
fixture() {
  T="$BASE/$CURRENT"
  rm -rf "$T"
  mkdir -p "$T/bin" "$T/colima/default"
  printf '#!/usr/bin/env bash\nexec %q -I %q "$@"\n' "$PY3" "$FAKE" >"$T/bin/docker"
  printf '#!/usr/bin/env bash\necho restart >>%q\nexec %q -I %q _restart\n' "$T/calls" "$PY3" "$FAKE" >"$T/bin/restart"
  printf '#!/usr/bin/env bash\necho "sudo $*" >>%q\nchmod -R u+w %q\nexec "$@"\n' "$T/calls" "$T/etc" >"$T/bin/sudo"
  chmod 755 "$T/bin/docker" "$T/bin/restart" "$T/bin/sudo"
  export FAKE_DOCKER_STATE="$T/state.json" FAKE_DOCKER_LOG="$T/docker.log"
  export AIWP_NET_DOCKER="$T/bin/docker" AIWP_NET_HOST_JSON="$T/host.json" AIWP_NET_DAEMON_JSON="$T/etc/daemon.json"
  export AIWP_NET_COLIMA_DIR="$T/colima" AIWP_NET_ENGINE=system AIWP_NET_SUDO="$T/bin/sudo" AIWP_NET_RESTART="$T/bin/restart"
  engine 'null' '[]'
  host '[{"dst": "192.168.0.0/24", "dev": "wlp2s0"}]' '[{"address": "192.168.0.112/24", "dev": "wlp2s0"}]'
}

# Writes the fake engine's state: $1 the DefaultAddressPools JSON, $2 the networks JSON, $3 the context.
engine() {
  "$PY3" -I -c 'import json, sys
json.dump({"answers": True, "context": sys.argv[4], "info": {"ServerVersion": "28.4.0", "OperatingSystem": "Ubuntu",
           "DefaultAddressPools": json.loads(sys.argv[2])}, "networks": json.loads(sys.argv[3])}, open(sys.argv[1], "w"))' \
    "$FAKE_DOCKER_STATE" "$1" "$2" "${3:-default}"
}

# Writes the machine's networks: $1 routes, $2 addresses (JSON lists); router and DNS 192.168.0.1 unless $3, $4.
host() {
  printf '{"routes": %s, "addresses": %s, "gateways": ["%s"], "dns": ["%s"]}\n' "$1" "$2" "${3:-192.168.0.1}" \
    "${4:-192.168.0.1}" >"$AIWP_NET_HOST_JSON"
}

# Prints one docker network inspect entry: $1 name, $2 id, $3 subnet, $4 compose project (may be empty).
net() {
  "$PY3" -I -c 'import json, sys
labels = {"com.docker.compose.project": sys.argv[4]} if sys.argv[4] else {}
print(json.dumps({"Name": sys.argv[1], "Id": sys.argv[2], "Driver": "bridge", "IPAM": {"Config": [{"Subnet": sys.argv[3]}]},
                  "Labels": labels, "Options": {}}))' "$1" "$2" "$3" "${4:-}"
}

# Runs the module with no controlling terminal (a new session): /dev/tty cannot be opened, whatever runs the suite.
run_mod() {
  OUT="$("$PY3" -I -c 'import os, sys
pid = os.fork()
if pid == 0:
    os.setsid()
    os.execvp(sys.argv[1], sys.argv[1:])
sys.exit(os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]))' "$PY3" -I "$MODULE" "$@" 2>&1 </dev/null)"
  RC=$?
}

# Runs the module on a new pseudo-terminal: $1 is the text to wait for, $2 the answer typed then; the rest the
# arguments. Sets OUT and RC.
in_pty() {
  local expect="$1" answer="$2"
  shift 2
  OUT="$("$PY3" -I - "$expect" "$answer" "$PY3" -I "$MODULE" "$@" <<'PY' 2>&1
import os, pty, select, sys, time

expect, answer, cmd = sys.argv[1].encode(), sys.argv[2].encode(), sys.argv[3:]
pid, fd = pty.fork()
if pid == 0:
    os.execvp(cmd[0], cmd)
out, sent, deadline = b'', False, time.time() + 60
while time.time() < deadline:
    if select.select([fd], [], [], 1)[0]:
        try:
            data = os.read(fd, 4096)
        except OSError:
            data = b''
        if not data:
            break
        out += data
    if not sent and expect in out:
        os.write(fd, answer + b'\n')
        sent = True
sys.stdout.write(out.decode(errors='replace').replace('\r\n', '\n'))
sys.exit(os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]))
PY
)"
  RC=$?
}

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
not_called() { ! grep -q "$1" "$T/calls" 2>/dev/null; check "not called: $1" $?; }
called() { grep -q "$1" "$T/calls" 2>/dev/null; check "called: $1" $?; }
# Prints the pools of a daemon.json, or of the docker: line of a colima.yaml.
pools_of() {
  "$PY3" -I -c 'import json, sys
text = open(sys.argv[1]).read()
line = next((l[7:] for l in text.splitlines() if l.startswith("docker:")), None)
print(json.dumps(json.loads(line if line is not None else text)["default-address-pools"]))' "$1"
}

# --- check

test_no_docker_is_ok() {
  fixture
  rm -f "$FAKE_DOCKER_STATE"
  run_mod check
  rc_is 0
  has "ok: no Docker engine answers; nothing to check"
  run_mod check --json
  rc_is 0
  has '"docker": false'
  # setup needs an engine.
  run_mod setup --yes
  rc_is 1
  has "no Docker engine answers"
  absent "$AIWP_NET_DAEMON_JSON"
}

test_pools_unset_is_a_conflict() {
  fixture
  run_mod check
  rc_is 1
  has "conflict: Docker's address pools are not set, so Docker takes its defaults, which include 192.168.0.0/16"
  run_mod check --quiet
  rc_is 1
  [ -z "$OUT" ]; check "--quiet prints nothing" $?
}

test_pool_in_home_range_is_a_conflict() {
  fixture
  engine '[{"Base": "192.168.128.0/17", "Size": 24}]' '[]'
  run_mod check
  rc_is 1
  has "conflict: Docker's address pool 192.168.128.0/17 (size 24) lies in 192.168.0.0/16, the range of home networks"
}

test_pool_overlapping_a_host_network_is_a_conflict() {
  fixture
  engine '[{"Base": "10.0.0.0/8", "Size": 24}]' '[]'
  host '[{"dst": "10.20.0.0/16", "dev": "tun0"}]' '[]'
  run_mod check
  rc_is 1
  has "conflict: Docker's address pool 10.0.0.0/8 (size 24) overlaps the network 10.20.0.0/16 of tun0"
}

test_network_holding_the_router_is_named() {
  fixture
  # The incident: a task copy's network took 192.168.0.0/20, the bridge took 192.168.0.1, then the machine came back
  # to its home network, router and DNS 192.168.0.1.
  engine '[{"Base": "10.213.0.0/16", "Size": 24}]' "[$(net agent_1120-acme_edge "$ID_EDGE" 192.168.0.0/20 agent_1120-acme)]"
  host '[{"dst": "192.168.0.0/24", "dev": "wlp2s0"}, {"dst": "192.168.0.0/20", "dev": "br-0123456789ab"}]' \
    '[{"address": "192.168.0.112/24", "dev": "wlp2s0"}, {"address": "192.168.0.1/20", "dev": "br-0123456789ab"}]'
  run_mod check
  rc_is 1
  has "conflict: the Docker network agent_1120-acme_edge (192.168.0.0/20, task copy agent_1120-acme) overlaps your router 192.168.0.1, your DNS server 192.168.0.1 and the network 192.168.0.0/24 of wlp2s0"
  hasnt "br-0123456789ab"
  run_mod check --json
  rc_is 1
  "$PY3" -I -c 'import json, sys
c = json.loads(sys.argv[1])["conflicts"]
assert len(c) == 1 and c[0]["kind"] == "network" and c[0]["copy"] and c[0]["subject"] == "agent_1120-acme_edge", c' "$OUT"
  check "the JSON names the copy's network" $?
}

test_other_project_network_is_named_with_its_project() {
  fixture
  engine '[{"Base": "10.213.0.0/16", "Size": 24}]' "[$(net billing_default "$ID_OTHER" 192.168.0.0/24 billing)]"
  run_mod check
  rc_is 1
  has "conflict: the Docker network billing_default (192.168.0.0/24, compose project billing) overlaps"
}

test_docker_own_bridges_are_ignored() {
  fixture
  # Docker's own routes and addresses (docker0, br-<id>, a veth) are not the machine's networks.
  engine '[{"Base": "10.213.0.0/16", "Size": 24}]' \
    "[$(net agent_1120-acme_default "$ID_EDGE" 10.213.1.0/24 agent_1120-acme), $(net legacy "$ID_OTHER" 172.18.0.0/16)]"
  host '[{"dst": "192.168.0.0/24", "dev": "wlp2s0"}, {"dst": "10.213.0.0/24", "dev": "docker0"},
         {"dst": "10.213.1.0/24", "dev": "br-0123456789ab"}, {"dst": "172.18.0.0/16", "dev": "br-abcdef012345"}]' \
    '[{"address": "10.213.0.1/24", "dev": "docker0"}, {"address": "10.213.1.1/24", "dev": "br-0123456789ab"},
      {"address": "172.18.0.5", "dev": "veth1a2b3c"}]'
  run_mod check
  rc_is 0
  has "ok: Docker's address pools 10.213.0.0/16 (size 24) and its 2 networks collide with no network of this machine"
}

test_usage_errors() {
  fixture
  run_mod
  rc_is 2
  run_mod bogus
  rc_is 2
  has "unknown subcommand: bogus"
  run_mod check --bogus
  rc_is 2
  run_mod check --json --quiet
  rc_is 2
  run_mod setup --force
  rc_is 2
  AIWP_NET_ENGINE=podman run_mod check
  rc_is 2
  run_mod --help
  rc_is 0
  has "Usage: python3 -I docker-network.py check [--json | --quiet]"
  has "AIWP_NET_RESTART"
}

# --- setup

test_setup_keeps_a_safe_pool() {
  fixture
  engine '[{"Base": "10.200.0.0/16", "Size": 24}]' '[]'
  run_mod setup
  rc_is 0
  has "kept: Docker's address pools 10.200.0.0/16 (size 24) collide with no network of this machine"
  absent "$AIWP_NET_DAEMON_JSON"
  not_called restart
}

test_setup_writes_the_first_candidate_keeping_other_keys() {
  fixture
  mkdir -p "$T/etc"
  printf '{\n  "runtimes": {"nvidia": {"path": "nvidia-container-runtime"}}\n}\n' >"$AIWP_NET_DAEMON_JSON"
  run_mod setup --yes
  rc_is 0
  has "written: $AIWP_NET_DAEMON_JSON (default-address-pools 10.213.0.0/16, size 24; every other key kept)"
  has "set: Docker's address pools are 10.213.0.0/16 in /24 blocks"
  [ "$(pools_of "$AIWP_NET_DAEMON_JSON")" = '[{"base": "10.213.0.0/16", "size": 24}]' ]; check "the pool written" $?
  grep -q nvidia-container-runtime "$AIWP_NET_DAEMON_JSON"; check "the runtime kept" $?
  called restart
  not_called sudo
  run_mod check
  rc_is 0
}

test_setup_skips_a_colliding_candidate() {
  fixture
  host '[{"dst": "192.168.0.0/24", "dev": "wlp2s0"}, {"dst": "10.213.5.0/24", "dev": "eth0"}]' '[]'
  engine 'null' "[$(net vpn_side "$ID_OTHER" 10.217.3.0/24)]"
  run_mod setup --yes
  rc_is 0
  [ "$(pools_of "$AIWP_NET_DAEMON_JSON")" = '[{"base": "10.229.0.0/16", "size": 24}]' ]
  check "10.213 collides with the machine, 10.217 with a Docker network: 10.229" $?
  # Every candidate taken: refused, nothing written.
  rm -f "$AIWP_NET_DAEMON_JSON"
  host '[{"dst": "10.0.0.0/8", "dev": "tun0"}]' '[]'
  run_mod setup --yes
  rc_is 1
  has "every candidate pool"
  absent "$AIWP_NET_DAEMON_JSON"
}

test_setup_in_a_session_with_a_root_target_prints_message_d() {
  fixture
  mkdir -p "$T/etc"
  echo '{"debug": true}' >"$AIWP_NET_DAEMON_JSON"
  chmod 444 "$AIWP_NET_DAEMON_JSON"
  CLAUDECODE=1 run_mod setup --yes
  rc_is 3
  has "needs your administrator password"
  has "aiwp network --fix"
  [ "$(cat "$AIWP_NET_DAEMON_JSON")" = '{"debug": true}' ]; check "nothing written" $?
  not_called restart
  not_called sudo
  # With no terminal either: the same message, nothing run.
  run_mod setup --yes
  rc_is 3
  not_called sudo
}

test_setup_through_sudo_on_a_terminal() {
  fixture
  mkdir -p "$T/etc"
  echo '{"debug": true}' >"$AIWP_NET_DAEMON_JSON"
  chmod 555 "$T/etc"
  in_pty "Restart Docker? [y/N]" y setup
  rc_is 0
  has "sudo asks for the administrator password to write $AIWP_NET_DAEMON_JSON"
  called "sudo cp"
  called restart
  grep -q '"debug": true' "$AIWP_NET_DAEMON_JSON"; check "the other key kept" $?
}

test_setup_refused_at_the_question_changes_nothing() {
  fixture
  in_pty "Restart Docker? [y/N]" n setup
  rc_is 1
  has "running containers stop"
  has "nothing changed"
  absent "$AIWP_NET_DAEMON_JSON"
  not_called restart
  # With no terminal and no --yes: nothing asked, nothing changed.
  run_mod setup
  rc_is 1
  has "no terminal to ask"
  absent "$AIWP_NET_DAEMON_JSON"
}

test_setup_confirmed_at_the_question() {
  fixture
  in_pty "Restart Docker? [y/N]" y setup
  rc_is 0
  has "set: Docker's address pools are 10.213.0.0/16"
  called restart
}

test_setup_writes_colima_config() {
  fixture
  export AIWP_NET_ENGINE=colima
  printf 'cpu: 2\nmemory: 4\ndocker: {}\nkubernetes:\n  enabled: false\n' >"$T/colima/default/colima.yaml"
  unset AIWP_NET_DAEMON_JSON
  run_mod setup --yes
  rc_is 0
  [ "$(pools_of "$T/colima/default/colima.yaml")" = '[{"base": "10.213.0.0/16", "size": 24}]' ]; check "docker: set" $?
  grep -q '^cpu: 2$' "$T/colima/default/colima.yaml"; check "other keys kept" $?
  grep -q '^  enabled: false$' "$T/colima/default/colima.yaml"; check "nested keys kept" $?
  called restart
  not_called sudo
}

test_setup_refuses_a_broken_daemon_json() {
  fixture
  mkdir -p "$T/etc"
  echo '{not json' >"$AIWP_NET_DAEMON_JSON"
  run_mod setup --yes
  rc_is 1
  has "is not valid JSON"
  [ "$(cat "$AIWP_NET_DAEMON_JSON")" = '{not json' ]; check "left as it was" $?
  not_called restart
}

# Runs every test_* function (or the one given with --only) in a subshell.
main() {
  local only="" name rc before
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
    rc=$?
    FAILED=$((before + rc))
    [ "$rc" -eq 0 ] && echo "ok $name" || echo "FAILED $name ($rc checks)"
  done
  echo "docker-network tests: $RUN run, $FAILED failed checks"
  [ "$FAILED" -eq 0 ]
}

main "$@"
