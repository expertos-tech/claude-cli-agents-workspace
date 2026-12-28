#!/usr/bin/env bash
# Tests of the product's entry scripts/aiwp-cmds.sh over the unified command: the refusals of AIWP_COMPONENTS and of
# --profile, the routes of the internal commands an older core's clone hooks and gate call (a clone with the old aiwp.*
# record), and one command passed through with the rendered profile. A throwaway workspace with a clone and a bare
# remote on a work branch only: no permanent branch is made or moved. The components are those of AIWP_COMPONENTS, else
# the repository's components/scripts.
# Run: bash scripts/tests/aiwp-cmds/test-aiwp-cmds-switch.sh [--only <test_name>] [--tmp <dir>]
# check takes the status of the test right before it on purpose: SC2319 does not apply.
# shellcheck disable=SC2319
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
SCRIPT_DIR="$(cd "$HERE/../.." && pwd -P)"
COMPONENTS="${AIWP_COMPONENTS:-}"
[ -n "$COMPONENTS" ] || COMPONENTS="$(cd "$SCRIPT_DIR/../../components/scripts" 2>/dev/null && pwd -P)" || COMPONENTS=""
only="" tmp="${TMPDIR:-/tmp}"
while [ $# -gt 0 ]; do
  case "$1" in
    --only | --tmp)
      [ $# -ge 2 ] && [ -n "$2" ] || { echo "error: $1 needs a value" >&2; exit 2; }
      if [ "$1" = --only ]; then only="$2"; else tmp="$2"; fi
      shift 2
      ;;
    --help | -h) sed -n '2,/^set /{/^set /d;s/^# \{0,1\}//;p;}' "${BASH_SOURCE[0]}"; exit 0 ;;
    *) echo "error: unknown argument: $1" >&2; exit 2 ;;
  esac
done
[ -f "$COMPONENTS/aiwp-cmds/aiwp-cmds.sh" ] || { echo "error: no components: set AIWP_COMPONENTS" >&2; exit 2; }
mkdir -p "$tmp"
BASE="$(cd "$(mktemp -d "$tmp/aiwp-switch.XXXXXX")" && pwd -P)"
trap 'chmod -R u+w "$BASE" 2>/dev/null; rm -rf "$BASE"' EXIT
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.com GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.com
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE
FAILED=0 COUNT=0 OUT="" RC=0 CURRENT="" R="" CLONE="" REMOTE=""
W="2026-12-28-sample-change"
BRANCH="feat/sample-change"

check() { # description, status (0 = ok)
  if [ "$2" -ne 0 ]; then
    FAILED=$((FAILED + 1))
    echo "FAIL $CURRENT: $1 (rc=$RC out=[$OUT])"
  fi
}
has() { case "$OUT" in *"$1"*) check "has [$1]" 0 ;; *) check "missing [$1]" 1 ;; esac; }
rc_is() { [ "$RC" -eq "$1" ]; check "rc $1" $?; }

# run <args>: the entry of the fixture, with the components; output and code in OUT and RC.
run() {
  RC=0
  OUT="$(cd "$R" && AIWP_COMPONENTS="$COMPONENTS" AIWP_SECRETS_CMD="$R/no-secrets.sh" bash "$R/scripts/aiwp-cmds.sh" "$@" 2>&1)" || RC=$?
}

# Fresh workspace: the entry, its shared library (lib/aiwp-entry.sh), its renderer and the git flow in scripts/; a
# clone of an older core in .work/clones/<W>/app (the aiwp.* record, a commit on its work branch, origin a bare remote)
# and a secret scan that finds nothing and logs its arguments.
fixture() {
  R="$BASE/ws.$CURRENT"
  REMOTE="$BASE/remote.$CURRENT.git"
  CLONE="$R/.work/clones/$W/app"
  mkdir -p "$R/scripts/lib" "$R/projects" "$CLONE"
  cp "$SCRIPT_DIR/aiwp-cmds.sh" "$SCRIPT_DIR/aiwp-profile.py" "$SCRIPT_DIR/git-flow.py" "$SCRIPT_DIR/git-flow.json" "$R/scripts/"
  cp "$SCRIPT_DIR/lib/aiwp-entry.sh" "$R/scripts/lib/"
  printf '#!/usr/bin/env bash\nprintf "%%s\\n" "$*" >>"%s/scan.log"\n' "$R" >"$R/no-secrets.sh"
  chmod +x "$R/no-secrets.sh"
  git init -q --bare -b "$BRANCH" "$REMOTE"
  git init -q -b "$BRANCH" "$CLONE"
  echo one >"$CLONE/a.txt"
  git -C "$CLONE" add a.txt && git -C "$CLONE" commit -q -m "feat: one"
  git -C "$CLONE" remote add origin "$REMOTE"
  git -C "$CLONE" push -q origin "$BRANCH"
  git -C "$CLONE" config aiwp.branch "$BRANCH"
  git -C "$CLONE" config aiwp.base developer
}

# commit_one <text>: one more commit on the clone's branch.
commit_one() {
  echo "$1" >>"$CLONE/a.txt"
  git -C "$CLONE" commit -q -am "feat: $1"
}

test_refuses_unset_components() {
  fixture
  RC=0
  OUT="$(cd "$R" && env -u AIWP_COMPONENTS bash "$R/scripts/aiwp-cmds.sh" status 2>&1)" || RC=$?
  rc_is 2
  has "AIWP_COMPONENTS is not set"
  has "export AIWP_COMPONENTS=<workspace>/scripts/components"
}

test_refuses_wrong_components() {
  fixture
  mkdir -p "$BASE/empty.$CURRENT/workbranch"
  RC=0
  OUT="$(cd "$R" && AIWP_COMPONENTS="$BASE/empty.$CURRENT" bash "$R/scripts/aiwp-cmds.sh" status 2>&1)" || RC=$?
  rc_is 2
  has "AIWP_COMPONENTS ($BASE/empty.$CURRENT) does not hold the components (workbranch/workbranch.py)"
}

test_refuses_profile_option() {
  fixture
  run --profile "$R/other.json" status
  rc_is 2
  has "the product's profile is fixed"
  run --session s1 --profile="$R/other.json" status
  rc_is 2
  has "the product's profile is fixed"
}

test_legacy_precommit_routes_to_hook() {
  fixture
  CLAUDECODE=1 run _precommit "$CLONE"
  rc_is 0
  git -C "$CLONE" checkout -q -b other
  CLAUDECODE=1 run _precommit "$CLONE"
  rc_is 1
  has "goes only on $BRANCH"
}

test_legacy_autopush_routes_to_hook() {
  fixture
  commit_one two
  run _autopush "$CLONE"
  rc_is 0
  [ "$(git -C "$REMOTE" rev-parse "$BRANCH")" = "$(git -C "$CLONE" rev-parse HEAD)" ]
  check "the remote holds the new commit" $?
  git -C "$CLONE" checkout -q --detach
  commit_one three
  run _autopush "$CLONE"
  rc_is 0
  [ "$(git -C "$REMOTE" rev-parse "$BRANCH")" != "$(git -C "$CLONE" rev-parse HEAD)" ]
  check "a detached HEAD pushes nothing" $?
}

test_legacy_prepush_routes_to_hook() {
  fixture
  commit_one two
  sha="$(git -C "$CLONE" rev-parse HEAD)"
  zeros="0000000000000000000000000000000000000000"
  RC=0
  OUT="$(cd "$R" && printf 'refs/heads/%s %s refs/heads/developer %s\n' "$BRANCH" "$sha" "$zeros" |
    CLAUDECODE=1 AIWP_COMPONENTS="$COMPONENTS" AIWP_SECRETS_CMD="$R/no-secrets.sh" \
      bash "$R/scripts/aiwp-cmds.sh" _prepush "$CLONE" origin 2>&1)" || RC=$?
  rc_is 1
  has "developer"
  RC=0
  OUT="$(cd "$R" && printf 'refs/heads/%s %s refs/heads/%s %s\n' "$BRANCH" "$sha" "$BRANCH" "$zeros" |
    CLAUDECODE=1 AIWP_COMPONENTS="$COMPONENTS" AIWP_SECRETS_CMD="$R/no-secrets.sh" \
      bash "$R/scripts/aiwp-cmds.sh" _prepush "$CLONE" origin 2>&1)" || RC=$?
  rc_is 0
  grep -q "$sha" "$R/scan.log" 2>/dev/null
  check "the scan judged the pushed commit" $?
}

test_legacy_scan_range_routes_to_leave() {
  fixture
  base="$(git -C "$CLONE" rev-parse HEAD)"
  commit_one two
  sha="$(git -C "$CLONE" rev-parse HEAD)"
  run _scan-range "$CLONE" "$sha" "$base"
  rc_is 0
  grep -q "$sha --not .*$base" "$R/scan.log" 2>/dev/null
  check "the scan got the range <sha> --not <base>" $?
}

test_legacy_close_check_refused() {
  fixture
  run _close-check "$W"
  rc_is 2
  has "_close-check no longer exists"
  run _scan-custom requests/x.md
  rc_is 2
  has "_scan-custom no longer exists"
}

test_status_runs_unified_command() {
  fixture
  rm -rf "$R/.work/clones/$W"
  run status --json
  rc_is 0
  [ "$OUT" = "[]" ] || [ "${OUT##*$'\n'}" = "[]" ]
  check "status --json of no work is []" $?
  profiles=("$R"/.work/cache/aiwp-cmds/profile-*.json)
  [ "${#profiles[@]}" -eq 1 ] && [ -f "${profiles[0]}" ]
  check "one rendered profile" $?
  case "$(ls -l "${profiles[0]}")" in -r--r--r--*) check "mode 444" 0 ;; *) check "mode 444" 1 ;; esac
  python3 -I -c 'import json, sys; d = json.load(open(sys.argv[1])); sys.exit(d["root"] != sys.argv[2] or d["caller"]["scripts"] != sys.argv[3])' \
    "${profiles[0]}" "$R" "$COMPONENTS"
  check "root and components of the profile" $?
}

tests="$(declare -F | awk '{print $3}' | grep '^test_')"
[ -z "$only" ] || tests="$only"
for t in $tests; do
  CURRENT="$t"
  "$t"
  COUNT=$((COUNT + 1))
done
if [ "$FAILED" -eq 0 ]; then echo "ok: $COUNT tests"; else echo "failed: $FAILED checks"; exit 1; fi
