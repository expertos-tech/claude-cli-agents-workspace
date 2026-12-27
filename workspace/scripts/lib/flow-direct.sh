# shellcheck shell=bash disable=SC2154  # root, SCRATCH, LOCKS, LOG_NAME, REPORT: globals of scripts/aiwp-flow.sh
# The promotion of a repository of the kind custom of the git flow (scripts/git-flow.json "kinds": custom/ itself, the
# type repositories custom/pocs and custom/tools, and a legacy item repository custom/<type>/<name> of its own):
# /promote main <target>, from the tip of developer straight to main, with no qa, no candidate and no suite of a
# project. A type repository releases in one version commit every item changed since its last tag, each with its tag
# <item>/vX.Y.Z, all of them in its one atomic push. Sourced by scripts/aiwp-flow.sh, whose helpers
# and state it uses ($root, SCRATCH, LOCKS, LOG_NAME, REPORT, die, flow_py, fetch_repo, cleanup, require_promote_order,
# record_promoted, tree_with, push_refs, promote_requests; logged_sha of scripts/lib/flow-production.sh); the decisions
# come from
# scripts/flow-direct.py, the tags from scripts/lib/flow-tag.sh, the lock and log from scripts/lib/flow-lock.sh, the
# closing check from scripts/lib/flow-close.sh. Its log is .work/merges/<repo>/promote-main.log, like a production's.
# A promotion of custom/ makes the read-only copy of its main again (scripts/custom-repos.sh main-copy). After the
# publication the requests of custom/ alone whose code reached main move dev -> main (promote_requests main).
#
# A version commit made and not pushed yet is logged ("version done tag=<tag> base=<developer> main=<main> sha=<it>";
# a type repository: tag=<tag>,<tag>...) and taken again by a run that resumes, so no version is made twice.

# Succeeds when every argument that is no option names a repository of the kind custom (git-flow.py kind); fails when
# none does; dies (exit 2) when they mix the two kinds: a project of projects/ and a repository of custom/ are promoted
# by separate calls, each under its own /promote main.
direct_targets() {
  local arg skip=0 custom=0 project=0
  for arg in "$@"; do
    if [ "$skip" = 1 ]; then
      skip=0
      continue
    fi
    case "$arg" in
      --test | --lock | --rc | --untested | --major) skip=1 ;;
      -*) ;;
      *) if [ "$(flow_cli kind "$arg")" = custom ]; then custom=1; else project=1; fi ;;
    esac
  done
  if [ "$custom" = 1 ] && [ "$project" = 1 ]; then
    die 2 "promote main takes the projects of projects/ or the repositories of custom/ (custom, custom/pocs, custom/tools, an item of them), never both in one call: promote each kind by its own call, each under its own /promote main"
  fi
  [ "$custom" = 1 ]
}

# The version commit of a target on the tip of developer, without touching its checkout: the CHANGELOG.md of
# flow-direct.py changelog, put in that commit's tree; of a type repository (label <item>=<X.Y.Z>,...), the
# <item>/CHANGELOG.md of each released item (changelog --item), its subject naming every tag. One logged by a run that
# stopped is taken again. Prints its sha.
direct_commit() {
  local src="$1" path="$2" tag="$3" label="$4" sha="$5" main="$6" dir tree commit pair files=()
  commit="$(logged_sha version "tag=$tag" "base=$sha" "main=$main")"
  if [ -n "$commit" ] && git -C "$src" cat-file -e "$commit^{commit}" 2>/dev/null; then
    echo "version: $path: ${tag//,/ }, commit ${commit:0:12} made before this run (its log)" >&2
    printf '%s\n' "$commit"
    return 0
  fi
  dir="$SCRATCH/version"
  rm -rf "$dir"
  mkdir -p "$dir"
  if direct_is_type "$path"; then
    for pair in ${label//,/ }; do
      mkdir -p "$dir/${pair%%=*}"
      flow_py flow-direct.py changelog --repo "$src" --rev "$sha" --item "${pair%%=*}" --version "${pair#*=}" \
        --date "$DATE" >"$dir/${pair%%=*}/CHANGELOG.md" || return 1
      files+=("${pair%%=*}/CHANGELOG.md")
    done
  else
    flow_py flow-direct.py changelog --repo "$src" --rev "$sha" --version "$label" --date "$DATE" >"$dir/CHANGELOG.md" || return 1
    files=(CHANGELOG.md)
  fi
  tree="$(tree_with "$src" "$sha" "$dir" "${files[@]}")" || return 1
  commit="$(git -C "$src" commit-tree "$tree" -p "$sha" -m "chore(release): ${tag//,/ }" -m "[#automatic-agent-commit]")" || return 1
  flow_log version "done" "tag=$tag base=$sha main=$main sha=$commit" || true
  echo "version: $path: ${tag//,/ }, commit ${commit:0:12} on developer ${sha:0:12}" >&2
  printf '%s\n' "$commit"
}

# Succeeds when the target is a type repository (custom/pocs, custom/tools).
direct_is_type() {
  case "$1" in custom/pocs | custom/tools) return 0 ;; *) return 1 ;; esac
}

# Moves the refs of one target for its action (promote: main, developer and the tags; push: main and the tags; tag: the
# tags; done: nothing of the remote): the remote's in one atomic push, all or none (a remote with no atomic push: one at
# a time, push_refs), then the local ones. No remote: the local refs only. <tags> and <labels> are the fields of the
# plan: one tag and its X.Y.Z, or, for a type repository, the tags and the <item>=<X.Y.Z> of each, comma separated in
# the same order; the tag of an item has the message "<item> <X.Y.Z>".
direct_publish() {
  local src="$1" path="$2" action="$3" tags="$4" labels="$5" sha="$6" tag tagobj specs=() objs=() names=() rc=0 i=0 \
    message pair
  local -a tag_list=() label_list=()
  IFS=',' read -r -a tag_list <<<"$tags"
  IFS=',' read -r -a label_list <<<"$labels"
  for tag in "${tag_list[@]}"; do
    tag_check "$src" "$tag" "$sha" "nothing moved" || exit 1
    message="$tag"
    if direct_is_type "$path"; then
      pair="${label_list[i]:-}"
      message="${pair%%=*} ${pair#*=}"
    fi
    if git -C "$src" rev-parse -q --verify "refs/tags/$tag" >/dev/null; then
      tagobj="$(git -C "$src" rev-parse "refs/tags/$tag")"
    else
      tagobj="$(tag_object "$src" "$tag" "$sha" "$message")" || die 1 "the tag object of $tag could not be made in $path; nothing moved"
    fi
    names+=("$tag")
    objs+=("$tagobj")
    [ -n "$TAG_REMOTE" ] || specs+=("$tagobj:refs/tags/$tag")
    i=$((i + 1))
  done
  case "$action" in
    # developer first: stopped halfway on a remote with no atomic push, it is the push action of the next run.
    promote) specs=("$sha:refs/heads/developer" "$sha:refs/heads/main" ${specs[@]+"${specs[@]}"}) ;;
    push) specs=("$sha:refs/heads/main" ${specs[@]+"${specs[@]}"}) ;;
  esac
  if flow_has_remote "$src"; then
    if [ "${#specs[@]}" -gt 0 ]; then
      push_refs "$src" "${specs[@]}" || rc=$?
      case "$rc" in
        0) ;;
        3) die 1 "the remote of $path takes no atomic push, and the push one ref at a time stopped halfway (above: what is on the remote already); tell the human: /promote main again pushes the rest" ;;
        *) die 1 "the remote of $path refused the push of ${specs[*]##*:} (a protected main or developer?): nothing moved and nothing is tagged; tell the human (the promotion goes on from here once the remote takes it: /promote main again)" ;;
      esac
    fi
    flow_local_destination "$src" developer "$sha" || true
    flow_local_destination "$src" main "$sha" || true
  else
    # developer first, as on a remote: a stop between the two is the push action of the next run.
    flow_local_destination "$src" developer "$sha" >&2 || die 1 "developer of $path could not move (above)"
    flow_local_destination "$src" main "$sha" >&2 || die 1 "main of $path could not move (above)"
  fi
  flow_log pushed "done" "tag=$tags sha=$sha" || true
  for i in "${!names[@]}"; do
    git -C "$src" rev-parse -q --verify "refs/tags/${names[i]}" >/dev/null ||
      git -C "$src" update-ref "refs/tags/${names[i]}" "${objs[i]}" "" ||
      echo "attention: ${names[i]} is on the remote, but the local tag of $path could not be made: git -C $path fetch --tags origin"
  done
  flow_log tagged "done" "tag=$tags sha=$sha" || true
  if [ "$action" = "done" ]; then
    echo "already in production: $path: main and developer at ${sha:0:12}, tagged ${tags//,/ }; nothing pushed"
  else
    echo "in production: $path: main and developer at ${sha:0:12}, tagged ${tags//,/ }"
  fi
}

# promote main <target>... [--major <target>]...: the promotion of repositories of custom/ (scripts/aiwp-flow.sh
# --help).
cmd_direct() {
  local targets=() majors=() lines path rows action tag label sha main why src commit entry missing=() i plan_args out t
  local -a built=() close_tags=() chosen=()
  while [ $# -gt 0 ]; do
    case "$1" in
      --major)
        [ $# -ge 2 ] || die 2 "--major needs a target"
        majors+=(--major "$2")
        shift
        ;;
      --test | --lock | --rc | --untested) die 2 "$1: a repository of custom/ is promoted from developer straight to main, with no candidate and no suite of a project: promote main <target> [--major <target>]" ;;
      -*) die 2 "unknown option: $1" ;;
      *) targets+=("$1") ;;
    esac
    shift
  done
  require_promote_order main
  trap cleanup EXIT
  SCRATCH="$(mktemp -d "${TMPDIR:-/tmp}/aiwp-flow.XXXXXX")"
  DATE="$(date -u +%Y-%m-%d)"
  lines="$(flow_py flow-direct.py targets "${targets[@]}")" || exit $?
  # The plan takes the targets as resolved (an item of a type repository is its type, named once above).
  while IFS= read -r path; do [ -z "$path" ] || chosen+=("$path"); done <<<"$lines"
  # 1. The lock of each target, its branches and tags, then the plan.
  while IFS= read -r path; do
    [ -n "$path" ] || continue
    flow_lock "$root" "$(repo_src "$path")" "promote main" "$LOG_NAME" || exit 1
    LOCKS+=("$FLOW_LOCK")
    FLOW_LOCK=""
  done <<<"$lines"
  while IFS= read -r path; do
    [ -n "$path" ] && fetch_repo "$(repo_src "$path")"
  done <<<"$lines"
  plan_args=(plan --tsv --date "$DATE" ${majors[@]+"${majors[@]}"})
  rows="$(flow_py flow-direct.py "${plan_args[@]}" ${chosen[@]+"${chosen[@]}"})" ||
    die 1 "the promotion stops before anything changes (above); settle it and run /promote main again"
  # 2. The version commit of each target to promote, every one before any push.
  local -a made=()
  i=0
  while IFS=$'\t' read -r path action tag label sha main why <&3; do
    i=$((i + 1))
    made[i]="$sha"
    [ "$action" = promote ] || continue
    src="$(repo_src "$path")"
    flow_log_open "$root" "$src" "$LOG_NAME" || die 1 "could not open the log of $path"
    commit="$(direct_commit "$src" "$path" "$tag" "$label" "$sha" "$main")" ||
      die 1 "the version commit of $tag could not be made in $path (above); nothing moved"
    made[i]="$commit"
  done 3<<<"$rows"
  # 3. Main, developer and the tag of each target, in order; then the local refs.
  REPORT=()
  i=0
  while IFS=$'\t' read -r path action tag label sha main why <&3; do
    i=$((i + 1))
    src="$(repo_src "$path")"
    flow_log_open "$root" "$src" "$LOG_NAME" || die 1 "could not open the log of $path"
    case "$action" in
      promote | push | tag | done)
        direct_publish "$src" "$path" "$action" "$tag" "$label" "${made[i]}"
        built+=("$path|$tag|${made[i]}")
        REPORT+=("  $path: ${tag//,/ } at ${made[i]}")
        ;;
      skip) REPORT+=("  $path: left out ($why)") ;;
    esac
  done 3<<<"$rows"
  # The read-only copy of main of custom/ the container stacks start from (.work/custom-main/, scripts/custom-repos.sh
  # main-copy) takes the commit main of custom/ now holds (product-urgent-fixes BR-6, AC-6); a failure leaves the old
  # copy, named, and the promotion stands.
  for entry in ${built[@]+"${built[@]}"}; do
    IFS='|' read -r path tag sha <<<"$entry"
    [ "$path" = custom ] || continue
    bash "$root/scripts/custom-repos.sh" _main-copy "$sha" ||
      echo "attention: the copy of main of custom/ the stacks start from still holds the old main: bash scripts/aiwp-cmds.sh custom-main --refresh"
  done
  # 4. The requests of the index of custom/ whose code is now in main move to main (product-urgent-fixes BR-3): a request
  # of custom/ alone from dev, its repositories having no qa (index.py reached main); one left in qa by a production
  # too. Then the closing check of each target: the commit on main and developer of the remote and of the repository,
  # the tag on the remote on it, the checkout clean.
  promote_requests main
  for entry in ${built[@]+"${built[@]}"}; do
    IFS='|' read -r path tag sha <<<"$entry"
    src="$(repo_src "$path")"
    flow_log_open "$root" "$src" "$LOG_NAME" || true
    close_tags=()
    for t in ${tag//,/ }; do close_tags+=(--tag "$t=$sha"); done
    if out="$(flow_close_check "$src" main "$sha" "${close_tags[@]}" && flow_close_check "$src" developer "$sha")"; then
      flow_log close passed "sha=$sha" || true
    else
      printf '%s\n' "$out" | grep '^pending:' | sed "s|^pending: |pending: $path: |"
      flow_log close failed "sha=$sha" || true
      missing+=("$path")
    fi
  done
  [ "${#missing[@]}" -eq 0 ] || die 1 "the promotion stands, but the closing check found what is pending (above) in ${missing[*]}: settle it, and /promote main again goes on from where it stopped"
  echo "closing check: passed"
  echo "promotion done"
  printf '%s\n' ${REPORT[@]+"${REPORT[@]}"}
  record_promoted main
}

# promote main --plan <target>... | --plan with no target: the plan of repositories of custom/, read only, after a
# fetch; with no target, every one of the kind (a repository with no developer left out, named).
direct_plan() {
  local lines path chosen=()
  lines="$(flow_py flow-direct.py targets "$@")" || exit $?
  while IFS= read -r path; do
    [ -n "$path" ] || continue
    chosen+=("$path")
    fetch_repo "$(repo_src "$path")"
  done <<<"$lines"
  if [ $# -eq 0 ]; then
    [ -n "$lines" ] || return 0
    flow_py flow-direct.py plan --all
  else
    # The targets as resolved: an item of a type repository is its type, named once by targets above.
    flow_py flow-direct.py plan "${chosen[@]}"
  fi
}
