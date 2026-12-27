#!/usr/bin/env bash
# Tests scripts/my-docker.sh and my-docker.py in a temp workspace with fictitious stacks (acme-*) in custom/my-dockers/
# and its read-only copy of main, .work/custom-main/my-dockers/ (with the link data main-copy gives each stack), and a
# fake docker on PATH: no real Docker is touched. Covers the usage, the list (with and without x-run-tools), a bind
# mount against the rules refusing its stack while the other starts (absolute, ../), a busy port, down that only
# stops, the Docker network check before up, and AC-16: a stack runs from the copy with the .env and the data folder
# of the checkout, the copy unchanged; a stack not on main yet and no copy at all are refused. my-dockers-folder AC-5
# and AC-6: a copy of a main with only the old my-docker/ (made by custom-repos.sh main-copy) runs as my-dockers-<stack>
# with the new folder's .env; a stack whose data is still under the old name is refused naming aiwp docker-fix.
# shellcheck disable=SC2319  # ok reads the status of the test right before it, on purpose
set -uo pipefail

repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
work="$(mktemp -d)"
listener=""
trap '[ -n "$listener" ] && kill "$listener" 2>/dev/null; chmod -R u+w "$work" 2>/dev/null; rm -rf "$work"' EXIT

passed=0
ws=""
fx=""
out=""
rc=0

# Fails the run with the description.
fail() {
  echo "FAIL: $1" >&2
  echo "$out" >&2
  exit 1
}

# Counts one passed check, or fails with description $2 when status $1 is not 0.
ok() {
  [ "$1" -eq 0 ] || fail "$2"
  passed=$((passed + 1))
}

# Succeeds when the last output holds $1.
has() { case "$out" in *"$1"*) return 0 ;; esac; return 1; }

# Succeeds when the log of the fake commands holds a line matching the extended regex $1.
logged() { grep -Eq -- "$1" "$fx/calls.log"; }

# Prints a free local TCP port.
free_port() { python3 -I -c 'import socket; s = socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])'; }

# The fake docker, and links to the few real commands the scripts need, so nothing else on this machine is reached.
make_bin() {
  local bin="$work/bin" sys="$work/sys" c
  mkdir -p "$bin" "$sys"
  for c in bash sh python3 cat tr touch mkdir rm basename dirname env sleep grep sed head cut mv cp chmod ln git tar \
    mktemp readlink; do
    ln -sf "$(command -v "$c")" "$sys/$c"
  done
  cat >"$bin/docker" <<'STUB'
#!/usr/bin/env bash
echo "docker $*" >>"$FAKE_FX/calls.log"
fx="$FAKE_FX"
cmd="$1"
shift
case "$cmd" in
  compose)
    project="" sub="" kind=yaml
    while [ $# -gt 0 ]; do
      case "$1" in
        -p) project="$2"; shift ;;
        --env-file | -f) shift ;;
        --no-path-resolution) kind=raw ;;
        --format) [ "$kind" = raw ] || kind=json; shift ;;
        *) [ -n "$sub" ] || sub="$1" ;;
      esac
      shift
    done
    case "$sub" in
      config)
        f="$fx/$project.$kind"
        [ -f "$f" ] || { echo "no configuration file provided: not found" >&2; exit 1; }
        cat "$f" ;;
      up) exit "${FAKE_UP_RC:-0}" ;;
      *) exit 0 ;;
    esac ;;
  ps) cat "$fx/ps" 2>/dev/null; exit 0 ;;
  inspect) cat "$fx/inspect.json" ;;
  volume)
    case "$1" in
      ls) cat "$fx/volumes" 2>/dev/null; exit 0 ;;
      *) exit 0 ;;
    esac ;;
  image)
    case "$1" in
      inspect) exit 1 ;;
      *) exit 0 ;;
    esac ;;
  *) exit 0 ;;
esac
STUB
  chmod +x "$bin"/*
  export PATH="$bin:$sys"
}

# A stack $1 of the copy of main: its folder with a compose.yaml and the link data to its data folder in the checkout,
# as scripts/custom-repos.sh main-copy makes it.
on_main() {
  mkdir -p "$copy/$1"
  printf 'name: my-dockers-%s\n' "$1" >"$copy/$1/compose.yaml"
  ln -s "../../../../custom/my-dockers/$1/data" "$copy/$1/data"
}

# A fresh workspace with two fictitious stacks, in the checkout and in the copy of main: acme-cache (a named volume, a
# port, an x-run-tools block) and acme-store (one bind mount, written as $1 and resolved to $2; no x-run-tools).
fresh() {
  ws="$work/ws-$1"
  fx="$work/fx-$1"
  local stacks="$ws/custom/my-dockers"
  copy="$ws/.work/custom-main/my-dockers"
  mkdir -p "$ws/scripts" "$stacks/acme-cache" "$stacks/acme-store" "$fx"
  on_main acme-cache
  on_main acme-store
  cp "$repo/scripts/my-docker.sh" "$repo/scripts/my-docker.py" "$repo/scripts/docker_stacks.py" \
    "$repo/scripts/docker-network.py" "$ws/scripts/"
  : >"$fx/calls.log"
  : >"$fx/ps"
  printf '[]\n' >"$fx/inspect.json"
  export FAKE_FX="$fx"
  unset FAKE_UP_RC AIWP_NET_DOCKER AIWP_NET_HOST_JSON AIWP_CUSTOM_DIR
  cache_port="$(free_port)"
  printf 'name: my-dockers-acme-cache\n' >"$stacks/acme-cache/compose.yaml"
  printf 'name: my-dockers-acme-store\n' >"$stacks/acme-store/compose.yaml"
  cat >"$fx/my-dockers-acme-cache.json" <<JSON
{"name": "my-dockers-acme-cache", "services": {"cache": {"image": "acme/cache:7",
 "ports": [{"host_ip": "127.0.0.1", "target": 6379, "published": "$cache_port"}],
 "volumes": [{"type": "volume", "source": "data", "target": "/data"}]}}}
JSON
  cp "$fx/my-dockers-acme-cache.json" "$fx/my-dockers-acme-cache.raw"
  cat >"$fx/my-dockers-acme-cache.yaml" <<YAML
name: my-dockers-acme-cache
services:
  cache:
    image: acme/cache:7
    x-run-tools:
      title: Acme cache
      url: http://localhost:$cache_port
YAML
  store "./data" "$copy/acme-store/data"
}

# Writes the config of acme-store with one bind mount: written as $1, resolved to $2.
store() {
  local kind source
  for kind in raw json; do
    if [ "$kind" = raw ]; then source="$1"; else source="$2"; fi
    printf '{"name": "my-dockers-acme-store", "services": {"store": {"image": "acme/store:16", "volumes":
 [{"type": "bind", "source": "%s", "target": "/var/lib/data", "bind": {"create_host_path": true}}]}}}\n' \
      "$source" >"$fx/my-dockers-acme-store.$kind"
  done
  printf 'name: my-dockers-acme-store\nservices:\n  store:\n    image: acme/store:16\n' >"$fx/my-dockers-acme-store.yaml"
}

# Writes the config of a plain stack $1 (one service, no port, no mount) for the fake docker.
plain() {
  local kind
  for kind in json raw; do
    printf '{"name": "my-dockers-%s", "services": {"app": {"image": "acme/%s:1"}}}\n' "$1" "$1" >"$fx/my-dockers-$1.$kind"
  done
  printf 'name: my-dockers-%s\nservices:\n  app:\n    image: acme/%s:1\n' "$1" "$1" >"$fx/my-dockers-$1.yaml"
}

# Runs my-docker.sh of the temp workspace with the arguments given.
run() {
  rc=0
  out="$(bash "$ws/scripts/my-docker.sh" "$@" 2>&1)" || rc=$?
}

# Prints field $2 of stack $1 from the last list --json output.
field() {
  printf '%s' "$out" | python3 -I -c 'import json, sys
stacks = {s["id"]: s for s in json.load(sys.stdin)["stacks"]}
value = stacks.get(sys.argv[1], {}).get(sys.argv[2], "absent")
print(json.dumps(value) if isinstance(value, list) else value)' "$1" "$2"
}

# Prints every entry of a folder, links not followed: path, mode, and content or link target, sorted.
listing="$work/listing.py"
cat >"$listing" <<'PY'
import os, stat, sys
for top, dirs, files in sorted(os.walk(sys.argv[1])):
    for name in sorted(dirs + files):
        path = os.path.join(top, name)
        info = os.lstat(path)
        body = os.readlink(path) if stat.S_ISLNK(info.st_mode) else ''
        if stat.S_ISREG(info.st_mode):
            body = open(path, encoding='utf-8').read()
        print(path, oct(info.st_mode), repr(body))
PY

make_bin

# Usage: help, no command, unknown command, bad ids, extra arguments, a stack that does not exist.
fresh usage
run --help
ok "$rc" "--help: exit 0"
has "Usage: bash scripts/my-docker.sh"; ok $? "--help: prints the usage"
run
[ "$rc" -eq 2 ]; ok $? "no command: exit 2"
run start x
[ "$rc" -eq 2 ]; ok $? "unknown command: exit 2"
run up
[ "$rc" -eq 2 ]; ok $? "up without a stack: exit 2"
run down 'Bad;id'
[ "$rc" -eq 2 ]; ok $? "a malformed id: exit 2"
run list --yaml
[ "$rc" -eq 2 ]; ok $? "list with a bad option: exit 2"
run status x
[ "$rc" -eq 2 ]; ok $? "status with an argument: exit 2"
run up acme-nothing
[ "$rc" -eq 2 ]; ok $? "a stack custom/my-dockers/ does not hold: exit 2"
has "not a stack of custom/my-dockers/: acme-nothing"; ok $? "names the unknown stack"

# The list: title and URL from x-run-tools, else the folder name; the project, the port, the folder.
fresh list
run list --json
ok "$rc" "list --json: exit 0"
[ "$(field acme-cache title)" = "Acme cache" ]; ok $? "list: the title of x-run-tools"
[ "$(field acme-cache url)" = "http://localhost:$cache_port" ]; ok $? "list: the URL of x-run-tools"
[ "$(field acme-store title)" = acme-store ]; ok $? "list: no x-run-tools, the folder name"
[ "$(field acme-cache project)" = my-dockers-acme-cache ]; ok $? "list: the compose project my-dockers-<stack>"
[ "$(field acme-cache ports)" = "[$cache_port]" ]; ok $? "list: the published port"
[ "$(field acme-store missing)" = "[]" ]; ok $? "list: a relative bind inside the folder is fine"
[ "$(printf '%s' "$out" | python3 -I -c 'import json, sys; print(json.load(sys.stdin)["folder"])')" = custom/my-dockers ]
ok $? "list: names the folder of the stacks"
run status
ok "$rc" "status: exit 0"
has "| acme-cache | stopped | http://localhost:$cache_port |"; ok $? "status: a Markdown table"

# AC-2: a bind mount to an absolute path refuses that stack, naming the mount; the other stack ticked starts.
fresh absolute
store /srv/acme/data /srv/acme/data
run up acme-store acme-cache
[ "$rc" -eq 1 ]; ok $? "absolute bind: exit 1"
has "refused: acme-store: bind mount refused: service store mounts /srv/acme/data at /var/lib/data, an absolute path"
ok $? "absolute bind: names the service and the mount"
logged "^docker compose -p my-dockers-acme-cache -f .*/acme-cache/compose.yaml up -d --build --wait"
ok $? "absolute bind: the other stack starts"
! logged "-p my-dockers-acme-store .* up "; ok $? "absolute bind: the refused stack never reaches compose up"

# A relative bind that leaves the stack folder is refused too.
fresh outside
store ../shared "$copy/shared"
run up acme-store
[ "$rc" -eq 1 ]; ok $? "../ bind: exit 1"
has "service store mounts ../shared at /var/lib/data, outside .work/custom-main/my-dockers/acme-store"
ok $? "../ bind: the reason"

# AC-3: a busy host port refuses the stack, naming the port.
fresh busy
python3 -I -c 'import socket, sys, time
s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(("127.0.0.1", int(sys.argv[1]))); s.listen()
time.sleep(60)' "$cache_port" &
listener=$!
for _ in 1 2 3 4 5 6 7 8 9 10; do python3 -I -c 'import socket, sys; socket.create_connection(("127.0.0.1", int(sys.argv[1])), 1)' "$cache_port" 2>/dev/null && break; sleep 0.2; done
run up acme-cache
[ "$rc" -eq 1 ]; ok $? "busy port: exit 1"
has "refused: acme-cache: port $cache_port busy: another process"; ok $? "busy port: names the port"
! logged " up "; ok $? "busy port: compose up never runs"
kill "$listener" 2>/dev/null
wait "$listener" 2>/dev/null
listener=""

# The env file of the stack: passed only when it exists.
fresh env
run up acme-cache
ok "$rc" "up: exit 0"
! logged "env-file"; ok $? "no .env: no --env-file"
has "| acme-cache |"; ok $? "up: ends with the table of the stacks named"
printf 'X=1\n' >"$ws/custom/my-dockers/acme-cache/.env"
run up acme-cache
logged "^docker compose -p my-dockers-acme-cache --env-file $ws/custom/my-dockers/acme-cache/.env -f $copy/acme-cache/"
ok $? "a .env in the stack folder of the checkout: passed with --env-file, the compose file of the copy"
FAKE_UP_RC=1 run up acme-cache
[ "$rc" -eq 1 ]; ok $? "compose up fails: exit 1"
has "rollback-latest"; ok $? "compose up fails: says where the previous images are"

# AC-4: down stops the containers; never a down, rm, volume or image removal.
fresh down
run down acme-cache acme-store
ok "$rc" "down: exit 0"
logged "^docker compose -p my-dockers-acme-cache -f .*/acme-cache/compose.yaml stop$"; ok $? "down: compose stop of the project"
logged "^docker compose -p my-dockers-acme-store -f .*/acme-store/compose.yaml stop$"; ok $? "down: each stack named"
! logged "compose .* (down|rm)|volume rm|docker rm |image rm| -v"; ok $? "down: never removes a container, volume or image"

# The Docker network check: while a Docker network collides with a network of this machine, up starts nothing (exit 3,
# box C). The check sees the fake engine of the docker-network suite.
fresh netguard
printf '#!/usr/bin/env bash\nexec python3 -I %q "$@"\n' "$repo/scripts/tests/docker-network/fake-docker.py" >"$fx/netdocker"
chmod +x "$fx/netdocker"
printf '{"routes": [{"dst": "192.168.0.0/24", "dev": "wlp2s0"}], "gateways": ["192.168.0.1"], "dns": ["192.168.0.1"]}\n' >"$fx/host.json"
python3 -I -c 'import json, sys
net = {"Name": "billing_default", "Id": "ab" * 32, "Driver": "bridge", "IPAM": {"Config": [{"Subnet": "192.168.0.0/20"}]},
       "Labels": {"com.docker.compose.project": "billing"}}
json.dump({"answers": True, "info": {"DefaultAddressPools": [{"Base": "10.213.0.0/16", "Size": 24}]}, "networks": [net]},
          open(sys.argv[1], "w"))' "$fx/net.json"
export AIWP_NET_DOCKER="$fx/netdocker" AIWP_NET_HOST_JSON="$fx/host.json" FAKE_DOCKER_STATE="$fx/net.json"
run up acme-cache
[ "$rc" -eq 3 ]; ok $? "network conflict: exit 3"
has "DOCKER PUBLISHING BLOCKED"; ok $? "network conflict: box C"
has "blocked: no stack started"; ok $? "network conflict: says nothing started"
! logged "compose .*up|^docker tag"; ok $? "network conflict: nothing started or tagged"
unset AIWP_NET_DOCKER AIWP_NET_HOST_JSON FAKE_DOCKER_STATE

# AC-16: the stack runs from the read-only copy of main, reads the filled .env of the checkout and writes its data in
# the checkout's data folder, made by up; the copy stays unchanged.
fresh ac16
printf 'STORE_KEY=s3cr3t\n' >"$ws/custom/my-dockers/acme-store/.env"
chmod -R a-w "$ws/.work/custom-main"
before="$(python3 -I "$listing" "$ws/.work/custom-main")"
run up acme-store
ok "$rc" "AC-16: up from the copy: exit 0"
logged "^docker compose -p my-dockers-acme-store --env-file $ws/custom/my-dockers/acme-store/.env \
-f $copy/acme-store/compose.yaml up -d --build --wait"
ok $? "AC-16: compose runs the copy's file with the checkout's .env"
[ -d "$ws/custom/my-dockers/acme-store/data" ] && [ ! -L "$ws/custom/my-dockers/acme-store/data" ]
ok $? "AC-16: the data folder made in the checkout"
has "made: custom/my-dockers/acme-store/data"; ok $? "AC-16: says it made the data folder"
[ "$(python3 -I -c 'import os, sys; print(os.path.realpath(sys.argv[1]))' "$copy/acme-store/data")" = \
  "$(cd "$ws/custom/my-dockers/acme-store/data" && pwd -P)" ]
ok $? "AC-16: the copy's link data is the checkout's data folder"
printf 'row\n' >"$copy/acme-store/data/db"
[ "$(cat "$ws/custom/my-dockers/acme-store/data/db")" = row ]
ok $? "AC-16: data written through the copy lands in the checkout"
[ "$(python3 -I "$listing" "$ws/.work/custom-main")" = "$before" ]; ok $? "AC-16: the copy unchanged, read-only"

# A stack of the checkout not on main of custom/ yet: listed and refused; with no copy at all, every stack refused.
fresh notmain
mkdir -p "$ws/custom/my-dockers/acme-new"
printf 'name: my-dockers-acme-new\n' >"$ws/custom/my-dockers/acme-new/compose.yaml"
run list --json
[ "$(field acme-new missing)" = '["not on main of custom/ yet: commit it and /promote main custom"]' ]
ok $? "not on main: listed with the reason"
run up acme-new acme-cache
[ "$rc" -eq 1 ]; ok $? "not on main: exit 1"
has "refused: acme-new: not on main of custom/ yet"; ok $? "not on main: refused"
! logged "-p my-dockers-acme-new"; ok $? "not on main: compose never reads it"
logged "^docker compose -p my-dockers-acme-cache .* up -d "; ok $? "not on main: the other stack starts"
chmod -R u+w "$ws/.work" && rm -rf "$ws/.work"
run up acme-cache
[ "$rc" -eq 1 ]; ok $? "no copy: exit 1"
has "refused: acme-cache: no read-only copy of main of custom/: bash scripts/aiwp-cmds.sh custom-main"
ok $? "no copy: names the command that makes it"

# my-dockers-folder AC-5: main of custom/ holds only the old my-docker/redis/ (name: my-docker-redis), the checkout
# holds custom/my-dockers/redis/.env; the copy made again links its data to the new folder, and up runs compose as
# my-dockers-redis with that .env and the copy's compose file.
fresh ac5
mkdir -p "$ws/scripts/lib"
cp "$repo/scripts/custom-repos.sh" "$ws/scripts/"
cp "$repo/scripts/lib/projects.sh" "$repo/scripts/lib/item-history.sh" "$repo/scripts/lib/type-legacy.sh" \
  "$repo/scripts/lib/type-journal.sh" "$ws/scripts/lib/"
chmod -R u+w "$ws/.work" && rm -rf "$ws/.work" "$ws/custom"
mkdir -p "$ws/custom/my-docker/redis"
printf 'name: my-docker-redis\n' >"$ws/custom/my-docker/redis/compose.yaml"
git -C "$ws/custom" init -q -b main
git -C "$ws/custom" add -A
GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 git -C "$ws/custom" -c user.name=acme -c user.email=acme@example.com \
  commit -q -m "chore: redis"
mkdir -p "$ws/custom/my-dockers/redis"
printf 'KEY=new\n' >"$ws/custom/my-dockers/redis/.env"
rm -rf "$ws/custom/my-docker"
plain redis
rc=0
out="$(bash "$ws/scripts/custom-repos.sh" main-copy 2>&1)" || rc=$?
ok "$rc" "AC-5: main-copy of a main with only my-docker/: exit 0"
[ "$(readlink "$ws/.work/custom-main/my-docker/redis/data")" = "../../../../custom/my-dockers/redis/data" ]
ok $? "AC-5: the old folder of the copy links its data to custom/my-dockers/redis/data"
run up redis
ok "$rc" "AC-5: up redis from the legacy copy: exit 0"
logged "^docker compose -p my-dockers-redis --env-file $ws/custom/my-dockers/redis/.env \
-f $ws/.work/custom-main/my-docker/redis/compose.yaml up -d --build --wait"
ok $? "AC-5: compose runs -p my-dockers-redis, the new folder's .env and the copy's compose file"

# my-dockers-folder AC-6: a volume of the old project with no new one refuses postgres naming aiwp docker-fix, and
# redis starts; a .env left in custom/my-docker/redis/ refuses redis the same way; list and status name the old folder.
fresh ac6
on_main postgres
on_main redis
mkdir -p "$ws/custom/my-dockers/postgres" "$ws/custom/my-dockers/redis"
plain postgres
plain redis
printf 'my-docker-postgres_pgdata\n' >"$fx/volumes"
run up postgres redis
[ "$rc" -eq 1 ]; ok $? "AC-6: a stack refused: exit 1"
has "refused: postgres: its data is still in my-docker-postgres_pgdata of the old project my-docker-postgres: run aiwp docker-fix"
ok $? "AC-6: the old volume refuses postgres, naming aiwp docker-fix"
! logged "-p my-dockers-postgres .*up -d"; ok $? "AC-6: postgres never reaches compose up"
logged "^docker compose -p my-dockers-redis -f .*/redis/compose.yaml up -d"; ok $? "AC-6: redis starts"
printf 'my-docker-postgres_pgdata\nmy-dockers-postgres_pgdata\n' >"$fx/volumes"
mkdir -p "$ws/custom/my-docker/redis"
printf 'KEY=old\n' >"$ws/custom/my-docker/redis/.env"
: >"$fx/calls.log"
run up redis postgres
[ "$rc" -eq 1 ]; ok $? "AC-6: the old .env: exit 1"
has "refused: redis: .env of custom/my-docker/redis not in custom/my-dockers/redis: run aiwp docker-fix"
ok $? "AC-6: a .env of the old folder refuses redis, naming aiwp docker-fix"
logged "^docker compose -p my-dockers-postgres -f .* up -d"; ok $? "BR-4: postgres, its volume carried, starts"
run status
has "attention: custom/my-docker/ is the old home of the stacks and is not read: aiwp docker-fix moves them"
ok $? "BR-4: status names the old folder and aiwp docker-fix"

echo "suite ok: my-docker ($passed checks)"
