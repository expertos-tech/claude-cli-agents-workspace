#!/usr/bin/env bash
# Scenarios of the work branch package (workbranch/): the unit tests of each module, workbranch/tests/test_*.py, on
# throwaway repositories with a bare origin (helpers.py), the programs the package is given played by the stand-ins of
# workbranch/tests/standins/. The package is copied to a temporary folder first and imported from there, so a module
# that finds a place from its own folder fails here. Run: bash workbranch/tests/test-workbranch.sh [--only <name>]
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PACKAGE="$(cd "$HERE/.." && pwd)"
only=""
case "${1:-}" in
  "") ;;
  --only) [ $# -eq 2 ] || { echo "usage: test-workbranch.sh [--only <name>]" >&2; exit 2; }; only="$2" ;;
  --help | -h) sed -n '2,5p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
  *) echo "usage: test-workbranch.sh [--only <name>]" >&2; exit 2 ;;
esac

COPY="$(mktemp -d "${TMPDIR:-/tmp}/workbranch-lib.XXXXXX")"
trap 'rm -rf "$COPY"' EXIT
cp -R "$PACKAGE" "$COPY/workbranch"
export WORKBRANCH_LIB="$COPY"
export LC_ALL=C

cd "$HERE"
if [ -n "$only" ]; then
  exec python3 -I -B -m unittest discover -s "$HERE" -p 'test_*.py' -k "$only"
fi
exec python3 -I -B -m unittest discover -s "$HERE" -p 'test_*.py'
