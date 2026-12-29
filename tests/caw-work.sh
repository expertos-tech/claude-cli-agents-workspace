#!/usr/bin/env bash
# tests/caw-work.sh: the stub at the old path of the maintenance's entry, which moved to scripts/caw-work.sh. It exists
# only for the git hooks of the work clones opened before the move: they run
# bash <main root>/tests/caw-work.sh _precommit|_prepush|_autopush ..., and those three internal commands go on to
# scripts/caw-work.sh of the same root with the same words and the same stdin. Any other command is refused with the
# line to type instead, so no new text keeps the old path. It is never the owner of a publication. The request
# remove-tests-stubs removes it.
#
# Usage: bash tests/caw-work.sh _precommit|_prepush|_autopush [args]    (the git hooks of an older clone)
#
# Examples:
#   bash tests/caw-work.sh _prepush 2026-12-28-add-export <remote> <url> <refs-on-stdin
#   bash tests/caw-work.sh index next        # exit 2: moved: bash scripts/caw-work.sh index next
#
# Exit: 2 for any command but the three hooks; else the code of scripts/caw-work.sh.
set -euo pipefail

case "${1:-}" in
  _precommit | _prepush | _autopush)
    exec bash "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)/scripts/caw-work.sh" "$@"
    ;;
esac
echo "moved: bash scripts/caw-work.sh $*" >&2
exit 2
