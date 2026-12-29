#!/usr/bin/env bash
# Tests of the maintenance's entry scripts/caw-work.sh over the unified command: the refusals of AIWP_COMPONENTS and of
# --profile, its help, the maintenance profile passed as it is (its physical path, the arguments as given, the exit code
# back), and the routes of the internal commands the git hooks of a clone opened by the old command call (_precommit,
# _prepush with its stdin, _autopush); and the stub at the entry's old path, tests/caw-work.sh, which hands only those
# three on to scripts/caw-work.sh and refuses the rest with the line to type. A throwaway folder holds a copy of the
# entry, of the stub and of the product's shared library (workspace/scripts/lib/aiwp-entry.sh) and stub components whose
# aiwp-cmds/aiwp-cmds.sh and workbranch/workbranch.py print their arguments and stdin; a stub git first on PATH answers
# whether HEAD is attached. No repository is made.
# Run: bash scripts/tests/test-caw-entry.sh [--only <test_name>] [--tmp <dir>]
# check takes the status of the test right before it on purpose: SC2319 does not apply. The tests run through a list
# built at run time: SC2329 does not apply. The single-quoted stubs are text for the files they write: SC2016 does not
# apply.
# shellcheck disable=SC2016,SC2319,SC2329
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
# The repository root, two levels above this suite (scripts/tests/).
SOURCE="$(cd "$HERE/../.." && pwd -P)"
only="" tmp="${TMPDIR:-/tmp}"
while [ $# -gt 0 ]; do
  case "$1" in
    --only | --tmp)
      [ $# -ge 2 ] && [ -n "$2" ] || { echo "error: $1 needs a value" >&2; exit 2; }
      if [ "$1" = --only ]; then only="$2"; else tmp="$2"; fi
      shift 2
      ;;
    --help | -h) sed -n '2,/^set /{/^set /d;/^# shellcheck/d;s/^# \{0,1\}//;p;}' "${BASH_SOURCE[0]}"; exit 0 ;;
    *) echo "error: unknown argument: $1" >&2; exit 2 ;;
  esac
done
mkdir -p "$tmp"
BASE="$(cd "$(mktemp -d "$tmp/caw-entry.XXXXXX")" && pwd -P)"
trap 'rm -rf "$BASE"' EXIT
FAILED=0 COUNT=0 OUT="" RC=0 CURRENT="" R="" COMP="" CLONE=""

check() { # description, status (0 = ok)
  if [ "$2" -ne 0 ]; then
    FAILED=$((FAILED + 1))
    echo "FAIL $CURRENT: $1 (rc=$RC out=[$OUT])"
  fi
}
has() { case "$OUT" in *"$1"*) check "has [$1]" 0 ;; *) check "missing [$1]" 1 ;; esac; }
lacks() { case "$OUT" in *"$1"*) check "has [$1], unexpected" 1 ;; *) check "lacks [$1]" 0 ;; esac; }
rc_is() { [ "$RC" -eq "$1" ]; check "rc $1" $?; }

# Fresh folder: the entry at R/scripts/caw-work.sh, the stub of its old path at R/tests/caw-work.sh, the library at
# R/workspace/scripts/lib/, stub components at COMP, a clone folder (never a repository) and a stub git in R/bin that
# logs its arguments and says HEAD is attached unless STUB_DETACHED is set. The stubs exit with STUB_RC (0 by default).
fixture() {
  R="$BASE/r.$CURRENT"
  COMP="$R/components/scripts"
  CLONE="$R/.work/clones/2026-12-28-sample/claude-cli-agents-workspace"
  mkdir -p "$R/scripts" "$R/tests" "$R/workspace/scripts/lib" "$R/bin" "$CLONE" "$COMP/workbranch" \
    "$COMP/session-env" "$COMP/aiwp-cmds/profiles"
  cp "$SOURCE/scripts/caw-work.sh" "$R/scripts/"
  cp "$SOURCE/tests/caw-work.sh" "$R/tests/"
  cp "$SOURCE/workspace/scripts/lib/aiwp-entry.sh" "$R/workspace/scripts/lib/"
  : >"$COMP/session-env/session-env.py"
  echo '{}' >"$COMP/aiwp-cmds/profiles/maintenance.json"
  printf '%s\n' '#!/usr/bin/env bash' 'printf "unified:"; printf " [%s]" "$@"; echo' 'exit "${STUB_RC:-0}"' \
    >"$COMP/aiwp-cmds/aiwp-cmds.sh"
  printf '%s\n' 'import os, sys' 'data = sys.stdin.read()' "print('workbranch:', ' '.join(f'[{a}]' for a in sys.argv[1:]))" \
    "print('stdin:', data.strip())" "sys.exit(int(os.environ.get('STUB_RC', '0')))" >"$COMP/workbranch/workbranch.py"
  printf '%s\n' '#!/usr/bin/env bash' "printf '%s\\n' \"\$*\" >>\"$R/git.log\"" \
    'case "$*" in *"symbolic-ref -q HEAD"*) [ -z "${STUB_DETACHED:-}" ] || exit 1; echo refs/heads/feat/sample ;; esac' \
    >"$R/bin/git"
  chmod +x "$R/bin/git"
}

# run <args>: the entry with AIWP_COMPONENTS at the stub components, stdin empty; output and code in OUT and RC.
run() {
  RC=0
  OUT="$(cd "$R" && PATH="$R/bin:$PATH" AIWP_COMPONENTS="$COMP" bash "$R/scripts/caw-work.sh" "$@" 2>&1 </dev/null)" || RC=$?
}

test_refuses_unset_components() {
  fixture
  RC=0
  OUT="$(cd "$R" && env -u AIWP_COMPONENTS bash "$R/scripts/caw-work.sh" status 2>&1 </dev/null)" || RC=$?
  rc_is 2
  has "AIWP_COMPONENTS is not set"
  has "export AIWP_COMPONENTS=<repository root>/components/scripts"
  lacks "unified:"
  RC=0
  OUT="$(cd "$R" && AIWP_COMPONENTS="" bash "$R/scripts/caw-work.sh" _precommit "$CLONE" 2>&1 </dev/null)" || RC=$?
  rc_is 2
  has "AIWP_COMPONENTS is not set"
  lacks "workbranch:"
}

test_refuses_wrong_components() {
  fixture
  mkdir -p "$BASE/empty.$CURRENT/workbranch"
  RC=0
  OUT="$(cd "$R" && AIWP_COMPONENTS="$BASE/empty.$CURRENT" bash "$R/scripts/caw-work.sh" status 2>&1)" || RC=$?
  rc_is 2
  has "AIWP_COMPONENTS ($BASE/empty.$CURRENT) does not hold the components (workbranch/workbranch.py)"
  rm "$COMP/aiwp-cmds/profiles/maintenance.json"
  run status
  rc_is 2
  has "does not hold the components (aiwp-cmds/profiles/maintenance.json)"
  lacks "unified:"
}

test_refuses_profile_option() {
  fixture
  run --profile "$R/other.json" status
  rc_is 2
  has "the maintenance's profile is fixed: --profile is not an option here"
  run --session s1 --profile="$R/other.json" status
  rc_is 2
  has "the maintenance's profile is fixed"
  lacks "unified:"
}

test_help_names_the_variable() {
  fixture
  RC=0
  OUT="$(cd "$R" && env -u AIWP_COMPONENTS bash "$R/scripts/caw-work.sh" --help 2>&1)" || RC=$?
  rc_is 0
  has "Usage: bash scripts/caw-work.sh"
  has "Environment: AIWP_COMPONENTS"
  has "AIWP_COMPONENTS is not set or holds no components: the commands are listed once it is"
  lacks "set -euo"
  run --help
  rc_is 0
  has "Usage: bash scripts/caw-work.sh"
  has "unified: [--profile] [$COMP/aiwp-cmds/profiles/maintenance.json] [--help]"
}

test_passes_the_maintenance_profile() {
  fixture
  ln -s "$COMP" "$BASE/link.$CURRENT"
  RC=0
  OUT="$(cd "$R" && AIWP_COMPONENTS="$BASE/link.$CURRENT" bash "$R/scripts/caw-work.sh" --session s1 run w --level 1 -- echo 'a b' 2>&1)" || RC=$?
  rc_is 0
  has "unified: [--profile] [$COMP/aiwp-cmds/profiles/maintenance.json] [--session] [s1] [run] [w] [--level] [1] [--] [echo] [a b]"
  STUB_RC=3 run status
  rc_is 3
}

test_legacy_precommit_routes_to_hook() {
  fixture
  run _precommit "$CLONE"
  rc_is 0
  has "workbranch: [--profile] [$COMP/aiwp-cmds/profiles/maintenance.json] [hook] [pre-commit] [$CLONE]"
  lacks "unified:"
  STUB_RC=1 run _precommit "$CLONE"
  rc_is 1
  run _precommit
  rc_is 2
  has "usage: _precommit <clone>"
}

test_legacy_prepush_routes_to_hook() {
  fixture
  RC=0
  OUT="$(cd "$R" && printf 'refs/heads/feat/sample abc refs/heads/feat/sample 000\n' |
    AIWP_COMPONENTS="$COMP" bash "$R/scripts/caw-work.sh" _prepush "$CLONE" origin 2>&1)" || RC=$?
  rc_is 0
  has "workbranch: [--profile] [$COMP/aiwp-cmds/profiles/maintenance.json] [hook] [pre-push] [$CLONE] [origin]"
  has "stdin: refs/heads/feat/sample abc refs/heads/feat/sample 000"
  run _prepush "$CLONE"
  has "[hook] [pre-push] [$CLONE] [origin]"
  STUB_RC=1 run _prepush "$CLONE" origin
  rc_is 1
}

test_legacy_autopush_rebase_routes_to_post_rewrite() {
  fixture
  run _autopush "$CLONE" rebase
  rc_is 0
  has "workbranch: [--profile] [$COMP/aiwp-cmds/profiles/maintenance.json] [hook] [post-rewrite] [$CLONE] [rebase]"
  grep -qx -- "-C $CLONE symbolic-ref -q HEAD" "$R/git.log"
  check "asked whether HEAD of the clone is attached" $?
  run _autopush "$CLONE"
  rc_is 0
  has "[hook] [post-rewrite] [$CLONE] [rebase]"
}

test_legacy_autopush_amend_does_nothing() {
  fixture
  run _autopush "$CLONE" amend
  rc_is 0
  [ -z "$OUT" ]
  check "no output" $?
  [ ! -e "$R/git.log" ]
  check "git not asked" $?
}

test_legacy_autopush_detached_does_nothing() {
  fixture
  STUB_DETACHED=1 run _autopush "$CLONE"
  rc_is 0
  lacks "workbranch:"
  STUB_DETACHED=1 run _autopush "$CLONE" rebase
  rc_is 0
  lacks "workbranch:"
  [ -s "$R/git.log" ]
  check "git asked" $?
}

# The stub's tests: R/scripts/caw-work.sh replaced by a stand-in that prints its arguments and its stdin and exits
# with STUB_RC; run_old <args> runs R/tests/caw-work.sh from another folder with stdin empty.
stand_in() {
  printf '%s\n' '#!/usr/bin/env bash' 'printf "new:"; printf " [%s]" "$@"; echo' 'printf "stdin: %s\n" "$(cat)"' \
    'exit "${STUB_RC:-0}"' >"$R/scripts/caw-work.sh"
}
run_old() {
  RC=0
  OUT="$(cd "$BASE" && bash "$R/tests/caw-work.sh" "$@" 2>&1 </dev/null)" || RC=$?
}

test_old_path_routes_the_hooks() {
  fixture
  stand_in
  run_old _precommit "$CLONE"
  rc_is 0
  has "new: [_precommit] [$CLONE]"
  run_old _autopush "$CLONE" rebase
  rc_is 0
  has "new: [_autopush] [$CLONE] [rebase]"
  RC=0
  OUT="$(cd "$BASE" && printf 'refs/heads/feat/sample abc refs/heads/feat/sample 000\n' |
    bash "$R/tests/caw-work.sh" _prepush "$CLONE" origin 'a b' 2>&1)" || RC=$?
  rc_is 0
  has "new: [_prepush] [$CLONE] [origin] [a b]"
  has "stdin: refs/heads/feat/sample abc refs/heads/feat/sample 000"
  STUB_RC=1 run_old _prepush "$CLONE" origin
  rc_is 1
  lacks "moved:"
}

test_old_path_refuses_the_rest() {
  fixture
  stand_in
  run_old index next
  rc_is 2
  has "moved: bash scripts/caw-work.sh index next"
  lacks "new:"
  run_old open feat/add-export --request add-export
  rc_is 2
  has "moved: bash scripts/caw-work.sh open feat/add-export --request add-export"
  lacks "new:"
  for words in --help _precommitx status; do
    run_old "$words" "$CLONE"
    rc_is 2
    has "moved: bash scripts/caw-work.sh $words $CLONE"
    lacks "new:"
  done
  run_old
  rc_is 2
  has "moved: bash scripts/caw-work.sh"
  lacks "new:"
}

tests="$(declare -F | awk '{print $3}' | grep '^test_')"
[ -z "$only" ] || tests="$only"
for t in $tests; do
  CURRENT="$t"
  "$t"
  COUNT=$((COUNT + 1))
done
if [ "$FAILED" -eq 0 ]; then echo "ok: $COUNT tests"; else echo "failed: $FAILED checks"; exit 1; fi
