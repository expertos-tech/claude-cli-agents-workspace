# shellcheck shell=bash
# The merge driver of the index (python3 -I -B scripts/index.py --help, "The merge driver"): its configuration in a
# repository's own git config, the refusal of a flow merge that needs it where it is not configured, and the check of
# the indexes a merge brought in. A .gitattributes line "<index.json> merge=aiwp-index" declares it; git falls back to a
# plain text merge, with no error, when it is declared and not configured: hence the refusal before the merge and the
# check after it. Sourced by scripts/aiwp-cmds.sh (open), scripts/aiwp-gate.sh (phase 1), scripts/setup-claude.sh
# (custom/) and the maintenance (tests/caw-work.sh open and run, tests/lib/flow.sh). A repository with no index (no path
# with the attribute) is never touched by the refusal or the check. Functions return 1, saying why on stderr.

INDEX_DRIVER=aiwp-index
INDEX_DRIVER_NAME="the index.json merge of scripts/index.py"

# index_driver_command <index.py>
# Prints the command git runs for the driver (through sh): the script by its absolute path, single-quoted.
index_driver_command() {
  local q="'\\''"
  printf "python3 -I -B '%s' merge-driver %%O %%A %%B %%P\n" "${1//\'/$q}"
}

# index_driver_configure <repo> <index.py>
# Writes merge.aiwp-index.name and merge.aiwp-index.driver into the repository's own configuration file, by path and
# from outside any repository (as scripts/lib/flow-hooks.sh does), only when they differ: idempotent. The script path
# is made absolute (its folder must exist).
index_driver_configure() {
  local repo="$1" script="$2" dir gitdir config want
  dir="$(cd "$(dirname "$script")" 2>/dev/null && pwd -P)" || { echo "the folder of the index script $2 is not found" >&2; return 1; }
  script="$dir/$(basename "$script")"
  gitdir="$(git -C "$repo" rev-parse --absolute-git-dir 2>/dev/null)" || { echo "not a git repository: $repo" >&2; return 1; }
  config="$gitdir/config"
  want="$(index_driver_command "$script")"
  if [ "$(git config --file "$config" --get "merge.$INDEX_DRIVER.driver" 2>/dev/null)" = "$want" ] &&
    [ "$(git config --file "$config" --get "merge.$INDEX_DRIVER.name" 2>/dev/null)" = "$INDEX_DRIVER_NAME" ]; then
    return 0
  fi
  (cd / && git config --file "$config" "merge.$INDEX_DRIVER.name" "$INDEX_DRIVER_NAME" &&
    git config --file "$config" "merge.$INDEX_DRIVER.driver" "$want") || {
    echo "the merge driver $INDEX_DRIVER could not be configured in $repo" >&2
    return 1
  }
}

# index_driver_paths <repo> <rev>...
# Prints, one per line, the paths changed on either side (HEAD, or a rev) since their merge base (no common base: since
# the empty tree) whose merge attribute, as the repository's working tree declares it, is aiwp-index.
index_driver_paths() {
  local repo="$1" rev base path attr value
  shift
  for rev in "$@"; do
    # A rev git cannot read lists nothing here: the merge itself then says what is wrong with it.
    git -C "$repo" rev-parse -q --verify "$rev^{commit}" >/dev/null 2>&1 || continue
    base="$(git -C "$repo" merge-base HEAD "$rev" 2>/dev/null)" ||
      base="$(git -C "$repo" hash-object -t tree /dev/null)"
    git -C "$repo" diff -z --no-renames --name-only "$base" HEAD -- 2>/dev/null || true
    git -C "$repo" diff -z --no-renames --name-only "$base" "$rev" -- 2>/dev/null || true
  done | { git -C "$repo" check-attr -z --stdin merge 2>/dev/null || true; } |
    while IFS= read -r -d '' path && IFS= read -r -d '' attr && IFS= read -r -d '' value; do
      if [ "$attr" = merge ] && [ "$value" = "$INDEX_DRIVER" ]; then printf '%s\n' "$path"; fi
    done | sort -u
}

# index_driver_require <repo> <how to configure it> <rev>...
# Refuses (returns 1) a merge of the revs into HEAD of the repository when a path index_driver_paths names exists and
# merge.aiwp-index.driver is not configured there (git would merge the index as plain text, with no error): the
# message names the paths, the configuration and how to write it. Nothing to merge with the driver: returns 0.
index_driver_require() {
  local repo="$1" fix="$2" paths
  shift 2
  paths="$(index_driver_paths "$repo" "$@")"
  [ -n "$paths" ] || return 0
  [ -z "$(git -C "$repo" config --get "merge.$INDEX_DRIVER.driver" 2>/dev/null)" ] || return 0
  echo "refused before merging: merge.$INDEX_DRIVER.driver is not configured in $repo, and $(printf '%s\n' "$paths" | tr '\n' ' ')(merge=$INDEX_DRIVER in .gitattributes) changed since the merge base: git would merge them as plain text, with no error. Configure it: $fix; then merge again. Nothing was merged" >&2
  return 1
}

# index_check_changed <repo> <index.py> <from> <to>
# Runs index.py check on the data root of each index changed between two commits whose merge attribute is aiwp-index
# (<data root>/<collection>/index.json, collection requests, plans or archive), as the working tree holds it. Prints
# its failures, naming the data root, and returns 1 when one fails; no such index: returns 0 and prints nothing.
index_check_changed() {
  local repo="$1" script="$2" from="$3" to="$4" path attr value roots="" dir data rc=0 out
  while IFS= read -r -d '' path && IFS= read -r -d '' attr && IFS= read -r -d '' value; do
    [ "$attr" = merge ] && [ "$value" = "$INDEX_DRIVER" ] || continue
    dir="$(dirname "$path")"
    case "${dir##*/}" in requests | plans | archive) ;; *) continue ;; esac
    data="$(dirname "$dir")"
    case $'\n'"$roots" in *$'\n'"$data"$'\n'*) continue ;; esac
    roots+="$data"$'\n'
  done < <(git -C "$repo" diff -z --no-renames --name-only "$from" "$to" -- | git -C "$repo" check-attr -z --stdin merge 2>/dev/null)
  while IFS= read -r data; do
    [ -n "$data" ] || continue
    if ! out="$(python3 -I -B "$script" --root "$repo/$data" check 2>&1)"; then
      printf 'index check failed after the merge (%s of %s):\n%s\n' "$data" "$repo" "$out" >&2
      rc=1
    fi
  done <<<"$roots"
  return "$rc"
}
