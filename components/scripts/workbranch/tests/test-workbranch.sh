#!/usr/bin/env bash
# Scenarios of the work branch component (workbranch/): the unit tests of each module and of its entry,
# workbranch/tests/test_*.py, on throwaway repositories with a bare origin (helpers.py), the programs the package is
# given played by the stand-ins of workbranch/tests/standins/, or, with --real, by the product's own components: the
# flow through a launcher bound to workbranch/tests/fixtures/flow-table.json, shell-line, run-record and the index with
# its driver library. The package is copied first and imported from that copy, so a module that finds a place from its
# own folder fails here. Everything it writes stays in ./tmp/ of the product (the folder above ./workbranch/): the
# copy, the launcher, the repositories, and the temporary folders of the tests, through TMPDIR. It removes its folder
# there when it ends.
# Usage: bash workbranch/tests/test-workbranch.sh [--real] [--only <name>]
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PACKAGE="$(cd "$HERE/.." && pwd)"
PRODUCT="$(cd "$PACKAGE/.." && pwd)"
usage() { echo "usage: test-workbranch.sh [--real] [--only <name>]" >&2; exit 2; }
only="" real=""
while [ $# -gt 0 ]; do
  case "$1" in
    --real) real=1; shift ;;
    --only) [ $# -ge 2 ] || usage; only="$2"; shift 2 ;;
    --help | -h) sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) usage ;;
  esac
done

TMP_ROOT="$PRODUCT/tmp"
mkdir -p "$TMP_ROOT" || exit 2
WORK="$(mktemp -d "$TMP_ROOT/test-workbranch.XXXXXX")" || exit 2
trap 'rm -rf "$WORK"' EXIT
export TMPDIR="$WORK/tmp"
mkdir -p "$TMPDIR"
cp -R "$PACKAGE" "$WORK/workbranch"
export WORKBRANCH_LIB="$WORK"
export LC_ALL=C
if [ -n "$real" ]; then
  python3 -I -B "$PRODUCT/flow/flow.py" --table "$HERE/fixtures/flow-table.json" bind "$WORK/git_flow.py" >/dev/null
  export WORKBRANCH_PROGRAMS=real WORKBRANCH_GIT_FLOW="$WORK/git_flow.py"
  echo "the programs: the product's components (flow, shell-line, run-record, index)" >&2
fi

cd "$HERE"
status=0
if [ -n "$only" ]; then
  python3 -I -B -m unittest discover -s "$HERE" -p 'test_*.py' -k "$only" || status=$?
else
  python3 -I -B -m unittest discover -s "$HERE" -p 'test_*.py' || status=$?
fi
exit "$status"
