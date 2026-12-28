#!/usr/bin/env bash
# caw-work.sh: the maintenance's entry of the unified work-branch command. It runs
# $AIWP_COMPONENTS/aiwp-cmds/aiwp-cmds.sh with the maintenance's profile, aiwp-cmds/profiles/maintenance.json, passed
# as it is (its root is the repository holding those components); every command, its options and its exit codes are
# the unified command's (--help lists them). The entry flow is the product's, workspace/scripts/lib/aiwp-entry.sh of
# this repository; only the profile and the routes of the old hooks differ.
#
# Usage: bash tests/caw-work.sh [--session <id>] [--dry-run] <command> [args] [--help]
#
# Environment: AIWP_COMPONENTS, the folder of the components (<repository root>/components/scripts), required.
# The internal commands of the git hooks of a clone opened by the old command (_precommit, _prepush, _autopush) run
# their counterpart, so a work opened before stays usable; _autopush <clone> amend does nothing (its post-commit
# pushed already). The old command is kept, run by nothing: tests/caw-work-legacy.sh.
#
# Examples:
#   bash tests/caw-work.sh open feat/add-export --request add-export
#   bash tests/caw-work.sh run 2026-12-28-add-export --level 1 -- bash tests/test-caw-entry.sh
#   bash tests/caw-work.sh index next
#
# Exit: 2 for a usage error or components that cannot be found; else the unified command's code.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
hint="the session start writes it (tests/caw-guard.py session-env); in a terminal: export AIWP_COMPONENTS=<repository root>/components/scripts"
rel=aiwp-cmds/profiles/maintenance.json
# The product's entry flow, from this checkout (its own code, not a location).
# shellcheck source-path=SCRIPTDIR source=../workspace/scripts/lib/aiwp-entry.sh
. "$root/workspace/scripts/lib/aiwp-entry.sh"

entry_refuse_profile "the maintenance's" "$@"
entry_help "${BASH_SOURCE[0]}" "$rel" "$hint" "$@"
entry_check_components "$rel" "$hint"
# The profile as it is, never rendered: the maintenance runs in the layout it was written for.
profile="$(cd "$AIWP_COMPONENTS/aiwp-cmds/profiles" && pwd -P)/maintenance.json"

rc=0
case "${1:-}" in
  _autopush | _precommit | _prepush)
    # The old post-rewrite passes its kind: an amend fires post-commit first, which pushed it.
    [ "${1:-}" != _autopush ] || [ "${3:-}" != amend ] || exit 0
    entry_legacy "$profile" "$@" || rc=$?
    exit "$rc"
    ;;
esac
entry_unified "$profile" "$@" || rc=$?
exit "$rc"
