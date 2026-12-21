# shellcheck shell=bash disable=SC2154  # root: a global of scripts/aiwp-flow.sh
# The cycle close of the git flow (BR-29), automatic after a production (/promote main), per repo, deterministic and
# idempotent: qa and developer get the final commit of main, so main stays in qa and qa in developer (A-14) and every
# later move is a fast-forward. Sourced by scripts/aiwp-flow.sh after scripts/lib/flow-production.sh, whose helpers it
# uses (flow_commit, push_refs, die).
#
# Placement: a branch that holds nothing beyond the commit it must take fast-forwards to it (qa at the candidate takes
# the final commit of main itself, whose CHANGELOG.md is already closed; developer only when its tip is also in qa as it
# was, since a first production's join holds the old main without its code, BR-31, and a fast-forward there would drop
# from developer the commits never homologated); any other gets a close commit made by
# plumbing, "chore(release): close <tag>", whose parents are its tip and that commit (qa: the final commit of main;
# developer: the new qa) and whose tree is its own tip's with the candidate sections of the version made final with
# exactly the published entries (the others back to Unreleased), the references to the dependencies made final and a
# root repo's production versions table (scripts/flow-production.py files --mode close). Why a merge by plumbing: it
# keeps the branch's own code exactly (its tree, never a three-way merge that could revert or apply code), it puts
# the final commit in the history (so main is an ancestor of qa and qa of developer), and it rewrites nothing. A
# branch that already holds the commit is closed: nothing changes, a second run changes no file.

# cycle_close <src> <path> <tag> <label> <maps>
# Closes the cycle of the version of <tag> in qa and developer of one repo, from the state of its remote: one atomic
# push of both (a remote that refuses moves none; one with no atomic push: one at a time, push_refs), then the local
# branches.
cycle_close() {
  local src="$1" path="$2" tag="$3" label="$4" maps="$5" final qa dev qa_new dev_new specs=() rc=0
  final="$(git -C "$src" rev-parse "refs/tags/$tag^{commit}")"
  flow_log_open "$root" "$src" "$LOG_NAME" || die 1 "could not open the log of $path"
  if ! qa="$(flow_permanent_sha "$src" qa)" || ! dev="$(flow_permanent_sha "$src" developer)"; then
    die 1 "the remote of $path cannot be read: the cycle close of $tag waits; /promote main again goes on from here"
  fi
  qa_new="$(close_branch "$src" "$path" qa "$qa" "$final" "$final" "$tag" "$label" "$maps")" ||
    die 1 "the cycle close of $tag in qa of $path could not be made (above); main stands: settle it, then /promote main again"
  dev_new="$(close_branch "$src" "$path" developer "$dev" "$qa_new" "$final" "$tag" "$label" "$maps" "$qa")" ||
    die 1 "the cycle close of $tag in developer of $path could not be made (above); main stands: settle it, then /promote main again"
  [ "$qa_new" = "$qa" ] || specs+=("$qa_new:refs/heads/qa")
  [ "$dev_new" = "$dev" ] || specs+=("$dev_new:refs/heads/developer")
  if [ "${#specs[@]}" -gt 0 ] && flow_has_remote "$src"; then
    push_refs "$src" "${specs[@]}" || rc=$?
    case "$rc" in
      0) ;;
      3) die 1 "the remote of $path takes no atomic push, and the cycle close of $tag one ref at a time stopped halfway (above: what is on the remote already); main stands; tell the human, then /promote main again pushes the rest" ;;
      *) die 1 "the remote of $path refused the cycle close of $tag (${specs[*]##*:}; a protected qa or developer?): main stands; tell the human, then /promote main again goes on from here" ;;
    esac
  fi
  flow_local_destination "$src" qa "$qa_new" || true
  flow_local_destination "$src" developer "$dev_new" || true
  if [ "${#specs[@]}" -eq 0 ]; then
    echo "cycle closed: $path: $tag (already closed, nothing changed)"
  else
    flow_log cycle "done" "tag=$tag qa=$qa_new developer=$dev_new" || true
    echo "cycle closed: $path: $tag: qa at ${qa_new:0:12}, developer at ${dev_new:0:12}"
  fi
  REPORT+=("  $path: $tag at $final")
  CLOSED+=("$path|$tag|$final|$qa_new|$dev_new")
}

# close_branch <src> <path> <branch> <tip> <commit> <final> <tag> <label> <maps> [<kept>]
# Prints the tip of a branch once closed: as it is when it holds <commit>; <commit> when the tip is in it (a
# fast-forward) and, given <kept>, in <kept> too (the code <commit> keeps: qa as it was, for developer); else a close
# commit on both (above), which keeps the tip's code.
close_branch() {
  local src="$1" path="$2" branch="$3" tip="$4" commit="$5" final="$6" tag="$7" label="$8" maps="$9" kept="${10:-$5}"
  if git -C "$src" merge-base --is-ancestor "$commit" "$tip"; then
    printf '%s\n' "$tip"
  elif git -C "$src" merge-base --is-ancestor "$tip" "$commit" && git -C "$src" merge-base --is-ancestor "$tip" "$kept"; then
    printf '%s\n' "$commit"
  else
    if git -C "$src" merge-base --is-ancestor "$tip" "$commit"; then
      echo "cycle close: $path: $branch gets a close commit of $tag (a join holds its commits without their code)" >&2
    else
      echo "cycle close: $path: $branch gets a close commit of $tag (it holds commits $(git -C "$src" rev-parse --short "$commit") lacks)" >&2
    fi
    flow_commit "$src" "$path" "$tip" close "$label" "$final" "$maps" "chore(release): close $tag" "$tip" "$commit"
  fi
}

# The closing check of one repo of a production: the final commit on main and its tag on the remote, the closed qa and
# developer on the remote and in projects/<repo>, main in qa and qa in developer (no way down pending), the branch of
# its pull request gone (a protected main), the checkout clean. Prints the pending items, each with the repo; fails
# when any.
cycle_check() {
  local path="$1" tag="$2" entry src final qa dev out pr=()
  for entry in ${CLOSED[@]+"${CLOSED[@]}"}; do
    [ "${entry%%|*}" = "$path" ] || continue
    IFS='|' read -r _ _ final qa dev <<<"$entry"
  done
  src="$(repo_src "$path")"
  flow_log_open "$root" "$src" "$LOG_NAME" || true
  [ -z "$(flow_pr_sha "$(flow_pr_branch promote-main "$tag")")" ] || pr=(--branch "$(flow_pr_branch promote-main "$tag")")
  if out="$(flow_close_check "$src" main "$final" --tag "$tag=$final" ${pr[@]+"${pr[@]}"} && flow_close_check "$src" qa "$qa" &&
    flow_close_check "$src" developer "$dev" --down)"; then
    flow_log close passed "tag=$tag sha=$final" || true
    return 0
  fi
  printf '%s\n' "$out" | grep '^pending:' | sed "s|^pending: |pending: $path: |"
  flow_log close failed "tag=$tag sha=$final" || true
  return 1
}
