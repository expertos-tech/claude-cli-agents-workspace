#!/usr/bin/env bash
# Tests of scripts/docker-network.py, check (with its boxes A and C), session-start, setup, fix and guard (and the guard
# of sonar.sh up), end to end: a fake docker (fake-docker.py, through
# AIWP_NET_DOCKER), the machine's networks from a JSON fixture (AIWP_NET_HOST_JSON), a fake daemon.json and Colima
# folder, a fake sudo and a fake restart, a workspace root of its own (CLAUDE_PROJECT_DIR) for the language. Never the
# real Docker, its configuration or the machine's network.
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
  mkdir -p "$T/ws/.claude"
  export CLAUDE_PROJECT_DIR="$T/ws"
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

# Sets the person's language of the workspace: $1 the value of "language" in .claude/settings.local.json.
lang() {
  printf '{"model": "opus", "language": "%s"}\n' "$1" >"$T/ws/.claude/settings.local.json"
}

# Makes the fake engine wait $1 seconds before it answers docker info.
delay() {
  "$PY3" -I -c 'import json, sys
state = json.load(open(sys.argv[1]))
state["delay"] = float(sys.argv[2])
json.dump(state, open(sys.argv[1], "w"))' "$FAKE_DOCKER_STATE" "$1"
}

# The incident: a task copy's network took 192.168.0.0/20 and the machine is on 192.168.0.0/24, router and DNS
# 192.168.0.1; the pools are safe ($1 overrides them).
incident() {
  local pools='[{"Base": "10.213.0.0/16", "Size": 24}]'
  [ $# -eq 0 ] || pools="$1"
  engine "$pools" "[$(net agent_1120-acme_edge "$ID_EDGE" 192.168.0.0/20 agent_1120-acme)]"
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
# Like has, on the text of a box read as one line: the frame and the wrapping gone.
said() {
  local flat
  flat="$(printf '%s' "$OUT" | tr '\n' ' ' | sed 's/│//g' | tr -s ' ')"
  case "$flat" in *"$1"*) ;; *) check "missing in the box [$1]" 1 ;; esac
}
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

test_pool_in_192_168_255_is_the_one_exception() {
  fixture
  engine '[{"Base": "192.168.255.0/24", "Size": 28}]' '[]'
  run_mod check
  rc_is 0
  has "ok: Docker's address pools 192.168.255.0/24 (size 28)"
  run_mod setup
  rc_is 0
  has "kept: Docker's address pools 192.168.255.0/24 (size 28) collide with no network of this machine"
  absent "$AIWP_NET_DAEMON_JSON"
  # It still collides with a network of the machine it overlaps.
  host '[{"dst": "192.168.255.0/24", "dev": "eth1"}]' '[]'
  run_mod check
  rc_is 1
  has "conflict: Docker's address pool 192.168.255.0/24 (size 28) overlaps the network 192.168.255.0/24 of eth1"
  # Anywhere else in 192.168.0.0/16, a conflict as before.
  fixture
  engine '[{"Base": "192.168.0.0/20", "Size": 24}]' '[]'
  host '[]' '[]' 10.0.0.1 10.0.0.1
  run_mod check
  rc_is 1
  has "conflict: Docker's address pool 192.168.0.0/20 (size 24) lies in 192.168.0.0/16, the range of home networks"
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
  local args
  while IFS= read -r args; do
    # shellcheck disable=SC2086  # the words of each case
    run_mod $args
    rc_is 2
  done <<'CASES'
check --box B
check --box
check --point up
check --box A --point up
check --box C --point bogus
check --box A --json
check --box C --quiet
check --limit 0
check --limit x
check --limit 601
check --limit
session-start --bogus
session-start --limit 0
CASES
  run_mod --help
  rc_is 0
  has "Usage: python3 -I docker-network.py check [--json | --quiet | --box A|C [--point <point>]] [--limit <seconds>]"
  has "session-start"
  has "AIWP_NET_RESTART"
}

# --- the boxes (BR-4, BR-6) and the language

test_box_a_names_the_network_and_the_router_in_each_language() {
  fixture
  incident
  run_mod check --box A
  rc_is 1
  has "╭─ ⚠ DOCKER NETWORK CONFLICT ─"
  said "What: the network agent_1120-acme_edge (192.168.0.0/20) uses the address of your router (192.168.0.1)"
  said "Risk: the machine can lose the internet and DNS at any moment, and this session with it."
  said "Cause: Docker hands out addresses from ranges common in home networks."
  said "Fix: removes the conflicting networks of task copies."
  has "  1. Fix"
  has "  2. Go on without fixing"
  hasnt "Docker restarts"
  hasnt "conflict: "
  lang portuguese
  run_mod check --box A
  rc_is 1
  has "╭─ ⚠ CONFLITO DE REDE NO DOCKER ─"
  said "O quê: a rede agent_1120-acme_edge (192.168.0.0/20) usa o endereço do seu roteador (192.168.0.1)"
  said "Risco: a máquina pode perder a internet e o DNS a qualquer momento, e esta sessão junto."
  said "Causa: o Docker distribui endereços de faixas comuns em redes domésticas."
  said "Correção: remove as redes de cópia em conflito."
  has "  1. Corrigir"
  has "  2. Seguir sem corrigir"
  lang "Español"
  run_mod check --box A
  rc_is 1
  has "╭─ ⚠ CONFLICTO DE RED EN DOCKER ─"
  said "Qué: la red agent_1120-acme_edge (192.168.0.0/20) usa la dirección de tu router (192.168.0.1)"
  has "  1. Corregir"
  has "  2. Seguir sin corregir"
}

test_box_a_fix_follows_the_conflicts() {
  fixture
  # Pools unset and a copy's network at home: the plan's box, verbatim in Portuguese.
  incident 'null'
  lang português
  run_mod check --box A
  rc_is 1
  said "• as faixas de endereços do Docker não estão definidas"
  said "• a rede agent_1120-acme_edge (192.168.0.0/20) usa"
  said "Correção: remove as redes de cópia em conflito e passa o Docker para a faixa 10.213.0.0/16. O Docker reinicia, e os containers em execução param."
  # Pools in the home range only: the pools move to the first free candidate, nothing removed.
  lang english
  host '[{"dst": "192.168.0.0/24", "dev": "wlp2s0"}, {"dst": "10.213.5.0/24", "dev": "eth0"}]' '[]'
  engine '[{"Base": "192.168.128.0/17", "Size": 24}]' '[]'
  run_mod check --box A
  rc_is 1
  said "What: Docker's address pool 192.168.128.0/17 lies in 192.168.0.0/16, the range of home networks."
  said "Fix: moves Docker to the range 10.217.0.0/16. Docker restarts, and running containers stop."
  hasnt "task copies"
  # Another project's network: named, never removed, no restart.
  fixture
  engine '[{"Base": "10.213.0.0/16", "Size": 24}]' "[$(net billing_default "$ID_OTHER" 192.168.0.0/24 billing)]"
  run_mod check --box A
  rc_is 1
  said "the network billing_default (192.168.0.0/24) uses"
  said "Fix: A network of another project is not removed: the fix names it with the command to remove it."
  hasnt "restarts"
}

test_box_c_option_two_by_point() {
  fixture
  incident
  local point
  for point in up deploy; do
    run_mod check --box C --point "$point"
    rc_is 1
    has "╭─ ⛔ DOCKER PUBLISHING BLOCKED ─"
    said "What: the network conflict remains: the network agent_1120-acme_edge (192.168.0.0/20) uses the address of your router (192.168.0.1)"
    said "Why: publishing would create another network in the same situation"
    said "Option 1: fix now, then publish to Docker."
    said "Option 2: run without Docker, in a temporary playground"
    has "  2. Run without Docker"
  done
  for point in rollback tools sonar caw-docker-deploy caw-test-install test ""; do
    if [ -n "$point" ]; then run_mod check --box C --point "$point"; else run_mod check --box C; fi
    rc_is 1
    said "Option 2: do not publish now"
    has "  2. Do not publish now"
    hasnt "playground"
  done
  lang Portuguese
  run_mod check --box C --point up
  has "╭─ ⛔ PUBLICAÇÃO NO DOCKER BLOQUEADA ─"
  said "O quê: o conflito de rede continua: a rede agent_1120-acme_edge (192.168.0.0/20) usa o endereço do seu roteador (192.168.0.1)"
  said "Opção 2: subir sem Docker, num playground temporário: tudo em versões portáteis dentro da pasta do playground, nada instalado na máquina, e o app fica sem o isolamento do Docker."
  has "  2. Subir sem Docker"
  run_mod check --box C --point sonar
  has "  2. Não publicar agora"
  lang spanish
  run_mod check --box C --point deploy
  has "╭─ ⛔ PUBLICACIÓN EN DOCKER BLOQUEADA ─"
  has "  2. Levantar sin Docker"
}

test_box_without_a_conflict_is_the_ok_line() {
  fixture
  engine '[{"Base": "10.213.0.0/16", "Size": 24}]' '[]'
  run_mod check --box A
  rc_is 0
  has "ok: Docker's address pools 10.213.0.0/16"
  hasnt "╭─"
  rm -f "$FAKE_DOCKER_STATE"
  run_mod check --box C --point up
  rc_is 0
  has "ok: no Docker engine answers"
  hasnt "╭─"
}

test_language_falls_back_to_english() {
  fixture
  incident
  lang german
  run_mod check --box A
  has "DOCKER NETWORK CONFLICT"
  echo '{not json' >"$T/ws/.claude/settings.local.json"
  run_mod check --box A
  has "DOCKER NETWORK CONFLICT"
  rm -f "$T/ws/.claude/settings.local.json"
  run_mod check --box A
  has "DOCKER NETWORK CONFLICT"
}

test_message_d_in_the_persons_language() {
  fixture
  mkdir -p "$T/etc"
  echo '{}' >"$AIWP_NET_DAEMON_JSON"
  chmod 444 "$AIWP_NET_DAEMON_JSON"
  lang portuguese
  CLAUDECODE=1 run_mod setup --yes
  rc_is 3
  has "Esta correção mexe na configuração do Docker e precisa da sua senha de administrador."
  has "  aiwp network --fix"
  not_called sudo
}

test_check_limit_stops_as_no_engine() {
  fixture
  incident
  delay 4
  local start=$SECONDS
  run_mod check --box A --limit 1
  rc_is 0
  [ -z "$OUT" ]; check "nothing printed past the limit" $?
  [ $((SECONDS - start)) -lt 4 ]; check "stopped at the limit" $?
}

# --- session-start (BR-4, AC-3)

test_session_start_prints_box_a_and_the_question() {
  fixture
  incident 'null'
  OUT="$(echo '{"hook_event_name": "SessionStart", "source": "startup"}' | "$PY3" -I "$MODULE" session-start 2>"$T/err")"
  RC=$?
  rc_is 0
  [ ! -s "$T/err" ]; check "nothing on stderr" $?
  "$PY3" -I -c 'import json, sys
data = json.loads(sys.argv[1])
assert set(data) == {"systemMessage", "hookSpecificOutput"}, data.keys()
box, extra = data["systemMessage"], data["hookSpecificOutput"]
assert extra["hookEventName"] == "SessionStart", extra
context = extra["additionalContext"]
assert box.startswith("╭─ ⚠ DOCKER NETWORK CONFLICT"), box
flat = " ".join(box.replace("│", " ").split())
assert "agent_1120-acme_edge (192.168.0.0/20) uses the address of your router (192.168.0.1)" in flat, flat
assert box.rstrip().endswith("2. Go on without fixing"), box
assert box in context, "the box is in the context"
for text in ("choose 1 or 2", "fix --yes", "running containers stop", "Exit 3", "Message B:", "Message D:",
             "publish nothing to Docker", "aiwp network --fix", "check` and say the result"):
    assert text in context, text
assert len(box) < 10000 and len(context) < 10000' "$OUT"
  check "one JSON object: box A for the person, the instructions for the model" $?
  lang portuguese
  OUT="$("$PY3" -I "$MODULE" session-start </dev/null)"
  "$PY3" -I -c 'import json, sys
data = json.loads(sys.argv[1])
assert data["systemMessage"].startswith("╭─ ⚠ CONFLITO DE REDE NO DOCKER"), data
context = data["hookSpecificOutput"]["additionalContext"]
assert "Combinado, a sessão segue." in context and "precisa da sua senha de administrador" in context' "$OUT"
  check "box A and messages B and D in Portuguese" $?
}

test_session_start_is_silent_without_a_conflict() {
  fixture
  rm -f "$FAKE_DOCKER_STATE"
  run_mod session-start
  rc_is 0
  [ -z "$OUT" ]; check "no Docker: nothing" $?
  engine '[{"Base": "10.213.0.0/16", "Size": 24}]' '[]'
  run_mod session-start
  rc_is 0
  [ -z "$OUT" ]; check "no conflict: nothing" $?
  # An engine that hangs: nothing, within the limit.
  incident
  delay 4
  local start=$SECONDS
  run_mod session-start --limit 1
  rc_is 0
  [ -z "$OUT" ]; check "past the limit: nothing" $?
  [ $((SECONDS - start)) -lt 4 ]; check "stopped at the limit" $?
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
  host '[{"dst": "10.0.0.0/8", "dev": "tun0"}, {"dst": "192.168.255.0/24", "dev": "eth1"}]' '[]'
  run_mod setup --yes
  rc_is 1
  has "every candidate pool"
  absent "$AIWP_NET_DAEMON_JSON"
}

test_setup_falls_back_to_192_168_255_when_every_10_collides() {
  fixture
  # A VPN routes the whole of 10.0.0.0/8 on its link: every 10.x candidate collides.
  host '[{"dst": "192.168.0.0/24", "dev": "wlp2s0"}, {"dst": "10.0.0.0/8", "dev": "tun0"}]' \
    '[{"address": "192.168.0.112/24", "dev": "wlp2s0"}, {"address": "10.8.0.5/8", "dev": "tun0"}]'
  run_mod setup --yes
  rc_is 0
  has "setting 192.168.255.0/24 in /28 blocks (system engine)"
  has "written: $AIWP_NET_DAEMON_JSON (default-address-pools 192.168.255.0/24, size 28; every other key kept)"
  has "set: Docker's address pools are 192.168.255.0/24 in /28 blocks"
  [ "$(pools_of "$AIWP_NET_DAEMON_JSON")" = '[{"base": "192.168.255.0/24", "size": 28}]' ]
  check "192.168.255.0/24 in /28 blocks written" $?
  run_mod check
  rc_is 0
  has "ok: Docker's address pools 192.168.255.0/24 (size 28)"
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

test_setup_writes_a_nested_colima_block() {
  fixture
  export AIWP_NET_ENGINE=colima
  unset AIWP_NET_DAEMON_JSON
  local yaml="$T/colima/default/colima.yaml"
  printf '# Colima\ncpu: 2\ndocker:  # daemon.json\n  features:\n    buildkit: true\n  # mirrors\n  registry-mirrors: []\nvmType: vz\n' >"$yaml"
  cp "$yaml" "$T/before.yaml"
  run_mod setup --yes
  rc_is 0
  has "written: $yaml"
  diff <(grep -v '^  default-address-pools: ' "$yaml") "$T/before.yaml" >/dev/null; check "every other line kept" $?
  [ "$(sed -n 4p "$yaml")" = '  default-address-pools: [{"base": "10.213.0.0/16", "size": 24}]' ]
  check "the pools added at the block's indentation" $?
  called restart
  # The pools already there as a block list: replaced, with their own lines.
  printf 'docker:\n  default-address-pools:\n    - base: 192.168.0.0/16\n      size: 24\n  debug: true\n' >"$yaml"
  : >"$T/calls"
  engine 'null' '[]'
  run_mod setup --yes
  rc_is 0
  [ "$(cat "$yaml")" = "$(printf 'docker:\n  default-address-pools: [{"base": "10.213.0.0/16", "size": 24}]\n  debug: true')" ]
  check "the old block list replaced" $?
  called restart
}

test_setup_and_fix_refuse_a_colima_yaml_they_cannot_read() {
  fixture
  export AIWP_NET_ENGINE=colima
  unset AIWP_NET_DAEMON_JSON
  local yaml="$T/colima/default/colima.yaml"
  printf 'docker:\n  features: &f\n    buildkit: true\n' >"$yaml"
  cp "$yaml" "$T/before.yaml"
  run_mod setup --yes
  rc_is 1
  has "an anchor, an alias, a tag or a merge key"
  has "set it by hand under docker: in $yaml: default-address-pools: [{\"base\": \"10.213.0.0/16\", \"size\": 24}]"
  cmp -s "$yaml" "$T/before.yaml"; check "left as it was" $?
  not_called restart
  printf 'docker:\n\tdebug: true\n' >"$yaml"
  incident 'null'
  run_mod fix --yes
  rc_is 1
  has "it indents with a tab"
  has "nothing changed"
  not_called restart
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

# --- fix (BR-5, AC-4, AC-5)

# Succeeds when the fake engine still has a network of that name.
has_network() {
  "$PY3" -I -c 'import json, sys
sys.exit(0 if any(n["Name"] == sys.argv[2] for n in json.load(open(sys.argv[1]))["networks"]) else 1)' "$FAKE_DOCKER_STATE" "$1"
}

test_fix_without_docker_or_conflict_changes_nothing() {
  fixture
  rm -f "$FAKE_DOCKER_STATE"
  run_mod fix
  rc_is 0
  has "ok: no Docker engine answers; nothing to fix"
  engine '[{"Base": "10.213.0.0/16", "Size": 24}]' "[$(net agent_1120-acme_edge "$ID_EDGE" 10.213.4.0/24 agent_1120-acme)]"
  run_mod fix
  rc_is 0
  has "ok: Docker's address pools 10.213.0.0/16 (size 24) and its 1 networks collide"
  ! grep -q 'compose\|network rm' "$FAKE_DOCKER_LOG"; check "nothing removed" $?
  absent "$AIWP_NET_DAEMON_JSON"
}

test_fix_removes_the_copy_network_and_moves_the_pools() {
  fixture
  mkdir -p "$T/etc"
  printf '{"runtimes": {"nvidia": {"path": "nvidia-container-runtime"}}}\n' >"$AIWP_NET_DAEMON_JSON"
  incident 'null'
  run_mod fix --yes
  rc_is 0
  has "down: the task copy agent_1120-acme (docker compose -p agent_1120-acme down; its volumes and images kept)"
  has "removed: the network agent_1120-acme_edge (192.168.0.0/20) of the task copy agent_1120-acme"
  has "set: Docker's address pools are 10.213.0.0/16 in /24 blocks"
  has "ok: Docker's address pools 10.213.0.0/16 (size 24) and its 0 networks collide with no network of this machine"
  grep -qx 'compose -p agent_1120-acme down' "$FAKE_DOCKER_LOG"; check "the group down, never -v" $?
  ! has_network agent_1120-acme_edge; check "the copy's network is gone" $?
  [ "$(pools_of "$AIWP_NET_DAEMON_JSON")" = '[{"base": "10.213.0.0/16", "size": 24}]' ]; check "the pool written" $?
  grep -q nvidia-container-runtime "$AIWP_NET_DAEMON_JSON"; check "the runtime kept" $?
  called restart
  run_mod check
  rc_is 0
  # Again: nothing more to do.
  : >"$FAKE_DOCKER_LOG"
  : >"$T/calls"
  run_mod fix --yes
  rc_is 0
  has "ok: Docker's address pools 10.213.0.0/16"
  ! grep -q 'compose\|network rm' "$FAKE_DOCKER_LOG"; check "idempotent: nothing removed" $?
  not_called restart
}

test_fix_keeps_and_names_another_project_network() {
  fixture
  engine '[{"Base": "10.213.0.0/16", "Size": 24}]' \
    "[$(net agent_1120-acme_edge "$ID_EDGE" 192.168.0.0/20 agent_1120-acme), $(net billing_default "$ID_OTHER" 192.168.0.0/24 billing)]"
  run_mod fix
  rc_is 1
  has "removed: the network agent_1120-acme_edge (192.168.0.0/20) of the task copy agent_1120-acme"
  has "kept: the Docker network billing_default (192.168.0.0/24, compose project billing) is not a task copy's, so the fix never removes it. Stop its containers (docker ps --filter network=billing_default), then remove it: docker network rm billing_default"
  has "conflict: the Docker network billing_default (192.168.0.0/24, compose project billing) overlaps"
  has "error: conflicts remain: remove the networks of other projects named above"
  ! grep -q 'compose -p billing\|network rm billing\|network rm abcdef' "$FAKE_DOCKER_LOG"; check "another project untouched" $?
  has_network billing_default; check "another project's network still there" $?
  ! has_network agent_1120-acme_edge; check "the copy's network gone" $?
  not_called restart
  # The person removed it: the fix, then the check, pass.
  engine '[{"Base": "10.213.0.0/16", "Size": 24}]' '[]'
  run_mod fix
  rc_is 0
  run_mod check
  rc_is 0
  # A label that only looks like a copy's (no agent_<MMDD>-<slug>) is another project's.
  engine '[{"Base": "10.213.0.0/16", "Size": 24}]' "[$(net agent_side "$ID_OTHER" 192.168.0.0/24 agent_side)]"
  run_mod fix
  rc_is 1
  has "kept: the Docker network agent_side (192.168.0.0/24, compose project agent_side) is not a task copy's"
  ! grep -q 'compose -p agent_side' "$FAKE_DOCKER_LOG"; check "never taken down" $?
}

test_fix_reports_a_copy_network_it_cannot_remove() {
  fixture
  engine '[{"Base": "10.213.0.0/16", "Size": 24}]' "[$(net agent_1120-acme_edge "$ID_EDGE" 192.168.0.0/20 agent_1120-acme)]"
  "$PY3" -I -c 'import json, sys
state = json.load(open(sys.argv[1]))
state["networks"][0]["busy"] = True
json.dump(state, open(sys.argv[1], "w"))' "$FAKE_DOCKER_STATE"
  FAKE_DOCKER_DOWN_FAILS=1 run_mod fix
  rc_is 1
  has "attention: docker compose -p agent_1120-acme down failed: compose down failed"
  has "error: the network agent_1120-acme_edge (192.168.0.0/20) of the task copy agent_1120-acme stays: Error response from daemon"
  has "conflict: the Docker network agent_1120-acme_edge"
}

test_fix_needing_the_password_runs_nothing() {
  fixture
  mkdir -p "$T/etc"
  echo '{"debug": true}' >"$AIWP_NET_DAEMON_JSON"
  chmod 444 "$AIWP_NET_DAEMON_JSON"
  incident 'null'
  CLAUDECODE=1 run_mod fix --yes
  rc_is 3
  has "needs your administrator password"
  has "  aiwp network --fix"
  ! grep -q 'compose\|network rm' "$FAKE_DOCKER_LOG"; check "no network removed" $?
  has_network agent_1120-acme_edge; check "the copy's network still there" $?
  [ "$(cat "$AIWP_NET_DAEMON_JSON")" = '{"debug": true}' ]; check "nothing written" $?
  not_called sudo
  not_called restart
  lang português
  CLAUDECODE=1 run_mod fix --yes
  rc_is 3
  has "Esta correção mexe na configuração do Docker e precisa da sua senha de administrador."
}

test_fix_asks_before_the_restart() {
  fixture
  incident 'null'
  # No terminal and no --yes: nothing changes.
  run_mod fix
  rc_is 1
  has "no terminal to ask before restarting Docker; nothing changed"
  has "or aiwp network --fix --yes once the person agreed"
  has "python3 -I scripts/docker-network.py fix --yes"
  has_network agent_1120-acme_edge; check "no terminal: the network stays" $?
  in_pty "Restart Docker? [y/N]" n fix
  rc_is 1
  has "running containers stop"
  has "nothing changed"
  has_network agent_1120-acme_edge; check "refused: the network stays" $?
  absent "$AIWP_NET_DAEMON_JSON"
  not_called restart
  in_pty "Restart Docker? [y/N]" y fix
  rc_is 0
  ! has_network agent_1120-acme_edge; check "confirmed: the network gone" $?
  called restart
  has "ok: Docker's address pools 10.213.0.0/16"
}

test_fix_with_a_broken_daemon_json_changes_nothing() {
  fixture
  mkdir -p "$T/etc"
  echo '{not json' >"$AIWP_NET_DAEMON_JSON"
  incident 'null'
  run_mod fix --yes
  rc_is 1
  has "is not valid JSON"
  has "nothing changed"
  has_network agent_1120-acme_edge; check "the network stays" $?
  # Every candidate taken: the copies still go, and the pools are named as the conflict left.
  rm -f "$AIWP_NET_DAEMON_JSON"
  host '[{"dst": "192.168.0.0/24", "dev": "wlp2s0"}, {"dst": "10.0.0.0/8", "dev": "tun0"},
        {"dst": "192.168.255.0/24", "dev": "eth1"}]' '[]'
  run_mod fix --yes
  rc_is 1
  has "every candidate pool"
  has "removed: the network agent_1120-acme_edge"
  has "conflict: Docker's address pools are not set"
}

# --- guard (BR-6, AC-6)

test_guard_exit_codes_and_box_c_by_point() {
  fixture
  rm -f "$FAKE_DOCKER_STATE"
  run_mod guard --point up
  rc_is 0
  [ -z "$OUT" ]; check "no Docker: nothing printed" $?
  engine '[{"Base": "10.213.0.0/16", "Size": 24}]' '[]'
  run_mod guard --point deploy
  rc_is 0
  [ -z "$OUT" ]; check "no conflict: nothing printed" $?
  incident
  local point
  for point in up deploy; do
    run_mod guard --point "$point"
    rc_is 3
    has "╭─ ⛔ DOCKER PUBLISHING BLOCKED ─"
    said "What: the network conflict remains: the network agent_1120-acme_edge (192.168.0.0/20) uses the address of your router (192.168.0.1)"
    has "  2. Run without Docker"
  done
  for point in rollback tools sonar caw-docker-deploy caw-test-install test; do
    run_mod guard --point "$point"
    rc_is 3
    has "  2. Do not publish now"
  done
  lang portuguese
  run_mod guard --point up
  rc_is 3
  has "╭─ ⛔ PUBLICAÇÃO NO DOCKER BLOQUEADA ─"
  # After a publication: only a network of that project blocks.
  run_mod guard --point up --project agent_1120-acme
  rc_is 3
  said "a rede agent_1120-acme_edge (192.168.0.0/20)"
  run_mod guard --point deploy --project billing
  rc_is 0
  # A check that does not finish blocks: nothing is published blind.
  delay 4
  local start=$SECONDS
  run_mod guard --point up --limit 1
  rc_is 3
  has "blocked: the Docker network check did not finish within 1 s, so nothing is published blind."
  [ $((SECONDS - start)) -lt 4 ]; check "stopped at the limit" $?
  local args
  while IFS= read -r args; do
    # shellcheck disable=SC2086  # the words of each case
    run_mod $args
    rc_is 2
  done <<'CASES'
guard
guard --point
guard --point bogus
guard --point up --project Bad!
guard --point up --project
guard --point up --bogus
guard --point up --limit 0
fix --force
CASES
}

# sonar.sh up is a publication: it runs the guard first (sonar has no suite of its own; its docker is this fake).
test_sonar_up_runs_the_guard_first() {
  fixture
  local ws="$T/sonar-ws" scripts
  scripts="$(cd "$HERE/../.." && pwd)"
  mkdir -p "$ws/scripts/lib" "$ws/custom/env" "$ws/docker/sonar"
  cp "$scripts/sonar.sh" "$MODULE" "$ws/scripts/"
  cp "$scripts/lib/env.sh" "$ws/scripts/lib/"
  printf 'SONAR_DB_PASSWORD=x\n' >"$ws/custom/env/docker-sonar.env"
  printf 'services:\n  sonarqube:\n    ulimits:\n      nofile: 131072\n      nproc: 8192\n' >"$ws/docker/sonar/compose.yaml"
  # A machine that meets the limits of sonar.sh check, so only the network guard decides here.
  mkdir -p "$T/proc/sys/vm" "$T/proc/sys/fs"
  echo 524288 >"$T/proc/sys/vm/max_map_count"
  echo 131072 >"$T/proc/sys/fs/file-max"
  printf 'MemAvailable:   8388608 kB\n' >"$T/proc/meminfo"
  export AIWP_SONAR_PROC="$T/proc"
  incident
  OUT="$(PATH="$T/bin:$PATH" bash "$ws/scripts/sonar.sh" up 2>&1)"
  RC=$?
  rc_is 3
  has "╭─ ⛔ DOCKER PUBLISHING BLOCKED ─"
  has "  2. Do not publish now"
  ! grep -q '^compose' "$FAKE_DOCKER_LOG"; check "nothing started" $?
  engine '[{"Base": "10.213.0.0/16", "Size": 24}]' '[]'
  OUT="$(PATH="$T/bin:$PATH" bash "$ws/scripts/sonar.sh" up 2>&1)"
  RC=$?
  rc_is 0
  has "SonarQube starting"
  grep -q "^compose --progress quiet --env-file $ws/custom/env/docker-sonar.env -f $ws/docker/sonar/compose.yaml up -d sonarqube$" "$FAKE_DOCKER_LOG"
  check "started after the guard passed" $?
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
