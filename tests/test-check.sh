#!/usr/bin/env bash
# Scenarios of tests/check.sh --validations, --merge and --list, in ONE throwaway tree shared by every scenario, in a
# temporary folder removed on exit: a copy of tests/check.sh and its libraries, whose product gate
# (workspace/scripts/check-workspace.sh), outside lint (workspace/scripts/validate.sh), maintenance suites and
# tests/proofs.py are stubs that log each call. This repository is never touched; --list also runs on it, read only.
# The tests run through a list built at run time: SC2329 does not apply.
# shellcheck disable=SC2329
set -uo pipefail

usage() {
  cat <<'USAGE'
Usage: tests/test-check.sh [--only <test_name>] [--help]

Runs the scenarios of the modes of tests/check.sh in one throwaway tree (a git repository with a branch "base" and
one commit after it), where the product gate, validate.sh, the maintenance suites and tests/proofs.py are stubs that
log their calls (the stubs fail on demand through STUB_* variables):
  --validations and --merge call no suite (the full run, by contrast, calls them all), the product gate with --floor
  --base <ref> and the options given, proofs.py unmapped --base <ref>, the outside lint on the changed files outside
  workspace/;
  --merge on a work branch and on a fix branch (fix-qa/<slug>) prints SKIP proofs and calls no check of the proofs;
  with --proofs it calls proofs.py check --base <ref>, its failure exits 1, its usage error 2;
  an unmapped changed path: FAIL proof-map, exit 1, and --merge prints SKIP proofs without calling the check;
  failed validations (the product gate, the outside lint, a JSON that does not parse): SKIP proofs, exit 1;
  usage errors (--part with --merge or --validations, a missing --base, both modes, --all, --proofs without --merge,
  a ref with no merge base): exit 2 before anything runs;
  repo-terms: a company term the owner has not accepted is a WARNING with its path and line, never the term, and
  passes; one the owner accepted is not reported;
  --list calls proofs.py list alone, takes no other option, and works on this repository;
  the changelogs (AC-10 of changelog-version-groups, the real workspace/scripts/flow-version.py copied): --merge fails
  naming the file and line of a group without a size, a mixed form or an unknown category; the category form of a
  fix passes --validations and --merge on a fix branch (fix-qa/<slug>), and fails --merge elsewhere.
Prints one FAIL line per failed assertion and "ok: <n> tests" at the end.

Exit codes: 0 every test passed; 1 a test failed; 2 usage error.

Examples:
  bash tests/test-check.sh
  bash tests/test-check.sh --only test_merge_calls_the_proof_check_with_the_base
USAGE
}

ONLY=""
while [ "$#" -gt 0 ]; do
  case "$1" in
    --help | -h) usage; exit 0 ;;
    --only)
      [ "$#" -ge 2 ] && [ -n "$2" ] || { echo "error: --only needs a test name" >&2; exit 2; }
      ONLY="$2"
      shift 2
      ;;
    *) echo "error: unknown argument: $1" >&2; exit 2 ;;
  esac
done

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
BASE="$(cd "$(mktemp -d)" && pwd -P)"
trap 'rm -rf "$BASE"' EXIT
T="$BASE/tree"
export STUB_LOG="$BASE/calls.log"
FAILED=0
COUNT=0
OUT=""
RC=0
CURRENT=""
SUITES="test-caw-layers.sh test-caw-session-index.sh test-caw-language.sh test-caw-work.sh test-caw-guard.sh
test-review-fixtures.sh test-caw-ask-question-format.py test-caw-session-name.py test-caw-migrate-index.py"

# Runs git in the tree with a throwaway identity and no user or system configuration.
tgit() {
  GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 git -C "$T" -c user.name=t -c user.email=t@example.com \
    -c commit.gpgsign=false "$@"
}

# A changelog with its Unreleased in group form.
GROUPED='# Changelog

## [Unreleased]

### Git flow (minor)

- Product: the git flow numbers groups.

#### Added

- Groups of versions.

## [0.1.0] - 2026-01-10

### Added

- First.'

# Builds the one throwaway tree: check.sh and its libraries copied, the stubs, the files caw-layers requires, a
# commit on the branch "base" and one after it that changes docs/a.md (a changed path outside workspace/).
build_tree() {
  local s
  mkdir -p "$T/tests/lib" "$T/workspace/scripts" "$T/.claude" "$T/docs"
  cp "$HERE/check.sh" "$T/tests/check.sh"
  cp "$HERE/lib/terms.sh" "$HERE/lib/layers.sh" "$T/tests/lib/"
  # The stubs expand STUB_LOG when they run, not here.
  # shellcheck disable=SC2016
  for s in $SUITES; do
    case "$s" in
      *.py) printf 'import os\nwith open(os.environ["STUB_LOG"], "a") as f:\n    f.write("suite %s\\n")\n' "$s" ;;
      *) printf '#!/usr/bin/env bash\necho "suite %s" >>"$STUB_LOG"\n' "$s" ;;
    esac >"$T/tests/$s"
  done
  cat >"$T/workspace/scripts/check-workspace.sh" <<'STUB'
#!/usr/bin/env bash
echo "gate $*" >>"$STUB_LOG"
exit "${STUB_GATE_RC:-0}"
STUB
  cat >"$T/workspace/scripts/validate.sh" <<'STUB'
#!/usr/bin/env bash
echo "validate $*" >>"$STUB_LOG"
exit "${STUB_VALIDATE_RC:-0}"
STUB
  cat >"$T/tests/proofs.py" <<'STUB'
import os
import sys

with open(os.environ['STUB_LOG'], 'a') as log:
    log.write('proofs ' + ' '.join(sys.argv[1:]) + '\n')
if sys.argv[1] == 'unmapped' and os.environ.get('STUB_UNMAPPED'):
    print(os.environ['STUB_UNMAPPED'])
    sys.exit(1)
if sys.argv[1] == 'check':
    sys.exit(int(os.environ.get('STUB_CHECK_RC', '0')))
STUB
  # The session index and its hook, and the work folder's entries, as caw-layers requires them (tests/lib/layers.sh).
  printf '@workspace/AGENTS.md\n\n## Ignore from the product index\n\n## Mapping\n\n## CAW index\n' \
    >"$T/.claude/session-index.md"
  printf '/.work/\n' >"$T/.gitignore"
  cat >"$T/.claude/settings.json" <<'JSON'
{"claudeMdExcludes": ["**/claude-cli-agents-workspace/.work/**",
  "**/claude-cli-agents-workspace/.claude/worktrees/*/.work/**"],
 "permissions": {"allow": ["Edit(/.work/clones/**)"]},
 "hooks": {"SessionStart": [{"matcher": "startup|resume|clear|compact", "hooks": [
  {"type": "command", "command": "python3 -I -B \"$CLAUDE_PROJECT_DIR/workspace/scripts/run-cached.py\" \"$CLAUDE_PROJECT_DIR\" \"$CLAUDE_PROJECT_DIR/tests/caw-session-index.py\"", "timeout": 10}]}]}}
JSON
  printf '# A\n' >"$T/docs/a.md"
  # The version engine, real, and both changelogs in group form.
  cp "$HERE/../workspace/scripts/flow-version.py" "$HERE/../workspace/scripts/git-flow.py" \
    "$HERE/../workspace/scripts/git-flow.json" "$T/workspace/scripts/"
  printf '%s\n' "$GROUPED" >"$T/CHANGELOG.md"
  printf '%s\n' "$GROUPED" >"$T/workspace/CHANGELOG.md"
  tgit init -q
  tgit add -A
  tgit commit -q -m base
  tgit branch base
  printf '# A\n\nChanged.\n' >"$T/docs/a.md"
  tgit commit -q -am change
}

# A terms list with a term the tree does not hold, so repo-terms passes.
printf 'globex\n' >"$BASE/terms.txt"
export AIWP_TERMS_FILE="$BASE/terms.txt"
build_tree

# Runs the tree's check.sh with the arguments, the stub log emptied first and the stubs passing unless the scenario
# set a STUB_* variable on the call; keeps its output in OUT and its status in RC.
run() {
  : >"$STUB_LOG"
  OUT="$(bash "$T/tests/check.sh" "$@" 2>&1)"
  RC=$?
}

# Records a failed assertion of the current test with <message>.
fail() {
  echo "FAIL $CURRENT: $1"
  [ -z "$OUT" ] || printf '%s\n' "$OUT" | sed 's/^/    | /'
  printf '%s\n' "--- calls:" "$(cat "$STUB_LOG")" | sed 's/^/    | /'
  FAILED=$((FAILED + 1))
}

# Asserts the last run returned <rc>.
status_is() { [ "$RC" -eq "$1" ] || fail "expected status $1, got $RC"; }

# Asserts the output of the last run holds the fixed string <text>.
has() { printf '%s\n' "$OUT" | grep -qF -- "$1" || fail "output lacks: $1"; }

# Asserts the output of the last run does not hold the fixed string <text>.
hasnt() { ! printf '%s\n' "$OUT" | grep -qF -- "$1" || fail "output holds: $1"; }

# Asserts the stub log holds a line equal to <line>.
called() { grep -qxF -- "$1" "$STUB_LOG" || fail "no call: $1"; }

# Asserts no line of the stub log starts with <prefix>.
not_called() { ! grep -q "^$1" "$STUB_LOG" || fail "a call that should not happen: $(grep "^$1" "$STUB_LOG" | head -1)"; }

# Asserts the stub log is empty: nothing ran.
nothing_called() { [ ! -s "$STUB_LOG" ] || fail "calls that should not happen: $(tr '\n' ';' <"$STUB_LOG")"; }

test_full_run_calls_the_suites() {
  # The contrast that makes "no suite" below mean something: the full run calls every suite stub.
  run --part maintenance
  status_is 0
  local s
  for s in $SUITES; do called "suite $s"; done
}

test_validations_call_no_suite() {
  run --validations --base base --i18n-pending
  status_is 0
  has "== validations: the difference since"
  has "PASS proof-map"
  has "PASS caw-layers"
  has "PASS outside (1 file(s): json, secrets,markdown,mermaid)"
  has "PASS repo-terms"
  hasnt "== proofs"
  called "proofs unmapped --base base"
  called "gate --floor --base base --i18n-pending"
  grep -q "^validate --path tmp/caw-validations\.[A-Za-z0-9]* --only secrets,markdown,mermaid --files " "$STUB_LOG" ||
    fail "the outside lint was not called on the changed document"
  not_called "suite "
  not_called "proofs check"
  [ -z "$(ls -A "$T/workspace/tmp" 2>/dev/null)" ] || fail "the copy of the outside lint was left in workspace/tmp/"
}

test_merge_calls_the_proof_check_with_the_base() {
  # A work branch: no check of the area proofs; its tests are those execute-before-commit.sh names.
  run --merge --base base --no-cache --verbose
  status_is 0
  has "== proofs (tests/proofs.json, the execution record)"
  has "SKIP proofs: a work branch"
  called "gate --floor --base base --no-cache --verbose"
  not_called "proofs check"
  not_called "suite "
  # --proofs checks them; the check failing fails the merge; its usage error is the merge's.
  run --merge --proofs --base base
  status_is 0
  called "proofs check --base base"
  hasnt "SKIP proofs"
  STUB_CHECK_RC=1 run --merge --proofs --base base
  status_is 1
  called "proofs check --base base"
  STUB_CHECK_RC=2 run --merge --proofs --base base
  status_is 2
  # A fix branch is a work branch here: no check of the area proofs with no option (the plan of /caw-bugfix, its
  # tests those execute-before-commit.sh names); --proofs checks them.
  tgit checkout -q -b fix-qa/a-fix
  run --merge --base base
  status_is 0
  has "SKIP proofs: a work branch"
  not_called "proofs check"
  run --merge --proofs --base base
  tgit checkout -q -
  tgit branch -q -D fix-qa/a-fix
  status_is 0
  called "proofs check --base base"
}

# AC-10 of changelog-version-groups: the Unreleased of both changelogs, in group form at a merge into developer.
test_changelogs_in_groups() {
  run --merge --base base
  status_is 0
  has "PASS changelogs (CHANGELOG.md workspace/CHANGELOG.md: groups)"
  # A group without a size among groups (a mixed form) and an unknown category.
  printf '%s\n' "$GROUPED" | sed -e 's/^#### Added$/#### Novelties/' -e 's/^## \[0.1.0\]/### Loose\n\n- x\n\n&/' \
    >"$T/workspace/CHANGELOG.md"
  run --merge --base base
  status_is 1
  has "workspace/CHANGELOG.md:9: #### Novelties is not a category of a group"
  has "workspace/CHANGELOG.md:13: ### Loose has no size"
  has "FAIL changelogs"
  has "SKIP proofs: the validations above failed"
  not_called "proofs check"
  tgit checkout -q -- workspace/CHANGELOG.md
  # The category form of a fix: --validations and a fix branch pass; --merge into developer fails.
  printf '# Changelog\n\n## [Unreleased]\n\n### Fixed\n\n- A fix.\n\n## [0.1.0] - 2026-01-10\n\n- First.\n' \
    >"$T/CHANGELOG.md"
  run --validations --base base
  status_is 0
  has "PASS changelogs (CHANGELOG.md workspace/CHANGELOG.md)"
  run --merge --base base
  status_is 1
  has "CHANGELOG.md:5: ### Fixed: a category with entries; the Unreleased is kept in group form"
  tgit checkout -q -b fix-qa/a-fix
  run --merge --base base
  tgit checkout -q -
  tgit branch -q -D fix-qa/a-fix
  status_is 0
  has "PASS changelogs (CHANGELOG.md workspace/CHANGELOG.md)"
  tgit checkout -q -- CHANGELOG.md
}

test_unmapped_path_fails_proof_map() {
  STUB_UNMAPPED=tools/new.sh run --validations --base base
  status_is 1
  has "  tools/new.sh"
  has "FAIL proof-map"
  STUB_UNMAPPED=tools/new.sh run --merge --base base
  status_is 1
  has "FAIL proof-map"
  has "SKIP proofs: the validations above failed"
  not_called "proofs check"
  not_called "suite "
}

test_failed_validations_skip_the_proofs() {
  STUB_GATE_RC=1 run --merge --base base
  status_is 1
  has "SKIP proofs"
  not_called "proofs check"
  STUB_VALIDATE_RC=1 run --merge --base base
  status_is 1
  has "FAIL outside"
  has "SKIP proofs"
  not_called "proofs check"
  # A changed JSON outside workspace/ that does not parse.
  printf '{\n' >"$T/bad.json"
  run --merge --base base
  rm -f "$T/bad.json"
  status_is 1
  has "not one JSON document: bad.json"
  has "SKIP proofs"
  not_called "proofs check"
}

test_repo_terms_unaccepted_term_is_a_warning() {
  # A company term is a warning, never a refusal (.claude/rules/security.md "What never goes in"): the location and the
  # route to keep it, never the term; the validations, the merge and the full run still pass.
  printf 'x\nA Globex line.\n' >"$T/docs/b.md"
  run --validations --base base
  status_is 0
  has "WARNING: company term at docs/b.md:2 — "
  has "keep it: bash tests/caw-work.sh push <work> --accept-terms"
  has "PASS repo-terms: a warning, not a refusal: 1 line(s) above"
  hasnt "Globex"
  hasnt "FAIL repo-terms"
  run --merge --base base
  status_is 0
  has "WARNING: company term at docs/b.md:2 — "
  has "SKIP proofs: a work branch"
  hasnt "SKIP proofs: the validations above failed"
  run --part product
  status_is 0
  has "WARNING: company term at docs/b.md:2 — "
  hasnt "Globex"
  rm -f "$T/docs/b.md"
}

test_repo_terms_accepted_term_is_not_reported() {
  # A term the owner kept (push --accept-terms, recorded in <list>.accepted) is not reported again.
  printf 'A Globex line.\n' >"$T/docs/b.md"
  printf 'globex\n' >"$AIWP_TERMS_FILE.accepted"
  run --validations --base base
  rm -f "$T/docs/b.md" "$AIWP_TERMS_FILE.accepted"
  status_is 0
  hasnt "WARNING"
  hasnt "Globex"
  has "PASS repo-terms (skipped 1 matching line(s) of company terms the owner accepted)"
}

test_usage_errors() {
  run --merge --part product --base base
  status_is 2
  has "it takes no --part"
  nothing_called
  run --validations --part=maintenance --base base
  status_is 2
  nothing_called
  run --merge
  status_is 2
  has "--merge needs --base <ref>"
  nothing_called
  run --validations --base
  status_is 2
  nothing_called
  run --merge --validations --base base
  status_is 2
  has "two modes"
  nothing_called
  run --merge --base base --all
  status_is 2
  has "not --all"
  nothing_called
  run --validations --proofs --base base
  status_is 2
  has "--proofs goes only with --merge"
  nothing_called
  run --validations --base nope
  status_is 2
  has "no merge base with HEAD"
  nothing_called
}

test_list() {
  run --list
  status_is 0
  called "proofs list"
  [ "$(wc -l <"$STUB_LOG")" -eq 1 ] || fail "--list called more than proofs.py list"
  run --list --merge
  status_is 2
  nothing_called
  # On this repository, read only: the real map.
  OUT="$(bash "$HERE/check.sh" --list 2>&1)"
  RC=$?
  status_is 0
  has "check-modes: bash tests/test-check.sh"
}

test_usage() {
  OUT="$(bash "$HERE/test-check.sh" --help 2>&1)"
  RC=$?
  status_is 0
  has "Usage: tests/test-check.sh"
  OUT="$(bash "$HERE/test-check.sh" --bogus 2>&1)"
  RC=$?
  status_is 2
  has "unknown argument"
}

TESTS="$(declare -F | awk '{ print $3 }' | grep '^test_')"
if [ -n "$ONLY" ]; then
  printf '%s\n' "$TESTS" | grep -qxF "$ONLY" || { echo "error: no test named $ONLY" >&2; exit 2; }
  TESTS="$ONLY"
fi
for CURRENT in $TESTS; do
  COUNT=$((COUNT + 1))
  "$CURRENT"
done
if [ "$FAILED" -eq 0 ]; then echo "ok: $COUNT tests"; else echo "failed: $FAILED checks"; exit 1; fi
