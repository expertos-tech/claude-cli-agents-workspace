#!/usr/bin/env bash
# Scenarios of scripts/index.py end to end: a throwaway workspace (the script and its schema under scripts/) with a
# data root custom/, each call a new process, as a session would run it. The requests and plans are invented
# (billing-api, invoice-export). The logic is unit-tested in-process in scripts/tests/test_index.py.
# Run: bash scripts/tests/index/test-index.sh [--only <test_name>]
# shellcheck disable=SC2319  # check reads the status of the test right before it, on purpose
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPTS="$(cd "$HERE/../.." && pwd)"
BASE="$(cd "$(mktemp -d "${TMPDIR:-/tmp}/index-tests.XXXXXX")" && pwd -P)"
trap 'rm -rf "$BASE"' EXIT
export LC_ALL=C AIWP_INDEX_NOW=2026-12-06T10:00:00Z
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.com GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.com
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE
FAILED=0
COUNT=0
OUT=""
RC=0
CURRENT=""
W=""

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
exists() { [ -f "$W/$1" ]; check "file $1" $?; }
gone() { [ ! -e "$W/$1" ]; check "no file $1" $?; }

# Runs the script from the workspace root on custom/, a new process each time.
ix() {
  OUT="$(cd "$W" && timeout 20 python3 -I -B scripts/index.py --root custom "$@" 2>&1)"
  RC=$?
}

# A throwaway workspace with the script, its schema and an empty custom/.
fixture() {
  W="$BASE/$CURRENT/ws"
  mkdir -p "$W/scripts" "$W/custom/requests/to-do" "$W/custom/plans/planning"
  cp "$SCRIPTS/index.py" "$SCRIPTS/index.schema.json" "$W/scripts/"
}

# Writes a request file in to-do/ and adds it; extra arguments are fields.
request() {
  local name="$1"
  shift
  printf '# %s\n' "$name" >"$W/custom/requests/to-do/$name.md"
  ix add request "$name" "summary=the $name request" "$@"
  rc_is 0
}

test_queries() {
  fixture
  request invoice-export ready=true focus=billing 'keywords=["csv","ledger"]'
  request invoice-pdf ready=true focus=billing 'after=[{"name":"invoice-export","order":"required"}]'
  request tax-rates ready=true focus=tax priority=high
  printf '# plan\n\nThe billing exports as CSV.\n' >"$W/custom/plans/planning/billing.md"
  ix add plan billing summary="Billing exports"
  rc_is 0
  ix list
  rc_is 0
  eq "list" "plan:billing  planning  custom/plans/planning/billing.md  Billing exports
request:invoice-export  to-do  custom/requests/to-do/invoice-export.md  the invoice-export request
request:invoice-pdf  to-do  custom/requests/to-do/invoice-pdf.md  the invoice-pdf request
request:tax-rates  to-do  custom/requests/to-do/tax-rates.md  the tax-rates request" "$OUT"
  ix show invoice-export.md
  has "path: custom/requests/to-do/invoice-export.md"
  has 'keywords: ["csv", "ledger"]'
  has $'---\n# invoice-export'
  ix find LEDGER
  eq "find" "request:invoice-export  to-do  custom/requests/to-do/invoice-export.md  the invoice-export request" "$OUT"
  ix find csv billing
  has "no match in name, summary or keywords"
  has "plan:billing  planning"
  has "    3: The billing exports as CSV."
  ix next
  eq "next per group" "billing  request:invoice-export  to-do  custom/requests/to-do/invoice-export.md  the invoice-export request
tax  request:tax-rates  to-do  custom/requests/to-do/tax-rates.md  the tax-rates request" "$OUT"
  ix move invoice-export dev
  ix next billing --all
  eq "the required one satisfied" "billing  request:invoice-pdf  to-do  custom/requests/to-do/invoice-pdf.md  the invoice-pdf request" "$OUT"
}

test_move_and_refusal() {
  fixture
  request invoice-export ready=true
  ix move invoice-export doing
  rc_is 0
  has "moved: request:invoice-export to-do -> doing custom/requests/doing/invoice-export.md"
  exists custom/requests/doing/invoice-export.md
  gone custom/requests/to-do/invoice-export.md
  ix show invoice-export
  has "status: doing"
  has "since: 2026-12-06"
  has '"from": "to-do", "to": "doing"'
  local before
  before="$(cat "$W/custom/requests/index.json")"
  ix move invoice-export qa
  rc_is 1
  has "cannot go from doing to qa; allowed: to-do, dev"
  eq "the index byte-identical" "$before" "$(cat "$W/custom/requests/index.json")"
  exists custom/requests/doing/invoice-export.md
  ix check
  rc_is 0
  eq "check" "OK" "$OUT"
}

test_an_interrupted_move_completes() {
  fixture
  request invoice-export
  # The file moved, the index not written: the same move writes the index, once.
  mkdir -p "$W/custom/requests/dev"
  mv "$W/custom/requests/to-do/invoice-export.md" "$W/custom/requests/dev/"
  ix check
  rc_is 1
  ix move invoice-export dev
  rc_is 0
  ix history invoice-export
  eq "one entry per change" "2026-12-06T10:00:00Z  status  - -> to-do
2026-12-06T10:00:00Z  status  to-do -> dev" "$OUT"
  # The index written, the file not moved: the same move moves the file.
  ix move invoice-export qa
  mv "$W/custom/requests/qa/invoice-export.md" "$W/custom/requests/dev/"
  ix move invoice-export qa
  rc_is 0
  has "completed: request:invoice-export file moved to custom/requests/qa/invoice-export.md"
  ix move invoice-export qa
  has "already: request:invoice-export qa"
  ix history invoice-export
  eq "no duplicated entry" "3" "$(printf '%s\n' "$OUT" | wc -l | tr -d ' ')"
  ix check
  eq "check" "OK" "$OUT"
}

test_drop_with_substitute() {
  fixture
  request invoice-export
  request invoice-v2 'after=[{"name":"invoice-export"}]'
  request invoice-pdf 'after=[{"name":"invoice-export","order":"required"}]' 'notWith=["invoice-export"]'
  ix drop invoice-export --reason "absorbed" --by invoice-v2
  rc_is 0
  has "dropped: request:invoice-export to-do -> dropped custom/archive/dropped/invoice-export.md"
  has "referenced by: request:invoice-pdf (after), now invoice-v2"
  exists custom/archive/dropped/invoice-export.md
  ix show invoice-pdf
  has 'after: [{"name": "invoice-v2", "order": "required"}]'
  has 'notWith: ["invoice-v2"]'
  ix show invoice-v2
  has 'after: []'
  ix list --archive --status dropped
  has "request:invoice-export  dropped  custom/archive/dropped/invoice-export.md"
  ix drop invoice-export
  rc_is 0
  has "already"
}

test_archive() {
  fixture
  request invoice-export
  ix move invoice-export dev
  ix move invoice-export qa
  ix move invoice-export main
  ix archive
  eq "too recent" "nothing to archive" "$OUT"
  AIWP_INDEX_NOW=2026-12-14T10:00:00Z ix archive --requests
  rc_is 0
  eq "archived" "archived: request:invoice-export custom/archive/requests/invoice-export.md" "$OUT"
  exists custom/archive/requests/invoice-export.md
  ix list
  eq "out of the list" "items: none" "$OUT"
  ix show invoice-export
  has "status: archived"
}

test_check_names_each_invariant() {
  fixture
  request invoice-export
  printf '# stray\n' >"$W/custom/requests/to-do/stray.md"
  ix check
  rc_is 1
  eq "file-entry" "FAIL file-entry: custom/requests/to-do/stray.md has no entry" "$OUT"
  rm "$W/custom/requests/to-do/stray.md" "$W/custom/requests/to-do/invoice-export.md"
  ix check
  rc_is 1
  has "FAIL entry-file: request:invoice-export: no file custom/requests/to-do/invoice-export.md"
  printf '{"version": 1, "items": [' >"$W/custom/requests/index.json"
  ix check
  rc_is 1
  has "FAIL schema: custom/requests/index.json: not valid JSON"
  ix list
  rc_is 1
  has "run check"
}

test_history_git() {
  fixture
  request invoice-export
  git -C "$W" init -q
  git -C "$W" add -A
  git -C "$W" commit -q -m add
  local first
  first="$(git -C "$W" rev-parse --short HEAD)"
  ix move invoice-export dev
  ix history invoice-export --git
  has "2026-12-06T10:00:00Z  status  - -> to-do  $first "
  has "to-do -> dev  (not committed)"
  rm -rf "$W/.git"
  ix history invoice-export --git
  has "git: custom/ is not in a git work tree"
}

test_names_and_usage() {
  fixture
  request billing
  printf '# p\n' >"$W/custom/plans/planning/billing.md"
  ix add plan billing summary=Billing
  ix show billing
  rc_is 2
  has "say plan:billing or request:billing"
  ix show plan:billing.md
  rc_is 0
  ix show nope
  rc_is 2
  ix --help
  rc_is 0
  has "Usage: python3 -I -B scripts/index.py --root <data root>"
  OUT="$(cd "$W" && python3 -I -B scripts/index.py --root custom --root /tmp list 2>&1)"
  RC=$?
  rc_is 2
  has "--root given twice"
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
