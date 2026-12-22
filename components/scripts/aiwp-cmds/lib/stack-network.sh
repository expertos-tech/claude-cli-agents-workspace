# shellcheck shell=bash
# stack-network.sh: the check of the Docker networks around a publication, for aiwp-stack.sh. Sourced after
# side-common.sh.

# network_check <args>: the network program (--network), told where the workspace is.
network_check() {
  CLAUDE_PROJECT_DIR="${root:?}" python3 -I "${network_file:?}" guard "$@"
}

# network_guard <point>: before a publication; the exit 3 while a Docker network or address pool collides with a network
# of this machine: nothing is created then.
network_guard() {
  local rc=0
  network_check --point "$1" || rc=$?
  case "$rc" in
    0) ;;
    3) echo "blocked: nothing published (the Docker network check fails)" >&2; exit 3 ;;
    *) die 1 "the Docker network check could not run (exit $rc): nothing published" ;;
  esac
}

# network_recheck <point> <project> <command>...: after a publication; a network of the project that collides takes it
# down at once, with the command given. Returns 3 then, else 0.
network_recheck() {
  local point="$1" project="$2" rc=0
  shift 2
  network_check --point "$point" --project "$project" || rc=$?
  [ "$rc" -eq 3 ] || return 0
  echo "blocked: a network of $project collides with a network of this machine: $project goes down now" >&2
  "$@" || echo "attention: $project could not be taken down: stop it by hand (docker compose -p $project down) before anything else" >&2
  return 3
}
