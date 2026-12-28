# shellcheck shell=bash disable=SC2154  # root, SCRATCH and WORKTREE: globals of the script that sources this file
# The commits and pushes the flow scripts make by plumbing, never touching a checkout: a tree with files put in it,
# a temporary worktree of one commit to run a command on (the tests and suites, in .work/release-tests/<repo>/, outside
# .work/clones/), and the push of several refs: atomic, or one at a time when the remote takes no atomic push.
# Sourced by scripts/aiwp-gate.sh (a pull request of a protected qa or main, a way-down step) and the older
# scripts/aiwp-flow.sh, kept and no longer run, after
# scripts/lib/flow-merge.sh and scripts/lib/flow-lock.sh (flow_shown, flow_repo_key). The caller sets root (the
# workspace), SCRATCH (its temporary folder) and WORKTREE ("" at start), and removes a worktree left at its exit
# (remove_worktree).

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

# Pushes refspecs (<object>:<ref>, never forced) to the remote in one atomic push: all of them or none. Only when the
# remote refuses atomicity (git's own message: it does not advertise atomic push), the same refs go one at a time
# (push_refs_one_by_one). Prints why on stderr; returns 0 when every ref is on the remote, 1 when nothing moved (the
# remote refused, or a ref is there at another sha), 3 when a push one ref at a time stopped halfway: the refs before
# it are on the remote (named on stderr), and the same command again completes it.
push_refs() {
  local src="$1" err
  shift
  err="$(LC_ALL=C LANGUAGE='' timeout 120 git -C "$src" push -q --atomic origin "$@" 2>&1)" && return 0
  case "$err" in
    *"support --atomic"*)
      echo "no atomic push: the remote of $(flow_shown "$src") takes none; one ref at a time, the branches first, each checked on the remote before the next" >&2
      push_refs_one_by_one "$src" "$@"
      return
      ;;
  esac
  printf '%s\n' "$err" >&2
  return 1
}

# Prints the object a ref of the remote holds (a tag: the tag object), or nothing when it is not there; returns 1 when
# the remote cannot be read.
remote_ref_sha() {
  local src="$1" ref="$2" out
  out="$(timeout 120 git -C "$src" ls-remote origin "$ref" 2>/dev/null)" || return 1
  awk -v ref="$ref" '$2 == ref { print $1; exit }' <<<"$out"
}

# The refs of push_refs one at a time, on a remote that takes no atomic push: the branches (and any ref that is not a
# tag) first, in their order, then each tag, so a tag never points at a commit outside its branch. Before anything
# moves, each ref is read on the remote: one already at its object is skipped; a branch elsewhere than an ancestor of
# its commit, or a tag at another object, stops it with nothing moved. Then each push is checked on the remote
# (ls-remote) before the next. Returns as push_refs.
push_refs_one_by_one() {
  local src="$1" spec obj ref now new specs=() todo=() moved=() err
  shift
  for spec in "$@"; do [[ "${spec#*:}" == refs/tags/* ]] || specs+=("$spec"); done
  for spec in "$@"; do [[ "${spec#*:}" != refs/tags/* ]] || specs+=("$spec"); done
  for spec in "${specs[@]}"; do
    obj="${spec%%:*}" ref="${spec#*:}"
    new="$(git -C "$src" rev-parse -q --verify "$obj")" || {
      echo "$ref: $obj is not an object of $(flow_shown "$src"): stopped, nothing moved" >&2
      return 1
    }
    now="$(remote_ref_sha "$src" "$ref")" || {
      echo "the remote of $(flow_shown "$src") cannot be read: stopped, nothing moved" >&2
      return 1
    }
    if [ "$now" = "$new" ]; then
      echo "skip $ref ${new:0:12}: already on the remote" >&2
      continue
    fi
    if [ -n "$now" ] && { [[ "$ref" == refs/tags/* ]] ||
      ! git -C "$src" cat-file -e "$now^{commit}" 2>/dev/null ||
      ! git -C "$src" merge-base --is-ancestor "$now" "$new" 2>/dev/null; }; then
      echo "$ref is on the remote at ${now:0:12}, not at ${new:0:12} nor before it: stopped, nothing moved; find out who moved it" >&2
      return 1
    fi
    todo+=("$new:$ref")
  done
  for spec in "${todo[@]}"; do
    new="${spec%%:*}" ref="${spec#*:}"
    if ! err="$(LC_ALL=C LANGUAGE='' timeout 120 git -C "$src" push -q origin "$spec" 2>&1)" ||
      [ "$(remote_ref_sha "$src" "$ref")" != "$new" ]; then
      [ -z "$err" ] || printf '%s\n' "$err" >&2
      if [ "${#moved[@]}" -eq 0 ]; then
        echo "$ref ${new:0:12} is not on the remote: stopped, nothing moved" >&2
        return 1
      fi
      echo "$ref ${new:0:12} is not on the remote: stopped after ${#moved[@]} of ${#todo[@]} refs; on the remote already: ${moved[*]}; the same command again pushes the rest" >&2
      return 3
    fi
    echo "pushed $ref ${new:0:12}: checked on the remote" >&2
    moved+=("$ref")
  done
  return 0
}
