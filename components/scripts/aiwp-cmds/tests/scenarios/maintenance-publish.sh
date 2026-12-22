# shellcheck shell=bash
# The new parity scenarios of aiwp-cmds, maintenance side: publish and the Docker copies in status and close. A
# fragment whose way to run and s_ helpers are those of maintenance.sh; docker is always the suite's fake, first on
# PATH, or absent, never the machine's.
# SC2016, SC2319, SC2329, SC2154, SC2034: as in maintenance.sh.
# shellcheck disable=SC2016,SC2319,SC2329,SC2154,SC2034

# Prints a folder with a docker that fails a call starting with S_DOCKER_FAIL and passes the others to the suite's fake.
s_docker_shim() {
  local dir="$BASE/docker-shim.$CURRENT"
  mkdir -p "$dir"
  {
    printf '#!/usr/bin/env bash\nstub=%q\n' "$BASE/bin/docker"
    cat <<'SHIM'
if [ -n "${S_DOCKER_FAIL:-}" ]; then
  case "$*" in "$S_DOCKER_FAIL"*) echo "refused by the test" >&2; exit 1 ;; esac
fi
exec "$stub" "$@"
SHIM
  } >"$dir/docker"
  chmod +x "$dir/docker"
  printf '%s\n' "$dir"
}

# Writes what docker compose config answers for the tool acme-tool of a clone: one service, one published port.
s_tool_config() { # clone
  printf '{"name":"acme-tool","services":{"web":{"build":{"context":"%s/workspace/tools/acme-tool","dockerfile":"Dockerfile"},"ports":[{"target":80,"published":"8080","protocol":"tcp"}]}}}\n' \
    "$1" >"$DSTUB/config.json"
}

# S-308 (I-284, I-306): close with a copy group recorded and no docker on PATH: the group is not destroyed, said, and the
# folder goes; an origin that cannot be fetched stops close, its other checks skipped for that clone.
test_s_308() {
  fixture
  run open "$B"
  rc_is 0
  local c w2="$TODAY-second-change"
  printf 'name: "agent_%s-sample-change--acme-tool"\n' "$(date +%m%d)" >"$R/.work/clones/$W/agent-acme-tool.compose.yaml"
  PATH="$(s_path_without docker)" run close "$W"
  rc_is 0
  has "Docker: not reachable: no copy destroyed"
  has "attention: a Docker copy group of .work/clones/$W was not destroyed (above); the folder goes anyway"
  has "closed: .work/clones/$W"
  [ ! -e "$R/.work/clones/$W" ]; check "the folder is gone" $?
  run open feat/second-change
  rc_is 0
  c="$(s_clone_of "$w2")"
  s_remote off "$c"
  printf 'x\n' >"$c/dirty.txt"
  run close "$w2"
  rc_is 1
  has "claude-cli-agents-workspace: origin could not be fetched: what the remote has is unknown"
  hasnt "files changed and not committed"
  s_remote on "$c"
  run close "$w2"
  rc_is 1
  has "claude-cli-agents-workspace: files changed and not committed"
  hasnt "origin could not be fetched"
  [ -d "$c" ]; check "the clone stays" $?
}

# S-321 (I-318, I-340, I-341): publish --help prints the usage; a tool changed with a docker that does not answer: exit 1; with one
# that does, its copy goes up and its ports file is written beside the clone.
test_s_321() {
  fixture
  proofs_on_developer
  run open "$B"
  rc_is 0
  run publish --help
  rc_is 0
  has "Usage: bash tests/caw-work.sh <command> [args] [--help]"
  tool_in_clone acme-tool 'services: {}'
  s_tool_config "$C"
  local ports="$R/.work/clones/$W/agent-acme-tool.ports.env"
  DOCKER_DOWN=1 run publish "$W"
  rc_is 1
  has "copy: workspace/tools/acme-tool"
  has "Docker: not reachable"
  [ ! -e "$ports" ]; check "no ports file" $?
  run publish "$W"
  rc_is 0
  has "published: agent_$(date +%m%d)-sample-change--acme-tool"
  [ -s "$ports" ]; check "the ports file is written" $?
}

# S-323 (I-332, I-1444): publish of a second clone of the work, a tool and a path of the installer changed there, with no
# installed workspace: the attention line of the configuration, and the line of the test installation, which names
# claude-cli-agents-workspace though the installation runs from the second clone.
test_s_323() {
  fixture
  proofs_on_developer
  run open "$B"
  rc_is 0
  local second="$R/.work/clones/$W/second" stub="$BASE/test-install.$CURRENT"
  git clone -q "$C" "$second" 2>/dev/null
  git -C "$second" remote set-url origin "$REMOTE"
  git -C "$second" config caw.branch "$B"
  mkdir -p "$second/workspace/tools/acme-tool"
  printf 'services: {}\n' >"$second/workspace/tools/acme-tool/compose.yaml"
  printf 'echo\n' >"$second/install.sh"
  s_tool_config "$second"
  printf '#!/usr/bin/env bash\necho "workspace: $1/tmp/test-install/1/workspace"\necho "result: PASS"\n' >"$stub"
  chmod +x "$stub"
  export CAW_TEST_INSTALL="$stub"
  run publish "$W/second"
  unset CAW_TEST_INSTALL
  rc_is 0
  has "attention: $AIWP_WORKSPACE/custom not found (AIWP_WORKSPACE): the copy runs without the installed configuration"
  has "published: agent_$(date +%m%d)-sample-change--acme-tool"
  has "test installation: from .work/clones/$W/claude-cli-agents-workspace (log: .work/clones/$W/agent-test-install.log)"
  has "  workspace: $second/tmp/test-install/1/workspace"
  has "published: test installation (above)"
}

# S-324 (I-345): the permission rules of the maintenance's settings allow the publish line with no question; it runs.
test_s_324() {
  fixture
  proofs_on_developer
  run open "$B"
  rc_is 0
  eq "the judgement of the publish line" allow "$(python3 -I -c '
import fnmatch, json, sys
rules = json.load(open(sys.argv[1], encoding="utf-8"))["permissions"]
line = "Bash(" + sys.argv[2] + ")"
hits = [kind for kind in ("deny", "ask", "allow") if any(fnmatch.fnmatchcase(line, rule) for rule in rules.get(kind, []))]
print(hits[0] if hits else "none")' "$HERE/../.claude/settings.json" "bash tests/caw-work.sh publish $W" 2>&1)"
  run publish "$W"
  rc_is 0
  has "nothing to publish: no tool and no path of the area installer (tests/proofs.json) changed"
}

# S-330 (I-429, I-433, I-434): status and close of the copies: a list that fails (its volumes cannot be read), a work with no
# clone and one with no group (nothing destroyed), no docker.
test_s_330() {
  fixture
  run open "$B"
  rc_is 0
  local shim bare w2="$TODAY-second-change" w3="$TODAY-third-change" empty="2026-01-01-empty"
  shim="$(s_docker_shim)"
  printf 'name: "agent_%s-sample-change--acme-tool"\n' "$(date +%m%d)" >"$R/.work/clones/$W/agent-acme-tool.compose.yaml"
  S_DOCKER_FAIL="volume ls" PATH="$shim:$PATH" run status "$W"
  rc_is 0
  has "  copy: the groups could not be listed"
  S_DOCKER_FAIL="volume ls" PATH="$shim:$PATH" run close "$W" --discard
  rc_is 0
  has "attention: a Docker copy group of .work/clones/$W was not destroyed (above); the folder goes anyway"
  has "discarded: .work/clones/$W (the remote branch stays)"
  mkdir -p "$R/.work/clones/$empty"
  : >"$DOCKER_LOG"
  run close "$empty"
  rc_is 0
  eq "a work with no clone" "closed: .work/clones/$empty" "$OUT"
  eq "docker not called" "" "$(cat "$DOCKER_LOG")"
  run open feat/second-change
  rc_is 0
  run close "$w2"
  rc_is 0
  has "closed: .work/clones/$w2"
  hasnt "destroyed"
  hasnt "attention"
  run open feat/third-change
  rc_is 0
  bare="$(s_path_without docker)"
  PATH="$bare" run status "$w3"
  rc_is 0
  has "Docker: not reachable"
  PATH="$bare" run close "$w3"
  rc_is 0
  has "Docker: not reachable: no copy destroyed"
  has "closed: .work/clones/$w3"
}
