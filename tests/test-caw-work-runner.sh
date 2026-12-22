#!/usr/bin/env bash
# Tests of the runner of tests/test-caw-work.sh (its scenarios in parallel, --jobs, --only repeated): planted scenarios
# in a throwaway copy of the suite, inserted before its runner; the suite itself is never changed or run whole.
# Run: bash tests/test-caw-work-runner.sh
# check takes the status of the test right before it on purpose: SC2319 does not apply. The planted scenarios are code
# for the copy, expanded there: SC2016 does not apply.
# shellcheck disable=SC2016,SC2319
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
D="$(cd "$(mktemp -d)" && pwd -P)"
# The planted sleeper has a duration of its own, so only its command is looked for or stopped.
SLEEPER='^sleep 31\.4159$'
trap 'pkill -f "$SLEEPER" 2>/dev/null; rm -rf "$D"' EXIT
FAILED=0
OUT=""
RC=0

check() { # description, status (0 = ok)
  if [ "$2" -ne 0 ]; then
    FAILED=$((FAILED + 1))
    echo "FAIL $1 (rc=$RC out=[$OUT])"
  fi
}

PLANTED='
test_zz_a_slow() { sleep 1; echo "line of a_slow"; }
test_zz_b_quick() { echo "line of b_quick"; }
test_zz_fail() { echo "line of fail"; check "planted failure" 1; }
test_zz_exit() { echo "line of exit"; exit 3; }
test_zz_killed() { echo "line of killed"; sh -c "kill -KILL \$PPID"; }
pair() { : >"$SUITE_DIR/pair.$1"; local n=0; while [ ! -f "$SUITE_DIR/pair.$2" ] && [ "$n" -lt 25 ]; do sleep 0.2; n=$((n + 1)); done; [ -f "$SUITE_DIR/pair.$2" ]; check "$1 beside $2" $?; }
test_zz_pair_a() { pair a b; }
test_zz_pair_b() { pair b a; }
own() { printf "%s\n" "$1" >"$BASE/home"; sleep 1; eq "own BASE" "$1" "$(cat "$BASE/home")"; }
test_zz_base_1() { own one; }
test_zz_base_2() { own two; }
test_zz_sleeper() { sleep 31.4159; }
'
mkdir -p "$D/tests"
awk -v p="$PLANTED" '/^usage\(\) \{$/ && !done { print p; done = 1 } { print }' "$HERE/test-caw-work.sh" >"$D/tests/test-caw-work.sh"
grep -q '^test_zz_sleeper()' "$D/tests/test-caw-work.sh"
check "the scenarios planted before the runner" $?

suite() {
  OUT="$(bash "$D/tests/test-caw-work.sh" "$@" 2>&1)"
  RC=$?
}

# The suite with a deadline of 60 s, portable (macOS has no timeout): past it, it is stopped and RC is 124.
suite_by_deadline() {
  local pid n=0
  bash "$D/tests/test-caw-work.sh" "$@" >"$D/deadline.out" 2>&1 &
  pid=$!
  while kill -0 "$pid" 2>/dev/null && [ "$n" -lt 600 ]; do
    sleep 0.1
    n=$((n + 1))
  done
  if kill -0 "$pid" 2>/dev/null; then
    kill -TERM "$pid"
    wait "$pid" 2>/dev/null
    RC=124
  else
    wait "$pid"
    RC=$?
  fi
  OUT="$(cat "$D/deadline.out")"
}

# The lines of each scenario together, in the order of their names, whatever order they end in; the same with one job.
suite --only test_zz_a_slow --only test_zz_b_quick
[ "$RC" -eq 0 ] && [ "$OUT" = "$(printf '%s\n' 'line of a_slow' 'line of b_quick' 'ok: 2 tests')" ]
check "the order of the names in parallel" $?
parallel="$OUT"
suite --only test_zz_a_slow --only test_zz_b_quick --jobs 1
[ "$OUT" = "$parallel" ]
check "the same lines with --jobs 1" $?

# At the same time: the pair passes only beside each other, with the default and --jobs 2; --jobs 1 fails it.
# The default is the processors of the machine: on one, it runs them one after another.
if [ "$(getconf _NPROCESSORS_ONLN 2>/dev/null || echo 1)" -ge 2 ]; then
  suite --only test_zz_pair_a --only test_zz_pair_b
  [ "$RC" -eq 0 ]
  check "the default runs them at the same time" $?
fi
suite --only test_zz_pair_a --only test_zz_pair_b --jobs 2
[ "$RC" -eq 0 ]
check "--jobs 2 runs them at the same time" $?
suite --only test_zz_pair_a --only test_zz_pair_b --jobs 1
[ "$RC" -eq 1 ] && case "$OUT" in *"failed: 1 checks"*) true ;; *) false ;; esac
check "--jobs 1 runs them one after another" $?

# Each scenario its own BASE: the same fixed name, written at the same time, never shared.
suite --only test_zz_base_1 --only test_zz_base_2
[ "$RC" -eq 0 ]
check "each scenario its own BASE" $?

# A failure and an exit stop none: every scenario runs and prints, the failed checks add up, exit 1.
suite --only test_zz_b_quick --only test_zz_fail --only test_zz_exit --only test_zz_a_slow
[ "$RC" -eq 1 ] && [ "$OUT" = "$(printf '%s\n' 'line of a_slow' 'line of b_quick' 'line of exit' \
  'FAIL test_zz_exit: the scenario exited before its end (rc=3)' 'line of fail' \
  'FAIL test_zz_fail: planted failure (rc=0 out=[])' 'failed: 2 checks')" ]
check "a failure and an exit, every scenario printed" $?

# A scenario killed outright (SIGKILL, no EXIT trap) ends the suite all the same, counted as one failed check.
suite_by_deadline --only test_zz_killed --only test_zz_b_quick
[ "$RC" -eq 1 ] && case "$OUT" in *"line of b_quick"*"line of killed"*"FAIL test_zz_killed: the scenario was killed before its end"*"failed: 1 checks") true ;; *) false ;; esac
check "a scenario killed outright ends the suite, counted" $?

# An --only with no name or with more than one in it is a usage error, never a run of no scenario.
suite --only ''
[ "$RC" -eq 2 ]
check "--only with no name exits 2" $?
suite --only "test_zz_a_slow test_zz_b_quick"
[ "$RC" -eq 2 ]
check "--only with two names in one exits 2" $?

# A suite stopped (TERM) leaves no command of its scenarios running.
bash "$D/tests/test-caw-work.sh" --only test_zz_sleeper >/dev/null 2>&1 &
pid=$!
n=0
while ! pgrep -f "$SLEEPER" >/dev/null && [ "$n" -lt 50 ]; do
  sleep 0.1
  n=$((n + 1))
done
pgrep -f "$SLEEPER" >/dev/null
check "the planted sleeper started" $?
kill -TERM "$pid"
wait "$pid" 2>/dev/null
sleep 0.5
! pgrep -f "$SLEEPER" >/dev/null
check "a stopped suite leaves no command running" $?

if [ "$FAILED" -eq 0 ]; then echo "ok: the runner of test-caw-work.sh"; else echo "failed: $FAILED checks"; exit 1; fi
