#!/usr/bin/env bash
# Scenarios of the work branch libraries (scripts/workbranch/): the unit tests of each module, tests/workbranch/
# test_*.py, on throwaway repositories with a bare origin (helpers.py). The package is copied to a folder outside the
# workspace first and imported from there, so a library that finds a place from its own folder fails here.
# Run: bash scripts/tests/workbranch/test-workbranch.sh [--only <test name or module>]
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPTS="$(cd "$HERE/../.." && pwd)"
only=""
case "${1:-}" in
  "") ;;
  --only) [ $# -eq 2 ] || { echo "usage: test-workbranch.sh [--only <name>]" >&2; exit 2; }; only="$2" ;;
  --help | -h) sed -n '2,5p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
  *) echo "usage: test-workbranch.sh [--only <name>]" >&2; exit 2 ;;
esac

COPY="$(mktemp -d "${TMPDIR:-/tmp}/workbranch-lib.XXXXXX")"
trap 'rm -rf "$COPY"' EXIT
cp -R "$SCRIPTS/workbranch" "$COPY/workbranch"
# The product's scripts (the git flow, the command-line parser of the guard, the execution record, the index) are
# given to the libraries as paths like any other input: helpers.py reads them from WORKBRANCH_SCRIPTS.
export WORKBRANCH_LIB="$COPY"
export WORKBRANCH_SCRIPTS="$SCRIPTS"
export LC_ALL=C

cd "$HERE"
if [ -n "$only" ]; then
  exec python3 -I -B -m unittest discover -s "$HERE" -p 'test_*.py' -k "$only"
fi
exec python3 -I -B -m unittest discover -s "$HERE" -p 'test_*.py'
