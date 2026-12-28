#!/usr/bin/env bash
# The tests of execution-flow.py. Usage: bash test-execution-flow.sh --tmp <dir> [<Class>[.<test>]]...
# With names, only those (FreeText, Token.test_two_runs_do_not_mix). Everything it writes stays in a folder of its own
# inside <dir>, removed when it ends. It uses no git repository.
set -euo pipefail

usage() {
  sed -n '2,4s/^# //p' "${BASH_SOURCE[0]}"
  exit "$1"
}
[ "${1:-}" = "--help" ] && usage 0
[ "${1:-}" = "--tmp" ] && [ -n "${2:-}" ] || usage 2
mkdir -p "$2"
WORK="$(mktemp -d "$(cd "$2" && pwd)/test-execution-flow.XXXXXX")"
trap 'rm -rf "$WORK"' EXIT
shift 2

cd "$(dirname "${BASH_SOURCE[0]}")/tests"
export TMPDIR="$WORK" PYTHONDONTWRITEBYTECODE=1
names=("${@/#/test_machine.}")
[ "$#" -gt 0 ] || names=(test_machine)
python3 -m unittest "${names[@]}"
