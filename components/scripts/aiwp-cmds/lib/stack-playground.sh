# shellcheck shell=bash disable=SC2154  # the options of aiwp-stack.sh and the facts of the profile: its globals
# stack-playground.sh: the project run without Docker, for aiwp-stack.sh: the program of --playground, in the folders of
# --playgrounds: <work>/<path> for a path of a work, final/<repo, each / written --> for a final stack. A layout that
# gives neither has no playgrounds: nothing to say or to destroy. Sourced after side-common.sh, stack-copies.sh and
# stack-final.sh.

# playground <args>: the program of the playgrounds.
playground() {
  python3 -I "${playground_file:?}" "$@"
}

# has_playgrounds: whether the layout has them.
has_playgrounds() {
  [ -n "$playground_file" ] && [ -n "$playgrounds_folder" ]
}

# destroy_playgrounds <work> [<path>]: stops and deletes them; 1 when one could not be.
destroy_playgrounds() {
  local work="$1" clone="${2:-}" folder rc=0
  has_playgrounds && [ -d "$playgrounds_folder/$work" ] || return 0
  for folder in "$playgrounds_folder/$work"/*/; do
    folder="${folder%/}"
    [ -d "$folder" ] || continue
    [ -z "$clone" ] || [ "${folder##*/}" = "$clone" ] || continue
    playground stop --root "$root" --folder "$folder" --delete || rc=1
  done
  [ -n "$clone" ] || rmdir "${playgrounds_folder:?}/${work:?}" 2>/dev/null || true
  return "$rc"
}

# playground_status <folder> <indent>: its "playground:" line, when the folder holds one.
playground_status() {
  local folder="$1" line
  has_playgrounds && [ -f "$folder/playground.json" ] || return 0
  line="$(playground status --root "$root" --folder "$folder" 2>/dev/null)" ||
    line="playground: ${folder#"$root"/}: its state cannot be read"
  printf '%s%s\n' "$2" "$line"
}

# playground_folder <target>: the folder of a path of a work (it need not exist) or of a repository.
playground_folder() {
  local given="${1%/}" clone
  if is_clone_arg "$given"; then
    case "$given" in /*) given="${given#"$works"/}" ;; *) given="${given#"$works_label"/}" ;; esac
    clone="${given#*/}"
    [[ "$clone" =~ ^[A-Za-z0-9_-][A-Za-z0-9._-]*$ ]] || die 2 "not a clone of $works_label/<work>/: $1"
    echo "$playgrounds_folder/${given%%/*}/$clone"
    return 0
  fi
  case " $named " in *" ${given:-/} "*) given="" ;; esac
  case "$given" in /* | *..* | '' | -*) die 2 "the playground runs <work>/<clone> or a repo of $base_label/: $1" ;; esac
  given="${given#./}"
  echo "$playgrounds_folder/final/${given//\//--}"
}

# playground: start, stop, destroy or state of the project run without Docker.
cmd_playground() {
  local usage="usage: playground <work>/<clone> | <repo> [-- <docker compose options>...] | --stop <target> | --destroy <target> | --status [<target>]"
  local target source folder
  case "${1:-}" in
    --stop | --destroy)
      [ $# -eq 2 ] || die 2 "$usage"
      folder="$(playground_folder "$2")"
      if [ "$1" = --stop ]; then
        playground stop --root "$root" --folder "$folder"
      else
        playground stop --root "$root" --folder "$folder" --delete
      fi
      ;;
    --status)
      [ $# -le 2 ] || die 2 "$usage"
      if [ $# -eq 2 ]; then
        # A wrong target prints its error, then every playground, exit 0: the behaviour of today, kept as it is.
        playground status --root "$root" --folder "$(playground_folder "$2")" --detail
      else
        playground status --root "$root"
      fi
      ;;
    '' | -*) die 2 "$usage" ;;
    *)
      target="${1%/}"
      shift
      [ $# -eq 0 ] || [ "$1" = "--" ] || die 2 "$usage"
      [ $# -eq 0 ] || shift
      if is_clone_arg "$target"; then
        source="$(clone_path "$target")"
      else
        source="$(final_folder "$target")"
      fi
      folder="$(playground_folder "$target")"
      playground start --root "$root" --source "$source" --folder "$folder" --target "$target" -- "$@"
      ;;
  esac
}
