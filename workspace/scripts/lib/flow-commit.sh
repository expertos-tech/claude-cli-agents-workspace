# shellcheck shell=bash disable=SC2154  # root, SCRATCH and WORKTREE: globals of the script that sources this file
# The commits and pushes the flow scripts make by plumbing, never touching a checkout: a tree with files put in it,
# a temporary worktree of one commit to run a command on (the tests and suites, in .work/release-tests/<repo>/, outside
# .work/clones/), and the atomic push of several refs. Sourced by scripts/aiwp-flow.sh (the promotions) and
# scripts/aiwp-bugfix.sh (the fixes), after scripts/lib/flow-merge.sh and scripts/lib/flow-lock.sh (flow_shown,
# flow_repo_key). The caller sets root (the workspace), SCRATCH (its temporary folder) and WORKTREE ("" at start), and
# removes a worktree left at its exit (remove_worktree).

# Removes the temporary worktree of the tests, if any.
remove_worktree() {
  local src="${WORKTREE%%|*}" dir="${WORKTREE#*|}"
  git -C "$src" worktree remove --force "$dir" >/dev/null 2>&1 || rm -rf "$dir"
  git -C "$src" worktree prune >/dev/null 2>&1 || true
  WORKTREE=""
}

# Runs a command on one commit of a repo, in a temporary worktree of it outside .work/clones/ (.work/release-tests/<repo>/), its
# output on stderr; returns its status, 1 when it changed a tracked file. Never stops the caller.
worktree_run() {
  local src="$1" path="$2" sha="$3" command="$4" dir rc=0
  worktree_add "$src" "$sha" || return 1
  dir="${WORKTREE#*|}"
  # Below a shell of its own, which waits for it, so the command is never a child of this script: the git facade
  # takes only the flow's own processes for the flow (scripts/guard_flow.py flow_owned).
  # shellcheck disable=SC2016  # the inner shell expands its own argument
  (cd "$dir" && bash -c 'bash -c "$1"; exit $?' flow-command "$command" </dev/null) >&2 || rc=$?
  if [ "$rc" = 0 ] && [ -n "$(git -C "$dir" status --porcelain --untracked-files=no)" ]; then
    echo "the command on $path changed tracked files:" >&2
    git -C "$dir" status --short --untracked-files=no >&2
    rc=1
  fi
  remove_worktree
  return "$rc"
}

# Makes the temporary worktree of a repo at a commit, .work/release-tests/<repo>/ (WORKTREE: "<src>|<folder>"); one left by a run
# that stopped is removed first.
worktree_add() {
  local src="$1" sha="$2" dir
  dir="$root/.work/release-tests/$(flow_repo_key "$root" "$src")"
  mkdir -p "$root/.work/release-tests"
  if [ -e "$dir" ]; then
    WORKTREE="$src|$dir"
    remove_worktree
  fi
  git -C "$src" worktree add -q --detach "$dir" "$sha" >/dev/null 2>&1 || {
    echo "error: could not make the worktree of $(flow_shown "$src") at ${sha:0:12} in .work/release-tests/" >&2
    return 1
  }
  WORKTREE="$src|$dir"
}

# Prints the tree of a commit with each file given, relative to a folder that holds it, put in it, written through a
# temporary index: the checkout is never touched.
tree_with() {
  local src="$1" rev="$2" dir="$3" index="$SCRATCH/index" f blob mode
  shift 3
  rm -f "$index"
  GIT_INDEX_FILE="$index" git -C "$src" read-tree "$rev" || return 1
  for f in "$@"; do
    blob="$(git -C "$src" hash-object -w --no-filters "$dir/$f")" || return 1
    mode="$(git -C "$src" ls-tree "$rev" -- "$f" | awk '{ print $1 }')"
    GIT_INDEX_FILE="$index" git -C "$src" update-index --add --cacheinfo "${mode:-100644},$blob,$f" || return 1
  done
  GIT_INDEX_FILE="$index" git -C "$src" write-tree
}

# Pushes refspecs to the remote in one atomic push: all of them or none, never one at a time. Prints why on stderr and
# returns 1 when the remote refuses (nothing moved); 3 when the remote has no atomic push: the impediment, nothing
# pushed.
push_refs() {
  local src="$1" err
  shift
  err="$(timeout 120 git -C "$src" push -q --atomic origin "$@" 2>&1)" && return 0
  case "$err" in
    *"support --atomic"*)
      echo "impediment: the remote of $(flow_shown "$src") has no atomic push (git push --atomic), and the refs of a publication go in one atomic push or not at all: nothing pushed (${*##*:}); tell the human: the remote must accept atomic pushes" >&2
      return 3
      ;;
  esac
  printf '%s\n' "$err" >&2
  return 1
}
