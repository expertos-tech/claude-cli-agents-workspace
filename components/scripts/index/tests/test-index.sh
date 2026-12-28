#!/usr/bin/env bash
# The tests of the index (index/): each index/tests/test_<module>.py, on throwaway repositories with invented data.
# Usage: bash index/tests/test-index.sh --tmp <folder> [--only <name>]
# --tmp <folder>: an existing folder outside the components' folder (the folder above ./index/), required, with no
# fallback. Everything the run writes stays in a folder of its own made there, through TMPDIR (fixtures/support.py
# takes its throwaway folders there); it removes that folder when it ends.
# Exit: 0 every test passed; 1 a test failed; 2 a usage error.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
COMPONENT="$(cd "$HERE/.." && pwd)"
usage() {
  echo "usage: test-index.sh --tmp <folder> [--only <name>]" >&2
  exit 2
}
tmp="" only=""
while [ $# -gt 0 ]; do
  case "$1" in
    --tmp)
      [ $# -ge 2 ] || usage
      tmp="$2"
      shift 2
      ;;
    --only)
      [ $# -ge 2 ] || usage
      only="$2"
      shift 2
      ;;
    --help | -h)
      sed -n '2,7p' "$0" | sed 's/^# \{0,1\}//'
      exit 0
      ;;
    *) usage ;;
  esac
done
[ -n "$tmp" ] || usage
[ -d "$tmp" ] || {
  echo "test-index.sh: --tmp $tmp: not a folder" >&2
  exit 2
}
TMP_ROOT="$(cd "$tmp" && pwd -P)"
case "$TMP_ROOT/" in
  "$(cd "$COMPONENT/.." && pwd -P)"/*)
    echo "test-index.sh: --tmp $tmp: inside the components' folder" >&2
    exit 2
    ;;
esac
WORK="$(mktemp -d "$TMP_ROOT/test-index.XXXXXX")" || exit 2
trap 'rm -rf "$WORK"' EXIT
export TMPDIR="$WORK/tmp"
mkdir -p "$TMPDIR"
# git never walks up out of the folder holding the run's folder: a git command in a folder of the tests that is no
# repository fails ("not a git repository") instead of reaching the repository holding it (fixtures/support.py also
# stops it at TMPDIR). Absolute and real, as git takes it.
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
