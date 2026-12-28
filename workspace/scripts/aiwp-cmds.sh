#!/usr/bin/env bash
# aiwp-cmds.sh: the product's entry of the unified work-branch command. It runs
# $AIWP_COMPONENTS/aiwp-cmds/aiwp-cmds.sh with the product's profile, rendered for this workspace by
# scripts/aiwp-profile.py; every command, its options and its exit codes are the unified command's (--help lists them).
#
# Usage: scripts/aiwp-cmds.sh [--session <id>] [--dry-run] <command> [args] [--help]
#
# Environment: AIWP_COMPONENTS, the folder of the components (installed: <workspace>/scripts/components), required;
# AIWP_SECRETS_CMD, the stand-in of the secret scan of the tests (it gets the repository and the range).
# The internal commands of the clone hooks and the gate of an older core (_autopush, _precommit, _prepush, _scan-range,
# _open-way-down) run their counterpart, so a work opened before stays usable; _close-check and _scan-custom are gone.
#
# Examples:
#   bash scripts/aiwp-cmds.sh open feat/add-export billing-api --request add-export
#   bash scripts/aiwp-cmds.sh run 2026-12-07-add-export/billing-api --level 1 -- bash tests/run.sh
#   bash scripts/aiwp-cmds.sh status
#
# Exit: 2 for a usage error or components that cannot be found; else the unified command's code.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
hint="set it in .claude/settings.json (bash scripts/setup-claude.sh writes it) or export AIWP_COMPONENTS=<workspace>/scripts/components"

# die <code> <message>: the error on stderr and the exit.
die() {
  echo "error: $2" >&2
  exit "$1"
}

# header: this file's comment block, the entry's own help.
header() { sed -n '2,/^set /{/^set /d;s/^# \{0,1\}//;p;}' "${BASH_SOURCE[0]}"; }

# components_missing: the first file the components need that AIWP_COMPONENTS lacks (nothing when all are there).
components_missing() {
  local file
  for file in workbranch/workbranch.py session-env/session-env.py aiwp-cmds/aiwp-cmds.sh aiwp-cmds/profiles/product.json; do
    [ -f "$AIWP_COMPONENTS/$file" ] || { echo "$file"; return 0; }
  done
}

# check_components: refuses (exit 2) an unset AIWP_COMPONENTS or one that does not hold the components.
check_components() {
  local missing
  [ -n "${AIWP_COMPONENTS:-}" ] || die 2 "AIWP_COMPONENTS is not set
$hint"
  missing="$(components_missing)"
  [ -z "$missing" ] || die 2 "AIWP_COMPONENTS ($AIWP_COMPONENTS) does not hold the components ($missing)
$hint"
}

# unified <args>: the unified command with the rendered profile, as a child: this entry stays the top of the chain.
unified() { bash "$AIWP_COMPONENTS/aiwp-cmds/aiwp-cmds.sh" --profile "$profile" "$@"; }

# hook <name> <clone> [args]: the git hook of workbranch on a clone.
hook() { python3 -I -B "$AIWP_COMPONENTS/workbranch/workbranch.py" --profile "$profile" hook "$@"; }

# legacy <command> <args>: the internal commands an older core's clone hooks and gate call, each run by its
# counterpart (BR-3).
legacy() {
  local command="$1" fix="" word
  shift
  case "$command" in
    _autopush)
      # The old post-commit, post-merge and post-rewrite all call it with the clone alone: inside a rebase (HEAD
      # detached) nothing, its end (post-rewrite, HEAD attached) pushes, as the old command did.
      [ $# -ge 1 ] || die 2 "usage: _autopush <clone>"
      git -C "$1" symbolic-ref -q HEAD >/dev/null || return 0
      hook post-rewrite "$1" rebase
      ;;
    _precommit)
      [ $# -ge 1 ] || die 2 "usage: _precommit <clone>"
      hook pre-commit "$1"
      ;;
    _prepush)
      [ $# -ge 1 ] || die 2 "usage: _prepush <clone> <remote>"
      hook pre-push "$1" "${2:-origin}"
      ;;
    _scan-range)
      [ $# -eq 3 ] || die 2 "usage: _scan-range <clone> <sha> <base ref>"
      unified leave "$1" "$2" --not "$3"
      ;;
    _open-way-down)
      while [ $# -gt 0 ]; do
        word="$1"
        shift
        [ "$word" != --fix ] || fix="${1:-}"
      done
      [ -n "$fix" ] || die 2 "usage: _open-way-down <work> <repo> --branch <way-down branch> --fix <work of the fix>"
      unified bugfix down "$fix"
      ;;
    _close-check | _scan-custom)
      die 2 "$command no longer exists; the unified command does this inside its own steps (close, bugfix)"
      ;;
  esac
}

# The global options before the command: the profile is the product's, never one given.
for word in "$@"; do
  case "$word" in
    --profile | --profile=*) die 2 "the product's profile is fixed: --profile is not an option here" ;;
    --session | --dry-run) ;;
    -*) break ;;
    *) [ "${previous:-}" = --session ] || break ;;
  esac
  previous="$word"
done

if [ "${1:-}" = --help ] || [ "${1:-}" = -h ] || [ "${1:-}" = help ]; then
  header
  [ -n "${AIWP_COMPONENTS:-}" ] && [ -z "$(components_missing)" ] || {
    echo "AIWP_COMPONENTS is not set or holds no components: the commands are listed once it is ($hint)."
    exit 0
  }
fi
check_components
command -v python3 >/dev/null 2>&1 || die 1 "python3 not found"
profile="$(python3 -I -B "$root/scripts/aiwp-profile.py" render --root "$root" --components "$AIWP_COMPONENTS" \
  ${AIWP_SECRETS_CMD:+--secrets-cmd "$AIWP_SECRETS_CMD"})"

rc=0
case "${1:-}" in
  _autopush | _precommit | _prepush | _scan-range | _open-way-down | _close-check | _scan-custom)
    legacy "$@" || rc=$?
    exit "$rc"
    ;;
esac
unified "$@" || rc=$?
exit "$rc"
