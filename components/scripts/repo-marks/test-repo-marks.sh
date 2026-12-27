#!/usr/bin/env bash
# Tests of repo-marks (repo-marks/): tests/test_units.py, the parts that need no git repository, and
# tests/test_marks.py, one pair of repositories (a local repository and its bare remote) per test class, built once,
# marked, changed by each test and brought back by git; pair.sh and marks.Pair, the pattern of a test, among them.
# The component is copied first and run from that copy, so a module that finds a place from its own folder fails
# here. Everything it writes stays in ./tmp/ of the product (the folder above ./repo-marks/): the copy, the
# repositories, their stores and the temporary folders of the tests, through TMPDIR. It removes its folder there when
# it ends.
#
# Usage: bash repo-marks/test-repo-marks.sh [--only <name>]
#   --only <name>  only the tests whose name holds it (a class: PairTest, PairShellTest, FilesTest...)
# Exit codes: 0 every test passed; 1 a test failed; 2 a usage error, or the run's folder cannot be made.
# Examples:
#   bash components/scripts/repo-marks/test-repo-marks.sh
#   bash components/scripts/repo-marks/test-repo-marks.sh --only PairTest
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PRODUCT="$(cd "$HERE/.." && pwd)"
usage() {
  echo "usage: test-repo-marks.sh [--only <name>]" >&2
  exit 2
}
only=""
while [ $# -gt 0 ]; do
  case "$1" in
    --only)
      [ $# -ge 2 ] || usage
      only="$2"
      shift 2
      ;;
    --help | -h)
      sed -n '2,15p' "$0" | sed 's/^# \{0,1\}//'
      exit 0
      ;;
    *) usage ;;
  esac
done

TMP_ROOT="$PRODUCT/tmp"
mkdir -p "$TMP_ROOT" || exit 2
WORK="$(mktemp -d "$TMP_ROOT/test-repo-marks.XXXXXX")" || exit 2
# shellcheck disable=SC2329  # the EXIT trap calls it
cleanup() {
  chmod -R u+rwX "$WORK" 2>/dev/null || true
  rm -rf "$WORK"
}
trap cleanup EXIT
export TMPDIR="$WORK/tmp"
mkdir -p "$TMPDIR"
# git never walks up out of the folder holding the run's folder: a git command in a folder of the run that is no
# repository fails ("not a git repository") instead of reaching the repository holding it; no global or system
# configuration is read or written (tests/support.py also stops it at TMPDIR). Absolute and real, as git takes it.
GIT_CEILING_DIRECTORIES="$(cd "$TMP_ROOT" && pwd -P)"
export GIT_CEILING_DIRECTORIES GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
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
mkdir -p "$WORK/repo-marks"
cp -R "$HERE/." "$WORK/repo-marks/"
rm -rf "$WORK/repo-marks/__pycache__" "$WORK/repo-marks/tests/__pycache__"
export REPO_MARKS_LIB="$WORK/repo-marks"
export LC_ALL=C

cd "$WORK/repo-marks/tests"
status=0
set -m
if [ -n "$only" ]; then
  python3 -I -B -m unittest discover -s "$WORK/repo-marks/tests" -p 'test_*.py' -k "$only" </dev/null &
else
  python3 -I -B -m unittest discover -s "$WORK/repo-marks/tests" -p 'test_*.py' </dev/null &
fi
child=$!
set +m
wait "$child" || status=$?
exit "$status"
