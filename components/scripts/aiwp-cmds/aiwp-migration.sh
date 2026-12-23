#!/usr/bin/env bash
# aiwp-migration.sh: the migration records of a fix of qa or main (the side's flow-migration.py and its library
# lib/flow-migration.sh), for both sides: the entry of the fix and the skeleton of its guides, written when its paths
# are opened (the point after_open). A facilitator, never a block: a missing program, a folder that is no repository or
# a write refused is an attention: line, and the exit is 0 but for a usage error. Where the records live is a fact of
# the profile's argv: in the data root's repository of its own (--in-data, its commit pushed with it), or in the fix
# path itself (--in-path, committed there by git, so the path's hooks push it).
#
# Usage: aiwp-migration.sh <options> after-open [--resume] [--request <name>] [--release <target>] <work>
#                          <path> <branch> [<path> <branch>]...
#        aiwp-migration.sh <options> version <work> <path> <branch> [<path> <branch>]...
#        aiwp-migration.sh <options> published <work> <path> <branch> [<path> <branch>]...
# after-open: the entry of the fix and the skeleton of its guides, committed (a release path says nothing).
# version: the gaps of the record said; with --in-path, its status published written in the path, left for the version
# commit of the fix (nothing is committed on qa or main after the publication).
# published: with --in-data, once the fix and its way down are published in one push: its status published, the
# outcome merged of each correction on each branch below the target, then the corrections with no outcome named and
# its status done; with --in-path nothing (the status went in the version commit).
# Options:
#   --root <folder>          the root of the profile, absolute (required)
#   --library <file>         the library of the records (lib/flow-migration.sh), absolute (required)
#   --writer <file>          the writer (flow-migration.py), absolute (required)
#   --in-data <repo>         the records in that repository (absolute), committed on its HEAD by the library and
#                            pushed by --push-lib's index_push with --index
#   --push-lib <file>        with --in-data: the shell library of the index driver (lib/index-driver.sh), absolute
#   --index <file>           with --in-data: the index program (index.py), absolute
#   --in-path                the records in the fix path, committed there
#   --flat                   one guide per fix at the top of the folder (<work>.md); else one per project folder
#   --dir <folder>           the migration folder in the repository (default migration)
#   --key-base <folder>      a first folder left out of a repository's key (its path from the root): projects
# The key of a repository: --in-path, the folder name of the path; else the source of its record (branch.<b>.source),
# from the root, its --key-base left out. The fix base of each path: branch.<b>.start of its record.
# Exit: 0 done (an attention: line for what could not be written); 2 a usage error.
# Example: aiwp-migration.sh --root /srv/ws --library /srv/ws/scripts/lib/flow-migration.sh \
#   --writer /srv/ws/scripts/flow-migration.py --in-data /srv/ws/custom --push-lib /srv/ws/scripts/lib/index-driver.sh \
#   --index /srv/ws/scripts/index.py --key-base projects after-open 2026-12-22-total fix-qa/total \
#   /srv/ws/.work/clones/2026-12-22-total/billing-api fix-qa/total
# shellcheck source-path=SCRIPTDIR
set -euo pipefail

command_folder="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
# shellcheck source=lib/side-common.sh
. "$command_folder/lib/side-common.sh"

root="" library="" writer="" in_data="" push_lib="" index_program="" in_path=0 flat=0 dir=migration key_bases=()
while [ $# -gt 0 ]; do
  case "$1" in
    --root) option_path "$@"; root="$2"; shift 2 ;;
    --library) option_path "$@"; library="$2"; shift 2 ;;
    --writer) option_path "$@"; writer="$2"; shift 2 ;;
    --in-data) option_path "$@"; in_data="$2"; shift 2 ;;
    --push-lib) option_path "$@"; push_lib="$2"; shift 2 ;;
    --index) option_path "$@"; index_program="$2"; shift 2 ;;
    --in-path) in_path=1; shift ;;
    --flat) flat=1; shift ;;
    --dir) option_value "$@"; dir="$2"; shift 2 ;;
    --key-base) option_value "$@"; key_bases+=("$2"); shift 2 ;;
    --help | -h) side_usage "${BASH_SOURCE[0]}"; exit 0 ;;
    -*) die 2 "unknown option: $1" ;;
    *) break ;;
  esac
done
[ -n "$root" ] && [ -n "$library" ] && [ -n "$writer" ] || die 2 "--root, --library and --writer are required (--help)"
[ -n "$in_data" ] || [ "$in_path" = 1 ] || die 2 "one of --in-data <repo> and --in-path (--help)"
[ -z "$in_data" ] || [ "$in_path" = 0 ] || die 2 "--in-data and --in-path go apart"
case "${1:-}" in after-open | version | published) mode="$1" ;; *) die 2 "a mode: after-open, version or published (--help)" ;; esac
shift
release=""
while [ "$mode" = after-open ] && [ $# -gt 0 ]; do
  case "$1" in
    --resume) shift ;;
    --request) option_value "$@"; shift 2 ;;
    --release) option_value "$@"; release="$2"; shift 2 ;;
    -*) die 2 "unknown option of after-open: $1" ;;
    *) break ;;
  esac
done
[ $# -ge 1 ] && [ $(($# % 2)) = 1 ] || die 2 "usage: $mode [options] <work> <path> <branch> [<path> <branch>]..."
work="$1"
shift
[ -z "$release" ] || exit 0

# shown <path>: a path as said, relative to the root.
shown() {
  case "$1" in "$root"/*) printf '%s\n' "${1#"$root"/}" ;; *) printf '%s\n' "$1" ;; esac
}

# key_of <path> <branch>: the key of the repository of a fix path.
key_of() {
  local path="$1" source base
  if [ "$in_path" = 1 ]; then
    basename "$path"
    return 0
  fi
  source="$(git -C "$path" config --get "branch.$2.source" 2>/dev/null)" || return 1
  case "$source" in /*) ;; *) source="$root/$source" ;; esac
  source="$(cd "$source" 2>/dev/null && pwd -P)" || return 1
  source="$(shown "$source")"
  for base in ${key_bases[@]+"${key_bases[@]}"}; do
    case "$source" in "$base"/*) source="${source#"$base"/}" ;; esac
  done
  printf '%s\n' "$source"
}

# shellcheck disable=SC2329  # the library calls it, as MIGRATION_COMMITTER
# commit_in_path <repo> <message> <path>...: git add and git commit of those paths alone, so the path's hooks run;
# prints the commit; 3 when nothing changed, 1 when it failed (said on stderr).
commit_in_path() {
  local repo="$1" msg="$2" out
  shift 2
  out="$(git -C "$repo" add -A -- "$@" 2>&1)" || { printf '%s\n' "$out" >&2; return 1; }
  ! git -C "$repo" diff --cached --quiet -- "$@" || return 3
  out="$(git -C "$repo" commit -q -m "$msg" -- "$@" 2>&1)" || { printf '%s\n' "$out" >&2; return 1; }
  git -C "$repo" rev-parse HEAD
}

clones=() branch=""
while [ $# -ge 2 ]; do
  case "$2" in
    fix-qa/* | fix-main/*)
      if key="$(key_of "$1" "$2")"; then
        clones+=("$key"$'\t'"$1"$'\t'"$2")
        branch="$2"
      else
        echo "attention: migration: the repository of $(shown "$1") is not in its record: left out of the record of $work"
      fi
      ;;
  esac
  shift 2
done
[ "${#clones[@]}" -gt 0 ] || exit 0
if [ ! -r "$library" ] || [ ! -r "$writer" ]; then
  echo "attention: migration: $(shown "$writer") or $(shown "$library") not found: no migration record of $work"
  exit 0
fi
repo="$in_data"
if [ "$in_path" = 1 ]; then
  repo="${clones[0]#*$'\t'}"
  repo="${repo%%$'\t'*}"
fi
if [ "$(git -C "$repo" rev-parse --show-toplevel 2>/dev/null)" != "$(cd "$repo" 2>/dev/null && pwd -P)" ]; then
  echo "attention: migration: $(shown "$repo")/ is not a git repo: no migration record of $work"
  exit 0
fi
# shellcheck disable=SC2034  # the globals of the library (lib/flow-migration.sh)
{
  MIGRATION_WRITER="$writer"
  MIGRATION_REPO="$repo"
  MIGRATION_DIR="$dir"
  MIGRATION_FLAT="$flat"
  MIGRATION_CUSTOM=0
  MIGRATION_START_KEY="branch.$branch.start"
  MIGRATION_CLONES=("${clones[@]}")
  MIGRATION_TRAILER=""
  [ -z "${CLAUDECODE:-}" ] || MIGRATION_TRAILER="[#automatic-agent-commit]"
  MIGRATION_COMMITTER=migration_commit
  [ "$in_path" = 0 ] || MIGRATION_COMMITTER=commit_in_path
}
# shellcheck source=/dev/null
. "$library"
case "$branch" in fix-main/*) lowers=(qa developer) ;; *) lowers=(developer) ;; esac

case "$mode" in
  version)
    migration_gaps "$root" "$work"
    if [ "$in_path" = 1 ]; then
      # shellcheck disable=SC2034  # read by the library: the status left uncommitted for the version commit
      MIGRATION_COMMITTER=""
      migration_status "$root" "$work" published
    fi
    exit 0
    ;;
  published)
    [ -n "$in_data" ] || exit 0
    # shellcheck disable=SC2034  # read by the library: its commits pushed with the data root
    MIGRATION_CUSTOM=1
    migration_status "$root" "$work" published
    for lower in "${lowers[@]}"; do
      migration_read "$root" "$work" "" "$lower"
      migration_step_outcomes "$root" "$work" "$lower" merge
    done
    for lower in "${lowers[@]}"; do migration_missing "$root" "$work" "$lower"; done
    migration_status "$root" "$work" "done"
    exit 0
    ;;
esac
rc=0
migration_create "$root" "$writer" "$repo" "$dir" "$work" 2>&1 || rc=$?
if [ "$rc" -ne 0 ]; then
  echo "attention: migration: the record of $work was not written (above); the open stands"
  exit 0
fi
if [ -n "$MIGRATION_COMMIT" ] && [ -n "$in_data" ]; then
  if [ -z "$push_lib" ] || [ -z "$index_program" ] || [ ! -r "$push_lib" ]; then
    echo "attention: migration: no index driver to push with: the commit stays in $(shown "$repo")/, not pushed"
    exit 0
  fi
  # shellcheck source=/dev/null
  . "$push_lib"
  index_push "$repo" "$index_program" "$repo" "$(shown "$repo")/" "$MIGRATION_COMMIT" || true
fi
exit 0
