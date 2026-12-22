# shellcheck shell=bash
# The new parity scenarios of aiwp-cmds, product side: the Docker copies (up, down, status, close, _destroy-copies), the
# final stack (deploy, rollback) and the playground. A fragment, sourced after product.sh, whose header says how it runs
# and whose s_ helpers it uses; docker is always the suite's stub (docker_stub, dock) or absent, never the machine's.
# SC2319, SC2154, SC2034, SC2329: as in product.sh.
# shellcheck disable=SC2319,SC2154,SC2034,SC2329

# Writes a docker, in the folder S_DOCKER, before the suite's stub: a call that starts with S_DOCKER_FAIL fails; one that
# holds S_SWAP_ON puts S_SWAP_STATE in place of the state of the fake network engine (FAKE_DOCKER_STATE) first.
s_docker_shim() {
  S_DOCKER="$BASE/docker-shim.$CURRENT"
  mkdir -p "$S_DOCKER"
  {
    printf '#!/usr/bin/env bash\nstub=%q\n' "$BASE/bin/docker"
    cat <<'SHIM'
if [ -n "${S_SWAP_ON:-}" ]; then
  case " $* " in *"$S_SWAP_ON"*) cp "$S_SWAP_STATE" "$FAKE_DOCKER_STATE" ;; esac
fi
if [ -n "${S_DOCKER_FAIL:-}" ]; then
  case "$*" in "$S_DOCKER_FAIL"*) echo "refused by the test" >&2; exit 1 ;; esac
fi
exec "$stub" "$@"
SHIM
  } >"$S_DOCKER/docker"
  chmod +x "$S_DOCKER/docker"
}

# aiwp-cmds.sh with that docker first on PATH; output in OUT.
s_dock() {
  PATH="$S_DOCKER:$PATH" run "$@"
}

# A clone of app with a compose file, the stub of docker and its shim; S_GROUP is the copy group of its work.
s_docker_work() {
  S_GROUP=agent_1116-sample-change
  fixture
  docker_stub
  stub_config
  s_docker_shim
  run open "$W" app
  rc_is 0
  printf 'services: {}\n' >"$(clone)/compose.yaml"
}

# S-308 (I-284, I-306): close with a copy group recorded and no docker on PATH: the group is not destroyed, said, and the
# folder goes; close fetches nothing, so a remote that does not answer keeps every other check.
test_s_308() {
  s_docker_work
  rm -f "$(clone)/compose.yaml"
  printf 'name: "%s"\n' "$S_GROUP" >"$R/.work/clones/$W/agent-app.compose.yaml"
  PATH="$(s_path_without docker)" run close "$W"
  rc_is 0
  has "Docker: not reachable: no copy destroyed"
  has "attention: a copy group of .work/clones/$W was not destroyed (above); the folder goes anyway"
  has "closed: .work/clones/$W"
  local w2="2026-11-17-second" c
  run open "$w2" app
  rc_is 0
  c="$R/.work/clones/$w2/app"
  s_remote off "$c"
  printf 'x\n' >"$c/dirty.txt"
  s_dock close "$w2"
  rc_is 1
  has "app: files changed and not committed"
  hasnt "commits not on the remote"
  rm -f "$c/dirty.txt"
  s_dock close "$w2"
  rc_is 0
  has "closed: .work/clones/$w2"
}

# S-320 (I-317, I-321, I-324, I-325): up with no argument, an unknown clone, no docker, no python3.
test_s_320() {
  s_docker_work
  dock up
  rc_is 2
  has "usage: up <work>/<clone> [-- <docker compose options>...]"
  dock up "$W/none"
  rc_is 1
  has "error: not found: $W/none"
  PATH="$(s_path_without docker)" run up "$W/app"
  rc_is 1
  has "error: docker not found"
  PATH="$BASE/bin:$(s_path_without python3)" run up "$W/app"
  rc_is 1
  has "error: python3 not found"
  ! grep -q compose "$DOCKER_LOG"; check "nothing published" $?
}

# S-322 (I-335, I-451, I-1404): the network check after up reads the group of the override whatever the helper answered: an up
# the helper refuses (AIWP_CUSTOM_DIR of the environment, not a folder) still destroys the group of the up before it when
# its network collides, exit 3; a group that cannot be taken down is an attention line.
test_s_322() {
  s_docker_work
  export FAKE_DOCKER_STATE="$BASE/net.$CURRENT.json" S_SWAP_STATE="$BASE/net-after.$CURRENT.json"
  net_engine "$FAKE_DOCKER_STATE"
  net_engine "$S_SWAP_STATE" 192.168.0.0/20 "$S_GROUP"
  s_dock up "$W/app"
  rc_is 0
  has "published: $S_GROUP"
  clone >"$STUB/containers/$S_GROUP"
  : >"$DOCKER_LOG"
  AIWP_CUSTOM_DIR="$BASE/no-custom" S_SWAP_ON=" config --format json " s_dock up "$W/app"
  rc_is 3
  has "refused: AIWP_CUSTOM_DIR is not a folder: $BASE/no-custom"
  has "blocked: a network of $S_GROUP collides with a network of this machine: $S_GROUP goes down now"
  has "destroyed: $S_GROUP (1 containers"
  ! grep -q ' up -d' "$DOCKER_LOG"; check "nothing published" $?
  net_engine "$FAKE_DOCKER_STATE"
  AIWP_CUSTOM_DIR="$R/custom" S_SWAP_ON=" up -d --build " S_DOCKER_FAIL="rm -f" s_dock up "$W/app"
  rc_is 3
  has "published: $S_GROUP"
  has "attention: could not remove the containers of $S_GROUP"
  has "attention: $S_GROUP could not be taken down: stop it by hand (docker compose -p $S_GROUP down) before anything else"
  unset S_SWAP_STATE FAKE_DOCKER_STATE
}

# S-325 (I-347, I-349, I-350): down with no argument and with two, an unknown clone, no docker.
test_s_325() {
  s_docker_work
  dock down
  rc_is 2
  has "usage: down <work>/<clone>"
  dock down "$W/app" "$W/app"
  rc_is 2
  has "usage: down <work>/<clone>"
  dock down "$W/none"
  rc_is 1
  has "error: not found: $W/none"
  PATH="$(s_path_without docker)" run down "$W/app"
  rc_is 1
  has "error: docker not found"
}

# S-326 (I-357, I-359, I-360, I-1405): deploy passes a second argument that is no branch to docker compose; --help is taken for a
# repo; without lib/projects.sh and without docker it refuses.
test_s_326() {
  fixture
  docker_stub
  stub_config "" app
  dock deploy app --pull always
  rc_is 0
  has "deploy: app from projects/app developer at "
  grep -qx 'docker compose -p app --pull always up -d --build' "$DOCKER_LOG"; check "the option reached docker compose" $?
  : >"$DOCKER_LOG"
  dock deploy --help
  rc_is 1
  has "error: repo not found: --help"
  mv "$R/scripts/lib/projects.sh" "$R/scripts/lib/projects.off"
  dock deploy app
  rc_is 1
  has "error: scripts/lib/projects.sh not found"
  mv "$R/scripts/lib/projects.off" "$R/scripts/lib/projects.sh"
  PATH="$(s_path_without docker)" run deploy app
  rc_is 1
  has "error: docker not found"
  eq "docker was not called again" "" "$(cat "$DOCKER_LOG")"
}

# S-327 (I-363, I-370, I-373, I-374, I-380, I-387): deploy of a stack with no project name, of a repo with no main, of main with a remote
# that does not answer (the local main), and a docker compose up that fails.
test_s_327() {
  fixture
  docker_stub
  printf '{"services":{}}\n' >"$STUB/config.json"
  dock deploy app
  rc_is 1
  has "error: no compose project in projects/app"
  stub_config "" nomain
  local_repo nomain
  git -C "$R/projects/nomain" branch -q -D main
  dock deploy nomain main
  rc_is 1
  has "error: nomain has no main to deploy"
  [ -d "$R/.work/deploy" ] && [ ! -e "$R/.work/deploy/nomain-main" ]; check "its checkout is gone" $?
  local app="$R/projects/app"
  stub_config "" app
  printf 'services: {}\n' >"$app/compose.yaml"
  git -C "$app" add compose.yaml
  git -C "$app" commit -q -m stack
  git -C "$app" branch -f main developer
  s_remote off "$app"
  dock deploy app main
  rc_is 0
  has "attention: could not fetch main from the remote of app; deploying the local main"
  has "deploy: app from projects/app main at $(git -C "$app" rev-parse --short main)"
  UP_FAILS=1 dock deploy app
  rc_is 1
  has "deploy: app from projects/app developer at $(git -C "$app" rev-parse --short developer)"
  has "error: docker compose up failed (exit 1); the images before it are <name>:rollback-latest: bash scripts/aiwp-cmds.sh rollback app"
  hasnt "deployed:"
}

# S-328 (I-390, I-392, I-393, I-398): rollback with no argument, with docker compose options, without docker, and with a network
# that collides once the stack is up again (taken down, exit 3).
test_s_328() {
  fixture
  docker_stub
  stub_config "" app
  s_docker_shim
  export FAKE_DOCKER_STATE="$BASE/net.$CURRENT.json" S_SWAP_STATE="$BASE/net-after.$CURRENT.json"
  net_engine "$FAKE_DOCKER_STATE"
  net_engine "$S_SWAP_STATE" 192.168.0.0/20 app
  s_dock rollback
  rc_is 2
  has "usage: rollback <repo> [-- <docker compose options>...]"
  s_dock rollback app -- --profile web
  rc_is 0
  has "rolled back: app-web <- app-web:rollback-latest"
  grep -qx 'docker compose --profile web up -d --no-build' "$DOCKER_LOG"; check "the options reached docker compose" $?
  PATH="$(s_path_without docker)" run rollback app
  rc_is 1
  has "error: docker not found"
  : >"$DOCKER_LOG"
  S_SWAP_ON=" up -d --no-build " s_dock rollback app
  rc_is 3
  has "blocked: a network of app collides with a network of this machine: app goes down now"
  grep -qx 'docker compose down' "$DOCKER_LOG"; check "the stack went down, its volumes kept" $?
  unset S_SWAP_STATE FAKE_DOCKER_STATE
}

# S-329 (I-401, I-1407): playground needs python3; --status of a target that is none prints the error and goes on with every
# playground, exit 0.
test_s_329() {
  fixture
  cp "$SCRIPT_DIR/playground.py" "$R/scripts/"
  run open "$W" app
  rc_is 0
  PATH="$(s_path_without python3)" run playground "$W/app"
  rc_is 1
  has "error: python3 not found"
  mkdir -p "$R/.work/playgrounds/$W/app" "$R/.work/playgrounds/final/app"
  printf '{"target": "%s/app", "services": []}\n' "$W" >"$R/.work/playgrounds/$W/app/playground.json"
  printf '{"target": "app", "services": []}\n' >"$R/.work/playgrounds/final/app/playground.json"
  run playground --status custom
  rc_is 0
  has "error: the playground runs <work>/<clone> or a repo of projects/: custom"
  has "playground: $W/app stopped ports=-"
  has "playground: app stopped ports=-"
}

# S-330 (I-429, I-433, I-434): status and close of the copies: a list that fails (its volumes cannot be read), a work with no
# clone and one with no group (nothing destroyed), no docker.
test_s_330() {
  s_docker_work
  local w2="2026-11-17-empty" w3="2026-11-18-no-group" w4="2026-11-19-no-docker" bare
  printf 'name: "%s"\n' "$S_GROUP" >"$R/.work/clones/$W/agent-app.compose.yaml"
  S_DOCKER_FAIL="volume ls" s_dock status "$W"
  rc_is 0
  has "  copy: the groups could not be listed"
  S_DOCKER_FAIL="volume ls" s_dock close "$W" --discard
  rc_is 0
  has "attention: a copy group of .work/clones/$W was not destroyed (above); the folder goes anyway"
  has "closed: .work/clones/$W"
  mkdir -p "$R/.work/clones/$w2"
  : >"$DOCKER_LOG"
  s_dock close "$w2"
  rc_is 0
  eq "a work with no clone" "closed: .work/clones/$w2" "$OUT"
  eq "docker not called" "" "$(cat "$DOCKER_LOG")"
  run open "$w3" app
  rc_is 0
  s_dock close "$w3"
  rc_is 0
  eq "a work with no group" "closed: .work/clones/$w3" "$OUT"
  run open "$w4" app
  rc_is 0
  bare="$(s_path_without docker)"
  PATH="$bare" run status "$w4"
  rc_is 0
  has "Docker: not reachable"
  PATH="$bare" run close "$w4"
  rc_is 0
  has "Docker: not reachable: no copy destroyed"
  has "closed: .work/clones/$w4"
}

# S-331 (I-440, I-443): _destroy-copies with no argument and with two is a usage error; of a clone, exit 1 when its group
# stays, 0 when it goes.
test_s_331() {
  s_docker_work
  local usage="usage: _destroy-copies <work>[/<clone>]"
  s_dock _destroy-copies
  rc_is 2
  has "$usage"
  s_dock _destroy-copies "$W/app" "$W"
  rc_is 2
  has "$usage"
  clone >"$STUB/containers/$S_GROUP"
  S_DOCKER_FAIL="rm -f" s_dock _destroy-copies "$W/app"
  rc_is 1
  has "attention: could not remove the containers of $S_GROUP"
  s_dock _destroy-copies "$W/app"
  rc_is 0
  has "destroyed: $S_GROUP (1 containers"
}

# S-397 (I-1103, I-1106): _destroy-copies with no argument, exit 2; of a whole work whose group cannot be destroyed, exit 1.
test_s_397() {
  s_docker_work
  s_dock _destroy-copies
  rc_is 2
  has "usage: _destroy-copies <work>[/<clone>]"
  clone >"$STUB/containers/$S_GROUP"
  S_DOCKER_FAIL="rm -f" s_dock _destroy-copies "$W"
  rc_is 1
  has "attention: could not remove the containers of $S_GROUP"
  [ -d "$(clone)" ]; check "the clone stays" $?
}
