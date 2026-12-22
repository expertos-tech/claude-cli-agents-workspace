#!/usr/bin/env bash
# The tests of the index (index/): each index/tests/test_<module>.py, on throwaway repositories with invented data, in
# TMPDIR when it is set, else in the product's ./tmp/. Run: bash index/tests/test-index.sh [--only <name>]
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
only=""
case "${1:-}" in
  "") ;;
  --only) [ $# -eq 2 ] || { echo "usage: test-index.sh [--only <name>]" >&2; exit 2; }; only="$2" ;;
  --help | -h) sed -n '2,3p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
  *) echo "usage: test-index.sh [--only <name>]" >&2; exit 2 ;;
esac

# git never walks up out of the folder holding the throwaway folders (TMPDIR, else the product's ./tmp/, as
# fixtures/support.py also sets): a git command in a folder of the tests that is no repository fails ("not a git
# repository") instead of reaching the repository holding it. Absolute and real, as git takes it.
TMP_ROOT="${TMPDIR:-$(cd "$HERE/../.." && pwd)/tmp}"
mkdir -p "$TMP_ROOT"
GIT_CEILING_DIRECTORIES="$(cd "$TMP_ROOT" && pwd -P)"
export GIT_CEILING_DIRECTORIES
# A signal ends the tests first: they run in a process group of their own (set -m), ended whole, with every git
# they run, before the runner exits.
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
