# shellcheck shell=bash disable=SC2154  # root, work_root, clone_dir, requests: globals of tests/caw-work.sh
# The operations of the git flow developer -> qa -> main in the maintenance (git-flow BR-11, BR-12, BR-24, BR-29):
# promote qa|main (/caw-promote), bugfix (/caw-bugfix) and down (the way down of a fix and the cycle close of a
# production). Sourced by tests/caw-work.sh, which defines die, flow, fetch_origin, write_hooks, copy_language,
# clone_path, clone_branch, scan_leaving, delete_remote_branch and flow_locks_apply. Every decision comes from the
# product (workspace/scripts/git-flow.py, flow-version.py) and every move from its libraries (workspace/scripts/lib/:
# the lock and log, the tag check and object, the atomic push, the merge lock, the closing check, the owner's order, the
# pull request of a protected qa or main),
# with this repository as the one source repository: the root. A move happens only in this file, from the root, under
# the owner's /caw-promote or /caw-bugfix of the session (the order the UserPromptSubmit hook tests/caw-order.py
# records), after the company-terms scan of what leaves; never forced, never a moved tag.

FLOW_LIBS_LOADED=0

# Loads the product's libraries of the flow, once.
flow_libs() {
  local lib
  [ "$FLOW_LIBS_LOADED" -eq 0 ] || return 0
  for lib in flow-merge.sh flow-lock.sh flow-tag.sh flow-commit.sh flow-close.sh flow-order.sh flow-pr.sh; do
    [ -r "$root/workspace/scripts/lib/$lib" ] || die 1 "workspace/scripts/lib/$lib not found"
    # shellcheck source=/dev/null
    . "$root/workspace/scripts/lib/$lib"
  done
  FLOW_LIBS_LOADED=1
  trap 'flow_unlock' EXIT
}

# Runs the product's version engine (python3 -I workspace/scripts/flow-version.py --help).
flow_version() {
  python3 -I "$root/workspace/scripts/flow-version.py" "$@"
}

# Prints the root that keeps the owner's orders: the main root when this repository is a work clone of it (a session
# started in a clone), else this root (tests/caw-order.py writes there).
order_root() {
  local work tmp main
  work="$(dirname "$root")"
  tmp="$(dirname "$(dirname "$work")")"
  main="$(dirname "$tmp")"
  if [ "$(basename "$root")" = "$clone_dir" ] && [ "$(basename "$(dirname "$work")")" = work ] &&
    [ "$(basename "$tmp")" = tmp ] && [ -f "$main/tests/caw-work.sh" ]; then
    echo "$main"
  else
    echo "$root"
  fi
}

# The owner's order, in a session only (outside it, nothing to check: BR-6): the product's flow_order_require on the
# orders of order_root, its words those of the maintenance (/caw-promote, /caw-bugfix). Sets FLOW_ORDER_FILE.
flow_require_order() {
  local kind="$1" target="$2" out
  FLOW_ORDER_FILE=""
  flow_locks_apply || return 0
  out="$( (flow_order_require "$(order_root)" "$kind" "$target" && printf 'FILE=%s\n' "$FLOW_ORDER_FILE") 2>&1)" || {
    printf '%s\n' "$out" | sed -E 's#(^|[^a-z/-])/(promote|bugfix|merge)#\1/caw-\2#g' >&2
    exit 1
  }
  FLOW_ORDER_FILE="$(printf '%s\n' "$out" | sed -n 's/^FILE=//p' | tail -n 1)"
}

# Makes a clone of this repository for the flow under tmp/work/<work>/, its hooks set at the clone, its origin the
# root's, with the remote's branches and tags only. Prints nothing; dies, leaving nothing, when it cannot.
flow_clone() {
  local work="$1" clone="$work_root/$1/$clone_dir" url c
  url="$(git -C "$root" remote get-url origin 2>/dev/null)" || die 1 "this repository has no origin remote"
  mkdir -p "$work_root/$work"
  if ! git clone -q --local -c "core.hooksPath=$clone/.git/hooks" "$root" "$clone"; then
    rm -rf "${clone:?}"
    rmdir "$work_root/$work" 2>/dev/null || true
    die 1 "could not clone this repository"
  fi
  git -C "$clone" remote set-url origin "$url"
  git -C "$clone" for-each-ref --format='%(refname)' refs/remotes/origin refs/tags | while IFS= read -r c; do
    git -C "$clone" update-ref -d "$c"
  done
  if ! { fetch_origin "$clone" && with_timeout 120 git -C "$clone" fetch -q --tags origin 2>/dev/null; }; then
    rm -rf "${clone:?}"
    rmdir "$work_root/$work" 2>/dev/null || true
    die 1 "could not fetch origin ($url)"
  fi
}

# Leaves a flow clone that could not be prepared: removes it and dies with the reason.
flow_abandon() {
  rm -rf "${1:?}"
  rmdir "$(dirname "$1")" 2>/dev/null || true
  die 1 "$2; nothing was created"
}

# Writes the text a version transformation prints over a file of the clone: <clone> <file> <args of flow-version.py>.
# Returns 1, with the reason on stderr and the file unchanged, when the transformation refuses.
flow_rewrite() {
  local clone="$1" file="$2" out
  shift 2
  out="$(mktemp)"
  if ! flow_version "$@" "$clone/$file" >"$out" 2>"$out.err"; then
    cat "$out.err" >&2
    rm -f "$out" "$out.err"
    return 1
  fi
  rm -f "$out.err"
  cat "$out" >"$clone/$file"
  rm -f "$out"
}

# The newest candidate tag qa holds on the remote (vX.Y.Z-rc.N), or nothing.
newest_candidate() {
  git -C "$1" tag --merged refs/remotes/origin/qa --list 'v[0-9]*-rc.*' --sort=-v:refname | head -n 1
}

# The newest final tag a branch of the remote holds (vX.Y.Z), or nothing.
newest_final() {
  git -C "$1" tag --merged "refs/remotes/origin/$2" --list 'v[0-9]*' --sort=-v:refname | grep -v -- '-rc' | head -n 1
}

# promote qa|main --open: the clone of a promotion, on a detached HEAD at what it promotes, with the version files
# prepared; promote qa|main <work>: its publication.
cmd_promote() {
  local target="${1:-}"
  case "$target" in
    --help | -h) usage; return 0 ;;
    qa | main) ;;
    *) die 2 "usage: promote qa|main --open | promote qa|main <work>" ;;
  esac
  [ $# -eq 2 ] || { [ $# -eq 3 ] && [ "$2" != --open ]; } || die 2 "usage: promote $target --open | promote $target <work> [<sha>]"
  flow_libs
  if [ "$2" = --open ]; then promote_open "$target"; else promote_publish "$target" "$2" "${3:-}"; fi
}

# Opens the promotion clone (see usage).
promote_open() {
  local target="$1" work clone start tag label next rc="" final version moved
  work="$(date +%Y-%m-%d)-promote-$target"
  clone="$work_root/$work/$clone_dir"
  [ ! -e "$clone" ] || die 1 "tmp/work/$work is open already: publish it (promote $target $work) or close it (close $work --discard)"
  flow_clone "$work"
  git -C "$clone" rev-parse -q --verify refs/remotes/origin/qa >/dev/null ||
    flow_abandon "$clone" "origin has no qa: this repository has not adopted the git flow yet (docs/releases.md, \"Adoption\")"
  if [ "$target" = qa ]; then
    start="$(git -C "$clone" rev-parse refs/remotes/origin/developer)"
    git -C "$clone" merge-base --is-ancestor refs/remotes/origin/qa "$start" ||
      flow_abandon "$clone" "qa holds a fix developer lacks: its way down is pending (bash tests/caw-work.sh down <its work>)"
    [ "$(git -C "$clone" rev-parse refs/remotes/origin/qa)" != "$start" ] || flow_abandon "$clone" "nothing to promote: qa is developer"
    if ! next="$(git -C "$clone" show "$start:workspace/CHANGELOG.md" | flow_version next --repo "$clone" --changelog - 2>&1)"; then
      flow_abandon "$clone" "nothing to promote: no product change in the Unreleased section of workspace/CHANGELOG.md (${next%%$'\n'*})"
    fi
    tag="$(printf '%s\n' "$next" | awk '$1 == "candidate" { print $2; exit }')"
    label="${tag#v}"
  else
    rc="$(newest_candidate "$clone")"
    [ -n "$rc" ] || flow_abandon "$clone" "qa holds no candidate: /caw-promote qa first"
    start="$(git -C "$clone" rev-parse "$rc^{commit}")"
    tag="${rc%-rc.*}"
    version="${tag#v}"
    ! git -C "$clone" rev-parse -q --verify "refs/tags/$tag" >/dev/null || flow_abandon "$clone" "$tag exists already: $rc is in production"
    git -C "$clone" merge-base --is-ancestor refs/remotes/origin/main "$start" ||
      flow_abandon "$clone" "main holds commits $rc lacks (code never homologated, git-flow BR-31): tell the owner; nothing moves"
    moved="$(git -C "$clone" rev-list --count "$start..refs/remotes/origin/qa")"
    [ "$moved" = 0 ] || echo "attention: $moved commit(s) of qa after $rc stay out of this production"
  fi
  [ -n "$tag" ] || flow_abandon "$clone" "no version came out of workspace/scripts/flow-version.py"
  git -C "$clone" switch -q --detach "$start"
  git -C "$clone" for-each-ref --format='%(refname:short)' refs/heads | while IFS= read -r final; do
    git -C "$clone" branch -q -D "$final"
  done
  git -C "$clone" config caw.branch "promote-$target"
  git -C "$clone" config caw.flow "promote-$target"
  git -C "$clone" config caw.base "$target"
  git -C "$clone" config caw.start "$start"
  git -C "$clone" config caw.tag "$tag"
  [ -z "$rc" ] || git -C "$clone" config caw.rc "$rc"
  write_hooks "$clone"
  copy_language "$clone"
  if [ "$target" = qa ]; then
    flow_rewrite "$clone" workspace/CHANGELOG.md to-rc --label "$label" --date "$(date +%Y-%m-%d)" ||
      flow_abandon "$clone" "workspace/CHANGELOG.md could not take $label"
    flow_rewrite "$clone" CHANGELOG.md to-rc --label "$label" --date "$(date +%Y-%m-%d)" ||
      echo "attention: the root CHANGELOG.md did not take $label (above): write its section by hand"
    echo "version: $tag, the candidate of developer at ${start:0:12}"
    echo "prepared: workspace/CHANGELOG.md and CHANGELOG.md released as [$label]"
  else
    flow_rewrite "$clone" workspace/CHANGELOG.md to-final --version "$version" --date "$(date +%Y-%m-%d)" ||
      flow_abandon "$clone" "workspace/CHANGELOG.md could not make $rc final"
    flow_rewrite "$clone" CHANGELOG.md to-final --version "$version" --date "$(date +%Y-%m-%d)" ||
      echo "attention: the root CHANGELOG.md did not take $version (above): write its section by hand"
    printf '%s\n' "$version" >"$clone/workspace/VERSION"
    echo "version: $tag, the production of $rc at ${start:0:12}"
    echo "prepared: workspace/CHANGELOG.md and CHANGELOG.md made final as [$version], workspace/VERSION $version"
  fi
  echo "next: the rest of the version commit in the clone, then one commit \"chore(release): $tag\"; then bash tests/caw-work.sh promote $target $work"
  echo "path: tmp/work/$work/$clone_dir"
}

# Fetches the commit a clone holds at HEAD into the root, which pushes it: the root has no hooks (git-flow A-12), and
# what leaves was scanned first (scan_leaving).
flow_take_to_root() {
  local clone="$1" sha="$2"
  with_timeout 120 git -C "$root" fetch -q --no-tags "$clone" HEAD 2>/dev/null || die 1 "could not bring ${sha:0:12} to the root; nothing moved"
  git -C "$root" cat-file -e "$sha^{commit}" 2>/dev/null || die 1 "the root does not hold ${sha:0:12}; nothing moved"
}

# The company-terms scan of what a push of <sha> sends (this repository is public): a term stops it, for the owner.
flow_scan() {
  local clone="$1" sha="$2" rc=0
  scan_leaving "$clone" origin "$sha" || rc=$?
  case "$rc" in
    0) return 0 ;;
    3) die 1 "NOT moved: a company term in what leaves (above); the owner decides (rewrite the commit in the clone, then run this again)" ;;
    *) die 1 "NOT moved: the terms scan refused (above)" ;;
  esac
}

# Sets FLOW_TAG_SPEC to the push spec of the annotated tag <tag> on <sha> from the root (<tag object>:refs/tags/<tag>,
# or - when the remote already holds it there) and FLOW_TAGOBJ to its object, the tag checked first (the product's
# tag_check and tag_object); dies with nothing moved when the tag is on another commit.
flow_tag_set() {
  local sha="$1" tag="$2"
  tag_check "$root" "$tag" "$sha" "nothing moved" || exit 1
  if git -C "$root" rev-parse -q --verify "refs/tags/$tag" >/dev/null; then
    FLOW_TAGOBJ="$(git -C "$root" rev-parse "refs/tags/$tag")"
  else
    FLOW_TAGOBJ="$(tag_object "$root" "$tag" "$sha")" || die 1 "the tag object of $tag could not be made; nothing moved"
  fi
  FLOW_TAG_SPEC="$FLOW_TAGOBJ:refs/tags/$tag"
  [ -z "$TAG_REMOTE" ] || FLOW_TAG_SPEC=-
}

# Makes the root's local tag <tag> once the remote holds it (FLOW_TAGOBJ of flow_tag_set).
flow_local_tag() {
  local tag="$1"
  [ -n "$tag" ] || return 0
  git -C "$root" rev-parse -q --verify "refs/tags/$tag" >/dev/null && return 0
  git -C "$root" update-ref "refs/tags/$tag" "$FLOW_TAGOBJ" "" ||
    echo "attention: $tag is on the remote, but the local tag could not be made: git fetch --tags origin"
}

# Pushes <specs> (sha:refs/heads/<branch>) and the annotated tag <tag> on <sha> from the root in one atomic push, the
# tag checked first; then the root's local branches and tag follow. Dies with nothing moved when the remote refuses.
flow_publish() {
  local sha="$1" tag="$2" rc=0 spec
  shift 2
  if [ -n "$tag" ]; then
    flow_tag_set "$sha" "$tag"
    [ "$FLOW_TAG_SPEC" = - ] || set -- "$@" "$FLOW_TAG_SPEC"
  fi
  push_refs "$root" "$@" || rc=$?
  case "$rc" in
    0) ;;
    1) die 1 "the remote refused the push of ${*##*:} (a protected branch, or one that moved): nothing moved and nothing is tagged; tell the owner" ;;
    *) die 1 "the remote refused a ref (above) after the ones said pushed moved; tell the owner, then run this again: it goes on from there" ;;
  esac
  for spec in "$@"; do
    case "$spec" in *:refs/heads/*) flow_local_destination "$root" "${spec##*:refs/heads/}" "$sha" || true ;; esac
  done
  flow_local_tag "$tag"
}

# Publishes <sha> to qa or main (<dest>) with the tag <tag> (none: "") and the other <specs> from the root, through the
# product's push or pull request (workspace/scripts/lib/flow-pr.sh): a protected <dest> gets the pull request of <sha>
# from <branch> (gh, or AIWP_GH), nothing tagged, and this dies saying so; the same command after its merge goes on
# (flow_pr_merged_tip). Then the root's local branches and tag follow what the remote holds.
flow_publish_or_pr() {
  local sha="$1" tag="$2" dest="$3" branch="$4" title="$5" spec=- rc=0 name
  shift 5
  if [ -n "$tag" ]; then
    flow_tag_set "$sha" "$tag"
    spec="$FLOW_TAG_SPEC"
  fi
  flow_push_or_pr "$root" "$dest" "$sha" "$spec" "$branch" "$title" \
    "$title (${sha:0:12}), judged by the checks of the maintenance, opened because the remote refused the direct push of $dest. Nothing is tagged before its merge, on this tree." "$@" || rc=$?
  case "$rc" in
    0) ;;
    3)
      echo "pull request: $FLOW_PR_URL"
      die 1 "the remote refused the push of $dest (a protected $dest): pull request $FLOW_PR_URL opened from $branch; nothing is tagged. Once the owner merges it, the same command goes on from there"
      ;;
    5) die 1 "the pull request of ${sha:0:12} ($branch -> $dest) waits for its merge (above): once the owner merges it, the same command goes on" ;;
    1) die 1 "the remote refused $dest and the branch of its pull request (above): nothing moved and nothing is tagged; tell the owner" ;;
    2) die 1 "the remote refused $dest; $branch is pushed, but its pull request could not be opened: open it on the git server ($branch -> $dest); nothing is tagged" ;;
    *) die 1 "the remote refused the tag $tag after $dest moved to ${sha:0:12}: tell the owner, then run this again" ;;
  esac
  flow_local_destination "$root" "$dest" "$sha" || true
  for spec in "$@"; do
    case "$spec" in *:refs/heads/*) ;; *) continue ;; esac
    name="${spec##*:refs/heads/}"
    [ "$(flow_permanent_sha "$root" "$name" 2>/dev/null)" != "$sha" ] || flow_local_destination "$root" "$name" "$sha" || true
  done
  flow_local_tag "$tag"
}

# Prints the tip of <dest> on the remote that holds the pull request of <sha> from <branch>, once it is merged;
# nothing when none was opened for <sha> (the log). Dies while it waits for its merge, and when <dest> moved without
# its tree.
flow_pr_merged_tip() {
  local dest="$1" branch="$2" sha="$3" state
  [ "$(flow_pr_sha "$branch")" = "$sha" ] || return 0
  state="$(flow_pr_state "$root" "$dest" "$sha")" || die 1 "the remote cannot be read: $dest is unknown there; nothing moved"
  case "$state" in
    merged\ *) printf '%s\n' "${state#merged }" ;;
    waiting) die 1 "the pull request of ${sha:0:12} ($branch -> $dest) waits for its merge: once the owner merges it, the same command goes on; nothing moved" ;;
    *) die 1 "$dest of the remote moved since the pull request of ${sha:0:12} ($branch) and does not hold its tree: tell the owner; nothing moved" ;;
  esac
}

# Runs the closing check of each <destination> holding <sha> (the product's flow_close_check), with the tag when
# given; returns 1 when one fails.
flow_closing() {
  local sha="$1" tag="$2" dest bad=0 args=() out
  shift 2
  [ -z "$tag" ] || args=(--tag "$tag=$sha")
  for dest in "$@"; do
    out="$(flow_close_check "$root" "$dest" "$sha" ${args[@]+"${args[@]}"})" || bad=1
    printf '%s\n' "$out" | grep '^pending: ' || true
  done
  if [ "$bad" -eq 0 ]; then echo "closing check: passed"; else echo "closing check: failed"; fi
  return "$bad"
}

# Publishes a promotion clone (see usage).
promote_publish() {
  local target="$1" work="$2" judged="$3" clone start tag sha rc now specs=() pr="" merged="" moved
  clone="$(clone_path "$work")"
  [ "$(git -C "$clone" config --get caw.flow)" = "promote-$target" ] ||
    die 1 "tmp/work/$work is no promotion to $target (bash tests/caw-work.sh promote $target --open makes one)"
  flow_require_order promote "$target"
  flow_lock "$root" "$root" "promote-$target" "promote-$target" || exit 1
  start="$(git -C "$clone" config --get caw.start)"
  tag="$(git -C "$clone" config --get caw.tag)"
  [ -z "$(git -C "$clone" status --porcelain)" ] ||
    die 1 "the promotion clone has files not committed: commit them in \"chore(release): $tag\" first; nothing moved"
  sha="$(git -C "$clone" rev-parse HEAD)"
  [ "$(git -C "$clone" log -1 --format=%s HEAD)" = "chore(release): $tag" ] ||
    die 1 "HEAD of the promotion clone is not the version commit \"chore(release): $tag\"; nothing moved"
  [ -z "$judged" ] || [ "$(git -C "$clone" rev-parse -q --verify "$judged^{commit}" || true)" = "$sha" ] ||
    die 1 "HEAD of the promotion clone is ${sha:0:12}, not ${judged:0:12}, the commit the checks judged: run them again on HEAD; nothing moved"
  fetch_origin "$clone" || die 1 "could not fetch origin; nothing moved"
  if [ "$target" = qa ]; then
    [ "$(git -C "$clone" rev-parse refs/remotes/origin/developer)" = "$start" ] ||
      die 1 "developer moved since the promotion opened: close it (close $work --discard) and open it again; nothing moved"
    git -C "$clone" merge-base --is-ancestor "$start" "$sha" || die 1 "the version commit is not on developer ${start:0:12}; nothing moved"
    git -C "$clone" merge-base --is-ancestor refs/remotes/origin/qa "$sha" ||
      die 1 "qa is not in the candidate (no fast-forward): its way down is pending; nothing moved"
    specs=("$sha:refs/heads/developer" "$sha:refs/heads/qa")
  else
    rc="$(git -C "$clone" config --get caw.rc)"
    with_timeout 120 git -C "$clone" fetch -q --tags origin 2>/dev/null || die 1 "could not fetch the tags of origin; nothing moved"
    now="$(newest_candidate "$clone")"
    [ "$now" = "$rc" ] || die 1 "the newest candidate of qa is ${now:-none}, not $rc: open the production again; nothing moved"
    [ "$(git -C "$clone" rev-parse "$sha^")" = "$start" ] && [ "$(git -C "$clone" rev-list --count "$start..$sha")" = 1 ] ||
      die 1 "the production is $rc plus its one version commit, nothing else; nothing moved"
    # A protected main: the pull request of the version commit (promote-main/<tag>); merged since, main is tagged on
    # the tip that holds its tree.
    pr="$(flow_pr_branch promote-main "$tag")"
    merged="$(flow_pr_merged_tip main "$pr" "$sha")" || exit 1
    [ -n "$merged" ] || git -C "$clone" merge-base --is-ancestor refs/remotes/origin/main "$sha" ||
      die 1 "main is not in the candidate (no fast-forward); tell the owner; nothing moved"
    [ -n "$merged" ] || [ "$(git -C "$clone" rev-parse refs/remotes/origin/qa)" != "$start" ] || specs+=("$sha:refs/heads/qa")
  fi
  flow_scan "$clone" "$sha"
  flow_take_to_root "$clone" "$sha"
  if [ "$target" = qa ]; then
    flow_publish "$sha" "$tag" "${specs[@]}"
    moved="${specs[*]##*refs/heads/}"
  else
    flow_publish_or_pr "${merged:-$sha}" "$tag" main "$pr" "Release $tag" ${specs[@]+"${specs[@]}"}
    sha="${merged:-$sha}"
    moved="main"
    [ "$(flow_permanent_sha "$root" qa)" != "$sha" ] || moved+=" qa"
    flow_pr_leave "$root" "$pr" main
  fi
  flow_log promoted "done" "tag=$tag sha=$sha" || true
  echo "promotion done: $tag at ${sha:0:12} ($moved)"
  rc=0
  if [ "$target" = qa ]; then
    flow_closing "$sha" "$tag" developer qa || rc=$?
    flow_order_note promoted "$tag"
  else
    flow_closing "$sha" "$tag" main || rc=$?
    echo "next: the cycle close, qa and developer take $tag: bash tests/caw-work.sh down $work"
  fi
  return "$rc"
}

# bugfix <work> --version: the version files of the fix prepared in its clone; bugfix <work> <tag>: its publication.
cmd_bugfix() {
  case "${1:-}" in --help | -h) usage; return 0 ;; esac
  [ $# -eq 2 ] || die 2 "usage: bugfix <work> --version | bugfix <work> <tag>"
  flow_libs
  local clone branch kind dest
  clone="$(clone_path "$1")"
  branch="$(clone_branch "$clone")"
  kind="$(flow type "$branch" 2>/dev/null)" || kind=""
  case "$kind" in
    fix-qa | fix-main) dest="${kind#fix-}" ;;
    *) die 1 "$branch is no fix of qa or main (fix-qa/<slug>, fix-main/<slug>): /caw-merge takes it" ;;
  esac
  if [ "$2" = --version ]; then bugfix_version "$clone" "$dest"; else bugfix_publish "$1" "$clone" "$branch" "$dest" "$2"; fi
}

# Prepares the version of a fix (see usage): qa, the next candidate of its cycle; main, the patch of its last version.
bugfix_version() {
  local clone="$1" dest="$2" next tag label last version today
  today="$(date +%Y-%m-%d)"
  with_timeout 120 git -C "$clone" fetch -q --tags origin 2>/dev/null || die 1 "could not fetch the tags of origin"
  if [ "$dest" = qa ]; then
    next="$(flow_version next --repo "$clone" --changelog "$clone/workspace/CHANGELOG.md" 2>&1)" ||
      die 1 "no version for the fix: ${next%%$'\n'*} (its entry goes under ## [Unreleased], ### Fixed)"
    tag="$(printf '%s\n' "$next" | awk '$1 == "candidate" { print $2; exit }')"
    label="${tag#v}"
    flow_rewrite "$clone" workspace/CHANGELOG.md to-rc --label "$label" --date "$today" || die 1 "workspace/CHANGELOG.md could not take $label"
    flow_rewrite "$clone" CHANGELOG.md to-rc --label "$label" --date "$today" ||
      echo "attention: the root CHANGELOG.md did not take $label (above): write its section by hand"
  else
    last="$(newest_final "$clone" main)"
    [ -n "$last" ] || die 1 "main holds no final version: nothing to fix there"
    version="${last#v}"
    version="${version%.*}.$((${version##*.} + 1))"
    tag="v$version"
    ! git -C "$clone" rev-parse -q --verify "refs/tags/$tag" >/dev/null || die 1 "$tag exists already: tell the owner"
    local file
    for file in workspace/CHANGELOG.md CHANGELOG.md; do
      if ! flow_rewrite "$clone" "$file" to-rc --label "$version-rc.1" --date "$today" ||
        ! flow_rewrite "$clone" "$file" to-final --version "$version" --date "$today"; then
        [ "$file" = CHANGELOG.md ] || die 1 "workspace/CHANGELOG.md could not take $version (its entry goes under ## [Unreleased], ### Fixed)"
        echo "attention: the root CHANGELOG.md did not take $version (above): write its section by hand"
      fi
    done
    printf '%s\n' "$version" >"$clone/workspace/VERSION"
  fi
  echo "version: $tag"
  echo "next: the version commit \"chore(release): $tag\" in the clone (the hooks push it), then bash tests/caw-work.sh bugfix <work> $tag"
}

# Publishes a fix of qa or main (see usage).
bugfix_publish() {
  local work="$1" clone="$2" branch="$3" dest="$4" tag="$5" sha url rc=0 pr merged
  case "$dest:$tag" in
    qa:v[0-9]*.[0-9]*.[0-9]*-rc.[0-9]* | main:v[0-9]*.[0-9]*.[0-9]*) ;;
    *) die 2 "a fix of $dest publishes $([ "$dest" = qa ] && echo 'a candidate vX.Y.Z-rc.N' || echo 'a final vX.Y.Z'), not $tag" ;;
  esac
  [ "$dest" = qa ] || [[ "$tag" != *-rc* ]] || die 2 "a fix of main publishes a final vX.Y.Z, not $tag"
  flow_require_order bugfix "$dest"
  flow_lock "$root" "$root" "bugfix-$dest" "$branch" || exit 1
  [ -z "$(git -C "$clone" status --porcelain)" ] || die 1 "the fix clone has files not committed; nothing moved"
  sha="$(git -C "$clone" rev-parse HEAD)"
  [ "$(git -C "$clone" log -1 --format=%s HEAD)" = "chore(release): $tag" ] ||
    die 1 "HEAD of the fix is not its version commit \"chore(release): $tag\" (bugfix $work --version); nothing moved"
  fetch_origin "$clone" || die 1 "could not fetch origin; nothing moved"
  [ "$(git -C "$clone" rev-parse -q --verify "refs/remotes/origin/$branch" || true)" = "$sha" ] ||
    die 1 "the fix is not pushed as it is here: bash tests/caw-work.sh push $work, then this again; nothing moved"
  # A protected destination: the pull request of the version commit (bugfix-<qa|main>/<tag>); merged since, the
  # destination is tagged on the tip that holds its tree.
  pr="$(flow_pr_branch "bugfix-$dest" "$tag")"
  merged="$(flow_pr_merged_tip "$dest" "$pr" "$sha")" || exit 1
  if [ -z "$merged" ]; then
    flow_require_own_commits "$root" "$clone" "$branch" "$dest" || exit 1
    git -C "$clone" merge-base --is-ancestor "refs/remotes/origin/$dest" "$sha" ||
      die 1 "$dest moved since the fix started: merge origin/$dest into the clone, then the suite and this again; nothing moved"
  fi
  flow_scan "$clone" "$sha"
  flow_take_to_root "$clone" "$sha"
  flow_publish_or_pr "${merged:-$sha}" "$tag" "$dest" "$pr" "Fix $tag"
  sha="${merged:-$sha}"
  flow_log published "done" "tag=$tag sha=$sha" || true
  url="$(git -C "$clone" remote get-url origin)"
  delete_remote_branch "$url" "$branch"
  flow_pr_leave "$root" "$pr" "$dest"
  echo "published: $dest at ${sha:0:12}, tagged $tag"
  flow_closing "$sha" "$tag" "$dest" || rc=$?
  echo "next: the way down: bash tests/caw-work.sh down $work"
  return "$rc"
}

# down <work>: the next step of the way down of a fix (or of the cycle close of a production), main -> qa ->
# developer, until none is pending: a lower branch inside the upper one fast-forwards; any other gets a way-down clone
# (tmp/work/<work>-to-<lower>/, on fix-<upper>-<sha>/<slug>) with the upper commit merged, which the session adapts,
# proves and then publishes by the same command.
cmd_down() {
  case "${1:-}" in --help | -h) usage; return 0 ;; esac
  [ $# -eq 1 ] || die 2 "usage: down <work>"
  [[ "$1" =~ $work_re ]] || die 2 "usage: down <work>"
  flow_libs
  local work="$1" origin kind="" pairs upper lower up low rc
  origin="$work_root/$work/$clone_dir"
  [ -e "$origin/.git" ] || die 1 "not found: tmp/work/$work/$clone_dir (the fix or the production the way down comes from)"
  kind="$(git -C "$origin" config --get caw.flow || flow type "$(clone_branch "$origin")" 2>/dev/null || true)"
  case "$kind" in
    promote-main) flow_require_order promote main ;;
    fix-qa | fix-main) flow_require_order bugfix any ;;
    *) die 1 "tmp/work/$work is no fix of qa or main nor a production: nothing goes down from it" ;;
  esac
  flow_lock "$root" "$root" down "down-$work" || exit 1
  while :; do
    fetch_root || die 1 "could not fetch origin at the root"
    down_leave_merged "$work"
    pairs="$(way_down_pending "$root")" || die 1 "the remote cannot be read: whether a way down is pending is unknown"
    if [ -z "$pairs" ]; then
      flow_close_check "$root" developer "$(git -C "$root" rev-parse refs/remotes/origin/developer)" --down || return 1
      if [ "$kind" = promote-main ]; then flow_order_note promoted cycle-closed; echo "cycle closed"; else flow_order_note fixed "$work"; echo "fix done"; fi
      return 0
    fi
    if printf '%s\n' "$pairs" | grep -q '^main '; then read -r upper lower < <(printf '%s\n' "$pairs" | grep '^main '); else read -r upper lower <<<"$pairs"; fi
    up="$(git -C "$root" rev-parse "refs/remotes/origin/$upper")"
    low="$(git -C "$root" rev-parse "refs/remotes/origin/$lower")"
    if git -C "$root" merge-base --is-ancestor "$low" "$up"; then
      down_publish "$up" "$lower" "fix-$upper-${up:0:12}/$(down_slug "$origin" "$kind")"
      flow_log down "done" "upper=$upper lower=$lower sha=$up" || true
      echo "way down: $lower fast-forwarded to $upper (${up:0:12})"
      continue
    fi
    rc=0
    down_step "$work" "$origin" "$kind" "$upper" "$lower" "$up" || rc=$?
    case "$rc" in
      0) ;;
      10) return 0 ;;
      *) return 1 ;;
    esac
  done
}

# The slug of the way-down branches of a work: the fix's own, or close-<version> for the cycle close of a production.
down_slug() {
  local origin="$1" kind="$2" slug
  if [ "$kind" = promote-main ]; then
    slug="close-$(git -C "$origin" config --get caw.tag | tr '.' '-')"
    printf '%s\n' "${slug//v/}"
  else
    slug="$(clone_branch "$origin")"
    printf '%s\n' "${slug#*/}"
  fi
}

# Moves <lower> of the remote to <sha> from the root (a step of the way down, or of the cycle close): a protected qa
# gets the pull request of <sha> from bugfix-qa/<the step's branch, its / written -> instead (flow_publish_or_pr);
# developer as before.
down_publish() {
  local sha="$1" lower="$2" step="$3"
  if [ "$lower" = developer ]; then
    flow_publish "$sha" "" "$sha:refs/heads/$lower"
  else
    flow_publish_or_pr "$sha" "" "$lower" "$(flow_pr_branch "bugfix-$lower" "$step")" "Way down: $step into $lower"
  fi
}

# What a step taken in by a pull request leaves on the remote once its merge is there: the branch of each pull request
# merged (the product's flow_pr_leave_all, its sha in the log first) and the way-down branch of a clone of the work
# whose commit the branch below now holds.
down_leave_merged() {
  local work="$1" lower dclone dbranch
  flow_pr_leave_all "$root"
  for lower in qa developer; do
    dclone="$work_root/$work-to-$lower/$clone_dir"
    [ -e "$dclone/.git" ] || continue
    dbranch="$(clone_branch "$dclone")" || continue
    git -C "$root" rev-parse -q --verify "refs/remotes/origin/$lower" >/dev/null || continue
    git -C "$root" merge-base --is-ancestor "$(git -C "$dclone" rev-parse HEAD)" "refs/remotes/origin/$lower" 2>/dev/null || continue
    with_timeout 60 git -C "$root" ls-remote --exit-code origin "refs/heads/$dbranch" >/dev/null 2>&1 || continue
    delete_remote_branch "$(git -C "$dclone" remote get-url origin)" "$dbranch"
  done
}

# One step of the way down that needs a merge: opens its clone with the upper commit merged (exit 1 with the
# conflicts, else 0 with what to prove), or publishes the clone the session adapted and proved; returns 0 when it
# moved the lower branch (cmd_down goes on), 10 when the session proves the merge first, 11 on a conflict to adapt.
down_step() {
  local work="$1" origin="$2" kind="$3" upper="$4" lower="$5" up="$6" dwork dclone dbranch slug line base start sha conflicts url
  dwork="$work-to-$lower"
  dclone="$work_root/$dwork/$clone_dir"
  if [ -e "$dclone/.git" ]; then
    dbranch="$(clone_branch "$dclone")" || die 1 "tmp/work/$dwork/$clone_dir is not a clone made by this script"
    [ -z "$(git -C "$dclone" status --porcelain)" ] || die 1 "tmp/work/$dwork has files not committed (a conflict not committed?); nothing moved"
    sha="$(git -C "$dclone" rev-parse HEAD)"
    fetch_origin "$dclone" || die 1 "could not fetch origin; nothing moved"
    [ "$(git -C "$dclone" rev-parse -q --verify "refs/remotes/origin/$dbranch" || true)" = "$sha" ] ||
      die 1 "the way down is not pushed as it is here: bash tests/caw-work.sh push $dwork, then this again; nothing moved"
    git -C "$dclone" merge-base --is-ancestor "$up" "$sha" ||
      die 1 "tmp/work/$dwork does not hold $upper at ${up:0:12} ($upper moved since it opened): close it (close $dwork --discard) and run this again; nothing moved"
    flow_require_own_commits "$root" "$dclone" "$dbranch" "$lower" || exit 1
    git -C "$dclone" merge-base --is-ancestor "refs/remotes/origin/$lower" "$sha" ||
      die 1 "$lower moved since the way down opened: merge origin/$lower into tmp/work/$dwork, prove it, then this again; nothing moved"
    flow_scan "$dclone" "$sha"
    flow_take_to_root "$dclone" "$sha"
    down_publish "$sha" "$lower" "$dbranch"
    flow_log down "done" "upper=$upper lower=$lower sha=$sha" || true
    url="$(git -C "$dclone" remote get-url origin)"
    delete_remote_branch "$url" "$dbranch"
    echo "way down: $lower at ${sha:0:12} (merged $upper ${up:0:12}); close it once it is done: bash tests/caw-work.sh close $dwork"
    return 0
  fi
  slug="$(down_slug "$origin" "$kind")"
  dbranch="fix-$upper-${up:0:12}/$slug"
  line="$(flow check-create --by flow "$dbranch" 2>&1)" || die 1 "refused: ${line#refused: }"
  flow_clone "$dwork"
  line="$(flow start --repo "$dclone" "$dbranch" 2>&1)" || flow_abandon "$dclone" "refused: ${line#refused: }"
  read -r base start _ <<<"$line"
  git -C "$dclone" switch -q --no-track -c "$dbranch" "$start"
  git -C "$dclone" for-each-ref --format='%(refname:short)' refs/heads | while IFS= read -r line; do
    [ "$line" = "$dbranch" ] || git -C "$dclone" branch -q -D "$line"
  done
  git -C "$dclone" config caw.branch "$dbranch"
  git -C "$dclone" config caw.base "$base"
  write_hooks "$dclone"
  copy_language "$dclone"
  echo "path: tmp/work/$dwork/$clone_dir ($dbranch, from $lower at ${start:0:12})"
  if git -C "$dclone" merge -q --no-ff --no-edit -m "Merge $upper ${up:0:12} into $lower: the way down" "$up" >/dev/null 2>&1; then
    echo "merged: $upper ${up:0:12} into $dbranch, pushed by the clone's hooks"
    echo "next: prove it (bash tests/caw-work.sh run $dwork -- bash tests/check.sh --base origin/$lower --i18n-pending), then bash tests/caw-work.sh down $work publishes it"
    return 10
  fi
  conflicts="$(git -C "$dclone" diff --name-only --diff-filter=U | tr '\n' ' ')"
  echo "conflict: ${conflicts% }"
  echo "next: adapt each file in tmp/work/$dwork/$clone_dir keeping the fix and the newer work of $lower (the development version never goes back), git add, git commit; prove it; then bash tests/caw-work.sh down $work"
  return 11
}
