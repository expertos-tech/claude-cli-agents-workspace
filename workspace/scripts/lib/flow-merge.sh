# shellcheck shell=bash
# The merge of a work branch into the permanent branch its type gives, in the git flow developer -> qa -> main: the
# destination (from scripts/git-flow.py, never chosen here), the branch the checkout of the source repo stays on, the
# merge lock (the branch brings only its own commits, nothing of another permanent branch), the move of the
# destination by a fast-forward, and the deletion of the merged work branch. Sourced by scripts/aiwp-gate.sh (the two
# phases of the gate) and by the flow scripts that merge. <src> is a source repo (projects/<repo>, a physical path);
# $root, the workspace root, is the caller's, and so is the folder of the flow's programs (flow_scripts_dir), never
# inferred from where this file is. A function that refuses prints "error: <why>" on stderr and returns 1, with nothing
# changed.

# Prints the folder of the flow's programs (git-flow.py, git-flow.json), given by the caller: FLOW_SCRIPTS when it sets
# one (a caller whose root keeps them elsewhere), else <root>/scripts of its root; with neither, refuses and exits 2.
flow_scripts_dir() {
  if [ -n "${FLOW_SCRIPTS:-}" ]; then
    printf '%s\n' "$FLOW_SCRIPTS"
  elif [ -n "${root:-}" ]; then
    printf '%s\n' "$root/scripts"
  else
    echo "error: the flow's libraries need the caller's root (or FLOW_SCRIPTS, the folder of git-flow.py)" >&2
    exit 2
  fi
}

# Runs scripts/git-flow.py, the one source of the flow's decisions.
flow_cli() {
  local dir
  dir="$(flow_scripts_dir)" || exit 2
  python3 -I "$dir/git-flow.py" "$@"
}

# Prints why on stderr, as the scripts' errors read; the caller returns 1.
flow_fail() {
  echo "error: $*" >&2
}

# Succeeds when a source repo has an origin remote.
flow_has_remote() {
  git -C "$1" remote get-url origin >/dev/null 2>&1
}

# The path of a source repo to show: projects/<repo>, or custom.
flow_shown() {
  printf '%s\n' "${1#"$root"/}"
}

# Prints the destination of a clone's branch, the one its type gives (git-flow.py base; before the adoption, main of a
# repo with no developer), and refuses unless it is the base the clone recorded (its record's): a clone opened by an older
# flow (a fix/ branch of a hotfix, based on main) gets the way out. <kind>: the kind of the source repo (git-flow.py
# kind; default project), whose branch types are the only ones it takes.
flow_destination() {
  local src="$1" branch="$2" base="$3" work="$4" kind="${5:-project}" dest remote=""
  flow_has_remote "$src" && remote=origin
  dest="$(flow_cli base --repo "$src" --remote "$remote" --kind "$kind" "$branch" 2>&1)" || { flow_fail "refused: ${dest#refused: }"; return 1; }
  if [ "$dest" != "$base" ]; then
    flow_fail "refused: $branch enters $dest (python3 -I scripts/git-flow.py table), but this clone was opened from $base by an older flow: close it (bash scripts/aiwp-cmds.sh close $work --discard; its commits stay on the remote branch) and open it again (bash scripts/aiwp-cmds.sh open), bringing only its own changes; nothing changed"
    return 1
  fi
  echo "$dest"
}

# Prints the branch the checkout of a source repo stays on: the destination when it is developer, or when the repo
# has no developer (before the adoption, main); else developer: qa and main are moved as refs, never checked out.
flow_checkout_home() {
  local src="$1" dest="$2"
  if [ "$dest" = developer ] || { ! git -C "$src" rev-parse -q --verify refs/heads/developer >/dev/null &&
    ! git -C "$src" rev-parse -q --verify refs/remotes/origin/developer >/dev/null; }; then
    echo "$dest"
  else
    echo developer
  fi
}

# Gives a clone the permanent branches as its source repo knows them, fetched now: the remote's (no remote: the local
# branches of projects/<repo>), as its remote-tracking refs refs/remotes/origin/<name>; one the source lacks leaves the
# clone's tracking refs. The names come from the flow (git-flow.py type), never from here; what the session did to
# those refs in its clone never counts.
flow_mirror_permanents() {
  local src="$1" clone="$2" names p truth keep=" "
  if flow_has_remote "$src"; then
    names="$(timeout 120 git -C "$src" ls-remote --heads origin)" || { flow_fail "could not read the branches of the remote of $(flow_shown "$src")"; return 1; }
    names="$(printf '%s\n' "$names" | awk '{ sub("^refs/heads/", "", $2); print $2 }')"
  else
    names="$(git -C "$src" for-each-ref --format='%(refname:short)' refs/heads)"
  fi
  for p in $names; do
    case "$p" in */*) continue ;; esac
    [ "$(flow_cli type "$p" 2>/dev/null)" = permanent ] || continue
    if flow_has_remote "$src"; then
      timeout 120 git -C "$src" fetch -q --no-tags origin "+refs/heads/$p:refs/remotes/origin/$p" ||
        { flow_fail "could not fetch $p of $(flow_shown "$src") from the remote"; return 1; }
      truth="refs/remotes/origin/$p"
    else
      truth="refs/heads/$p"
    fi
    git -C "$clone" fetch -q --no-tags "$src" "+$truth:refs/remotes/origin/$p" ||
      { flow_fail "could not give $p of $(flow_shown "$src") to the clone"; return 1; }
    keep+="$p "
  done
  for p in $(git -C "$clone" for-each-ref --format='%(refname:lstrip=3)' refs/remotes/origin); do
    case "$p" in */* | HEAD) continue ;; esac
    case "$keep" in *" $p "*) continue ;; esac
    [ "$(flow_cli type "$p" 2>/dev/null)" = permanent ] || continue
    git -C "$clone" update-ref -d "refs/remotes/origin/$p"
  done
}

# The merge lock (BR-5 of git-flow): the clone's branch, at its HEAD, brings only its own commits into the
# destination, nothing of another permanent branch (git-flow.py check-merge), whatever a merge commit carried in (a
# merge runs no pre-commit hook, so this is where it is judged).
flow_require_own_commits() {
  local src="$1" clone="$2" branch="$3" dest="$4" why
  flow_mirror_permanents "$src" "$clone" || return 1
  why="$(flow_cli check-merge --repo "$clone" --remote origin "$branch" "$dest" 2>&1)" ||
    { flow_fail "refused: ${why#refused: }; nothing changed"; return 1; }
}

# Prints where the merge of a sha into the destination of a source repo stands, read from the remote (fetched into its
# remote-tracking ref; no remote: the local branch), for phase 2 to act from that state (BR-28 of git-flow): "pending"
# (the destination is at <before>, the commit phase 1 judged: the merge is still to do), "merged" (it is at the sha: a
# phase 2 moved it and stopped after), "past" (it holds the sha and moved past it since: no step goes on from there),
# or "moved" (anything else: it moved after phase 1). Returns 1 when the remote cannot be read.
flow_merge_state() {
  local src="$1" dest="$2" sha="$3" before="$4" at
  if flow_has_remote "$src"; then
    timeout 120 git -C "$src" fetch -q --no-tags origin "+refs/heads/$dest:refs/remotes/origin/$dest" 2>/dev/null || return 1
    at="$(git -C "$src" rev-parse -q --verify "refs/remotes/origin/$dest")" || return 1
  else
    at="$(git -C "$src" rev-parse -q --verify "refs/heads/$dest")" || at=""
  fi
  if [ "$at" = "$before" ]; then
    echo pending
  elif [ "$at" = "$sha" ]; then
    echo merged
  elif [ -n "$at" ] && git -C "$src" merge-base --is-ancestor "$sha" "$at" 2>/dev/null; then
    echo past
  else
    echo moved
  fi
}

# Brings the local destination of a source repo to the sha its remote already holds, by a fast-forward: a merge
# --ff-only when it is checked out, else the ref. Already there: nothing to do. When it cannot (a lock file in the
# checkout, a local commit the remote lacks), prints an attention: line with what blocks it, in git's words, and the
# command that ends it, and returns 1: the merge stands, and the closing check names the local destination.
flow_local_destination() {
  local src="$1" dest="$2" sha="$3" at err
  at="$(git -C "$src" rev-parse -q --verify "refs/heads/$dest")" || at=""
  [ "$at" != "$sha" ] || return 0
  if [ -n "$at" ] && ! git -C "$src" merge-base --is-ancestor "$at" "$sha" 2>/dev/null; then
    echo "attention: $dest of the remote is at $sha, but the local $dest of $(flow_shown "$src") has commits the remote lacks: tell the human"
    return 1
  fi
  if [ "$(git -C "$src" symbolic-ref -q --short HEAD)" = "$dest" ]; then
    err="$(git -C "$src" merge -q --ff-only "$sha" 2>&1)" && return 0
    echo "attention: $dest of the remote is at $sha, but the local $dest could not fast-forward to it: ${err%%$'\n'*}; once that is solved, the same phase 2 again goes on from here (or git -C $(flow_shown "$src") merge --ff-only origin/$dest)"
  else
    if [ -n "$at" ]; then err="$(git -C "$src" update-ref "refs/heads/$dest" "$sha" "$at" 2>&1)" && return 0
    else err="$(git -C "$src" update-ref "refs/heads/$dest" "$sha" 2>&1)" && return 0; fi
    echo "attention: $dest of the remote is at $sha, but the local $dest could not move: ${err%%$'\n'*}; once that is solved, the same phase 2 again goes on from here (or git -C $(flow_shown "$src") fetch origin $dest:$dest)"
  fi
  return 1
}

# Moves the destination of a source repo to the sha, by a fast-forward from the commit phase 1 judged: the remote's
# first (a push the remote may refuse, which changes nothing), then the local branch (flow_local_destination: once the
# remote moved, a local branch that cannot follow is said and never fails the merge). No remote: the local branch
# only, and a failure there changes nothing.
flow_move_destination() {
  local src="$1" dest="$2" sha="$3" before="$4"
  git -C "$src" merge-base --is-ancestor "$before" "$sha" ||
    { flow_fail "$dest cannot fast-forward to $sha: run the gate again; nothing changed"; return 1; }
  if flow_has_remote "$src"; then
    timeout 120 git -C "$src" push -q origin "$sha:refs/heads/$dest" ||
      { flow_fail "the remote refused the push of $dest (a protected branch?); nothing changed: tell the human"; return 1; }
    flow_local_destination "$src" "$dest" "$sha" || true
  elif ! flow_local_destination "$src" "$dest" "$sha" >&2; then
    flow_fail "$dest of $(flow_shown "$src") could not move (above); nothing changed"
    return 1
  fi
}

# Deletes the merged work branch from the remote (no remote: from projects/<repo>), only once the destination there
# holds the sha; the normalization branch too (E-7 of git-flow: its sha is in the log, its checkpoint tags stay). Logs
# the deletion (flow_log, when a log is open). A branch already gone (a phase 2 that resumes) is said. A failure is said,
# never fatal: the closing check names it.
flow_delete_work_branch() {
  local src="$1" branch="$2" dest="$3" sha="$4" at rc
  if flow_has_remote "$src"; then
    at="$(timeout 120 git -C "$src" ls-remote origin "refs/heads/$dest" | awk '{ print $1; exit }')" || at=""
    if [ -z "$at" ] || ! git -C "$src" merge-base --is-ancestor "$sha" "$at" 2>/dev/null; then
      echo "attention: $dest of the remote does not show $sha: $branch stays on the remote"
      return 0
    fi
    rc=0
    timeout 60 git -C "$src" ls-remote --exit-code origin "refs/heads/$branch" >/dev/null 2>&1 || rc=$?
    if [ "$rc" = 2 ]; then
      echo "already gone from the remote: $branch"
      return 0
    fi
    if timeout 120 git -C "$src" push -q origin --delete "$branch" 2>/dev/null; then
      echo "deleted from the remote: $branch"
      ! declare -F flow_log >/dev/null || flow_log deleted "done" "branch=$branch" || true
    else
      echo "attention: $branch is still on the remote"
    fi
  elif git -C "$src" merge-base --is-ancestor "refs/heads/$branch" "refs/heads/$dest" 2>/dev/null; then
    if git -C "$src" branch -q -D "$branch" 2>/dev/null; then
      ! declare -F flow_log >/dev/null || flow_log deleted "done" "branch=$branch" || true
    fi
  fi
}
