# shellcheck shell=bash disable=SC2154  # the options of aiwp-stack.sh and the facts of the profile: its globals
# stack-copies.sh: the Docker copies of the works, for aiwp-stack.sh: their groups, up, down, their state and their end.
# Sourced after side-common.sh and stack-network.sh.

# is_clone_arg <text>: whether an argument names a path of a work: <work>/<path>, from the root or absolute.
is_clone_arg() {
  local given="${1#"${works_label:?}"/}"
  case "$1" in /*) given="${1#"${works:?}"/}" ;; esac
  is_work_name "${given%%/*}" && [[ "$given" == */* ]]
}

# clone_path <text>: the physical path of <work>/<path>, or the exit 1.
clone_path() {
  local given="$1" path
  case "$given" in
    /*) path="$given" ;;
    "$works_label"/*) path="${root:?}/$given" ;;
    *) path="$works/$given" ;;
  esac
  path="$(cd "$path" 2>/dev/null && pwd -P)" || die 1 "not found: $given"
  case "$path/" in
    "$works"/*/*/) ;;
    *) die 1 "refused: $given is not a clone under $works_label/<work>/" ;;
  esac
  [ "$(git -C "$path" rev-parse --show-toplevel 2>/dev/null)" = "$path" ] || die 1 "not a clone: $given"
  echo "$path"
}

# copy_override <path>: the override file of its copy, beside it, never committed.
copy_override() {
  echo "$(dirname "$1")/agent-${1##*/}.compose.yaml"
}

# override_group <file>: the group an override file records (its name: line), or nothing.
override_group() {
  [ -f "$1" ] || return 0
  sed -n 's/^name: "\(agent_[0-9a-z_-]*\)"$/\1/p' "$1" | head -n 1
}

# group_suffix <path>: the name of a path as the end of a group name.
group_suffix() {
  local suffix
  suffix="$(printf '%s' "${1##*/}" | tr '[:upper:]' '[:lower:]' | tr -c 'a-z0-9-' '-')"
  echo "${suffix#-}"
}

# copy_group <path>: the group its override file records, else the work's, else (another path of the work records that
# one) the work's with --<path>: a work slug never holds --, so it is never the group of another work.
copy_group() {
  local clone="$1" own base other
  own="$(copy_override "$clone")"
  base="$(override_group "$own")"
  [ -z "$base" ] || { echo "$base"; return 0; }
  base="$(work_group "$(basename "$(dirname "$clone")")")"
  for other in "$(dirname "$clone")"/agent-*.compose.yaml; do
    [ -f "$other" ] && [ "$other" != "$own" ] || continue
    if [ "$(override_group "$other")" = "$base" ]; then
      echo "$base--$(group_suffix "$clone")"
      return 0
    fi
  done
  echo "$base"
}

# up: the copy of a path in a group of its own, through an override file outside it.
cmd_up() {
  [ $# -ge 1 ] || die 2 "usage: up <work>/<clone> [-- <docker compose options>...]"
  is_clone_arg "$1" || die 1 "refused: up publishes a task's copy (<work>/<clone>); the final stack of $base_label/$1 changes only by the person's /docker-deploy ($command_name deploy $1 [developer|main])"
  local clone group base options=() rc=0
  clone="$(clone_path "$1")"
  shift
  [ "${1:-}" != "--" ] || shift
  command -v docker >/dev/null 2>&1 || die 1 "docker not found"
  network_guard up
  group="$(copy_group "$clone")"
  base="$(work_group "$(basename "$(dirname "$clone")")")"
  # The work's group may belong to another path already running it: then this path's own name.
  [ "$group" != "$base" ] || options=(--fallback "$base--$(group_suffix "$clone")")
  [ -z "$custom_folder" ] || options+=(--custom-root "$custom_folder")
  agent_copy up "$group" "$clone" "$(copy_override "$clone")" ${options[@]+"${options[@]}"} -- "$@" || rc=$?
  # The group up may be the fallback: the override file records the one used.
  group="$(override_group "$(copy_override "$clone")")"
  if [ -n "$group" ]; then
    network_recheck up "$group" agent_copy destroy "$group" || exit 3
  fi
  return "$rc"
}

# down: the group of the copy stops; volumes and images stay.
cmd_down() {
  [ $# -eq 1 ] || die 2 "usage: down <work>/<clone>"
  is_clone_arg "$1" || die 2 "usage: down <work>/<clone> (a task's copy; the final stack is never stopped here)"
  local clone
  clone="$(clone_path "$1")"
  command -v docker >/dev/null 2>&1 || die 1 "docker not found"
  agent_copy down "$(copy_group "$clone")"
}

# copies_ready: whether the copies can be asked about: docker on the PATH and the program there.
copies_ready() {
  command -v docker >/dev/null 2>&1 && [ -f "$agent_copy_file" ]
}

# copies_status <path> [<group>...]: the "copy:" lines of a path: the group of its override, the groups given and the
# groups whose compose folder lies in it. Docker not reachable: said once per run (docker_down).
docker_down=0
copies_status() {
  local clone="$1" args group state ports out rc=0
  [ "$docker_down" -eq 0 ] || return 0
  args=(--under "$clone")
  shift
  for group in "$(override_group "$(copy_override "$clone")")" "$@"; do
    [ -z "$group" ] || args+=(--group "$group")
  done
  copies_ready || rc=3
  [ "$rc" -ne 0 ] || out="$(agent_copy list "${args[@]}" 2>/dev/null)" || rc=$?
  case "$rc" in
    0) ;;
    3) docker_down=1; echo "Docker: not reachable"; return 0 ;;
    *) echo "  copy: the groups could not be listed"; return 0 ;;
  esac
  while IFS=$'\t' read -r group state ports; do
    [ -z "$group" ] || echo "  copy: $group $state ports=$ports"
  done <<<"$out"
}

# destroy_groups <agent-copy destroy arguments>: 1 when a group was not destroyed or Docker is not reachable; only a
# group of a copy is ever touched (the program judges its name and label).
destroy_groups() {
  [ $# -gt 0 ] || return 0
  copies_ready || { echo "Docker: not reachable: no copy destroyed"; return 1; }
  agent_copy destroy "$@" 2>&1
}

# destroy_path_copies <path>: the group of its override and those whose compose folder lies in it.
destroy_path_copies() {
  local args=() group
  group="$(override_group "$(copy_override "$1")")"
  [ -z "$group" ] || args+=("$group")
  destroy_groups ${args[@]+"${args[@]}"} --under "$1"
}

# destroy_work_copies <work>: the groups of every override file of the work and those of each of its paths.
destroy_work_copies() {
  local folder="$works/$1" args=() entry group
  for entry in "$folder"/agent-*.compose.yaml; do
    group="$(override_group "$entry")"
    [ -z "$group" ] || args+=("$group")
  done
  for entry in "$folder"/*/; do
    [ ! -e "${entry}.git" ] || args+=(--under "${entry%/}")
  done
  destroy_groups ${args[@]+"${args[@]}"}
}
