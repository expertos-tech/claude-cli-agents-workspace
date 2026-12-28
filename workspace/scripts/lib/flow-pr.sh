# shellcheck shell=bash
# The pull-request route of a protected qa or main (BR-35 of git-flow): when the remote refuses the direct push of the
# permanent branch, the commit the checks judged goes to a branch of its own, promote-main/<tag> for a production,
# bugfix-<qa|main>/<tag> for the publication of a fix and bugfix-qa/<step> for a step of its way down, and a pull
# request of it into that branch is opened (gh, or the command AIWP_GH names). Nothing is tagged until the pull request
# is merged; the same command again reads its state from the remote and, once merged, tags the destination on the
# tree the checks judged (a merge commit, a fast-forward or a squash of that tree) and deletes the branch of the pull
# request, its sha recorded in the log first (BR-26). Sourced by scripts/aiwp-gate.sh (the way down of a production fix
# into qa), the maintenance (tests/lib/flow.sh) and the older scripts/aiwp-flow.sh, kept and no longer run, after
# scripts/lib/flow-lock.sh (flow_log, flow_logged: FLOW_LOG open). <src> is the repository that pushes, with an origin
# remote. A function that fails prints why on stderr.

# flow_pr_branch <promote-main|bugfix-qa|bugfix-main> <tag or step>
# Prints the branch of a pull request: <kind>/<name>, a / of the name written -.
flow_pr_branch() {
  printf '%s/%s\n' "$1" "${2//\//-}"
}

# flow_pr_sha <branch>
# Prints the commit the log of the operation recorded for the pull request of a branch ("pr done branch=<it>
# sha=<it>"), or nothing.
flow_pr_sha() {
  [ -n "$FLOW_LOG" ] && [ -f "$FLOW_LOG" ] || return 0
  awk -F '\t' -v want="branch=$1" '$2 == "pr" && $3 == "done" && index(" " $4 " ", " " want " ") &&
    match(" " $4 " ", / sha=[0-9a-f]+ /) { sha = substr(" " $4 " ", RSTART + 5, RLENGTH - 6) }
    END { if (sha != "") print sha }' "$FLOW_LOG"
}

# flow_pr_open <src> <branch> <dest> <sha> <title> <body>
# Pushes <sha> to <branch> of the remote (already there on it: kept) and opens its pull request into <dest>; logs "pr
# done branch=<branch> sha=<sha> destination=<dest>" and prints its URL. Returns 1 when the remote refuses the branch
# (nothing opened), 2 when the pull request could not be opened (the branch stays pushed, the log says so).
flow_pr_open() {
  local src="$1" branch="$2" dest="$3" sha="$4" title="$5" body="$6" at err url
  at="$(timeout 120 git -C "$src" ls-remote origin "refs/heads/$branch" | awk '{ print $1; exit }')" || at=""
  if [ "$at" != "$sha" ]; then
    err="$(timeout 120 git -C "$src" push -q origin "$sha:refs/heads/$branch" 2>&1)" || {
      echo "the remote refused $branch too: ${err%%$'\n'*}" >&2
      return 1
    }
  fi
  url="$(cd "$src" && timeout 120 "${AIWP_GH:-gh}" pr create --base "$dest" --head "$branch" --title "$title" \
    --body "$body" </dev/null)" || {
    flow_log pr failed "branch=$branch sha=$sha destination=$dest" || true
    echo "$branch is pushed, but its pull request into $dest could not be opened" >&2
    return 2
  }
  flow_log pr "done" "branch=$branch sha=$sha destination=$dest" || true
  printf '%s\n' "$url"
}

# flow_pr_state <src> <dest> <sha>
# Where the pull request of the judged commit <sha> into <dest> stands, read from the remote (fetched): "merged <tip>"
# (<dest> is at <sha>, or at a commit with its tree: merged), "waiting" (<dest> is an ancestor of <sha>: not merged
# yet) or "moved" (anything else: <dest> moved and does not hold that tree). Returns 1 when the remote cannot be read.
flow_pr_state() {
  local src="$1" dest="$2" sha="$3" tip
  tip="$(flow_permanent_sha "$src" "$dest")" || return 1
  if [ -n "$tip" ] && { [ "$tip" = "$sha" ] || flow_same_tree "$src" "$tip" "$sha"; }; then
    echo "merged $tip"
  elif [ -n "$tip" ] && git -C "$src" merge-base --is-ancestor "$tip" "$sha"; then
    echo waiting
  else
    echo moved
  fi
}

# flow_pr_leave <src> <branch> <dest>
# Once its pull request is merged (<dest> of the remote holds the commit the log recorded for it, or its tree): the
# branch and that commit recorded in the log ("recorded branch=<branch> tip=<sha> destination=<dest>"), then the
# branch deleted from the remote, only while it still points at that commit (moved since: kept, said). A branch
# already gone is said; nothing recorded for the branch: nothing to do. Never fatal: the closing check names a branch
# left.
flow_pr_leave() {
  local src="$1" branch="$2" dest="$3" sha at state rc=0
  sha="$(flow_pr_sha "$branch")"
  [ -n "$sha" ] || return 0
  state="$(flow_pr_state "$src" "$dest" "$sha")" || state=""
  case "$state" in
    merged\ *) ;;
    *) echo "attention: $dest of the remote does not hold the pull request of $branch yet: it stays on the remote"; return 0 ;;
  esac
  at="$(timeout 60 git -C "$src" ls-remote origin "refs/heads/$branch")" || rc=$?
  if [ "$rc" != 0 ]; then
    echo "attention: the remote cannot be read: whether $branch is still there is unknown"
    return 0
  fi
  at="${at%%[[:space:]]*}"
  if [ -z "$at" ]; then
    echo "already gone from the remote: $branch"
    return 0
  fi
  if [ "$at" != "$sha" ]; then
    echo "attention: $branch of the remote is at ${at:0:12}, not ${sha:0:12} its pull request carried: kept on the remote; tell the human"
    return 0
  fi
  if ! flow_logged recorded "branch=$branch" && ! flow_log recorded "done" "branch=$branch tip=$sha destination=$dest"; then
    echo "attention: the sha of $branch could not be recorded under .work/merges/: it stays on the remote"
    return 0
  fi
  if timeout 120 git -C "$src" push -q origin --delete "$branch" 2>/dev/null; then
    echo "deleted from the remote: $branch (its pull request merged; ${sha:0:12} recorded in its log)"
    flow_log deleted "done" "branch=$branch" || true
  else
    echo "attention: $branch is still on the remote"
  fi
}

FLOW_PR_URL=""

# flow_push_or_pr <src> <dest> <sha> <tag spec|-> <branch> <title> <body> [<spec>...]
# Moves <dest> of the remote to <sha> (when it is not there yet) and pushes the tag spec (<tag object>:refs/tags/<tag>)
# and the other specs given in one atomic push: all of them or none (BR-11 of git-flow part 2); a remote with no atomic
# push gets them one at a time, <dest> first (push_refs). The push refused while <dest> is not at <sha> (a protected branch): nothing published, the pull request of <sha>
# from <branch> instead (flow_pr_open), its URL in FLOW_PR_URL, nothing tagged. One opened for <sha> before (the log)
# is never opened twice. Returns 0 when <dest> and the tag are on the remote; 1 when the remote refused <dest> and
# <branch> too (nothing moved); 2 when <branch> is pushed but its pull request could not be opened; 3 when the pull
# request is open; 4 when <dest> is at <sha> (its pull request merged) and the remote refused the tag and the other
# specs (none pushed, why on stderr); 5 when the pull request opened before waits for its merge (or <dest> moved and
# does not hold its tree: flow_pr_state says which); 6 when the remote has no atomic push and the push one ref at a
# time stopped halfway (what is on the remote already, on stderr; the same command again pushes the rest).
flow_push_or_pr() {
  local src="$1" dest="$2" sha="$3" tag="$4" branch="$5" title="$6" body="$7" at specs=() rc=0 err
  shift 7
  FLOW_PR_URL=""
  at="$(flow_permanent_sha "$src" "$dest")" || { echo "the remote cannot be read: $dest is unknown there" >&2; return 1; }
  [ "$at" = "$sha" ] || specs+=("$sha:refs/heads/$dest")
  [ "$tag" = - ] || specs+=("$tag")
  specs+=("$@")
  [ "${#specs[@]}" -gt 0 ] || return 0
  if [ "$at" != "$sha" ] && [ "$(flow_pr_sha "$branch")" = "$sha" ]; then
    echo "the pull request of ${sha:0:12} ($branch -> $dest) is open: $(flow_pr_state "$src" "$dest" "$sha" || echo unknown)" >&2
    return 5
  fi
  err="$(push_refs "$src" "${specs[@]}" 2>&1)" || rc=$?
  if [ "$rc" = 0 ]; then
    [ -z "$err" ] || printf '%s\n' "$err" >&2
    return 0
  fi
  if [ "$rc" = 3 ]; then
    printf '%s\n' "$err" >&2
    return 6
  fi
  if [ "$(flow_permanent_sha "$src" "$dest" 2>/dev/null)" != "$sha" ]; then
    rc=0
    # shellcheck disable=SC2034  # FLOW_PR_URL: read by the callers
    FLOW_PR_URL="$(flow_pr_open "$src" "$branch" "$dest" "$sha" "$title" "$body")" || rc=$?
    [ "$rc" = 0 ] || return "$((rc == 1 ? 1 : 2))"
    return 3
  fi
  [ "$tag" != - ] || [ "$#" -gt 0 ] || return 0
  printf '%s\n' "$err" >&2
  return 4
}

# flow_pr_leave_all <src>
# Deletes from the remote each branch of a pull request the log of the operation opened that is merged now and not
# deleted yet (flow_pr_leave); one not merged yet is left, silently.
flow_pr_leave_all() {
  local src="$1" branch dest sha state
  [ -n "$FLOW_LOG" ] && [ -f "$FLOW_LOG" ] || return 0
  while read -r branch dest; do
    [ -n "$branch" ] || continue
    ! flow_logged deleted "branch=$branch" || continue
    sha="$(flow_pr_sha "$branch")"
    state="$(flow_pr_state "$src" "$dest" "$sha" 2>/dev/null)" || continue
    case "$state" in merged\ *) flow_pr_leave "$src" "$branch" "$dest" ;; esac
  done < <(awk -F '\t' '$2 == "pr" && $3 == "done" && match(" " $4 " ", / branch=[^ ]+ /) {
      b = substr(" " $4 " ", RSTART + 8, RLENGTH - 9)
      d = ""; if (match(" " $4 " ", / destination=[^ ]+ /)) d = substr(" " $4 " ", RSTART + 13, RLENGTH - 14)
      if (!(b in seen)) { seen[b] = 1; print b, d } }' "$FLOW_LOG")
}
