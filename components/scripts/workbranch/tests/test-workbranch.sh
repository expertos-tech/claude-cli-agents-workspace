#!/usr/bin/env bash
# Scenarios of the work branch component (workbranch/): the unit tests of each module and of its entry,
# workbranch/tests/test_*.py, on throwaway repositories with a bare origin (helpers.py), the programs the package is
# given played by the stand-ins of workbranch/tests/standins/, or, with --real, by the real components of this folder: the
# flow through a launcher bound to workbranch/tests/fixtures/flow-table.json, shell-line, run-record and the index with
# its driver library. The package is copied first and imported from that copy, so a module that finds a place from its
# own folder fails here.
# Usage: bash workbranch/tests/test-workbranch.sh --tmp <folder> [--real] [--only <name>]
# --tmp <folder>: an existing folder outside the components' folder (the folder above ./workbranch/), required, with no
# fallback. Everything the run writes stays in a folder of its own made there: the copy, the launcher, the
# repositories, and the temporary folders of the tests, through TMPDIR. It removes that folder when it ends.
# Exit: 0 every test passed; 1 a test failed; 2 a usage error.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PACKAGE="$(cd "$HERE/.." && pwd)"
COMPONENTS="$(cd "$PACKAGE/.." && pwd)"
usage() {
  echo "usage: test-workbranch.sh --tmp <folder> [--real] [--only <name>]" >&2
  exit 2
}
tmp="" real="" only=""
while [ $# -gt 0 ]; do
  case "$1" in
    --tmp)
      [ $# -ge 2 ] || usage
      tmp="$2"
      shift 2
      ;;
    --real)
      real=1
      shift
      ;;
    --only)
      [ $# -ge 2 ] || usage
      only="$2"
      shift 2
      ;;
    --help | -h)
      sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'
      exit 0
      ;;
    *) usage ;;
  esac
done
[ -n "$tmp" ] || usage
[ -d "$tmp" ] || {
  echo "test-workbranch.sh: --tmp $tmp: not a folder" >&2
  exit 2
}
TMP_ROOT="$(cd "$tmp" && pwd -P)"
case "$TMP_ROOT/" in
  "$(cd "$COMPONENTS" && pwd -P)"/*)
    echo "test-workbranch.sh: --tmp $tmp: inside the components' folder" >&2
    exit 2
    ;;
esac
WORK="$(mktemp -d "$TMP_ROOT/test-workbranch.XXXXXX")" || exit 2
trap 'rm -rf "$WORK"' EXIT
export TMPDIR="$WORK/tmp"
mkdir -p "$TMPDIR"
# git never walks up out of the folder holding the run's folder: a git command in a folder of the run that is no
# repository fails ("not a git repository") instead of reaching the repository holding it (helpers.py also stops it at
# TMPDIR). Absolute and real, as git takes it.
GIT_CEILING_DIRECTORIES="$TMP_ROOT"
export GIT_CEILING_DIRECTORIES
# A signal ends the tests first: they run in a process group of their own (set -m), ended whole, with every git
# they run, before the runner exits and its EXIT trap removes the run's folder.
child=""
# shellcheck disable=SC2329  # the traps call it
stop() {
  trap - INT TERM HUP
  if [ -n "$child" ]; then
    kill -TERM -- "-$child" 2>/dev/null || kill -TERM "$child" 2>/dev/null || true
  fi
  wait || true
  exit "$1"
}
trap 'stop 130' INT
trap 'stop 143' TERM
trap 'stop 129' HUP
cp -R "$PACKAGE" "$WORK/workbranch"
export WORKBRANCH_LIB="$WORK"
export LC_ALL=C
if [ -n "$real" ]; then
  python3 -I -B "$COMPONENTS/flow/flow.py" --table "$HERE/fixtures/flow-table.json" bind "$WORK/git_flow.py" >/dev/null
  export WORKBRANCH_PROGRAMS=real WORKBRANCH_GIT_FLOW="$WORK/git_flow.py"
  echo "the programs: the real components (flow, shell-line, run-record, index)" >&2
fi

cd "$HERE"
status=0
set -m
if [ -n "$only" ]; then
  python3 -I -B -m unittest discover -s "$HERE" -p 'test_*.py' -k "$only" </dev/null &
else
  python3 -I -B -m unittest discover -s "$HERE" -p 'test_*.py' </dev/null &
fi
child=$!
set +m
wait "$child" || status=$?
exit "$status"
