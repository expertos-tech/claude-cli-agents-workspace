#!/usr/bin/env bash
# aiwp-migration.sh: the migration records of a fix of qa or main (the side's flow-migration.py and its library
# lib/flow-migration.sh), for both sides: the entry of the fix and the skeleton of its guides, written when its paths
# are opened (the point after_open). A facilitator, never a block: a missing program, a folder that is no repository or
# a write refused is an attention: line, and the exit is 0 but for a usage error; the mode command, asked by the person
# (bugfix migration), refuses (error:, exit 1) when its program or its repository is missing: it cannot do what was
# asked. Where the records live is a fact of the profile's argv: in the data root's repository of its own (--in-data,
# its commit pushed with it), or in the fix path itself (--in-path, committed there by git, so the path's hooks push
# it).
#
# Usage: aiwp-migration.sh <options> after-open [--resume] [--request <name>] [--release <target>] <work>
#                          <path> <branch> [<path> <branch>]...
#        aiwp-migration.sh <options> version|published [--held] [--lower <branch>]...|mode|done <work> <path> <branch>
#                          [<path> <branch>]...
#        aiwp-migration.sh <options> step|outcomes <work> <lower> <way-down path> <path> <branch> [...]
#        aiwp-migration.sh <options> command [--records <repo>] <work> <subcommand> [args] -- <path> <branch> [...]
# <path> <branch>: the paths of the fix (fix-qa/<slug> or fix-main/<slug>); any other pair is left out.
# after-open: the entry of the fix and the skeleton of its guides, committed (a release path says nothing).
# version: the gaps of the record said; with --in-path, what the version commit of the fix takes, left uncommitted in
# the path (nothing is committed on qa or main after the publication): its status published, and when no step of it
# waits for a path (mode), the outcome merged of each correction and its status done.
# published: with --in-data, once the fix is published: its status published and, unless --held (its way down held for
# a path), the outcome merged of each correction on the branches below (with --lower, on those alone: the steps its
# push took down). With --in-path nothing.
# mode: "mode: <lower> <mode>", how the way down takes the corrections into the branch below the target (code, merge,
# already-fixed, mixed, adapt); a mode other than code and merge sends that step to a path of its own.
# step: in the way-down path, the merge of the step started: the guide of the step; already-fixed and mixed, the
# files of the corrections kept as <lower> has them; adapt, the line that leaves the merge to the session; then
# "mode: <mode>", with the outcomes of a step it decides (synchronized, merged): with --in-data committed and pushed,
# with --in-path with the status done, left for the merge commit.
# outcomes: nothing left (step records them); kept for the callers of the point.
# done: at the end of the fix, the corrections with no outcome named; with --in-data, its status done.
# command: bugfix migration <work> <subcommand> [args] of the side's writer (create, suggest, record, outcome, status,
# check, show, corrections); with --in-path, in --records when given (a way-down path), else the fix path, its files
# left for the merge commit while a merge is not committed there; a write after version (whose records are left
# uncommitted) is made on HEAD's records, and version's writes are made again over it.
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
#   --dir <folder>           the migration folder in the repository, relative to it (required)
#   --agent-env <name>       the variable that says an agent runs this: set and not empty, each commit of the records
#                            ends with [#automatic-agent-commit]; empty, no variable is read
#   --key-base <folder>      a first folder left out of a repository's key (its path from the root): projects
#   --scan-bridge <file> --profile <file>
#                            with --in-data: the records a write of record or outcome (command) commits scanned before
#                            the commit, which a scan that does not pass leaves undone (the files stay written); the
#                            commits of the records scanned before they are pushed (scan_bridge.py of the command, with
#                            the profile); a finding or a scan that did not run: not pushed
#   --cmd <text>             the command the lines name for bugfix migration (default aiwp-cmds.sh bugfix migration)
# The key of a repository: --in-path, the folder name of the path; else the source of its record (branch.<b>.source),
# from the root, its --key-base left out. The fix base of each path: branch.<b>.start of its record.
# Exit: 0 done (an attention: line for what could not be written); 2 a usage error.
# Example: aiwp-migration.sh --root /srv/ws --library /srv/ws/scripts/lib/flow-migration.sh \
#   --writer /srv/ws/scripts/flow-migration.py --dir migration --agent-env CLAUDECODE --in-data /srv/ws/custom \
#   --push-lib /srv/ws/scripts/lib/index-driver.sh --index /srv/ws/scripts/index.py --key-base projects \
#   after-open 2026-12-22-total fix-qa/total /srv/ws/.work/clones/2026-12-22-total/billing-api fix-qa/total
# shellcheck source-path=SCRIPTDIR
set -euo pipefail

command_folder="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
# shellcheck source=lib/side-common.sh
. "$command_folder/lib/side-common.sh"

root="" library="" writer="" in_data="" push_lib="" index_program="" in_path=0 flat=0 dir="" key_bases=()
scan_bridge="" profile="" say="aiwp-cmds.sh bugfix migration" agent_env=""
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
    --agent-env)
      [ $# -ge 2 ] || die 2 "--agent-env needs a value"
      [ -z "$2" ] || [[ "$2" =~ ^[A-Za-z_][A-Za-z0-9_]*$ ]] || die 2 "--agent-env takes the name of a variable: $2"
      agent_env="$2"
      shift 2
      ;;
    --key-base) option_value "$@"; key_bases+=("$2"); shift 2 ;;
    --scan-bridge) option_path "$@"; scan_bridge="$2"; shift 2 ;;
    --profile) option_path "$@"; profile="$2"; shift 2 ;;
    --cmd) option_value "$@"; say="$2"; shift 2 ;;
    --help | -h) side_usage "${BASH_SOURCE[0]}"; exit 0 ;;
    -*) die 2 "unknown option: $1" ;;
    *) break ;;
  esac
done
[ -n "$root" ] && [ -n "$library" ] && [ -n "$writer" ] && [ -n "$dir" ] ||
  die 2 "--root, --library, --writer and --dir are required (--help)"
case "/$dir/" in //* | */../*) die 2 "--dir takes a folder relative to the repository: $dir" ;; esac
[ -n "$in_data" ] || [ "$in_path" = 1 ] || die 2 "one of --in-data <repo> and --in-path (--help)"
[ -z "$in_data" ] || [ "$in_path" = 0 ] || die 2 "--in-data and --in-path go apart"
modes="after-open, version, published, mode, step, outcomes, done or command"
case "${1:-}" in
  after-open | version | published | mode | step | outcomes | done | command) mode="$1" ;;
  *) die 2 "a mode: $modes (--help)" ;;
esac
shift
release="" held=0 records="" lower="" down_path="" sub=() reached=()
case "$mode" in
  after-open)
    while [ $# -gt 0 ]; do
      case "$1" in
        --resume) shift ;;
        --request) option_value "$@"; shift 2 ;;
        --release) option_value "$@"; release="$2"; shift 2 ;;
        -*) die 2 "unknown option of after-open: $1" ;;
        *) break ;;
      esac
    done
    ;;
  published)
    while [ $# -gt 0 ]; do
      case "$1" in
        --held) held=1; shift ;;
        --lower) option_value "$@"; reached+=("$2"); shift 2 ;;
        *) break ;;
      esac
    done
    ;;
  command)
    [ "${1:-}" != --records ] || { option_path "$@"; records="$2"; shift 2; }
    work="${1:-}"
    [ $# -ge 2 ] || die 2 "usage: command [--records <repo>] <work> <subcommand> [args] -- <path> <branch>..."
    shift
    while [ $# -gt 0 ] && [ "$1" != -- ]; do sub+=("$1"); shift; done
    [ "${1:-}" = -- ] || die 2 "usage: command [--records <repo>] <work> <subcommand> [args] -- <path> <branch>..."
    shift
    set -- "$work" "$@"
    ;;
  step | outcomes)
    [ $# -ge 3 ] || die 2 "usage: $mode <work> <lower> <way-down path> <path> <branch>..."
    work="$1" lower="$2" down_path="$3"
    shift 3
    set -- "$work" "$@"
    ;;
esac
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

# shellcheck disable=SC2329  # the library calls it, as MIGRATION_SCAN
# scan_records <path>...: the records a write is about to commit (relative to the repository), scanned by
# --scan-bridge as the commit would carry them: a commit on HEAD that no ref names. 0 clean; else 1, why on stdout (the
# last line of the scan, none for a finding) and the rest of what it printed on stderr, so the library leaves them
# written and not committed, as the scan of today does.
scan_records() {
  local tmp sha said rc=0
  tmp="$(mktemp -d "${TMPDIR:-/tmp}/aiwp-migration-scan.XXXXXX")" || { echo "no temporary folder for the scan"; return 1; }
  if sha="$(
    export GIT_INDEX_FILE="$tmp/index" GIT_AUTHOR_NAME=aiwp-migration GIT_COMMITTER_NAME=aiwp-migration \
      GIT_AUTHOR_EMAIL=scan@aiwp-migration.invalid GIT_COMMITTER_EMAIL=scan@aiwp-migration.invalid
    {
      git -C "$repo" read-tree HEAD && git -C "$repo" update-index --add --remove -- "$@" &&
        git -C "$repo" commit-tree "$(git -C "$repo" write-tree)" -p HEAD -m "aiwp-migration: the scan of $*"
    } 2>&1
  )"; then
    said="$(python3 -I -B "$scan_bridge" --profile "$profile" "$repo" "$sha --not HEAD" 2>&1)" || rc=$?
  else
    said="$sha" rc=2
  fi
  rm -rf "$tmp"
  [ "$rc" != 0 ] || return 0
  if [ "$rc" = 1 ]; then
    printf '%s\n' "$said" >&2
  else
    printf '%s\n' "$said" | sed '$d' >&2
    [ -z "$said" ] || printf '%s\n' "${said##*$'\n'}"
  fi
  return 1
}

# push_data <commit before>: with --in-data, the commits the records made since that commit, scanned (--scan-bridge),
# then pushed with the data root (index_push of --push-lib); a finding or a scan that did not run: not pushed, said.
push_data() {
  local before="$1" after rc=0 commits=() said
  [ -n "$in_data" ] || return 0
  after="$(git -C "$repo" rev-parse HEAD 2>/dev/null)" || return 0
  [ "$after" != "$before" ] || return 0
  if [ -n "$scan_bridge" ]; then
    # The scan says nothing when it passes, as the scan of today; what it found, or why it did not run, is shown.
    said="$(python3 -I -B "$scan_bridge" --profile "$profile" "$repo" "$after --not $before" 2>&1)" || rc=$?
    [ "$rc" = 0 ] || printf '%s\n' "$said" >&2
    case "$rc" in
      0) ;;
      1) echo "attention: migration: a secret in the records committed in $(shown "$repo")/ (above): not pushed"; return 0 ;;
      *) echo "attention: migration: the secret scan of the records did not run (above): not pushed"; return 0 ;;
    esac
  fi
  if [ -z "$push_lib" ] || [ -z "$index_program" ] || [ ! -r "$push_lib" ]; then
    echo "attention: migration: no index driver to push with: the commit stays in $(shown "$repo")/, not pushed"
    return 0
  fi
  while IFS= read -r line; do commits+=("$line"); done < <(git -C "$repo" rev-list --reverse "$before..$after")
  # shellcheck source=/dev/null
  . "$push_lib"
  index_push "$repo" "$index_program" "$repo" "$(shown "$repo")/" "${commits[@]}" || true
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
  missing="$(shown "$writer") or $(shown "$library") not found: no migration record of $work"
  [ "$mode" != command ] || die 1 "$missing"
  echo "attention: migration: $missing"
  exit 0
fi
repo="$in_data"
if [ "$in_path" = 1 ]; then
  repo="${clones[0]#*$'\t'}"
  repo="${repo%%$'\t'*}"
fi
if [ "$(git -C "$repo" rev-parse --show-toplevel 2>/dev/null)" != "$(cd "$repo" 2>/dev/null && pwd -P)" ]; then
  [ "$mode" != command ] || die 1 "$(shown "$repo")/ is not a git repo: no migration record of $work"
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
  [ -z "$agent_env" ] || [ -z "${!agent_env:-}" ] || MIGRATION_TRAILER="[#automatic-agent-commit]"
  MIGRATION_CMD="$say"
  MIGRATION_COMMITTER=migration_commit
  [ "$in_path" = 0 ] || MIGRATION_COMMITTER=commit_in_path
}
# shellcheck source=/dev/null
. "$library"
case "$branch" in fix-main/*) lowers=(qa developer) ;; *) lowers=(developer) ;; esac
before="$(git -C "$repo" rev-parse HEAD 2>/dev/null || true)"

# The mode of the step into the branch below the target of the fix.
step_mode() {
  migration_read "$root" "$work" "" "${lowers[0]}"
  migration_mode "${lowers[0]}"
}

# version_records: with --in-path, what the version commit of the fix takes, left uncommitted in the path: its status
# published and, when no step of it waits for a path, the outcome merged of each correction on every branch below and
# its status done. The
# path's config keeps that the index was HEAD's before (branch.<branch>.migration-version), so a correction recorded
# after the version (command) is written on HEAD's records and the version's writes made again over them.
version_records() {
  # shellcheck disable=SC2034  # read by the library: the records left uncommitted for the version commit
  MIGRATION_COMMITTER=""
  if git -C "$repo" diff --quiet HEAD -- "$dir/index.json" 2>/dev/null; then
    git -C "$repo" config "branch.$branch.migration-version" true
  fi
  migration_status "$root" "$work" published
  case "$(step_mode)" in
    already-fixed | mixed | adapt) ;;
    *)
      for lower in "${lowers[@]}"; do
        migration_read "$root" "$work" "" "$lower"
        migration_step_outcomes "$root" "$work" "$lower" merge
      done
      [ "$MIGRATION_RECORD" = none ] || migration_status "$root" "$work" "done"
      ;;
  esac
}

case "$mode" in
  mode)
    echo "mode: ${lowers[0]} $(step_mode)"
    exit 0
    ;;
  version)
    migration_gaps "$root" "$work"
    [ "$in_path" != 1 ] || version_records
    exit 0
    ;;
  published)
    [ -n "$in_data" ] || exit 0
    migration_status "$root" "$work" published
    if [ "$held" = 0 ]; then
      [ "${#reached[@]}" -gt 0 ] || reached=("${lowers[@]}")
      for lower in "${reached[@]}"; do
        migration_read "$root" "$work" "" "$lower"
        migration_step_outcomes "$root" "$work" "$lower" merge
      done
    fi
    push_data "$before"
    exit 0
    ;;
  step)
    if [ "$in_path" = 1 ]; then
      # shellcheck disable=SC2034  # read by the library: the records of the step travel with its merge
      MIGRATION_REPO="$down_path"
      # shellcheck disable=SC2034
      MIGRATION_COMMITTER=""
    fi
    migration_guide "$root" "$work" "$lower"
    migration_read "$root" "$work" "" "$lower"
    step="$(migration_mode "$lower")"
    case "$step" in
      already-fixed | mixed)
        migration_merge_keep "$down_path" "$lower" "$step" || true
        migration_step_outcomes "$root" "$work" "$lower" "$step"
        [ "$in_path" != 1 ] || migration_status "$root" "$work" "done"
        ;;
      adapt) migration_adapt_line "$(git -C "$down_path" rev-parse -q --verify MERGE_HEAD || true)" "${lowers[0]}" "$(shown "$down_path")" "$work" ;;
    esac
    push_data "$before"
    echo "mode: $step"
    exit 0
    ;;
  outcomes)
    # The outcomes of a step the script decides are recorded by step, as the step's merge is made; nothing is left.
    exit 0
    ;;
  done)
    for lower in "${lowers[@]}"; do migration_missing "$root" "$work" "$lower"; done
    if [ -n "$in_data" ]; then
      migration_status "$root" "$work" "done"
      push_data "$before"
    else
      migration_read "$root" "$work"
      case "$MIGRATION_RECORD" in
        none | failed | done) ;;
        *) echo "migration: the record of $work is left $MIGRATION_RECORD: $MIGRATION_CMD $work status done records its end" ;;
      esac
    fi
    exit 0
    ;;
  command)
    if [ "$in_path" = 1 ] && [ -n "$records" ]; then
      # shellcheck disable=SC2034  # read by the library
      MIGRATION_REPO="$records"
      repo="$records"
    fi
    if git -C "$repo" rev-parse -q --verify MERGE_HEAD >/dev/null 2>&1; then
      # shellcheck disable=SC2034  # read by the library: left for the merge commit of the step
      MIGRATION_COMMITTER=""
    fi
    again=0
    case "${sub[0]:-}" in show | check | corrections) ;; *)
      version="$(git -C "$repo" config --get "branch.$branch.migration-version" || true)"
      if [ "$in_path" = 1 ] && [ -z "$records" ] && [ "$version" = true ] &&
        ! git -C "$repo" rev-parse -q --verify MERGE_HEAD >/dev/null 2>&1; then
        # The version's writes not committed yet: made again after this one, over HEAD's records.
        git -C "$repo" config --unset "branch.$branch.migration-version"
        if ! git -C "$repo" diff --quiet HEAD -- "$dir/index.json"; then
          git -C "$repo" checkout -q HEAD -- "$dir/index.json" && again=1
        fi
      fi
      ;;
    esac
    case "${sub[0]:-}" in record | outcome)
      # shellcheck disable=SC2034  # read by the library: the records scanned before their commit
      [ -z "$in_data" ] || [ -z "$scan_bridge" ] || MIGRATION_SCAN=(scan_records)
      ;;
    esac
    rc=0
    migration_bugfix "$root" "$work" "${sub[@]}" || rc=$?
    [ "$again" = 0 ] || version_records >/dev/null
    push_data "$before"
    exit "$rc"
    ;;
esac
rc=0
migration_create "$root" "$writer" "$repo" "$dir" "$work" 2>&1 || rc=$?
if [ "$rc" -ne 0 ]; then
  echo "attention: migration: the record of $work was not written (above); the open stands"
  exit 0
fi
push_data "$before"
exit 0
