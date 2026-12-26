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
rc_not() { [ "$RC" -ne "$1" ]; check "rc not $1" $?; }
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
  mkdir -p "$W/custom/requests/to-do"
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

# order-is-a-question AC-1 to AC-3, each call a new process: a required after in doing is the person's decision
# (exit 3), a start refused without --start-anyway and made with it, the decision in history and in the commit's
# shape; an idea is refused either way.
test_start_by_the_persons_decision() {
  fixture
  request b ready=true
  request c ready=true
  request a ready=true 'after=[{"name":"b","order":"required"}]' 'notWith=["c"]'
  request idea 'after=[{"name":"b","order":"required"}]'
  ix move b doing
  ix move c doing
  git -C "$W" init -q
  git -C "$W" add -A
  git -C "$W" commit -q -m "b and c started"
  ix eligible a
  rc_is 3
  eq "ask, every reason, no refusal line" "ask: request:a: required b is doing; notWith c, which is doing" "$OUT"
  ix eligible idea
  rc_is 1
  eq "refused, every reason" "not eligible: request:idea: ready is not true; required b is doing" "$OUT"
  local before
  before="$(cat "$W/custom/requests/index.json")"
  ix move a doing
  rc_is 1
  has "required b is doing; notWith c, which is doing"
  has "--start-anyway"
  ix move idea doing --start-anyway
  rc_is 1
  has "ready is not true"
  ix move a dev --start-anyway
  rc_is 2
  eq "the index byte-identical" "$before" "$(cat "$W/custom/requests/index.json")"
  exists custom/requests/to-do/a.md
  ix move a doing --start-anyway
  rc_is 0
  has "accepted: required b is doing; notWith c, which is doing"
  exists custom/requests/doing/a.md
  git -C "$W" add -A
  git -C "$W" commit -q -m "chore(requests): start a"
  ix shape HEAD request:a --to doing
  rc_is 0
  has "shape: ok"
  ix history a
  has "2026-12-06T10:00:00Z  status  to-do -> doing  accepted: required b is doing; notWith c, which is doing"
  ix check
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

# ---------------------------------------------------------------------------------------------------------------------
# The merge driver, in a git repository: the workspace of fixture is one, custom/'s indexes declared in .gitattributes,
# the driver configured by scripts/lib/index-driver.sh unless the scenario says otherwise.

# shellcheck source=/dev/null
. "$SCRIPTS/lib/index-driver.sh"

# Makes the workspace a repository on main with the requests given (each in to-do, ready), committed; configures the
# driver unless $1 is --no-driver.
merge_repo() {
  local configure=1 n
  [ "${1:-}" != --no-driver ] || { configure=0; shift; }
  rm -rf "${BASE:?}/$CURRENT/ws"
  fixture
  git -C "$W" init -q -b main
  printf 'scripts/\n' >"$W/.gitignore"
  printf '/custom/requests/index.json merge=aiwp-index\n/custom/plans/index.json merge=aiwp-index\n/custom/archive/index.json merge=aiwp-index\n' >"$W/.gitattributes"
  for n in "$@"; do request "$n" ready=true; done
  commit base
  [ "$configure" -eq 0 ] || index_driver_configure "$W" "$W/scripts/index.py"
}
commit() { git -C "$W" add -A && git -C "$W" commit -q -m "$1"; }
branch() { git -C "$W" switch -q -c "$1" main; }
on_main() { git -C "$W" switch -q main; }
merge() { # merges a branch into the checked-out one; its output and code in OUT and RC
  OUT="$(git -C "$W" merge --no-edit "$1" 2>&1)"
  RC=$?
}
field() { # the value of a field of an item, as show prints it
  ix show "$1"
  printf '%s\n' "$OUT" | sed -n "s/^$2: //p"
}

# AC-4: different items, and different fields of one item far apart in the file (no text conflict): both in, check OK.
test_merge_different_items_and_fields() {
  merge_repo invoice-export invoice-pdf tax-rates
  branch side
  ix set invoice-export priority=high
  ix set invoice-pdf summary="pdf of an invoice"
  commit side
  on_main
  ix set tax-rates focus=tax
  ix set invoice-pdf priority=low
  commit main
  merge side
  rc_is 0
  eq "invoice-export from the branch" "high" "$(field invoice-export priority)"
  eq "tax-rates from main" "tax" "$(field tax-rates focus)"
  eq "one item: the branch's field" "pdf of an invoice" "$(field invoice-pdf summary)"
  eq "one item: main's field" "low" "$(field invoice-pdf priority)"
  ix check
  eq "check" "OK" "$OUT"
}

# AC-4 with a text conflict: adjacent fields of one item conflict as plain text (the driver not configured), and merge
# by the driver once it is; the same change on both sides enters once.
test_merge_with_a_text_conflict() {
  merge_repo --no-driver invoice-export invoice-pdf
  branch side
  ix set invoice-export priority=high
  ix set invoice-pdf priority=medium
  commit side
  on_main
  ix set invoice-export ready=false
  ix set invoice-pdf priority=medium
  commit main
  merge side
  rc_not 0
  has "CONFLICT (content): Merge conflict in custom/requests/index.json"
  git -C "$W" merge --abort
  index_driver_configure "$W" "$W/scripts/index.py"
  merge side
  rc_is 0
  eq "the branch's priority" "high" "$(field invoice-export priority)"
  eq "main's ready" "false" "$(field invoice-export ready)"
  eq "the same change once" "medium" "$(field invoice-pdf priority)"
  ix check
  eq "check" "OK" "$OUT"
}

# index-moves-in-branch BR-6: the same field two ways, a record changed on one side and archived on the other, two
# different transitions, the same start on both sides: the merge resolves each with no question (theirs, the branch
# merged in, where they differ; the removal over a change; one result for the same move), each named on stderr.
test_merge_resolves_with_no_question() {
  merge_repo invoice-export
  branch side
  ix set invoice-export priority=high
  commit side
  on_main
  ix set invoice-export priority=low
  commit main
  merge side
  rc_is 0
  has "request:invoice-export: field priority changed two ways ((none) -> low in ours, -> high in theirs): theirs kept"
  eq "theirs' priority" "high" "$(field invoice-export priority)"
  ix check
  eq "check" "OK" "$OUT"

  merge_repo invoice-export
  ix move invoice-export dev
  ix move invoice-export qa
  ix move invoice-export main
  commit delivered
  branch side
  AIWP_INDEX_NOW=2026-12-20T10:00:00Z ix archive
  has "archived: request:invoice-export"
  commit archived
  on_main
  ix set invoice-export summary="changed meanwhile"
  commit main
  merge side
  rc_is 0
  has "request:invoice-export: changed in ours and removed from this index in theirs (deleted, or moved to another collection: archived or dropped): removed"
  eq "archived" "archived" "$(field invoice-export status)"
  ix check
  eq "check" "OK" "$OUT"

  merge_repo invoice-export
  branch side
  AIWP_INDEX_NOW=2026-12-06T09:00:00Z ix move invoice-export doing
  commit side
  on_main
  AIWP_INDEX_NOW=2026-12-06T11:00:00Z ix move invoice-export doing
  commit main
  merge side
  rc_is 0
  eq "doing" "doing" "$(field invoice-export status)"
  ix history invoice-export
  eq "one start, theirs" "1" "$(printf '%s\n' "$OUT" | grep -c 'to-do -> doing')"
  has "2026-12-06T09:00:00Z  status  to-do -> doing"
  ix check
  eq "check" "OK" "$OUT"

  merge_repo invoice-export
  branch side
  ix move invoice-export dev
  commit side
  on_main
  ix move invoice-export doing
  commit main
  merge side
  has "request:invoice-export: moved two ways (to-do -> doing in ours, -> dev in theirs): theirs kept whole, delivered by the other work (dev)"
  eq "the index not conflicted" "" "$(git -C "$W" diff --name-only --diff-filter=U -- custom/requests/index.json)"
  eq "theirs' status" "dev" "$(python3 -c 'import json,sys; print(next(i["status"] for i in json.load(open(sys.argv[1]))["items"]))' "$W/custom/requests/index.json")"
}

# index-moves-in-branch BR-6, AC-5: the same request moved two ways (doing in ours, dev in the branch merged in): git
# stops on its file (rename/rename, or rename/delete when its content changed too) though the driver merged the index; index_merge_resolve keeps it where the merged
# index names it, theirs' blob there, removes the other copy and commits the merge with the message given. A path that
# is no file of an item, or an item file both sides changed in place (a content conflict, no move), leaves the merge
# stopped, named.
test_merge_resolve_keeps_the_item_where_the_index_names_it() {
  merge_repo invoice-export invoice-pdf
  branch side
  ix move invoice-export doing
  ix move invoice-export dev
  printf '\n## Execution\n\nDone.\n' >>"$W/custom/requests/dev/invoice-export.md"
  commit side
  on_main
  AIWP_INDEX_NOW=2026-12-06T11:00:00Z ix move invoice-export doing
  printf 'ours\n' >"$W/notes.txt"
  commit main
  OUT="$(git -C "$W" merge -q -m "Merge side into main" side 2>&1)"
  RC=$?
  rc_not 0
  has "CONFLICT (rename/"
  OUT="$(index_merge_resolve "$W" "Merge side into main" side 2>&1)"
  RC=$?
  rc_is 0
  has "resolved: request:invoice-export kept as side has it: custom/requests/dev/invoice-export.md"
  eq "no merge left" "" "$(git -C "$W" rev-parse -q --verify MERGE_HEAD)"
  eq "the message given" "Merge side into main" "$(git -C "$W" log -1 --format=%B | sed '/^$/d')"
  eq "a merge commit" 3 "$(git -C "$W" rev-list --parents -n 1 HEAD | wc -w | tr -d ' ')"
  eq "dev" dev "$(field invoice-export status)"
  eq "theirs' content" "$(git -C "$W" show side:custom/requests/dev/invoice-export.md)" "$(cat "$W/custom/requests/dev/invoice-export.md")"
  gone custom/requests/doing/invoice-export.md
  gone custom/requests/to-do/invoice-export.md
  exists notes.txt
  eq "clean" "" "$(git -C "$W" status --porcelain)"
  ix check
  eq "check" "OK" "$OUT"

  # Another file in conflict too: the merge stays stopped, that path named, nothing committed.
  merge_repo invoice-export
  branch side
  ix move invoice-export doing
  ix move invoice-export dev
  printf 'side\n' >"$W/notes.txt"
  commit side
  on_main
  ix move invoice-export doing
  printf 'main\n' >"$W/notes.txt"
  commit main
  git -C "$W" merge -q -m "Merge side into main" side >/dev/null 2>&1
  OUT="$(index_merge_resolve "$W" "Merge side into main" side 2>&1)"
  RC=$?
  rc_is 1
  has "notes.txt (not the file of an item of an index)"
  git -C "$W" rev-parse -q --verify MERGE_HEAD >/dev/null
  check "the merge is still in progress" $?
  OUT="$(index_merge_resolve "$W" "" side 2>&1)"
  RC=$?
  rc_is 1
  has "the merge's message is needed"
  git -C "$W" merge --abort

  # A request in to-do and a plan in planning edited at the same path on both sides: no move, a content conflict of
  # their text, never resolved here: the merge stays stopped, each path named, nothing committed or changed.
  merge_repo invoice-export
  printf '# Plan\n' >"$W/custom/plans/planning/billing-plan.md"
  ix add plan billing-plan summary="a plan"
  commit plan
  branch side
  printf 'side\n' >>"$W/custom/requests/to-do/invoice-export.md"
  printf 'side\n' >>"$W/custom/plans/planning/billing-plan.md"
  commit side
  on_main
  printf 'main\n' >>"$W/custom/requests/to-do/invoice-export.md"
  printf 'main\n' >>"$W/custom/plans/planning/billing-plan.md"
  commit main
  local head
  head="$(git -C "$W" rev-parse HEAD)"
  git -C "$W" merge -q -m "Merge side into main" side >/dev/null 2>&1
  OUT="$(index_merge_resolve "$W" "Merge side into main" side 2>&1)"
  RC=$?
  rc_is 1
  has "custom/requests/to-do/invoice-export.md (a content conflict of the file, not a move: resolve it by hand)"
  has "custom/plans/planning/billing-plan.md (a content conflict of the file, not a move: resolve it by hand)"
  hasnt "resolved: "
  git -C "$W" rev-parse -q --verify MERGE_HEAD >/dev/null
  check "the merge is still in progress" $?
  eq "nothing committed" "$head" "$(git -C "$W" rev-parse HEAD)"
  eq "both still unmerged" 2 "$(git -C "$W" diff --name-only --diff-filter=U | wc -l | tr -d ' ')"
  git -C "$W" merge --abort
}

# index-moves-in-branch BR-5, AC-4: a request in doing only on a work branch of origin, after a fetch: next does not
# offer it nor the request that has it in notWith, eligible holds that one, the panel shows it running with its branch,
# and its start and its drop are refused; this index is not written.
test_in_progress_on_a_work_branch_of_origin() {
  merge_repo invoice-export
  request invoice-pdf ready=true 'notWith=["invoice-export"]'
  commit pdf
  git init -q --bare "$BASE/$CURRENT/remote.git"
  git -C "$W" remote add origin "$BASE/$CURRENT/remote.git"
  git -C "$W" push -q origin main
  branch feat/invoice-export
  ix move invoice-export doing
  commit start
  git -C "$W" push -q origin feat/invoice-export
  on_main
  git -C "$W" branch -q -D feat/invoice-export
  git -C "$W" fetch -q origin
  ix next --all
  rc_is 0
  hasnt "invoice-export"
  hasnt "invoice-pdf"
  ix eligible invoice-pdf
  rc_is 3
  has "ask: request:invoice-pdf: notWith invoice-export, which is doing"
  ix status --doing --works '[]'
  has "branch feat/invoice-export"
  ix move invoice-export doing
  rc_is 1
  has "request:invoice-export is doing on the work branch feat/invoice-export (origin/feat/invoice-export)"
  ix drop invoice-export
  rc_is 1
  has "a request in progress is not dropped"
  ix list
  has "request:invoice-export  to-do"
  eq "nothing written" "" "$(git -C "$W" status --porcelain)"
}

# A missing base (both sides created the index: add/add): the items of both; and a move on one side with a field
# changed on the other.
test_merge_a_missing_base_and_a_move() {
  merge_repo
  branch side
  request invoice-pdf ready=true
  commit side
  on_main
  request invoice-export ready=true
  commit main
  merge side
  rc_is 0
  ix list
  has "request:invoice-export  to-do"
  has "request:invoice-pdf  to-do"
  ix check
  eq "check" "OK" "$OUT"
  branch move
  ix move invoice-pdf doing
  commit move
  on_main
  ix set invoice-pdf priority=high
  commit main
  merge move
  rc_is 0
  eq "the move whole" "doing" "$(field invoice-pdf status)"
  eq "with the other side's field" "high" "$(field invoice-pdf priority)"
  ix check
  eq "check after the move" "OK" "$OUT"
}

# AC-5 and the configuration: the refusal names the missing configuration and merges nothing; configured (a path with
# a space and a quote, written once), the merge goes on; a repository whose indexes take no driver is never refused;
# the check of the indexes a merge changed.
test_driver_configuration_refusal_and_check() {
  local head odd
  merge_repo --no-driver invoice-export
  branch side
  ix set invoice-export priority=high
  commit side
  on_main
  ix set invoice-export ready=false
  commit main
  head="$(git -C "$W" rev-parse HEAD)"
  OUT="$(index_driver_require "$W" "run the opener" side 2>&1)"
  RC=$?
  rc_is 1
  has "refused before merging: merge.aiwp-index.driver is not configured in $W, and custom/requests/index.json (merge=aiwp-index in .gitattributes) changed since the merge base"
  has "Configure it: run the opener; then merge again. Nothing was merged"
  eq "nothing merged" "$head" "$(git -C "$W" rev-parse HEAD)"
  OUT="$(index_driver_require "$W" "x" no-such-branch 2>&1)"
  RC=$?
  rc_is 0
  # Regression: a script whose folder does not exist is refused, never configured as a relative path.
  OUT="$(index_driver_configure "$W" "$BASE/no-such-folder/index.py" 2>&1)"
  RC=$?
  rc_is 1
  has "the folder of the index script $BASE/no-such-folder/index.py is not found"
  eq "nothing configured" "" "$(git -C "$W" config merge.aiwp-index.driver)"
  odd="$BASE/$CURRENT/it's here/scripts"
  mkdir -p "$odd"
  cp "$SCRIPTS/index.py" "$SCRIPTS/index.schema.json" "$odd/"
  index_driver_configure "$W" "$odd/index.py"
  RC=$?
  rc_is 0
  eq "the driver" "python3 -I -B '$BASE/$CURRENT/it'\\''s here/scripts/index.py' merge-driver %O %A %B %P" "$(git -C "$W" config merge.aiwp-index.driver)"
  eq "its name" "the index.json merge of scripts/index.py" "$(git -C "$W" config merge.aiwp-index.name)"
  index_driver_configure "$W" "$odd/index.py"
  eq "written once" "1" "$(git -C "$W" config --get-all merge.aiwp-index.driver | wc -l | tr -d ' ')"
  OUT="$(index_driver_require "$W" "x" side 2>&1)"
  RC=$?
  rc_is 0
  merge side
  rc_is 0
  OUT="$(index_check_changed "$W" "$W/scripts/index.py" "$head" HEAD 2>&1)"
  RC=$?
  rc_is 0
  eq "check passes quietly" "" "$OUT"
  printf '# stray\n' >"$W/custom/requests/to-do/stray.md"
  commit stray
  ix set invoice-export priority=low
  commit index
  OUT="$(index_check_changed "$W" "$W/scripts/index.py" HEAD~1 HEAD 2>&1)"
  RC=$?
  rc_is 1
  has "index check failed after the merge (custom of $W)"
  has "FAIL file-entry: custom/requests/to-do/stray.md has no entry"
  # No attribute: nothing to require, nothing to check.
  git -C "$W" rm -q .gitattributes
  commit "no attribute"
  git -C "$W" config --unset merge.aiwp-index.driver
  OUT="$(index_driver_require "$W" "x" HEAD~3 2>&1 && index_check_changed "$W" "$W/scripts/index.py" HEAD~2 HEAD 2>&1)"
  RC=$?
  rc_is 0
  eq "untouched" "" "$OUT"
}

# A stand-in for index.py that runs it, then, once (its marker file), makes a commit on HEAD of the repository by
# plumbing, as another session would, between the shape check of index_commit and its compare and swap: ELSEWHERE=other
# adds other.txt; ELSEWHERE=index changes the summary of billing-api in custom/requests/index.json.
elsewhere_once() {
  cat >"$W/scripts/elsewhere.py" <<'PY'
import os, subprocess, sys, tempfile
here = os.path.dirname(os.path.abspath(__file__))
code = subprocess.call([sys.executable, '-I', '-B', os.path.join(here, 'index.py'), *sys.argv[1:]])
mark = os.path.join(here, 'elsewhere.done')
if not os.path.exists(mark):
    open(mark, 'w').close()
    repo = os.path.dirname(here)
    def git(*args, data=None, env=None):
        return subprocess.run(['git', '-C', repo, *args], input=data, capture_output=True, check=True,
                              env={**os.environ, **(env or {})}).stdout.decode().strip()
    head = git('rev-parse', 'HEAD')
    with tempfile.TemporaryDirectory() as tmp:
        env = {'GIT_INDEX_FILE': os.path.join(tmp, 'index')}
        git('read-tree', head, env=env)
        if os.environ.get('ELSEWHERE') == 'index':
            rel = 'custom/requests/index.json'
            text = git('show', f'HEAD:{rel}').replace('the billing-api request', 'changed elsewhere') + '\n'
        else:
            rel, text = 'other.txt', 'elsewhere\n'
        blob = git('hash-object', '-w', '--stdin', data=text.encode())
        git('update-index', '--add', '--cacheinfo', f'100644,{blob},{rel}', env=env)
        tree = git('write-tree', env=env)
    git('update-ref', 'HEAD', git('commit-tree', tree, '-p', head, '-m', 'elsewhere'), head)
sys.exit(code)
PY
  rm -f "$W/scripts/elsewhere.done"
}
start_paths=(custom/requests/index.json custom/requests/to-do/invoice-export.md custom/requests/doing/invoice-export.md)
start() { # index.py to run (default scripts/index.py): the start commit of invoice-export by index_commit
  OUT="$(index_commit "$W" "${1:-$W/scripts/index.py}" "$W/custom" "chore(requests): start invoice-export" \
    "request:invoice-export --to doing" "${start_paths[@]}" 2>&1)"
  RC=$?
}

# index_commit and index_restore of lib/index-driver.sh (index-json part 3, BR-1): the commit of an operation is made
# on a temporary git index, so the repository's own index and its other changes stay as they are; it is checked by
# shape before HEAD moves; nothing new: 3; HEAD moved meanwhile: made again on the new HEAD, and refused when that
# commit changed the index; a refused move is put back while it is what the operation wrote.
test_index_commit_compare_and_swap_and_restore() {
  local written
  merge_repo invoice-export billing-api
  printf 'draft\n' >"$W/notes.md"
  printf 'staged\n' >"$W/staged.md"
  git -C "$W" add staged.md
  ix move invoice-export doing
  start
  rc_is 0
  has "shape: ok"
  eq "HEAD is the commit" "$(git -C "$W" rev-parse HEAD)" "$(printf '%s\n' "$OUT" | tail -n 1)"
  eq "the move alone" "$(printf 'M\tcustom/requests/index.json\nR100\tcustom/requests/to-do/invoice-export.md\tcustom/requests/doing/invoice-export.md')" \
    "$(git -C "$W" show -M --format= --name-status HEAD | sort)"
  eq "the rest untouched" "$(printf '?? notes.md\nA  staged.md')" "$(git -C "$W" status --porcelain --untracked-files=all | sort)"
  start
  rc_is 3
  # HEAD moved meanwhile by a commit of another file: made again on it, both kept.
  ix move invoice-export to-do
  git -C "$W" add -A custom
  git -C "$W" commit -q -m back -- custom
  ix move invoice-export doing
  elsewhere_once
  ELSEWHERE=other start "$W/scripts/elsewhere.py"
  rc_is 0
  has "HEAD of $W moved while the commit was made: made again on the new HEAD"
  eq "on top of the other commit" "elsewhere" "$(git -C "$W" log -1 --format=%s HEAD~1)"
  eq "the move alone again" "3" "$(git -C "$W" show --no-renames --format= --name-only HEAD | wc -l | tr -d ' ')"
  # HEAD moved by a commit that changed the index: the commit made again would undo it, so it is refused.
  ix move invoice-export to-do
  git -C "$W" add -A custom
  git -C "$W" commit -q -m back -- custom
  ix move invoice-export doing
  written="$(git -C "$W" hash-object custom/requests/index.json)"
  elsewhere_once
  ELSEWHERE=index start "$W/scripts/elsewhere.py"
  rc_is 1
  has "FAIL shape: request:billing-api: its entry changed, and it is not an item of this operation"
  eq "HEAD is the other commit" "elsewhere" "$(git -C "$W" log -1 --format=%s)"
  index_restore "$W" custom/requests/index.json "$written" custom/requests/to-do/invoice-export.md \
    custom/requests/doing/invoice-export.md "$(git -C "$W" rev-parse HEAD:custom/requests/to-do/invoice-export.md)"
  RC=$?
  rc_is 0
  eq "put back" "" "$(git -C "$W" status --porcelain -- custom)"
  # What no longer is what the operation wrote stays: nothing touched.
  ix move invoice-export doing
  printf 'more\n' >>"$W/custom/requests/doing/invoice-export.md"
  index_restore "$W" custom/requests/index.json "$(git -C "$W" hash-object custom/requests/index.json)" \
    custom/requests/to-do/invoice-export.md custom/requests/doing/invoice-export.md \
    "$(git -C "$W" rev-parse HEAD:custom/requests/to-do/invoice-export.md)"
  RC=$?
  rc_is 1
  exists custom/requests/doing/invoice-export.md
}

# /request from the index (index-json part 2, AC-3): a request with step 1 done resumes at step 2, and each start and
# end goes to history with its time; a required still pending refuses it, naming it; /request --status has no basis
# for a forecast before a step is done (AC-4).
test_request_resumes_at_the_first_step_not_done() {
  fixture
  request base ready=true
  printf '# r\n\n## 11. Steps and effort\n\n### step1: a\n\n### step2: b\n' >"$W/custom/requests/to-do/r.md"
  ix add request r summary=r ready=true 'after=[{"name":"base","order":"required"}]' \
    'steps=[{"id":"step1","profile":["developer"],"model":"claude-opus-5-5","effort":"medium","status":"pending"},{"id":"step2","profile":["developer"],"model":"claude-opus-5-5","effort":"medium","status":"pending"}]'
  rc_is 0
  ix eligible r
  rc_is 3
  eq "the person's decision, naming the required" "ask: request:r: required base is to-do" "$OUT"
  ix progress r
  has "current: step1"
  has "forecast: no basis yet"
  # multi-step-requests BR-2, BR-5: a step of a request with several steps starts with its base and ends with its sha
  # and its summary, a section "## Stopped — <step id> — <yyyy-mm-dd>" of the request's file.
  ix set r --step step1 status=doing
  rc_is 1
  has "step1 goes to doing with its base"
  AIWP_INDEX_NOW=2026-12-06T10:00:00Z ix set r --step step1 status=doing 'base=[{"name":"billing-api","sha":"1a2b3c4"}]'
  rc_is 0
  ix set r --step step1 status=done 'sha=[{"name":"billing-api","sha":"5d6e7f8"}]'
  rc_is 1
  has "step1 goes to done with its summary"
  printf '\n## Stopped — step1 — 2026-12-06\n\nstep1 done.\n' >>"$W/custom/requests/to-do/r.md"
  AIWP_INDEX_NOW=2026-12-06T10:40:00Z ix set r --step step1 status=done 'sha=[{"name":"billing-api","sha":"5d6e7f8"}]'
  rc_is 0
  ix move base dev
  ix eligible r
  rc_is 0
  AIWP_INDEX_NOW=2026-12-06T11:00:00Z ix progress r
  has "step1  done  medium  claude-opus-5-5  40m"
  has "current: step2"
  has "next: step2"
  has "done: 2 of 4 effort units, 50%"
  has "forecast: 40m for the 2 units left (20m per unit, from the 2 units done)"
  AIWP_INDEX_NOW=2026-12-06T11:00:00Z ix set r --step step2 status=doing 'base=[{"name":"billing-api","sha":"5d6e7f8"}]'
  AIWP_INDEX_NOW=2026-12-06T11:30:00Z ix set r --step step2 effort=high
  ix history r
  has "2026-12-06T10:00:00Z  step step1  pending -> doing"
  has "2026-12-06T10:40:00Z  step step1  doing -> done"
  has "2026-12-06T11:00:00Z  step step2  pending -> doing"
  has "2026-12-06T11:30:00Z  effort step2  medium -> high"
  ix check
  eq "check" "OK" "$OUT"
}

# A repository projects/<1> of the git flow: main, qa and developer at one commit, then one commit on developer, whose
# sha it prints; with --main-only, only main (a repository outside the git flow).
flow_repo() { # path, [--main-only]
  local p="$W/projects/$1"
  git init -q -b main "$p"
  git -C "$p" commit -q --allow-empty -m first
  if [ "${2:-}" != --main-only ]; then
    git -C "$p" branch qa
    git -C "$p" switch -q -c developer
    git -C "$p" commit -q --allow-empty -m "feat: $1"
  fi
  git -C "$p" rev-parse HEAD
}
# A request merged as /merge leaves it: in dev with its repos ("<repo>=<sha>,...").
dev_request() { # name, repos
  local repos="" pair
  for pair in ${2//,/ }; do repos+="${repos:+,}{\"name\":\"${pair%%=*}\",\"sha\":\"${pair#*=}\"}"; done
  request "$1"
  ix move "$1" dev
  ix set "$1" "repos=[$repos]"
  rc_is 0
}

# index-json part 3, AC-3 at the script: reached and show read from git where the code of each request is, never
# stored: a request whose every repository holds its sha in qa is reached; one with a repository not promoted yet
# stays, show naming it; a repository outside the git flow, one not found; the oldest version tag; --at for main.
test_reached_and_show_read_the_promotions_from_git() {
  local api web solo
  fixture
  api="$(flow_repo acme/api)"
  web="$(flow_repo acme/web)"
  solo="$(flow_repo solo --main-only)"
  dev_request login "acme/api=$api"
  dev_request portal "acme/api=$api,acme/web=$web"
  dev_request tool "solo=$solo"
  dev_request ghost "acme/gone=$api"
  # The promotion of acme/api alone: its qa at the commit, a candidate tag and a checkpoint tag on it.
  git -C "$W/projects/acme/api" update-ref refs/heads/qa "$api"
  git -C "$W/projects/acme/api" tag -a -m rc v1.1.0-rc.1 "$api"
  git -C "$W/projects/acme/api" tag ai-workspace-migration/0.2.0 "$api"
  ix reached qa
  rc_is 0
  eq "reached" "request:ghost  stays: acme/gone (no such repository or commit here)
request:login  reached qa
request:portal  stays: acme/web (not in qa yet)
request:tool  stays: every repository is outside the git flow" "$OUT"
  ix show portal
  rc_is 0
  has "repo: acme/api ${api:0:12} tag v1.1.0-rc.1"
  has "repo: acme/web ${web:0:12} no tag yet"
  has "missing: acme/web (not in qa yet): it stays in dev until every one is in qa"
  ix show portal --json
  has '"state": "missing"'
  # The final tag on a later commit: the oldest tag holding the sha is still the candidate.
  git -C "$W/projects/acme/api" commit -q --allow-empty -m "chore(release): v1.1.0"
  git -C "$W/projects/acme/api" tag -a -m final v1.1.0
  ix show login
  has "repo: acme/api ${api:0:12} tag v1.1.0-rc.1"
  hasnt "missing:"
  # main: the candidate a production takes (--at), before main holds it.
  ix move login qa
  ix reached main
  eq "not in main" "request:login  stays: acme/api (not in main yet)" "$OUT"
  ix reached main --at acme/api=v1.1.0-rc.1
  eq "the candidate given" "request:login  reached main" "$OUT"
  ix reached main --at acme/api
  rc_is 2
  ix reached prod
  rc_is 2
  ix reached qa --json
  rc_is 0
  has '"reached": false'
}

# index-moves-in-branch BR-4: the clone of the moves (lib/index-driver.sh index_move_*). A move made there while another
# session pushed a move of its own: the push refused as no fast-forward, the clone fetches, merges origin/developer
# with an explicit message and the index's merge driver, and pushes once more; the checkout, behind and clean,
# fast-forwards; the clone is removed. The failing case: a remote that refuses every push, 1, nothing pushed, the
# checkout as it was.
test_index_move_publish_merges_a_race() {
  local remote="$BASE/$CURRENT/remote.git" other="$BASE/$CURRENT/other/custom" out rc head
  fixture
  request a ready=true
  request b ready=true
  git init -q -b developer "$W/custom"
  printf '/requests/index.json merge=aiwp-index\n' >"$W/custom/.gitattributes"
  git -C "$W/custom" add -A
  git -C "$W/custom" commit -q -m "the requests"
  git init -q --bare -b developer "$remote"
  git -C "$W/custom" remote add origin "$remote"
  git -C "$W/custom" push -q -u origin developer
  rc=0
  out="$(
    # shellcheck source=/dev/null
    . "$SCRIPTS/lib/index-driver.sh"
    index_move_open "$W/custom" "$W/scripts/index.py" "$W/.work/index-moves" || exit 9
    git clone -q -b developer "$remote" "$other"
    (cd "$(dirname "$other")" && python3 -I -B "$W/scripts/index.py" --root custom move b doing >/dev/null) || exit 8
    git -C "$other" add -A && git -C "$other" commit -q -m "chore(requests): start b" && git -C "$other" push -q origin developer
    (cd "$INDEX_MOVE_DIR" && python3 -I -B "$W/scripts/index.py" --root custom move a doing >/dev/null) || exit 7
    git -C "$INDEX_MOVE_CLONE" add -A && git -C "$INDEX_MOVE_CLONE" commit -q -m "chore(requests): start a"
    index_move_publish "$W/scripts/index.py" custom/ 2>&1
    status=$?
    index_move_close
    exit "$status"
  )" || rc=$?
  OUT="$out" RC="$rc"
  rc_is 0
  has "merged: developer got other moves meanwhile; the index merge resolved them"
  has "pushed: custom/ developer"
  has "checkout: custom/ fast-forwarded to"
  eq "the merge's message" "Merge origin/developer into developer: the moves of the index made meanwhile" \
    "$(git -C "$remote" log -1 --format=%s developer)"
  eq "both moves on the remote" "doing doing" "$(cd "$W" && python3 -I -B scripts/index.py --root custom show a | sed -n 's/^status: //p') $(cd "$W" && python3 -I -B scripts/index.py --root custom show b | sed -n 's/^status: //p')"
  eq "the checkout at the remote" "$(git -C "$remote" rev-parse developer)" "$(git -C "$W/custom" rev-parse HEAD)"
  eq "no clone of the moves left" "" "$(ls -A "$W/.work/index-moves")"
  # A remote that refuses every push.
  printf '#!/usr/bin/env bash\necho "refused by the test" >&2\nexit 1\n' >"$remote/hooks/pre-receive"
  chmod +x "$remote/hooks/pre-receive"
  head="$(git -C "$W/custom" rev-parse HEAD)"
  rc=0
  out="$(
    # shellcheck source=/dev/null
    . "$SCRIPTS/lib/index-driver.sh"
    index_move_open "$W/custom" "$W/scripts/index.py" "$W/.work/index-moves" || exit 9
    git -C "$INDEX_MOVE_CLONE" commit -q --allow-empty -m "chore(requests): nothing"
    index_move_publish "$W/scripts/index.py" custom/ 2>&1
    status=$?
    index_move_close
    exit "$status"
  )" || rc=$?
  OUT="$out" RC="$rc"
  rc_is 1
  has "refused by the test"
  eq "nothing pushed" "$head" "$(git -C "$remote" rev-parse developer)"
  eq "the checkout as it was" "$head" "$(git -C "$W/custom" rev-parse HEAD)"
  eq "no clone left after a refusal" "" "$(ls -A "$W/.work/index-moves")"
}

# index-json part 3, BR-4 and AC-4 at the library: index_promote_commit moves the requests reached from HEAD's own
# state, so another session's change not committed (an entry and its file, a note, a staged file) stays as it was, on
# top of the move; nothing reached: 3; HEAD moved meanwhile by a commit of the index: made again from the new HEAD,
# that commit kept, nothing moved twice.
test_index_promote_commit_from_head_by_compare_and_swap() {
  local api head
  merge_repo billing-api
  printf 'scripts/\nprojects/\n' >"$W/.gitignore"
  api="$(flow_repo acme/api)"
  git -C "$W/projects/acme/api" update-ref refs/heads/qa "$api"
  dev_request a1 "acme/api=$api"
  dev_request a2 "acme/api=$api"
  commit "merged"
  printf '# Draft\n' >"$W/custom/requests/to-do/draft.md"
  ix add request draft summary=draft
  printf 'draft\n' >"$W/notes.md"
  printf 'staged\n' >"$W/staged.md"
  git -C "$W" add staged.md
  head="$(git -C "$W" rev-parse HEAD)"
  promote_ix
  rc_is 0
  eq "the commit printed first" "$(git -C "$W" rev-parse HEAD)" "$(printf '%s\n' "$OUT" | grep -E '^[0-9a-f]{40}$')"
  has "request:a1"
  has "request:a2"
  has "custom/requests/index.json of $W kept its change not committed (another session's?), on top of the moves"
  eq "on the commit read" "$head" "$(git -C "$W" rev-parse HEAD~1)"
  eq "its subject" "chore(requests): promote 2 requests to qa" "$(git -C "$W" log -1 --format=%s)"
  eq "the moves alone" "$(printf 'M\tcustom/requests/index.json\nR100\tcustom/requests/dev/a1.md\tcustom/requests/qa/a1.md\nR100\tcustom/requests/dev/a2.md\tcustom/requests/qa/a2.md')" \
    "$(git -C "$W" show -M --format= --name-status HEAD | sort)"
  eq "the rest untouched" "$(printf ' M custom/requests/index.json\n?? custom/requests/to-do/draft.md\n?? notes.md\nA  staged.md')" \
    "$(git -C "$W" status --porcelain --untracked-files=all | sort)"
  eq "the draft entry kept on disk" "to-do" "$(field draft status)"
  eq "the moves on disk" "qa qa" "$(field a1 status) $(field a2 status)"
  ix check
  eq "check" "OK" "$OUT"
  promote_ix
  rc_is 3
  # HEAD moved meanwhile by a commit that changed the index: made again from it.
  git -C "$W" add -A custom
  git -C "$W" commit -q -m "draft" -- custom
  dev_request a3 "acme/api=$api"
  commit "a3"
  elsewhere_once
  ELSEWHERE=index promote_ix "$W/scripts/elsewhere.py"
  rc_is 0
  has "HEAD of $W moved while the commit was made: made again from the new HEAD"
  eq "on top of the other commit" "elsewhere" "$(git -C "$W" log -1 --format=%s HEAD~1)"
  eq "that commit kept" 1 "$(git -C "$W" show HEAD:custom/requests/index.json | grep -c 'changed elsewhere')"
  eq "the move of a3 alone" "$(printf 'M\tcustom/requests/index.json\nR100\tcustom/requests/dev/a3.md\tcustom/requests/qa/a3.md')" \
    "$(git -C "$W" show -M --format= --name-status HEAD | sort)"
}
promote_ix() { # index.py to run (default scripts/index.py)
  OUT="$(index_promote_commit "$W" "${1:-$W/scripts/index.py}" "$W/custom" qa "$W" "" 2>&1)"
  RC=$?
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
