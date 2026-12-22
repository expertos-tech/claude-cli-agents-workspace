#!/usr/bin/env bash
# aiwp-version.sh: the versions of a promotion where the repositories are given (projects/ of a workspace), read from
# the release plan of the workspace's own program, and the version commit of each repository made by plumbing, never
# in a checkout. The program the profile names as caller.publication.version (by "program") for promote.
#
# Usage: aiwp-version.sh <options> repos <target> <project>...
#        aiwp-version.sh <options> listing <target> [<project>...]
#        aiwp-version.sh <options> plan <target> --date <yyyy-mm-dd> [--major <repo>]... <project>...
#        aiwp-version.sh <options> commit <repo path> <base sha> <tag> <label> <yyyy-mm-dd> 0|1 <components|->
# Options, all required, each an absolute path:
#   --root <folder>             the workspace
#   --release-plan <file>       its release plan (flow-promote.py: repos, plan --tsv, changelog)
#   --projects <file>           its listing of the projects (flow-projects.py)
#   --git-flow <file>           its git flow (git-flow.py: kind)
#   --projects-lib <file>       the shell library that finds the repositories of projects/ (projects_repos)
# repos: the repositories of the projects and of what they depend on, in order, one per line, relative to the root; a
# target of another kind than project (a repository of custom/ has no qa): exit 2.
# listing: read only, after a fetch of the branches and tags of each repository: with no project, the projects and what
# each would get; with projects, the release plan of them.
# plan: the release plan as tab-separated columns (path, project, role, action, tag, label, sha, components, why);
# exit 1 when it stops, its reasons on stderr.
# commit: the version commit of the repository on <base sha> (its CHANGELOG.md the release plan writes for <label>,
# <components> the components line or -; 1: a major version), its subject "chore(release): <tag>"; prints its sha.
# Exit: 0 done; 1 refused or failed; 2 a usage error.
# Example: aiwp-version.sh --root /srv/ws --release-plan /srv/ws/scripts/flow-promote.py \
#   --projects /srv/ws/scripts/flow-projects.py --git-flow /srv/ws/scripts/git-flow.py \
#   --projects-lib /srv/ws/scripts/lib/projects.sh plan qa --date 2026-12-22 acme
# shellcheck source-path=SCRIPTDIR
set -euo pipefail

command_folder="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
# shellcheck source=lib/side-common.sh
. "$command_folder/lib/side-common.sh"

root="" release_plan="" projects_program="" git_flow="" projects_lib=""
while [ $# -gt 0 ]; do
  case "$1" in
    --root) option_path "$@"; root="$2"; shift 2 ;;
    --release-plan) option_path "$@"; release_plan="$2"; shift 2 ;;
    --projects) option_path "$@"; projects_program="$2"; shift 2 ;;
    --git-flow) option_path "$@"; git_flow="$2"; shift 2 ;;
    --projects-lib) option_path "$@"; projects_lib="$2"; shift 2 ;;
    --help | -h) side_usage "${BASH_SOURCE[0]}"; exit 0 ;;
    -*) die 2 "unknown option: $1" ;;
    *) break ;;
  esac
done
[ -n "$root" ] && [ -n "$release_plan" ] && [ -n "$projects_program" ] && [ -n "$git_flow" ] && [ -n "$projects_lib" ] ||
  die 2 "--root, --release-plan, --projects, --git-flow and --projects-lib are required (--help)"

# repo_key <repo>: a repository of an option, written projects/<path>.
repo_key() {
  case "$1" in
    projects/*) printf '%s\n' "$1" ;;
    *) printf 'projects/%s\n' "$1" ;;
  esac
}

# no_custom <target> <project>...: a usage error for a target of the kind custom, which has no qa.
no_custom() {
  local target="$1" word
  shift
  [ "$target" = qa ] || return 0
  for word in "$@"; do
    [ "$(python3 -I "$git_flow" kind "$word" 2>/dev/null)" != custom ] ||
      die 2 "a repository of custom/ has no qa: it goes from developer straight to main by the promotion to main (promote main $word)"
  done
}

# fetch_repo <path>: the branches and tags of a repository of the root (no remote: nothing to fetch).
fetch_repo() {
  local src err
  src="$(cd "$root/$1" 2>/dev/null && pwd -P)" || die 1 "repo not found: $1"
  git -C "$src" remote get-url origin >/dev/null 2>&1 || return 0
  err="$(with_timeout 120 git -C "$src" fetch -q --tags origin 2>&1)" ||
    die 1 "could not fetch the branches and tags of $1: ${err%%$'\n'*}; nothing changed"
}

repos() {
  [ $# -ge 2 ] || die 2 "usage: repos <target> <project>..."
  no_custom "$@"
  shift
  python3 -I "$release_plan" repos --root "$root" "$@" || exit 1
}

listing() {
  local target="$1" path paths
  [ $# -ge 1 ] || die 2 "usage: listing <target> [<project>...]"
  shift
  if [ $# -eq 0 ]; then
    # shellcheck source=/dev/null
    . "$projects_lib"
    while IFS= read -r path; do
      [ -z "$path" ] || fetch_repo "$path"
    done < <(projects_repos "$root")
    python3 -I "$projects_program" --root "$root" --to "$target"
    return
  fi
  if [ "$target" = qa ]; then
    for path in "$@"; do
      [ "$(python3 -I "$git_flow" kind "$path" 2>/dev/null)" != custom ] ||
        die 2 "a repository of custom/ has no qa: it goes from developer straight to main, promote main --plan $*"
    done
  fi
  paths="$(python3 -I "$release_plan" repos --root "$root" "$@")" || exit 1
  while IFS= read -r path; do
    [ -z "$path" ] || fetch_repo "$path"
  done <<<"$paths"
  python3 -I "$release_plan" plan --root "$root" "$@"
}

plan() {
  local target="$1" words=() date=""
  shift
  while [ $# -gt 0 ]; do
    case "$1" in
      --date) option_value "$@"; date="$2"; shift ;;
      --major) option_value "$@"; words+=(--major "$(repo_key "$2")"); shift ;;
      -*) die 2 "unknown option: $1" ;;
      *) break ;;
    esac
    shift
  done
  [ -n "$date" ] && [ $# -ge 1 ] || die 2 "usage: plan <target> --date <yyyy-mm-dd> [--major <repo>]... <project>..."
  no_custom "$target" "$@"
  python3 -I "$release_plan" plan --root "$root" --tsv --date "$date" ${words[@]+"${words[@]}"} "$@"
}

# commit: the version commit by plumbing: the CHANGELOG.md of the release plan in the tree of <base>, in a temporary
# index, then one commit on <base>; the checkout and its index are never touched.
commit() {
  [ $# -eq 7 ] || die 2 "usage: commit <repo path> <base sha> <tag> <label> <yyyy-mm-dd> 0|1 <components|->"
  local src="$1" base="$2" tag="$3" label="$4" date="$5" major="$6" components="$7" scratch args blob mode tree rc=0
  args=(changelog --repo "$src" --rev "$base" --label "$label" --date "$date")
  [ "$major" = 0 ] || args+=(--major)
  [ "$components" = - ] || args+=(--components "$components")
  scratch="$(mktemp -d "${TMPDIR:-/tmp}/aiwp-version.XXXXXX")"
  {
    python3 -I "$release_plan" "${args[@]}" >"$scratch/CHANGELOG.md" &&
      GIT_INDEX_FILE="$scratch/index" git -C "$src" read-tree "$base" &&
      blob="$(git -C "$src" hash-object -w --no-filters "$scratch/CHANGELOG.md")" &&
      mode="$(git -C "$src" ls-tree "$base" -- CHANGELOG.md | awk '{ print $1 }')" &&
      GIT_INDEX_FILE="$scratch/index" git -C "$src" update-index --add --cacheinfo "${mode:-100644},$blob,CHANGELOG.md" &&
      tree="$(GIT_INDEX_FILE="$scratch/index" git -C "$src" write-tree)" &&
      git -C "$src" commit-tree "$tree" -p "$base" -m "chore(release): $tag" -m "[#automatic-agent-commit]"
  } || rc=$?
  rm -rf "${scratch:?}"
  [ "$rc" = 0 ] || die 1 "the version commit of $tag could not be made in $src; nothing moved"
}

[ $# -ge 1 ] || die 2 "a mode: repos, listing, plan or commit (--help)"
mode="$1"
shift
case "$mode" in
  repos | listing | plan | commit) "$mode" "$@" ;;
  *) die 2 "unknown mode: $mode (--help)" ;;
esac
