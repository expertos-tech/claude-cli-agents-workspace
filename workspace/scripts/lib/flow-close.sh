# shellcheck shell=bash
# The closing check of an operation of the git flow (a /merge now; a promotion, a fix and its way down when their
# scripts come): at its end every commit it produced is on the remote, on its destination, the work branch is gone,
# and nothing of it is left pending. Deterministic, from git only; it changes nothing but the remote-tracking refs it
# fetches. Sourced by scripts/aiwp-gate.sh and the flow scripts.
#
# flow_close_check <repo> <destination> <sha> [--branch <work branch>] [--clone <clone>] [--judged <sha>]
#                  [--recorded <log>] [--tag <tag>=<sha>]... [--down]
#   <repo>: the source repository (projects/<repo>, a physical path). Always checked: <sha> is on <destination> of the
#   remote (with no remote: of the repository) and on its local <destination>, and the checkout of <repo> has no
#   change. --branch: the work branch is gone from the remote (no remote: from <repo>). --clone: the clone has no
#   change, no file never added (git-ignored ones aside; the first ten named), no stash and no commit of its branch
#   beyond <sha> (or the commit --judged names: the one the clone holds when the destination took it through a pull
#   request, at a merge commit the clone never fetched). --recorded: the log holds the shas recorded before the
#   work branch left (a "recorded" line with tip=<sha>). --tag: the tag is on the remote (no remote: in <repo>) on that
#   commit. --down: no way down pending (way_down_pending).
# Prints one "pending: <what>" line per item left, then "closing check: passed" or "closing check: failed (<n>
# pending)"; returns 0 when passed, 1 otherwise.

# The pairs "<upper> <lower>" of the way down, read from the one source of truth (scripts/git-flow.json: each type with
# a way_down_of gives that branch and the destination of its way down), one per line.
flow_down_pairs() {
  python3 -I -c 'import json, sys
for spec in json.load(open(sys.argv[1], encoding="utf-8"))["types"].values():
    if spec.get("way_down_of"):
        print(spec["way_down_of"], spec["destination"])' "$(dirname "${BASH_SOURCE[0]}")/../git-flow.json"
}

# Prints the commit a permanent branch of a repository is at: the remote's (fetched into its remote-tracking ref), or
# with no remote the local branch; nothing when it has none. Returns 1 when the remote cannot be read.
flow_permanent_sha() {
  local src="$1" name="$2" lines
  if git -C "$src" remote get-url origin >/dev/null 2>&1; then
    lines="$(timeout 120 git -C "$src" ls-remote origin "refs/heads/$name")" || return 1
    [ -n "$lines" ] || return 0
    timeout 120 git -C "$src" fetch -q --no-tags origin "+refs/heads/$name:refs/remotes/origin/$name" || return 1
    git -C "$src" rev-parse "refs/remotes/origin/$name"
  else
    git -C "$src" rev-parse -q --verify "refs/heads/$name" || true
  fi
}

# Prints one "<upper> <lower>" line per way down pending in a repository: a fix merged on <upper> that <lower> does
# not hold yet (<upper> is not an ancestor of <lower>), both read from the remote (no remote: local). A pair where the
# repository lacks one of the two is left out. Returns 1 when the remote cannot be read.
way_down_pending() {
  local src="$1" upper lower up low
  while read -r upper lower; do
    [ -n "$upper" ] || continue
    up="$(flow_permanent_sha "$src" "$upper")" || return 1
    low="$(flow_permanent_sha "$src" "$lower")" || return 1
    [ -n "$up" ] && [ -n "$low" ] || continue
    git -C "$src" merge-base --is-ancestor "$up" "$low" || printf '%s %s\n' "$upper" "$lower"
  done < <(flow_down_pairs)
}

# The closing check (see the head of this file).
flow_close_check() {
  local src="$1" dest="$2" sha="$3" branch="" clone="" log="" down=0 tags=() pending=() remote=0 tip rc t name want \
    have lines changes n pair status added judged="$3"
  shift 3
  while [ $# -gt 0 ]; do
    case "$1" in
      --branch) branch="$2"; shift ;;
      --clone) clone="$2"; shift ;;
      --judged) judged="$2"; shift ;;
      --recorded) log="$2"; shift ;;
      --tag) tags+=("$2"); shift ;;
      --down) down=1 ;;
      *) echo "flow_close_check: unknown option: $1" >&2; return 2 ;;
    esac
    shift
  done
  git -C "$src" remote get-url origin >/dev/null 2>&1 && remote=1
  if tip="$(flow_permanent_sha "$src" "$dest")"; then
    if [ -z "$tip" ] || ! git -C "$src" merge-base --is-ancestor "$sha" "$tip" 2>/dev/null; then
      if [ "$remote" = 1 ]; then pending+=("${sha:0:12} is not on $dest of the remote"); else pending+=("${sha:0:12} is not on $dest"); fi
    fi
  else
    pending+=("the remote cannot be read: $dest is unknown there")
  fi
  if [ "$remote" = 1 ] && ! git -C "$src" merge-base --is-ancestor "$sha" "refs/heads/$dest" 2>/dev/null; then
    pending+=("${sha:0:12} is not on the local $dest of the repository")
  fi
  if declare -F projects_changes >/dev/null; then changes="$(projects_changes "$src" 2>/dev/null)" || changes="?"; else changes="$(git -C "$src" status --porcelain 2>/dev/null)" || changes="?"; fi
  [ -z "$changes" ] || pending+=("a change not committed in the checkout of the repository")
  if [ -n "$branch" ]; then
    if [ "$remote" = 1 ]; then
      rc=0
      timeout 60 git -C "$src" ls-remote --exit-code origin "refs/heads/$branch" >/dev/null 2>&1 || rc=$?
      case "$rc" in
        0) pending+=("the work branch $branch is still on the remote") ;;
        2) ;;
        *) pending+=("the remote cannot be read: whether $branch left it is unknown") ;;
      esac
    elif git -C "$src" rev-parse -q --verify "refs/heads/$branch" >/dev/null; then
      pending+=("the work branch $branch is still in the repository")
    fi
  fi
  if [ -n "$clone" ]; then
    if status="$(git -C "$clone" status --porcelain --untracked-files=all 2>/dev/null)"; then
      ! awk '!/^\?\? / && NF { f = 1 } END { exit !f }' <<<"$status" || pending+=("a change not committed in the clone ${clone##*/}")
      added="$(awk '/^\?\? / { n++; if (n <= 10) printf "%s%s", (n > 1 ? " " : ""), substr($0, 4) }
        END { if (n > 10) printf " ... (%d files)", n }' <<<"$status")"
      [ -z "$added" ] || pending+=("a file never added in the clone ${clone##*/}: $added")
    else
      pending+=("the clone ${clone##*/} cannot be read: whether it has a change is unknown")
    fi
    [ -z "$(git -C "$clone" stash list 2>/dev/null)" ] || pending+=("a stash in the clone ${clone##*/}")
    if [ -n "$branch" ] && git -C "$clone" rev-parse -q --verify "refs/heads/$branch" >/dev/null; then
      n="$(git -C "$clone" rev-list --count "refs/heads/$branch" "^$judged" 2>/dev/null || echo '?')"
      [ "$n" = 0 ] || pending+=("$n commit(s) of $branch in the clone ${clone##*/} not on $dest")
    fi
  fi
  if [ -n "$log" ]; then
    grep -q "	recorded	.*tip=$sha" "$log" 2>/dev/null || pending+=("the shas of the merge are not recorded in its log")
  fi
  for t in ${tags[@]+"${tags[@]}"}; do
    name="${t%%=*}"
    want="${t#*=}"
    if [ "$remote" = 1 ]; then
      lines="$(timeout 60 git -C "$src" ls-remote origin "refs/tags/$name" "refs/tags/$name^{}" 2>/dev/null)" || lines="?"
      have="$(printf '%s\n' "$lines" | awk -v r="refs/tags/$name^{}" '$2 == r { print $1 }')"
      [ -n "$have" ] || have="$(printf '%s\n' "$lines" | awk -v r="refs/tags/$name" '$2 == r { print $1 }')"
    else
      have="$(git -C "$src" rev-parse -q --verify "refs/tags/$name^{commit}" || true)"
    fi
    if [ -z "$have" ]; then pending+=("the tag $name is not on the remote"); elif [ "$have" != "$want" ]; then pending+=("the tag $name is on another commit"); fi
  done
  if [ "$down" = 1 ]; then
    if lines="$(way_down_pending "$src")"; then
      while read -r pair; do
        [ -n "$pair" ] || continue
        pending+=("a way down: ${pair% *} is not in ${pair#* } (a fix merged on ${pair% *} has not gone down yet)")
      done <<<"$lines"
    else
      pending+=("the remote cannot be read: whether a way down is pending is unknown")
    fi
  fi
  if [ "${#pending[@]}" -eq 0 ]; then
    echo "closing check: passed"
    return 0
  fi
  printf 'pending: %s\n' "${pending[@]}"
  echo "closing check: failed (${#pending[@]} pending)"
  return 1
}
