# shellcheck shell=bash
# Stand-in of the index driver library the work branch libraries are given (index_driver_lib), sourced by bash.
# Tests only. The merge driver of the index is named INDEX_DRIVER_NAME; a file is merged by it when its merge
# attribute (.gitattributes) names it.
#
#   index_driver_configure <path> <index program>
#       sets merge.<name>.driver in the path's own configuration: "python3 -I -B <index program> merge-driver ...".
#   index_driver_require <path> <how to fix> <rev>...
#       with no driver configured, refuses (exit 1, "refused: merge.<name>.driver is not configured: <how to fix>")
#       when a file merged by the driver changed on either side of a merge of each rev into HEAD.
#   index_check_changed <path> <index program> <before> <after>
#       runs "<index program> --root <data root> check" on the data root of each index.json merged by the driver
#       that changed from before to after (its data root: the folder above its collection); exit 1 on a failure.

INDEX_DRIVER_NAME=json-index

index_driver_merged_files() {
  # The files among the paths read on stdin (one per line) whose merge attribute names the driver.
  local path=$1
  git -C "$path" check-attr --stdin merge | while IFS= read -r line; do
    case "$line" in
      *": merge: $INDEX_DRIVER_NAME") printf '%s\n' "${line%: merge: *}" ;;
    esac
  done
}

index_driver_configure() {
  local path=$1 index_py=$2
  git -C "$path" config --local "merge.$INDEX_DRIVER_NAME.name" "the index of the tests" &&
    git -C "$path" config --local "merge.$INDEX_DRIVER_NAME.driver" \
      "python3 -I -B '$index_py' merge-driver %O %A %B"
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
  local path=$1 index_py=$2 before=$3 after=$4 file root failed=0
  while IFS= read -r file; do
    case "$file" in
      index.json | */index.json) ;;
      *) continue ;;
    esac
    root=$(dirname "$(dirname "$file")")
    if ! python3 -I -B "$index_py" --root "$path/$root" check; then
      echo "the index check of $file failed" >&2
      failed=1
    fi
  done < <(git -C "$path" diff --name-only "$before" "$after" | index_driver_merged_files "$path")
  return "$failed"
}
