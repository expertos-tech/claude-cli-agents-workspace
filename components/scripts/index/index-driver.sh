# shellcheck shell=bash
# The merge driver of the index, a bash library sourced by its caller (never run): its functions take every place and
# program as arguments. The driver is named INDEX_DRIVER_NAME; git merges a file with it when the file's merge
# attribute names it (a .gitattributes line such as "requests/index.json merge=json-index").
#
#   index_driver_configure <path> <index program>
#       sets merge.<name>.name and merge.<name>.driver in the path's own git configuration, the driver
#       "python3 -I -B '<index program>' merge-driver %O %A %B".
#   index_driver_require <path> <how to fix> <rev>...
#       with no driver configured, refuses (exit 1, "refused: merge.<name>.driver is not configured: <how to fix>"
#       on stderr) when a file merged by the driver changed on either side of a merge of a rev into HEAD.
#   index_check_changed <path> <index program> <before> <after>
#       runs "python3 -I -B <index program> --root <data root> check" on the data root of each index.json merged by
#       the driver that changed from before to after (its data root: the folder above its collection); exit 1 when one
#       fails, each failure named on stderr.

INDEX_DRIVER_NAME=json-index

index_driver_merged_files() {
  # The files among the paths read on stdin (one per line, relative to the path's top) whose merge attribute names the
  # driver.
  local path=$1 line
  git -C "$path" check-attr --stdin merge | while IFS= read -r line; do
    case "$line" in
      *": merge: $INDEX_DRIVER_NAME") printf '%s\n' "${line%: merge: *}" ;;
    esac
  done
}

index_driver_configure() {
  local path=$1 index_py=$2 quoted
  if [ ! -f "$index_py" ]; then
    echo "refused: the index program is no file: $index_py" >&2
    return 1
  fi
  quoted="'${index_py//\'/\'\\\'\'}'"
  git -C "$path" config --local "merge.$INDEX_DRIVER_NAME.name" "the index of requests and plans" &&
    git -C "$path" config --local "merge.$INDEX_DRIVER_NAME.driver" \
      "python3 -I -B $quoted merge-driver %O %A %B"
}

index_driver_require() {
  local path=$1 fix=$2 rev base changed
  shift 2
  if git -C "$path" config --get "merge.$INDEX_DRIVER_NAME.driver" >/dev/null; then
    return 0
  fi
  for rev in "$@"; do
    base=$(git -C "$path" merge-base HEAD "$rev") || continue
    changed=$({
      git -C "$path" diff --name-only "$base" HEAD
      git -C "$path" diff --name-only "$base" "$rev"
    } | sort -u | index_driver_merged_files "$path")
    if [ -n "$changed" ]; then
      echo "refused: merge.$INDEX_DRIVER_NAME.driver is not configured: $fix" >&2
      return 1
    fi
  done
  return 0
}

index_check_changed() {
  local path=$1 index_py=$2 before=$3 after=$4 top file root failed=0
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
  done < <(git -C "$top" diff --name-only "$before" "$after" | index_driver_merged_files "$top")
  return "$failed"
}
