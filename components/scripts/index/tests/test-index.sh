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

cd "$HERE"
if [ -n "$only" ]; then
  python3 -I -B -m unittest discover -s "$HERE" -p 'test_*.py' -k "$only"
else
  python3 -I -B -m unittest discover -s "$HERE" -p 'test_*.py'
fi
