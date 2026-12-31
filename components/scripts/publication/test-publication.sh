#!/usr/bin/env bash
# Scenarios of publication.py on one throwaway repository (billing-api) with a throwaway bare remote, developer, qa
# and main on its remote, a changelog and two plans (one passes, one fails): built once and marked by repo-marks
# (../repo-marks/pair.sh), each case starts from them brought back by git, runs the script and checks what it printed,
# its exit code, and what the remote and the repository hold after it.
# The cases are in ./tests/, one file per group sourced in order below, their helpers in ./tests/helpers.sh.
# Usage: bash publication/test-publication.sh --tmp <folder> [--only <group>]...
# --tmp <folder>: an existing folder outside the components' folder (the folder above ./publication/), required, with
# no fallback. Everything the run writes stays in a folder of its own made there: its repositories, the store of their
# mark, and the temporary folders of the tool, through TMPDIR. It removes that folder when it ends.
# --only <group>: the cases of ./tests/<group>.sh alone (ref, pull-requests...), repeatable; groups given to runs apart
# run side by side, each run in its own folder.
# Exit: 0 every case passed; 1 a case failed; 2 a usage error.
# shellcheck source-path=SCRIPTDIR
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TOOL="$HERE/publication.py"
usage() {
  echo "usage: test-publication.sh --tmp <folder> [--only <group>]..." >&2
  exit 2
}
tmp="" only=" "
while [ $# -gt 0 ]; do
  case "$1" in
    --tmp)
      [ $# -ge 2 ] || usage
      tmp="$2"
      shift 2
      ;;
    --only)
      [ $# -ge 2 ] || usage
      case "$2" in helpers | */*) usage ;; esac
      [ -f "$HERE/tests/$2.sh" ] || usage
      only="$only$2 "
      shift 2
      ;;
    --help | -h)
      sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'
      exit 0
      ;;
    *) usage ;;
  esac
done
[ -n "$tmp" ] || usage
[ -d "$tmp" ] || {
  echo "test-publication.sh: --tmp $tmp: not a folder" >&2
  exit 2
}
TMP_ROOT="$(cd "$tmp" && pwd -P)"
case "$TMP_ROOT/" in
  "$(cd "$HERE/.." && pwd -P)"/*)
    echo "test-publication.sh: --tmp $tmp: inside the components' folder" >&2
    exit 2
    ;;
esac
# shellcheck source=../repo-marks/pair.sh
. "$HERE/../repo-marks/pair.sh"
WORK="$(mktemp -d "$TMP_ROOT/test-publication.XXXXXX")" || exit 2
trap 'rm -rf "$WORK"' EXIT
export TMPDIR="$WORK/tmp"
mkdir -p "$TMPDIR"
# git never walks up out of the folder holding the run's folder: a git command in a folder of the run that is no
# repository fails ("not a git repository") instead of reaching the repository holding it. Absolute and real, as git
# takes it. No global or system configuration is read or written (below).
GIT_CEILING_DIRECTORIES="$TMP_ROOT"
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
# Whether a group of cases runs: every one, or those --only names.
runs() { [ "$only" = " " ] || case "$only" in *" $1 "*) ;; *) return 1 ;; esac; }
# shellcheck source=tests/basics.sh
! runs basics || . "$HERE/tests/basics.sh"
# shellcheck source=tests/atomic.sh
! runs atomic || . "$HERE/tests/atomic.sh"
# shellcheck source=tests/check-lock-log.sh
! runs check-lock-log || . "$HERE/tests/check-lock-log.sh"
# shellcheck source=tests/order.sh
! runs order || . "$HERE/tests/order.sh"
# shellcheck source=tests/tags-merges.sh
! runs tags-merges || . "$HERE/tests/tags-merges.sh"
# shellcheck source=tests/ref.sh
! runs ref || . "$HERE/tests/ref.sh"
# shellcheck source=tests/pull-requests.sh
! runs pull-requests || . "$HERE/tests/pull-requests.sh"
# shellcheck source=tests/adopt-follow-local.sh
! runs adopt-follow-local || . "$HERE/tests/adopt-follow-local.sh"
# shellcheck source=tests/close-join.sh
! runs close-join || . "$HERE/tests/close-join.sh"
# shellcheck source=tests/local.sh
! runs local || . "$HERE/tests/local.sh"
# shellcheck source=tests/descent-down-program.sh
! runs descent-down-program || . "$HERE/tests/descent-down-program.sh"

echo "passed: $passes  failed: $fails"
[ "$fails" -eq 0 ]
