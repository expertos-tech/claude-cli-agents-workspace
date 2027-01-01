#!/usr/bin/env bash
# The tests of execution-flow. Usage: bash test-execution-flow.sh --tmp <folder> [<module>[.<Class>[.<test>]]]...
# --tmp <folder>: an existing folder outside the components' folder (the folder above ./execution-flow/), required, with
# no fallback. Everything the run writes stays in a folder of its own made there, removed when it ends.
# With names, only those: test_outside, test_machine.Token.test_two_runs_do_not_mix.
# Exit: 0 every case passed; 1 a case failed; 2 a usage error.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
usage() {
  sed -n '2,6s/^# //p' "${BASH_SOURCE[0]}"
  exit "$1"
}
[ "${1:-}" = "--help" ] && usage 0
{ [ "${1:-}" = "--tmp" ] && [ -d "${2:-}" ]; } || usage 2 >&2
TMP_ROOT="$(cd "$2" && pwd -P)"
shift 2
case "$TMP_ROOT/" in
  "$(dirname "$HERE")"/*)
    echo "test-execution-flow.sh: --tmp $TMP_ROOT: inside the components' folder" >&2
    exit 2
    ;;
esac
WORK="$(mktemp -d "$TMP_ROOT/test-execution-flow.XXXXXX")"
trap 'rm -rf "$WORK"' EXIT

cd "$HERE/tests"
export TMPDIR="$WORK" PYTHONDONTWRITEBYTECODE=1
export GIT_CEILING_DIRECTORIES="$TMP_ROOT" GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
[ "$#" -gt 0 ] || set -- test_asks test_machine test_outside test_tests test_workspace
python3 -m unittest "$@"
