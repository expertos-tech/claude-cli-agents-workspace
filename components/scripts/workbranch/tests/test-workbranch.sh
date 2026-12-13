#!/usr/bin/env bash
# Scenarios of the work branch component (workbranch/): the unit tests of each module and of its entry,
# workbranch/tests/test_*.py, on throwaway repositories with a bare origin (helpers.py), the programs the package is
# given played by the stand-ins of workbranch/tests/standins/. The package is copied first and imported from that
# copy, so a module that finds a place from its own folder fails here. Everything it writes stays in ./tmp/ of the
# product (the folder above ./workbranch/): the copy, the repositories, and the temporary folders of the tests,
# through TMPDIR. It removes its folder there when it ends.
# Usage: bash workbranch/tests/test-workbranch.sh [--only <name>]
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PACKAGE="$(cd "$HERE/.." && pwd)"
usage() { echo "usage: test-workbranch.sh [--only <name>]" >&2; exit 2; }
only=""
case "${1:-}" in
  "") ;;
  --only) [ $# -eq 2 ] || usage; only="$2" ;;
  --help | -h) sed -n '2,8p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
  *) usage ;;
esac

TMP_ROOT="$(cd "$PACKAGE/.." && pwd)/tmp"
mkdir -p "$TMP_ROOT" || exit 2
WORK="$(mktemp -d "$TMP_ROOT/test-workbranch.XXXXXX")" || exit 2
trap 'rm -rf "$WORK"' EXIT
export TMPDIR="$WORK/tmp"
mkdir -p "$TMPDIR"
cp -R "$PACKAGE" "$WORK/workbranch"
export WORKBRANCH_LIB="$WORK"
export LC_ALL=C

cd "$HERE"
status=0
if [ -n "$only" ]; then
  python3 -I -B -m unittest discover -s "$HERE" -p 'test_*.py' -k "$only" || status=$?
else
  python3 -I -B -m unittest discover -s "$HERE" -p 'test_*.py' || status=$?
fi
exit "$status"
