# shellcheck shell=bash
# The closing check of an operation of the git flow (a /merge now; a promotion, a fix and its way down when their
# scripts come): at its end every commit it produced is on the remote, on its destination, the work branch is gone,
# and nothing of it is left pending. Deterministic, from git only; it changes nothing but the remote-tracking refs it
# fetches. Sourced by scripts/aiwp-gate.sh and the flow scripts; a squash of a pull request is read from the logs of
# scripts/lib/flow-lock.sh when that library is sourced too and $root is the workspace.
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

# Prints the lowest permanent branch of the way down, the one that is no upper branch of any pair (flow_down_pairs:
# developer in the table of today): the branch that gets the descent tag of a fix, never a version tag.
flow_lowest_permanent() {
  flow_down_pairs | awk '{ up[$1] = 1; low[NR] = $2 } END { for (i = 1; i <= NR; i++) if (!(low[i] in up)) { print low[i]; exit } }'
}

# flow_descent_done <repo> <upper> <lower>
# Succeeds when the way down from <upper> to <lower> is done by the table's rule (BR-8 of bugfix-flow, python3 -I
# scripts/git-flow.py way-down): <upper> in <lower>, or the descent tag of the last version of <upper> in the
# repository; never by content. Reads the remote-tracking refs (no remote: the local branches) and the local tags as
# they are: the caller fetches first.
flow_descent_done() {
  local src="$1" remote=""
  git -C "$src" remote get-url origin >/dev/null 2>&1 && remote=origin
  python3 -I "$(dirname "${BASH_SOURCE[0]}")/../git-flow.py" way-down --repo "$src" --remote "$remote" "$2" "$3" \
    >/dev/null 2>&1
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

# flow_same_tree <src> <commit> <commit>
# Succeeds when the two commits have the same tree: the test of a pull request merged on the git server, which may
# leave a merge commit, a fast-forward or a squash of the tree the checks judged.
flow_same_tree() {
  [ "$(git -C "$1" rev-parse -q --verify "$2^{tree}")" = "$(git -C "$1" rev-parse -q --verify "$3^{tree}")" ]
}

# flow_squash_of <src> <commit> <judged> <before>
# Succeeds when <commit> is the squash of a pull request of <judged> into a branch that was at <before>: its one parent
# is <before> and its tree is the tree of <judged> (flow_same_tree).
flow_squash_of() {
  local src="$1" commit="$2" judged="$3" before="$4" parents
  parents="$(git -C "$src" rev-parse "$commit^@" 2>/dev/null)" || return 1
  [ -n "$before" ] && [ "$parents" = "$(git -C "$src" rev-parse -q --verify "$before^{commit}" 2>/dev/null)" ] &&
    flow_same_tree "$src" "$commit" "$judged"
}

# flow_squash_holds <src> <sha> <lower> <lower tip>
# Prints the commit of <lower> that holds <sha> by a squash, and succeeds: a merge into <lower> through a pull request
# whose log (.work/merges/<repo>/ of the workspace $root, scripts/lib/flow-lock.sh) records the commit the checks
# judged ("pr done ... sha=<judged> destination=<lower>", <sha> in it) and the commit <lower> took for it ("recorded
# done ... tip=<t> destination=<lower> before=<b>", the record of the merge: the one of the branch of the pull request
# names no before=), with <t> in <lower tip> and the squash of <judged> on <b> (flow_squash_of). The way down of a fix
# into a protected branch merged by squash: <lower> never holds <sha> by ancestry. Nothing found: returns 1.
flow_squash_holds() {
  local src="$1" sha="$2" lower="$3" low="$4" dir judged tip before
  [ -n "${root:-}" ] && [ -n "$low" ] && declare -F flow_repo_key >/dev/null || return 1
  dir="$root/.work/merges/$(flow_repo_key "$root" "$src")"
  [ -d "$dir" ] || return 1
  while read -r judged tip before; do
    if git -C "$src" merge-base --is-ancestor "$sha" "$judged" 2>/dev/null &&
      git -C "$src" merge-base --is-ancestor "$tip" "$low" 2>/dev/null &&
      flow_squash_of "$src" "$tip" "$judged" "$before"; then
      printf '%s\n' "$tip"
      return 0
    fi
  done < <(for log in "$dir"/*.log; do
    [ -f "$log" ] || continue
    awk -F '\t' -v dest="destination=$lower" '
      function val(key,   f, i, m) { m = split($4, f, " "); for (i = 1; i <= m; i++) if (index(f[i], key "=") == 1) return substr(f[i], length(key) + 2); return "" }
      $3 == "done" && index(" " $4 " ", " " dest " ") {
        if ($2 == "pr") judged = val("sha")
        else if ($2 == "recorded" && val("before") != "") { tip = val("tip"); before = val("before") }
      }
      END { if (judged != "" && tip != "" && before != "") print judged, tip, before }' "$log"
  done)
  return 1
}

# Prints one "<upper> <lower>" line per way down pending in a repository: a fix merged on <upper> that <lower> does
# not hold yet (<upper> is not an ancestor of <lower>, nor in a squash of a pull request <lower> took:
# flow_squash_holds, and the descent tag of the last version of <upper> does not exist: flow_descent_done, BR-8 of
# bugfix-flow; a squash made outside the flow stays pending until bugfix regularize), both read from the remote (no
# remote: local). A pair where the repository lacks one of the two is left out. Returns 1 when the remote cannot be
# read.
way_down_pending() {
  local src="$1" upper lower up low
  while read -r upper lower; do
    [ -n "$upper" ] || continue
    up="$(flow_permanent_sha "$src" "$upper")" || return 1
    low="$(flow_permanent_sha "$src" "$lower")" || return 1
    [ -n "$up" ] && [ -n "$low" ] || continue
    git -C "$src" merge-base --is-ancestor "$up" "$low" || flow_squash_holds "$src" "$up" "$lower" "$low" >/dev/null ||
      flow_descent_done "$src" "$upper" "$lower" || printf '%s %s\n' "$upper" "$lower"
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
