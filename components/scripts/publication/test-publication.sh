#!/usr/bin/env bash
# Scenarios of publication.py on one throwaway repository (billing-api) with a throwaway bare remote, developer, qa
# and main on its remote, a changelog and two plans (one passes, one fails): built once and marked by repo-marks
# (../repo-marks/pair.sh), each case starts from them brought back by git, runs the script and checks what it printed,
# its exit code, and what the remote and the repository hold after it.
# Everything it writes stays in ./tmp/ of the product (the folder above ./publication/): its repositories, the store of
# their mark, and the temporary folders of the tool, through TMPDIR. It removes its folder there when it ends.
# The cases are in ./tests/, one file per group sourced in order below, their helpers in ./tests/helpers.sh.
# Usage: bash publication/test-publication.sh
# shellcheck source-path=SCRIPTDIR
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TOOL="$HERE/publication.py"
# shellcheck source=../repo-marks/pair.sh
. "$HERE/../repo-marks/pair.sh"
TMP_ROOT="$(cd "$HERE/.." && pwd)/tmp"
mkdir -p "$TMP_ROOT" || exit 2
WORK="$(mktemp -d "$TMP_ROOT/test-publication.XXXXXX")" || exit 2
trap 'rm -rf "$WORK"' EXIT
export TMPDIR="$WORK/tmp"
mkdir -p "$TMPDIR"
# git never walks up out of the folder holding the run's folder: a git command in a folder of the run that is no
# repository fails ("not a git repository") instead of reaching the repository holding it. Absolute and real, as git
# takes it. No global or system configuration is read or written (below).
GIT_CEILING_DIRECTORIES="$(cd "$TMP_ROOT" && pwd -P)"
export GIT_CEILING_DIRECTORIES
# A signal stops the run between two of its commands, and first ends the tests it started in the background (each
# with what it runs): no test still writes when the EXIT trap removes the run's folder.
stop() {
  trap - INT TERM HUP
  local job
  for job in $(jobs -p); do kill -TERM -- "-$job" 2>/dev/null || kill -TERM "$job" 2>/dev/null || true; done
  wait || true
  exit "$1"
}
trap 'stop 130' INT
trap 'stop 143' TERM
trap 'stop 129' HUP
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 GIT_TERMINAL_PROMPT=0 LC_ALL=C
export GIT_AUTHOR_NAME=Test GIT_AUTHOR_EMAIL=test@example.com GIT_COMMITTER_NAME=Test
export GIT_COMMITTER_EMAIL=test@example.com
fails=0
passes=0

# shellcheck source=tests/helpers.sh
. "$HERE/tests/helpers.sh"
# shellcheck source=tests/basics.sh
. "$HERE/tests/basics.sh"
# shellcheck source=tests/atomic.sh
. "$HERE/tests/atomic.sh"
# shellcheck source=tests/check-lock-log.sh
. "$HERE/tests/check-lock-log.sh"
# shellcheck source=tests/order.sh
. "$HERE/tests/order.sh"
# shellcheck source=tests/tags-merges.sh
. "$HERE/tests/tags-merges.sh"
# shellcheck source=tests/ref.sh
. "$HERE/tests/ref.sh"
# shellcheck source=tests/pull-requests.sh
. "$HERE/tests/pull-requests.sh"
# shellcheck source=tests/adopt-follow-local.sh
. "$HERE/tests/adopt-follow-local.sh"
# shellcheck source=tests/close-join.sh
. "$HERE/tests/close-join.sh"
# shellcheck source=tests/local.sh
. "$HERE/tests/local.sh"
# shellcheck source=tests/descent-down-program.sh
. "$HERE/tests/descent-down-program.sh"

echo "passed: $passes  failed: $fails"
[ "$fails" -eq 0 ]
