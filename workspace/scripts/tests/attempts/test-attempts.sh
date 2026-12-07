#!/usr/bin/env bash
# Scenarios of scripts/attempts.py end to end: a throwaway workspace (the script under scripts/) with a work folder in
# .work/clones/, each call a new process, as a new session would be. The items and works are invented (billing-api).
# Run: bash scripts/tests/attempts/test-attempts.sh [--only <test_name>]
# shellcheck disable=SC2319  # check reads the status of the test right before it, on purpose
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPTS="$(cd "$HERE/../.." && pwd)"
BASE="$(cd "$(mktemp -d "${TMPDIR:-/tmp}/attempts-tests.XXXXXX")" && pwd -P)"
trap 'rm -rf "$BASE"' EXIT
export LC_ALL=C
FAILED=0
COUNT=0
OUT=""
RC=0
CURRENT=""
W=""
WORK=2026-12-02-billing
ITEM=test_invoice_total

check() { # description, status (0 = ok)
  if [ "$2" -ne 0 ]; then
    FAILED=$((FAILED + 1))
    echo "FAIL $CURRENT: $1 (rc=$RC out=[$OUT])"
  fi
}
has() { case "$OUT" in *"$1"*) check "has [$1]" 0 ;; *) check "missing [$1]" 1 ;; esac; }
hasnt() { case "$OUT" in *"$1"*) check "unexpected [$1]" 1 ;; *) check "absent [$1]" 0 ;; esac; }
rc_is() { [ "$RC" -eq "$1" ]; check "rc $1" $?; }
eq() { [ "$2" = "$3" ]; check "$1: expected [$2] got [$3]" $?; }

# Runs the script from the workspace root, a new process each time.
at() {
  OUT="$(cd "$W" && timeout 20 python3 -I -B scripts/attempts.py "$@" 2>&1)"
  RC=$?
}

# Records a failed code attempt of ITEM at effort $1 with approach $2.
fail_at() {
  at record "$WORK" "$ITEM" --effort "$1" --cause "rounding of the tax" --approach "$2" --result failed
  rc_is 0
}

# Asserts that next (with the arguments after the expected step) prints step: $1 with exit code $2.
next_is() {
  local want="$1" code="$2"
  shift 2
  at next "$WORK" "$ITEM" "$@"
  eq "next $*" "step: $want" "$OUT"
  rc_is "$code"
}

# A throwaway workspace with the script and an empty work folder.
fixture() {
  W="$BASE/$CURRENT/ws"
  mkdir -p "$W/scripts" "$W/.work/clones/$WORK"
  cp "$SCRIPTS/attempts.py" "$W/scripts/"
}

test_the_climb_from_medium() {
  fixture
  next_is "continue at medium" 0
  fail_at medium "round each line"
  next_is "continue at medium" 0
  [ -f "$W/.work/clones/$WORK/attempts.json" ]; check "the counter file is written" $?
  [ ! -e "$W/.work/clones/$WORK/attempts.md" ]; check "no markdown counter" $?
  eq "it is the JSON counter" "1 medium failed" "$(python3 -I -c 'import json,sys
d = json.load(open(sys.argv[1]))
print(len(d["attempts"]), d["attempts"][0]["effort"], d["attempts"][0]["result"])' "$W/.work/clones/$WORK/attempts.json")"
  fail_at medium "round the total"
  next_is "subagent developer at high" 0
  fail_at high "use Decimal"
  next_is "subagent developer at high" 0
  fail_at high "banker's rounding"
  next_is "ask the human for xhigh" 0
  at grant "$WORK" "$ITEM" xhigh
  rc_is 0
  has "granted: $ITEM xhigh"
  next_is "continue at xhigh" 0
  fail_at xhigh "tax per invoice"
  next_is "continue at xhigh" 0
  fail_at xhigh "tax table lookup"
  next_is "stop: write ## Stopped" 3
  hasnt "max"
}

test_started_at_high_skips_the_subagent_step() {
  fixture
  next_is "continue at high" 0 --start high
  fail_at high "round each line"
  fail_at high "round the total"
  next_is "ask the human for xhigh" 0 --start high
  at grant "$WORK" "$ITEM" xhigh
  fail_at xhigh "use Decimal"
  fail_at xhigh "tax table lookup"
  next_is "stop: write ## Stopped" 3 --start high
}

test_a_human_given_xhigh_is_respected() {
  fixture
  next_is "continue at xhigh" 0 --start xhigh
  fail_at xhigh "round each line"
  next_is "continue at xhigh" 0 --start xhigh
  fail_at xhigh "round the total"
  next_is "stop: write ## Stopped" 3 --start xhigh
}

test_infrastructure_failures_are_not_counted() {
  fixture
  local class
  for class in infrastructure service-down resources contradictory; do
    at record "$WORK" "$ITEM" --effort medium --cause "the database was down" --approach "rerun" --result failed \
      --class "$class"
    rc_is 0
  done
  fail_at medium "round each line"
  next_is "continue at medium" 0
  at show "$WORK" "$ITEM"
  has "| $ITEM | medium | service-down | the database was down | rerun | failed |"
}

test_a_repeated_approach_is_refused() {
  fixture
  fail_at medium "Round each line"
  local before
  before="$(cat "$W/.work/clones/$WORK/attempts.json")"
  at record "$WORK" "$ITEM" --effort high --cause "other" --approach "  round   EACH line " --result failed
  rc_is 2
  has "approach already tried"
  eq "nothing more written" "$before" "$(cat "$W/.work/clones/$WORK/attempts.json")"
  at record "$WORK" test_tax_rate --effort medium --cause "c" --approach "round each line" --result failed
  rc_is 0
}

test_a_new_session_keeps_the_count() {
  fixture
  fail_at medium "round each line"
  # A second process, from another folder and with a fresh environment, reads the same file.
  OUT="$(cd / && env -i PATH="$PATH" python3 -I -B "$W/scripts/attempts.py" record "$WORK" "$ITEM" --effort medium \
    --cause "c" --approach "round the total" --result failed 2>&1)"
  RC=$?
  rc_is 0
  OUT="$(cd / && env -i PATH="$PATH" python3 -I -B "$W/scripts/attempts.py" next "$WORK" "$ITEM" 2>&1)"
  eq "the count of both sessions" "step: subagent developer at high" "$OUT"
}

test_a_fixed_item() {
  fixture
  fail_at medium "round each line"
  at record "$WORK" "$ITEM" --effort medium --cause "c" --approach "use Decimal" --result fixed
  rc_is 0
  next_is "fixed" 0
  at record "$WORK" "$ITEM" --effort medium --cause "c" --approach "another" --result failed
  rc_is 2
  has "already fixed"
  at grant "$WORK" "$ITEM" xhigh
  rc_is 2
}

test_a_deleted_work_folder_resets_the_counter() {
  fixture
  fail_at medium "round each line"
  fail_at medium "round the total"
  next_is "subagent developer at high" 0
  rm -rf "$W/.work/clones/$WORK"
  at next "$WORK" "$ITEM"
  rc_is 2
  has "no work folder"
  mkdir -p "$W/.work/clones/$WORK"
  next_is "continue at medium" 0
  fail_at medium "round each line"
  next_is "continue at medium" 0
}

test_max_is_refused() {
  fixture
  at record "$WORK" "$ITEM" --effort max --cause "c" --approach "a" --result failed
  rc_is 2
  has "max is never through the ladder"
  at next "$WORK" "$ITEM" --start max
  rc_is 2
  at grant "$WORK" "$ITEM" max
  rc_is 2
  [ ! -e "$W/.work/clones/$WORK/attempts.json" ]; check "nothing written" $?
}

test_refusals() {
  fixture
  at record nope "$ITEM" --effort medium --cause "c" --approach "a" --result failed
  rc_is 2
  has "no work folder .work/clones/nope"
  at record ../.. "$ITEM" --effort medium --cause "c" --approach "a" --result failed
  rc_is 2
  at record "$WORK" "$ITEM" --effort medium --cause "" --approach "a" --result failed
  rc_is 2
  has "--cause is empty"
  at record "$WORK" "$ITEM" --effort medium --cause "c" --approach "a" --result maybe
  rc_is 2
  at record "$WORK" "$ITEM" --effort medium --cause "c" --approach "a" --result failed --class flaky
  rc_is 2
  at record "$WORK" "$ITEM" --effort medium --cause "c"
  rc_is 2
  at grant "$WORK" "$ITEM" high
  rc_is 2
  [ ! -e "$W/.work/clones/$WORK/attempts.json" ]; check "nothing written" $?
  at grant "$WORK" "$ITEM" xhigh
  at grant "$WORK" "$ITEM" xhigh
  rc_is 2
  has "already granted"
}

test_show_prints_the_table() {
  fixture
  at show "$WORK"
  rc_is 0
  eq "no row" "attempts: none" "$OUT"
  fail_at medium "round each line"
  at record "$WORK" test_tax_rate --effort low --cause "c" --approach "a" --result failed
  at show "$WORK" "$ITEM"
  rc_is 0
  has "| Item | Effort | Class | Cause | Approach | Result |"
  has "| $ITEM | medium | code | rounding of the tax | round each line | failed |"
  hasnt "test_tax_rate"
  at show "$WORK"
  has "test_tax_rate"
}

test_a_pipe_and_a_line_break_stay_one_row() {
  fixture
  at record "$WORK" "a|b" --effort medium --cause $'tax | rate\nper line' --approach $'split\r\nthe | total' \
    --result failed
  rc_is 0
  has "recorded: a|b medium code failed"
  at show "$WORK"
  rc_is 0
  eq "one row" "3" "$(printf '%s\n' "$OUT" | wc -l | tr -d ' ')"
  has '| a\|b | medium | code | tax \| rate per line | split the \| total | failed |'
  at show "$WORK" "a|b"
  has 'tax \| rate per line'
  at record "$WORK" "a|b" --effort medium --cause "c" --approach "SPLIT the | total" --result failed
  rc_is 2
  has "approach already tried"
}

test_a_broken_counter_file_fails() {
  fixture
  local file="$W/.work/clones/$WORK/attempts.json" bad before
  for bad in '| Item | Effort |' '{"attempts": [' '[]' '{"attempts": {}}' '{"attempts": [], "x": 1}' \
    '{"attempts": [{"item": "i"}]}' \
    '{"attempts": [{"item": "i", "effort": "max", "class": "code", "cause": "c", "approach": "a", "result": "failed"}]}' \
    '{"attempts": [{"item": "i", "effort": "low", "class": "code", "cause": 1, "approach": "a", "result": "failed"}]}'; do
    printf '%s\n' "$bad" >"$file"
    before="$(cat "$file")"
    at next "$WORK" "$ITEM"
    rc_is 1
    has "attempts.json"
    at show "$WORK"
    rc_is 1
    at record "$WORK" "$ITEM" --effort medium --cause "c" --approach "a" --result failed
    rc_is 1
    at grant "$WORK" "$ITEM" xhigh
    rc_is 1
    eq "the broken file is unchanged" "$before" "$(cat "$file")"
  done
}

test_help_and_usage() {
  fixture
  at --help
  rc_is 0
  has "record <work> <item> --effort <effort> --cause <text> --approach <text>"
  has "next <work> <item> [--start <effort>]"
  has "grant <work> <item> xhigh"
  has "show <work> [<item>]"
  at
  rc_is 2
  at nope
  rc_is 2
}

only=""
[ "${1:-}" != "--only" ] || only="${2:-}"
tests="$(declare -F | awk '{print $3}' | grep '^test_')"
[ -z "$only" ] || tests="$only"
for t in $tests; do
  CURRENT="$t"
  "$t"
  COUNT=$((COUNT + 1))
done
if [ "$FAILED" -eq 0 ]; then echo "ok: $COUNT tests"; else echo "failed: $FAILED checks"; exit 1; fi
