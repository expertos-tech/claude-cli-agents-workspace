#!/usr/bin/env bash
# aiwp-entry.sh: the entry flow every caller of the unified work-branch command shares: the product's
# scripts/aiwp-cmds.sh and the maintenance's scripts/caw-work.sh source it from their own checkout. It checks
# AIWP_COMPONENTS (given, never inferred), refuses a --profile given, prints the entry's help, runs the unified command
# with the caller's profile as a child (the entry stays the top of the chain) and routes the internal commands of the
# git hooks a clone opened before the switch still calls (_precommit, _prepush, _autopush) to workbranch's hook.
# Each caller keeps its own profile, its hint and its own routes; these functions hold no state of their own.
#
# Usage: . <scripts>/lib/aiwp-entry.sh
# Functions: entry_die, entry_header, entry_components_missing, entry_check_components, entry_refuse_profile,
# entry_help, entry_unified, entry_hook, entry_autopush, entry_legacy (each documented below).
# Exit: a function that refuses exits 2 for a usage error or components that cannot be found, 1 with no python3.

# entry_die <code> <message>: the error on stderr and the exit.
entry_die() {
  echo "error: $2" >&2
  exit "$1"
}

# entry_header <file>: the comment block of <file> from its second line to its `set` line, the entry's own help.
entry_header() { sed -n '2,/^set /{/^set /d;s/^# \{0,1\}//;p;}' "$1"; }

# entry_components_missing <profile>: the first file the components need that AIWP_COMPONENTS lacks (nothing when all
# are there); <profile> is the caller's profile, relative to AIWP_COMPONENTS.
entry_components_missing() {
  local file
  for file in workbranch/workbranch.py session-env/session-env.py aiwp-cmds/aiwp-cmds.sh "$1"; do
    [ -f "$AIWP_COMPONENTS/$file" ] || { echo "$file"; return 0; }
  done
}

# entry_check_components <profile> <hint>: refuses (exit 2) an unset AIWP_COMPONENTS or one that does not hold the
# components, naming the variable and <hint>, how to set it; then (exit 1) a system with no python3.
entry_check_components() {
  local missing
  [ -n "${AIWP_COMPONENTS:-}" ] || entry_die 2 "AIWP_COMPONENTS is not set
$2"
  missing="$(entry_components_missing "$1")"
  [ -z "$missing" ] || entry_die 2 "AIWP_COMPONENTS ($AIWP_COMPONENTS) does not hold the components ($missing)
$2"
  command -v python3 >/dev/null 2>&1 || entry_die 1 "python3 not found"
}

# entry_refuse_profile <owner> <args>: refuses (exit 2) a --profile among the global options before the command, the
# profile being <owner>'s ("the product's", "the maintenance's"), never one given.
entry_refuse_profile() {
  local owner="$1" word previous=""
  shift
  for word in "$@"; do
    case "$word" in
      --profile | --profile=*) entry_die 2 "$owner profile is fixed: --profile is not an option here" ;;
      --session | --dry-run) ;;
      -*) break ;;
      *) [ "$previous" = --session ] || break ;;
    esac
    previous="$word"
  done
}

# entry_help <file> <profile> <hint> <args>: with --help, -h or help first, prints the header of <file>; with no usable
# AIWP_COMPONENTS it then says so and exits 0, else it returns and the caller passes --help to the unified command.
entry_help() {
  local file="$1" profile="$2" hint="$3"
  shift 3
  case "${1:-}" in
    --help | -h | help) ;;
    *) return 0 ;;
  esac
  entry_header "$file"
  [ -n "${AIWP_COMPONENTS:-}" ] && [ -z "$(entry_components_missing "$profile")" ] || {
    echo "AIWP_COMPONENTS is not set or holds no components: the commands are listed once it is ($hint)."
    exit 0
  }
}

# entry_unified <profile file> <args>: the unified command with the profile, as a child: the entry stays the top of the
# chain.
entry_unified() {
  local profile="$1"
  shift
  bash "$AIWP_COMPONENTS/aiwp-cmds/aiwp-cmds.sh" --profile "$profile" "$@"
}

# entry_hook <profile file> <name> <clone> [args]: the git hook <name> of workbranch on a clone; stdin is passed on.
entry_hook() {
  local profile="$1"
  shift
  python3 -I -B "$AIWP_COMPONENTS/workbranch/workbranch.py" --profile "$profile" hook "$@"
}

# entry_autopush <profile file> <clone>: the old post-commit, post-merge and post-rewrite: inside a rebase (HEAD
# detached) nothing, else (its end, a commit, a merge: HEAD attached) workbranch's post-rewrite of a rebase, which
# pushes, as the old commands did.
entry_autopush() {
  git -C "$2" symbolic-ref -q HEAD >/dev/null || return 0
  entry_hook "$1" post-rewrite "$2" rebase
}

# entry_legacy <profile file> <command> <args>: the internal commands of an old clone's git hooks, each run by its
# counterpart: _autopush <clone>, _precommit <clone>, _prepush <clone> [<remote>] (origin by default).
entry_legacy() {
  local profile="$1" command="$2"
  shift 2
  case "$command" in
    _autopush)
      [ $# -ge 1 ] || entry_die 2 "usage: _autopush <clone>"
      entry_autopush "$profile" "$1"
      ;;
    _precommit)
      [ $# -ge 1 ] || entry_die 2 "usage: _precommit <clone>"
      entry_hook "$profile" pre-commit "$1"
      ;;
    _prepush)
      [ $# -ge 1 ] || entry_die 2 "usage: _prepush <clone> <remote>"
      entry_hook "$profile" pre-push "$1" "${2:-origin}"
      ;;
    *) entry_die 2 "unknown internal command: $command" ;;
  esac
}
