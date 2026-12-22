# shellcheck shell=bash disable=SC2154  # the options of aiwp-stack.sh and the facts of the profile: its globals
# stack-points.sh: what aiwp-stack.sh does at the points of a work (status, before its folder goes) and after a merge
# (destroy-copies). Sourced after stack-copies.sh and stack-playground.sh.

# other_groups <work> <path>...: the groups recorded in the work by an override file of none of those paths.
other_groups() {
  local work="$1" file path own
  shift
  for file in "$works/$work"/agent-*.compose.yaml; do
    own=0
    for path in "$@"; do
      [ "${file##*/}" != "agent-${path##*/}.compose.yaml" ] || own=1
    done
    [ "$own" -eq 1 ] || override_group "$file"
  done
}

# status --final | status <work> [<path> <branch>]...: the copies and the playground of each path; the groups of the
# work that are no path's own go with its first path. --final: the playgrounds of the final stacks.
cmd_status() {
  local said="usage: status --final | status <work> [<path> <branch>]..." work folder path paths=() groups=() group
  [ $# -ge 1 ] || die 2 "$said"
  if [ "$1" = --final ]; then
    [ $# -eq 1 ] || die 2 "$said"
    has_playgrounds || return 0
    for folder in "$playgrounds_folder/final"/*/; do playground_status "${folder%/}" ""; done
    return 0
  fi
  case "$1" in -* | */*) die 2 "$said" ;; esac
  [ $(($# % 2)) -eq 1 ] || die 2 "$said"
  work="$1"
  shift
  while [ $# -gt 0 ]; do paths+=("${1%/}"); shift 2; done
  [ "${#paths[@]}" -gt 0 ] || return 0
  while IFS= read -r group; do groups+=("$group"); done < <(other_groups "$work" "${paths[@]}")
  for path in "${paths[@]}"; do
    if [ -n "$agent_copy_file" ]; then copies_status "$path" ${groups[@]+"${groups[@]}"}; fi
    groups=()
    playground_status "$playgrounds_folder/$work/${path##*/}" "  "
  done
}

# before-close <work> [<path> <branch>]...: the copies and the playgrounds of a work whose folder is about to go; what
# could not be destroyed is an attention line, exit 0: the folder goes anyway.
cmd_before_close() {
  local said="usage: before-close <work> [<path> <branch>]..."
  [ $# -ge 1 ] && [ $(($# % 2)) -eq 1 ] || die 2 "$said"
  case "$1" in '' | -* | */*) die 2 "$said" ;; esac
  if [ -n "$agent_copy_file" ]; then
    destroy_work_copies "$1" || echo "attention: a copy group of $works_label/$1 was not destroyed (above); the folder goes anyway"
  fi
  destroy_playgrounds "$1" ||
    echo "attention: a playground of ${playgrounds_folder#"$root"/}/$1 was not destroyed (above); the folder goes anyway"
}

# destroy-copies <work>[/<path>]: the copies and the playgrounds of a work, or of one path of it (after its merge).
cmd_destroy_copies() {
  local clone rc=0
  [ $# -eq 1 ] || die 2 "usage: _destroy-copies <work>[/<clone>]"
  if [[ "$1" == */* ]]; then
    clone="$(clone_path "$1")"
    destroy_playgrounds "$(basename "$(dirname "$clone")")" "${clone##*/}" || rc=1
    if [ -n "$agent_copy_file" ]; then destroy_path_copies "$clone" || rc=1; fi
  else
    is_work_name "$1" && [ -d "$works/$1" ] || die 1 "not found: $works_label/$1"
    destroy_playgrounds "$1" || rc=1
    if [ -n "$agent_copy_file" ]; then destroy_work_copies "$1" || rc=1; fi
  fi
  return "$rc"
}
