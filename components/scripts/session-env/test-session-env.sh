#!/usr/bin/env bash
# Scenarios of session-env.py in throwaway folders: each builds a facade (an executable git) and an environment file,
# runs the script and checks what it printed, what the file holds and its exit code; then its query, with invented
# variables (ACME_*) and programs of a fixed exit.
# Usage: bash test-session-env.sh --tmp <folder>
# --tmp <folder>: an existing folder outside the components' folder (the folder above ./session-env/), required,
# with no fallback. Everything the run writes stays in a folder of its own made there, its temporary folders
# through TMPDIR too; it removes that folder when it ends.
# Exit: 0 every case passed; 1 a case failed; 2 a usage error.
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TOOL="$HERE/session-env.py"
usage() {
  echo "usage: test-session-env.sh --tmp <folder>" >&2
  exit 2
}
tmp=""
while [ $# -gt 0 ]; do
  case "$1" in
    --tmp)
      [ $# -ge 2 ] || usage
      tmp="$2"
      shift 2
      ;;
    --help | -h)
      sed -n '2,9p' "$0" | sed 's/^# \{0,1\}//'
      exit 0
      ;;
    *) usage ;;
  esac
done
[ -n "$tmp" ] || usage
[ -d "$tmp" ] || {
  echo "test-session-env.sh: --tmp $tmp: not a folder" >&2
  exit 2
}
TMP_ROOT="$(cd "$tmp" && pwd -P)"
case "$TMP_ROOT/" in
  "$(cd "$HERE/.." && pwd -P)"/*)
    echo "test-session-env.sh: --tmp $tmp: inside the components' folder" >&2
    exit 2
    ;;
esac
WORK="$(mktemp -d "$TMP_ROOT/test-session-env.XXXXXX")" || exit 2
trap 'rm -rf "$WORK"' EXIT
export TMPDIR="$WORK/tmp"
mkdir -p "$TMPDIR"
# git never walks up out of the folder holding the run's folder: a git command in a folder of the run that is no
# repository fails ("not a git repository") instead of reaching the repository holding it; no global or system
# configuration is read or written. Absolute and real, as git takes it.
GIT_CEILING_DIRECTORIES="$TMP_ROOT"
export GIT_CEILING_DIRECTORIES GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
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
fails=0
passes=0

ok() { passes=$((passes + 1)); }
bad() {
  fails=$((fails + 1))
  echo "FAIL [$CASE] $1"
}
has() { if grep -qF -- "$1" <<<"$OUT"; then ok; else bad "missing: $1"; fi; }
rc_is() { if [ "$RC" -eq "$1" ]; then ok; else bad "exit $RC, want $1"; fi; }
file_is() { if [ "$(cat "$1")" = "$2" ]; then ok; else bad "$1 holds: $(cat "$1")"; fi; }
absent() { if [ -e "$1" ]; then bad "written: $1"; else ok; fi; }
run() {
  OUT="$(python3 -I -B "$TOOL" "$@" 2>&1)"
  RC=$?
}

# A fresh case: a folder with a facade holding an executable git that names itself, and no environment file yet.
fresh() {
  D="$WORK/$1"
  F="$D/facade"
  E="$D/session/env"
  mkdir -p "$F" "$D/session"
  printf '#!/bin/sh\necho "acme facade git $*"\n' >"$F/git"
  chmod +x "$F/git"
}

CASE=writes-the-line-and-the-facade-comes-first
fresh a
run --facade "$F" --env-file "$E"
rc_is 0
has "written: $E: export PATH=$F:\"\$PATH\""
file_is "$E" "export PATH=$F:\"\$PATH\""
OUT="$(env -i PATH=/usr/bin:/bin bash -c ". '$E'; git status")"
has "acme facade git status"

CASE=once-per-environment-file
fresh b
run --facade "$F" --env-file "$E"
run --facade "$F" --env-file "$E"
rc_is 0
has "already: $E: export PATH=$F:\"\$PATH\""
if [ "$(grep -c facade "$E")" -eq 1 ]; then ok; else bad "the line is written more than once"; fi

CASE=keeps-what-the-file-holds
fresh c
printf 'export BILLING_API=1' >"$E"
run --facade "$F" --env-file "$E"
rc_is 0
file_is "$E" "export BILLING_API=1
export PATH=$F:\"\$PATH\""

CASE=another-environment-file-gets-its-own-line
fresh d
run --facade "$F" --env-file "$E"
run --facade "$F" --env-file "$D/session/env2"
rc_is 0
has "written: $D/session/env2"

CASE=facade-missing-writes-nothing
fresh e
run --facade "$D/no-facade" --env-file "$E"
rc_is 1
has "refused: the facade $D/no-facade is not a folder: nothing written"
absent "$E"
rm "$F/git"
run --facade "$F" --env-file "$E"
rc_is 1
has "holds no executable git"
absent "$E"
printf '#!/bin/sh\n' >"$F/git"
chmod -x "$F/git"
run --facade "$F" --env-file "$E"
rc_is 1
absent "$E"

CASE=never-a-shell-profile
fresh f
for name in .bashrc .profile .zshrc .bash_profile; do
  run --facade "$F" --env-file "$D/$name"
  rc_is 1
  has "is a shell profile"
  absent "$D/$name"
done
: >"$D/.zshenv"
ln -s "$D/.zshenv" "$E"
run --facade "$F" --env-file "$E"
rc_is 1
file_is "$D/.zshenv" ""

CASE=dry-run-writes-nothing
fresh g
run --facade "$F" --env-file "$E" --dry-run
rc_is 0
has "would write: $E: export PATH=$F:\"\$PATH\""
absent "$E"

CASE=a-path-with-a-space-is-quoted
fresh "h h"
run --facade "$F" --env-file "$E"
rc_is 0
OUT="$(env -i PATH=/usr/bin:/bin bash -c ". '$E'; git log")"
has "acme facade git log"

CASE=deterministic
fresh i
run --facade "$F" --env-file "$E" --dry-run
first="$OUT"
run --facade "$F" --env-file "$E" --dry-run
if [ "$first" = "$OUT" ]; then ok; else bad "two runs differ"; fi

CASE=usage-errors
fresh j
run --facade "$F"
rc_is 2
run --facade "$F" --env-file ""
rc_is 2
has "--env-file is missing or empty"
run --facade facade --env-file "$E"
rc_is 2
has "--facade is not an absolute path"
run --facade "$F" --env-file "$D/no-folder/env"
rc_is 2
has "does not exist"
mkdir "$D/a-folder"
run --facade "$F" --env-file "$D/a-folder"
rc_is 2
run --facade "$F" --env-file "$E" --unknown
rc_is 2
absent "$E"
run --help
rc_is 0
has "Usage:"

# The query: run in an environment holding only PATH and the variables a case gives (env -i), so no variable of the
# machine changes its answer.
hasnt() { if grep -qF -- "$1" <<<"$OUT"; then bad "unexpected: $1"; else ok; fi; }
query() {
  OUT="$(env -i PATH=/usr/bin:/bin "${QENV[@]}" python3 -I -B "$TOOL" query "$@" 2>&1)"
  RC=$?
}
QENV=()
P="$WORK/programs"
mkdir -p "$P"
printf '#!/bin/sh\nexit 0\n' >"$P/exit0"
printf '#!/bin/sh\nexit 1\n' >"$P/exit1"
printf '#!/bin/sh\nexit 3\n' >"$P/exit3"
printf '#!/bin/sh\necho ran >"%s/ran"\nexit 1\n' "$P" >"$P/marks"
chmod +x "$P/exit0" "$P/exit1" "$P/exit3" "$P/marks"

CASE=query-variable-unset-program-exits-0-runs
query --env ACME_SESSION --program "$P/exit0"
rc_is 0
has "runs: $P/exit0 exited 0"
query --env ACME_SESSION --program "$P/exit3"
rc_is 0
QENV=(ACME_SESSION=)
query --env ACME_SESSION --program "$P/exit0"
rc_is 0
QENV=()

CASE=query-variable-unset-program-exits-1-no-session
query --env ACME_SESSION --program "$P/exit1"
rc_is 1
has "no session: $P/exit1 exited 1"
query --program -- sh -c 'exit 1'
rc_is 1
has "no session: sh -c 'exit 1' exited 1"
query --env ACME_SESSION
rc_is 1
has "no session: ACME_SESSION is not set"

CASE=query-program-missing-runs
query --env ACME_SESSION --program "$P/no-such-program"
rc_is 0
has "runs: $P/no-such-program cannot run"
printf '#!/bin/sh\nexit 1\n' >"$P/not-executable"
query --program "$P/not-executable"
rc_is 0

CASE=query-variable-set-runs-whatever-the-program
QENV=(ACME_SESSION=1)
query --env ACME_SESSION --program "$P/marks"
rc_is 0
has "runs: ACME_SESSION is set"
absent "$P/ran"
query --env ACME_SESSION
rc_is 0
QENV=()

CASE=query-valid-id-printed
for id in a 0 billing-api.7_x "$(head -c 128 /dev/zero | tr '\0' a)"; do
  QENV=(ACME_SESSION_ID="$id")
  query --id-env ACME_SESSION_ID
  rc_is 0
  if [ "$OUT" = "$id" ]; then ok; else bad "printed: $OUT"; fi
done
QENV=()

CASE=query-invalid-id-refused
for id in a/b .acme -acme 'a b' "$(head -c 129 /dev/zero | tr '\0' a)"; do
  QENV=(ACME_SESSION_ID="$id")
  query --id-env ACME_SESSION_ID
  rc_is 1
  has "refused: ACME_SESSION_ID is not a session id"
done
QENV=(ACME_SESSION_ID=)
query --id-env ACME_SESSION_ID
rc_is 1
has "refused: ACME_SESSION_ID is not set"
QENV=()
query --id-env ACME_SESSION_ID
rc_is 1
has "refused: ACME_SESSION_ID is not set"

CASE=query-usage-errors
query
rc_is 2
has "give --env, --program or --id-env"
query --env 1ACME
rc_is 2
has "--env is not a variable name"
query --id-env 'ACME-ID'
rc_is 2
query --env
rc_is 2
query --program
rc_is 2
has "--program has no argv"
query --id-env ACME_SESSION_ID --env ACME_SESSION
rc_is 2
query --id-env ACME_SESSION_ID --program "$P/exit0"
rc_is 2
query --unknown
rc_is 2
query --help
rc_is 0
has "query --id-env <VAR>"

CASE=query-reads-no-variable-it-was-not-given
QENV=(CLAUDECODE=1 CLAUDE_CODE_SESSION_ID=acme-1 SESSION_ID=acme-2 AIWP_SESSION=1 ACME_OTHER=1)
query --env ACME_SESSION --program "$P/exit1"
rc_is 1
query --env ACME_SESSION
rc_is 1
query --id-env ACME_SESSION_ID
rc_is 1
hasnt "acme-1"
hasnt "acme-2"
QENV=(ACME_OTHER=acme-3 ACME_SESSION_ID=acme-4)
query --id-env ACME_SESSION_ID
rc_is 0
if [ "$OUT" = "acme-4" ]; then ok; else bad "printed: $OUT"; fi
QENV=()

echo "passed: $passes  failed: $fails"
[ "$fails" -eq 0 ]
