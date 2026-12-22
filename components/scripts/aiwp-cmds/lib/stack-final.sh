# shellcheck shell=bash disable=SC2154  # the options of aiwp-stack.sh and the facts of the profile: its globals
# stack-final.sh: the final stack of a repository, for aiwp-stack.sh: deploy from its developer or from a fresh checkout
# of main, and rollback. Never down -v, never a volume removed. Sourced after side-common.sh, stack-network.sh,
# stack-copies.sh and stack-images.sh.

# final_folder <repo>: the compose folder of the final stack, or the exit.
final_folder() {
  is_clone_arg "$1" && die 1 "refused: $1 is a clone: its copy has no rollback tags and is not a final stack (publish it again with up)"
  facts final "$1"
}

# compose_project <folder> <compose options>: the name of the compose project; fails when compose does.
compose_project() {
  local folder="$1"
  shift
  (cd "$folder" && docker compose "$@" config --format json) |
    python3 -I -c 'import json, sys; print(json.load(sys.stdin).get("name", ""))'
}

# compose_down <folder> <compose options>: the stack down, never -v: its volumes stay.
compose_down() {
  local folder="$1"
  shift
  (cd "$folder" && docker compose "$@" down)
}

# require_unbound <folder>: refused while a container binds a path inside a folder about to be deleted.
require_unbound() {
  local out rc=0
  [ -e "$1" ] || return 0
  out="$(agent_copy bound-under "$1" 2>/dev/null)" || rc=$?
  case "$rc" in
    1) return 0 ;;
    0) die 1 "refused: a container binds ${1#"$root"/}, which is never deleted while in use; nothing deployed: $out" ;;
    *) die 1 "Docker not reachable: ${1#"$root"/} is kept; nothing deployed" ;;
  esac
}

# drop_checkout <folder>: a checkout of main and the override of its binds beside it, deleted.
drop_checkout() {
  rm -rf "${1:?}" "${1:?}.binds.compose.yaml"
}

# copy_env_files <repository> <checkout>: its local env files (git-ignored, never in a checkout) at the same paths;
# those of a repository inside it belong to that one and stay.
copy_env_files() {
  local src="$1" checkout="$2" file rel nested=() inner entry
  while IFS= read -r entry; do [ -z "$entry" ] || nested+=("$entry"); done < <(projects_find_repos "$src")
  while IFS= read -r -d '' file; do
    inner=0
    for entry in ${nested[@]+"${nested[@]}"}; do
      case "$file" in "$entry"/*) inner=1 ;; esac
    done
    rel="${file#"$src"/}"
    [ "$inner" -eq 0 ] && [ ! -e "$checkout/$rel" ] || continue
    mkdir -p "$(dirname "$checkout/$rel")"
    cp -p "$file" "$checkout/$rel"
    echo "copied: $rel"
  done < <(find "$src" \( -name .git -o -name node_modules -o -name .terraform \) -prune -o -type f \
    \( -name .env -o -name local.settings.json \) -print0 2>/dev/null)
}

# require_developer <repo> <folder>: the checkout is on developer, with no change.
require_developer() {
  local current changes
  current="$(git -C "$2" symbolic-ref -q --short HEAD || echo detached)"
  [ "$current" = developer ] || die 1 "$base_label/$1 is on $current, not developer: the final stack deploys developer as it is checked out"
  changes="$(projects_changes "$2")" || die 1 "git status failed in $base_label/$1"
  [ -z "$changes" ] || die 1 "$base_label/$1 has changes in its checkout: nothing deployed"
}

# checkout_main <repo> <repository> <folder>: a fresh checkout of main there: the remote's, else the local one.
checkout_main() {
  local repo="$1" src="$2" folder="$3" url start=""
  mkdir -p "$(dirname "$folder")"
  git clone -q --local --no-checkout "$src" "$folder" || die 1 "could not make the checkout of main"
  url="$(git -C "$src" remote get-url "$remote" 2>/dev/null || true)"
  if [ -n "$url" ] && with_timeout 120 git -C "$folder" fetch -q "$url" main 2>/dev/null; then
    start="$(git -C "$folder" rev-parse FETCH_HEAD)"
  else
    [ -z "$url" ] || echo "attention: could not fetch main from the remote of $repo; deploying the local main"
    start="$(git -C "$src" rev-parse -q --verify refs/heads/main || true)"
  fi
  [ -n "$start" ] || { drop_checkout "$folder"; die 1 "$repo has no main to deploy"; }
  git -C "$folder" checkout -q --detach "$start"
  copy_env_files "$src" "$folder"
}

# deploy: the final stack updated, the images it replaces tagged for rollback first.
cmd_deploy() {
  [ $# -ge 1 ] || die 2 "usage: deploy <repo> [developer|main] [-- <docker compose options>...]"
  local repo="$1" branch=developer src name folder project binds line options=() args sha stamp rc=0 blocked=0
  shift
  case "${1:-}" in developer | main) branch="$1"; shift ;; esac
  [ "${1:-}" != "--" ] || shift
  src="$(final_folder "$repo")"
  [ -r "$projects_lib" ] || die 1 "${projects_lib#"$root"/} not found"
  # shellcheck source=/dev/null
  . "$projects_lib"
  command -v docker >/dev/null 2>&1 || die 1 "docker not found"
  network_guard deploy
  project="$(compose_project "$src" "$@")" || die 1 "docker compose config failed in $base_label/$repo"
  [ -n "$project" ] || die 1 "no compose project in $base_label/$repo"
  [[ "$project" != agent_* ]] || die 1 "refused: $project is a task's copy group, not a final stack"
  if [ "$branch" = developer ]; then
    require_developer "$repo" "$src"
    folder="$src"
    options=("$@")
  else
    name="$(facts final-name "$repo")"
    folder="${deploys_folder:?}/${name:?}-main"
    require_unbound "$folder"
    drop_checkout "$folder"
    checkout_main "$repo" "$src" "$folder"
    # Every bind of the checkout is mounted from the repository itself (an override outside the checkout): the data of
    # the stack stays where developer keeps it, and the checkout can go. Tracked files that differ there are refused.
    binds="$(agent_copy deploy-binds "$project" "$folder" "$src" "$folder.binds.compose.yaml" "$root" -- "$@")" ||
      { drop_checkout "$folder"; die 1 "nothing deployed (above)"; }
    while IFS= read -r line; do [ -z "$line" ] || options+=("$line"); done <<<"$binds"
  fi
  sha="$(git -C "$folder" rev-parse --short HEAD 2>/dev/null || echo nogit)"
  stamp="$(date +%Y%m%d-%H%M%S)"
  args=(-p "$project" ${options[@]+"${options[@]}"})
  echo "deploy: $project from $base_label/$repo $branch at $sha"
  tag_rollback "$folder" "$stamp" "${args[@]}"
  (cd "$folder" && docker compose "${args[@]}" up -d --build) || rc=$?
  network_recheck deploy "$project" compose_down "$folder" "${args[@]}" || blocked=3
  [ "$rc" -ne 0 ] || [ "$blocked" -ne 0 ] || tag_published "$folder" "$stamp" "$sha" "${args[@]}"
  if [ "$branch" = main ]; then
    if agent_copy bound-under "$folder" >/dev/null 2>&1; then
      echo "kept: ${folder#"$root"/} (a container binds a path inside it)"
    else
      drop_checkout "$folder"
    fi
  fi
  [ "$blocked" -eq 0 ] || exit 3
  [ "$rc" -eq 0 ] || die 1 "docker compose up failed (exit $rc); the images before it are <name>:rollback-latest: $command_name rollback $repo"
  echo "deployed: $project from $base_label/$repo $branch at $sha (rollback: $command_name rollback $repo)"
}

# rollback: each image of the final stack back to its rollback-latest tag, then up with no build.
cmd_rollback() {
  [ $# -ge 1 ] || die 2 "usage: rollback <repo> [-- <docker compose options>...]"
  local folder ref name moved=0 project rc=0
  folder="$(final_folder "$1")"
  shift
  [ "${1:-}" != "--" ] || shift
  command -v docker >/dev/null 2>&1 || die 1 "docker not found"
  network_guard rollback
  while IFS= read -r ref; do
    [ -n "$ref" ] || continue
    name="$(image_name "$ref")"
    if docker image inspect "$name:rollback-latest" >/dev/null 2>&1; then
      docker tag "$name:rollback-latest" "$ref"
      echo "rolled back: $ref <- $name:rollback-latest"
      moved=1
    fi
  done < <(cd "$folder" && docker compose "$@" config --images)
  [ "$moved" -eq 1 ] || die 1 "no rollback-latest tag for the images of this stack"
  (cd "$folder" && docker compose "$@" up -d --no-build) || rc=$?
  project="$(compose_project "$folder" "$@" 2>/dev/null)" || project=""
  if [ -n "$project" ]; then
    network_recheck rollback "$project" compose_down "$folder" "$@" || exit 3
  fi
  return "$rc"
}
