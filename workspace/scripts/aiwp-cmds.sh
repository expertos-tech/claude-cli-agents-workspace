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
# The entry flow both entries share, from this checkout (its own code, not a location).
# shellcheck source-path=SCRIPTDIR source=lib/aiwp-entry.sh
. "$root/scripts/lib/aiwp-entry.sh"

# unified <args>: the unified command with the rendered profile, as a child: this entry stays the top of the chain.
unified() { entry_unified "$profile" "$@"; }

# legacy <command> <args>: the internal commands an older core's clone hooks and gate call, each run by its
# counterpart (BR-3); the clone hooks' three are the shared entry's (entry_legacy).
legacy() {
  local command="$1" fix="" word
  case "$command" in
    _autopush | _precommit | _prepush) entry_legacy "$profile" "$@" ;;
    _scan-range)
      shift
      [ $# -eq 3 ] || entry_die 2 "usage: _scan-range <clone> <sha> <base ref>"
      unified leave "$1" "$2" --not "$3"
      ;;
    _open-way-down)
      shift
      while [ $# -gt 0 ]; do
        word="$1"
        shift
        [ "$word" != --fix ] || fix="${1:-}"
      done
      [ -n "$fix" ] || entry_die 2 "usage: _open-way-down <work> <repo> --branch <way-down branch> --fix <work of the fix>"
      unified bugfix down "$fix"
      ;;
    _close-check | _scan-custom)
      entry_die 2 "$command no longer exists; the unified command does this inside its own steps (close, bugfix)"
      ;;
  esac
}

# The global options before the command: the profile is the product's, never one given.
entry_refuse_profile "the product's" "$@"
entry_help "${BASH_SOURCE[0]}" aiwp-cmds/profiles/product.json "$hint" "$@"
entry_check_components aiwp-cmds/profiles/product.json "$hint"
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
