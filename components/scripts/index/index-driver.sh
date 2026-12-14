# shellcheck shell=bash
# The merge driver of the index, a bash library sourced by its caller (never run): its functions take every place and
# program as arguments. git merges a file with the driver when the file's merge attribute names it (a .gitattributes
# line such as "requests/index.json merge=json-index").
#
# Each function takes, before its arguments, an optional "--name <name>": the name of the driver. With none it is
# INDEX_DRIVER_NAME, json-index, and every function behaves as before the name was an input.
#
#   index_driver_configure [--name <name>] <path> <index program>
#       sets merge.<name>.name and merge.<name>.driver in the path's own git configuration, the driver
#       "python3 -I -B '<index program>' merge-driver %O %A %B"; with --name given, "... merge-driver %O %A %B %P"
#       (the file's path, which the driver accepts and ignores).
#   index_driver_require [--name <name>] <path> <how to fix> <rev>...
#       with no driver configured, refuses (exit 1, "refused: merge.<name>.driver is not configured: <how to fix>"
#       on stderr) when a file merged by the driver changed on either side of a merge of a rev into HEAD.
#   index_check_changed [--name <name>] <path> <index program> <before> <after>
#       runs "python3 -I -B <index program> --root <data root> check" on the data root of each index.json merged by
#       the driver that changed from before to after (its data root: the folder above its collection); exit 1 when one
#       fails, each failure named on stderr.
#
# A --name with no value, an empty one or one holding a newline: exit 2, "usage: ..." on stderr.

INDEX_DRIVER_NAME=json-index

index_driver_name_ok() {
  # Exit 0 when the name can name a driver: not empty, no newline.
  case "$1" in
    '' | *$'\n'*)
      echo "usage: the driver name is empty or holds a newline" >&2
      return 2
      ;;
  esac
  return 0
}

index_driver_merged_files() {
  # The files among the paths read on stdin (one per line, relative to the path's top) whose merge attribute names the
  # driver of the name given.
  local name=$1 path=$2 line
  git -C "$path" check-attr --stdin merge | while IFS= read -r line; do
    case "$line" in
      *": merge: $name") printf '%s\n' "${line%: merge: *}" ;;
    esac
  done
}

index_driver_configure() {
  local name=$INDEX_DRIVER_NAME args='%O %A %B' path index_py quoted
  if [ "${1-}" = --name ]; then
    [ "$#" -ge 2 ] || { echo "usage: --name needs a value" >&2; return 2; }
    name=$2 args='%O %A %B %P'
    shift 2
    index_driver_name_ok "$name" || return
  fi
  path=$1 index_py=$2
  if [ ! -f "$index_py" ]; then
    echo "refused: the index program is no file: $index_py" >&2
    return 1
  fi
  quoted="'${index_py//\'/\'\\\'\'}'"
  git -C "$path" config --local "merge.$name.name" "the index of requests and plans" &&
    git -C "$path" config --local "merge.$name.driver" \
      "python3 -I -B $quoted merge-driver $args"
}

index_driver_require() {
  local name=$INDEX_DRIVER_NAME path fix rev base changed
  if [ "${1-}" = --name ]; then
    [ "$#" -ge 2 ] || { echo "usage: --name needs a value" >&2; return 2; }
    name=$2
    shift 2
    index_driver_name_ok "$name" || return
  fi
  path=$1 fix=$2
  shift 2
  if git -C "$path" config --get "merge.$name.driver" >/dev/null; then
    return 0
  fi
  for rev in "$@"; do
    base=$(git -C "$path" merge-base HEAD "$rev") || continue
    changed=$({
      git -C "$path" diff --name-only "$base" HEAD
      git -C "$path" diff --name-only "$base" "$rev"
    } | sort -u | index_driver_merged_files "$name" "$path")
    if [ -n "$changed" ]; then
      echo "refused: merge.$name.driver is not configured: $fix" >&2
      return 1
    fi
  done
  return 0
}

index_check_changed() {
  local name=$INDEX_DRIVER_NAME path index_py before after top file root failed=0
  if [ "${1-}" = --name ]; then
    [ "$#" -ge 2 ] || { echo "usage: --name needs a value" >&2; return 2; }
    name=$2
    shift 2
    index_driver_name_ok "$name" || return
  fi
  path=$1 index_py=$2 before=$3 after=$4
  top=$(git -C "$path" rev-parse --show-toplevel) || return 1
  while IFS= read -r file; do
    case "$file" in
      */index.json) root=$(dirname "$(dirname "$file")") ;;
      *) continue ;;
    esac
    if ! python3 -I -B "$index_py" --root "$top/$root" check >/dev/null; then
      echo "the index check of $file failed" >&2
      failed=1
    fi
  done < <(git -C "$top" diff --name-only "$before" "$after" | index_driver_merged_files "$name" "$top")
  return "$failed"
}
