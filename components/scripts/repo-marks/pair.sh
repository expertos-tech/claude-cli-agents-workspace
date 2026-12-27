# shellcheck shell=bash
# pair.sh: the test pattern of repo-marks for a bash suite, sourced, never run. A world of repositories (a local
# repository and its bare remote, say) is built once under a root and marked; before each case it is brought back by
# git to the mark; a case starts its own branch from the saved sha and pushes it to the local remote; after the case,
# every ref goes back to its saved sha and the case's branches are deleted, local and remote. The store of the marks
# sits beside the root: <root>.marks.git. A library of functions: it sets no shell option of the caller.
#
#   . components/scripts/repo-marks/pair.sh
#   pair_case "$WORK/world" base build_pair   # built and marked the first time; later, back by git to the mark
#   pair_branch "$R" "case-$CASE"             # PAIR_SHA: the saved sha; the new branch, pushed with its upstream
#   ...                                       # the case
#   pair_back "$WORK/world" base              # every ref to its saved sha, the case's branches gone, checked
#
# The builder runs in the caller's shell only the first time: the paths a case uses are set before pair_case, never
# by the builder. PAIR_MARKS: the path of repo-marks.py (default: beside this file). Each function returns 0, or the
# exit code of what failed (repo-marks.py: 1 a difference left, 2 a usage or environment error).

PAIR_MARKS="${PAIR_MARKS:-$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/repo-marks.py}"

# The store of the marks of a root: <root>.marks.git.
pair_store() { # root
  printf '%s.marks.git\n' "${1%/}"
}

# The world at its mark: built by the builder and marked the first time, brought back by git later.
pair_case() { # root name builder [args...]
  local root="$1" name="$2" store names
  shift 2
  store="$(pair_store "$root")"
  names="$(python3 -I -B "$PAIR_MARKS" list --store "$store" --prefix "$name" 2>/dev/null)" || names=""
  if [[ $'\n'"$names"$'\n' == *$'\n'"$name"$'\n'* ]]; then
    python3 -I -B "$PAIR_MARKS" back --quiet --store "$store" --root "$root" --name "$name"
    return
  fi
  mkdir -p "$root" || return 2
  "$@" || return
  python3 -I -B "$PAIR_MARKS" mark --quiet --store "$store" --root "$root" --name "$name"
}

# The case's branch: the sha of HEAD saved in PAIR_SHA, a new branch from it, pushed to the remote with its upstream.
pair_branch() { # repo branch [remote]
  local repo="$1" branch="$2" remote="${3:-origin}"
  # shellcheck disable=SC2034  # read by the caller
  PAIR_SHA="$(git -C "$repo" rev-parse HEAD)" || return
  git -C "$repo" switch -q -c "$branch" || return
  git -C "$repo" push -q -u "$remote" "$branch"
}

# The world back at its mark after a case: every ref to its saved sha, the case's branches deleted, local and remote.
pair_back() { # root name
  python3 -I -B "$PAIR_MARKS" back --quiet --store "$(pair_store "$1")" --root "$1" --name "$2"
}
